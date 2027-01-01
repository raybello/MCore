"""Planner joint-margin tracking buffer: 10.0 deg rule + JOINT_PLAN_MARGIN_DEG in plan mode (MCORE-268).

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)

Before (plan rules v4): ``Twin.pose_ok`` and ``Cell.plan_transit`` planned to the exact 10.0 deg joint-margin rule
with zero tracking buffer. Under ±15 % feedforward DR in Phase 6, unseen leg ``heldout-rnd-39266-00097`` (planned at
10.018 deg on J3) dipped below 10.0 deg across 27 policy episodes (min 9.933 deg), 24 paired TOPP-RA episodes (min
9.943 deg), and 27 production classic-timing episodes (min 9.8365 deg, and 9.969 deg even at zero DR).

Fix (plan rules v5, PM-approved 2026-12-29): ``Twin.JOINT_PLAN_MARGIN_DEG = 1.0`` deg (2.25x the 0.4439 deg max
measured joint-margin drop and 1.78x the 0.5610 deg max per-joint tracking error across all 20,198 Phase 6 episodes).
The runtime rule stays 10.0 deg; plan mode and planner pose/RRT checks enforce >= 11.0 deg.
"""
from __future__ import annotations

import pytest

from mcore_orc import kinematics as K
from mcore_orc.twin.validator import PLAN_RULES_VERSION, Twin


def _q_with_j3_margin(margin_deg: float) -> list[float]:
    """A pose near the hub whose J3 sits exactly ``margin_deg`` below its upper limit (0.0 deg)."""
    q = list(K.HUB_DEG)
    q[2] = float(K.Q_HI[2] / K.D2R) - margin_deg
    assert K.joint_margin_deg(K.rad(q)) == pytest.approx(margin_deg, abs=1e-6)
    return q


def test_joint_plan_margin_constant_and_rules_version():
    assert PLAN_RULES_VERSION == "5"
    assert Twin.JOINT_PLAN_MARGIN_DEG == pytest.approx(1.0)


def test_plan_mode_refuses_margin_between_rule_and_buffer_while_runtime_allows():
    tw = Twin(checker="python")
    base = float(tw.rules["joint_margin_deg"])
    buf = float(tw.JOINT_PLAN_MARGIN_DEG)
    assert base == pytest.approx(10.0)
    assert buf > 0.0

    q_tight = _q_with_j3_margin(base + 0.018)  # 10.018 deg (same margin as leg 00097)
    path = [list(K.HUB_DEG), q_tight]

    # Runtime check: 10.0 deg rule stays unchanged, so 10.018 deg has no joints/limits violation
    r_run = tw.check_path(path, "none", False, ("RCK",))
    assert not any(v.a == "joints" and v.b == "limits" for v in r_run.violations)

    # Plan mode: refuses < 10.0 + JOINT_PLAN_MARGIN_DEG (11.0 deg)
    tw._tilt_plan = 1
    try:
        r_plan = tw.check_path(path, "none", False, ("RCK",))
    finally:
        tw._tilt_plan = 0
    jv = [v for v in r_plan.violations if v.a == "joints" and v.b == "limits"]
    assert jv and jv[0].rule_mm == pytest.approx(base + buf)
    assert not r_plan.ok

    # pose_ok (planner / RRT) refuses < 11.0 deg
    assert not tw.pose_ok(q_tight, "none", False, ("RCK",))

    # Below the 10.0 deg rule: fails runtime check too, without duplicating the joints violation in plan mode
    q_bad = _q_with_j3_margin(base - 0.1)
    r_bad_run = tw.check_path([list(K.HUB_DEG), q_bad], "none", False, ("RCK",))
    assert any(v.a == "joints" and v.b == "limits" for v in r_bad_run.violations)
    tw._tilt_plan = 1
    try:
        r_bad_plan = tw.check_path([list(K.HUB_DEG), q_bad], "none", False, ("RCK",))
    finally:
        tw._tilt_plan = 0
    assert len([v for v in r_bad_plan.violations if v.a == "joints" and v.b == "limits"]) == 1

    # Above 11.0 deg: no joints/limits violation in plan mode
    q_safe = _q_with_j3_margin(base + buf + 0.5)
    tw._tilt_plan = 1
    try:
        r_ok = tw.check_path([list(K.HUB_DEG), q_safe], "none", False, ("RCK",))
    finally:
        tw._tilt_plan = 0
    assert not any(v.a == "joints" and v.b == "limits" for v in r_ok.violations)
