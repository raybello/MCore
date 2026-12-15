"use client";
import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import { Box, CircleCheck, Cpu, Download, FileCode, FileJson, FlaskConical, Flag, OctagonX, Settings2, Trash2, TriangleAlert, Upload, Wrench } from "lucide-react";
import { useMemo, useRef, useState, type ChangeEvent } from "react";
import { graphDocument, graphToSteps, isToolChange, sequenceDocument, START_ID, stepsToGraph, stepsToMsl, type FlowNode } from "@/lib/sequence";
import { checkUpload, parseJson } from "@/lib/validate";
import type { FieldError, SequenceStep, Status3 } from "@/types/api";
import { desktop, useActions, useApp } from "./context";
import { FieldErrors } from "./AdvancedPanel";
import { PlanChip } from "./GuidedPanel";

type NodeData = { action?: string; args?: Record<string, unknown>; label?: string; status?: Status3 | undefined };
type FNode = Node<NodeData>;

function ActionNode({ data, selected, type }: NodeProps<FNode>) {
  const start = type === "start";
  const st = data.status;
  const icon = start ? <Flag /> : isToolChange(data.action ?? "") ? <Wrench /> : data.action?.startsWith("move") || data.action === "transfer" || data.action === "park" ? <Cpu /> : <Settings2 />;
  return (
    <div className={`fnode ${start ? "start" : ""} ${selected ? "sel" : ""} ${st === "red" ? "red" : st === "amber" ? "amber" : ""}`} data-testid={`fnode-${data.label ?? ""}`} data-status={st ?? "none"}>
      {!start && <Handle type="target" position={Position.Top} />}
      <div className="t">
        {icon}
        {start ? "Start" : (data.label ?? data.action)}
        {st === "red" && <OctagonX className="txt-red" aria-label="red" />}
        {st === "amber" && <TriangleAlert className="txt-amber" aria-label="amber" />}
        {st === "ok" && <CircleCheck className="txt-ok" aria-label="ok" />}
      </div>
      {!start && <div className="a">{[data.action, ...Object.entries(data.args ?? {}).map(([k, v]) => `${k}=${JSON.stringify(v)}`)].join(" ")}</div>}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

const NODE_TYPES = { start: ActionNode, action: ActionNode };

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

function toFlow(nodes: FlowNode[]): FNode[] {
  return nodes.map((n) => ({ id: n.id, type: n.type ?? "action", position: n.position, data: { ...n.data } }));
}

export function SequenceEditor() {
  const a = useActions();
  const actions = useApp((s) => s.actions);
  const plan = useApp((s) => s.plan);
  const program = useApp((s) => s.program);
  const initial = useMemo(
    () =>
      stepsToGraph([
        { id: "fork", action: "couple_tool", args: { tool: "fork" }, label: "couple fork" },
        { id: "load", action: "transfer", args: { from: "WIO-CAS", slot: 1, to: "WIO-PAL" }, label: "load" },
        { id: "align", action: "prealign", args: {}, label: "prealign" },
      ]),
    [],
  );
  const [nodes, setNodes, onNodesChange] = useNodesState<FNode>(toFlow(initial.nodes));
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(initial.edges);
  const [selId, setSelId] = useState<string | null>(null);
  const [errors, setErrors] = useState<FieldError[]>([]);
  const [name, setName] = useState("my-sequence");
  const [argsDraft, setArgsDraft] = useState<string>("");
  const fileRef = useRef<HTMLInputElement>(null);
  const counter = useRef(1);

  const sel = nodes.find((n) => n.id === selId) ?? null;
  // plan status per node (plan step ids are the node ids for a graph-compiled sequence)
  const statusById = useMemo(() => {
    const m = new Map<string, Status3>();
    if (program?.kind === "sequence" && program.name === name && plan) for (const s of plan.steps) m.set(s.id, s.status);
    return m;
  }, [plan, program, name]);
  const shown = nodes.map((n) => ({ ...n, data: { ...n.data, status: statusById.get(n.id) } }));

  function add(action: string) {
    const info = actions.find((x) => x.name === action);
    const id = `${action}_${counter.current++}`;
    const last = nodes.reduce((m, n) => (n.position.y > m.position.y ? n : m), nodes[0]!);
    const node: FNode = { id, type: "action", position: { x: last.position.x, y: last.position.y + 96 }, data: { action, args: info ? defaultsFor(info.schema) : {}, label: action } };
    setNodes([...nodes, node]);
    const tail = nodes.find((n) => !edges.some((e) => e.source === n.id));
    if (tail) setEdges([...edges, { id: `e-${tail.id}-${id}`, source: tail.id, target: id }]);
    setSelId(id);
    setArgsDraft(JSON.stringify(node.data.args ?? {}, null, 1));
  }

  function currentSteps(): { steps: SequenceStep[]; errors: FieldError[] } {
    const flowNodes: FlowNode[] = nodes.map((n) => ({ id: n.id, type: n.type, position: n.position, data: { action: n.data.action, args: n.data.args, label: n.data.label } }));
    const r = graphToSteps(flowNodes, edges.map((e) => ({ id: e.id, source: e.source, target: e.target })));
    if (r.errors.length) return r;
    const graphErrs = a.validator.validateDocument("graph", graphDocument(flowNodes, r.errors.length ? [] : edges.map((e) => ({ id: e.id, source: e.source, target: e.target }))));
    const seqErrs = a.validator.validateSequence(sequenceDocument(r.steps, name));
    return { steps: r.steps, errors: [...graphErrs, ...seqErrs] };
  }

  async function validate(): Promise<SequenceStep[] | null> {
    const r = currentSteps();
    if (r.errors.length) {
      setErrors(r.errors);
      a.say("error", "Sequence invalid (checked in the app against the SW-ORC schemas)", r.errors);
      return null;
    }
    try {
      const flowNodes: FlowNode[] = nodes.map((n) => ({ id: n.id, type: n.type, position: n.position, data: { action: n.data.action, args: n.data.args, label: n.data.label } }));
      const c = await a.api.compile("graph", graphDocument(flowNodes, edges.map((e) => ({ id: e.id, source: e.source, target: e.target }))));
      setErrors([]);
      return c.steps;
    } catch (e) {
      const errs = (e as { errors?: FieldError[] }).errors ?? [{ path: "$", reason: String(e) }];
      setErrors(errs);
      a.say("error", "SW-ORC refused the sequence", errs);
      return null;
    }
  }

  async function dryRun() {
    const steps = await validate();
    if (steps) await a.dryRunSteps(steps, name);
  }

  function loadSteps(steps: SequenceStep[]) {
    const g = stepsToGraph(steps);
    setNodes(toFlow(g.nodes));
    setEdges(g.edges);
    setSelId(null);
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
    if (chk.kind === "json") {
      const p = parseJson(chk.text);
      if (!p.ok) {
        setErrors(p.errors);
        a.say("error", `Import refused: ${f.name}`, p.errors);
        return;
      }
      const doc = p.data as Record<string, unknown>;
      const isGraph = typeof doc === "object" && doc !== null && "nodes" in doc;
      const errs = isGraph ? a.validator.validateDocument("graph", doc) : a.validator.validateSequence(doc);
      if (errs.length) {
        setErrors(errs);
        a.say("error", `Import refused: ${f.name} does not match the SW-ORC ${isGraph ? "graph" : "sequence"} schema`, errs);
        return;
      }
      if (isGraph) {
        const g = doc as unknown as { nodes: FlowNode[]; edges: Array<{ id?: string; source: string; target: string }> };
        setNodes(toFlow(g.nodes.map((n, i) => ({ ...n, position: n.position ?? { x: 0, y: i * 96 }, data: n.data ?? {} }))));
        setEdges(g.edges.map((x, i) => ({ id: x.id ?? `e${i}`, source: x.source, target: x.target })));
      } else loadSteps((doc as { steps: SequenceStep[] }).steps);
      setErrors([]);
      a.say("ok", `Imported ${f.name}`);
      return;
    }
    // MSL and YAML are compiled by SW-ORC; nothing imported runs in the app
    try {
      const r = await a.api.upload(f.name, chk.text);
      loadSteps(r.steps);
      setErrors([]);
      a.say("ok", `Imported ${f.name} (${r.kind}, compiled by SW-ORC)`);
    } catch (x) {
      const errs = (x as { errors?: FieldError[] }).errors ?? [{ path: "file", reason: String(x) }];
      setErrors(errs);
      a.say("error", `Import refused by SW-ORC: ${f.name}`, errs);
    }
  }

  async function save(kind: "json" | "graph" | "msl") {
    const r = currentSteps();
    const flowNodes: FlowNode[] = nodes.map((n) => ({ id: n.id, type: n.type, position: n.position, data: { action: n.data.action, args: n.data.args, label: n.data.label } }));
    if (kind !== "graph" && r.errors.length) {
      setErrors(r.errors);
      return;
    }
    const text =
      kind === "graph"
        ? JSON.stringify(graphDocument(flowNodes, edges.map((e) => ({ id: e.id, source: e.source, target: e.target }))), null, 2)
        : kind === "json"
          ? JSON.stringify(sequenceDocument(r.steps, name), null, 2)
          : stepsToMsl(r.steps, name);
    const file = `${name}${kind === "graph" ? ".graph.json" : kind === "json" ? ".json" : ".msl"}`;
    await saveText(file, text);
    a.say("ok", `Exported ${file}`);
    (window.__mcore ??= {}).lastExport = { file, text };
  }

  function applyArgs() {
    if (!sel) return;
    const p = parseJson(argsDraft);
    if (!p.ok) {
      setErrors(p.errors);
      return;
    }
    const errs = a.validator.validateArgs(sel.data.action ?? "", p.data, `$.nodes[${sel.id}].data.args`);
    setErrors(errs);
    setNodes(nodes.map((n) => (n.id === sel.id ? { ...n, data: { ...n.data, args: p.data as Record<string, unknown> } } : n)));
  }

  const cats = [...new Set(actions.map((x) => x.category))];
  return (
    <div className="main editor">
      <div className="side left">
        <section className="panel fill palette" aria-label="Action palette">
          <div className="panel-h">
            <Box aria-hidden /> Action catalogue
          </div>
          <div className="panel-b">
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
      <div className="flow" data-testid="flow-canvas">
        <ReactFlow
          nodes={shown}
          edges={edges}
          nodeTypes={NODE_TYPES}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={(c: Connection) => setEdges((es) => addEdge({ ...c, id: `e-${c.source}-${c.target}` }, es))}
          onNodeClick={(_, n) => {
            setSelId(n.id);
            setArgsDraft(JSON.stringify(n.data.args ?? {}, null, 1));
          }}
          fitView
          fitViewOptions={{ maxZoom: 1, padding: 0.2 }}
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={16} />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
      <div className="side right">
        <section className="panel" aria-label="Sequence">
          <div className="panel-h">
            <FileJson aria-hidden /> Sequence
          </div>
          <div className="panel-b col">
            <input className="field mono" aria-label="Sequence name" value={name} onChange={(e) => setName(e.target.value.replace(/[^A-Za-z0-9_.-]/g, "-"))} />
            <div className="row wrap">
              <button className="btn" data-testid="editor-validate" onClick={() => void validate().then((s) => s && a.say("ok", `Valid: ${s.length} steps (SW-ORC compile)`))}>
                <CircleCheck /> Validate
              </button>
              <button className="btn primary" data-testid="editor-dryrun" onClick={() => void dryRun()}>
                <FlaskConical /> Dry run
              </button>
              {plan && program?.kind === "sequence" && program.name === name && <PlanChip />}
            </div>
            <div className="row wrap">
              <button className="btn" onClick={() => fileRef.current?.click()} data-testid="editor-import">
                <Upload /> Import
              </button>
              <input ref={fileRef} type="file" accept=".json,.msl,.yaml,.yml" hidden data-testid="import-file" onChange={(e) => void onFile(e)} />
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
        <section className="panel fill" aria-label="Node inspector">
          <div className="panel-h">
            <Settings2 aria-hidden /> Node inspector
            {sel && sel.id !== START_ID && (
              <span className="actions">
                <button
                  className="btn ghost icon"
                  aria-label="Delete node"
                  onClick={() => {
                    setNodes(nodes.filter((n) => n.id !== sel.id));
                    setEdges(edges.filter((e) => e.source !== sel.id && e.target !== sel.id));
                    setSelId(null);
                  }}
                >
                  <Trash2 />
                </button>
              </span>
            )}
          </div>
          <div className="panel-b col">
            {!sel || sel.type === "start" ? (
              <span className="muted">Select a node. Click an action in the catalogue to append it.</span>
            ) : (
              <>
                <table className="kv">
                  <tbody>
                    <tr>
                      <th>Node</th>
                      <td>{sel.id}</td>
                    </tr>
                    <tr>
                      <th>Action</th>
                      <td>{sel.data.action}</td>
                    </tr>
                  </tbody>
                </table>
                <label className="lbl">Label</label>
                <input className="field" value={sel.data.label ?? ""} onChange={(e) => setNodes(nodes.map((n) => (n.id === sel.id ? { ...n, data: { ...n.data, label: e.target.value } } : n)))} />
                <label className="lbl">Arguments (JSON, checked against the action schema)</label>
                <textarea className="field" rows={6} data-testid="node-args" value={argsDraft} onChange={(e) => setArgsDraft(e.target.value)} spellCheck={false} />
                <button className="btn" data-testid="node-apply" onClick={applyArgs}>
                  Apply
                </button>
                <span className="muted" style={{ fontSize: 12 }}>{actions.find((x) => x.name === sel.data.action)?.summary}</span>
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
