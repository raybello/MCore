// Sequences in three forms (SW-ORC design §6.3, SW-UI-R11): node graph (React Flow), JSON step list, MSL script.
// The app converts between them for editing and export; SW-ORC compiles them authoritatively (/sequences/compile).
import type { FieldError, SequenceStep } from "@/types/api";
import type { OrcGraph, OrcSequence } from "@/types/orc-schemas.generated";

export interface FlowNode {
  id: string;
  type?: string;
  position: { x: number; y: number };
  data: { action?: string; args?: Record<string, unknown>; label?: string };
}

export interface FlowEdge {
  id: string;
  source: string;
  target: string;
}

export const START_ID = "start";
const ROW = 96;

/** Mirror of the SW-ORC graph rules for instant feedback: one start, no branches, acyclic, all connected. */
export function graphToSteps(nodes: FlowNode[], edges: FlowEdge[]): { steps: SequenceStep[]; errors: FieldError[] } {
  const errors: FieldError[] = [];
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const starts = nodes.filter((n) => n.type === "start");
  if (starts.length !== 1) {
    errors.push({ path: "$.nodes", reason: `exactly one start node required, found ${starts.length}` });
    return { steps: [], errors };
  }
  const next = new Map<string, string>();
  edges.forEach((e, i) => {
    if (!byId.has(e.source) || !byId.has(e.target)) errors.push({ path: `$.edges[${i}]`, reason: "edge to an unknown node" });
    else if (next.has(e.source))
      errors.push({ path: `$.edges[${i}]`, reason: `node ${e.source} has two outgoing edges (no branches in rev 1)` });
    else next.set(e.source, e.target);
  });
  if (errors.length) return { steps: [], errors };
  const order: FlowNode[] = [];
  const seen = new Set<string>();
  let cur = starts[0]!.id;
  while (next.has(cur)) {
    cur = next.get(cur)!;
    if (seen.has(cur)) {
      errors.push({ path: `$.nodes[${cur}]`, reason: "cycle" });
      return { steps: [], errors };
    }
    seen.add(cur);
    order.push(byId.get(cur)!);
  }
  const unreachable = nodes.filter((n) => n.id !== starts[0]!.id && !seen.has(n.id)).map((n) => n.id);
  if (unreachable.length) errors.push({ path: "$.nodes", reason: `nodes not connected to start: ${unreachable.sort().join(", ")}` });
  const steps: SequenceStep[] = [];
  for (const n of order) {
    if (!n.data.action) {
      errors.push({ path: `$.nodes[${n.id}].data.action`, reason: "missing" });
      continue;
    }
    steps.push({
      id: n.id.replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 60),
      action: n.data.action,
      args: n.data.args ?? {},
      label: n.data.label ?? n.data.action,
    });
  }
  if (!errors.length && !steps.length) errors.push({ path: "$", reason: "graph has no steps after start" });
  return { steps, errors };
}

/** A vertical chain from a step list (import from JSON or MSL). */
export function stepsToGraph(steps: SequenceStep[]): { nodes: FlowNode[]; edges: FlowEdge[] } {
  const nodes: FlowNode[] = [{ id: START_ID, type: "start", position: { x: 0, y: 0 }, data: { label: "Start" } }];
  const edges: FlowEdge[] = [];
  let prev = START_ID;
  steps.forEach((s, i) => {
    const id = uniqueId(s.id ?? `n${i + 1}`, nodes);
    nodes.push({ id, type: "action", position: { x: 0, y: (i + 1) * ROW }, data: { action: s.action, args: { ...(s.args ?? {}) }, label: s.label ?? s.action } });
    edges.push({ id: `e-${prev}-${id}`, source: prev, target: id });
    prev = id;
  });
  return { nodes, edges };
}

function uniqueId(base: string, nodes: FlowNode[]): string {
  const clean = base.replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 60) || "n";
  let id = clean;
  let k = 2;
  while (nodes.some((n) => n.id === id)) id = `${clean}_${k++}`;
  return id;
}

export function graphDocument(nodes: FlowNode[], edges: FlowEdge[]): OrcGraph {
  return {
    nodes: nodes.map((n) => ({ id: n.id, type: n.type ?? "action", position: { ...n.position }, data: { ...n.data } })),
    edges: edges.map((e) => ({ id: e.id, source: e.source, target: e.target })),
  };
}

export function sequenceDocument(steps: SequenceStep[], name = "sequence"): OrcSequence {
  return { name, steps: steps.map((s) => ({ ...s, args: { ...(s.args ?? {}) } })) };
}

const IDENT = /^[A-Za-z][A-Za-z0-9_.:-]*$/;

export function mslValue(v: unknown): string {
  if (typeof v === "boolean") return v ? "true" : "false";
  if (typeof v === "number") {
    if (!Number.isFinite(v)) throw new Error(`MSL cannot hold ${v}`);
    return String(v);
  }
  if (typeof v === "string") return IDENT.test(v) && v !== "true" && v !== "false" ? v : JSON.stringify(v);
  if (Array.isArray(v)) return `[${v.map(mslValue).join(", ")}]`;
  throw new Error("MSL values are numbers, booleans, strings or flat lists");
}

/** MSL export (SW-ORC design §6.3 grammar): one action per line, key=value arguments. */
export function stepsToMsl(steps: SequenceStep[], title = "MCore sequence"): string {
  const lines = [`# ${title}`, "# exported by the MCore operator app (SW-UI); compile with POST /api/v1/sequences/compile"];
  for (const s of steps) {
    const args = Object.entries(s.args ?? {}).map(([k, v]) => `${k}=${mslValue(v)}`);
    lines.push([s.action, ...args].join(" "));
  }
  return `${lines.join("\n")}\n`;
}

/** Steps whose action changes the tool on the flange: shown as their own "Tool change" nodes (SW-UI-R09). */
export const TOOL_CHANGE_ACTIONS = new Set(["couple_tool", "dock_tool", "undock_tool"]);

export function isToolChange(action: string): boolean {
  return TOOL_CHANGE_ACTIONS.has(action);
}
