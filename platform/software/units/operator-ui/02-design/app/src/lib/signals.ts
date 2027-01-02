// Signals monitoring (SW-UI-R21): every value of the live state frame and the safety inputs of /status, grouped as the
// OLP tools group them (resource -> signal), with type, status and value; named watch lists; step breakpoints.
import type { CellStatus, StateFrameData } from "@/types/api";

export type SignalType = "Bool" | "Real" | "Int" | "String";
export type SignalStatus = "normal" | "alarm" | "unavailable";

export interface SignalRow {
  key: string;
  group: string;
  name: string;
  type: SignalType;
  value: string;
  raw: unknown;
  status: SignalStatus;
}

/** Safety inputs that are healthy when true; everything else in the safety group is healthy when false. */
const HEALTHY_TRUE = new Set([
  "arm_stop",
  "main_ok",
  "wet_permit",
  "arm_power",
  "heat_ok",
  "fault_mcb_a",
  "fault_mcb_b",
  "fault_mcb_c",
  "fault_arm",
  "estop_front",
  "estop_wet",
  "door_L",
  "door_R",
  "door_wet",
  "guard_lock_L",
  "guard_lock_R",
  "airflow",
]);

function typeOf(v: unknown): SignalType {
  if (typeof v === "boolean") return "Bool";
  if (typeof v === "number") return Number.isInteger(v) ? "Int" : "Real";
  return "String";
}

export function formatValue(v: unknown): string {
  if (v === null || v === undefined) return "-";
  if (typeof v === "number") return Number.isInteger(v) ? String(v) : v.toFixed(2);
  if (typeof v === "boolean") return v ? "true" : "false";
  if (Array.isArray(v)) return v.map(formatValue).join(", ");
  if (typeof v === "object") return JSON.stringify(v);
  return typeof v === "string" ? v : "-";
}

function row(group: string, name: string, raw: unknown, status: SignalStatus = "normal"): SignalRow {
  if (raw === "unavailable" || raw === "not_wired") status = "unavailable";
  return { key: `${group}/${name}`, group, name, type: typeOf(raw), value: formatValue(raw), raw, status };
}

export function signalRows(frame: StateFrameData | undefined, status: CellStatus | null): SignalRow[] {
  const rows: SignalRow[] = [];
  if (status) {
    for (const [k, v] of Object.entries(status.safety.inputs ?? {})) {
      const healthy = HEALTHY_TRUE.has(k) ? v === true : v === false;
      rows.push(row("Safety inputs (IOB)", k, v, healthy ? "normal" : "alarm"));
    }
    rows.push(row("Safety inputs (IOB)", "safety.state", status.safety.state, status.safety.state === "ok" ? "normal" : "alarm"));
  }
  if (frame) {
    rows.push(row("PackML", "UnitState", frame.packml.state), row("PackML", "UnitMode", frame.packml.mode));
    frame.arm.joints_deg.forEach((q, i) => rows.push(row("Arm (MotionDevice)", `J${i + 1}.ActualPosition_deg`, q)));
    (["x", "y", "z"] as const).forEach((a, i) => rows.push(row("Arm (MotionDevice)", `TCP.${a}_mm`, frame.arm.tcp_mm[i])));
    rows.push(
      row("Arm (MotionDevice)", "tool", frame.arm.tool),
      row("Arm (MotionDevice)", "parked", frame.arm.parked),
      row("Arm (MotionDevice)", "moving", frame.arm.moving),
      row("Arm (MotionDevice)", "speed_class", frame.arm.speed_class),
      row("Arm (MotionDevice)", "fault", frame.arm.fault, frame.arm.fault ? "alarm" : "normal"),
    );
    for (const [stage, pos] of Object.entries(frame.stages))
      for (const [ax, v] of Object.entries(pos ?? {})) rows.push(row("Stages", `${stage}.${ax}`, v));
    for (const [k, v] of Object.entries(frame.stations)) {
      const [unit, ...rest] = k.split(".");
      rows.push(row(`Station ${unit}`, rest.join(".") || k, v));
    }
    for (const [w, loc] of Object.entries(frame.wafers)) rows.push(row("Wafers (Product)", w, loc));
    for (const [t, loc] of Object.entries(frame.tools)) rows.push(row("Tools (Equipment/Tools)", t, loc));
  }
  const sh = frame?.shield ?? status?.shield;
  if (sh) {
    const shStatus: SignalStatus = sh.status === "hold" ? "alarm" : "normal";
    rows.push(
      row("Runtime Shield", "status", sh.status, shStatus),
      row("Runtime Shield", "reason_code", sh.reason_code, shStatus),
      row("Runtime Shield", "timing", sh.timing),
      row("Runtime Shield", "policy_id", sh.policy_id),
      row("Runtime Shield", "policy_stage", sh.policy_stage),
      row("Runtime Shield", "clearance_margin_mm", sh.clearance_margin_mm),
      row("Runtime Shield", "slip_margin", sh.slip_margin),
      row("Runtime Shield", "fallbacks", sh.fallbacks),
      row("Runtime Shield", "holds", sh.holds, sh.holds > 0 ? "alarm" : "normal"),
    );
  }
  return rows;
}

export interface WatchList {
  name: string;
  keys: string[];
}

export function toggleWatch(list: WatchList, key: string): WatchList {
  return { ...list, keys: list.keys.includes(key) ? list.keys.filter((k) => k !== key) : [...list.keys, key] };
}

export function filterRows(rows: SignalRow[], query: string, keys?: string[]): SignalRow[] {
  const q = query.trim().toLowerCase();
  return rows.filter((r) => (!keys || keys.includes(r.key)) && (!q || r.key.toLowerCase().includes(q)));
}

/**
 * Breakpoint = PackML Hold at the step boundary before the step (SW-ORC design §2.4). The engine holds after the
 * current step, so the app sends Hold when the step *before* a breakpoint starts (or when the breakpoint is step 0,
 * the run is not started). Returns the step index to hold before, or null.
 */
export function breakpointHit(startedIndex: number, stepIds: string[], breakpoints: Set<string>): number | null {
  const next = stepIds[startedIndex + 1];
  return next !== undefined && breakpoints.has(next) ? startedIndex + 1 : null;
}
