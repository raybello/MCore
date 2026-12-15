"use client";
import {
  ChevronDown,
  ChevronRight,
  CircleCheck,
  CircleDashed,
  Disc,
  FolderTree,
  ListTree,
  OctagonX,
  Package,
  Play,
  Settings2,
  TriangleAlert,
  Wrench,
} from "lucide-react";
import { useState } from "react";
import { productRows, type ActivityNode } from "@/lib/activities";
import type { StepRunState } from "@/state/store";
import { useActions, useApp } from "./context";
import { useFrame } from "./Workbench";

type View = "process" | "product" | "resource";

export function ActivitiesPanel() {
  const [view, setView] = useState<View>("process");
  return (
    <section className="panel fill" aria-label="Activities process tree">
      <div className="panel-h">
        <ListTree aria-hidden /> Activities process tree
      </div>
      <div className="subtabs" role="tablist">
        {(["process", "product", "resource"] as const).map((v) => (
          <button key={v} className="tab" role="tab" aria-selected={view === v} onClick={() => setView(v)}>
            {v === "process" ? "Process" : v === "product" ? "Product" : "Resource"}
          </button>
        ))}
      </div>
      <div className="panel-b flush grow">{view === "process" ? <ProcessTree /> : view === "product" ? <ProductView /> : <ResourceView />}</div>
    </section>
  );
}

function ProcessTree() {
  const tree = useApp((s) => s.tree);
  if (!tree) return <p className="muted" style={{ padding: 8 }}>Open a recipe (guided) or a sequence (advanced) to see its activities.</p>;
  return (
    <ul className="tree" data-testid="activities-tree">
      <TreeNode n={tree} depth={0} />
    </ul>
  );
}

function StatusIcon({ status, run }: { status?: string; run?: StepRunState }) {
  if (run === "refused") return <OctagonX className="st-red" aria-label="refused" />;
  if (run === "running") return <Play className="st-ok" aria-label="running" />;
  if (run === "done") return <CircleCheck className="st-ok" aria-label="done" />;
  if (status === "red") return <OctagonX className="st-red" aria-label="red: collision or refused" />;
  if (status === "amber") return <TriangleAlert className="st-amber" aria-label="amber: below a rule" />;
  if (status === "ok") return <CircleCheck className="st-ok" aria-label="dry run ok" />;
  return <CircleDashed aria-label="not planned" />;
}

function TreeNode({ n, depth }: { n: ActivityNode; depth: number }) {
  const [open, setOpen] = useState(depth < 3);
  const sel = useApp((s) => s.selectedStep);
  const runSteps = useApp((s) => s.runSteps);
  const cur = useApp((s) => s.currentStep);
  const bps = useApp((s) => s.breakpoints);
  const a = useActions();
  const isStep = n.stepIndex !== undefined;
  const stepId = n.key;
  const program = useApp((s) => s.program);
  const id = isStep ? (program?.steps[n.stepIndex!]?.id ?? "") : "";
  const bp = isStep && bps.includes(id);
  const icon =
    n.kind === "program" ? <FolderTree /> : n.kind === "operation" ? <Package /> : n.kind === "toolchange" ? <Wrench /> : <Settings2 />;
  const cls = ["tnode", isStep && sel === n.stepIndex ? "sel" : "", isStep && cur === n.stepIndex ? "cur" : "", n.status === "red" ? "red" : n.status === "amber" ? "amber" : ""].join(" ");
  return (
    <li>
      <div
        className={cls}
        style={{ paddingLeft: 4 + depth * 2 }}
        data-testid={isStep ? `tree-step-${n.stepIndex}` : `tree-${stepId}`}
        data-status={n.status ?? "none"}
        onClick={() => (isStep ? a.selectStep(sel === n.stepIndex ? null : n.stepIndex!) : setOpen(!open))}
        title={n.detail}
      >
        {n.children.length > 0 ? (
          <button className="btn ghost icon" style={{ minHeight: 18, minWidth: 18, padding: 0 }} aria-label={open ? "Collapse" : "Expand"} onClick={(e) => { e.stopPropagation(); setOpen(!open); }}>
            {open ? <ChevronDown /> : <ChevronRight />}
          </button>
        ) : (
          <span style={{ width: 18 }} />
        )}
        <StatusIcon status={n.status} run={isStep ? runSteps[n.stepIndex!] : undefined} />
        {icon}
        <span className="lbl">{n.label}</span>
        {n.detail && n.kind !== "operation" && <span className="det">{n.action}</span>}
        {isStep && (
          <button
            className="btn ghost icon"
            style={{ marginLeft: "auto", minHeight: 20, minWidth: 20, padding: 0 }}
            aria-label={bp ? `Remove breakpoint before ${id}` : `Breakpoint before ${id}`}
            title="Breakpoint: PackML Hold before this step"
            data-testid={`bp-${n.stepIndex}`}
            onClick={(e) => {
              e.stopPropagation();
              a.toggleBreakpoint(id);
            }}
          >
            <Disc className={bp ? "bp" : ""} style={{ opacity: bp ? 1 : 0.35 }} />
          </button>
        )}
      </div>
      {open && n.children.length > 0 && (
        <ul>
          {n.children.map((c) => (
            <TreeNode key={c.key} n={c} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  );
}

function ProductView() {
  const f = useFrame(2);
  const rows = productRows(f?.wafers ?? {});
  return (
    <table className="grid">
      <thead>
        <tr>
          <th>Wafer (product)</th>
          <th>Location</th>
        </tr>
      </thead>
      <tbody>
        {rows.length === 0 && (
          <tr>
            <td colSpan={2} className="muted">No wafers loaded</td>
          </tr>
        )}
        {rows.map((r) => (
          <tr key={r.id}>
            <td className="mono">{r.id}</td>
            <td className="mono">{r.location}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function ResourceView() {
  const twin = useApp((s) => s.twin);
  const f = useFrame(2);
  return (
    <table className="grid">
      <thead>
        <tr>
          <th>Resource (unit)</th>
          <th>Geometry</th>
        </tr>
      </thead>
      <tbody>
        {(twin?.units ?? []).map((u) => (
          <tr key={u.id}>
            <td className="mono">{u.id}</td>
            <td className="muted">{u.source ?? "none"}</td>
          </tr>
        ))}
        {Object.entries(f?.tools ?? {}).map(([t, loc]) => (
          <tr key={t}>
            <td className="mono">tool {t}</td>
            <td className="mono">{loc}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
