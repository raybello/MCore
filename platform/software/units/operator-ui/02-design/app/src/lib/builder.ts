// Recipe and sequence builder (SW-UI-R11, MCORE-261): the pure logic behind the React Flow canvas, so it is unit
// tested without a browser. A document is one chain of nodes from Start (no branches in rev 1, SW-ORC design 6.3).
//
// * Sequence: Start -> action nodes (a free step list, compiled by SW-ORC /sequences/compile).
// * Recipe: Start -> the `start` steps (once per run) -> the "Per wafer" marker -> the `flow` steps (per wafer). The
//   recipe's other fields (name, version, title, pipeline, sources, ...) live in the document header. Each step keeps
//   every field it was opened with (id, label, args with "{slot}" / "@current" placeholders, segment, pre, post), so
//   a recipe opened and exported unchanged is canonical-equal to the source. SW-ORC validates and schedules it; the
//   builder never expands or runs anything itself.
import { parseDocument, stringify, visit } from "yaml";
import type { FieldError, SequenceStep, Status3 } from "@/types/api";
import type { OrcRecipe } from "@/types/orc-schemas.generated";
import { canonical } from "./canonical";

export const START_ID = "start";
export const WAFER_ID = "per_wafer";
const ROW = 96;

export type RecipeStep = OrcRecipe["flow"][number];
export type Segment = NonNullable<RecipeStep["segment"]>;
export const SEGMENTS: Segment[] = ["front", "mid", "back1", "back2"];

/** What a node keeps of its recipe step besides action and args (exported as it was opened). */
export interface StepMeta {
  id?: string;
  label?: string;
  segment?: Segment;
  pre?: string[];
  post?: string[];
  /** the step had an `args` key (an empty `args: {}` and no args are both kept as opened) */
  hasArgs: boolean;
}

export interface BNodeData {
  action?: string;
  args?: Record<string, unknown>;
  label?: string;
  meta?: StepMeta;
  [k: string]: unknown;
}

export interface BNode {
  id: string;
  type?: string; // "start" | "wafer" | "action"
  position: { x: number; y: number };
  data: BNodeData;
  deletable?: boolean;
}

export interface BEdge {
  id: string;
  source: string;
  target: string;
}

export interface Graph {
  nodes: BNode[];
  edges: BEdge[];
}

/** The recipe without its step lists; key order kept so the export reads like the source. */
export type RecipeHeader = Omit<OrcRecipe, "flow" | "start"> & { [k: string]: unknown };

export interface RecipeDocState {
  header: RecipeHeader;
  /** keys of the source document in order, with "start" / "flow" where they were */
  keys: string[];
  /** the source had a `start` key */
  hadStart: boolean;
}

/** Fields the node view shows but does not edit: kept unchanged, listed as read-only in the Recipe panel. */
export const READ_ONLY_FIELDS = ["description", "sources", "signed_by", "signed_date", "data", "spc", "materials"] as const;

export function isProtected(n: { type?: string }): boolean {
  return n.type === "start" || n.type === "wafer";
}

function safeId(base: string): string {
  return base.replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 40) || "n";
}

export function uniqueId(base: string, taken: Iterable<string>): string {
  const have = new Set(taken);
  const clean = safeId(base);
  let id = clean;
  let k = 2;
  while (have.has(id)) id = `${clean.slice(0, 36)}_${k++}`;
  return id;
}

function startNode(): BNode {
  return { id: START_ID, type: "start", position: { x: 0, y: 0 }, data: { label: "Start" }, deletable: false };
}

function waferNode(y: number): BNode {
  return { id: WAFER_ID, type: "wafer", position: { x: 0, y }, data: { label: "Per wafer" }, deletable: false };
}

function stepNode(s: RecipeStep, id: string, y: number): BNode {
  const meta: StepMeta = { hasArgs: s.args !== undefined };
  if (s.id !== undefined) meta.id = s.id;
  if (s.label !== undefined) meta.label = s.label;
  if (s.segment !== undefined) meta.segment = s.segment;
  if (s.pre !== undefined) meta.pre = [...s.pre];
  if (s.post !== undefined) meta.post = [...s.post];
  return {
    id,
    type: "action",
    position: { x: 0, y },
    data: { action: s.action, args: structuredClone(s.args ?? {}), label: s.label ?? s.id ?? s.action, meta },
  };
}

/** A vertical chain: Start, then the nodes in order. */
function chain(nodes: BNode[]): Graph {
  const all = [startNode(), ...nodes];
  all.forEach((n, i) => (n.position = { x: 0, y: i * ROW }));
  const edges: BEdge[] = [];
  for (let i = 1; i < all.length; i++) edges.push({ id: `e-${all[i - 1]!.id}-${all[i]!.id}`, source: all[i - 1]!.id, target: all[i]!.id });
  return { nodes: all, edges };
}

/** An empty document: Start only (sequence) or Start and the Per wafer marker (recipe). */
export function emptyGraph(kind: "sequence" | "recipe"): Graph {
  return chain(kind === "recipe" ? [waferNode(0)] : []);
}

export function emptyRecipe(name = "new-recipe"): RecipeDocState {
  return { header: { name, version: "0.1.0", status: "draft" }, keys: ["name", "version", "status", "start", "flow"], hadStart: false };
}

/** Open a recipe: one node per start and flow step, the Per wafer marker between them. */
export function recipeToGraph(doc: OrcRecipe): { doc: RecipeDocState; graph: Graph } {
  const taken = new Set<string>([START_ID, WAFER_ID]);
  const mk = (s: RecipeStep): BNode => {
    const id = uniqueId(s.id ?? s.action, taken);
    taken.add(id);
    return stepNode(s, id, 0);
  };
  const nodes = [...(doc.start ?? []).map(mk), waferNode(0), ...doc.flow.map(mk)];
  const header: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(doc)) if (k !== "start" && k !== "flow") header[k] = structuredClone(v);
  return { doc: { header: header as RecipeHeader, keys: Object.keys(doc), hadStart: doc.start !== undefined }, graph: chain(nodes) };
}

/** The nodes in chain order from Start, with the rev-1 graph rules (one start, no branches, acyclic, connected). */
export function chainOrder(g: Graph): { order: BNode[]; errors: FieldError[] } {
  const errors: FieldError[] = [];
  const byId = new Map(g.nodes.map((n) => [n.id, n]));
  const starts = g.nodes.filter((n) => n.type === "start");
  if (starts.length !== 1) return { order: [], errors: [{ path: "$.nodes", reason: `exactly one Start node required, found ${starts.length}` }] };
  const next = new Map<string, string>();
  g.edges.forEach((e, i) => {
    if (!byId.has(e.source) || !byId.has(e.target)) errors.push({ path: `$.edges[${i}]`, reason: "connection to an unknown node" });
    else if (next.has(e.source)) errors.push({ path: `$.edges[${i}]`, reason: `node ${e.source} has two outgoing connections (no branches in rev 1)` });
    else next.set(e.source, e.target);
  });
  if (errors.length) return { order: [], errors };
  const order: BNode[] = [];
  const seen = new Set<string>([starts[0]!.id]);
  let cur = starts[0]!.id;
  while (next.has(cur)) {
    cur = next.get(cur)!;
    if (seen.has(cur)) return { order: [], errors: [{ path: `$.nodes[${cur}]`, reason: "cycle: the chain comes back to a node it already passed" }] };
    seen.add(cur);
    order.push(byId.get(cur)!);
  }
  const loose = g.nodes.filter((n) => !seen.has(n.id)).map((n) => n.id);
  if (loose.length) errors.push({ path: "$.nodes", reason: `nodes not connected to Start: ${loose.sort().join(", ")}` });
  return { order, errors };
}

/** The recipe step a node exports: the fields it was opened with, with the edited action, args and meta. */
export function nodeToStep(n: BNode): RecipeStep {
  const m = n.data.meta ?? { hasArgs: true };
  const s: Record<string, unknown> = {};
  if (m.id !== undefined) s.id = m.id;
  if (m.label !== undefined) s.label = m.label;
  s.action = n.data.action ?? "";
  const args = n.data.args ?? {};
  if (m.hasArgs || Object.keys(args).length) s.args = structuredClone(args);
  if (m.segment !== undefined) s.segment = m.segment;
  if (m.pre !== undefined) s.pre = [...m.pre];
  if (m.post !== undefined) s.post = [...m.post];
  return s as unknown as RecipeStep;
}

/** Export the recipe: header fields in their source order, the start steps before the marker, the flow after it. */
export function graphToRecipe(doc: RecipeDocState, g: Graph): { recipe: OrcRecipe | null; errors: FieldError[] } {
  const { order, errors } = chainOrder(g);
  if (errors.length) return { recipe: null, errors };
  const w = order.findIndex((n) => n.type === "wafer");
  if (w < 0) return { recipe: null, errors: [{ path: "$.nodes", reason: "the Per wafer node is not connected" }] };
  const start = order.slice(0, w).map(nodeToStep);
  const flow = order.slice(w + 1).map(nodeToStep);
  const out: Record<string, unknown> = {};
  const keys = [...doc.keys];
  for (const k of Object.keys(doc.header)) if (!keys.includes(k)) keys.splice(Math.max(0, keys.indexOf("start") >= 0 ? keys.indexOf("start") : keys.indexOf("flow")), 0, k);
  if (!keys.includes("flow")) keys.push("flow");
  if (!keys.includes("start") && start.length) keys.splice(keys.indexOf("flow"), 0, "start");
  for (const k of keys) {
    if (k === "start") {
      if (doc.hadStart || start.length) out.start = start;
    } else if (k === "flow") out.flow = flow;
    else if (k in doc.header && doc.header[k] !== undefined) out[k] = structuredClone(doc.header[k]);
  }
  return { recipe: out as unknown as OrcRecipe, errors: [] };
}

/** The step list of a sequence document (no marker); ids from the node ids, as SW-ORC's graph compile makes them. */
export function graphToSequenceSteps(g: Graph): { steps: SequenceStep[]; errors: FieldError[] } {
  const { order, errors } = chainOrder(g);
  if (errors.length) return { steps: [], errors };
  const steps: SequenceStep[] = [];
  const errs: FieldError[] = [];
  for (const n of order) {
    if (n.type === "wafer") {
      errs.push({ path: `$.nodes[${n.id}]`, reason: "a sequence has no Per wafer node (that is a recipe)" });
      continue;
    }
    if (!n.data.action) {
      errs.push({ path: `$.nodes[${n.id}].data.action`, reason: "missing" });
      continue;
    }
    steps.push({ id: n.id.replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 60), action: n.data.action, args: n.data.args ?? {}, label: n.data.label ?? n.data.action });
  }
  if (!errs.length && !steps.length) errs.push({ path: "$", reason: "the sequence has no steps after Start" });
  return { steps, errors: errs };
}

/** Why a new connection is refused (null = allowed): checked as the operator drags, not only at validation. */
export function connectionError(g: Graph, source: string | null | undefined, target: string | null | undefined): string | null {
  if (!source || !target) return "connect two nodes";
  if (source === target) return "a node cannot connect to itself";
  const t = g.nodes.find((n) => n.id === target);
  if (!t || !g.nodes.some((n) => n.id === source)) return "unknown node";
  if (t.type === "start") return "nothing connects into Start";
  if (g.edges.some((e) => e.source === source)) return `${source} already has a next step (no branches in rev 1): delete that connection first`;
  if (g.edges.some((e) => e.target === target)) return `${target} already has a previous step: delete that connection first`;
  // a cycle: following the chain from target reaches source
  const next = new Map(g.edges.map((e) => [e.source, e.target]));
  let cur: string | undefined = target;
  const seen = new Set<string>();
  while (cur !== undefined && !seen.has(cur)) {
    if (cur === source) return "this connection would close a cycle";
    seen.add(cur);
    cur = next.get(cur);
  }
  return null;
}

/** Insert a node after `after` (the tail of the chain from Start when null), re-linking the chain around it. */
export function insertAfter(g: Graph, node: BNode, after: string | null): Graph {
  let anchor = after;
  if (anchor === null || !g.nodes.some((n) => n.id === anchor)) {
    const { order } = chainOrder(g);
    anchor = order.length ? order[order.length - 1]!.id : START_ID;
    if (!g.nodes.some((n) => n.id === anchor)) anchor = g.nodes.find((n) => n.type === "start")?.id ?? null;
  }
  const a = g.nodes.find((n) => n.id === anchor);
  const pos = a ? { x: a.position.x, y: a.position.y + ROW } : { x: 0, y: ROW };
  const out = g.edges.find((e) => e.source === anchor);
  const edges = g.edges.filter((e) => e !== out);
  if (anchor) edges.push({ id: `e-${anchor}-${node.id}`, source: anchor, target: node.id });
  if (out) edges.push({ id: `e-${node.id}-${out.target}`, source: node.id, target: out.target });
  // push the nodes below down one row so the chain stays readable
  const nodes = g.nodes.map((n) => (n.position.y >= pos.y && Math.abs(n.position.x - pos.x) < 200 ? { ...n, position: { ...n.position, y: n.position.y + ROW } } : n));
  return { nodes: [...nodes, { ...node, position: pos }], edges };
}

/** Delete nodes (Start and Per wafer are kept); the chain is re-linked across each deleted node. */
export function removeNodes(g: Graph, ids: string[]): Graph {
  const del = new Set(ids.filter((id) => !isProtected(g.nodes.find((n) => n.id === id) ?? {})));
  let edges = [...g.edges];
  for (const id of del) {
    const inE = edges.find((e) => e.target === id);
    const outE = edges.find((e) => e.source === id);
    edges = edges.filter((e) => e.source !== id && e.target !== id);
    if (inE && outE && !edges.some((e) => e.source === inE.source) && !edges.some((e) => e.target === outE.target))
      edges.push({ id: `e-${inE.source}-${outE.target}`, source: inE.source, target: outE.target });
  }
  return { nodes: g.nodes.filter((n) => !del.has(n.id)), edges };
}

export function removeEdges(g: Graph, ids: string[]): Graph {
  const del = new Set(ids);
  return { nodes: g.nodes, edges: g.edges.filter((e) => !del.has(e.id)) };
}

/** Move an action node one place up or down the chain (it swaps with its neighbour; Start stays first). */
export function moveNode(g: Graph, id: string, dir: -1 | 1): Graph {
  const { order, errors } = chainOrder(g);
  if (errors.length) return g;
  const i = order.findIndex((n) => n.id === id);
  const j = i + dir;
  if (i < 0 || j < 0 || j >= order.length) return g;
  const re = [...order];
  [re[i], re[j]] = [re[j]!, re[i]!];
  const start = g.nodes.find((n) => n.type === "start")!;
  const all = [start, ...re];
  const edges: BEdge[] = [];
  for (let k = 1; k < all.length; k++) edges.push({ id: `e-${all[k - 1]!.id}-${all[k]!.id}`, source: all[k - 1]!.id, target: all[k]!.id });
  const ys = [order[i]!.position, order[j]!.position];
  const nodes = g.nodes.map((n) => (n.id === order[i]!.id ? { ...n, position: { ...ys[1]! } } : n.id === order[j]!.id ? { ...n, position: { ...ys[0]! } } : n));
  return { nodes, edges };
}

/** Placeholders a recipe argument may hold; filled as SW-ORC does to check the step against its action schema. */
export function fillPlaceholders(args: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(args)) out[k] = v === "{slot}" ? 1 : v === "@current" ? "WIO-CAS" : v;
  return out;
}

export interface ParsedRecipe {
  ok: boolean;
  data?: unknown;
  errors: FieldError[];
  /** constructs the node view cannot keep or edit (comments, anchors): shown, never dropped silently */
  notices: string[];
}

/**
 * Parse recipe text (.yaml / .yml / .json). Data only, no custom tags, no code. YAML 1.1 rules, as SW-ORC reads
 * recipes (PyYAML safe_load): `interleave: yes` is a boolean on both sides.
 */
export function parseRecipeText(text: string): ParsedRecipe {
  const notices: string[] = [];
  const d = parseDocument(text, { version: "1.1", prettyErrors: false, uniqueKeys: true });
  if (d.errors.length) {
    const e = d.errors[0]!;
    return { ok: false, errors: [{ path: e.linePos ? `line ${e.linePos[0].line}` : "file", reason: `YAML: ${e.message.split("\n")[0]}` }], notices };
  }
  let comments = !!(d.commentBefore || d.comment);
  let aliases = false;
  visit(d, {
    Node(_k, n) {
      const c = n as { commentBefore?: string | null; comment?: string | null };
      if (c.commentBefore || c.comment) comments = true;
    },
    Pair(_k, p) {
      const c = p.key as { commentBefore?: string | null } | null;
      if (c && typeof c === "object" && c.commentBefore) comments = true;
    },
    Alias() {
      aliases = true;
    },
  });
  if (comments) notices.push("YAML comments are not kept: the export holds the same data without them");
  if (aliases) notices.push("YAML anchors and aliases are expanded: each step gets its own copy of the values");
  return { ok: true, data: d.toJS({ maxAliasCount: 100 }), errors: [], notices };
}

/** YAML export of a recipe (block style, keys in document order; YAML 1.1 quoting, so PyYAML reads it back the same). */
export function recipeToYaml(r: OrcRecipe, header = ""): string {
  const body = stringify(r, { version: "1.1", lineWidth: 0, aliasDuplicateObjects: false });
  return header ? `${header}\n${body}` : body;
}

/** Same recipe data (keys sorted at every level): the round-trip identity. */
export function sameRecipe(a: unknown, b: unknown): boolean {
  return canonical(a) === canonical(b);
}

/** Next patch version (0.2.0 -> 0.2.1): a recipe saved to the cell under a new version never replaces another. */
export function bumpPatch(v: string): string {
  const m = /^(\d+)\.(\d+)\.(\d+)$/.exec(v);
  return m ? `${m[1]}.${m[2]}.${Number(m[3]) + 1}` : "0.1.0";
}

/** Plan status per node: a flow node takes the worst of its per-wafer steps (W01.load, W02.load), a start node its own. */
export function statusByNode(g: Graph, planSteps: Array<{ id: string; status: Status3 }>): Map<string, Status3> {
  const rank: Record<Status3, number> = { ok: 0, amber: 1, red: 2 };
  const byStep = new Map<string, Status3>();
  for (const s of planSteps) {
    const key = /^W\d{2}\./.test(s.id) ? s.id.slice(4) : s.id;
    const cur = byStep.get(key);
    if (!cur || rank[s.status] > rank[cur]) byStep.set(key, s.status);
  }
  const out = new Map<string, Status3>();
  for (const n of g.nodes) {
    if (isProtected(n)) continue;
    const key = n.data.meta?.id ?? n.data.action ?? n.id;
    const st = byStep.get(key);
    if (st) out.set(n.id, st);
  }
  return out;
}

/** Undo / redo of whole-document snapshots (industrial editors: Ctrl+Z / Ctrl+Shift+Z or Ctrl+Y). */
export class History<T> {
  private past: T[] = [];
  private future: T[] = [];
  constructor(private readonly limit = 200) {}

  /** Record the state before a change. */
  push(before: T): void {
    this.past.push(before);
    if (this.past.length > this.limit) this.past.shift();
    this.future = [];
  }
  undo(current: T): T | null {
    const prev = this.past.pop();
    if (prev === undefined) return null;
    this.future.push(current);
    return prev;
  }
  redo(current: T): T | null {
    const next = this.future.pop();
    if (next === undefined) return null;
    this.past.push(current);
    return next;
  }
  clear(): void {
    this.past = [];
    this.future = [];
  }
  get canUndo(): boolean {
    return this.past.length > 0;
  }
  get canRedo(): boolean {
    return this.future.length > 0;
  }
}

/** The field errors of a refusal; a plain-text SW-ORC answer (409 "upload it under a new version") becomes one error. */
export function errorList(e: unknown, path: string): FieldError[] {
  const errs = (e as { errors?: FieldError[] }).errors;
  if (errs?.length) return errs;
  return [{ path, reason: e instanceof Error ? e.message : String(e) }];
}
