// Application state (zustand, vanilla store so the logic is testable without React). SW-ORC stays authoritative: the
// store mirrors /status, /control and the sockets, sends commands only on a user action, and never queues or replays
// a command (SW-UI-R19, R20).
import { createStore } from "zustand/vanilla";
import { ApiError, OrcApi, type FetchLike } from "@/lib/api";
import { buildActivities, type ActivityNode, type StepLike } from "@/lib/activities";
import { refuseCountdown } from "@/lib/control";
import { planHighlights, stepsKey, type Highlights } from "@/lib/plan";
import { FrameBuffer, ReplayCursor, bufferFrom } from "@/lib/replay";
import { NO_RUN, runEnded, type RunClock } from "@/lib/timeline";
import { breakpointHit, type WatchList } from "@/lib/signals";
import { ReconnectingSocket, wsUrl, type LinkState, type SocketFactory } from "@/lib/socket";
import { SchemaValidator } from "@/lib/validate";
import type {
  ActionInfo,
  ArmModel,
  CellEvent,
  CellStatus,
  ControlState,
  FieldError,
  OrcPerformance,
  OrcTimingInfo,
  PackMLMode,
  PlanResult,
  RecipeInfo,
  Role,
  SequenceStep,
  StateFrame,
  StateFrameData,
  TwinScene,
} from "@/types/api";
import type { ThemeName } from "@/lib/tokens";

export type Workspace = "guided" | "advanced" | "editor" | "runs";
export type Tone = "info" | "ok" | "warn" | "error";

export interface Message {
  id: number;
  tone: Tone;
  text: string;
  errors?: FieldError[];
}

export interface Program {
  kind: "recipe" | "sequence";
  name: string;
  version?: string;
  steps: StepLike[];
}

export type StepRunState = "running" | "done" | "refused";

export interface AppState {
  cellOrigin: string;
  user: string | null;
  role: Role | null;
  token: string | null;
  link: LinkState;
  eventsLink: LinkState;
  status: CellStatus | null;
  control: ControlState | null;
  takeoverSeenAt: number | null;
  requestedControl: boolean;
  recipes: RecipeInfo[];
  actions: ActionInfo[];
  twin: TwinScene | null;
  arm: ArmModel | null;
  workspace: Workspace;
  theme: ThemeName;
  program: Program | null;
  tree: ActivityNode | null;
  plan: PlanResult | null;
  planKey: string | null;
  planBusy: boolean;
  highlights: Highlights;
  selectedStep: number | null;
  runId: string | null;
  runSteps: Record<number, StepRunState>;
  currentStep: number | null;
  breakpoints: string[];
  watch: WatchList;
  messages: Message[];
  frameTick: number;
  lastSeq: number;
  rx: { hz: number; latencyMs: number | null };
  runParams: { slots: number[]; waferD: number };
  /** single step (PackML Hold after the next step starts) and guided step-through (Hold before every step) */
  singleStep: boolean;
  stepThrough: boolean;
  /** side panels shown (collapsible for a full 3D view while a device or simulation runs) */
  panels: { left: boolean; right: boolean };
  /** cell-clock start / end of the current program's run (player readout, PM review fix 1) */
  runClock: RunClock;
  /** arm timing for dry runs and runs (MCORE-261): classic by default, the only working option for now */
  timing: string;
  timings: OrcTimingInfo[];
  /** performance read-out of the last finished run (GET /runs/{id}/performance) */
  perf: OrcPerformance | null;
  perfBusy: boolean;
  /** a recorded run loaded into the player (GET /runs/{id}/trajectory) */
  playbackRunId: string | null;
}

/** Frames asked for a playback (SW-ORC keeps every hand-off frame and thins the motion in between): ~10 MB for TV-1. */
export const PLAYBACK_FRAMES = 8000;

/** Shown until GET /timings answers: the built-in default only. */
export const DEFAULT_TIMINGS: OrcTimingInfo[] = [{ name: "classic", description: "every segment at its speed-class cap", available: true, default: true }];

export interface Deps {
  restBase: string;
  fetch?: FetchLike;
  socket: SocketFactory;
  now?: () => number;
}

let msgId = 1;

export function createAppStore(deps: Deps, cellOrigin: string) {
  const now = deps.now ?? (() => Date.now());
  const frames = new FrameBuffer();
  const cursor = new ReplayCursor(frames);
  const validator = new SchemaValidator();
  let stateSock: ReconnectingSocket<StateFrame> | null = null;
  let eventSock: ReconnectingSocket<CellEvent> | null = null;
  let poll: ReturnType<typeof setInterval> | null = null;
  let rxWindow: number[] = [];

  const store = createStore<AppState>(() => ({
    cellOrigin,
    user: null,
    role: null,
    token: null,
    link: "closed",
    eventsLink: "closed",
    status: null,
    control: null,
    takeoverSeenAt: null,
    requestedControl: false,
    recipes: [],
    actions: [],
    twin: null,
    arm: null,
    workspace: "guided",
    theme: "light",
    program: null,
    tree: null,
    plan: null,
    planKey: null,
    planBusy: false,
    highlights: { parts: new Map(), bodies: new Map() },
    selectedStep: null,
    runId: null,
    runSteps: {},
    currentStep: null,
    breakpoints: [],
    watch: { name: "Watch list 1", keys: [] },
    messages: [],
    frameTick: 0,
    lastSeq: -1,
    rx: { hz: 0, latencyMs: null },
    runParams: { slots: [1], waferD: 100.0 },
    singleStep: false,
    stepThrough: false,
    panels: { left: true, right: true },
    runClock: NO_RUN,
    timing: "classic",
    timings: DEFAULT_TIMINGS,
    perf: null,
    perfBusy: false,
    playbackRunId: null,
  }));

  const api = new OrcApi({ base: deps.restBase, fetch: deps.fetch, onUnauthorized: () => void actions.logout("session expired or revoked (401)") });

  const set = store.setState;
  const get = store.getState;

  function say(tone: Tone, text: string, errors?: FieldError[]): void {
    const m: Message = { id: msgId++, tone, text, errors };
    set({ messages: [...get().messages.slice(-5), m] });
  }

  function fail(e: unknown, what: string): void {
    if (e instanceof ApiError) say("error", `${what}: ${e.message}`, e.errors);
    else say("error", `${what}: ${e instanceof Error ? e.message : String(e)}`);
  }

  /** JSON Schema check of a request body before it is sent (SW-ORC schemas plan-request / run-request). */
  function requestErrors(schema: string, body: unknown): boolean {
    const errs = validator.hasDocument(schema) ? validator.validateDocument(schema, body) : [];
    if (errs.length) say("error", `Request does not match the SW-ORC schema '${schema}'`, errs);
    return errs.length > 0;
  }

  function rebuildTree(): void {
    const { program, plan } = get();
    set({ tree: program ? buildActivities(programTitle(program), program.steps, plan?.steps ?? null) : null });
  }

  function onFrame(f: StateFrame): void {
    f.data.rx_ms = typeof performance !== "undefined" ? performance.now() : undefined;
    frames.push(f.data);
    const t = now();
    rxWindow.push(t);
    rxWindow = rxWindow.filter((x) => t - x <= 1000);
    set({ lastSeq: f.data.seq });
  }

  function onEvent(ev: CellEvent): void {
    if (ev.type === "step") {
      const d = ev.data as { index?: number; state?: string; id?: string };
      if (typeof d.index !== "number") return;
      const st: StepRunState = d.state === "done" ? "done" : d.state === "refused" ? "refused" : "running";
      if (st === "running" && d.index === 0) set({ runClock: { startT: ev.t ?? frames.last()?.t ?? null, endT: null } });
      set({ runSteps: { ...get().runSteps, [d.index]: st }, currentStep: d.index });
      if (st === "running") {
        const ids = (get().program?.steps ?? []).map((s) => s.id ?? "");
        const holdNow = get().singleStep || (get().stepThrough && d.index + 1 < ids.length);
        if (holdNow && get().control?.you) {
          set({ singleStep: false });
          void api.command("Hold").then(
            () => say("info", get().stepThrough ? `Step-through: Hold after step ${d.index}; confirm to continue` : `Single step: Hold after step ${d.index}`),
            (e) => fail(e, "Hold"),
          );
          return;
        }
        const hit = breakpointHit(d.index, ids, new Set(get().breakpoints));
        if (hit !== null && get().control?.you) {
          void api.command("Hold").then(
            () => say("info", `Breakpoint: Hold before step ${hit} (${ids[hit]})`),
            (e) => fail(e, "Breakpoint Hold"),
          );
        }
      }
      if (st === "refused") say("error", `Step ${d.index} (${d.id ?? ""}) refused by SW-ORC`);
    } else if (ev.type === "control") {
      void actions.refreshControl();
    } else if (ev.type === "alarm") {
      const d = ev.data as { code?: string; message?: string };
      say("warn", `Alarm ${d.code ?? ""}: ${d.message ?? ""}`);
    }
  }

  const actions = {
    frames,
    cursor,
    validator,
    api,
    say,

    async login(username: string, password: string): Promise<boolean> {
      try {
        const r = await api.login(username, password);
        set({ user: username, role: r.role, token: r.token });
      } catch (e) {
        fail(e, "Login");
        return false;
      }
      await actions.bootstrap();
      return true;
    },

    async bootstrap(): Promise<void> {
      const token = get().token;
      if (!token) return;
      try {
        const [recipes, acts, sch] = await Promise.all([api.recipes(), api.actions(), api.schemas()]);
        validator.setActions(acts.actions);
        for (const n of sch.schemas) validator.addDocumentSchema(n, await api.schema(n));
        set({ recipes: recipes.recipes, actions: acts.actions });
      } catch (e) {
        fail(e, "Loading the cell catalogue");
      }
      await actions.loadTimings();
      await actions.refreshStatus();
      await actions.refreshControl();
      const origin = get().cellOrigin;
      stateSock = new ReconnectingSocket<StateFrame>(() => wsUrl(origin, "/ws/state", token, { hz: 30 }), deps.socket);
      stateSock.onMessage((m) => {
        if (m.type === "state") onFrame(m);
      });
      stateSock.onState((s) => set({ link: s }));
      stateSock.start();
      eventSock = new ReconnectingSocket<CellEvent>(() => wsUrl(origin, "/ws", token), deps.socket);
      eventSock.onMessage(onEvent);
      eventSock.onState((s) => set({ eventsLink: s }));
      eventSock.start();
      let polling = false; // never stack polls on a slow or busy cell (Chromium ran out of sockets during a long dry run)
      poll = setInterval(() => {
        set({ frameTick: get().frameTick + 1, rx: { hz: rxWindow.length, latencyMs: null } });
        if (polling) return;
        polling = true;
        void Promise.allSettled([actions.refreshStatus(), actions.refreshControl()]).finally(() => {
          polling = false;
        });
      }, 1000);
    },

    /** Re-read the recipe list (after a recipe is saved to the cell from the builder). */
    async refreshRecipes(): Promise<void> {
      try {
        set({ recipes: (await api.recipes()).recipes });
      } catch (e) {
        fail(e, "Loading the recipes");
      }
    },

    async loadTwin(): Promise<void> {
      try {
        const [twin, arm] = await Promise.all([api.scene(), api.arm()]);
        set({ twin, arm });
      } catch (e) {
        fail(e, "Loading the cell model");
      }
    },

    async refreshStatus(): Promise<void> {
      try {
        const status = await api.status();
        const rc = get().runClock;
        if (rc.startT !== null && rc.endT === null && runEnded(status.packml.state) && status.t >= rc.startT) {
          set({ runClock: { startT: rc.startT, endT: frames.last()?.t ?? status.t } });
          const rid = get().runId;
          if (rid) void actions.loadPerformance(rid); // the read-out of the run that just ended (MCORE-261)
        }
        set({ status });
      } catch (e) {
        if (!(e instanceof ApiError && e.status === 401)) set({ status: get().status });
      }
    },

    async refreshControl(): Promise<void> {
      try {
        const c = await api.control();
        const prev = get().control;
        let seen = get().takeoverSeenAt;
        if (c.you && c.pending_request_by) seen = prev?.pending_request_by === c.pending_request_by && seen !== null ? seen : now();
        else seen = null;
        set({ control: c, takeoverSeenAt: seen, requestedControl: c.you ? false : get().requestedControl });
      } catch {
        /* status poll reports the link */
      }
    },

    async logout(reason?: string): Promise<void> {
      stateSock?.stop();
      eventSock?.stop();
      if (poll) clearInterval(poll);
      poll = null;
      const had = get().token !== null;
      if (had && !reason) {
        try {
          if (get().control?.you) await api.release();
          await api.logout();
        } catch {
          /* already gone */
        }
      }
      api.token = null;
      frames.clear();
      set({ user: null, role: null, token: null, status: null, control: null, link: "closed", eventsLink: "closed", program: null, tree: null, plan: null, planKey: null });
      if (reason) say("warn", `Logged out: ${reason}`);
    },

    async acquire(force = false): Promise<void> {
      try {
        const r = await api.acquire(force);
        if (r.granted) say("ok", `Control taken${r.forced ? " (forced, logged)" : ""}`);
        else if (r.pending) {
          set({ requestedControl: true });
          say("info", `Take-over requested from ${String(r.holder)}; it passes if not refused within 10 s`);
        } else say("warn", typeof r.reason === "string" ? r.reason : "control not granted");
        await actions.refreshControl();
      } catch (e) {
        fail(e, "Take control");
      }
    },

    async release(): Promise<void> {
      try {
        await api.release();
        await actions.refreshControl();
      } catch (e) {
        fail(e, "Release control");
      }
    },

    async respond(allow: boolean): Promise<void> {
      try {
        await api.respond(allow);
        await actions.refreshControl();
      } catch (e) {
        fail(e, "Answer take-over");
      }
    },

    takeoverSecondsLeft(): number | null {
      const s = get().takeoverSeenAt;
      return s === null ? null : refuseCountdown(s, now());
    },

    setWorkspace(w: Workspace): void {
      set({ workspace: w });
    },

    setTheme(t: ThemeName): void {
      set({ theme: t });
    },

    selectStep(i: number | null): void {
      set({ selectedStep: i, highlights: planHighlights(get().plan, i) });
    },

    setProgram(p: Program | null): void {
      set({ program: p, plan: null, planKey: null, highlights: { parts: new Map(), bodies: new Map() }, selectedStep: null, runSteps: {}, currentStep: null, runClock: NO_RUN });
      rebuildTree();
    },

    /**
     * Open a recipe and dry run it. `version` picks an upload (a recipe saved from the builder) or the built-in's own
     * version; without it SW-ORC plans the built-in. The plan names the recipe it resolved (MCORE-261).
     */
    async openRecipe(name: string, slots: number[], waferD: number, forceRecompute = false, version?: string): Promise<PlanResult | null> {
      try {
        const cur = get().program;
        // the open program is re-planned only if it is the same recipe version (a built-in and its uploads share a name)
        const want = version ?? get().recipes.find((r) => r.name === name && !r.user)?.version;
        if (cur?.kind === "recipe" && cur.name === name && (want === undefined || cur.version === want)) {
          return await actions.dryRunRecipe(slots, waferD, forceRecompute);
        }
        if (requestErrors("plan-request", { recipe: name, ...(version ? { version } : {}), cassette_slots: slots, wafer_d_mm: waferD, timing: get().timing })) return null;
        set({ planBusy: true });
        const [doc, plan] = await Promise.all([api.recipe(name, version), api.planRecipe(name, slots, waferD, forceRecompute, get().timing, version)]);
        const steps: StepLike[] = plan.steps.map((s) => ({ id: s.id, action: s.action, args: {}, wafer: s.id.includes(".") ? s.id.split(".")[0] : null }));
        set({
          program: { kind: "recipe", name: doc.name, version: doc.version, steps },
          plan,
          planKey: stepsKey({ recipe: doc.name, slots, waferD }),
          highlights: planHighlights(plan, null),
          selectedStep: null,
          runSteps: {},
          currentStep: null,
          runClock: NO_RUN,
        });
        rebuildTree();
        const tag = plan.cache?.hit ? " (cached)" : "";
        say(plan.ok ? "ok" : "warn", `Dry run ${plan.status.toUpperCase()}${tag}: ${recipeTag(plan)}${plan.steps.length} steps, ${Math.round(plan.est_total_s / 60)} min`);
        return plan;
      } catch (e) {
        fail(e, `Open recipe ${name}${version ? ` ${version}` : ""}`);
        return null;
      } finally {
        set({ planBusy: false });
      }
    },

    async dryRunRecipe(slots: number[], waferD: number, forceRecompute = false): Promise<PlanResult | null> {
      const p = get().program;
      if (!p || p.kind !== "recipe") return null;
      if (requestErrors("plan-request", { recipe: p.name, ...(p.version ? { version: p.version } : {}), cassette_slots: slots, wafer_d_mm: waferD, timing: get().timing })) return null;
      set({ planBusy: true });
      try {
        const plan = await api.planRecipe(p.name, slots, waferD, forceRecompute, get().timing, p.version);
        // the scheduled list (per wafer ids W01.load ...) replaces the recipe outline
        const steps: StepLike[] = plan.steps.map((s) => ({ id: s.id, action: s.action, args: {}, wafer: s.id.includes(".") ? s.id.split(".")[0] : null }));
        set({ program: { ...p, steps }, plan, planKey: stepsKey({ recipe: p.name, slots, waferD }), highlights: planHighlights(plan, null) });
        rebuildTree();
        const tag = plan.cache?.hit ? " (cached)" : "";
        say(plan.ok ? "ok" : "warn", `Dry run ${plan.status.toUpperCase()}${tag}: ${recipeTag(plan)}${plan.steps.length} steps, ${Math.round(plan.est_total_s / 60)} min`);
        return plan;
      } catch (e) {
        fail(e, "Dry run");
        return null;
      } finally {
        set({ planBusy: false });
      }
    },

    async dryRunSteps(steps: SequenceStep[], name = "sequence"): Promise<PlanResult | null> {
      const errs = validator.validateSequence({ name, steps });
      if (errs.length) {
        say("error", "Sequence does not match the SW-ORC schema", errs);
        return null;
      }
      actions.setProgram({ kind: "sequence", name, steps });
      set({ planBusy: true });
      try {
        const plan = await api.planSteps(steps, false, get().timing);
        set({ plan, planKey: stepsKey(steps), highlights: planHighlights(plan, null) });
        rebuildTree();
        const bad = plan.steps.find((s) => s.status !== "ok");
        say(plan.ok ? "ok" : plan.status === "red" ? "error" : "warn", `Dry run ${plan.status.toUpperCase()}${bad ? `: first problem at step ${bad.index} (${bad.id})` : ""}`);
        if (bad) actions.selectStep(bad.index);
        return plan;
      } catch (e) {
        fail(e, "Dry run");
        return null;
      } finally {
        set({ planBusy: false });
      }
    },

    /** A free sequence may start only if exactly this list passed its dry run (SW-UI-R07); SW-ORC checks again. */
    canStartSequence(): boolean {
      const { program, plan, planKey } = get();
      return !!program && program.kind === "sequence" && !!plan && plan.ok && planKey === stepsKey(program.steps);
    },

    async startProgram(slots: number[], waferD: number): Promise<void> {
      const p = get().program;
      if (!p) return;
      try {
        const timing = get().timing;
        const seq = p.steps.map((s) => ({ id: s.id, action: s.action, args: s.args ?? {}, label: s.label }));
        const body = p.kind === "recipe" ? { recipe: p.name, version: p.version, cassette_slots: slots, wafer_d_mm: waferD, timing } : { steps: seq, timing };
        if (requestErrors("run-request", body)) return;
        set({ runSteps: {}, currentStep: null, perf: null });
        const r = p.kind === "recipe" ? await api.startRecipe(p.name, p.version, slots, waferD, timing) : await api.startSteps(seq, timing);
        set({ runId: r.run_id });
        say("ok", `Run ${r.run_id} started (${r.steps} steps)`);
        await actions.refreshStatus();
      } catch (e) {
        fail(e, "Start");
      }
    },

    async command(cmd: string): Promise<void> {
      try {
        const r = await api.command(cmd);
        say("info", `${cmd}: ${r.packml}`);
        await actions.refreshStatus();
      } catch (e) {
        fail(e, cmd);
      }
    },

    async setMode(mode: PackMLMode): Promise<void> {
      try {
        await api.setMode(mode);
        say("info", `Unit mode ${mode}`);
        await actions.refreshStatus();
      } catch (e) {
        fail(e, "Mode change");
      }
    },

    async manualAction(action: string, args: Record<string, unknown>): Promise<void> {
      const errs = validator.validateArgs(action, args);
      if (errs.length) {
        say("error", `${action}: arguments do not match the action schema`, errs);
        return;
      }
      try {
        const r = await api.manualAction(action, args);
        set({ plan: r.plan, highlights: planHighlights(r.plan, null), runId: r.run_id });
        say("ok", `${action} accepted after its dry run (run ${r.run_id})`);
      } catch (e) {
        if (e instanceof ApiError && typeof e.detail === "object" && e.detail !== null && "plan" in e.detail) {
          const plan = (e.detail as { plan: PlanResult }).plan;
          set({ plan, highlights: planHighlights(plan, null) });
        }
        fail(e, action);
      }
    },

    async simSpeed(speed: number): Promise<void> {
      try {
        await api.simSpeed(speed);
        say("info", `Simulation speed ${speed}x`);
      } catch (e) {
        fail(e, "Simulation speed");
      }
    },

    /** GET /timings, schema-checked; an unavailable timing is listed but never selectable (MCORE-261). */
    async loadTimings(): Promise<void> {
      try {
        const t = await api.timings();
        const errs = validator.hasDocument("timings") ? validator.validateDocument("timings", t) : [];
        if (errs.length) {
          say("warn", "Timings from the cell do not match the schema", errs);
          return;
        }
        const cur = t.timings.find((x) => x.name === get().timing && x.available) ? get().timing : t.default;
        set({ timings: t.timings, timing: cur });
      } catch (e) {
        fail(e, "Loading the arm timings");
      }
    },

    setTiming(name: string): void {
      const t = get().timings.find((x) => x.name === name);
      if (!t || !t.available) {
        say("error", `Timing '${name}' is not available`);
        return;
      }
      set({ timing: name });
    },

    /** The run's performance read-out, schema-checked (MCORE-261). */
    async loadPerformance(runId: string): Promise<OrcPerformance | null> {
      set({ perfBusy: true });
      try {
        const p = await api.performance(runId);
        const errs = validator.hasDocument("performance") ? validator.validateDocument("performance", p) : [];
        if (errs.length) {
          say("error", "Performance read-out does not match the SW-ORC schema", errs);
          return null;
        }
        set({ perf: p });
        return p;
      } catch (e) {
        fail(e, "Performance read-out");
        return null;
      } finally {
        set({ perfBusy: false });
      }
    },

    /** Load a recorded run into the 3D player (replay; nothing is sent to the cell). */
    async playRun(runId: string): Promise<boolean> {
      try {
        const tr = await api.trajectory(runId, PLAYBACK_FRAMES);
        const errs = validator.hasDocument("trajectory") ? validator.validateDocument("trajectory", tr) : [];
        if (errs.length) {
          say("error", "Trajectory does not match the SW-ORC schema", errs);
          return false;
        }
        if (tr.frames.length < 2) {
          say("warn", `Run ${runId} has no recorded trajectory (real runs and runs before MCORE-261 have none)`);
          return false;
        }
        cursor.load(bufferFrom(tr.frames as unknown as StateFrameData[]), { runId, label: runId });
        set({ playbackRunId: runId });
        say("info", `Playback of run ${runId}: ${tr.frames.length} frames, ${Math.round((tr.t1 ?? 0) - (tr.t0 ?? 0))} s of cell time`);
        return true;
      } catch (e) {
        fail(e, "Trajectory");
        return false;
      }
    },

    stopPlayback(): void {
      cursor.goLive();
      set({ playbackRunId: null });
    },

    setRunParams(slots: number[], waferD: number): void {
      set({ runParams: { slots, waferD } });
    },

    getPanels(): { left: boolean; right: boolean } {
      return get().panels;
    },

    setPanels(p: Partial<{ left: boolean; right: boolean }>): void {
      set({ panels: { ...get().panels, ...p } });
    },

    setStepThrough(on: boolean): void {
      set({ stepThrough: on });
    },

    /** Single step from Held: Unhold, then Hold as soon as the next step starts (the engine holds at its end). */
    async singleStep(): Promise<void> {
      set({ singleStep: true });
      await actions.command("Unhold");
    },

    toggleBreakpoint(id: string): void {
      const b = get().breakpoints;
      set({ breakpoints: b.includes(id) ? b.filter((x) => x !== id) : [...b, id] });
    },

    setWatch(w: WatchList): void {
      set({ watch: w });
    },

    dismiss(id: number): void {
      set({ messages: get().messages.filter((m) => m.id !== id) });
    },
  };

  return Object.assign(store, { actions });
}

/** "tv1 0.2.1 (upload): " for a recipe plan: which recipe SW-ORC planned is always said (MCORE-261). */
function recipeTag(plan: PlanResult): string {
  return plan.recipe ? `${plan.recipe.name} ${plan.recipe.version} (${plan.recipe.source}): ` : "";
}

export function programTitle(p: Program): string {
  return p.kind === "recipe" ? `${p.name} ${p.version ?? ""}`.trim() : p.name;
}

export type AppStore = ReturnType<typeof createAppStore>;
