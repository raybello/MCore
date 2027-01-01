"use client";
import {
  Boxes,
  CircleDot,
  Factory,
  FileText,
  Hand,
  Lock,
  LockOpen,
  LogOut,
  Moon,
  Route,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
  Sun,
  Unplug,
  Wifi,
  Workflow,
  X,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { lockLabel, lockView } from "@/lib/control";
import { MODE_LABEL, stateTone } from "@/lib/packml";
import type { StateFrameData, TwinExclusion } from "@/types/api";
import type { Workspace } from "@/state/store";
import { programTitle } from "@/state/store";
import { useActions, useApp, useAppStore } from "./context";
import { ActivitiesPanel } from "./ActivitiesPanel";
import { Viewport } from "./Viewport";
import { Player } from "./Player";
import { StepInfoPanel } from "./StepInfoPanel";
import { RobotPanel } from "./RobotPanel";
import { ShieldTelemetryPanel } from "./ShieldPanel";
import { SignalsPanel } from "./SignalsPanel";
import { shieldLabel, shieldTone } from "@/lib/shield";
import { GuidedPanel } from "./GuidedPanel";
import { AdvancedPanel } from "./AdvancedPanel";
import { SequenceEditor } from "./SequenceEditor";
import { RunsView } from "./RunsView";
import { Toasts } from "./Toasts";
import { TakeoverDialog } from "./TakeoverDialog";

/** The live (or replayed) frame, sampled at `hz` for panels; the 3D view reads frames itself every animation frame. */
export function useFrame(hz = 10): StateFrameData | undefined {
  const { cursor } = useActions();
  const [f, setF] = useState<StateFrameData | undefined>(undefined);
  useEffect(() => {
    const t = setInterval(() => setF(cursor.frame()), 1000 / hz);
    return () => clearInterval(t);
  }, [cursor, hz]);
  return f;
}

const TABS: Array<{ id: Workspace; label: string; icon: ReactNode; hint: string }> = [
  { id: "guided", label: "Production (guided)", icon: <Route />, hint: "recipes, PackML states in order" },
  { id: "advanced", label: "Manual (advanced)", icon: <Hand />, hint: "actions, jog, sequences; every move dry-run validated" },
  { id: "editor", label: "Sequence editor", icon: <Workflow />, hint: "node graph, JSON and MSL" },
  { id: "runs", label: "Runs and reports", icon: <FileText />, hint: "run record (SYS-019)" },
];

export function Workbench() {
  const ws = useApp((s) => s.workspace);
  const panels = useApp((s) => s.panels);
  const a = useActions();
  useEffect(() => {
    // "[" left panel, "]" right panel, "\\" 3D only (both), unless typing in a field
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
      const p = a.getPanels();
      if (e.key === "[") a.setPanels({ left: !p.left });
      else if (e.key === "]") a.setPanels({ right: !p.right });
      else if (e.key === "\\") a.setPanels(p.left || p.right ? { left: false, right: false } : { left: true, right: true });
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [a]);
  return (
    <div className="shell" data-testid="workbench">
      <TopBar />
      <div className="ctxbar" role="tablist" aria-label="Workspaces">
        {TABS.map((t) => (
          <button key={t.id} className="tab" role="tab" aria-selected={ws === t.id} title={t.hint} onClick={() => a.setWorkspace(t.id)} data-testid={`tab-${t.id}`}>
            {t.icon}
            {t.label}
          </button>
        ))}
        <ContextLabel />
      </div>
      {ws === "editor" ? (
        <SequenceEditor />
      ) : ws === "runs" ? (
        <RunsView />
      ) : (
        <div className={`main ${panels.left ? "" : "no-left"} ${panels.right ? "" : "no-right"}`} data-testid="main-grid">
          <div className="side left" hidden={!panels.left}>
            <ActivitiesPanel />
            <StepInfoPanel />
          </div>
          <Viewport />
          <div className="side right" hidden={!panels.right}>
            {ws === "guided" ? <GuidedPanel /> : <AdvancedPanel />}
            <RobotPanel />
            <ShieldTelemetryPanel />
            <SignalsPanel />
          </div>
        </div>
      )}
      {ws === "editor" || ws === "runs" ? <div /> : <Player />}
      <StatusBar />
      <Toasts />
      <TakeoverDialog />
    </div>
  );
}

function ContextLabel() {
  const p = useApp((s) => s.program);
  return (
    <div className="context">
      <Boxes size={14} aria-hidden /> PPR context
      <span className="mono" style={{ color: "var(--c-text)" }} data-testid="ppr-context">
        {p ? programTitle(p) : "no program open"}
      </span>
    </div>
  );
}

function TopBar() {
  const status = useApp((s) => s.status);
  const control = useApp((s) => s.control);
  const role = useApp((s) => s.role);
  const theme = useApp((s) => s.theme);
  const requested = useApp((s) => s.requestedControl);
  const a = useActions();
  const lv = lockView(control, requested);
  const state = status?.packml.state ?? "unknown";
  const mode = status?.packml.mode;
  const dev = status?.safety.inputs?.key_dev_mode === true;
  const sh = status?.shield;
  const shStatus = sh?.status ?? "idle";
  const shTone = shieldTone(shStatus);
  return (
    <header className="topbar">
      <div className="brand" style={{ paddingRight: 6 }}>
        <Factory size={20} aria-hidden /> MCore Cell
      </div>
      <span className="field-group" title="PackML UnitState (ISA-TR88.00.02)">
        <span className="k">Unit state</span>
        <span className={`v tone-${stateTone(state)}`}>
          <CircleDot aria-hidden />
          <span data-testid="packml-state">{state}</span>
        </span>
      </span>
      <span className="field-group" title="PackML UnitMode">
        <span className="k">Unit mode</span>
        <span className="v" data-testid="packml-mode">
          {mode ? MODE_LABEL[mode] : "-"}
        </span>
      </span>
      <span
        className="field-group"
        title={sh?.safety_disclaimer ?? "Runtime motion shield (software verifier only, not IEC/UL 61010-1)"}
      >
        <span className="k">Shield</span>
        <span className={`v tone-${shTone}`} data-testid="topbar-shield" data-status={shStatus}>
          {shStatus === "hold" ? <ShieldOff aria-hidden /> : shStatus === "fallback" ? <ShieldAlert aria-hidden /> : <ShieldCheck aria-hidden />}
          {shieldLabel(shStatus)}
        </span>
      </span>
      {dev && (
        <span className="field-group" title="SYS-016 key switch read from the IOB">
          <span className="k">Key switch</span>
          <span className="v tone-warn">MAINT</span>
        </span>
      )}
      <span className="grow" />
      {lv.kind === "mine" ? (
        <button className="btn" onClick={() => void a.release()} data-testid="release-control" title="Release the control lock">
          <LockOpen /> Release control
        </button>
      ) : (
        <button
          className="btn primary"
          disabled={role === "viewer"}
          onClick={() => void a.acquire(false)}
          data-testid="take-control"
          title={role === "viewer" ? "viewers are read-only" : "request the control lock"}
        >
          <Lock /> {lv.kind === "other" ? "Request control" : "Take control"}
        </button>
      )}
      {lv.kind === "other" && role === "engineer" && (
        <button className="btn danger" onClick={() => void a.acquire(true)} title="engineer force take-over (logged)">
          Force take-over
        </button>
      )}
      <button className="btn ghost icon" aria-label="Toggle theme" title="Light / dark theme" data-testid="theme-toggle" onClick={() => a.setTheme(theme === "dark" ? "light" : "dark")}>
        {theme === "dark" ? <Sun /> : <Moon />}
      </button>
      <button className="btn ghost icon" aria-label="Log out" title="Log out (releases control)" onClick={() => void a.logout()}>
        <LogOut />
      </button>
    </header>
  );
}

function ExclusionsDialog({ exclusions, warnings, onClose }: { exclusions: TwinExclusion[]; warnings: string[]; onClose: () => void }) {
  return (
    <div className="modal-bg" role="dialog" aria-modal="true" aria-label="Named simulation exclusions" data-testid="exclusions-dialog" onClick={onClose}>
      <div className="modal wide" onClick={(e) => e.stopPropagation()}>
        <div className="panel-h">
          Named simulation exclusions (SW-ORC twin)
          <span className="actions">
            <button className="btn ghost icon" aria-label="Close" data-testid="exclusions-close" onClick={onClose}>
              <X />
            </button>
          </span>
        </div>
        <div className="panel-b col">
          <p className="muted">
            Applied only by the simulated cell; the real cell applies none and refuses these moves. Each is logged on every run.
          </p>
          <table className="grid">
            <thead>
              <tr>
                <th>Exclusion</th>
                <th>Finding</th>
                <th>Reason</th>
                <th>Removed when</th>
                <th>Real cell</th>
              </tr>
            </thead>
            <tbody>
              {exclusions.map((e) => (
                <tr key={e.name} data-testid={`exclusion-${e.name}`}>
                  <td className="mono" style={{ whiteSpace: "normal" }}>{e.name}</td>
                  <td>{e.finding}</td>
                  <td style={{ whiteSpace: "normal" }}>{e.reason}</td>
                  <td style={{ whiteSpace: "normal" }}>{e.removed_when}</td>
                  <td style={{ whiteSpace: "normal" }}>{e.simulation_only ? e.real_cell : "applies"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {warnings.filter((w) => !w.startsWith("twin exclusion")).length > 0 && (
            <p className="txt-amber">{warnings.filter((w) => !w.startsWith("twin exclusion")).join(" · ")}</p>
          )}
        </div>
      </div>
    </div>
  );
}

function StatusBar() {
  const status = useApp((s) => s.status);
  const control = useApp((s) => s.control);
  const requested = useApp((s) => s.requestedControl);
  const user = useApp((s) => s.user);
  const role = useApp((s) => s.role);
  const link = useApp((s) => s.link);
  const rx = useApp((s) => s.rx);
  const origin = useAppStore().getState().cellOrigin;
  const lv = lockView(control, requested);
  const warnings = status?.twin_warnings ?? [];
  const exclusions = status?.twin_exclusions ?? [];
  const [showEx, setShowEx] = useState(false);
  const linkTone = link === "live" ? "tone-ok" : link === "stale" || link === "connecting" ? "tone-warn" : "tone-error";
  return (
    <footer className="statusbar">
      <span className={`item ${linkTone}`} data-testid="link-state" title={`State stream from ${origin}`}>
        {link === "live" ? <Wifi /> : <Unplug />}
        {link === "live" ? `Live ${rx.hz} Hz` : link === "stale" ? "Stale" : link === "connecting" ? "Connecting" : "Disconnected"}
      </span>
      <span className="item mono">{origin}</span>
      {status?.simulated && <span className="item tone-info">Simulated cell</span>}
      <span className={`item ${lv.kind === "mine" ? "tone-ok" : lv.kind === "other" ? "tone-warn" : ""}`} data-testid="lock-holder" title="Control lock (one controlling client)">
        {lv.kind === "mine" ? <Lock /> : <LockOpen />} {lockLabel(lv, user)}
      </span>
      <span className="item">
        <span className="k">User</span> <span className="v">{user} ({role})</span>
      </span>
      <span className="item">
        <span className="k">Alarms</span> <span className={status?.alarms.length ? "tone-red" : "v"}>{status?.alarms.length ?? 0}</span>
      </span>
      <span className="item">
        <span className="k">Safety</span> <span className={status?.safety.state === "ok" ? "v" : "tone-red"}>{status?.safety.state ?? "-"}</span>
      </span>
      {exclusions.length > 0 && (
        <button className="item tone-amber linkish" data-testid="status-exclusions" onClick={() => setShowEx(true)} title="List the named simulation exclusions">
          Twin: {exclusions.length} named simulation exclusion{exclusions.length > 1 ? "s" : ""}
        </button>
      )}
      {showEx && <ExclusionsDialog exclusions={exclusions} warnings={warnings} onClose={() => setShowEx(false)} />}
      <span className="grow" />
      <span className="item">Bench frame, mm, Z up</span>
    </footer>
  );
}
