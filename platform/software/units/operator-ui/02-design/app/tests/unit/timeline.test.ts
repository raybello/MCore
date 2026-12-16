import { describe, expect, it } from "vitest";
import { NO_RUN, runEnded, timelinePair } from "@/lib/timeline";

describe("player time readout (PM review fix 1)", () => {
  it("without a run: blank elapsed, never the cell uptime against the estimate", () => {
    const p = timelinePair(66_264.4, NO_RUN, 5.0); // the round-1 screenshot: cell clock 18:24:24.4, jog estimate 5 s
    expect(p.elapsed).toBe("--:--:--.-");
    expect(p.total).toBe("00:00:05.0");
    expect(timelinePair(undefined, NO_RUN, null)).toEqual({ elapsed: "--:--:--.-", total: "--:--:--.-", elapsedS: null });
  });
  it("during a run: elapsed since its first step, on the same clock as the estimate", () => {
    const p = timelinePair(66_267.4, { startT: 66_264.4, endT: null }, 5.0);
    expect(p.elapsedS).toBeCloseTo(3.0);
    expect(p.elapsed).toBe("00:00:03.0");
    expect(p.total).toBe("00:00:05.0");
  });
  it("after the run: elapsed stops at its end; replay before the start clamps to zero", () => {
    expect(timelinePair(70_000, { startT: 100, endT: 1291.4 }, 1191.4).elapsed).toBe("00:19:51.4");
    expect(timelinePair(50, { startT: 100, endT: null }, 10).elapsedS).toBe(0);
  });
  it("resting states end a run", () => {
    expect(["Complete", "Stopped", "Aborted"].every(runEnded)).toBe(true);
    expect(["Idle", "Execute", "Held", "Starting", undefined].some(runEnded)).toBe(false);
  });
});
