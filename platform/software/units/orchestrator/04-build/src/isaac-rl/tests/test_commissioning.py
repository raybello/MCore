"""Unit tests for Phase 7 sim-to-real commissioning analyzer and DR feedback (MCORE-269)."""
from __future__ import annotations

import json
import math

import pytest
import yaml

from mcore_isaac_rl.cli import main as cli_main
from mcore_isaac_rl.framework.commissioning import (
    NOMINAL_FLANGE_Z6_MM,
    analyze_commissioning,
    blank_template,
    fit_leak_down_curve,
    render_commissioning_markdown,
)


def _passing_measurements() -> dict:
    d = blank_template()
    d["hardware_verified"] = True
    d["flange_z6"]["measured_mm"] = 53.18
    d["flange_z6"]["residual_rms_mm"] = 0.09
    d["joints"]["coulomb_friction_nm"] = [0.40, 0.38, 0.32, 0.14, 0.11, 0.09]
    d["joints"]["viscous_damping_nm_s_rad"] = [1.30, 1.25, 1.05, 0.38, 0.32, 0.27]
    d["joints"]["backlash_deg"] = [0.06, 0.05, 0.05, 0.08, 0.07, 0.06]
    d["latency"]["max_ms"] = 45.0
    d["static_friction_tilt_deg"] = 10.5  # mu_s ~ 0.185
    for r in d["speed_ramps"]:
        r["optical_slip_mm"] = 0.04 * (r["pct"] / 100.0)
        r["tracking_error_mm"] = 0.8 * (r["pct"] / 100.0)
        r["passed"] = True
    return d


def test_leak_down_exponential_fit():
    tau_true = 2.5
    p0 = -65.0
    curve = [{"t_s": t, "p_kpa": p0 * math.exp(-t / tau_true)} for t in (0.0, 0.5, 1.0, 2.0, 4.0, 6.0)]
    fit = fit_leak_down_curve(curve)
    assert fit.p0_kpa == pytest.approx(p0, abs=0.01)
    assert fit.tau_leak_s == pytest.approx(tau_true, rel=0.02)
    assert fit.r_squared > 0.999
    assert fit.hold_time_to_50kpa_s == pytest.approx(-tau_true * math.log(50.0 / 65.0), abs=0.05)
    assert fit.hold_time_to_release_s > fit.hold_time_to_20kpa_s > fit.hold_time_to_50kpa_s > 0.0


def test_commissioning_pass_and_dr_feedback(tmp_path):
    meas = _passing_measurements()
    res = analyze_commissioning(meas)
    assert res["passed"] is True
    assert res["findings"] == []
    dr = res["dr_overrides"]["dr_ranges"]
    # Envelope-widening invariant: never narrower than Phase 4 DR ranges
    assert dr["mu_s"][0] <= 0.12 and dr["mu_s"][1] >= 0.35
    assert dr["joint_friction_scale"][0] <= 0.75 and dr["joint_friction_scale"][1] >= 1.25
    assert dr["q_noise_deg"][1] >= 0.05
    assert res["dr_overrides"]["flange_z6_delta_mm"] == pytest.approx(53.18 - NOMINAL_FLANGE_Z6_MM, abs=1e-3)
    assert res["dr_overrides"]["vacuum_robustness_inputs"]["tau_leak_s"] > 0.0

    md = render_commissioning_markdown(res)
    assert "PASS" in md and "FLANGE_Z6" in md and "tau_leak" in md

    # CLI round-trip: template + analyze
    tpl_p = tmp_path / "tpl.json"
    assert cli_main(["commission", "template", "--out", str(tpl_p)]) == 0
    assert tpl_p.is_file()

    in_p = tmp_path / "meas.json"
    in_p.write_text(json.dumps(meas, indent=2), encoding="utf-8")
    dr_p = tmp_path / "dr.yaml"
    rep_p = tmp_path / "rep.md"
    assert cli_main(["commission", "analyze", str(in_p), "--out-dr", str(dr_p), "--out-report", str(rep_p)]) == 0
    loaded_dr = yaml.safe_load(dr_p.read_text(encoding="utf-8"))
    assert loaded_dr["dr_ranges"]["mu_s"][0] <= 0.12
    assert "PASS" in rep_p.read_text(encoding="utf-8")


def test_commissioning_detects_slip_flange_latency_and_vacuum_failures():
    meas = _passing_measurements()
    meas["flange_z6"]["measured_mm"] = 54.2  # +1.2 mm > 0.5 mm tol
    meas["latency"]["max_ms"] = 135.0  # > 100 ms (2 ticks)
    meas["speed_ramps"][-1]["optical_slip_mm"] = 0.35  # > 0.25 mm
    meas["vacuum"]["sensor_s5_detect_ms"] = 75.0  # > 50 ms ARM-WEE-R03
    res = analyze_commissioning(meas)
    assert res["passed"] is False
    assert not res["checks"]["flange_z6_within_urdf_tol"]
    assert not res["checks"]["latency_within_2_steps"]
    assert not res["checks"]["speed_ramp_100pct_ok"]
    assert not res["checks"]["vacuum_s5_detect_ok"]
    assert len(res["findings"]) >= 4
