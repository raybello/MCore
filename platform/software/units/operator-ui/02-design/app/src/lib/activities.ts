// Activities process tree (PPR "Process" view, SW-UI-R09, R16): program -> per-wafer operations -> tool changes as their
// own nodes with the operations under them, as in DELMIA / Process Simulate activity trees (SW-ORC design §2.4).
import type { PlanStep, SequenceStep, Status3 } from "@/types/api";
import { isToolChange } from "./sequence";

export type ActivityKind = "program" | "operation" | "toolchange" | "step";

export interface ActivityNode {
  key: string;
  label: string;
  detail?: string;
  kind: ActivityKind;
  stepIndex?: number;
  action?: string;
  status?: Status3;
  children: ActivityNode[];
}

export type StepLike = Pick<SequenceStep, "action" | "args" | "label"> & { id?: string; wafer?: string | null };

function stepLabel(s: StepLike): string {
  const id = s.id ?? s.action;
  return id.includes(".") ? id.slice(id.indexOf(".") + 1) : id;
}

function stepDetail(s: StepLike): string {
  const a = s.args ?? {};
  const parts = Object.entries(a).map(([k, v]) => `${k}=${Array.isArray(v) ? `[${v.join(",")}]` : String(v)}`);
  return [s.action, ...parts].join(" ");
}

/** Build the tree from the compiled (scheduled) step list; plan statuses are attached per step and rolled up. */
export function buildActivities(programName: string, steps: StepLike[], plan: PlanStep[] | null = null): ActivityNode {
  const status = new Map<number, Status3>((plan ?? []).map((p) => [p.index, p.status]));
  const root: ActivityNode = { key: "program", label: programName, kind: "program", children: [] };
  let op: ActivityNode | null = null;
  let tc: ActivityNode | null = null;
  let tcCount = 0;
  steps.forEach((s, i) => {
    const opKey = s.wafer ? `wafer:${s.wafer}` : "cell";
    if (!op || op.key !== opKey) {
      const existing = root.children.find((c) => c.key === opKey);
      op = existing ?? {
        key: opKey,
        label: s.wafer ? `Part operation ${s.wafer}` : "Cell operation",
        detail: s.wafer ? "wafer flow" : "once per run",
        kind: "operation",
        children: [],
      };
      if (!existing) root.children.push(op);
      tc = null;
    }
    const node: ActivityNode = {
      key: `step:${i}`,
      label: stepLabel(s),
      detail: stepDetail(s),
      kind: isToolChange(s.action) ? "toolchange" : "step",
      stepIndex: i,
      action: s.action,
      status: status.get(i),
      children: [],
    };
    if (node.kind === "toolchange") {
      tcCount += 1;
      const tool = typeof s.args?.tool === "string" ? s.args.tool : "";
      node.label = `Tool change.${tcCount}${tool ? ` (${tool})` : ""}`;
      op.children.push(node);
      tc = node;
    } else if (tc) tc.children.push(node);
    else op.children.push(node);
  });
  rollUp(root);
  return root;
}

function rollUp(n: ActivityNode): Status3 | undefined {
  let worst: Status3 | undefined = n.status;
  for (const c of n.children) {
    const s = rollUp(c);
    if (s === "red" || (s === "amber" && worst !== "red") || (s === "ok" && worst === undefined)) worst = s;
  }
  n.status = worst;
  return worst;
}

/** Flat list in display order (for keyboard navigation and tests). */
export function flatten(n: ActivityNode): ActivityNode[] {
  return [n, ...n.children.flatMap(flatten)];
}

/** PPR "Product" view: wafers and where they are now. */
export function productRows(wafers: Record<string, string>): Array<{ id: string; location: string }> {
  return Object.entries(wafers)
    .map(([id, location]) => ({ id, location }))
    .sort((a, b) => a.id.localeCompare(b.id));
}

/** Recipe document -> step list for the tree before a schedule exists (start steps + one wafer's flow). */
export function recipeSteps(recipe: { start?: StepLike[]; flow: StepLike[] }): StepLike[] {
  return [
    ...(recipe.start ?? []).map((s) => ({ ...s, wafer: null })),
    ...recipe.flow.map((s) => ({ ...s, wafer: "W01" })),
  ];
}
