"use client";
import { FlaskConical, Hand, KeyRound, Minus, Move3d, Play, Plus, Workflow } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { actionAllowed, commandGate, modeGate, startGate } from "@/lib/packml";
import { parseJson } from "@/lib/validate";
import type { FieldError, PackMLMode } from "@/types/api";
import { useActions, useApp } from "./context";
import { PackMLCommands, PlanChip } from "./GuidedPanel";
import { useFrame } from "./Workbench";

/**
 * Manual (advanced) mode, SW-UI-R07: any action, jog or sequence; everything goes through the SW-ORC dry run first
 * (POST /plan, or /manual/action which plans before it moves). Maintenance = development mode, key switch only.
 */
export function AdvancedPanel() {
  const a = useActions();
  const status = useApp((s) => s.status);
  const role = useApp((s) => s.role);
  const control = useApp((s) => s.control);
  const link = useApp((s) => s.link);
  const actions = useApp((s) => s.actions);
  const program = useApp((s) => s.program);
  const plan = useApp((s) => s.plan);
  const sv = { role, holdsLock: control?.you ?? false };
  const online = link === "live" || link === "stale";
  const mode = status?.packml.mode;
  const [action, setAction] = useState("lid");
  const info = actions.find((x) => x.name === action);
  const [argsText, setArgsText] = useState('{"station": "CTS-SPN", "position": "open"}');
  const parsed = parseJson(argsText);
  const errors: FieldError[] = parsed.ok ? a.validator.validateArgs(action, parsed.data) : parsed.errors;
  const allowed = info ? actionAllowed(info.modes, status) : false;
  const exec = commandGate("Start", status, sv, online); // role + lock + online; Start itself is SW-ORC's
  const canExec = online && sv.holdsLock && role !== "viewer" && mode !== "Production" && allowed && errors.length === 0;
  const startSeq = startGate("sequence", status, sv, online);

  return (
    <>
      <section className="panel" aria-label="Manual advanced mode">
        <div className="panel-h">
          <Hand aria-hidden /> Manual (advanced)
        </div>
        <div className="panel-b col">
          <div className="row wrap" role="group" aria-label="Unit mode">
            {(["Manual", "Maintenance", "Production"] as PackMLMode[]).map((m) => {
              const g = modeGate(m, status, sv, online);
              // a mode button only sends a request (POST /mode); the mode shown is the one SW-ORC reports. Maintenance
              // (development mode) is hardware-keyed (ARM-INT 6.3, ADR-0014): disabled unless SW-ORC reads the key in MAINT
              const tip =
                m === "Maintenance"
                  ? g.enabled
                    ? "Request development mode: SW-ORC checks the key switch and the enabling device"
                    : g.reason === "mode"
                      ? "Development mode needs the hardware key switch in MAINT (SW-ORC reads it from the IOB)"
                      : g.hint
                  : g.hint || `Request unit mode ${m}`;
              return (
                <span key={m} title={tip} data-testid={`mode-${m}-wrap`}>
                  <button className={`btn ${mode === m ? "active" : ""}`} data-testid={`mode-${m}`} disabled={mode === m || !g.enabled} aria-label={`${m}: ${tip}`} onClick={() => void a.setMode(m)}>
                    {m === "Maintenance" && <KeyRound />}
                    {m}
                  </button>
                </span>
              );
            })}
          </div>
          {mode === "Maintenance" && <span className="txt tone-warn">Development mode: arm at most 250 mm/s, hold-to-run, no WET (hardware enforced)</span>}
          <div className="row">
            <label className="lbl" htmlFor="action" style={{ width: 60 }}>
              Action
            </label>
            <select id="action" className="field" data-testid="action-select" value={action} onChange={(e) => setAction(e.target.value)}>
              {actions.map((x) => (
                <option key={x.name} value={x.name}>
                  {x.name} ({x.category})
                </option>
              ))}
            </select>
          </div>
          {info && <span className="muted" style={{ fontSize: 12 }}>{info.summary}</span>}
          <textarea className="field" rows={3} aria-label="Action arguments (JSON)" data-testid="action-args" value={argsText} onChange={(e) => setArgsText(e.target.value)} spellCheck={false} />
          <FieldErrors errors={errors} />
          {!allowed && info && <span className="txt-amber" style={{ fontSize: 12 }}>Not allowed in {mode} mode (allowed: {info.modes.join(", ")})</span>}
          <div className="row wrap">
            <button
              className="btn"
              disabled={!parsed.ok || errors.length > 0}
              onClick={() => parsed.ok && void a.dryRunSteps([{ id: "manual", action, args: parsed.data as Record<string, unknown> }], `manual ${action}`)}
            >
              <FlaskConical /> Dry run
            </button>
            <button className="btn primary" data-testid="action-execute" disabled={!canExec} title={canExec ? "SW-ORC plans it again, then executes" : exec.hint || "Manual or Maintenance mode, control lock, valid arguments"} onClick={() => parsed.ok && void a.manualAction(action, parsed.data as Record<string, unknown>)}>
              <Play /> Execute
            </button>
          </div>
        </div>
      </section>
      <JogPanel />
      <section className="panel" aria-label="Sequence">
        <div className="panel-h">
          <Workflow aria-hidden /> Sequence
        </div>
        <div className="panel-b col">
          {program?.kind === "sequence" ? (
            <>
              <span className="mono">{program.name} · {program.steps.length} steps</span>
              {plan && <PlanChip />}
              <PackMLCommands />
              <button className="btn primary" data-testid="sequence-start" disabled={!startSeq.enabled || !a.canStartSequence()} title={a.canStartSequence() ? startSeq.hint || "Start" : "only a sequence whose dry run passed can start"} onClick={() => void a.startProgram([], 100)}>
                <Play /> Start sequence
              </button>
            </>
          ) : (
            <span className="muted">Build a sequence in the Sequence editor and dry run it; it appears here.</span>
          )}
        </div>
      </section>
    </>
  );
}

function JogPanel() {
  const a = useActions();
  const f = useFrame(4);
  const arm = useApp((s) => s.arm);
  const status = useApp((s) => s.status);
  const control = useApp((s) => s.control);
  const role = useApp((s) => s.role);
  const [q, setQ] = useState<number[] | null>(null);
  const [inc, setInc] = useState(5);
  const live = f?.arm.joints_deg;
  useEffect(() => {
    if (q === null && live) setQ(live.map((x) => Math.round(x * 100) / 100));
  }, [live, q]);
  const target = useMemo(() => q ?? [0, 0, 0, 0, 0, 0], [q]);
  const errs = a.validator.validateArgs("move_joints", { q_deg: target, speed: "corridor" });
  const manual = status?.packml.mode === "Manual" || status?.packml.mode === "Maintenance";
  const can = manual && (control?.you ?? false) && role !== "viewer" && errs.length === 0;
  return (
    <section className="panel" aria-label="Joint jog">
      <div className="panel-h">
        <Move3d aria-hidden /> Joint jog (PTP)
        <span className="actions">
          <select className="field" style={{ width: 70, minHeight: 20, padding: "0 4px" }} value={inc} onChange={(e) => setInc(Number(e.target.value))} aria-label="Jog increment">
            {[0.5, 1, 5, 10].map((x) => (
              <option key={x} value={x}>
                {x} deg
              </option>
            ))}
          </select>
        </span>
      </div>
      <div className="panel-b col">
        {(arm?.joints ?? []).map((j, i) => (
          <div className="row" key={j.name}>
            <span className="mono" style={{ width: 24 }}>
              {j.name}
            </span>
            <button className="btn icon" aria-label={`${j.name} minus`} onClick={() => setQ(target.map((v, k) => (k === i ? Math.max(j.limits_deg[0], v - inc) : v)))}>
              <Minus />
            </button>
            <input
              className="field mono"
              type="number"
              step={0.01}
              aria-label={`${j.name} target deg`}
              data-testid={`jog-${i + 1}`}
              value={target[i] ?? 0}
              onChange={(e) => setQ(target.map((v, k) => (k === i ? Number(e.target.value) : v)))}
            />
            <button className="btn icon" aria-label={`${j.name} plus`} onClick={() => setQ(target.map((v, k) => (k === i ? Math.min(j.limits_deg[1], v + inc) : v)))}>
              <Plus />
            </button>
            <span className="muted mono" style={{ fontSize: 11, width: 92 }}>
              {j.limits_deg[0]}..{j.limits_deg[1]}
            </span>
          </div>
        ))}
        <FieldErrors errors={errs} />
        <div className="row">
          <button className="btn" data-testid="jog-dryrun" disabled={q === null} title={q === null ? "waiting for the arm position" : "POST /plan for this move"} onClick={() => void a.dryRunSteps([{ id: "jog", action: "move_joints", args: { q_deg: target, speed: "corridor" } }], "jog")}>
            <FlaskConical /> Dry run move
          </button>
          <button className="btn primary" disabled={!can} title={can ? "move_joints at corridor speed after the SW-ORC dry run" : "Manual mode and the control lock"} onClick={() => void a.manualAction("move_joints", { q_deg: target, speed: "corridor" })}>
            <Play /> Move
          </button>
          <button className="btn ghost" onClick={() => live && setQ(live.map((x) => Math.round(x * 100) / 100))}>
            From current
          </button>
        </div>
      </div>
    </section>
  );
}

export function FieldErrors({ errors }: { errors: FieldError[] }) {
  if (!errors.length) return null;
  return (
    <ul className="errlist" data-testid="field-errors" role="alert">
      {errors.map((e, i) => (
        <li key={i}>
          <span className="path">{e.path}</span> {e.reason}
        </li>
      ))}
    </ul>
  );
}
