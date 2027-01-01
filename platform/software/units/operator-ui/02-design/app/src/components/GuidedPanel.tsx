"use client";
import { CircleCheck, CircleDot, Circle, FlaskConical, Play, Route, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { GUIDED_PATH, commandGate, modeGate, startGate } from "@/lib/packml";
import { planSummary } from "@/lib/plan";
import { useActions, useApp } from "./context";
import { clearanceText } from "@/lib/perf";
import { PerfSummaryLine } from "./PerformancePanel";
import { DryRunShieldPreview } from "./ShieldPanel";

const COMMANDS = ["Reset", "Hold", "Unhold", "Stop", "Abort", "Clear"] as const;

/** Production (guided) mode, SW-UI-R06: a workflow from the recipes; every PackML state in order; only allowed commands. */
export function GuidedPanel() {
  const a = useActions();
  const recipes = useApp((s) => s.recipes);
  const status = useApp((s) => s.status);
  const role = useApp((s) => s.role);
  const control = useApp((s) => s.control);
  const link = useApp((s) => s.link);
  const plan = useApp((s) => s.plan);
  const planBusy = useApp((s) => s.planBusy);
  const program = useApp((s) => s.program);
  const stepThrough = useApp((s) => s.stepThrough);
  const runParams = useApp((s) => s.runParams);
  const timing = useApp((s) => s.timing);
  const timings = useApp((s) => s.timings);
  const [recipe, setRecipe] = useState("");
  const [slotsText, setSlotsText] = useState(runParams.slots.join(","));
  const [waferD, setWaferD] = useState(runParams.waferD);
  const sv = { role, holdsLock: control?.you ?? false };
  const online = link === "live" || link === "stale";
  const state = status?.packml.state ?? "";
  const mode = status?.packml.mode;
  const slots = slotsText
    .split(",")
    .map((x) => Number(x.trim()))
    .filter((x) => Number.isInteger(x) && x >= 1 && x <= 5);
  const slotsOk = slots.length > 0 && slots.length === slotsText.split(",").filter((x) => x.trim()).length;
  // a built-in is chosen by name (planned as the built-in); an upload saved from the builder by name@version (MCORE-261)
  const programKey = program?.kind === "recipe" ? (recipes.find((r) => r.user && r.name === program.name && r.version === program.version) ? `${program.name}@${program.version}` : program.name) : "";
  const sel = recipe || programKey || recipes[0]?.name || "";
  const [selName, selVersion] = sel.includes("@") ? (sel.split("@") as [string, string]) : [sel, undefined];
  const start = startGate("recipe", status, sv, online);
  const canStart = start.enabled && program?.kind === "recipe" && plan !== null && state === "Idle";
  const pathIdx = GUIDED_PATH.indexOf(state as (typeof GUIDED_PATH)[number]);

  return (
    <section className="panel" aria-label="Production guided mode">
      <div className="panel-h">
        <Route aria-hidden /> Production (guided)
      </div>
      <div className="panel-b col">
        {mode !== "Production" && (
          <div className="row">
            <span className="txt tone-warn">Unit mode {mode}</span>
            <button className="btn" disabled={!modeGate("Production", status, sv, online).enabled} title={modeGate("Production", status, sv, online).hint} onClick={() => void a.setMode("Production")}>
              Switch to Production
            </button>
          </div>
        )}
        <div className="row">
          <label className="lbl" htmlFor="recipe" style={{ width: 70 }}>
            Recipe
          </label>
          <select id="recipe" className="field" data-testid="recipe-select" value={sel} onChange={(e) => setRecipe(e.target.value)}>
            {recipes.map((r) => (
              <option key={`${r.name}@${r.version}${r.user ? "u" : ""}`} value={r.user ? `${r.name}@${r.version}` : r.name}>
                {r.name} {r.version} {r.user ? "(saved on the cell) " : ""}{r.title ? `· ${r.title}` : ""}
              </option>
            ))}
          </select>
        </div>
        <div className="row">
          <label className="lbl" htmlFor="slots" style={{ width: 70 }}>
            Slots
          </label>
          <input id="slots" className="field mono" value={slotsText} onChange={(e) => setSlotsText(e.target.value)} aria-invalid={!slotsOk} title="cassette slots 1-5, comma separated" />
          <label className="lbl" htmlFor="waferd">
            Wafer
          </label>
          <input id="waferd" className="field mono" style={{ width: 80 }} type="number" min={99.5} max={100.5} step={0.01} value={waferD} onChange={(e) => setWaferD(Number(e.target.value))} title="lot wafer diameter mm (99.5-100.5, SW-ORC-R15)" />
        </div>
        {!slotsOk && <span className="txt-red" style={{ fontSize: 12 }}>$.cassette_slots: integers 1-5, comma separated</span>}
        <div className="row">
          <label className="lbl" htmlFor="timing" style={{ width: 70 }}>
            Timing
          </label>
          <select
            id="timing"
            className="field"
            data-testid="timing-select"
            value={timing}
            onChange={(e) => a.setTiming(e.target.value)}
            title={timings.find((t) => t.name === timing)?.description ?? "arm timing (GET /timings)"}
          >
            {timings.map((t) => (
              <option key={t.name} value={t.name} disabled={!t.available} title={t.description}>
                {t.name}
                {t.model_id ? ` · ${t.model_id}${t.stage ? ` [${t.stage}]` : ""}` : ""}
                {t.default ? " (default)" : ""}
                {t.available ? "" : " (unavailable)"}
              </option>
            ))}
          </select>
        </div>
        <div className="row wrap">
          <button
            className="btn"
            data-testid="guided-dryrun"
            disabled={!sel || !slotsOk || planBusy}
            onClick={(e) => {
              a.setRunParams(slots, waferD);
              void a.openRecipe(selName, slots, waferD, e.shiftKey, selVersion);
            }}
            title="POST /plan: every step checked on the twin and the interlocks, nothing moves (Shift+click to force recompute)"
          >
            <FlaskConical /> {planBusy ? "Dry run..." : "Dry run"}
          </button>
          <button className="btn primary" data-testid="guided-start" disabled={!canStart} title={canStart ? "Start (cycle start)" : start.hint || "Reset to Idle and dry run first"} onClick={() => void a.startProgram(slots, waferD)}>
            <Play /> Start
          </button>
          {plan && program?.kind === "recipe" && <PlanChip />}
        </div>
        {plan && program?.kind === "recipe" && <DryRunShieldPreview shield={plan.shield} />}
        <PerfSummaryLine />
        <label className="row" style={{ fontSize: 12 }} title="Hold before every step; the operator confirms each one">
          <input type="checkbox" data-testid="step-through" checked={stepThrough} onChange={(e) => a.setStepThrough(e.target.checked)} /> Step-through: confirm each step
        </label>
        {stepThrough && state === "Held" && (
          <button className="btn primary" data-testid="confirm-step" disabled={!commandGate("Unhold", status, sv, online).enabled} onClick={() => void a.command("Unhold")}>
            <ShieldCheck /> Confirm and continue
          </button>
        )}
        <PackMLCommands />
        <div className="ladder" data-testid="packml-ladder" aria-label="PackML states in order">
          {GUIDED_PATH.map((s, i) => (
            <div key={s} className={`st ${s === state ? "now" : pathIdx >= 0 && i < pathIdx ? "past" : ""}`} data-state={s}>
              {s === state ? <CircleDot /> : pathIdx >= 0 && i < pathIdx ? <CircleCheck /> : <Circle />} {s}
            </div>
          ))}
          {pathIdx < 0 && state && (
            <div className="st now" data-state={state}>
              <CircleDot /> {state}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export function PlanChip() {
  const plan = useApp((s) => s.plan);
  if (!plan) return null;
  const s = planSummary(plan);
  const m = plan.summary?.min_clearance;
  return (
    <span
      className={`txt tone-${plan.status === "ok" ? "ok" : plan.status}`}
      data-testid="plan-status"
      data-status={plan.status}
      data-cache={plan.cache?.hit ? "hit" : "miss"}
      title={m ? `tightest clearance ${clearanceText(m)} (${m.a} to ${m.b}${m.b_part ? `/${m.b_part}` : ""}, step ${m.step})` : undefined}
    >
      Dry run {plan.status.toUpperCase()} · {s.ok} ok {s.amber ? `· ${s.amber} amber ` : ""}
      {s.red ? `· ${s.red} red ` : ""}· {s.minutes} min{plan.cache?.hit ? " · cached" : ""}
    </span>
  );
}

/** The PackML commands SW-ORC allows now (Reset, Hold, ...), for the lock holder; in Production and in Manual. */
export function PackMLCommands() {
  const a = useActions();
  const status = useApp((s) => s.status);
  const role = useApp((s) => s.role);
  const control = useApp((s) => s.control);
  const link = useApp((s) => s.link);
  const sv = { role, holdsLock: control?.you ?? false };
  const online = link === "live" || link === "stale";
  return (
    <div className="cmdgrid" role="group" aria-label="PackML commands">
      {COMMANDS.map((c) => {
        const g = commandGate(c, status, sv, online);
        return (
          <button key={c} className={`btn ${c === "Abort" ? "danger" : ""}`} data-testid={`cmd-${c}`} disabled={!g.enabled} title={g.hint || `PackML ${c}`} onClick={() => void a.command(c)}>
            {c}
          </button>
        );
      })}
    </div>
  );
}
