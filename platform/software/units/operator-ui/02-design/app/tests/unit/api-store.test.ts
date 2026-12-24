// The REST client and the store against a fake SW-ORC (the real one is exercised by the e2e suite).
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, OrcApi, parseErrorBody } from "@/lib/api";
import { createAppStore } from "@/state/store";
import type { SocketLike } from "@/lib/socket";
import type { PlanResult } from "@/types/api";

const SCHEMAS = resolve(__dirname, "../../../../../orchestrator/02-design/orc/mcore_orc/schemas");
const ACTIONS = JSON.parse(readFileSync(resolve(__dirname, "../../src/generated/actions.json"), "utf8")) as unknown[];
const schema = (n: string) => JSON.parse(readFileSync(resolve(SCHEMAS, `${n}.schema.json`), "utf8")) as unknown;

type Handler = (body: unknown, init: RequestInit) => [number, unknown];

function fakeFetch(routes: Record<string, Handler>) {
  const calls: Array<{ method: string; path: string; body: unknown; auth: string | null }> = [];
  const f = async (url: string, init: RequestInit = {}) => {
    const u = new URL(url, "http://cell");
    const method = init.method ?? "GET";
    const key = `${method} ${u.pathname.replace("/api/v1", "")}`;
    const body = typeof init.body === "string" ? (JSON.parse(init.body) as unknown) : init.body;
    const headers = (init.headers ?? {}) as Record<string, string>;
    calls.push({ method, path: u.pathname + u.search, body, auth: headers.Authorization ?? null });
    const h = routes[key];
    if (!h) return new Response(JSON.stringify({ detail: "Not Found" }), { status: 404 });
    const [status, payload] = h(body, init);
    return new Response(typeof payload === "string" ? payload : JSON.stringify(payload), { status });
  };
  return { f, calls };
}

const OK_PLAN: PlanResult = { ok: true, status: "ok", est_total_s: 60, steps: [{ index: 0, id: "W01.load", action: "transfer", status: "ok", errors: [], motions: [], checks: [], start_s: 0, est_s: 60 }] };
const RED_PLAN: PlanResult = {
  ok: false,
  status: "red",
  est_total_s: 5,
  steps: [
    {
      index: 0,
      id: "jog",
      action: "move_joints",
      status: "red",
      errors: [],
      checks: [],
      start_s: 0,
      motions: [{ path: "move_joints", status: "red", joint_margin_deg: 20, parts: [], violations: [{ a: "link4", b: "PRS-MFR", b_part: "tray", distance_mm: 0, rule_mm: 20, status: "red" }] }],
    },
  ],
};

const TIMINGS = {
  default: "classic",
  timings: [
    { name: "classic", description: "every segment at its speed-class cap", available: true, default: true },
    { name: "rl-policy", description: "trained speed controller; not available", available: false, default: false },
  ],
};

function routes(extra: Record<string, Handler> = {}): Record<string, Handler> {
  return {
    "POST /auth/login": (b) => ((b as { password: string }).password === "pw" ? [200, { token: "T", role: "operator", expires: 1 }] : [401, { detail: "bad username or password" }]),
    "POST /auth/logout": () => [200, { ok: true }],
    "GET /recipes": () => [200, { recipes: [{ name: "e2e-smoke", version: "0.1.0" }] }],
    "GET /recipes/e2e-smoke": () => [200, { name: "e2e-smoke", version: "0.1.0", sha256: "x", recipe: { name: "e2e-smoke", version: "0.1.0", flow: [{ id: "load", action: "transfer", args: {} }] } }],
    "GET /actions": () => [200, { actions: ACTIONS }],
    "GET /schemas": () => [200, { schemas: ["sequence", "graph"] }],
    "GET /schemas/sequence": () => [200, schema("sequence")],
    "GET /schemas/graph": () => [200, schema("graph")],
    "GET /status": () => [200, { packml: { state: "Idle", mode: "Manual", allowed_commands: ["Start", "Stop"] }, safety: { state: "ok", inputs: {} }, simulated: true, t: 0, run: null, alarms: [], twin_warnings: [] }],
    "GET /control": () => [200, { holder: "op", you: true, pending_request_by: null }],
    "POST /control/acquire": () => [200, { granted: false, pending: true, holder: "eng", retry_after_s: 10 }],
    "POST /control/release": () => [200, { ok: true }],
    "POST /control/respond": () => [200, { ok: true }],
    "POST /plan": (b) => [200, (b as { steps?: unknown[] }).steps ? RED_PLAN : OK_PLAN],
    "POST /runs": () => [200, { run_id: "r1", steps: 1 }],
    "POST /command": (b) => ((b as { command: string }).command === "Hold" ? [200, { packml: "Holding" }] : [409, { detail: "Start is not allowed in Stopped" }]),
    "POST /mode": () => [409, { detail: "development (Maintenance) mode needs the key switch in MAINT" }],
    "POST /manual/action": () => [409, { detail: { reason: "dry run failed", plan: RED_PLAN } }],
    "POST /sim/speed": () => [200, { speed: 5 }],
    "GET /twin/scene": () => [200, { frame: "", units: [], articulations: {}, tool_units: {}, rules: {}, arm: { model: "", park_deg: [] }, warnings: [] }],
    "GET /twin/arm": () => [200, { joints: [], park_deg: [], bodies: {} }],
    "GET /timings": () => [200, TIMINGS],
    ...extra,
  };
}

const sockets: Array<SocketLike & { url: string }> = [];
const socketFactory = (url: string) => {
  const s = { url, onopen: null, onmessage: null, onclose: null, onerror: null, close() {} } as SocketLike & { url: string };
  sockets.push(s);
  return s;
};

afterEach(() => {
  sockets.length = 0;
  vi.useRealTimers();
});

describe("parseErrorBody", () => {
  it("reads every FastAPI error shape", () => {
    expect(parseErrorBody(401, { detail: "login required" }).message).toBe("login required");
    const e = parseErrorBody(422, { detail: { errors: [{ path: "$.steps[0].args.from", reason: "bad" }] } });
    expect(e.errors).toEqual([{ path: "$.steps[0].args.from", reason: "bad" }]);
    expect(parseErrorBody(409, { detail: { reason: "dry run failed", plan: {} } }).message).toBe("dry run failed");
    const p = parseErrorBody(422, { detail: [{ loc: ["body", "wafer_d_mm"], msg: "less than 99.5" }] });
    expect(p.errors[0]).toEqual({ path: "wafer_d_mm", reason: "less than 99.5" });
    expect(parseErrorBody(500, undefined).message).toBe("HTTP 500");
    expect(parseErrorBody(500, { detail: { other: 1 } }).message).toBe("HTTP 500");
  });
});

describe("OrcApi", () => {
  it("sends the bearer token and JSON, parses errors, reports unreachable cells", async () => {
    const { f, calls } = fakeFetch(routes());
    const unauth = vi.fn();
    const api = new OrcApi({ base: "", fetch: f, onUnauthorized: unauth });
    await expect(api.login("op", "wrong")).rejects.toBeInstanceOf(ApiError);
    expect(unauth).not.toHaveBeenCalled(); // a failed login is not a lost session
    await api.login("op", "pw");
    await api.status();
    expect(calls.at(-1)?.auth).toBe("Bearer T");
    await expect(api.command("Start")).rejects.toMatchObject({ status: 409, message: "Start is not allowed in Stopped" });
    await api.simSpeed(5);
    expect(calls.at(-1)?.path).toBe("/api/v1/sim/speed?speed=5");
    const down = new OrcApi({ base: "", fetch: () => Promise.reject(new Error("ECONNREFUSED")) });
    await expect(down.health()).rejects.toMatchObject({ status: 0 });
    const api401 = new OrcApi({ base: "", fetch: fakeFetch({ "GET /status": () => [401, { detail: "login required" }] }).f, onUnauthorized: unauth });
    await expect(api401.status()).rejects.toMatchObject({ status: 401 });
    expect(unauth).toHaveBeenCalledOnce();
    await api.logout();
    expect(api.token).toBeNull();
  });
  it("covers the resources the app uses", async () => {
    const { f, calls } = fakeFetch(
      routes({
        "GET /health": () => [200, { ok: true, version: "0.1.0" }],
        "GET /stations": () => [200, { stations: {}, wafers: {}, tools: {} }],
        "POST /sequences/compile": () => [200, { steps: [] }],
        "POST /sequences/upload": () => [200, { kind: "script", steps: [] }],
        "GET /runs": () => [200, { runs: [] }],
        "GET /runs/r1": () => [200, { run: {}, steps: [] }],
        "GET /runs/r1/report": () => [200, "<html>report</html>"],
        "POST /runs/r1/resume": () => [200, {}],
        "GET /alarms": () => [200, { alarms: [] }],
        "POST /alarms/ack": () => [200, { ok: true }],
        "POST /manual/jog": () => [200, { run_id: "r2", plan: OK_PLAN }],
        "GET /bin": () => [200, "GLB"],
      }),
    );
    const api = new OrcApi({ base: "http://cell/", fetch: f });
    await api.health();
    await api.stations();
    await api.control();
    await api.acquire(true);
    await api.respond(false);
    await api.release();
    await api.schemas();
    await api.recipes();
    await api.recipe("e2e-smoke");
    await api.compile("script", "park");
    await api.upload("a.msl", "park");
    expect(calls.at(-1)?.body).toBeInstanceOf(FormData);
    await api.planRecipe("e2e-smoke", [1], 100);
    await api.startRecipe("e2e-smoke", "0.1.0", [1], 100);
    await api.startSteps([]);
    await api.runs();
    await api.run("r1");
    expect(await api.report("r1")).toBe("<html>report</html>");
    await api.resume("r1");
    await api.alarms();
    await api.ackAlarms();
    await api.jog([0, 0, 0, 0, 0, 0]);
    await api.scene();
    await api.arm();
    expect(new TextDecoder().decode(await api.binary("/bin"))).toBe("GLB");
    await expect(api.binary("/nope")).rejects.toMatchObject({ status: 404 });
    expect(api.url("/x")).toBe("http://cell/api/v1/x");
  });
});

describe("app store", () => {
  async function loggedIn(extra: Record<string, Handler> = {}) {
    vi.useFakeTimers();
    const { f, calls } = fakeFetch(routes(extra));
    const s = createAppStore({ restBase: "", fetch: f, socket: socketFactory, now: () => Date.now() }, "http://cell:8000");
    expect(await s.actions.login("op", "pw")).toBe(true);
    return { s, calls };
  }

  it("logs in, loads the catalogue and opens both sockets", async () => {
    const { s } = await loggedIn();
    const st = s.getState();
    expect(st.role).toBe("operator");
    expect(st.recipes[0]?.name).toBe("e2e-smoke");
    expect(s.actions.validator.hasDocument("sequence")).toBe(true);
    expect(sockets.map((x) => x.url)).toEqual(["ws://cell:8000/api/v1/ws/state?token=T&hz=30", "ws://cell:8000/api/v1/ws?token=T"]);
    expect(st.status?.packml.state).toBe("Idle");
    expect(st.control?.you).toBe(true);
    await s.actions.logout();
    expect(s.getState().token).toBeNull();
  });

  it("refuses a bad login with the reason", async () => {
    const { f } = fakeFetch(routes());
    const s = createAppStore({ restBase: "", fetch: f, socket: socketFactory }, "http://cell");
    expect(await s.actions.login("op", "nope")).toBe(false);
    expect(s.getState().messages.at(-1)?.text).toContain("bad username or password");
  });

  it("mirrors frames and step events, holds at breakpoints and in step-through", async () => {
    const { s, calls } = await loggedIn();
    s.actions.setProgram({ kind: "sequence", name: "q", steps: [{ id: "a", action: "park" }, { id: "b", action: "park" }, { id: "c", action: "park" }] });
    const frame = { type: "state", hz: 30, data: { t: 1, seq: 7, packml: { state: "Execute", mode: "Manual" }, arm: { joints_deg: [0, 0, 0, 0, 0, 0], tcp_mm: [0, 0, 0], tool: "fork", parked: true, moving: false, speed_class: null, fault: null }, stages: { fine_mm: null, coarse_mm: null }, stations: {}, wafers: {}, tools: {}, alarms: [] } };
    sockets[0]!.onmessage?.({ data: JSON.stringify(frame) });
    expect(s.getState().lastSeq).toBe(7);
    expect(s.actions.cursor.frame()?.seq).toBe(7);
    s.actions.toggleBreakpoint("b");
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "step", data: { index: 0, id: "a", state: "start" } }) });
    await vi.waitFor(() => expect(calls.some((c) => c.path.endsWith("/command") && (c.body as { command: string }).command === "Hold")).toBe(true));
    expect(s.getState().runSteps[0]).toBe("running");
    expect(s.getState().runClock).toEqual({ startT: 1, endT: null }); // run start on the cell clock (fix 1)
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "step", data: { index: 0, id: "a", state: "done" } }) });
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "step", data: { index: 1, id: "b", state: "refused" } }) });
    expect(s.getState().runSteps).toMatchObject({ 0: "done", 1: "refused" });
    s.actions.toggleBreakpoint("b");
    expect(s.getState().breakpoints).toEqual([]);
    const holds = () => calls.filter((c) => c.path.endsWith("/command")).length;
    const n = holds();
    s.actions.setStepThrough(true);
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "step", data: { index: 1, id: "b", state: "start" } }) });
    await vi.waitFor(() => expect(holds()).toBe(n + 1));
    s.actions.setStepThrough(false);
    await s.actions.singleStep(); // Unhold (refused by the fake: shown), then Hold on the next start
    expect(s.getState().singleStep).toBe(true);
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "step", data: { index: 2, id: "c", state: "start" } }) });
    expect(s.getState().singleStep).toBe(false);
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "alarm", data: { code: "ORC_X", message: "m" } }) });
    expect(s.getState().messages.some((m) => m.text.includes("ORC_X"))).toBe(true);
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "control", data: {} }) });
    sockets[1]!.onmessage?.({ data: JSON.stringify({ type: "step", data: { id: "no index" } }) });
    vi.advanceTimersByTime(1100);
    expect(s.getState().frameTick).toBeGreaterThan(0);
  });

  it("recipe dry run builds the scheduled tree; start uses the run parameters", async () => {
    const { s, calls } = await loggedIn();
    await s.actions.openRecipe("e2e-smoke", [1], 100);
    const st = s.getState();
    expect(st.plan?.ok).toBe(true);
    expect(st.tree?.children[0]?.label).toBe("Part operation W01");
    await s.actions.startProgram([1], 100);
    expect(calls.find((c) => c.path === "/api/v1/runs")?.body).toEqual({ recipe: "e2e-smoke", version: "0.1.0", cassette_slots: [1], wafer_d_mm: 100, timing: "classic" });
    expect(s.getState().runId).toBe("r1");
    s.actions.setRunParams([2, 3], 100.2);
    expect(s.getState().runParams).toEqual({ slots: [2, 3], waferD: 100.2 });
    await s.actions.openRecipe("missing", [1], 100);
    expect(s.getState().messages.at(-1)?.tone).toBe("error");
  });

  it("a sequence starts only after exactly its dry run passed (SW-UI-R07)", async () => {
    const { s } = await loggedIn({ "POST /plan": () => [200, { ...OK_PLAN, steps: [{ ...OK_PLAN.steps[0]!, id: "a" }] }] });
    const steps = [{ id: "a", action: "move_joints", args: { q_deg: [0, 0, 0, 0, 0, 0] } }];
    expect(s.actions.canStartSequence()).toBe(false);
    await s.actions.dryRunSteps(steps, "q");
    expect(s.actions.canStartSequence()).toBe(true);
    s.getState().program!.steps[0]!.args = { q_deg: [1, 0, 0, 0, 0, 0] }; // edited after the dry run
    expect(s.actions.canStartSequence()).toBe(false);
  });

  it("highlights a red dry run, refuses schema-invalid input before sending it", async () => {
    const { s, calls } = await loggedIn();
    const plan = await s.actions.dryRunSteps([{ id: "jog", action: "move_joints", args: { q_deg: [0, 40, 60, 0, 0, 0] } }], "jog");
    expect(plan?.status).toBe("red");
    expect(s.getState().highlights.parts.get("PRS-MFR/tray")).toBe("red");
    expect(s.getState().selectedStep).toBe(0);
    s.actions.selectStep(null);
    expect(s.getState().highlights.bodies.get("link4")).toBe("red");
    const n = calls.length;
    expect(await s.actions.dryRunSteps([{ action: "move_joints", args: { q_deg: [0] } }])).toBeNull();
    await s.actions.manualAction("move_joints", { q_deg: [0] });
    expect(calls.length).toBe(n); // nothing sent
    expect(s.getState().messages.at(-1)?.errors?.[0]?.path).toBe("$.args.q_deg");
  });

  it("shows SW-ORC refusals with their plan, mode and command errors", async () => {
    const { s } = await loggedIn();
    await s.actions.manualAction("move_joints", { q_deg: [0, 40, 60, 0, 0, 0] });
    expect(s.getState().plan?.status).toBe("red");
    expect(s.getState().messages.at(-1)?.text).toContain("dry run failed");
    await s.actions.setMode("Maintenance");
    expect(s.getState().messages.at(-1)?.text).toContain("key switch");
    await s.actions.command("Start");
    expect(s.getState().messages.at(-1)?.tone).toBe("error");
    await s.actions.command("Hold");
    expect(s.getState().messages.at(-1)?.text).toContain("Holding");
    await s.actions.simSpeed(5);
    await s.actions.loadTwin();
    expect(s.getState().twin).not.toBeNull();
  });

  it("control lock: request, release, answer; take-over countdown", async () => {
    let pending: string | null = null;
    const { s } = await loggedIn({ "GET /control": () => [200, { holder: "op", you: true, pending_request_by: pending }] });
    await s.actions.acquire(false);
    expect(s.getState().requestedControl).toBe(false); // we already hold it, cleared on refresh
    pending = "op2";
    await s.actions.refreshControl();
    expect(s.actions.takeoverSecondsLeft()).toBe(10);
    vi.advanceTimersByTime(4000);
    expect(s.actions.takeoverSecondsLeft()).toBe(6);
    await s.actions.respond(false);
    pending = null;
    await s.actions.refreshControl();
    expect(s.actions.takeoverSecondsLeft()).toBeNull();
    await s.actions.release();
  });

  it("acquire results: granted, forced, refused", async () => {
    const { s } = await loggedIn({ "POST /control/acquire": (b) => ((b as { force: boolean }).force ? [200, { granted: true, holder: "op", forced: true }] : [200, { granted: false, reason: "only an engineer may force a take-over" }]) });
    await s.actions.acquire(true);
    expect(s.getState().messages.some((m) => m.text.includes("forced"))).toBe(true);
    await s.actions.acquire(false);
    expect(s.getState().messages.at(-1)?.text).toContain("engineer");
    s.actions.setWorkspace("editor");
    s.actions.setTheme("dark");
    s.actions.setWatch({ name: "w", keys: ["a"] });
    s.actions.dismiss(s.getState().messages[0]!.id);
    expect(s.getState().workspace).toBe("editor");
  });

  it("logs out on a 401 from any request", async () => {
    let fail = false;
    const { s } = await loggedIn({ "GET /status": () => (fail ? [401, { detail: "login required" }] : [200, { packml: { state: "Idle", mode: "Manual", allowed_commands: [] }, safety: { state: "ok" }, simulated: true, t: 0, run: null, alarms: [], twin_warnings: [] }]) });
    fail = true;
    await s.actions.refreshStatus();
    await vi.waitFor(() => expect(s.getState().token).toBeNull());
    expect(s.getState().messages.at(-1)?.text).toContain("401");
  });
});

// MCORE-261: timing selector, performance read-out and playback of a recorded run, all schema-checked
const CLEAR = { a: "fork-tines", b: "CTS-SPN", b_part: "lid", distance_mm: 12.5, rule_mm: 10, slack_mm: 2.5, status: "ok", bound: false };
const STEP_PERF = { min_clearance: { ...CLEAR, path: "place CTS-SPN" }, min_self: null, tilt_deg: 4.2, tilt_bound_deg: 30, slip: null, slip_reason: "not modelled", amber: 0, red: 0 };
const PERF = {
  run_id: "r1", recipe: "e2e-smoke", version: "0.1.0", state: "Complete", slots: [1], simulated: true, timing: "classic",
  cycle_s: 1184.4, virtual_start_s: 0.6, virtual_end_s: 1185, plan_est_s: 1204.3, plan_status: "ok",
  summary: { status: "ok", amber_steps: 0, red_steps: 0, amber_motions: 0, red_motions: 0, min_clearance: { ...CLEAR, path: "place CTS-SPN", step: 3, step_id: "W01.to_cts" }, min_self: null, tilt_deg: 4.2, tilt_bound_deg: 30, tilt_step: 3, slip: null, slip_reason: "not modelled" },
  steps: [{ index: 3, id: "W01.to_cts", action: "transfer", wafer: "W01", t0: 100.4, t1: 140.9, duration_s: 40.5, result: "done", status: "ok", perf: STEP_PERF, motions: [{ path: "place CTS-SPN", status: "ok", joint_margin_deg: 20, min_clearance: CLEAR, min_self: null, tilt_deg: 4.2, tilt_bound_deg: 30 }] }],
  trajectory: { frames: 3, fps: 10 },
};
const bodies = { link2: Array.from({ length: 16 }, (_, i) => (i % 5 === 0 ? 1 : 0)) };
const frameAt = (t: number, j1: number) => ({ t, seq: Math.round(t), packml: { state: "Execute", mode: "Production" }, arm: { joints_deg: [j1, 0, 0, 0, 0, 0], tcp_mm: [0, 0, 0], tool: "fork", parked: false, moving: true, speed_class: "free", fault: null, bodies }, stages: {}, stations: {}, wafers: {}, tools: {}, alarms: [] });
const TRAJ = { run_id: "r1", fps: 10, frames_total: 3, t0: 0.6, t1: 1185, frames: [frameAt(0.6, 0), frameAt(500, 10), frameAt(1185, 20)] };

describe("performance read-out and playback (MCORE-261)", () => {
  async function loggedIn(extra: Record<string, Handler> = {}) {
    vi.useFakeTimers();
    const all = ["sequence", "graph", "timings", "performance", "trajectory", "plan-request", "run-request", "plan-result"];
    const sch: Record<string, Handler> = { "GET /schemas": () => [200, { schemas: all }] };
    for (const n of all) sch[`GET /schemas/${n}`] = () => [200, schema(n)];
    const { f, calls } = fakeFetch(routes({ ...sch, ...extra }));
    const s = createAppStore({ restBase: "", fetch: f, socket: socketFactory, now: () => Date.now() }, "http://cell:8000");
    expect(await s.actions.login("op", "pw")).toBe(true);
    return { s, calls };
  }

  it("loads the timings; classic is the default, an unavailable one is never selected", async () => {
    const { s, calls } = await loggedIn();
    expect(s.getState().timings.map((t) => t.name)).toEqual(["classic", "rl-policy"]);
    expect(s.getState().timing).toBe("classic");
    s.actions.setTiming("rl-policy");
    expect(s.getState().timing).toBe("classic");
    expect(s.getState().messages.at(-1)?.text).toContain("not available");
    await s.actions.openRecipe("e2e-smoke", [1], 100);
    expect(calls.find((c) => c.path === "/api/v1/plan")?.body).toMatchObject({ recipe: "e2e-smoke", timing: "classic" });
  });

  it("refuses a request body that fails its schema before sending it", async () => {
    const { s, calls } = await loggedIn();
    await s.actions.openRecipe("e2e-smoke", [9], 100);
    expect(calls.some((c) => c.path === "/api/v1/plan")).toBe(false);
    expect(s.getState().messages.at(-1)?.errors?.[0]?.path).toContain("cassette_slots");
  });

  it("reads the run's performance, refuses one that fails the schema", async () => {
    const { s } = await loggedIn({ "GET /runs/r1/performance": () => [200, PERF], "GET /runs/bad/performance": () => [200, { ...PERF, summary: { ...PERF.summary, slip: 0 } }] });
    const p = await s.actions.loadPerformance("r1");
    expect(p?.cycle_s).toBe(1184.4);
    expect(s.getState().perf?.summary.min_clearance?.slack_mm).toBe(2.5);
    expect(await s.actions.loadPerformance("bad")).toBeNull(); // slip must be null, never 0
    expect(s.getState().messages.at(-1)?.text).toContain("schema");
  });

  it("loads the read-out when the run ends", async () => {
    let state = "Execute";
    const { s } = await loggedIn({
      "GET /runs/r1/performance": () => [200, PERF],
      "GET /status": () => [200, { packml: { state, mode: "Production", allowed_commands: [] }, safety: { state: "ok", inputs: {} }, simulated: true, t: 1185, run: null, alarms: [], twin_warnings: [] }],
    });
    s.setState({ runId: "r1", runClock: { startT: 0.6, endT: null } });
    state = "Complete";
    await s.actions.refreshStatus();
    await vi.waitFor(() => expect(s.getState().perf?.run_id).toBe("r1"));
  });

  it("plays a recorded run in the player without touching the live buffer, then returns to live", async () => {
    const { s } = await loggedIn({ "GET /runs/r1/trajectory": () => [200, TRAJ], "GET /runs/none/trajectory": () => [200, { ...TRAJ, frames: [], frames_total: 0 }] });
    expect(await s.actions.playRun("none")).toBe(false);
    const ok = await s.actions.playRun("r1");
    expect(ok, JSON.stringify(s.getState().messages.at(-1))).toBe(true);
    const c = s.actions.cursor;
    expect(c.mode).toBe("replay");
    expect(c.playback?.runId).toBe("r1");
    expect(c.buffer().span()).toEqual([0.6, 1185]);
    expect(c.frame()?.arm.joints_deg[0]).toBe(0);
    c.playing = true;
    c.speed = 100;
    c.tick(5);
    expect(c.frame()?.arm.joints_deg[0]).toBe(10);
    s.actions.stopPlayback();
    expect(c.mode).toBe("live");
    expect(c.buffer()).toBe(s.actions.frames);
    expect(s.getState().playbackRunId).toBeNull();
  });
});

describe("read-out text (MCORE-261)", () => {
  it("names the unit and the part, not the twin's body key", async () => {
    const { pairText, clearanceText, tiltText } = await import("@/lib/perf");
    expect(pairText({ a: "wafer", b: "CTS-SPN|CTS-SPN.lid", b_part: "M07 lid", distance_mm: 11.24, rule_mm: 10, slack_mm: 1.24, status: "ok" })).toBe("wafer to CTS-SPN/M07 lid");
    expect(pairText({ a: "link3", b: "SELF", b_part: "link6", distance_mm: 6, rule_mm: 5, slack_mm: 1, status: "ok" })).toBe("link3 to link6");
    expect(clearanceText({ a: "x", b: "y", distance_mm: 5.04, rule_mm: 5, slack_mm: 0.04, status: "ok", bound: true })).toBe(">= 5.04 mm / rule 5 (+0.04)");
    expect(clearanceText(null)).toBe("-");
    expect(tiltText({ tilt_deg: 28.94, tilt_bound_deg: 30 })).toBe("28.9 / 30 deg");
    expect(tiltText({ tilt_deg: null })).toBe("-");
  });
});
