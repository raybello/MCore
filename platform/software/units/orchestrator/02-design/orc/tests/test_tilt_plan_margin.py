"""The planner keeps the paddle tilt 1 deg under the bound on every planned path (MCORE-266, SW-ORC design Q15).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Before: ``Cell.plan_transit`` accepted direct and lift / retract / swing candidates with ``check_path`` at the 30 deg
rule on its samples, so 7 of 116 Gen 2 held-out wafer references reached 29.2-29.97 deg; only ``Twin.pose_ok`` (RRT,
shortcut) kept ``TILT_PLAN_MARGIN_DEG``. Now every check inside ``plan_transit`` runs in plan mode: bound - margin on
dense samples (``TILT_PLAN_DENSE_DEG``).
"""
import asyncio

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc.twin.validator import Twin, dense_samples

# Gen 2 held-out leg heldout-rnd-9266-00693: planned by a candidate at 29.967 deg before the fix
LEG = {"q0": [86.05894505643207, -18.07069613011589, -19.983542936674695, 2.0008624237876234, -48.64049475438607,
              -1.3553153172477437],
       "q1": [-23.921, -91.366, -41.676, 29.918, -59.447, -77.978],
       "loc": {"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"},
       "own": ("RCK",)}


def _q_at_tilt(target_deg: float) -> list[float]:
    """A pose near the level wafer hub with the given paddle tilt (bisection on joint 5)."""
    lo, hi = 0.0, 60.0
    base = list(K.HUB_WAFER_DEG)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        q = list(base)
        q[4] += mid
        if Twin.paddle_tilt_deg(q) < target_deg:
            lo = mid
        else:
            hi = mid
    q = list(base)
    q[4] += 0.5 * (lo + hi)
    return q


def _tilts(path):
    return [Twin.paddle_tilt_deg(q) for q in dense_samples(path, Twin.TILT_PLAN_DENSE_DEG)]


def test_plan_mode_refuses_a_tilt_between_the_margin_and_the_bound():
    tw = Twin(checker="python")
    bound = tw.tilt_bound_deg()
    q = _q_at_tilt(bound - 0.5 * tw.TILT_PLAN_MARGIN_DEG)
    path = [list(K.HUB_WAFER_DEG), q]
    r = tw.check_path(path, "fork", True, ("RCK",))
    assert not any(p.b == "paddle-tilt" for p in r.violations)          # the 30 deg rule: allowed
    tw._tilt_plan = 1
    try:
        r = tw.check_path(path, "fork", True, ("RCK",))
    finally:
        tw._tilt_plan = 0
    v = [p for p in r.violations if p.b == "paddle-tilt"]
    assert v and v[0].rule_mm == pytest.approx(bound - tw.TILT_PLAN_MARGIN_DEG)


def _stored_wafer_leg():
    """A stored RRT wafer leg (fork, wafer on, 3+ waypoints) from transits.json, with its scene: re-checked on use, not
    re-planned (the orc CI job plans no leg online it can take from the store, coordinator 2026-12-22)."""
    import json

    from mcore_orc.cell import TRANSITS
    for ctx, legs in sorted(json.loads(TRANSITS.read_text())["legs"].items()):
        tool, wafer, locs, _excl, own, lids = json.loads(ctx)
        for qa, qb, path in legs:
            if tool == "fork" and wafer and len(path) >= 3 and "RCK" in own and len(own) == 2:
                return {"q0": qa, "q1": qb, "loc": dict(locs), "own": tuple(own), "lids": dict(lids)}
    pytest.skip("no stored wafer leg")


def test_a_planned_wafer_leg_stays_under_the_plan_margin_on_dense_samples():
    # LEG (above) starts at 29.97 deg, over bound - margin, so no plan of it can pass; this takes a stored wafer leg
    # instead, so the dense-sample assertion is exercised on a real planned path (MCORE-266)
    from mcore_orc.cell import Cell
    cell = asyncio.run(Cell.simulated())
    tw = cell.twin
    leg = _stored_wafer_leg()
    seen = []
    orig = tw._with_tilt

    def spy(r, samples, tool, wafer):
        seen.append(tw._tilt_plan)
        return orig(r, samples, tool, wafer)

    tw._with_tilt = spy
    st = next(s for s in leg["own"] if s != "RCK")
    from_hub = np.allclose(leg["q0"], K.hub(True), atol=0.05)        # a stored leg runs station <-> the wafer hub
    path, chk = cell.plan_transit(leg["q0"], leg["q1"], "fork", True, locs=leg["loc"], own=leg["own"],
                                  lids=leg["lids"], from_station="RCK" if from_hub else st,
                                  to_station=st if from_hub else "RCK")
    assert seen and all(s > 0 for s in seen)                              # every check of the plan in plan mode
    assert tw._tilt_plan == 0
    assert chk.ok, chk.messages
    assert max(_tilts([leg["q0"]] + path)) <= tw.tilt_bound_deg() - tw.TILT_PLAN_MARGIN_DEG + 1e-9
    # and LEG's own start is refused by the planner (bound - margin)
    tw._tilt_plan = 1
    try:
        assert not tw.pose_ok(LEG["q0"], "fork", True, LEG["own"])
    finally:
        tw._tilt_plan = 0
