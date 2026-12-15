"use client";
import { Activity, BellRing, Disc, Eye, Plus, Search, X } from "lucide-react";
import { useState } from "react";
import { filterRows, signalRows, toggleWatch } from "@/lib/signals";
import { useActions, useApp } from "./context";
import { useFrame } from "./Workbench";

type Tab = "signals" | "watch" | "breakpoints" | "alarms";

/** Signals monitoring with watch lists and breakpoints (SW-UI-R21), as the OLP tools' signal monitor. */
export function SignalsPanel() {
  const [tab, setTab] = useState<Tab>("signals");
  const [q, setQ] = useState("");
  const f = useFrame(5);
  const status = useApp((s) => s.status);
  const watch = useApp((s) => s.watch);
  const bps = useApp((s) => s.breakpoints);
  const a = useActions();
  const rows = signalRows(f, status);
  const shown = tab === "watch" ? filterRows(rows, q, watch.keys) : filterRows(rows, q);
  return (
    <section className="panel fill" aria-label="Signals monitoring" style={{ minHeight: 280 }}>
      <div className="panel-h">
        <Activity aria-hidden /> Signals monitoring
      </div>
      <div className="subtabs" role="tablist">
        <button className="tab" role="tab" aria-selected={tab === "signals"} onClick={() => setTab("signals")}>
          Signals
        </button>
        <button className="tab" role="tab" aria-selected={tab === "watch"} onClick={() => setTab("watch")} data-testid="tab-watch">
          <Eye /> Watch ({watch.keys.length})
        </button>
        <button className="tab" role="tab" aria-selected={tab === "breakpoints"} onClick={() => setTab("breakpoints")}>
          <Disc /> Breakpoints ({bps.length})
        </button>
        <button className="tab" role="tab" aria-selected={tab === "alarms"} onClick={() => setTab("alarms")}>
          <BellRing /> Alarms ({status?.alarms.length ?? 0})
        </button>
      </div>
      {tab === "signals" || tab === "watch" ? (
        <>
          <div className="row" style={{ padding: 6 }}>
            <Search size={14} aria-hidden />
            <input className="field" placeholder="Filter signals" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Filter signals" />
          </div>
          <div className="panel-b flush grow">
            <table className="grid" data-testid="signals-table">
              <thead>
                <tr>
                  <th>Signal</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th className="num">Value</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {shown.slice(0, 300).map((r) => (
                  <tr key={r.key} title={r.group}>
                    <td className="mono" style={{ maxWidth: 140, overflow: "hidden", textOverflow: "ellipsis" }}>
                      {r.name}
                    </td>
                    <td className="muted">{r.type}</td>
                    <td className={r.status === "alarm" ? "txt-red" : r.status === "unavailable" ? "txt-amber" : "muted"}>{r.status}</td>
                    <td className="num" style={{ maxWidth: 110, overflow: "hidden", textOverflow: "ellipsis" }}>
                      {r.value}
                    </td>
                    <td>
                      <button
                        className="btn ghost icon"
                        style={{ minHeight: 20, minWidth: 20, padding: 0 }}
                        aria-label={watch.keys.includes(r.key) ? `Remove ${r.name} from the watch list` : `Watch ${r.name}`}
                        onClick={() => a.setWatch(toggleWatch(watch, r.key))}
                      >
                        {watch.keys.includes(r.key) ? <X /> : <Plus />}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : tab === "breakpoints" ? (
        <div className="panel-b">
          {bps.length === 0 && <p className="muted">Set a breakpoint with the dot next to a step in the activities tree. The run holds (PackML Hold) before that step.</p>}
          <ul className="errlist">
            {bps.map((b) => (
              <li key={b} className="row">
                <Disc size={12} className="txt-red" aria-hidden /> <span className="mono">{b}</span>
                <button className="btn ghost icon" aria-label={`Remove breakpoint ${b}`} onClick={() => a.toggleBreakpoint(b)}>
                  <X />
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="panel-b">
          <ul className="errlist">
            {(status?.alarms ?? []).map((c) => (
              <li key={c} className="txt-red">
                {c}
              </li>
            ))}
          </ul>
          {(status?.alarms.length ?? 0) > 0 && (
            <button className="btn" onClick={() => void a.api.ackAlarms().then(() => a.refreshStatus())}>
              Acknowledge all
            </button>
          )}
        </div>
      )}
    </section>
  );
}
