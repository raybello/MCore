"use client";
import { Gauge, Play, Ruler } from "lucide-react";
import type { OrcClearance, OrcPerformance, OrcStepPerf } from "@/types/api";
import { clock } from "@/lib/format";
import { useActions, useApp } from "./context";

/** `12.40 mm / rule 10 (+2.40)`; the closest pair against its rule (MCORE-261). */
export function clearanceText(c: OrcClearance | null | undefined): string {
  if (!c) return "-";
  const lb = c.bound ? ">= " : "";
  return `${lb}${c.distance_mm.toFixed(2)} mm / rule ${c.rule_mm} (${c.slack_mm >= 0 ? "+" : ""}${c.slack_mm.toFixed(2)})`;
}

export function pairText(c: OrcClearance | null | undefined): string {
  if (!c) return "";
  return `${c.a} to ${c.b}${c.b_part ? `/${c.b_part}` : ""}`;
}

export function tiltText(p: { tilt_deg?: number | null; tilt_bound_deg?: number | null } | null | undefined): string {
  if (!p || p.tilt_deg === null || p.tilt_deg === undefined) return "-";
  return `${p.tilt_deg.toFixed(1)} / ${p.tilt_bound_deg ?? "-"} deg`;
}

function tone(status: string | undefined): string {
  return status === "red" ? "txt-red" : status === "amber" ? "txt-amber" : "txt-ok";
}

/** One step's read-out lines (Step information panel, dry run or run). */
export function StepPerfRows({ perf }: { perf: OrcStepPerf | null | undefined }) {
  if (!perf) return null;
  return (
    <>
      <tr>
        <th>Smallest clearance</th>
        <td className={tone(perf.min_clearance?.status)} title={pairText(perf.min_clearance)} data-testid="step-min-clearance">
          {clearanceText(perf.min_clearance)}
        </td>
      </tr>
      <tr>
        <th>Closest pair</th>
        <td style={{ whiteSpace: "normal" }}>{pairText(perf.min_clearance) || "-"}</td>
      </tr>
      <tr>
        <th>Arm self clearance</th>
        <td title={`${pairText(perf.min_self)}; near pairs are proven by the static certificate`}>{clearanceText(perf.min_self)}</td>
      </tr>
      <tr>
        <th>Paddle tilt / bound</th>
        <td>{tiltText(perf)}</td>
      </tr>
      <tr>
        <th>Slip</th>
        <td className="muted" title={perf.slip_reason}>
          not modelled
        </td>
      </tr>
    </>
  );
}

/**
 * Performance read-out of a run (MCORE-261): virtual cycle time against the dry-run estimate, the run's smallest
 * clearance against its rule, the largest paddle tilt against its bound, slip (not modelled by the SW-ORC twin), the
 * amber and red counts, and the same per step. "Play in 3D" loads the run's recorded trajectory into the player.
 */
export function PerformanceReadout({ perf, onPlay }: { perf: OrcPerformance; onPlay?: () => void }) {
  const s = perf.summary;
  return (
    <div className="col" data-testid="perf-readout" data-run={perf.run_id} data-cycle={perf.cycle_s ?? ""}>
      <div className="row wrap">
        <span className="txt">
          <Gauge aria-hidden /> Run {perf.run_id} · {perf.recipe} {perf.version} · slots {perf.slots.join(",")} · timing {perf.timing}
        </span>
        {onPlay && (
          <button className="btn" data-testid="perf-play" onClick={onPlay} disabled={perf.trajectory.frames < 2} title={perf.trajectory.frames < 2 ? "no recorded trajectory" : "Play the recorded run in the 3D view"}>
            <Play /> Play in 3D
          </button>
        )}
      </div>
      <table className="kv" style={{ maxWidth: 760 }}>
        <tbody>
          <tr>
            <th>Virtual cycle time</th>
            <td data-testid="perf-cycle">
              {perf.cycle_s === null ? "-" : `${perf.cycle_s.toFixed(1)} s (${clock(perf.cycle_s)})`}
            </td>
          </tr>
          <tr>
            <th>Dry-run estimate</th>
            <td>{perf.plan_est_s === null || perf.plan_est_s === undefined ? "-" : `${perf.plan_est_s.toFixed(1)} s`}</td>
          </tr>
          <tr>
            <th>State / twin result</th>
            <td className={tone(s.status)} data-testid="perf-status" data-status={s.status}>
              {perf.state} · {s.status} · {s.amber_motions} amber, {s.red_motions} red motions
            </td>
          </tr>
          <tr>
            <th>Smallest clearance</th>
            <td className={tone(s.min_clearance?.status)} data-testid="perf-min-clearance">
              {clearanceText(s.min_clearance)} {s.min_clearance ? `· ${pairText(s.min_clearance)} · step ${s.min_clearance.step} ${s.min_clearance.step_id ?? ""}` : ""}
            </td>
          </tr>
          <tr>
            <th>Arm self clearance</th>
            <td>
              {clearanceText(s.min_self)} {s.min_self ? `· ${pairText(s.min_self)}` : ""}
            </td>
          </tr>
          <tr>
            <th>Largest paddle tilt</th>
            <td data-testid="perf-tilt">
              {tiltText(s)} {s.tilt_step !== null ? `· step ${s.tilt_step}` : ""}
            </td>
          </tr>
          <tr>
            <th>Slip</th>
            <td className="muted" title={s.slip_reason} style={{ whiteSpace: "normal" }}>
              not modelled ({s.slip_reason})
            </td>
          </tr>
        </tbody>
      </table>
      <table className="grid" data-testid="perf-steps">
        <thead>
          <tr>
            <th>#</th>
            <th>Step</th>
            <th className="num">Start s</th>
            <th className="num">Time s</th>
            <th>Smallest clearance / rule</th>
            <th>Closest pair</th>
            <th>Tilt / bound</th>
            <th>Twin</th>
          </tr>
        </thead>
        <tbody>
          {perf.steps.map((st) => (
            <tr key={`${st.index}-${st.t0}`} data-status={st.status}>
              <td className="num">{st.index}</td>
              <td className="mono">{st.id}</td>
              <td className="num">{st.t0.toFixed(1)}</td>
              <td className="num">{st.duration_s.toFixed(1)}</td>
              <td className={tone(st.perf?.min_clearance?.status)}>{clearanceText(st.perf?.min_clearance)}</td>
              <td title={st.perf?.min_clearance?.path}>{pairText(st.perf?.min_clearance)}</td>
              <td>{tiltText(st.perf)}</td>
              <td className={tone(st.status)}>{st.result === "refused" ? "refused" : st.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Guided panel line: the last run's cycle time and twin result, with a link to the full read-out. */
export function PerfSummaryLine() {
  const perf = useApp((s) => s.perf);
  const a = useActions();
  if (!perf) return null;
  return (
    <div className="row wrap" data-testid="perf-summary" style={{ fontSize: 12 }}>
      <Ruler size={14} aria-hidden />
      <span className={tone(perf.summary.status)}>
        Run {perf.run_id}: {perf.cycle_s?.toFixed(1)} s virtual · min {clearanceText(perf.summary.min_clearance)} · tilt {tiltText(perf.summary)}
      </span>
      <button className="btn ghost" data-testid="perf-open" onClick={() => a.setWorkspace("runs")}>
        Read-out
      </button>
    </div>
  );
}
