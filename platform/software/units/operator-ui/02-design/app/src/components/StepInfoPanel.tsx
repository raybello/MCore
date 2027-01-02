"use client";
import { Info, MapPin } from "lucide-react";
import { useState } from "react";
import { failingPairs } from "@/lib/plan";
import { mm, seconds } from "@/lib/format";
import { useApp } from "./context";
import { clearanceText } from "@/lib/perf";
import { shieldLabel, shieldTone, slipMarginText } from "@/lib/shield";
import { StepPerfRows } from "./PerformancePanel";
import { useFrame } from "./Workbench";

/** "Step information" (the OLP tools' tool path information) and "Machine position" (stages, lids, shutter). */
export function StepInfoPanel() {
  const [tab, setTab] = useState<"step" | "machine">("step");
  return (
    <section className="panel" style={{ height: "42%" }} aria-label="Step information">
      <div className="subtabs" role="tablist">
        <button className="tab" role="tab" title="Step information" aria-selected={tab === "step"} onClick={() => setTab("step")}>
          <Info /> Step info
        </button>
        <button className="tab" role="tab" title="Machine position" aria-selected={tab === "machine"} onClick={() => setTab("machine")}>
          <MapPin /> Machine
        </button>
      </div>
      <div className="panel-b grow">{tab === "step" ? <StepInfo /> : <MachinePosition />}</div>
    </section>
  );
}

function StepInfo() {
  const plan = useApp((s) => s.plan);
  const sel = useApp((s) => s.selectedStep);
  const program = useApp((s) => s.program);
  if (sel === null) {
    if (!plan) return <p className="muted">Select a step in the tree.</p>;
    const rows = failingPairs(plan);
    return rows.length ? <PairTable rows={rows} /> : <p className="txt-ok">Dry run: every step ok.</p>;
  }
  const ps = plan?.steps.find((s) => s.index === sel);
  const st = program?.steps[sel];
  return (
    <div className="col" data-testid="step-info">
      <table className="kv">
        <tbody>
          <tr>
            <th>Step (block)</th>
            <td>
              N{sel} {ps?.id ?? st?.id}
            </td>
          </tr>
          <tr>
            <th>Action</th>
            <td>{ps?.action ?? st?.action}</td>
          </tr>
          {st?.args && Object.keys(st.args).length > 0 && (
            <tr>
              <th>Arguments</th>
              <td style={{ whiteSpace: "normal" }}>{JSON.stringify(st.args)}</td>
            </tr>
          )}
          <tr>
            <th>Dry run</th>
            <td className={ps?.status === "red" ? "txt-red" : ps?.status === "amber" ? "txt-amber" : "txt-ok"} data-testid="step-status">
              {ps?.status ?? "not planned"}
            </td>
          </tr>
          <tr>
            <th>Start / duration</th>
            <td>
              {seconds(ps?.start_s)} / {seconds(ps?.est_s)}
            </td>
          </tr>
          <StepPerfRows perf={ps?.perf} />
          <tr>
            <th>Interlocks checked</th>
            <td style={{ whiteSpace: "normal" }}>{ps?.checks.join(", ") || "-"}</td>
          </tr>
        </tbody>
      </table>
      {ps?.errors.length ? (
        <ul className="errlist">
          {ps.errors.map((e) => (
            <li key={e} className="txt-red">
              {e}
            </li>
          ))}
        </ul>
      ) : null}
      {ps?.motions.map((m) => (
        <div key={m.path} className="row wrap" style={{ fontSize: 12 }}>
          <span className={`txt tone-${m.status === "ok" ? "ok" : m.status}`}>{m.status}</span>
          <span className="mono">{m.path}</span>
          <span className="muted">joint margin {m.joint_margin_deg} deg</span>
          {m.min_clearance && <span className="muted">tightest {clearanceText(m.min_clearance)}</span>}
          {m.shield && (
            <span className={`txt tone-${shieldTone(m.shield.status)}`} title={m.shield.detail}>
              shield {shieldLabel(m.shield.status)} ({m.shield.reason_code})
              {m.shield.slip_margin !== null && m.shield.slip_margin !== undefined
                ? ` · slip ${slipMarginText(m.shield.slip_margin, m.shield.eta_fric_max)}`
                : ""}
            </span>
          )}
        </div>
      ))}
      <PairTable rows={failingPairs(plan, sel)} />
    </div>
  );
}

function PairTable({ rows }: { rows: ReturnType<typeof failingPairs> }) {
  if (!rows.length) return null;
  return (
    <table className="grid" data-testid="pair-table">
      <thead>
        <tr>
          <th>Body</th>
          <th>Part</th>
          <th className="num">d mm</th>
          <th className="num">rule</th>
        </tr>
      </thead>
      <tbody>
        {rows.slice(0, 60).map((r, i) => (
          <tr key={i} className={r.status === "red" ? "txt-red" : "txt-amber"}>
            <td className="mono">{r.a}</td>
            <td title={`${r.b}/${r.part}`}>
              {r.b}/{r.part}
            </td>
            <td className="num">{r.distance_mm.toFixed(2)}</td>
            <td className="num">{r.rule_mm.toFixed(0)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function MachinePosition() {
  const f = useFrame(10);
  if (!f) return <p className="muted">No state frame yet.</p>;
  const st = f.stations;
  return (
    <table className="kv" data-testid="machine-position">
      <tbody>
        {Object.entries(f.stages).flatMap(([stage, pos]) =>
          Object.entries(pos ?? {}).map(([ax, v]) => (
            <tr key={`${stage}.${ax}`}>
              <th>
                {stage === "fine_mm" ? "Fine stage (MCB-A)" : "Coarse stage (MCB-B)"} {ax.toUpperCase()}
              </th>
              <td>{ax.toLowerCase().startsWith("t") || ax === "a" ? `${Number(v).toFixed(3)} deg` : mm(Number(v))}</td>
            </tr>
          )),
        )}
        {Object.entries(st)
          .filter(([k]) => /lid_state|shutter_state|temp_c|setpoint_c|rpm/.test(k))
          .map(([k, v]) => (
            <tr key={k}>
              <th>{k}</th>
              <td>{String(v ?? "-")}</td>
            </tr>
          ))}
      </tbody>
    </table>
  );
}
