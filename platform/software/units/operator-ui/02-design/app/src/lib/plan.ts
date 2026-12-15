// Turn a SW-ORC dry-run result (POST /plan, SW-ORC-R29) into what the app highlights (SW-UI-R08): the worst status
// per step, per static part ("UNIT/part") and per moving body (link4, fork-tines, wafer). Red wins over amber.
import type { PlanResult, PlanStep, Status3, Violation } from "@/types/api";

export const RANK: Record<Status3, number> = { ok: 0, amber: 1, red: 2 };

export function worse(a: Status3, b: Status3): Status3 {
  return RANK[b] > RANK[a] ? b : a;
}

export interface Highlights {
  /** key "UNIT/part name", as the twin names it (articulated parts: "UNIT|articulation/part") */
  parts: Map<string, Status3>;
  /** moving bodies of the arm and tool: link1..link6, tool-fork, fork-neck, fork-tines, wafer */
  bodies: Map<string, Status3>;
}

/** "WET-EXH|WET-EXH.shutter" -> "WET-EXH" (the unit the part belongs to). */
export function unitOf(b: string): string {
  return b.split("|")[0] ?? b;
}

/** A self-collision pair: b = "SELF", b_part = the other moving body. */
export function isSelf(v: Pick<Violation, "b">): boolean {
  return v.b === "SELF";
}

export function partKey(v: Pick<Violation, "b" | "b_part">): string {
  return `${unitOf(v.b)}/${v.b_part}`;
}

export function highlightsFor(steps: PlanStep[]): Highlights {
  const parts = new Map<string, Status3>();
  const bodies = new Map<string, Status3>();
  for (const s of steps) {
    for (const m of s.motions) {
      for (const v of m.violations) {
        if (v.status === "ok") continue;
        bodies.set(v.a, worse(bodies.get(v.a) ?? "ok", v.status));
        if (isSelf(v)) {
          // arm self-collision (SW-ORC-R37): both bodies of the pair are arm links / tool bodies
          bodies.set(v.b_part, worse(bodies.get(v.b_part) ?? "ok", v.status));
          continue;
        }
        const k = partKey(v);
        parts.set(k, worse(parts.get(k) ?? "ok", v.status));
      }
    }
  }
  return { parts, bodies };
}

/** Highlights for one selected step, or for the whole plan when none is selected. */
export function planHighlights(plan: PlanResult | null, stepIndex: number | null): Highlights {
  if (!plan) return { parts: new Map(), bodies: new Map() };
  const steps = stepIndex === null ? plan.steps : plan.steps.filter((s) => s.index === stepIndex);
  return highlightsFor(steps);
}

export interface PairRow {
  step: number;
  stepId: string;
  motion: string;
  a: string;
  b: string;
  part: string;
  distance_mm: number;
  rule_mm: number;
  status: Status3;
}

/** The failing pairs with distance and rule, worst first (SW-UI-R08). */
export function failingPairs(plan: PlanResult | null, stepIndex: number | null = null): PairRow[] {
  if (!plan) return [];
  const rows: PairRow[] = [];
  for (const s of plan.steps) {
    if (stepIndex !== null && s.index !== stepIndex) continue;
    for (const m of s.motions)
      for (const v of m.violations)
        if (v.status !== "ok")
          rows.push({ step: s.index, stepId: s.id, motion: m.path, a: v.a, b: isSelf(v) ? "self" : unitOf(v.b), part: v.b_part, distance_mm: v.distance_mm, rule_mm: v.rule_mm, status: v.status });
  }
  return rows.sort((x, y) => RANK[y.status] - RANK[x.status] || x.distance_mm - y.distance_mm);
}

export function firstProblemStep(plan: PlanResult | null): PlanStep | null {
  return plan?.steps.find((s) => s.status !== "ok") ?? null;
}

export function planSummary(plan: PlanResult): { ok: number; amber: number; red: number; minutes: number } {
  const c = { ok: 0, amber: 0, red: 0 };
  for (const s of plan.steps) c[s.status] += 1;
  return { ...c, minutes: Math.round((plan.est_total_s / 60) * 10) / 10 };
}

/** A stable hash of a step list, so "Start" is enabled only for exactly the list that passed its dry run (SW-UI-R07). */
export function stepsKey(steps: unknown): string {
  const s = JSON.stringify(steps);
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return `${s.length}:${(h >>> 0).toString(16)}`;
}
