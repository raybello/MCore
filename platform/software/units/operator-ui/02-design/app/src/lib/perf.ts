// Text of the performance read-out (MCORE-261, SW-ORC design 8.11): the app shows what SW-ORC measured, formatted.
import type { OrcClearance } from "@/types/api";

/** `12.40 mm / rule 10 (+2.40)`; the closest pair against its rule (MCORE-261). */
export function clearanceText(c: OrcClearance | null | undefined): string {
  if (!c) return "-";
  const lb = c.bound ? ">= " : "";
  return `${lb}${c.distance_mm.toFixed(2)} mm / rule ${c.rule_mm} (${c.slack_mm >= 0 ? "+" : ""}${c.slack_mm.toFixed(2)})`;
}

/** `wafer to CTS-SPN/M07 lid`: the twin's body key is "<unit>|<articulation or part group>"; the unit and the part name
 * are what the operator recognises (SELF pairs read "link3 to link6"). */
export function pairText(c: OrcClearance | null | undefined): string {
  if (!c) return "";
  if (c.b === "SELF") return `${c.a} to ${c.b_part}`;
  const unit = c.b.split("|")[0] ?? c.b;
  return `${c.a} to ${unit}${c.b_part ? `/${c.b_part}` : ""}`;
}

export function tiltText(p: { tilt_deg?: number | null; tilt_bound_deg?: number | null } | null | undefined): string {
  if (!p || p.tilt_deg === null || p.tilt_deg === undefined) return "-";
  return `${p.tilt_deg.toFixed(1)} / ${p.tilt_bound_deg ?? "-"} deg`;
}
