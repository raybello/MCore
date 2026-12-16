import { describe, expect, it } from "vitest";
import { buildActivities, flatten, productRows, recipeSteps } from "@/lib/activities";
import { failingPairs, firstProblemStep, highlightsFor, partKey, planHighlights, planSummary, stepsKey, unitOf, worse } from "@/lib/plan";
import type { PlanResult } from "@/types/api";

// Shape of a real SW-ORC dry run (move_joints into the rack, see design §8): red contact and amber below rule.
const PLAN: PlanResult = {
  ok: false,
  status: "red",
  est_total_s: 130,
  steps: [
    { index: 0, id: "fork", action: "couple_tool", status: "ok", errors: [], motions: [], checks: ["safety_ok"], start_s: 0, est_s: 10 },
    {
      index: 1,
      id: "jog",
      action: "move_joints",
      status: "red",
      errors: [],
      checks: [],
      start_s: 10,
      est_s: 60,
      motions: [
        {
          path: "move_joints",
          status: "red",
          joint_margin_deg: 30,
          parts: [],
          violations: [
            { a: "fork-tines", b: "ARM-RCK", b_part: "RCK-S01 base plate E (s5)", distance_mm: 1.11, rule_mm: 20, status: "amber" },
            { a: "fork-tines", b: "PRS-T2P", b_part: "PRS-T2P envelope", distance_mm: 0, rule_mm: 20, status: "red" },
            { a: "link6", b: "WET-EXH|WET-EXH.shutter", b_part: "shutter", distance_mm: 16.4, rule_mm: 20, status: "amber" },
            { a: "link6", b: "ARM-RCK", b_part: "RCK-S01 base plate E (s5)", distance_mm: -0.5, rule_mm: 20, status: "red" },
            { a: "link5", b: "CTS-SPN", b_part: "ok part", distance_mm: 40, rule_mm: 20, status: "ok" },
            { a: "link2", b: "SELF", b_part: "link6", distance_mm: 0, rule_mm: 5, status: "red" },
          ],
        },
      ],
    },
    { index: 2, id: "park", action: "park", status: "amber", errors: [], motions: [], checks: [], start_s: 70, est_s: 60 },
  ],
};

describe("plan highlights (SW-UI-R08)", () => {
  it("red wins over amber per part and per body", () => {
    const h = highlightsFor(PLAN.steps);
    expect(h.parts.get("ARM-RCK/RCK-S01 base plate E (s5)")).toBe("red");
    expect(h.parts.get("PRS-T2P/PRS-T2P envelope")).toBe("red");
    expect(h.parts.get("WET-EXH/shutter")).toBe("amber");
    expect(h.parts.has("CTS-SPN/ok part")).toBe(false);
    expect(h.bodies.get("fork-tines")).toBe("red");
    expect(h.bodies.get("link6")).toBe("red");
    expect(h.bodies.get("link2")).toBe("red"); // self-collision: both links of the pair
    expect(h.parts.has("SELF/link6")).toBe(false);
  });
  it("per selected step", () => {
    expect(planHighlights(PLAN, 0).parts.size).toBe(0);
    expect(planHighlights(PLAN, 1).parts.size).toBe(3);
    expect(planHighlights(PLAN, 1).bodies.size).toBe(3);
    expect(planHighlights(null, null).parts.size).toBe(0);
    expect(planHighlights(PLAN, null).bodies.size).toBe(3);
  });
  it("lists failing pairs worst first", () => {
    const rows = failingPairs(PLAN);
    expect(rows[0]).toMatchObject({ status: "red", distance_mm: -0.5, a: "link6" });
    expect(rows.find((r) => r.a === "link2")).toMatchObject({ b: "self", part: "link6" });
    expect(rows.at(-1)?.status).toBe("amber");
    expect(rows.every((r) => r.status !== "ok")).toBe(true);
    expect(failingPairs(PLAN, 0)).toEqual([]);
    expect(failingPairs(null)).toEqual([]);
  });
  it("helpers", () => {
    expect(unitOf("WET-EXH|WET-EXH.shutter")).toBe("WET-EXH");
    expect(partKey({ b: "A|x", b_part: "p" })).toBe("A/p");
    expect(worse("ok", "amber")).toBe("amber");
    expect(worse("red", "amber")).toBe("red");
    expect(firstProblemStep(PLAN)?.index).toBe(1);
    expect(firstProblemStep(null)).toBeNull();
    expect(planSummary(PLAN)).toEqual({ ok: 1, amber: 1, red: 1, minutes: 2.2 });
  });
  it("keys a step list stably", () => {
    const a = [{ action: "park", args: {} }];
    expect(stepsKey(a)).toBe(stepsKey([{ action: "park", args: {} }]));
    expect(stepsKey(a)).not.toBe(stepsKey([{ action: "park", args: { x: 1 } }]));
  });
});

describe("activities tree (SW-UI-R09)", () => {
  const steps = [
    { id: "di_check", action: "di_check", wafer: null },
    { id: "W01.load", action: "transfer", args: { from: "WIO-CAS", to: "WIO-PAL" }, wafer: "W01" },
    { id: "W01.tc", action: "couple_tool", args: { tool: "scribe" }, wafer: "W01" },
    { id: "W01.scribe", action: "scribe", args: { tiles: [1, 2] }, wafer: "W01" },
    { id: "W02.load", action: "transfer", wafer: "W02" },
    { id: "W01.unload", action: "transfer", wafer: "W01" },
  ];
  it("groups per wafer, puts tool changes as nodes with the operations under them", () => {
    const t = buildActivities("tv1 0.1.0", steps, PLAN.steps);
    expect(t.children.map((c) => c.label)).toEqual(["Cell operation", "Part operation W01", "Part operation W02"]);
    const w1 = t.children[1]!;
    expect(w1.children.map((c) => c.kind)).toEqual(["step", "toolchange", "step"]); // W01.unload comes after W02 interleaves
    expect(w1.children[1]?.label).toBe("Tool change.1 (scribe)");
    expect(w1.children[1]?.children.map((c) => c.label)).toEqual(["scribe"]);
    expect(w1.children[0]?.detail).toBe("transfer from=WIO-CAS to=WIO-PAL");
  });
  it("rolls statuses up (red wins)", () => {
    const t = buildActivities("p", steps, PLAN.steps);
    expect(t.status).toBe("red");
    expect(t.children[0]?.status).toBe("ok");
    expect(flatten(t).filter((n) => n.stepIndex !== undefined)).toHaveLength(6);
  });
  it("leaves status unset without a plan", () => {
    expect(buildActivities("p", steps).status).toBeUndefined();
  });
  it("product rows and recipe outline", () => {
    expect(productRows({ W02: "PADDLE", W01: "WIO-CAS:1" })).toEqual([
      { id: "W01", location: "WIO-CAS:1" },
      { id: "W02", location: "PADDLE" },
    ]);
    const r = recipeSteps({ start: [{ action: "di_check" }], flow: [{ action: "prealign" }] });
    expect(r.map((s) => s.wafer)).toEqual([null, "W01"]);
    expect(recipeSteps({ flow: [{ action: "park" }] })).toHaveLength(1);
  });
});
