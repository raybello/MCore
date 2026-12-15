import { describe, expect, it } from "vitest";
import { graphDocument, graphToSteps, isToolChange, mslValue, sequenceDocument, stepsToGraph, stepsToMsl, type FlowEdge, type FlowNode } from "@/lib/sequence";

const n = (id: string, action?: string, type = "action"): FlowNode => ({ id, type, position: { x: 0, y: 0 }, data: action ? { action, args: { a: 1 } } : {} });
const e = (s: string, t: string): FlowEdge => ({ id: `${s}-${t}`, source: s, target: t });

describe("graphToSteps (mirror of SW-ORC from_graph)", () => {
  it("walks the chain from start", () => {
    const r = graphToSteps([n("start", undefined, "start"), n("b", "park"), n("a", "prealign")], [e("start", "a"), e("a", "b")]);
    expect(r.errors).toEqual([]);
    expect(r.steps.map((s) => s.action)).toEqual(["prealign", "park"]);
    expect(r.steps[0]).toMatchObject({ id: "a", label: "prealign", args: { a: 1 } });
  });
  it("needs exactly one start", () => {
    expect(graphToSteps([n("a", "park")], []).errors[0]?.reason).toContain("found 0");
    expect(graphToSteps([n("s1", undefined, "start"), n("s2", undefined, "start")], []).errors[0]?.reason).toContain("found 2");
  });
  it("refuses branches, unknown nodes, cycles, unconnected nodes and missing actions", () => {
    const s = n("start", undefined, "start");
    expect(graphToSteps([s, n("a", "park"), n("b", "park")], [e("start", "a"), e("start", "b")]).errors[0]?.reason).toContain("two outgoing");
    expect(graphToSteps([s], [e("start", "zz")]).errors[0]?.reason).toBe("edge to an unknown node");
    expect(graphToSteps([s, n("a", "park"), n("b", "park")], [e("start", "a"), e("a", "b"), e("b", "a")]).errors[0]?.reason).toBe("cycle");
    expect(graphToSteps([s, n("a", "park"), n("c", "park")], [e("start", "a")]).errors[0]?.reason).toContain("not connected to start: c");
    expect(graphToSteps([s, n("a")], [e("start", "a")]).errors[0]).toEqual({ path: "$.nodes[a].data.action", reason: "missing" });
    expect(graphToSteps([s], []).errors[0]?.reason).toContain("no steps");
  });
  it("sanitises ids like SW-ORC", () => {
    const r = graphToSteps([n("start", undefined, "start"), n("a b/c", "park")], [e("start", "a b/c")]);
    expect(r.steps[0]?.id).toBe("a_b_c");
  });
});

describe("stepsToGraph and documents", () => {
  it("round-trips a step list through the graph", () => {
    const steps = [
      { id: "x", action: "couple_tool", args: { tool: "fork" } },
      { id: "x", action: "park", args: {} },
    ];
    const g = stepsToGraph(steps);
    expect(g.nodes.map((x) => x.id)).toEqual(["start", "x", "x_2"]);
    const back = graphToSteps(g.nodes, g.edges);
    expect(back.steps.map((s) => s.action)).toEqual(["couple_tool", "park"]);
    const doc = graphDocument(g.nodes, g.edges);
    expect(doc.edges).toHaveLength(2);
    expect(sequenceDocument(back.steps, "s").name).toBe("s");
  });
  it("names steps without ids", () => {
    expect(stepsToGraph([{ action: "park" }]).nodes[1]?.id).toBe("n1");
  });
});

describe("MSL export (SW-ORC design §6.3 grammar)", () => {
  it("writes one action per line with key=value", () => {
    const t = stepsToMsl([
      { action: "transfer", args: { from: "WIO-CAS", slot: 1, to: "WIO-PAL" } },
      { action: "move_joints", args: { q_deg: [0, -75, -10.5, 70, 0, 0], speed: "corridor" } },
      { action: "set_io", args: { path: "led/scope/current_a", value: 0.2 } },
      { action: "wait", args: { s: 2 } },
    ]);
    const lines = t.trim().split("\n");
    expect(lines[0]?.startsWith("#")).toBe(true);
    expect(lines).toContain("transfer from=WIO-CAS slot=1 to=WIO-PAL");
    expect(lines).toContain("move_joints q_deg=[0, -75, -10.5, 70, 0, 0] speed=corridor");
    expect(lines).toContain('set_io path="led/scope/current_a" value=0.2');
  });
  it("quotes what is not an identifier and keeps booleans", () => {
    expect(mslValue("hello world")).toBe('"hello world"');
    expect(mslValue("true")).toBe('"true"');
    expect(mslValue(true)).toBe("true");
    expect(mslValue(false)).toBe("false");
    expect(() => mslValue(Number.NaN)).toThrow();
    expect(() => mslValue({ a: 1 })).toThrow();
  });
  it("knows the tool-change actions", () => {
    expect(isToolChange("couple_tool")).toBe(true);
    expect(isToolChange("dock_tool")).toBe(true);
    expect(isToolChange("transfer")).toBe(false);
  });
});
