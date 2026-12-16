// Canonical JSON (keys sorted at every level): the identity of a schema, so the app can tell whether a schema SW-ORC
// publishes is the one its validators were precompiled from (SW-UI-R11, R24; PM review round 1, Q3).
export function canonical(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  if (v !== null && typeof v === "object") {
    const o = v as Record<string, unknown>;
    return `{${Object.keys(o)
      .sort()
      .map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`)
      .join(",")}}`;
  }
  return JSON.stringify(v) ?? "null";
}
