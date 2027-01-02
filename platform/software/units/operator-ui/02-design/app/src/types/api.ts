// Response shapes of the SW-ORC API (design §10, platform/software/units/orchestrator/02-design/design.md) and the
// additive display endpoints of SW-UI design §9. The documents the app sends (sequence, recipe, graph) are the
// generated types in orc-schemas.generated.ts (SW-UI-R18); these are the engine's answers.
import type {
  OrcClearance,
  OrcPerfSummary,
  OrcPlanResult,
  OrcSequence,
  OrcShieldDecision,
  OrcShieldSummary,
  OrcStepPerf,
} from "./orc-schemas.generated";

/** Performance & runtime shield read-out (MCORE-261, MCORE-269): generated from SW-ORC schemas. */
export type {
  OrcClearance,
  OrcPerfSummary,
  OrcPerformance,
  OrcShieldDecision,
  OrcShieldSummary,
  OrcStepPerf,
  OrcTimingInfo,
  OrcTimings,
  OrcTrajectory,
} from "./orc-schemas.generated";

export type ShieldStatus = "pass" | "fallback" | "hold" | "idle";

/** Live runtime safety shield telemetry from `/api/v1/status`, `/api/v1/shield`, and `/api/v1/ws/state` (MCORE-269). */
export interface ShieldTelemetry {
  status: ShieldStatus;
  reason_code: string;
  detail: string;
  timing: string;
  policy_id: string | null;
  policy_stage: string | null;
  policy_version: string | null;
  clearance_margin_mm: number | null;
  slip_margin: number | null;
  eta_fric_max: number | null;
  tilt_deg: number | null;
  joint_margin_deg: number | null;
  sigma_min_m_rad: number | null;
  inference_ms: number | null;
  decisions: number;
  fallbacks: number;
  holds: number;
  safety_disclaimer?: string;
}

export type Role = "viewer" | "operator" | "engineer";
export type PackMLMode = "Production" | "Manual" | "Maintenance";
export type PackMLCommand = "Reset" | "Start" | "Stop" | "Hold" | "Unhold" | "Suspend" | "Unsuspend" | "Abort" | "Clear";
export type Status3 = "ok" | "amber" | "red";

export type SequenceStep = OrcSequence["steps"][number];

export interface LoginResponse {
  token: string;
  role: Role;
  expires: number;
}

export interface FieldError {
  path: string;
  reason: string;
}

export interface CellStatus {
  packml: { state: string; mode: PackMLMode; allowed_commands: string[] };
  safety: { state: string; inputs?: Record<string, boolean | string>; error?: string };
  simulated: boolean;
  t: number;
  run: { id: string; index: number; steps: number; state: string; error: unknown } | null;
  alarms: string[];
  twin_warnings: string[];
  /** named simulation exclusions in force (SW-ORC twin/exclusions.py) */
  twin_exclusions?: TwinExclusion[];
  /** live runtime safety shield and policy telemetry (MCORE-269) */
  shield?: ShieldTelemetry;
}

export interface TwinExclusion {
  name: string;
  finding: string;
  reason: string;
  removed_when: string;
  simulation_only: boolean;
  real_cell: string;
}

export interface ControlState {
  holder: string | null;
  you: boolean;
  pending_request_by: string | null;
}

export interface AcquireResult {
  granted?: boolean;
  holder?: string | null;
  pending?: boolean;
  [k: string]: unknown;
}

export interface ActionInfo {
  name: string;
  summary: string;
  category: string;
  schema: Record<string, unknown>;
  modes: PackMLMode[];
}

export interface RecipeInfo {
  name: string;
  version: string;
  title?: string;
  status?: string;
  sha256?: string;
  steps?: number;
  user?: boolean;
}

export interface RecipeDoc {
  name: string;
  version: string;
  sha256: string;
  recipe: {
    name: string;
    version: string;
    title?: string;
    start?: Array<{ id?: string; action: string; args?: Record<string, unknown>; label?: string }>;
    flow: Array<{ id?: string; action: string; args?: Record<string, unknown>; label?: string }>;
  };
}

export interface Violation {
  a: string;
  b: string;
  b_part: string;
  distance_mm: number;
  rule_mm: number;
  status: Status3;
  bound?: boolean;
}

export interface PlanMotion {
  path: string;
  status: Status3;
  joint_margin_deg: number;
  violations: Violation[];
  parts: string[];
  /** read-out (MCORE-261): tightest clearance to the cell and to the arm itself against the rule, paddle tilt */
  min_clearance?: OrcClearance | null;
  min_self?: OrcClearance | null;
  tilt_deg?: number | null;
  tilt_bound_deg?: number | null;
  /** per-motion runtime shield decision (MCORE-269) */
  shield?: OrcShieldDecision;
}

export interface PlanStep {
  index: number;
  id: string;
  action: string;
  status: Status3;
  errors: string[];
  motions: PlanMotion[];
  checks: string[];
  start_s: number;
  est_s?: number;
  perf?: OrcStepPerf;
}

export interface PlanCacheInfo {
  hit: boolean;
  key: string;
  source: string;
  fingerprint: string;
}

export interface PlanResult {
  ok: boolean;
  status: Status3;
  steps: PlanStep[];
  est_total_s: number;
  cache?: PlanCacheInfo;
  summary?: OrcPerfSummary;
  /** the arm timing the run will use (GET /timings; classic by default) */
  timing?: string;
  /** the recipe SW-ORC resolved for a recipe dry run: name, version, sha256, built-in or upload (MCORE-261) */
  recipe?: OrcPlanResult["recipe"];
  /** runtime safety shield summary over the dry-run preview (MCORE-269) */
  shield?: OrcShieldSummary;
}

export interface StateFrameData {
  t: number;
  seq: number;
  packml: { state: string; mode: PackMLMode };
  arm: {
    joints_deg: number[];
    tcp_mm: number[];
    tool: string | null;
    parked: boolean;
    moving: boolean;
    speed_class: string | null;
    fault: string | null;
    bodies?: Record<string, number[]>;
  };
  stages: { fine_mm: Record<string, number> | null; coarse_mm: Record<string, number> | null };
  stations: Record<string, number | string | null>;
  wafers: Record<string, string>;
  tools: Record<string, string>;
  alarms: string[];
  /** live runtime safety shield and policy telemetry (MCORE-269) */
  shield?: ShieldTelemetry;
  /** client side: performance.now() when the frame arrived (display-latency measurement, SW-UI-R05) */
  rx_ms?: number;
}

export interface StateFrame {
  type: "state";
  hz: number;
  data: StateFrameData;
}

export interface CellEvent {
  type: string;
  t?: number;
  data: Record<string, unknown>;
}

export interface SceneUnit {
  id: string;
  matrix: number[][];
  source: string | null;
  glb: string | null;
  mesh?: string | null;
  envelope?: { min: number[]; max: number[] } | null;
}

export interface ResolvedArticulation {
  unit: string;
  parts: string[];
  translate?: number[];
  rotate_y_deg?: number;
  pivot?: number[];
}

export interface TwinScene {
  frame: string;
  units: SceneUnit[];
  articulations: Record<string, unknown>;
  articulations_resolved?: Record<string, ResolvedArticulation>;
  tool_units: Record<string, { unit: string; at: string }>;
  rules: Record<string, number>;
  arm: { model: string; park_deg: number[] };
  warnings: string[];
  seats?: Record<string, { xyz: number[]; heading_deg: number }>;
  /** per tool: the flange pose at its parking place, to draw the tool model on the flange while coupled */
  tool_mounts?: Record<string, { unit: string; at: string; flange_at_park: number[] }>;
  /** parts modelled in the park pose that follow a moving body (B601-DM links, ARM-ATC changer) */
  rigid_followers?: {
    follow: Array<{ unit: string; parts: string[]; body: string; ref: number[] }>;
    hidden: Array<{ unit: string; parts: string[] }>;
  };
}

export interface ArmBody {
  kind: string;
  vertices: number[];
  faces: number[];
}

export interface ArmModel {
  joints: Array<{ name: string; limits_deg: [number, number]; soft_margin_deg: number }>;
  park_deg: number[];
  bodies: Record<string, ArmBody>;
}

export interface RunRow {
  id?: string;
  run_id?: string;
  recipe?: string;
  version?: string;
  mode?: string;
  operator?: string;
  simulated?: number | boolean;
  state?: string;
  started?: number;
  ended?: number | null;
  [k: string]: unknown;
}
