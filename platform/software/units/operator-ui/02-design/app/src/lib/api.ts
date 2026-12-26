// REST client for SW-ORC design §10.2. SW-ORC is authoritative: every refusal is turned into an ApiError with the
// field paths and reasons the engine gave and shown as-is (SW-UI-R19); nothing is retried silently.
import type {
  AcquireResult,
  ActionInfo,
  ArmModel,
  CellStatus,
  ControlState,
  FieldError,
  LoginResponse,
  OrcPerformance,
  OrcTimings,
  OrcTrajectory,
  PackMLMode,
  PlanResult,
  RecipeDoc,
  RecipeInfo,
  RunRow,
  SequenceStep,
  TwinScene,
} from "@/types/api";

export const API_PREFIX = "/api/v1";

export class ApiError extends Error {
  readonly status: number;
  readonly errors: FieldError[];
  readonly detail: unknown;

  constructor(status: number, message: string, errors: FieldError[] = [], detail: unknown = undefined) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
    this.detail = detail;
  }
}

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

/** FastAPI error bodies: {detail: "text"}, {detail: {errors: [...]}}, {detail: {reason, plan}}, {detail: [{loc, msg}]}. */
export function parseErrorBody(status: number, body: unknown): ApiError {
  const detail = isRecord(body) ? body.detail : body;
  if (typeof detail === "string") return new ApiError(status, detail, [], detail);
  if (Array.isArray(detail)) {
    const errors = detail.filter(isRecord).map((d) => ({
      path: Array.isArray(d.loc) ? d.loc.filter((x) => x !== "body").join(".") : "$",
      reason: typeof d.msg === "string" ? d.msg : "invalid",
    }));
    return new ApiError(status, errors.map((e) => `${e.path}: ${e.reason}`).join("; ") || `HTTP ${status}`, errors, detail);
  }
  if (isRecord(detail)) {
    if (Array.isArray(detail.errors)) {
      const errors = detail.errors.filter(isRecord).map((e) => ({
        path: typeof e.path === "string" ? e.path : "$",
        reason: typeof e.reason === "string" ? e.reason : "invalid",
      }));
      return new ApiError(status, errors.map((e) => `${e.path}: ${e.reason}`).join("; "), errors, detail);
    }
    if (typeof detail.reason === "string") return new ApiError(status, detail.reason, [], detail);
  }
  return new ApiError(status, `HTTP ${status}`, [], detail);
}

export type FetchLike = (input: string, init?: RequestInit) => Promise<Response>;

export interface ApiOptions {
  /** REST base, e.g. "" for same origin (web build on the cell PC) or "app://mcore" (Electron proxy). */
  base: string;
  fetch?: FetchLike;
  onUnauthorized?: () => void;
}

export class OrcApi {
  private readonly base: string;
  private readonly fetchImpl: FetchLike;
  private readonly onUnauthorized: (() => void) | undefined;
  token: string | null = null;

  constructor(opts: ApiOptions) {
    this.base = opts.base.replace(/\/$/, "");
    this.fetchImpl = opts.fetch ?? ((i, init) => fetch(i, init));
    this.onUnauthorized = opts.onUnauthorized;
  }

  url(path: string): string {
    return `${this.base}${API_PREFIX}${path}`;
  }

  async request<T>(method: string, path: string, body?: unknown, raw = false): Promise<T> {
    const headers: Record<string, string> = {};
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    let payload: BodyInit | undefined;
    if (body instanceof FormData) payload = body;
    else if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      payload = JSON.stringify(body);
    }
    let res: Response;
    try {
      res = await this.fetchImpl(this.url(path), { method, headers, body: payload });
    } catch (e) {
      throw new ApiError(0, `cell not reachable: ${e instanceof Error ? e.message : String(e)}`);
    }
    if (!res.ok) {
      let parsed: unknown;
      try {
        parsed = await res.json();
      } catch {
        parsed = undefined;
      }
      if (res.status === 401 && path !== "/auth/login") this.onUnauthorized?.();
      throw parseErrorBody(res.status, parsed);
    }
    if (raw) return (await res.text()) as T;
    return (await res.json()) as T;
  }

  health() {
    return this.request<{ ok: boolean; version: string }>("GET", "/health");
  }
  async login(username: string, password: string, client = "mcore-operator-ui"): Promise<LoginResponse> {
    const r = await this.request<LoginResponse>("POST", "/auth/login", { username, password, client });
    this.token = r.token;
    return r;
  }
  async logout(): Promise<void> {
    try {
      await this.request("POST", "/auth/logout");
    } finally {
      this.token = null;
    }
  }
  status() {
    return this.request<CellStatus>("GET", "/status");
  }
  stations() {
    return this.request<{ stations: Record<string, unknown>; wafers: Record<string, string>; tools: Record<string, string> }>(
      "GET",
      "/stations",
    );
  }
  control() {
    return this.request<ControlState>("GET", "/control");
  }
  acquire(force = false) {
    return this.request<AcquireResult>("POST", "/control/acquire", { force });
  }
  respond(allow: boolean) {
    return this.request<Record<string, unknown>>("POST", "/control/respond", { allow });
  }
  release() {
    return this.request<{ ok: boolean }>("POST", "/control/release");
  }
  schemas() {
    return this.request<{ schemas: string[] }>("GET", "/schemas");
  }
  schema(name: string) {
    return this.request<Record<string, unknown>>("GET", `/schemas/${encodeURIComponent(name)}`);
  }
  actions() {
    return this.request<{ actions: ActionInfo[] }>("GET", "/actions");
  }
  recipes() {
    return this.request<{ recipes: RecipeInfo[] }>("GET", "/recipes");
  }
  recipe(name: string, version?: string) {
    return this.request<RecipeDoc>("GET", `/recipes/${encodeURIComponent(name)}${version ? `?version=${encodeURIComponent(version)}` : ""}`);
  }
  /** Save a recipe to the cell (POST /recipes, operator): SW-ORC checks it against the recipe schema and every step's action schema. */
  uploadRecipe(text: string, name = "recipe.yaml") {
    const fd = new FormData();
    fd.append("file", new Blob([text], { type: "application/yaml" }), name);
    return this.request<{ name: string; version: string; sha256: string }>("POST", "/recipes", fd);
  }
  compile(kind: "json" | "script" | "graph", source: unknown) {
    return this.request<{ steps: SequenceStep[] }>("POST", "/sequences/compile", { kind, source });
  }
  upload(name: string, text: string) {
    const fd = new FormData();
    fd.append("file", new Blob([text], { type: "text/plain" }), name);
    return this.request<{ kind: string; steps: SequenceStep[] }>("POST", "/sequences/upload", fd);
  }
  planSteps(steps: SequenceStep[], forceRecompute = false, timing?: string) {
    return this.request<PlanResult>("POST", "/plan", { steps, ...(forceRecompute ? { force_recompute: true } : {}), ...(timing ? { timing } : {}) });
  }
  /** Dry run of a recipe; `version` picks an upload (or the built-in's own version), absent = the built-in. */
  planRecipe(recipe: string, cassette_slots: number[], wafer_d_mm: number, forceRecompute = false, timing?: string, version?: string) {
    return this.request<PlanResult>("POST", "/plan", {
      recipe,
      ...(version ? { version } : {}),
      cassette_slots,
      wafer_d_mm,
      ...(forceRecompute ? { force_recompute: true } : {}),
      ...(timing ? { timing } : {}),
    });
  }
  startRecipe(recipe: string, version: string | undefined, cassette_slots: number[], wafer_d_mm: number, timing?: string) {
    return this.request<{ run_id: string; steps: number; recipe?: PlanResult["recipe"] }>("POST", "/runs", { recipe, version, cassette_slots, wafer_d_mm, ...(timing ? { timing } : {}) });
  }
  startSteps(steps: SequenceStep[], timing?: string) {
    return this.request<{ run_id: string; steps: number }>("POST", "/runs", { steps, ...(timing ? { timing } : {}) });
  }
  /** The arm timings (MCORE-261): classic is the default and, until the trained policy lands, the only working one. */
  timings() {
    return this.request<OrcTimings>("GET", "/timings");
  }
  /** A run's performance read-out (MCORE-261): virtual cycle time, tightest clearance per step (least slack to its rule), tilt, amber / red. */
  performance(id: string) {
    return this.request<OrcPerformance>("GET", `/runs/${encodeURIComponent(id)}/performance`);
  }
  /** A simulated run recorded on the virtual clock, as state frames for the 3D player (MCORE-261). */
  trajectory(id: string, maxFrames = 20000) {
    return this.request<OrcTrajectory>("GET", `/runs/${encodeURIComponent(id)}/trajectory?max_frames=${maxFrames}`);
  }
  runs() {
    return this.request<{ runs: RunRow[] }>("GET", "/runs");
  }
  run(id: string) {
    return this.request<{ run: RunRow; steps: Array<Record<string, unknown>> }>("GET", `/runs/${encodeURIComponent(id)}`);
  }
  report(id: string) {
    return this.request<string>("GET", `/runs/${encodeURIComponent(id)}/report`, undefined, true);
  }
  command(command: string) {
    return this.request<{ packml: string }>("POST", "/command", { command });
  }
  resume(id: string) {
    return this.request<Record<string, unknown>>("POST", `/runs/${encodeURIComponent(id)}/resume`);
  }
  setMode(mode: PackMLMode) {
    return this.request<{ mode: PackMLMode }>("POST", "/mode", { mode });
  }
  manualAction(action: string, args: Record<string, unknown>) {
    return this.request<{ run_id: string; plan: PlanResult }>("POST", "/manual/action", { action, args });
  }
  jog(q_deg: number[], speed: "free" | "corridor" | "final" = "corridor") {
    return this.request<{ run_id: string; plan: PlanResult }>("POST", "/manual/jog", {
      action: "move_joints",
      args: { q_deg, speed },
    });
  }
  alarms() {
    return this.request<{ alarms: Array<{ t: number; code: string; message: string; source: string; active: boolean }> }>(
      "GET",
      "/alarms",
    );
  }
  ackAlarms() {
    return this.request<{ ok: boolean }>("POST", "/alarms/ack");
  }
  scene() {
    return this.request<TwinScene>("GET", "/twin/scene");
  }
  arm() {
    return this.request<ArmModel>("GET", "/twin/arm");
  }
  simSpeed(speed: number) {
    return this.request<{ speed: number }>("POST", `/sim/speed?speed=${encodeURIComponent(String(speed))}`);
  }
  /** GET an authenticated binary (GLB, camera PNG). */
  async binary(path: string): Promise<ArrayBuffer> {
    const headers: Record<string, string> = {};
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    const res = await this.fetchImpl(`${this.base}${path}`, { headers });
    if (!res.ok) throw new ApiError(res.status, `HTTP ${res.status} for ${path}`);
    return res.arrayBuffer();
  }
}
