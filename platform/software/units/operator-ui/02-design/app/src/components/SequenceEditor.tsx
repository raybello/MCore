"use client";
import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  EdgeChangeset,
  NodeChangeset,
  type Connection,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import {
  ArrowDown,
  ArrowUp,
  Box,
  CircleCheck,
  CloudUpload,
  Cpu,
  Download,
  FileCode,
  FileJson,
  FilePlus,
  FlaskConical,
  Flag,
  FolderOpen,
  Layers,
  ListChecks,
  OctagonX,
  Redo2,
  Route,
  Settings2,
  Trash2,
  TriangleAlert,
  Undo2,
  Unlink,
  Upload,
  Wrench,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent } from "react";
import {
  History,
  READ_ONLY_FIELDS,
  SEGMENTS,
  START_ID,
  bumpPatch,
  chainOrder,
  connectionError,
  emptyGraph,
  emptyRecipe,
  errorList,
  fillPlaceholders,
  graphToRecipe,
  graphToSequenceSteps,
  insertAfter,
  isProtected,
  moveNode,
  parseRecipeText,
  recipeToGraph,
  recipeToYaml,
  removeEdges,
  removeNodes,
  sameRecipe,
  statusByNode,
  uniqueId,
  type BNode,
  type BNodeData,
  type Graph,
  type RecipeDocState,
  type Segment,
} from "@/lib/builder";
import { canonical } from "@/lib/canonical";
import { graphDocument, isToolChange, sequenceDocument, stepsToGraph, stepsToMsl, type FlowNode } from "@/lib/sequence";
import { checkUpload, parseJson } from "@/lib/validate";
import type { FieldError, SequenceStep, Status3 } from "@/types/api";
import type { OrcRecipe } from "@/types/orc-schemas.generated";
import { desktop, useActions, useApp, useAppStore } from "./context";
import { FieldErrors } from "./AdvancedPanel";
import { PlanChip } from "./GuidedPanel";

type NodeData = BNodeData & { status?: Status3 | undefined };
type FNode = Node<NodeData>;
type Kind = "sequence" | "recipe";

/** One undo step: the whole document. */
interface Snapshot {
  kind: Kind;
  graph: Graph;
  doc: RecipeDocState | null;
  seqName: string;
}

/** Where the open recipe came from: a cell recipe (built-in or saved), a file, or a new one. */
interface Source {
  origin: "cell" | "file" | "new";
  name: string;
  version: string;
  data: OrcRecipe | null;
}

function ActionNode({ data, selected, type }: NodeProps<FNode>) {
  const start = type === "start";
  const wafer = type === "wafer";
  const st = data.status;
  const icon = start ? <Flag /> : wafer ? <Layers /> : isToolChange(data.action ?? "") ? <Wrench /> : data.action?.startsWith("move") || data.action === "transfer" || data.action === "park" ? <Cpu /> : <Settings2 />;
  const meta = data.meta;
  const args = Object.entries(data.args ?? {}).map(([k, v]) => `${k}=${JSON.stringify(v)}`);
  return (
    <div
      className={`fnode ${start ? "start" : ""} ${wafer ? "wafer" : ""} ${selected ? "sel" : ""} ${st === "red" ? "red" : st === "amber" ? "amber" : ""}`}
      data-testid={`fnode-${data.label ?? ""}`}
      data-node-type={type}
      data-status={st ?? "none"}
    >
      {!start && <Handle type="target" position={Position.Top} />}
      <div className="t">
        {icon}
        {start ? "Start" : wafer ? "Per wafer (each cassette slot)" : (data.label ?? data.action)}
        {meta?.segment && <span className="seg">{meta.segment}</span>}
        {st === "red" && <OctagonX className="txt-red" aria-label="red" />}
        {st === "amber" && <TriangleAlert className="txt-amber" aria-label="amber" />}
        {st === "ok" && <CircleCheck className="txt-ok" aria-label="ok" />}
      </div>
      {!start && !wafer && <div className="a">{[data.action, ...args].join(" ")}</div>}
      {wafer && <div className="a">steps above run once per run; steps below run for every wafer</div>}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

const NODE_TYPES = { start: ActionNode, action: ActionNode, wafer: ActionNode };

function defaultsFor(schema: Record<string, unknown>): Record<string, unknown> {
  const props = (schema.properties ?? {}) as Record<string, { enum?: unknown[]; minimum?: number; type?: string; minItems?: number }>;
  const req = (schema.required ?? []) as string[];
  const out: Record<string, unknown> = {};
  for (const k of req) {
    const p = props[k];
    if (!p) continue;
    if (p.enum?.length) out[k] = p.enum[0];
    else if (p.type === "number" || p.type === "integer") out[k] = p.minimum ?? 0;
    else if (p.type === "array") out[k] = new Array(p.minItems ?? 0).fill(0);
    else out[k] = "";
  }
  return out;
}

/** The parameters of an action as a table: name, type / allowed values, range, required (the "instruction values"). */
function schemaRows(schema: Record<string, unknown> | undefined): Array<{ k: string; type: string; range: string; req: boolean; desc: string }> {
  if (!schema) return [];
  const props = (schema.properties ?? {}) as Record<string, { enum?: unknown[]; minimum?: number; maximum?: number; type?: string | string[]; description?: string; default?: unknown }>;
  const req = new Set((schema.required ?? []) as string[]);
  return Object.entries(props).map(([k, p]) => ({
    k,
    type: p.enum ? p.enum.map(String).join(" | ") : Array.isArray(p.type) ? p.type.join(" | ") : (p.type ?? "any"),
    range: p.minimum !== undefined || p.maximum !== undefined ? `${p.minimum ?? ""}..${p.maximum ?? ""}` : p.default !== undefined ? `default ${JSON.stringify(p.default)}` : "",
    req: req.has(k),
    desc: p.description ?? "",
  }));
}

function toFlowNodes(g: Graph): FNode[] {
  return g.nodes.map((n) => ({ ...n, type: n.type ?? "action", deletable: !isProtected(n), data: { ...n.data } }));
}

const DEMO: SequenceStep[] = [
  { id: "fork", action: "couple_tool", args: { tool: "fork" }, label: "couple fork" },
  { id: "load", action: "transfer", args: { from: "WIO-CAS", slot: 1, to: "WIO-PAL" }, label: "load" },
  { id: "align", action: "prealign", args: {}, label: "prealign" },
];

function stepWord(n: number): string {
  return `${n} ${n === 1 ? "step" : "steps"}`;
}

/** What the builder keeps while another workspace is open (it unmounts): the document, its source and the undo history. */
interface Persisted {
  kind: Kind;
  graph: Graph;
  doc: RecipeDocState | null;
  seqName: string;
  source: Source | null;
  notices: string[];
  savedKey: string | null;
  slotsText: string;
  waferD: number;
  history: History<Snapshot>;
  counter: number;
}

/** One builder document per app store (per logged-in app window), kept across workspace switches (MCORE-261). */
const PERSISTED = new WeakMap<object, Persisted>();

function demoGraph(): Graph {
  const g = stepsToGraph(DEMO);
  return { nodes: g.nodes.map((n) => ({ ...n, deletable: n.type !== "start" })), edges: g.edges };
}

/**
 * Recipe and sequence builder (SW-UI-R11; recipes added for MCORE-261). React Flow canvas with Start, the Per wafer
 * marker (recipes) and action nodes; action catalogue; document panel (sequence or recipe) and node inspector with the
 * action's parameters checked against its schema as you type. Undo / redo, insert after the selection, move up / down,
 * delete with the chain re-linked, connections checked as they are drawn. A recipe is saved to the cell (POST /recipes,
 * SW-ORC validates it) and dry run there under its version; SW-ORC stays authoritative for every check.
 */
export function SequenceEditor() {
  const a = useActions();
  const actions = useApp((s) => s.actions);
  const recipes = useApp((s) => s.recipes);
  const role = useApp((s) => s.role);
  const plan = useApp((s) => s.plan);
  const planBusy = useApp((s) => s.planBusy);
  const program = useApp((s) => s.program);
  const runParams = useApp((s) => s.runParams);
  const appStore = useAppStore();
  const kept = PERSISTED.get(appStore);

  const [kind, setKind] = useState<Kind>(kept?.kind ?? "sequence");
  const [graph, setGraph] = useState<Graph>(() => kept?.graph ?? demoGraph());
  const [doc, setDoc] = useState<RecipeDocState | null>(kept?.doc ?? null);
  const [seqName, setSeqName] = useState(kept?.seqName ?? "my-sequence");
  const [source, setSource] = useState<Source | null>(kept?.source ?? null);
  const [notices, setNotices] = useState<string[]>(kept?.notices ?? []);
  const [selId, setSelId] = useState<string | null>(null);
  const [selEdge, setSelEdge] = useState<string | null>(null);
  const [errors, setErrors] = useState<FieldError[]>([]);
  const [argsDraft, setArgsDraft] = useState<string>("");
  const [savedKey, setSavedKey] = useState<string | null>(kept?.savedKey ?? null);
  const [cellPick, setCellPick] = useState("");
  const [slotsText, setSlotsText] = useState(kept?.slotsText ?? runParams.slots.join(","));
  const [waferD, setWaferD] = useState(kept?.waferD ?? runParams.waferD);
  const [, setTick] = useState(0);
  const fileRef = useRef<HTMLInputElement>(null);
  const counter = useRef(kept?.counter ?? 1);
  const history = useRef(kept?.history ?? new History<Snapshot>());
  const snapRef = useRef<Snapshot>({ kind, graph, doc, seqName });
  snapRef.current = { kind, graph, doc, seqName };
  PERSISTED.set(appStore, { kind, graph, doc, seqName, source, notices, savedKey, slotsText, waferD, history: history.current, counter: counter.current });

  const name = kind === "recipe" ? (doc?.header.name ?? "") : seqName;
  const version = kind === "recipe" ? (doc?.header.version ?? "") : undefined;
  const sel = graph.nodes.find((n) => n.id === selId) ?? null;
  const slots = slotsText
    .split(",")
    .map((x) => Number(x.trim()))
    .filter((x) => Number.isInteger(x) && x >= 1 && x <= 5);
  const slotsOk = slots.length > 0 && slots.length === slotsText.split(",").filter((x) => x.trim()).length;
  const canSave = role === "operator" || role === "engineer";

  // ---------------------------------------------------------------- document changes (every one is undoable)
  function restore(s: Snapshot): void {
    setKind(s.kind);
    setGraph(s.graph);
    setDoc(s.doc);
    setSeqName(s.seqName);
  }

  const commit = useCallback((next: Partial<Snapshot>) => {
    history.current.push(snapRef.current);
    restore({ ...snapRef.current, ...next });
    setTick((t) => t + 1);
  }, []);

  const undo = useCallback(() => {
    const prev = history.current.undo(snapRef.current);
    if (prev) restore(prev);
    setTick((t) => t + 1);
  }, []);

  const redo = useCallback(() => {
    const next = history.current.redo(snapRef.current);
    if (next) restore(next);
    setTick((t) => t + 1);
  }, []);

  function openDocument(k: Kind, g: Graph, d: RecipeDocState | null, src: Source | null, nts: string[], seq = seqName) {
    commit({ kind: k, graph: g, doc: d, seqName: seq });
    setSource(src);
    setNotices(nts);
    setSelId(null);
    setSelEdge(null);
    setErrors([]);
    setSavedKey(src?.origin === "cell" && src.data ? canonical(src.data) : null);
  }

  // ---------------------------------------------------------------- the recipe as exported, and its checks
  function currentRecipe(): { recipe: OrcRecipe | null; errors: FieldError[]; notes: string[] } {
    if (!doc) return { recipe: null, errors: [{ path: "$", reason: "no recipe open" }], notes: [] };
    const r = graphToRecipe(doc, graph);
    if (!r.recipe) return { recipe: null, errors: r.errors, notes: [] };
    const notes: string[] = [];
    let recipe = r.recipe;
    // a changed frozen recipe is a new draft: its owner signature does not carry over (PRC-RCP-R06)
    if (source?.data && source.data.status === "frozen" && !sameRecipe(recipe, source.data)) {
      recipe = { ...recipe, status: "draft", signed_by: null, signed_date: null };
      notes.push("frozen recipe changed: saved as draft without the owner signature");
    }
    const errs = a.validator.validateDocument("recipe", recipe);
    const stepErrs = [...(recipe.start ?? []).map((s, i) => ["start", i, s] as const), ...recipe.flow.map((s, i) => ["flow", i, s] as const)].flatMap(([list, i, s]) =>
      a.validator.validateArgs(s.action, fillPlaceholders(s.args ?? {}), `$.${list}[${i}].args`),
    );
    const seen = new Map<string, string>();
    const dupErrs: FieldError[] = [];
    [...(recipe.start ?? []).map((st, i) => [`$.start[${i}].id`, st.id] as const), ...recipe.flow.map((st, i) => [`$.flow[${i}].id`, st.id] as const)].forEach(([path, id]) => {
      if (id === undefined) return;
      if (seen.has(id)) dupErrs.push({ path, reason: `step id ${id} is already used at ${seen.get(id)}` });
      else seen.set(id, path);
    });
    return { recipe, errors: [...errs, ...stepErrs, ...dupErrs], notes };
  }

  function currentSteps(): { steps: SequenceStep[]; errors: FieldError[] } {
    const r = graphToSequenceSteps(graph);
    if (r.errors.length) return r;
    const flowNodes = graph.nodes as FlowNode[];
    const graphErrs = a.validator.validateDocument("graph", graphDocument(flowNodes, graph.edges));
    const seqErrs = a.validator.validateSequence(sequenceDocument(r.steps, seqName));
    return { steps: r.steps, errors: [...graphErrs, ...seqErrs] };
  }

  async function validate(): Promise<SequenceStep[] | OrcRecipe | null> {
    if (kind === "recipe") {
      const r = currentRecipe();
      setErrors(r.errors);
      if (r.errors.length || !r.recipe) {
        a.say("error", "Recipe invalid (checked in the app against the SW-ORC recipe and action schemas)", r.errors);
        return null;
      }
      a.say("ok", `Valid recipe: ${(r.recipe.start ?? []).length} start + ${r.recipe.flow.length} per-wafer steps (SW-ORC checks it again when it is saved)`);
      return r.recipe;
    }
    const r = currentSteps();
    if (r.errors.length) {
      setErrors(r.errors);
      a.say("error", "Sequence invalid (checked in the app against the SW-ORC schemas)", r.errors);
      return null;
    }
    try {
      const c = await a.api.compile("graph", graphDocument(graph.nodes, graph.edges));
      setErrors([]);
      a.say("ok", `Valid: ${c.steps.length} steps (SW-ORC compile)`);
      return c.steps;
    } catch (e) {
      const errs = errorList(e, "$");
      setErrors(errs);
      a.say("error", "SW-ORC refused the sequence", errs);
      return null;
    }
  }

  /** Save the recipe to the cell under its version (POST /recipes: SW-ORC validates it). */
  async function saveToCell(): Promise<boolean> {
    const r = currentRecipe();
    if (r.errors.length || !r.recipe) {
      setErrors(r.errors);
      a.say("error", "Recipe invalid: not saved", r.errors);
      return false;
    }
    if (savedKey === canonical(r.recipe)) return true;
    if (!canSave) {
      a.say("error", "Saving a recipe to the cell needs the operator role");
      return false;
    }
    try {
      const res = await a.api.uploadRecipe(recipeToYaml(r.recipe), `${r.recipe.name}.yaml`);
      setSavedKey(canonical(r.recipe));
      setErrors([]);
      for (const n of r.notes) a.say("warn", n);
      a.say("ok", `Saved ${res.name} ${res.version} to the cell (sha256 ${res.sha256.slice(0, 12)})`);
      await a.refreshRecipes();
      return true;
    } catch (e) {
      const errs = errorList(e, "$");
      setErrors(errs);
      a.say("error", `SW-ORC refused the recipe${/new version/.test(JSON.stringify(errs)) ? ": bump the version" : ""}`, errs);
      return false;
    }
  }

  async function dryRun() {
    if (kind === "recipe") {
      if (!slotsOk) {
        setErrors([{ path: "$.cassette_slots", reason: "integers 1-5, comma separated" }]);
        return;
      }
      const r = currentRecipe();
      if (r.errors.length || !r.recipe) {
        setErrors(r.errors);
        a.say("error", "Recipe invalid: not dry run", r.errors);
        return;
      }
      if (!(await saveToCell())) return;
      a.setRunParams(slots, waferD);
      await a.openRecipe(r.recipe.name, slots, waferD, false, r.recipe.version);
      return;
    }
    const steps = (await validate()) as SequenceStep[] | null;
    if (steps) await a.dryRunSteps(steps, seqName);
  }

  // ---------------------------------------------------------------- open, import, export
  async function openFromCell(key: string) {
    if (!key) return;
    const [n, v] = key.split("@") as [string, string];
    try {
      const d = await a.api.recipe(n, v);
      const g = recipeToGraph(d.recipe);
      openDocument("recipe", g.graph, g.doc, { origin: "cell", name: d.name, version: d.version, data: d.recipe as unknown as OrcRecipe }, []);
      a.say("ok", `Opened ${d.name} ${d.version} from the cell: ${(d.recipe.start ?? []).length} start + ${d.recipe.flow.length} per-wafer steps`);
    } catch (e) {
      a.say("error", `Open ${key}: ${e instanceof Error ? e.message : String(e)}`);
    }
  }

  function openRecipeData(data: unknown, file: string, nts: string[]): boolean {
    const errs = a.validator.validateDocument("recipe", data);
    const r = data as OrcRecipe;
    const stepErrs = errs.length ? [] : [...(r.start ?? []).map((s, i) => ["start", i, s] as const), ...r.flow.map((s, i) => ["flow", i, s] as const)].flatMap(([l, i, s]) => a.validator.validateArgs(s.action, fillPlaceholders(s.args ?? {}), `$.${l}[${i}].args`));
    if (errs.length || stepErrs.length) {
      setErrors([...errs, ...stepErrs]);
      a.say("error", `Import refused: ${file} does not match the SW-ORC recipe schema`, [...errs, ...stepErrs]);
      return false;
    }
    const g = recipeToGraph(r);
    openDocument("recipe", g.graph, g.doc, { origin: "file", name: r.name, version: r.version, data: r }, nts);
    a.say("ok", `Imported recipe ${r.name} ${r.version} from ${file}`);
    for (const n of nts) a.say("warn", n);
    return true;
  }

  function openSteps(steps: SequenceStep[], title: string) {
    const g = stepsToGraph(steps);
    openDocument("sequence", { nodes: g.nodes.map((n) => ({ ...n, deletable: n.type !== "start" })), edges: g.edges }, null, null, [], title);
  }

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f) return;
    const bytes = new Uint8Array(await f.arrayBuffer());
    const chk = checkUpload(f.name, bytes);
    if (!chk.ok) {
      setErrors(chk.errors);
      a.say("error", `Import refused: ${f.name}`, chk.errors);
      return;
    }
    const base = f.name.replace(/\.[^.]+$/, "").replace(/[^A-Za-z0-9_.-]/g, "-").replace(/\.graph$/, "");
    if (chk.kind === "json" || chk.kind === "yaml") {
      const p = chk.kind === "json" ? parseJson(chk.text) : parseRecipeText(chk.text);
      if (!p.ok) {
        setErrors(p.errors);
        a.say("error", `Import refused: ${f.name}`, p.errors);
        return;
      }
      const d = p.data as Record<string, unknown>;
      const isObj = typeof d === "object" && d !== null && !Array.isArray(d);
      if (isObj && "flow" in d) {
        openRecipeData(d, f.name, "notices" in p ? p.notices : []);
        return;
      }
      if (chk.kind === "json") {
        const isGraph = isObj && "nodes" in d;
        const errs = isGraph ? a.validator.validateDocument("graph", d) : a.validator.validateSequence(d);
        if (errs.length) {
          setErrors(errs);
          a.say("error", `Import refused: ${f.name} does not match the SW-ORC ${isGraph ? "graph" : "sequence"} schema`, errs);
          return;
        }
        if (isGraph) {
          const g = d as unknown as { nodes: FlowNode[]; edges: Array<{ id?: string; source: string; target: string }> };
          const nodes: BNode[] = g.nodes.map((n, i) => ({ ...n, position: n.position ?? { x: 0, y: i * 96 }, data: n.data ?? {}, deletable: n.type !== "start" }));
          openDocument("sequence", { nodes, edges: g.edges.map((x, i) => ({ id: x.id ?? `e${i}`, source: x.source, target: x.target })) }, null, null, [], base);
        } else openSteps((d as { steps: SequenceStep[] }).steps, (d.name as string | undefined) ?? base);
        a.say("ok", `Imported ${f.name}`);
        return;
      }
    }
    // MSL, and sequences or graphs in YAML, are compiled by SW-ORC; nothing imported runs in the app
    try {
      const r = await a.api.upload(f.name, chk.text);
      openSteps(r.steps, base);
      a.say("ok", `Imported ${f.name} (${r.kind}, compiled by SW-ORC)`);
    } catch (x) {
      const errs = errorList(x, "file");
      setErrors(errs);
      a.say("error", `Import refused by SW-ORC: ${f.name}`, errs);
    }
  }

  async function save(fmt: "json" | "graph" | "msl" | "yaml" | "recipe-json") {
    let text: string;
    let file: string;
    if (fmt === "yaml" || fmt === "recipe-json") {
      const r = currentRecipe();
      if (r.errors.length || !r.recipe) {
        setErrors(r.errors);
        a.say("error", "Recipe invalid: not exported", r.errors);
        return;
      }
      for (const n of r.notes) a.say("warn", n);
      text = fmt === "yaml" ? recipeToYaml(r.recipe) : `${JSON.stringify(r.recipe, null, 2)}\n`;
      file = `${r.recipe.name}-${r.recipe.version}.${fmt === "yaml" ? "yaml" : "json"}`;
    } else {
      const r = currentSteps();
      if (fmt !== "graph" && r.errors.length) {
        setErrors(r.errors);
        return;
      }
      text =
        fmt === "graph"
          ? JSON.stringify(graphDocument(graph.nodes, graph.edges), null, 2)
          : fmt === "json"
            ? JSON.stringify(sequenceDocument(r.steps, seqName), null, 2)
            : stepsToMsl(r.steps, seqName);
      file = `${seqName}${fmt === "graph" ? ".graph.json" : fmt === "json" ? ".json" : ".msl"}`;
    }
    await saveText(file, text);
    a.say("ok", `Exported ${file}`);
    (window.__mcore ??= {}).lastExport = { file, text };
  }

  // ---------------------------------------------------------------- canvas edits
  function newNode(action: string): BNode {
    const info = actions.find((x) => x.name === action);
    const id = uniqueId(`${action}_${counter.current++}`, graph.nodes.map((n) => n.id));
    const data: BNodeData = { action, args: info ? defaultsFor(info.schema) : {}, label: action };
    // a recipe step keeps an `args` key only when it has arguments (as the shipped recipes are written)
    if (kind === "recipe") data.meta = { id, hasArgs: false };
    return { id, type: "action", position: { x: 0, y: 0 }, data, deletable: true };
  }

  function add(action: string) {
    const node = newNode(action);
    // insert after the selected node (as in a robot program), else at the end of the chain
    commit({ graph: insertAfter(graph, node, selId && graph.nodes.some((n) => n.id === selId) ? selId : null) });
    setSelId(node.id);
    setSelEdge(null);
    setArgsDraft(JSON.stringify(node.data.args ?? {}, null, 1));
  }

  function deleteSelection() {
    const nodeIds = graph.nodes.filter((n) => (n as FNode).selected || n.id === selId).map((n) => n.id);
    const edgeIds = graph.edges.filter((e) => (e as Edge).selected || e.id === selEdge).map((e) => e.id);
    const blocked = nodeIds.filter((id) => isProtected(graph.nodes.find((n) => n.id === id) ?? {}));
    if (blocked.length && blocked.length === nodeIds.length && !edgeIds.length) {
      a.say("warn", `${blocked.includes(START_ID) ? "Start" : "Per wafer"} cannot be deleted`);
      return;
    }
    if (!nodeIds.length && !edgeIds.length) return;
    let g = removeEdges(graph, edgeIds);
    g = removeNodes(g, nodeIds);
    commit({ graph: g });
    setSelId(null);
    setSelEdge(null);
  }

  function onConnect(c: Connection) {
    const raw = connectionError(graph, c.source, c.target);
    // name nodes as the canvas shows them (label), not by their internal id
    const label = (id: string | null) => {
      const n = graph.nodes.find((x) => x.id === id);
      return n ? (n.type === "start" ? "Start" : n.type === "wafer" ? "Per wafer" : (n.data.label ?? n.id)) : String(id);
    };
    let err = raw;
    if (err) for (const id of [c.source, c.target].sort((x, y) => y.length - x.length)) err = err.split(id).join(label(id));
    if (err) {
      setErrors([{ path: `connection ${label(c.source)} -> ${label(c.target)}`, reason: err }]);
      a.say("error", `Connection refused: ${err}`);
      return;
    }
    setErrors([]);
    commit({ graph: { ...graph, edges: [...graph.edges, { id: `e-${c.source}-${c.target}`, source: c.source, target: c.target }] } });
  }

  function onNodesChange(changes: NodeChangeset<FNode>) {
    // removals go through deleteSelection (chain re-linked, undoable); selection, drag and size are applied here
    const keep = changes.toArray().filter((c) => c.type !== "remove");
    if (keep.length) setGraph((g) => ({ ...g, nodes: new NodeChangeset<FNode>(keep).applyTo(g.nodes) }));
  }

  function onEdgesChange(changes: EdgeChangeset<Edge>) {
    const keep = changes.toArray().filter((c) => c.type !== "remove");
    if (keep.length) setGraph((g) => ({ ...g, edges: new EdgeChangeset<Edge>(keep).applyTo(g.edges) }));
  }

  function argsErrors(text: string): { data: Record<string, unknown> | null; errors: FieldError[] } {
    if (!sel) return { data: null, errors: [] };
    const p = parseJson(text);
    if (!p.ok) return { data: null, errors: p.errors };
    if (typeof p.data !== "object" || p.data === null || Array.isArray(p.data)) return { data: null, errors: [{ path: `$.nodes[${sel.id}].data.args`, reason: "must be an object" }] };
    const d = p.data as Record<string, unknown>;
    const check = kind === "recipe" ? fillPlaceholders(d) : d;
    return { data: d, errors: a.validator.validateArgs(sel.data.action ?? "", check, `$.nodes[${sel.id}].data.args`) };
  }
  const draft = sel && !isProtected(sel) ? argsErrors(argsDraft) : { data: null, errors: [] };

  function applyArgs() {
    if (!sel || !draft.data) {
      setErrors(draft.errors);
      return;
    }
    if (draft.errors.length) {
      setErrors(draft.errors);
      return;
    }
    setErrors([]);
    commit({ graph: { ...graph, nodes: graph.nodes.map((n) => (n.id === sel.id ? { ...n, data: { ...n.data, args: draft.data! } } : n)) } });
  }

  function updateNode(id: string, f: (d: BNodeData) => BNodeData) {
    commit({ graph: { ...graph, nodes: graph.nodes.map((n) => (n.id === id ? { ...n, data: f(n.data) } : n)) } });
  }

  function setHeader(k: string, v: unknown) {
    if (!doc) return;
    const header = { ...doc.header } as Record<string, unknown>;
    if (v === undefined) delete header[k];
    else header[k] = v;
    commit({ doc: { ...doc, header: header as RecipeDocState["header"], keys: doc.keys.includes(k) ? doc.keys : [...doc.keys.filter((x) => x !== "start" && x !== "flow"), k, ...doc.keys.filter((x) => x === "start" || x === "flow")] } });
  }

  // keyboard: Ctrl/Cmd+Z undo, Ctrl/Cmd+Shift+Z or Ctrl+Y redo, Delete / Backspace delete (not while typing)
  const delRef = useRef(deleteSelection);
  delRef.current = deleteSelection;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
      const mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === "z") {
        e.preventDefault();
        if (e.shiftKey) redo();
        else undo();
      } else if (mod && e.key.toLowerCase() === "y") {
        e.preventDefault();
        redo();
      } else if (e.key === "Delete" || e.key === "Backspace") {
        e.preventDefault();
        delRef.current();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [undo, redo]);

  // ---------------------------------------------------------------- plan status on the nodes
  const planFor = kind === "recipe" ? program?.kind === "recipe" && program.name === name && program.version === version : program?.kind === "sequence" && program.name === seqName;
  const statusById = useMemo(() => {
    if (!plan || !planFor) return new Map<string, Status3>();
    if (kind === "recipe") return statusByNode(graph, plan.steps);
    const m = new Map<string, Status3>();
    for (const s of plan.steps) m.set(s.id, s.status);
    return m;
  }, [plan, planFor, kind, graph]);
  const shown = toFlowNodes(graph).map((n) => ({ ...n, selected: n.id === selId || (n).selected, data: { ...n.data, status: statusById.get(n.id) } }));
  const shownEdges = graph.edges.map((e) => ({ ...e, selected: e.id === selEdge, className: e.id === selEdge ? "sel" : undefined }));

  const order = chainOrder(graph);
  const selIdx = sel ? order.order.findIndex((n) => n.id === sel.id) : -1;
  const recipeNow = kind === "recipe" ? currentRecipe() : null;
  const dirtyVsSource = kind === "recipe" && recipeNow?.recipe && source?.data ? !sameRecipe(recipeNow.recipe, source.data) : kind === "recipe";
  const unsaved = kind === "recipe" && recipeNow?.recipe ? savedKey !== canonical(recipeNow.recipe) : false;
  const versionClash = kind === "recipe" && unsaved && recipes.some((r) => r.name === name && r.version === version);
  const edge = graph.edges.find((e) => e.id === selEdge) ?? null;
  const info = sel ? actions.find((x) => x.name === sel.data.action) : undefined;
  const cats = [...new Set(actions.map((x) => x.category))];
  const readOnly = doc ? READ_ONLY_FIELDS.filter((k) => doc.header[k] !== undefined && doc.header[k] !== null) : [];

  return (
    <div className="main editor" data-testid="builder" data-kind={kind}>
      <div className="side left">
        <section className="panel fill palette" aria-label="Action palette">
          <div className="panel-h">
            <Box aria-hidden /> Action catalogue
          </div>
          <div className="panel-b">
            <span className="muted" style={{ fontSize: 12 }}>
              Click an action to insert it after the selected node (or at the end).
            </span>
            {cats.map((c) => (
              <div key={c}>
                <h4>{c}</h4>
                {actions
                  .filter((x) => x.category === c)
                  .map((x) => (
                    <div key={x.name} className="item" role="button" tabIndex={0} title={x.summary} data-testid={`palette-${x.name}`} onClick={() => add(x.name)} onKeyDown={(e) => e.key === "Enter" && add(x.name)}>
                      {isToolChange(x.name) ? <Wrench /> : <Settings2 />} {x.name}
                    </div>
                  ))}
              </div>
            ))}
          </div>
        </section>
      </div>
      <div className="flow-col">
        <div className="toolbar" role="toolbar" aria-label="Builder">
          <button className="btn ghost" data-testid="builder-new-sequence" title="New sequence: Start only" onClick={() => openDocument("sequence", emptyGraph("sequence"), null, null, [], "new-sequence")}>
            <FilePlus /> New sequence
          </button>
          <button className="btn ghost" data-testid="builder-new-recipe" title="New recipe: Start and the Per wafer node" onClick={() => openDocument("recipe", emptyGraph("recipe"), emptyRecipe(), { origin: "new", name: "new-recipe", version: "0.1.0", data: null }, [])}>
            <FilePlus /> New recipe
          </button>
          <span className="sep" />
          <FolderOpen aria-hidden className="muted" />
          <select className="field" aria-label="Open a recipe from the cell" data-testid="builder-open-select" value={cellPick} onChange={(e) => setCellPick(e.target.value)} style={{ width: 200 }}>
            <option value="">Recipe on the cell...</option>
            {recipes.map((r) => (
              <option key={`${r.name}@${r.version}${r.user ? "u" : ""}`} value={`${r.name}@${r.version}`}>
                {r.name} {r.version}
                {r.user ? " (saved)" : ""}
              </option>
            ))}
          </select>
          <button className="btn ghost" data-testid="builder-open" disabled={!cellPick} onClick={() => void openFromCell(cellPick)} title="Open the recipe in the builder (GET /recipes)">
            Open
          </button>
          <button className="btn ghost" onClick={() => fileRef.current?.click()} data-testid="editor-import" title="Import a recipe (.yaml, .json) or a sequence (.json, .msl, .yaml)">
            <Upload /> Import
          </button>
          <input ref={fileRef} type="file" accept=".json,.msl,.yaml,.yml" hidden data-testid="import-file" onChange={(e) => void onFile(e)} />
          <span className="sep" />
          <button className="btn ghost icon" data-testid="builder-undo" aria-label="Undo" title="Undo (Ctrl+Z)" disabled={!history.current.canUndo} onClick={undo}>
            <Undo2 />
          </button>
          <button className="btn ghost icon" data-testid="builder-redo" aria-label="Redo" title="Redo (Ctrl+Shift+Z, Ctrl+Y)" disabled={!history.current.canRedo} onClick={redo}>
            <Redo2 />
          </button>
          <span className="sep" />
          <button className="btn ghost icon" data-testid="builder-up" aria-label="Move up" title="Move the selected step up" disabled={!sel || isProtected(sel) || selIdx <= 0} onClick={() => sel && commit({ graph: moveNode(graph, sel.id, -1) })}>
            <ArrowUp />
          </button>
          <button className="btn ghost icon" data-testid="builder-down" aria-label="Move down" title="Move the selected step down" disabled={!sel || isProtected(sel) || selIdx < 0 || selIdx >= order.order.length - 1} onClick={() => sel && commit({ graph: moveNode(graph, sel.id, 1) })}>
            <ArrowDown />
          </button>
          <button className="btn ghost icon" data-testid="builder-delete" aria-label="Delete" title="Delete the selection (Delete); the chain is re-linked" disabled={!(sel && !isProtected(sel)) && !edge} onClick={deleteSelection}>
            <Trash2 />
          </button>
          <span className="grow" />
          <span className="muted mono doc" data-testid="builder-doc" style={{ fontSize: 12 }}>
            {kind} {name}
            {version ? ` ${version}` : ""} · {stepWord(order.order.filter((n) => !isProtected(n)).length)}
          </span>
        </div>
        <div className="flow" data-testid="flow-canvas">
          <ReactFlow
            nodes={shown}
            edges={shownEdges}
            nodeTypes={NODE_TYPES}
            onNodesChange={(c) => onNodesChange(c)}
            onEdgesChange={(c) => onEdgesChange(c)}
            onConnect={onConnect}
            onNodeDragStart={() => history.current.push(snapRef.current)}
            onNodeClick={(_, n) => {
              setSelId(n.id);
              setSelEdge(null);
              setArgsDraft(JSON.stringify(n.data.args ?? {}, null, 1));
            }}
            onEdgeClick={(_, e) => {
              setSelEdge(e.id);
              setSelId(null);
            }}
            onPaneClick={() => {
              setSelId(null);
              setSelEdge(null);
            }}
            deleteKeyCode={null}
            fitView
            fitViewOptions={{ maxZoom: 1, padding: 0.2 }}
            proOptions={{ hideAttribution: true }}
          >
            <Background gap={16} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      </div>
      <div className="side right">
        {kind === "recipe" && doc ? (
          <section className="panel" aria-label="Recipe">
            <div className="panel-h">
              <Route aria-hidden /> Recipe
              {source && (
                <span className="muted" style={{ fontSize: 12, marginLeft: 6 }} data-testid="builder-source">
                  from {source.origin === "cell" ? "the cell" : source.origin === "file" ? "a file" : "scratch"}
                  {dirtyVsSource ? " · changed" : " · unchanged"}
                </span>
              )}
            </div>
            <div className="panel-b col">
              <div className="row">
                <label className="lbl" style={{ width: 60 }} htmlFor="r-name">
                  Name
                </label>
                <input id="r-name" className="field mono" data-testid="recipe-name" value={doc.header.name} onChange={(e) => setHeader("name", e.target.value)} />
              </div>
              <div className="row">
                <label className="lbl" style={{ width: 60 }} htmlFor="r-version">
                  Version
                </label>
                <input id="r-version" className="field mono" data-testid="recipe-version" value={doc.header.version} onChange={(e) => setHeader("version", e.target.value)} />
                <button className="btn" data-testid="recipe-bump" title="Next patch version: a saved version is never replaced" onClick={() => setHeader("version", bumpPatch(doc.header.version))}>
                  +0.0.1
                </button>
              </div>
              <div className="row">
                <label className="lbl" style={{ width: 60 }} htmlFor="r-title">
                  Title
                </label>
                <input id="r-title" className="field" value={(doc.header.title) ?? ""} onChange={(e) => setHeader("title", e.target.value || undefined)} />
              </div>
              <label className="row" style={{ fontSize: 12 }} title="pipeline.interleave: wafer N+1's front segment after wafer N's mid segment (SW-ORC-R10)">
                <input
                  type="checkbox"
                  data-testid="recipe-interleave"
                  checked={doc.header.pipeline?.interleave === true}
                  onChange={(e) => setHeader("pipeline", { ...(doc.header.pipeline ?? {}), interleave: e.target.checked })}
                />
                Interleave wafers (pipeline.interleave)
              </label>
              <span className="muted" style={{ fontSize: 12 }}>
                Status {String(doc.header.status ?? "draft")}
                {readOnly.length > 0 && <> · kept unchanged, edit in the file: {readOnly.join(", ")}</>}
              </span>
              {notices.map((n) => (
                <span key={n} className="txt-amber" style={{ fontSize: 12 }} data-testid="builder-notice">
                  <TriangleAlert size={12} aria-hidden /> {n}
                </span>
              ))}
              <div className="row">
                <label className="lbl" style={{ width: 60 }} htmlFor="b-slots">
                  Slots
                </label>
                <input id="b-slots" className="field mono" data-testid="builder-slots" value={slotsText} onChange={(e) => setSlotsText(e.target.value)} aria-invalid={!slotsOk} />
                <label className="lbl" htmlFor="b-wafer">
                  Wafer
                </label>
                <input id="b-wafer" className="field mono" style={{ width: 80 }} type="number" min={99.5} max={100.5} step={0.01} value={waferD} onChange={(e) => setWaferD(Number(e.target.value))} />
              </div>
              <div className="row wrap">
                <button className="btn" data-testid="editor-validate" onClick={() => void validate()}>
                  <CircleCheck /> Validate
                </button>
                <span title={canSave ? "POST /recipes: SW-ORC validates the recipe and stores it under its version" : "viewers are read-only: saving needs the operator role"}>
                  <button className="btn" data-testid="recipe-save" disabled={!canSave || !unsaved} onClick={() => void saveToCell()}>
                    <CloudUpload /> {unsaved ? "Save to cell" : "Saved"}
                  </button>
                </span>
                <button className="btn primary" data-testid="editor-dryrun" disabled={planBusy || (unsaved && !canSave)} title="Save to the cell if changed, then POST /plan {recipe, version}: every step and move checked on the twin" onClick={() => void dryRun()}>
                  <FlaskConical /> {planBusy ? "Dry run..." : "Dry run"}
                </button>
                {plan && planFor && <PlanChip />}
              </div>
              {versionClash && (
                <span className="txt-amber" style={{ fontSize: 12 }} data-testid="builder-version-clash">
                  {name} {version} already exists on the cell: bump the version to save this recipe
                </span>
              )}
              {plan && planFor && plan.recipe && (
                <span className="muted mono" style={{ fontSize: 12 }} data-testid="builder-plan-recipe" data-version={plan.recipe.version} data-source={plan.recipe.source}>
                  planned {plan.recipe.name} {plan.recipe.version} ({plan.recipe.source}) · {plan.steps.length} steps · {plan.est_total_s.toFixed(1)} s
                </span>
              )}
              <div className="row wrap">
                <button className="btn" data-testid="builder-to-production" disabled={!(plan && planFor && plan.ok)} title="Open this recipe in Production (guided) to Reset and Start it, with the 3D view" onClick={() => a.setWorkspace("guided")}>
                  <ListChecks /> Run in Production
                </button>
                <button className="btn" onClick={() => void save("yaml")} data-testid="export-yaml">
                  <Download /> YAML
                </button>
                <button className="btn" onClick={() => void save("recipe-json")} data-testid="export-recipe-json">
                  <Download /> JSON
                </button>
              </div>
              <FieldErrors errors={errors} />
            </div>
          </section>
        ) : (
          <section className="panel" aria-label="Sequence">
            <div className="panel-h">
              <FileJson aria-hidden /> Sequence
            </div>
            <div className="panel-b col">
              <input className="field mono" aria-label="Sequence name" data-testid="sequence-name" value={seqName} onChange={(e) => setSeqName(e.target.value.replace(/[^A-Za-z0-9_.-]/g, "-"))} />
              <div className="row wrap">
                <button className="btn" data-testid="editor-validate" onClick={() => void validate()}>
                  <CircleCheck /> Validate
                </button>
                <button className="btn primary" data-testid="editor-dryrun" disabled={planBusy} onClick={() => void dryRun()}>
                  <FlaskConical /> Dry run
                </button>
                {plan && planFor && <PlanChip />}
              </div>
              <div className="row wrap">
                <button className="btn" data-testid="builder-to-manual" disabled={!(plan && planFor && plan.ok)} title="Open Manual (advanced): Start sequence runs exactly this dry-run step list" onClick={() => a.setWorkspace("advanced")}>
                  <ListChecks /> Run in Manual
                </button>
                <button className="btn" onClick={() => void save("json")} data-testid="export-json">
                  <Download /> JSON
                </button>
                <button className="btn" onClick={() => void save("graph")} data-testid="export-graph">
                  <Download /> Graph
                </button>
                <button className="btn" onClick={() => void save("msl")} data-testid="export-msl">
                  <FileCode /> MSL
                </button>
              </div>
              <FieldErrors errors={errors} />
            </div>
          </section>
        )}
        <section className="panel fill" aria-label="Node inspector">
          <div className="panel-h">
            <Settings2 aria-hidden /> {edge ? "Connection" : "Node inspector"}
            {sel && !isProtected(sel) && (
              <span className="actions">
                <button className="btn ghost icon" aria-label="Delete node" data-testid="node-delete" onClick={deleteSelection}>
                  <Trash2 />
                </button>
              </span>
            )}
          </div>
          <div className="panel-b col">
            {edge ? (
              <>
                <span className="mono" data-testid="edge-info">
                  {edge.source} {"->"} {edge.target}
                </span>
                <button className="btn" data-testid="edge-delete" onClick={deleteSelection}>
                  <Unlink /> Disconnect
                </button>
              </>
            ) : !sel || isProtected(sel) ? (
              <span className="muted">
                {sel?.type === "wafer"
                  ? "Per wafer: the steps above it run once per run (recipe start), the steps below it for every cassette slot (recipe flow). It cannot be deleted."
                  : "Select a node or a connection. Delete removes the selection; Ctrl+Z undoes."}
              </span>
            ) : (
              <>
                <table className="kv">
                  <tbody>
                    <tr>
                      <th>Node</th>
                      <td className="mono">{sel.id}</td>
                    </tr>
                    <tr>
                      <th>Action</th>
                      <td className="mono">{sel.data.action}</td>
                    </tr>
                    {kind === "recipe" && (
                      <tr>
                        <th>Runs</th>
                        <td>{order.order.findIndex((n) => n.type === "wafer") > selIdx ? "once per run (start)" : "per wafer (flow)"}</td>
                      </tr>
                    )}
                  </tbody>
                </table>
                <label className="lbl">Label</label>
                <input
                  className="field"
                  data-testid="node-label"
                  value={sel.data.meta ? (sel.data.meta.label ?? "") : (sel.data.label ?? "")}
                  placeholder={sel.data.meta?.id ?? sel.data.action}
                  onChange={(e) => {
                    const v = e.target.value;
                    updateNode(sel.id, (d) => (d.meta ? { ...d, label: v || d.meta.id || d.action, meta: { ...d.meta, label: v || undefined } } : { ...d, label: v }));
                  }}
                />
                {kind === "recipe" && sel.data.meta && (
                  <>
                    <div className="row">
                      <label className="lbl" style={{ width: 70 }} htmlFor="n-sid">
                        Step id
                      </label>
                      <input
                        id="n-sid"
                        className="field mono"
                        data-testid="node-step-id"
                        value={sel.data.meta.id ?? ""}
                        title="the recipe step id (W01.<id> in the plan); letters, digits, _ . -, at most 40"
                        onChange={(e) => {
                          const v = e.target.value.replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 40);
                          updateNode(sel.id, (d) => ({ ...d, label: d.meta?.label ?? (v || d.action), meta: { ...d.meta!, id: v || undefined } }));
                        }}
                      />
                    </div>
                    {sel.data.meta.id && graph.nodes.some((n) => n.id !== sel.id && n.data.meta?.id === sel.data.meta?.id) && (
                      <span className="txt-red" style={{ fontSize: 12 }} data-testid="node-step-id-dup">
                        step id {sel.data.meta.id} is used by another step
                      </span>
                    )}
                    <div className="row">
                      <label className="lbl" style={{ width: 70 }} htmlFor="n-seg">
                        Segment
                      </label>
                      <select
                        id="n-seg"
                        className="field"
                        data-testid="node-segment"
                        value={sel.data.meta.segment ?? ""}
                        title="Scheduler segment for interleaving wafers (SW-ORC-R10)"
                        onChange={(e) => updateNode(sel.id, (d) => ({ ...d, meta: { ...d.meta!, segment: (e.target.value || undefined) as Segment | undefined } }))}
                      >
                        <option value="">(none: front)</option>
                        {SEGMENTS.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </div>
                    {(sel.data.meta.pre?.length || sel.data.meta.post?.length) && (
                      <span className="muted" style={{ fontSize: 12 }} data-testid="node-interlocks">
                        Interlocks (kept unchanged, edit in the file): {sel.data.meta.pre?.length ? `pre ${sel.data.meta.pre.join(", ")}` : ""} {sel.data.meta.post?.length ? `post ${sel.data.meta.post.join(", ")}` : ""}
                      </span>
                    )}
                  </>
                )}
                <label className="lbl">Parameters</label>
                {info && (
                  <table className="grid params" data-testid="node-schema">
                    <thead>
                      <tr>
                        <th>Name</th>
                        <th>Type / values</th>
                        <th>Range</th>
                      </tr>
                    </thead>
                    <tbody>
                      {schemaRows(info.schema).map((r) => (
                        <tr key={r.k} title={r.desc}>
                          <td className="mono">
                            {r.k}
                            {r.req ? " *" : ""}
                          </td>
                          <td className="mono" style={{ whiteSpace: "normal" }}>
                            {r.type}
                          </td>
                          <td className="mono">{r.range}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                <label className="lbl">Arguments (JSON, checked against the action schema as you type{kind === "recipe" ? '; "{slot}" and "@current" allowed' : ""})</label>
                <textarea className="field mono" rows={6} data-testid="node-args" aria-invalid={draft.errors.length > 0} value={argsDraft} onChange={(e) => setArgsDraft(e.target.value)} spellCheck={false} />
                {draft.errors.length > 0 && <FieldErrors errors={draft.errors} />}
                <div className="row">
                  <button className="btn" data-testid="node-apply" disabled={draft.errors.length > 0 || !draft.data} onClick={applyArgs} title={draft.errors.length ? "fix the arguments first" : "apply the arguments to the node"}>
                    Apply
                  </button>
                  <button className="btn ghost" data-testid="node-revert" onClick={() => setArgsDraft(JSON.stringify(sel.data.args ?? {}, null, 1))}>
                    Revert
                  </button>
                </div>
                <span className="muted" style={{ fontSize: 12 }}>
                  {info?.summary}
                </span>
              </>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

async function saveText(name: string, text: string): Promise<void> {
  const d = desktop();
  if (d) {
    await d.saveText(name, text);
    return;
  }
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
