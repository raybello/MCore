// Recipe and sequence builder logic (SW-UI-R11, MCORE-261): recipe round trip, chain edits, connection rules,
// undo / redo. The shipped recipes tv1.yaml and e2e-smoke.yaml must open and export unchanged (canonical-equal).
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { parse } from "yaml";
import {
  History,
  START_ID,
  WAFER_ID,
  bumpPatch,
  chainOrder,
  connectionError,
  emptyGraph,
  emptyRecipe,
  fillPlaceholders,
  graphToRecipe,
  graphToSequenceSteps,
  insertAfter,
  moveNode,
  nodeToStep,
  parseRecipeText,
  recipeToGraph,
  recipeToYaml,
  removeEdges,
  removeNodes,
  sameRecipe,
  statusByNode,
  type BNode,
  type Graph,
} from "@/lib/builder";
import type { OrcRecipe } from "@/types/orc-schemas.generated";

const RECIPES = resolve(__dirname, "../../../../../orchestrator/02-design/orc/mcore_orc/recipes");
const text = (n: string) => readFileSync(resolve(RECIPES, `${n}.yaml`), "utf8");

function node(id: string, action = "wait", args: Record<string, unknown> = { s: 1 }): BNode {
  return { id, type: "action", position: { x: 0, y: 0 }, data: { action, args, label: id, meta: { id, hasArgs: true } } };
}

function ids(g: Graph): string[] {
  return chainOrder(g).order.map((n) => n.id);
}

describe("recipe round trip", () => {
  for (const name of ["tv1", "e2e-smoke"]) {
    it(`${name}.yaml opens and exports unchanged (canonical-equal, YAML and JSON)`, () => {
      const src = parseRecipeText(text(name));
      expect(src.ok).toBe(true);
      const { doc, graph } = recipeToGraph(src.data as OrcRecipe);
      const out = graphToRecipe(doc, graph);
      expect(out.errors).toEqual([]);
      expect(sameRecipe(out.recipe, src.data)).toBe(true);
      expect(sameRecipe(parse(recipeToYaml(out.recipe!)), src.data)).toBe(true);
      expect(sameRecipe(JSON.parse(JSON.stringify(out.recipe)), src.data)).toBe(true);
      // key order of the document is kept too
      expect(Object.keys(out.recipe!)).toEqual(Object.keys(src.data as object));
      // comments in the shipped YAML are reported, not dropped silently
      expect(src.notices.join(" ")).toContain("comments are not kept");
    });
  }

  it("keeps {slot} / @current placeholders, segment, pre, post and pipeline.interleave", () => {
    const r: OrcRecipe = {
      name: "rt",
      version: "1.0.0",
      pipeline: { interleave: true, park_slot: false },
      start: [{ id: "di", action: "di_check" }],
      flow: [
        { id: "load", action: "transfer", args: { from: "WIO-CAS", slot: "{slot}", to: "WIO-PAL" }, segment: "front", pre: ["door_closed"], post: ["wafer_on_pal"] },
        { action: "transfer", args: { from: "@current", to: "WIO-CAS" }, segment: "back2" },
        { id: "noargs", action: "prealign" },
        { id: "emptyargs", action: "prealign", args: {} },
      ],
    };
    const { doc, graph } = recipeToGraph(r);
    const out = graphToRecipe(doc, graph).recipe!;
    expect(sameRecipe(out, r)).toBe(true);
    expect("args" in out.flow[2]!).toBe(false);
    expect(out.flow[3]!.args).toEqual({});
  });

  it("puts start steps before the Per wafer node and flow steps after it", () => {
    const { graph } = recipeToGraph(parseRecipeText(text("e2e-smoke")).data as OrcRecipe);
    const order = ids(graph);
    expect(order[0]).toBe("di_check");
    expect(order[1]).toBe(WAFER_ID);
    expect(order[2]).toBe("load");
  });

  it("a recipe without start exports without start until a start step is added", () => {
    const r: OrcRecipe = { name: "ns", version: "1.0.0", flow: [{ action: "wait", args: { s: 1 } }] };
    const { doc, graph } = recipeToGraph(r);
    expect("start" in graphToRecipe(doc, graph).recipe!).toBe(false);
    const g2 = insertAfter(graph, node("di", "di_check", {}), START_ID);
    const out = graphToRecipe(doc, g2).recipe!;
    expect(out.start?.map((s) => s.action)).toEqual(["di_check"]);
    expect(Object.keys(out)).toEqual(["name", "version", "start", "flow"]);
  });

  it("refuses a disconnected Per wafer node", () => {
    const { doc, graph } = recipeToGraph({ name: "x1", version: "1.0.0", flow: [{ action: "park" }] });
    const g = removeEdges(graph, graph.edges.filter((e) => e.target === WAFER_ID).map((e) => e.id));
    expect(graphToRecipe(doc, g).errors[0]!.reason).toContain("not connected");
  });

  it("new recipe from scratch", () => {
    const doc = emptyRecipe("scratch");
    let g = emptyGraph("recipe");
    g = insertAfter(g, node("load", "transfer", { from: "WIO-CAS", slot: "{slot}", to: "WIO-PAL" }), null);
    g = insertAfter(g, node("back", "transfer", { from: "WIO-PAL", to: "WIO-CAS" }), null);
    const out = graphToRecipe(doc, g).recipe!;
    expect(out).toEqual({
      name: "scratch",
      version: "0.1.0",
      status: "draft",
      flow: [
        { id: "load", action: "transfer", args: { from: "WIO-CAS", slot: "{slot}", to: "WIO-PAL" } },
        { id: "back", action: "transfer", args: { from: "WIO-PAL", to: "WIO-CAS" } },
      ],
    });
  });
});

describe("parse", () => {
  it("reports YAML errors with the line and expands aliases with a notice", () => {
    const bad = parseRecipeText("name: x\nflow: [\n");
    expect(bad.ok).toBe(false);
    expect(bad.errors[0]!.reason).toMatch(/^YAML/);
    const al = parseRecipeText("name: a1\nversion: 1.0.0\nflow:\n  - &w {action: wait, args: {s: 1}}\n  - *w\n");
    expect(al.ok).toBe(true);
    expect((al.data as OrcRecipe).flow).toHaveLength(2);
    expect(al.notices.join(" ")).toContain("aliases are expanded");
  });
  it("YAML 1.1 values read as SW-ORC reads them, and strings that look like booleans are quoted on export", () => {
    const r = parseRecipeText("name: b1\nversion: 1.0.0\npipeline: {interleave: yes}\nflow:\n  - {action: wait, label: 'on', args: {s: 1}}\n");
    expect((r.data as OrcRecipe).pipeline?.interleave).toBe(true);
    const y = recipeToYaml(r.data as OrcRecipe);
    expect(parseRecipeText(y).data).toEqual(r.data);
    expect(y).toContain('"on"');
  });
  it("JSON is YAML: a JSON recipe opens with no notice", () => {
    const j = parseRecipeText(JSON.stringify({ name: "j1", version: "1.0.0", flow: [{ action: "park" }] }));
    expect(j.ok).toBe(true);
    expect(j.notices).toEqual([]);
  });
});

describe("chain edits", () => {
  const base = (): Graph => {
    let g = emptyGraph("sequence");
    for (const id of ["a", "b", "c"]) g = insertAfter(g, node(id), null);
    return g;
  };

  it("appends at the tail and inserts after the selected node", () => {
    const g = insertAfter(base(), node("x"), "a");
    expect(ids(g)).toEqual(["a", "x", "b", "c"]);
  });

  it("delete re-links the chain and never deletes Start or Per wafer", () => {
    expect(ids(removeNodes(base(), ["b"]))).toEqual(["a", "c"]);
    const g = removeNodes(base(), [START_ID]);
    expect(g.nodes.some((n) => n.id === START_ID)).toBe(true);
    const r = recipeToGraph({ name: "r1", version: "1.0.0", flow: [{ id: "p", action: "park" }] }).graph;
    expect(removeNodes(r, [WAFER_ID]).nodes.some((n) => n.id === WAFER_ID)).toBe(true);
  });

  it("move up and down swaps neighbours", () => {
    expect(ids(moveNode(base(), "c", -1))).toEqual(["a", "c", "b"]);
    expect(ids(moveNode(base(), "a", -1))).toEqual(["a", "b", "c"]);
    expect(ids(moveNode(base(), "a", 1))).toEqual(["b", "a", "c"]);
  });

  it("disconnect leaves the rest loose and validation names it", () => {
    const g = base();
    const cut = removeEdges(g, [g.edges.find((e) => e.source === "a")!.id]);
    expect(chainOrder(cut).errors[0]!.reason).toBe("nodes not connected to Start: b, c");
    expect(graphToSequenceSteps(cut).errors).toHaveLength(1);
  });

  it("sequence steps in chain order", () => {
    expect(graphToSequenceSteps(base()).steps.map((s) => s.id)).toEqual(["a", "b", "c"]);
    expect(graphToSequenceSteps(emptyGraph("sequence")).errors[0]!.reason).toContain("no steps");
  });
});

describe("connection rules", () => {
  const g = (): Graph => {
    let x = emptyGraph("sequence");
    x = insertAfter(x, node("a"), null);
    x = insertAfter(x, node("b"), null);
    return { nodes: [...x.nodes, node("loose")], edges: x.edges };
  };
  it("refuses self, into Start, branches, merges and cycles; allows a free tail to a loose node", () => {
    expect(connectionError(g(), "a", "a")).toContain("itself");
    expect(connectionError(g(), "loose", START_ID)).toContain("Start");
    expect(connectionError(g(), "a", "loose")).toContain("no branches");
    expect(connectionError(g(), "loose", "b")).toContain("previous step");
    expect(connectionError(g(), "b", "loose")).toBeNull();
    const cyc: Graph = { nodes: g().nodes, edges: [...g().edges, { id: "l", source: "loose", target: "x" }] };
    cyc.nodes.push(node("x"));
    expect(connectionError(cyc, "x", "loose")).toContain("cycle");
  });
  it("a cycle drawn anyway is reported by validation", () => {
    const x = g();
    x.edges.push({ id: "bad", source: "b", target: "a" });
    x.edges = x.edges.filter((e) => !(e.source === START_ID));
    x.edges.push({ id: "s", source: START_ID, target: "loose" });
    x.edges.push({ id: "l", source: "loose", target: "a" });
    expect(chainOrder(x).errors[0]!.reason).toContain("cycle");
  });
});

describe("misc", () => {
  it("placeholders filled as SW-ORC does for the schema check", () => {
    expect(fillPlaceholders({ slot: "{slot}", from: "@current", to: "X" })).toEqual({ slot: 1, from: "WIO-CAS", to: "X" });
  });
  it("bumpPatch", () => {
    expect(bumpPatch("0.2.0")).toBe("0.2.1");
    expect(bumpPatch("bad")).toBe("0.1.0");
  });
  it("plan status per node takes the worst wafer", () => {
    const { graph } = recipeToGraph({ name: "s1", version: "1.0.0", start: [{ id: "di", action: "di_check" }], flow: [{ id: "load", action: "park" }] });
    const m = statusByNode(graph, [
      { id: "di", status: "ok" },
      { id: "W01.load", status: "ok" },
      { id: "W02.load", status: "amber" },
    ]);
    expect(m.get("di")).toBe("ok");
    expect(m.get("load")).toBe("amber");
  });
  it("nodeToStep without meta keeps args", () => {
    expect(nodeToStep({ id: "n", position: { x: 0, y: 0 }, data: { action: "park", args: {} } })).toEqual({ action: "park", args: {} });
  });
  it("history undo / redo", () => {
    const h = new History<number>(2);
    expect(h.undo(0)).toBeNull();
    h.push(1);
    h.push(2);
    h.push(3); // limit 2: 1 dropped
    expect(h.undo(4)).toBe(3);
    expect(h.canRedo).toBe(true);
    expect(h.redo(3)).toBe(4);
    expect(h.undo(4)).toBe(3);
    expect(h.undo(3)).toBe(2);
    expect(h.undo(2)).toBeNull();
    h.push(9);
    expect(h.canRedo).toBe(false);
    h.clear();
    expect(h.canUndo).toBe(false);
  });
});

describe("errorList (regression: a plain-text SW-ORC refusal used to show no error in the panel)", () => {
  it("keeps field errors and turns a message-only refusal into one error", async () => {
    const { errorList } = await import("@/lib/builder");
    const { ApiError } = await import("@/lib/api");
    expect(errorList(new ApiError(409, "recipe tv1 0.2.0 is built in with other content; upload it under a new version"), "$")).toEqual([
      { path: "$", reason: "recipe tv1 0.2.0 is built in with other content; upload it under a new version" },
    ]);
    expect(errorList(new ApiError(422, "x", [{ path: "$.flow[0]", reason: "bad" }]), "$")).toEqual([{ path: "$.flow[0]", reason: "bad" }]);
    expect(errorList("boom", "file")).toEqual([{ path: "file", reason: "boom" }]);
  });
});
