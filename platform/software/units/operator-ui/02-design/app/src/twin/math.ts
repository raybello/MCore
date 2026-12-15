// Pure pose math for the 3D twin (SW-UI-R05): row-major 4x4 matrices in the bench frame (mm, Z up), as SW-ORC sends
// them. Display only; the app never derives a safety decision from these.
import type { ResolvedArticulation, TwinScene } from "@/types/api";

export type Mat4 = number[]; // 16 numbers, row-major

export const IDENTITY: Mat4 = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

export function multiply(a: Mat4, b: Mat4): Mat4 {
  const out = new Array<number>(16).fill(0);
  for (let r = 0; r < 4; r++)
    for (let c = 0; c < 4; c++) {
      let s = 0;
      for (let k = 0; k < 4; k++) s += a[r * 4 + k]! * b[k * 4 + c]!;
      out[r * 4 + c] = s;
    }
  return out;
}

export function translation(x: number, y: number, z: number): Mat4 {
  return [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z, 0, 0, 0, 1];
}

export function rotZ(deg: number): Mat4 {
  const a = (deg * Math.PI) / 180;
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [c, -s, 0, 0, s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
}

export function rotY(deg: number): Mat4 {
  const a = (deg * Math.PI) / 180;
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [c, 0, s, 0, 0, 1, 0, 0, -s, 0, c, 0, 0, 0, 0, 1];
}

export function apply(m: Mat4, p: [number, number, number]): [number, number, number] {
  return [
    m[0]! * p[0] + m[1]! * p[1] + m[2]! * p[2] + m[3]!,
    m[4]! * p[0] + m[5]! * p[1] + m[6]! * p[2] + m[7]!,
    m[8]! * p[0] + m[9]! * p[1] + m[10]! * p[2] + m[11]!,
  ];
}

/**
 * Lid / shutter pose for a value 0 (closed, as exported) .. 1 (open); same rule as the SW-ORC twin
 * (validator.articulation_matrix): translate x value, or rotate about Y through the pivot by angle x value.
 */
export function articulationMatrix(a: ResolvedArticulation, value: number): Mat4 {
  const v = Math.max(0, Math.min(1, Number.isFinite(value) ? value : 0));
  if (a.rotate_y_deg !== undefined && a.pivot) {
    const [px, py, pz] = a.pivot as [number, number, number];
    return multiply(translation(px, py, pz), multiply(rotY(a.rotate_y_deg * v), translation(-px, -py, -pz)));
  }
  if (a.translate) {
    const [x = 0, y = 0, z = 0] = a.translate;
    return translation(x * v, y * v, z * v);
  }
  return IDENTITY;
}

/** Articulation values from the stream: `stations["CTS-SPN.lid"]` = 0..1, `stations["WET-EXH.shutter"]` = 0..1. */
export function articulationValues(stations: Record<string, number | string | null>, keys: string[]): Record<string, number> {
  const out: Record<string, number> = {};
  for (const k of keys) {
    const v = stations[k];
    out[k] = typeof v === "number" ? v : 0;
  }
  return out;
}

/** Wafer pose: on the paddle it follows the twin's wafer (or tines) body; on a seat it sits at the seat point. */
export function waferPose(location: string, seats: TwinScene["seats"], bodies: Record<string, number[]> | undefined): Mat4 | null {
  if (location === "PADDLE") return bodies?.wafer ?? bodies?.["fork-tines"] ?? null;
  const seat = seats?.[location];
  if (!seat) return null;
  const [x = 0, y = 0, z = 0] = seat.xyz;
  return multiply(translation(x, y, z), rotZ(seat.heading_deg));
}

/** Parked tool units are drawn only where the cell model has them (same rule as the twin's sync_tools). */
export function absentToolUnits(toolUnits: TwinScene["tool_units"], tools: Record<string, string>): Set<string> {
  const out = new Set<string>();
  for (const [name, tu] of Object.entries(toolUnits)) if (tools[name] !== undefined && tools[name] !== tu.at) out.add(tu.unit);
  return out;
}

/** Which articulation (if any) moves a given part of a unit. */
export function articulationIndex(arts: Record<string, ResolvedArticulation> | undefined): Map<string, string> {
  const m = new Map<string, string>();
  for (const [key, a] of Object.entries(arts ?? {})) for (const p of a.parts) m.set(`${a.unit}/${p}`, key);
  return m;
}

/** Camera presets in the bench frame (Z up), named as the reference tools name them. */
export type ViewName = "iso" | "front" | "top" | "right" | "left" | "back";

export function viewDirection(v: ViewName): [number, number, number] {
  switch (v) {
    case "front":
      return [0, -1, 0];
    case "back":
      return [0, 1, 0];
    case "top":
      return [0, -0.0001, 1];
    case "right":
      return [1, 0, 0];
    case "left":
      return [-1, 0, 0];
    default:
      return [0.62, -0.85, 0.72];
  }
}
