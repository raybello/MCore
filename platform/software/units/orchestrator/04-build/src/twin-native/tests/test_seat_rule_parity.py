# The closed seat-contact rule (MCORE-266, ADR-0025): the native checker agrees with Twin on the fork pushed into each
# station's wafer-seat parts (red, rule 0), on the designed contacts (the wafer seated, the PRS-CHK paddle under its
# wafer stand-in, the fork in its RCK slot-5 cradle) and on every hand-off path.
# Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)
import sys
from pathlib import Path

import pytest

ORC_TESTS = Path(__file__).resolve().parents[4] / "02-design" / "orc" / "tests"
sys.path.insert(0, str(ORC_TESTS))

import test_seat_rule as S
from mcore_orc import poses as P
from test_parity import assert_same


@pytest.mark.parametrize("st", S.STATIONS)
def test_fork_into_seat_parity(pair, st):
    twin, native = pair
    twin.sync_tools(S.FORK)
    S.open_all(twin)
    try:
        part, hit, q = S.fork_into_seat(twin, st)
        assert hit and q is not None, (st, part)
        own = P.twin_station(st)
        ref = twin.check_pose(q, "fork", False, own, "seat")
        got = native.check_pose(q, "fork", False, own, "seat")
        assert_same(ref, got)
        assert ref.status == "red"
    finally:
        S.open_all(twin, 0.0)


def test_handoffs_and_designed_contacts_parity(pair):
    twin, native = pair
    twin.sync_tools(S.FORK)
    S.open_all(twin)
    try:
        for st in S.STATIONS:
            for kind in ("place", "pick"):
                p = P.wafer_path(st, kind, 1 if st == "WIO-CAS" else None)
                for seg in p.segments:
                    args = (seg.q, "fork", seg.wafer, P.twin_station(st), "seat")
                    ref, got = twin.check_path(*args), native.check_path(*args)
                    assert ref.ok, (st, kind, seg.label)
                    assert_same(ref, got)
    finally:
        S.open_all(twin, 0.0)
    for kind in ("couple", "release"):
        for seg in P.tool_path("RCK:5", kind).segments:
            args = (seg.q, "fork", False, "RCK", "tool")
            assert_same(twin.check_path(*args), native.check_path(*args))


def test_plan_mode_link_refinement_parity(pair):
    # MCORE-266: plan mode refines a link-to-static pair with Twin.link_value before it counts as a miss; the native
    # checker goes through the same Twin._with_clearance, so both report link2 to P08 at its exact value
    from test_plan_link_refine import _p08, _table
    twin, native = pair
    twin.sync_tools(S.FORK)
    S.open_all(twin)
    try:
        seg = next(s for s in P.wafer_path("CUR-HOT", "place").segments if s.label.startswith("corridor [836.7, 371.1, 190"))
        hull, exact = _p08(twin, seg)
        twin._plan_clear, twin._plan_clear_loaded = _table((hull + exact) / 2 - 10.0, 0.0), True
        twin._tilt_plan += 1
        try:
            args = (seg.q, "fork", seg.wafer, "CUR-HOT", "seat")
            ref, got = twin.check_path(*args), native.check_path(*args)
            assert_same(ref, got)
            assert next(p.distance_mm for p in ref.min_by_pair if p.a == "link2" and "P08" in p.b) == \
                pytest.approx(exact, abs=0.02)
        finally:
            twin._tilt_plan -= 1
            twin._plan_clear, twin._plan_clear_loaded = None, False
    finally:
        S.open_all(twin, 0.0)


def test_plan_mode_pose_ok_per_pair_self_margins_parity(pair):
    # coordinator 2026-12-22: the planner's self pairs use per-pair needs (Twin.self_margin_table / Model.self_margins)
    # and near pairs are contact only; Python and native pose_ok agree on random poses in plan mode with the table
    import numpy as np
    from mcore_orc import kinematics as K
    twin, native = pair
    twin.sync_tools(S.FORK)
    if twin.plan_clearance() is None:
        pytest.skip("no clearance table")
    twin._tilt_plan += 1
    try:
        rng = np.random.default_rng(42)
        lo, hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
        agree = 0
        for _ in range(150):
            q = [float(v) for v in np.clip(np.array(K.PARK_DEG) + rng.normal(0, 30, 6), lo + 11, hi - 11)]
            assert twin.pose_ok(q, "fork", False, ("RCK",)) == native.pose_ok(q, "fork", False, ("RCK",)), q
            agree += 1
        assert agree == 150
    finally:
        twin._tilt_plan -= 1
