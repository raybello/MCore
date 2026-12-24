"use client";
import { ChevronFirst, ChevronLast, Pause, Play, Radio, Square, StepBack, StepForward, Gauge } from "lucide-react";
import { useEffect, useState } from "react";
import { timelinePair } from "@/lib/timeline";
import { commandGate, startGate } from "@/lib/packml";
import { REPLAY_SPEEDS } from "@/lib/replay";
import { useActions, useApp } from "./context";

/** Simulation clock speeds; "max" (1e6, SW-ORC runs it as fast as it computes) is for a run whose result and
 * recorded trajectory matter more than watching it live (MCORE-261: run, then play it back). */
const SIM_SPEEDS = [1, 2, 5, 10, 20, 50, 1e6];
const SIM_MAX = 1e6;

/**
 * Bottom toolbar and player (SW-UI-R09, R22). Live: the transport buttons are PackML commands (Start / Unhold, Hold,
 * Stop, single step) and are enabled only when SW-ORC allows them. Replay: the same buttons move the replay cursor
 * through the buffered frames; nothing is sent to the cell.
 */
export function Player() {
  const a = useActions();
  const status = useApp((s) => s.status);
  const role = useApp((s) => s.role);
  const control = useApp((s) => s.control);
  const link = useApp((s) => s.link);
  const plan = useApp((s) => s.plan);
  const program = useApp((s) => s.program);
  const runSteps = useApp((s) => s.runSteps);
  const runParams = useApp((s) => s.runParams);
  const runClock = useApp((s) => s.runClock);
  const [, force] = useState(0);
  useEffect(() => {
    const t = setInterval(() => force((x) => x + 1), 100);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    // R27: Space play / pause the replay, "." and "," frame step, Home start of buffer, End live. Live commands to
    // the cell are never bound to keys (no accidental Start).
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
      const cur = a.cursor;
      const sp = cur.buffer().span();
      if (e.key === " " && cur.mode === "replay") cur.playing = !cur.playing;
      else if (e.key === ".") cur.stepFrames(1);
      else if (e.key === ",") cur.stepFrames(-1);
      else if (e.key === "Home" && sp) cur.seek(sp[0]);
      else if (e.key === "End") cur.goLive();
      else return;
      e.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [a]);
  const c = a.cursor;
  const span = c.buffer().span();
  const pb = c.playback;
  const cur = c.frame();
  const live = c.mode === "live";
  const sv = { role, holdsLock: control?.you ?? false };
  const online = link === "live" || link === "stale";
  const state = status?.packml.state ?? "";
  const kind = program?.kind ?? "recipe";
  const g = (cmd: string) => commandGate(cmd, status, sv, online);
  const canStart = program !== null && startGate(kind, status, sv, online).enabled && (kind === "recipe" ? plan !== null : a.canStartSequence());
  const playLive = state === "Held" ? g("Unhold") : { enabled: canStart, hint: "dry run the program, then Reset to Idle" };

  function play() {
    if (!live) {
      c.playing = true;
      return;
    }
    if (state === "Held") void a.command("Unhold");
    else void a.startProgram(runParams.slots, runParams.waferD);
  }

  const n = plan?.steps.length ?? program?.steps.length ?? 0;
  return (
    <div className="player" role="toolbar" aria-label="Player">
      <div className="group transport">
        <button className="btn ghost icon" title="Go to the start of the replay buffer" aria-label="Go to start" onClick={() => span && c.seek(span[0])} disabled={!span}>
          <ChevronFirst />
        </button>
        <button className="btn ghost icon" title={live ? "Replay: one frame back" : "One frame back"} aria-label="Frame back" onClick={() => c.stepFrames(-1)} disabled={!span}>
          <StepBack />
        </button>
        <button
          className="btn ghost icon"
          data-testid="player-play"
          title={live ? (state === "Held" ? "Unhold" : "Start (cycle start)") : "Play the replay"}
          aria-label="Play"
          disabled={live ? !playLive.enabled : false}
          onClick={play}
        >
          <Play />
        </button>
        <button
          className="btn ghost icon"
          data-testid="player-pause"
          title={live ? "Hold (feed hold)" : "Pause the replay"}
          aria-label="Pause"
          disabled={live ? !g("Hold").enabled : false}
          onClick={() => (live ? void a.command("Hold") : (c.playing = false))}
        >
          <Pause />
        </button>
        <button
          className="btn ghost icon"
          data-testid="player-stop"
          title={live ? "Stop (orderly stop at a step boundary)" : "Stop the replay"}
          aria-label="Stop"
          disabled={live ? !g("Stop").enabled : false}
          onClick={() => (live ? void a.command("Stop") : (c.playing = false))}
        >
          <Square />
        </button>
        <button
          className="btn ghost icon"
          data-testid="player-step"
          title={live ? "Single step: Unhold and Hold after the next step" : "One frame forward"}
          aria-label="Step"
          disabled={live ? !g("Unhold").enabled : !span}
          onClick={() => (live ? void a.singleStep() : c.stepFrames(1))}
        >
          <StepForward />
        </button>
        <button className={`btn ghost icon ${live ? "active" : ""}`} title="Back to the live stream" aria-label="Live" data-testid="player-live" onClick={() => c.goLive()}>
          <ChevronLast />
        </button>
      </div>
      <div className="scrub" title={pb ? `Timeline: recorded run ${pb.runId} on the cell clock` : "Timeline: the last 10 min of received state frames"}>
        <div className="steps-strip" aria-hidden>
          {Array.from({ length: Math.min(n, 400) }, (_, i) => {
            const r = runSteps[i];
            const st = r ?? plan?.steps[i]?.status ?? "";
            return <span key={i} className={st} />;
          })}
        </div>
        <input
          type="range"
          aria-label="Timeline scrubber"
          data-testid="scrubber"
          min={span?.[0] ?? 0}
          max={span?.[1] ?? 1}
          step={0.01}
          value={live ? (span?.[1] ?? 0) : c.time}
          disabled={!span}
          onChange={(e) => c.seek(Number(e.target.value))}
        />
      </div>
      <div className="group">
        <span className={`txt ${live ? "tone-ok" : "tone-info"}`} data-testid="player-mode" data-playback={pb?.runId ?? ""}>
          <Radio /> {live ? "Live" : pb ? `Playback ${pb.label}` : "Replay"}
        </span>
        {(() => {
          // a recorded run: elapsed since its first frame, against the run's own virtual cycle time
          const tp = pb && span ? timelinePair(cur?.t, { startT: span[0], endT: span[1] }, span[1] - span[0]) : timelinePair(cur?.t, runClock, plan?.est_total_s ?? null);
          return (
            <span className="mono" data-testid="player-time" title="Run elapsed / dry-run estimate of the same program (cell clock)">
              {tp.elapsed} <span className="muted">/ {tp.total}</span>
            </span>
          );
        })()}
      </div>
      <div className="group">
        {!live && (
          <select className="field" style={{ width: 72 }} aria-label="Replay speed" data-testid="replay-speed" value={c.speed} onChange={(e) => (c.speed = Number(e.target.value))}>
            {REPLAY_SPEEDS.map((s) => (
              <option key={s} value={s}>
                {s}x
              </option>
            ))}
          </select>
        )}
        {status?.simulated && (
          <label className="row" title="Simulated cell: clock speed factor (POST /sim/speed)">
            <Gauge size={16} aria-hidden />
            <select className="field" style={{ width: 76 }} aria-label="Simulation speed" data-testid="sim-speed" disabled={!control?.you} onChange={(e) => void a.simSpeed(Number(e.target.value))} defaultValue="">
              <option value="" disabled>
                sim
              </option>
              {SIM_SPEEDS.map((s) => (
                <option key={s} value={s}>
                  {s >= SIM_MAX ? "max" : `${s}x`}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
    </div>
  );
}
