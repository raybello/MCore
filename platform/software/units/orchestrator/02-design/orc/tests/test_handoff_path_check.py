"""Every hand-off approach, release and retreat is path-checked along its whole length, not only at its end points.

Plane: [MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/) (ARM-INT), found by CTS-SPN
[MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (`cts_arm_check.py` path_check()).

How SW-ORC covers it (SW-ORC design 8.3, ICD-03 3.4 path rule): `poses.wafer_path` / `tool_path` build each
Cartesian segment (approach, entry, release, retreat, lift) as a straight TCP line with continuous IK every <= 4 mm;
`Cell.validate_plan` passes every segment to `Twin.check_path`, which splits it again so the TCP moves <= 4 mm and no
joint more than 1 deg between samples, and checks every sample against every rule. The engine runs that check for
every motion of every step before it moves (engine._step), in every mode.

The CTS coater case from the item, in the twin with the ARM-INT allocation scene's WET sub-enclosure box (ARM-INT
calcs/scene.py: x 0-300, y 550-850, z 0-400 above the deck; the WET-EXH PM decision moved its arm-side wall to
x <= 285): the ARM-INT allocation (510, 775, 120), heading 70.4 deg, A 40, straight 130 mm retreat keeps >= 20 mm at
both retreat end points but touches the box mid-retreat (contact, red); the coater as designed then (535, 728, 125), heading 68 deg,
A 20, 60 mm retreat turned 4 deg, then lift, keeps >= 20 mm to the wall on the whole path. The coater has since moved
(layout E, ADR-0023); this keeps the method honest.
"""
import itertools
import math

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import poses as P
from mcore_orc.twin.geometry import CellGeometry, Part, box
from mcore_orc.twin.validator import Twin, sample_path

DECK = 186.18
WET_RULE = 20.0   # ICD-03 3.4: arm and tool 20 mm to other stations
TOL_MM = 0.05   # IK convergence and the chord of a joint-linear step: the 4 mm step is met to within 0.05 mm
SEED = [100.0, -130.0, -40.0, -60.0, -20.0, -10.0]   # the ARM-INT branch with the coater behind the arm


def _wet_twin(x_max: float) -> Twin:
    v, f = box((0.0, 550.0, DECK), (x_max, 850.0, DECK + 400.0))
    return Twin(geo=CellGeometry(parts=[Part("WET-OLD", "WET sub-enclosure (ARM-INT allocation)", v, f, 0.0, "test")]))


def _segments(seat, A, L, heading, turn):
    """ARM-INT's coater sequence (cts_arm_check.cts_segments) with SW-ORC's own path builder (poses._line)."""
    seat = np.asarray(seat, float)
    R, fork = K.R_flange_fork(heading), K.tool_model("fork")
    rb = np.array([math.cos(math.radians(heading + 180 + turn)), math.sin(math.radians(heading + 180 + turn)), 0.0])
    rel = seat + [0, 0, -3]
    q = K.deg(K.ik(seat / 1000.0, R, fork, K.rad(SEED))[0])
    segs = {"approach": P._line(seat, seat + [0, 0, A], R, fork, q), "release": P._line(seat, rel, R, fork, q)}
    segs["retreat"] = P._line(rel, rel + L * rb, R, fork, segs["release"][-1])
    segs["lift"] = P._line(rel + L * rb, seat + [0, 0, A] + L * rb, R, fork, segs["retreat"][-1])
    return segs


def _wet(tw: Twin, path, whole: bool) -> float:
    if whole:
        r = tw.check_path(path, tool="fork")
        return min(p.distance_mm for p in r.min_by_pair if p.b == "WET-OLD")
    return min(min(p.distance_mm for p in tw.check_pose(q, tool="fork").min_by_pair if p.b == "WET-OLD")
               for q in (path[0], path[-1]))


def test_old_cts_allocation_retreat_fails_mid_path_on_the_wet_wall():
    tw = _wet_twin(300.0)
    segs = _segments((510.0, 775.0, 120.0), 40.0, 130.0, 70.4, 0.0)
    ends = _wet(tw, segs["retreat"], whole=False)
    path = _wet(tw, segs["retreat"], whole=True)
    assert ends >= WET_RULE          # an end-point check passes it
    assert path <= 0.0               # the whole-path check finds the contact mid-retreat (red below)
    r = tw.check_path(segs["retreat"], tool="fork")
    assert any(p.b == "WET-OLD" and p.status == "red" for p in r.violations)


def test_coater_as_designed_keeps_the_wet_rule_on_the_whole_path():
    tw = _wet_twin(285.0)
    segs = _segments((535.0, 728.0, 125.0), 20.0, 60.0, 68.0, 4.0)
    for name, seg in segs.items():
        d = _wet(tw, seg, whole=True)
        assert d >= WET_RULE, (name, d)
        r = tw.check_path(seg, tool="fork")
        assert not [p for p in r.violations if p.b == "WET-OLD"], name


def _plans():
    out = [P.wafer_path(s, k, slot) for s, slots in (("WIO-CAS", (1, 5)), ("WIO-PAL", (None,)), ("CTS-SPN", (None,)),
                                                      ("WET-BNC", (None,)), ("CUR-HOT", (None,)), ("PRS-CHK", (None,)))
           for k in ("pick", "place") for slot in slots]
    return out + [P.tool_path(w, k) for w in ("RCK:1", "RCK:2", "RCK:3", "RCK:4", "RCK:5", "PRS-DCK")
                  for k in ("couple", "release")]


@pytest.mark.parametrize("plan", _plans(), ids=lambda p: p.name)
def test_every_handoff_segment_is_sampled_densely(plan):
    """Every Cartesian segment of every hand-off and tool plan is a dense TCP line (<= 4 mm), and the whole-path check
    samples it at <= 4 mm TCP and <= 1 deg per joint between samples."""
    assert plan.ok, plan.error
    for seg in plan.segments:
        if not seg.cartesian or len(seg.q) < 2:
            continue
        tm = K.tool_model(plan.tool if plan.tool == "fork" else None)
        for a, b in zip(seg.q, seg.q[1:]):
            assert np.linalg.norm(K.tcp(K.rad(b), tm)[0] - K.tcp(K.rad(a), tm)[0]) * 1000.0 <= 4.0 + TOL_MM
        s = sample_path(seg.q, plan.tool if plan.tool == "fork" else None)
        for a, b in itertools.pairwise(s):
            assert np.abs(np.subtract(b, a)).max() <= 1.0 + 1e-9
            assert np.linalg.norm(K.tcp(K.rad(b), tm)[0] - K.tcp(K.rad(a), tm)[0]) * 1000.0 <= 4.0 + TOL_MM


def test_validate_plan_checks_every_segment_of_a_handoff(twin):
    """Cell.validate_plan hands every segment (approach, release, retreat, lift), with all its points, to the twin's
    whole-path check."""
    import asyncio

    from .conftest import sim_cell

    async def go():
        c = await sim_cell(twin)
        try:
            plan = P.wafer_path("CTS-SPN", "place")
            seen = []
            orig = c.twin.check_path

            def spy(path_deg, *a, **kw):
                seen.append([list(q) for q in path_deg])
                return orig(path_deg, *a, **kw)
            c.twin.check_path = spy
            try:
                c._motion_cache.clear()
                c.validate_plan(plan, {})
            finally:
                c.twin.check_path = orig
            for seg in plan.segments:
                if seg.speed == "lead-in" or not seg.cartesian:
                    continue
                assert any(all(q in path for q in seg.q) for path in seen), seg.label
        finally:
            await c.close()
    asyncio.run(go())
