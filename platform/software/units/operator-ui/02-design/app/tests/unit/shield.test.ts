import { describe, expect, it } from "vitest";
import { clearanceMarginText, marginTone, policyLabel, shieldLabel, shieldTone, slipMarginText } from "@/lib/shield";
import { signalRows } from "@/lib/signals";
import type { CellStatus, StateFrameData } from "@/types/api";

describe("runtime shield formatting helpers (MCORE-269)", () => {
  it("maps statuses to SW-UI tones and labels", () => {
    expect(shieldTone("pass")).toBe("ok");
    expect(shieldTone("fallback")).toBe("warn");
    expect(shieldTone("hold")).toBe("error");
    expect(shieldTone("idle")).toBe("neutral");
    expect(shieldTone(undefined)).toBe("neutral");

    expect(shieldLabel("pass")).toBe("PASS");
    expect(shieldLabel("fallback")).toBe("FALLBACK");
    expect(shieldLabel("hold")).toBe("HOLD");
    expect(shieldLabel("idle")).toBe("IDLE");
    expect(shieldLabel(undefined)).toBe("IDLE");
  });

  it("formats active timing, policy version, and stage", () => {
    expect(policyLabel(null)).toBe("classic (built-in)");
    expect(policyLabel({ timing: "classic", policy_id: null, policy_stage: null, policy_version: null })).toBe(
      "classic (built-in)",
    );
    expect(
      policyLabel({
        timing: "rl-policy",
        policy_id: "arm_transit/gen4/v1",
        policy_stage: "candidate",
        policy_version: "v1",
      }),
    ).toBe("rl-policy · arm_transit/gen4/v1 [candidate]");
    expect(policyLabel({ timing: "rl-policy", policy_id: null, policy_stage: null, policy_version: null })).toBe("rl-policy");
    expect(policyLabel({ timing: "rl-policy", policy_id: "arm_transit/gen4/v1", policy_stage: null, policy_version: "v1" })).toBe(
      "rl-policy · arm_transit/gen4/v1",
    );
  });

  it("formats clearance and slip margins with tones", () => {
    expect(clearanceMarginText(null)).toBe("-");
    expect(clearanceMarginText(12.4)).toBe("+12.40 mm");
    expect(clearanceMarginText(-0.5)).toBe("-0.50 mm");

    expect(slipMarginText(null, null)).toBe("- (no wafer)");
    expect(slipMarginText(0.532, 0.468)).toBe("53.2% (eta 0.47)");
    expect(slipMarginText(0.85)).toBe("85.0%");

    expect(marginTone(null, 2.0)).toBe("muted");
    expect(marginTone(-0.1, 2.0)).toBe("txt-red");
    expect(marginTone(1.0, 2.0)).toBe("txt-amber");
    expect(marginTone(5.0, 2.0)).toBe("txt-ok");
  });

  it("emits Runtime Shield rows in signalRows telemetry", () => {
    const frame: StateFrameData = {
      t: 1.0,
      seq: 1,
      packml: { state: "Idle", mode: "Production" },
      arm: { joints_deg: [0, -70, -35, 60, 0, 0], tcp_mm: [0, 0, 0], tool: "fork", parked: false, moving: false, speed_class: "free", fault: null },
      stages: { fine_mm: null, coarse_mm: null },
      stations: {},
      wafers: {},
      tools: {},
      alarms: [],
      shield: {
        status: "fallback",
        reason_code: "SHIELD_INFERENCE_TIMEOUT",
        detail: "fallback to classic",
        timing: "rl-policy",
        policy_id: "arm_transit/gen4/v1",
        policy_stage: "candidate",
        policy_version: "v1",
        clearance_margin_mm: 8.5,
        slip_margin: 0.62,
        eta_fric_max: 0.38,
        tilt_deg: 12.0,
        joint_margin_deg: 20.0,
        sigma_min_m_rad: 0.08,
        inference_ms: 0.18,
        decisions: 10,
        fallbacks: 1,
        holds: 0,
      },
    };
    const status: CellStatus | null = null;
    const rows = signalRows(frame, status);
    const byKey = new Map(rows.map((r) => [r.key, r]));
    expect(byKey.get("Runtime Shield/status")?.value).toBe("fallback");
    expect(byKey.get("Runtime Shield/policy_id")?.value).toBe("arm_transit/gen4/v1");
    expect(byKey.get("Runtime Shield/clearance_margin_mm")?.value).toBe("8.50");
    expect(byKey.get("Runtime Shield/slip_margin")?.value).toBe("0.62");
  });
});
