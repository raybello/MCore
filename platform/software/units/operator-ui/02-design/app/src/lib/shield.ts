// Pure formatting and tone helpers for the Phase 7 runtime safety shield & policy telemetry (MCORE-269).
// Software shield only (not an IEC/UL 61010-1 safety function); ELC-PWR / SAF-HAZ interlocks stay independent.
import type { OrcShieldSummary, ShieldStatus, ShieldTelemetry } from "@/types/api";

export type ShieldTone = "ok" | "warn" | "error" | "neutral";

/** Map a shield status to the SW-UI token tone class suffix. */
export function shieldTone(status: ShieldStatus | undefined): ShieldTone {
  if (status === "pass") return "ok";
  if (status === "fallback") return "warn";
  if (status === "hold") return "error";
  return "neutral";
}

/** Upper-case status text shown alongside the Lucide icon (never colour alone, SW-UI-R17). */
export function shieldLabel(status: ShieldStatus | undefined): string {
  if (status === "pass") return "PASS";
  if (status === "fallback") return "FALLBACK";
  if (status === "hold") return "HOLD";
  return "IDLE";
}

/** Format active timing, policy version, and lifecycle stage for telemetry and dry-run previews. */
export function policyLabel(
  info: Pick<ShieldTelemetry | OrcShieldSummary, "timing" | "policy_id" | "policy_stage" | "policy_version"> | null | undefined,
): string {
  if (!info) return "classic (built-in)";
  const timing = info.timing || "classic";
  if (!info.policy_id) return timing === "classic" ? "classic (built-in)" : timing;
  const stage = info.policy_stage ? ` [${info.policy_stage}]` : "";
  return `${timing} · ${info.policy_id}${stage}`;
}

/** Format clearance slack to the tightest twin rule (`+12.40 mm` or `-0.50 mm`). */
export function clearanceMarginText(mm: number | null | undefined): string {
  if (mm === null || mm === undefined || !Number.isFinite(mm)) return "-";
  return `${mm >= 0 ? "+" : ""}${mm.toFixed(2)} mm`;
}

/** Format analytical Coulomb friction-cone slip margin (`1 - eta_fric`) and peak utilization `eta`. */
export function slipMarginText(slipMargin: number | null | undefined, etaFricMax?: number | null): string {
  if (slipMargin === null || slipMargin === undefined || !Number.isFinite(slipMargin)) return "- (no wafer)";
  const eta = etaFricMax !== null && etaFricMax !== undefined && Number.isFinite(etaFricMax) ? ` (eta ${etaFricMax.toFixed(2)})` : "";
  return `${(slipMargin * 100).toFixed(1)}%${eta}`;
}

/** Tone class for a live clearance or slip margin number. */
export function marginTone(value: number | null | undefined, warnThreshold: number): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "muted";
  if (value < 0) return "txt-red";
  if (value < warnThreshold) return "txt-amber";
  return "txt-ok";
}
