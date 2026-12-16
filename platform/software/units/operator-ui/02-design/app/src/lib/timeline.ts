// The player's time readout (PM review round 1, fix 1): one consistent pair, both on the cell clock. "Elapsed" is the
// time since the current program's run started (its first step event) and stops when the run ends; "estimate" is that
// same program's dry-run total. Without a run the elapsed side is blank, never the cell's uptime.
import { clock } from "./format";

export interface RunClock {
  startT: number | null;
  endT: number | null;
}

export const NO_RUN: RunClock = { startT: null, endT: null };
const BLANK = "--:--:--.-";

export function timelinePair(frameT: number | undefined, run: RunClock, estimateS: number | null): { elapsed: string; total: string; elapsedS: number | null } {
  let elapsedS: number | null = null;
  if (run.startT !== null && frameT !== undefined) {
    const now = run.endT !== null ? Math.min(frameT, run.endT) : frameT;
    elapsedS = Math.max(0, now - run.startT);
  }
  return { elapsed: elapsedS === null ? BLANK : clock(elapsedS), total: estimateS === null ? BLANK : clock(estimateS), elapsedS };
}

/** The run is over when SW-ORC reports a resting PackML state after it started. */
export function runEnded(state: string | undefined): boolean {
  return state === "Complete" || state === "Stopped" || state === "Aborted";
}
