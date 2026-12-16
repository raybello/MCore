import { describe, expect, it } from "vitest";
import { GUIDED_PATH, PACKML_STATES, actionAllowed, commandGate, modeGate, startGate, stateTone } from "@/lib/packml";
import { breakpointHit, filterRows, formatValue, signalRows, toggleWatch } from "@/lib/signals";
import { COLORS, STATUS_3D, contrast, hexToInt, hexToRgb, luminance, themeVars, tokensCss } from "@/lib/tokens";
import { clock, deg, jointUse, mm, seconds } from "@/lib/format";
import { lockLabel, lockView, refuseCountdown } from "@/lib/control";
import type { CellStatus, StateFrameData } from "@/types/api";

const status = (state: string, mode: "Production" | "Manual" | "Maintenance", allowed: string[], key = false): CellStatus => ({
  packml: { state, mode, allowed_commands: allowed },
  safety: { state: "ok", inputs: { key_dev_mode: key, arm_stop: true, smoke_B13: false, fault_arm: "not_wired", door_L: false } },
  simulated: true,
  t: 0,
  run: null,
  alarms: [],
  twin_warnings: [],
});
const op = { role: "operator" as const, holdsLock: true };

describe("PackML gating (SW-UI-R06, R19)", () => {
  it("has the 17 base states and the guided path", () => {
    expect(PACKML_STATES).toHaveLength(17);
    expect(GUIDED_PATH[0]).toBe("Stopped");
    expect(GUIDED_PATH.at(-1)).toBe("Complete");
  });
  it("tones", () => {
    expect(stateTone("Execute")).toBe("ok");
    expect(stateTone("Held")).toBe("warn");
    expect(stateTone("Aborted")).toBe("fault");
    expect(stateTone("Idle")).toBe("active");
    expect(stateTone("Stopped")).toBe("neutral");
  });
  it("enables a command only when online, operator, lock holder and allowed by SW-ORC", () => {
    const s = status("Stopped", "Production", ["Reset", "Abort"]);
    expect(commandGate("Reset", s, op, true).enabled).toBe(true);
    expect(commandGate("Hold", s, op, true).reason).toBe("state");
    expect(commandGate("Reset", s, { role: "viewer", holdsLock: true }, true).reason).toBe("role");
    expect(commandGate("Reset", s, { role: null, holdsLock: true }, true).reason).toBe("role");
    expect(commandGate("Reset", s, { role: "operator", holdsLock: false }, true).reason).toBe("lock");
    expect(commandGate("Reset", s, op, false).reason).toBe("offline");
    expect(commandGate("Reset", null, op, true).reason).toBe("offline");
  });
  it("start needs the mode of its kind and a startable state", () => {
    expect(startGate("recipe", status("Idle", "Production", []), op, true).enabled).toBe(true);
    expect(startGate("recipe", status("Idle", "Manual", []), op, true).reason).toBe("mode");
    expect(startGate("sequence", status("Idle", "Production", []), op, true).reason).toBe("mode");
    expect(startGate("sequence", status("Stopped", "Manual", []), op, true).enabled).toBe(true);
    expect(startGate("recipe", status("Execute", "Production", []), op, true).reason).toBe("state");
    expect(startGate("recipe", null, op, true).reason).toBe("offline");
    expect(startGate("recipe", status("Idle", "Production", []), { role: "viewer", holdsLock: true }, true).reason).toBe("role");
    expect(startGate("recipe", status("Idle", "Production", []), { role: "operator", holdsLock: false }, true).reason).toBe("lock");
  });
  it("mode changes only in Stopped / Idle / Aborted; Maintenance only with the key switch (SW-UI-R15)", () => {
    expect(modeGate("Manual", status("Stopped", "Production", []), op, true).enabled).toBe(true);
    expect(modeGate("Manual", status("Execute", "Production", []), op, true).reason).toBe("state");
    expect(modeGate("Maintenance", status("Idle", "Manual", []), op, true).hint).toContain("key switch");
    expect(modeGate("Maintenance", status("Idle", "Manual", [], true), op, true).enabled).toBe(true);
    expect(modeGate("Manual", null, op, true).reason).toBe("offline");
    expect(modeGate("Manual", status("Idle", "Manual", []), { role: "viewer", holdsLock: true }, true).reason).toBe("role");
    expect(modeGate("Manual", status("Idle", "Manual", []), { role: "operator", holdsLock: false }, true).reason).toBe("lock");
  });
  it("action modes", () => {
    expect(actionAllowed(["Manual"], status("Idle", "Manual", []))).toBe(true);
    expect(actionAllowed(["Manual"], status("Idle", "Production", []))).toBe(false);
    expect(actionAllowed(["Manual"], null)).toBe(false);
  });
});

const frame: StateFrameData = {
  t: 1,
  seq: 1,
  packml: { state: "Idle", mode: "Production" },
  arm: { joints_deg: [0, -75, -10, 70, 0, 0], tcp_mm: [480, 300, 600.5], tool: "fork", parked: true, moving: false, speed_class: null, fault: "E1" },
  stages: { fine_mm: { x: 0.5 }, coarse_mm: null },
  stations: { "CTS-SPN.lid": 0, "CUR-HOT.temp_c": 25.25, plain: "x" },
  wafers: { W01: "WIO-CAS:1" },
  tools: { fork: "FLANGE" },
  alarms: [],
};

describe("signals (SW-UI-R21)", () => {
  it("flattens the frame and the safety inputs with type and status", () => {
    const rows = signalRows(frame, status("Idle", "Production", []));
    const by = (k: string) => rows.find((r) => r.key === k);
    expect(by("Safety inputs (IOB)/arm_stop")).toMatchObject({ type: "Bool", status: "normal" });
    expect(by("Safety inputs (IOB)/door_L")?.status).toBe("alarm");
    expect(by("Safety inputs (IOB)/smoke_B13")?.status).toBe("normal");
    expect(by("Safety inputs (IOB)/fault_arm")?.status).toBe("unavailable");
    expect(by("Arm (MotionDevice)/J2.ActualPosition_deg")?.value).toBe("-75");
    expect(by("Arm (MotionDevice)/TCP.z_mm")).toMatchObject({ type: "Real", value: "600.50" });
    expect(by("Arm (MotionDevice)/fault")?.status).toBe("alarm");
    expect(by("Stages/fine_mm.x")?.value).toBe("0.50");
    expect(by("Station CUR-HOT/temp_c")?.value).toBe("25.25");
    expect(by("Station plain/plain")?.value).toBe("x");
    expect(by("Wafers (Product)/W01")?.value).toBe("WIO-CAS:1");
    expect(signalRows(undefined, null)).toEqual([]);
  });
  it("watch lists and filters", () => {
    const rows = signalRows(frame, null);
    let w = { name: "w", keys: [] as string[] };
    w = toggleWatch(w, "Tools (Equipment/Tools)/fork");
    expect(filterRows(rows, "", w.keys)).toHaveLength(1);
    w = toggleWatch(w, "Tools (Equipment/Tools)/fork");
    expect(w.keys).toEqual([]);
    expect(filterRows(rows, "tcp").length).toBe(3);
  });
  it("formats values", () => {
    expect(formatValue(null)).toBe("-");
    expect(formatValue([1, 2.5])).toBe("1, 2.50");
    expect(formatValue({ a: 1 })).toBe('{"a":1}');
    expect(formatValue(false)).toBe("false");
  });
  it("breakpoint = Hold when the step before it starts", () => {
    const ids = ["a", "b", "c"];
    expect(breakpointHit(0, ids, new Set(["b"]))).toBe(1);
    expect(breakpointHit(1, ids, new Set(["b"]))).toBeNull();
    expect(breakpointHit(2, ids, new Set(["c"]))).toBeNull();
  });
});

describe("design tokens (SW-UI-R10, R17)", () => {
  const css = tokensCss();
  it("has no gradients and both themes", () => {
    expect(css).not.toMatch(/gradient/i);
    expect(css).toContain(':root[data-theme="dark"]');
    expect(themeVars("light")).toContain("--c-red:");
  });
  for (const theme of ["light", "dark"] as const) {
    const c = COLORS[theme];
    it(`${theme}: text contrast >= 4.5:1 on every surface (WCAG 2.2 SC 1.4.3)`, () => {
      for (const bg of [c.surface, c.surface2, c.bg])
        for (const fg of [c.text, c.textMuted, c.red, c.amber, c.ok, c.accent]) expect(contrast(fg, bg), `${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5);
      for (const [fg, bg] of [[c.red, c.redSoft], [c.amber, c.amberSoft], [c.ok, c.okSoft], [c.accent, c.accentSoft], [c.accentText, c.accent]] as const)
        expect(contrast(fg, bg), `${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5);
    });
    it(`${theme}: UI components >= 3:1 (SC 1.4.11), 3D status fills stand out from part greys`, () => {
      expect(contrast(c.borderStrong, c.surface)).toBeGreaterThanOrEqual(3);
      const s = STATUS_3D[theme];
      for (const part of [c.part, c.partAlt]) {
        expect(Math.abs(luminance(s.red) - luminance(part)) + (hexToRgb(s.red)[0] - hexToRgb(part)[0]) / 255).toBeGreaterThan(0.25);
      }
      expect(contrast(s.amber, c.viewport) > 1.4 || contrast(s.amber, c.part) > 1.4).toBe(true);
    });
  }
  it("colour helpers", () => {
    expect(contrast("#000000", "#ffffff")).toBeCloseTo(21, 5);
    expect(hexToInt("#0000ff")).toBe(255);
    expect(() => hexToRgb("red")).toThrow();
  });
});

describe("format (SW-UI-R25)", () => {
  it("units and resolution", () => {
    expect(mm(1.234)).toBe("1.23 mm");
    expect(mm(null)).toBe("-");
    expect(deg(-75)).toBe("-75.00 deg");
    expect(deg(Number.NaN)).toBe("-");
    expect(seconds(5)).toBe("5.0 s");
    expect(seconds(125)).toBe("2 min 05 s");
    expect(seconds(3725)).toBe("1 h 02 min");
    expect(seconds(undefined)).toBe("-");
    expect(clock(3723.4)).toBe("01:02:03.4");
    expect(jointUse(-170, -180, 180)).toEqual({ frac: 10 / 360, nearLimit: false });
    expect(jointUse(175, -180, 180).nearLimit).toBe(true);
    expect(jointUse(0, 0, 0).frac).toBe(0);
  });
});

describe("control lock view (SW-UI-R13, R30)", () => {
  it("free, mine with a pending request, other", () => {
    expect(lockView(null, false)).toEqual({ kind: "free" });
    expect(lockView({ holder: null, you: false, pending_request_by: null }, false).kind).toBe("free");
    expect(lockView({ holder: "op", you: true, pending_request_by: "op2" }, false)).toEqual({ kind: "mine", pendingBy: "op2" });
    expect(lockView({ holder: "op2", you: false, pending_request_by: "op" }, true)).toEqual({ kind: "other", holder: "op2", requested: true });
    expect(lockLabel({ kind: "free" }, "op")).toBe("Control free");
    expect(lockLabel({ kind: "mine", pendingBy: null }, "op")).toBe("Control: op");
    expect(lockLabel({ kind: "mine", pendingBy: null }, null)).toBe("Control: you");
    expect(lockLabel({ kind: "other", holder: "x", requested: false }, "op")).toBe("Control: x");
  });
  it("10 s refusal countdown", () => {
    expect(refuseCountdown(0, 0)).toBe(10);
    expect(refuseCountdown(0, 3500)).toBe(7);
    expect(refuseCountdown(0, 20_000)).toBe(0);
  });
});
