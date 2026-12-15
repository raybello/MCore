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
  Sun,
  Unplug,
  Wifi,
  Workflow,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { lockLabel, lockView } from "@/lib/control";
import { MODE_LABEL, stateTone } from "@/lib/packml";
import type { StateFrameData } from "@/types/api";
import type { Workspace } from "@/state/store";
import { programTitle } from "@/state/store";
import { useActions, useApp, useAppStore } from "./context";
import { ActivitiesPanel } from "./ActivitiesPanel";
import { Viewport } from "./Viewport";
import { Player } from "./Player";
import { StepInfoPanel } from "./StepInfoPanel";
import { RobotPanel } from "./RobotPanel";
import { SignalsPanel } from "./SignalsPanel";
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
  const a = useActions();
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
        <div className="main">
          <div className="side left">
            <ActivitiesPanel />
            <StepInfoPanel />
          </div>
          <Viewport />
          <div className="side right">
            {ws === "guided" ? <GuidedPanel /> : <AdvancedPanel />}
            <RobotPanel />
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
  const simulated = useApp((s) => s.status?.simulated ?? false);
  return (
    <div className="context">
      <Boxes size={14} aria-hidden /> PPR context:
      <span className="mono" data-testid="ppr-context">{p ? programTitle(p) : "no program"}</span>
      {simulated && <span className="chip tone-info">Simulated cell</span>}
    </div>
  );
}

function TopBar() {
  const status = useApp((s) => s.status);
  const control = useApp((s) => s.control);
  const user = useApp((s) => s.user);
  const role = useApp((s) => s.role);
  const theme = useApp((s) => s.theme);
  const requested = useApp((s) => s.requestedControl);
  const link = useApp((s) => s.link);
  const a = useActions();
  const lv = lockView(control, requested);
  const state = status?.packml.state ?? "unknown";
  const mode = status?.packml.mode;
  const dev = status?.safety.inputs?.key_dev_mode === true;
  return (
    <header className="topbar">
      <div className="brand">
        <Factory size={20} aria-hidden /> MCore Cell
      </div>
      <span className={`chip tone-${stateTone(state)}`} data-testid="packml-state" title="PackML UnitState (ISA-TR88.00.02)">
        <CircleDot /> {state}
      </span>
      <span className="chip" data-testid="packml-mode" title="PackML UnitMode">
        {mode ? MODE_LABEL[mode] : "-"}
      </span>
      {dev && <span className="chip tone-warn" title="SYS-016 key switch read from the IOB">Key switch: MAINT</span>}
      <span className="grow" />
      <LinkChip link={link} />
      <span className={`chip ${lv.kind === "mine" ? "tone-ok" : lv.kind === "other" ? "tone-warn" : ""}`} data-testid="lock-holder" title="Control lock (one controlling client)">
        {lv.kind === "mine" ? <Lock /> : <LockOpen />} {lockLabel(lv, user)}
      </span>
      {lv.kind === "mine" ? (
        <button className="btn" onClick={() => void a.release()} data-testid="release-control">
          Release
        </button>
      ) : (
        <button className="btn primary" disabled={role === "viewer"} onClick={() => void a.acquire(false)} data-testid="take-control" title={role === "viewer" ? "viewers are read-only" : "request the control lock"}>
          {lv.kind === "other" ? "Request control" : "Take control"}
        </button>
      )}
      {lv.kind === "other" && role === "engineer" && (
        <button className="btn danger" onClick={() => void a.acquire(true)} title="engineer force take-over (logged)">
          Force
        </button>
      )}
      <span className="chip" title="Logged-in user and role">
        {user} · {role}
      </span>
      <button className="btn ghost icon" aria-label="Toggle theme" data-testid="theme-toggle" onClick={() => a.setTheme(theme === "dark" ? "light" : "dark")}>
        {theme === "dark" ? <Sun /> : <Moon />}
      </button>
      <button className="btn ghost icon" aria-label="Log out" onClick={() => void a.logout()}>
        <LogOut />
      </button>
    </header>
  );
}

function LinkChip({ link }: { link: string }) {
  const store = useAppStore();
  const origin = store.getState().cellOrigin;
  const rx = useApp((s) => s.rx);
  const tone = link === "live" ? "tone-ok" : link === "stale" || link === "connecting" ? "tone-warn" : "tone-error";
  return (
    <span className={`chip ${tone}`} data-testid="link-state" title={`State stream ${origin}`}>
      {link === "live" ? <Wifi /> : <Unplug />} {link === "live" ? `Live ${rx.hz} Hz` : link === "stale" ? "Stale" : link === "connecting" ? "Connecting" : "Disconnected"}
    </span>
  );
}

function StatusBar() {
  const status = useApp((s) => s.status);
  const origin = useAppStore().getState().cellOrigin;
  const warnings = status?.twin_warnings ?? [];
  return (
    <footer className="statusbar">
      <span className="mono">{origin}</span>
      <span>Bench frame, mm, Z up</span>
      <span>Alarms: {status?.alarms.length ?? 0}</span>
      <span>Safety: {status?.safety.state ?? "-"}</span>
      {warnings.length > 0 && (
        <span className="txt-amber" title={warnings.join("\n")}>
          Twin: {warnings.length} named simulation exclusion{warnings.length > 1 ? "s" : ""}
        </span>
      )}
      <span className="grow" />
      <span>SW-ORC is authoritative; the app shows its dry-run results</span>
    </footer>
  );
}
