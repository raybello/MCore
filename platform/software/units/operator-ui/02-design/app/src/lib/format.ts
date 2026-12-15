// Readouts with frame and unit (SW-UI-R25): mm to 0.01 mm, deg to 0.01 deg.

export function mm(v: number | null | undefined): string {
  return v === null || v === undefined || !Number.isFinite(v) ? "-" : `${v.toFixed(2)} mm`;
}

export function deg(v: number | null | undefined): string {
  return v === null || v === undefined || !Number.isFinite(v) ? "-" : `${v.toFixed(2)} deg`;
}

export function seconds(v: number | null | undefined): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return "-";
  if (v < 60) return `${v.toFixed(1)} s`;
  const m = Math.floor(v / 60);
  const s = v - m * 60;
  if (m < 60) return `${m} min ${s.toFixed(0).padStart(2, "0")} s`;
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min`;
}

export function clock(v: number): string {
  const t = Math.max(0, v);
  const h = Math.floor(t / 3600);
  const m = Math.floor((t % 3600) / 60);
  const s = t % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${s.toFixed(1).padStart(4, "0")}`;
}

/** Fraction of a joint's range used, 0..1, and whether it is inside the soft margin (ICD-03 joint margin 10 deg). */
export function jointUse(q: number, lo: number, hi: number, marginDeg = 10): { frac: number; nearLimit: boolean } {
  const frac = hi > lo ? (q - lo) / (hi - lo) : 0;
  return { frac: Math.max(0, Math.min(1, frac)), nearLimit: q - lo < marginDeg || hi - q < marginDeg };
}
