"use client";
import { FileDown, FileText, Gauge, Printer, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import type { OrcPerformance, RunRow } from "@/types/api";
import { formatValue } from "@/lib/signals";
import { desktop, useActions, useApp } from "./context";
import { PerformanceReadout } from "./PerformancePanel";

/**
 * Runs and reports (SW-UI-R02, R31): the SW-ORC run record, the run's performance read-out (MCORE-261) with playback
 * of the recorded run in the 3D view, and the report, exported as HTML or PDF.
 */
export function RunsView() {
  const a = useActions();
  const last = useApp((s) => s.perf);
  const [runs, setRuns] = useState<RunRow[]>([]);
  const [sel, setSel] = useState<string | null>(last?.run_id ?? null);
  const [html, setHtml] = useState<string>("");
  const [steps, setSteps] = useState<Array<Record<string, unknown>>>([]);
  const [tab, setTab] = useState<"perf" | "report">("perf");
  const [perf, setPerf] = useState<OrcPerformance | null>(null);

  const load = useCallback(async () => {
    try {
      const r = await a.api.runs();
      setRuns([...r.runs].reverse());
    } catch (e) {
      a.say("error", `Runs: ${String(e)}`);
    }
  }, [a]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!sel) return;
    void a.api.report(sel).then(setHtml, (e) => a.say("error", `Report: ${String(e)}`));
    void a.api.run(sel).then((r) => setSteps(r.steps), () => setSteps([]));
    setPerf(null);
    void a.loadPerformance(sel).then(setPerf);
  }, [sel, a]);

  async function play() {
    if (!sel) return;
    if (await a.playRun(sel)) {
      a.setWorkspace("guided");
      a.cursor.speed = 30;
      a.cursor.playing = true;
    }
  }

  async function exportHtml() {
    if (!sel) return;
    const name = `mcore-run-${sel}.html`;
    const d = desktop();
    if (d) await d.saveText(name, html);
    else {
      const url = URL.createObjectURL(new Blob([html], { type: "text/html" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = name;
      link.click();
    }
  }

  async function exportPdf() {
    if (!sel) return;
    const d = desktop();
    if (d) await d.printToPdf(`mcore-run-${sel}.pdf`, html);
    else {
      const w = window.open("", "_blank");
      if (w) {
        w.document.write(html);
        w.document.close();
        w.print();
      }
    }
  }

  return (
    <div className="main" style={{ gridTemplateColumns: "420px 1fr" }}>
      <div className="side left">
        <section className="panel fill" aria-label="Runs">
          <div className="panel-h">
            <FileText aria-hidden /> Run record (SYS-019)
            <span className="actions">
              <button className="btn ghost icon" aria-label="Refresh" onClick={() => void load()}>
                <RefreshCw />
              </button>
            </span>
          </div>
          <div className="panel-b flush grow">
            <table className="grid" data-testid="runs-table">
              <thead>
                <tr>
                  <th>Run</th>
                  <th>Program</th>
                  <th>State</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => {
                  const id = String(r.id ?? r.run_id ?? "");
                  return (
                    <tr key={id} className={sel === id ? "sel" : ""} onClick={() => setSel(id)} style={{ cursor: "pointer" }} data-testid={`run-row-${id}`}>
                      <td className="mono">{id}</td>
                      <td>
                        {r.recipe} {r.version}
                      </td>
                      <td>{r.state}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
        {sel && (
          <section className="panel" style={{ height: "35%" }} aria-label="Steps">
            <div className="panel-h">Steps ({steps.length})</div>
            <div className="panel-b flush">
              <table className="grid">
                <tbody>
                  {steps.slice(0, 400).map((s, i) => (
                    <tr key={i}>
                      <td className="mono">{formatValue(s.idx ?? i)}</td>
                      <td className="mono">{formatValue(s.step_id ?? s.id ?? "")}</td>
                      <td>{formatValue(s.result ?? s.state ?? "")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </div>
      <div className="col" style={{ minHeight: 0, padding: 8 }}>
        <div className="subtabs" role="tablist">
          <button className="tab" role="tab" data-testid="tab-perf" aria-selected={tab === "perf"} onClick={() => setTab("perf")}>
            <Gauge /> Performance
          </button>
          <button className="tab" role="tab" data-testid="tab-report" aria-selected={tab === "report"} onClick={() => setTab("report")}>
            <FileText /> Report
          </button>
        </div>
        {tab === "perf" ? (
          <div className="grow" style={{ overflow: "auto", minHeight: 0 }}>
            {!sel ? <p className="muted">Select a run.</p> : perf ? <PerformanceReadout perf={perf} onPlay={() => void play()} /> : <p className="muted">Loading the read-out...</p>}
          </div>
        ) : (
          <>
            <div className="row">
              <button className="btn" disabled={!sel} onClick={() => void exportHtml()}>
                <FileDown /> Export HTML
              </button>
              <button className="btn" disabled={!sel} onClick={() => void exportPdf()}>
                <Printer /> Export PDF
              </button>
            </div>
            {sel ? <iframe className="report-frame grow" title="Run report" sandbox="" srcDoc={html} /> : <p className="muted">Select a run.</p>}
          </>
        )}
      </div>
    </div>
  );
}
