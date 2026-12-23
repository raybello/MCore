"""Plan mode refines a link-to-static pair to the twin's exact link value before it counts as a clearance miss
(MCORE-266, coordinator 2026-12-22).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The base check reports a link's check-hull distance (point-model spheres + vendor-mesh vertices, a conservative bound)
and refines it with ``Twin.link_value`` only when the hull fails the rule. Plan mode adds the clearance need on top, so
a hull bound that passes the rule but not rule + need counted as a miss. On the CUR lift, link2 to the ARM-INT P08 park
cradle head reads 10.14 mm on its hull and 10.23 mm exact over the samples (18.40 mm exact at the hull's own worst
pose). Plan mode now refines such pairs to the exact minimum over the samples. The hull must stay the conservative
side (tests/test_bounds_conservative.py).
"""
import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import poses as P
from mcore_orc.cell import LIDS
from mcore_orc.twin.validator import Twin, sample_path

FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
NAMES = ["<=20", "20-100", "100-250", "250-500", ">500"]
LINKS = ("link2", "link3", "link4", "link5", "link6")


def _table(d: float, base: float = 0.5) -> dict:
    return {"version": 2, "base_mm": base, "speed_edges_mm_s": [20.0, 100.0, 250.0, 500.0], "speed_names": NAMES,
            "body_mm": {n: {b: d for b in LINKS + ("fork-tines", "fork-neck", "tool-fork", "wafer")}
                        for n in NAMES}}


@pytest.fixture(scope="module")
def tw():
    t = Twin(checker="python")
    t.sync_tools(FORK)
    return t


@pytest.fixture
def plan_mode(tw):
    def use(d, base=0.5):
        tw._plan_clear, tw._plan_clear_loaded = _table(d, base), True
        tw._tilt_plan += 1
    yield use
    tw._tilt_plan = max(0, tw._tilt_plan - 1)
    tw._plan_clear, tw._plan_clear_loaded = None, False


def _open(tw, v):
    for k in LIDS.values():
        tw.set_articulation(k, v)


def _seg(label_prefix):
    P.TEACH.pop("CUR-HOT", None)
    return next(s for s in P.wafer_path("CUR-HOT", "place").segments if s.label.startswith(label_prefix))


def _p08(tw, seg):
    """link2 to P08 over the segment: the base check's (hull) minimum and the exact minimum over the same samples."""
    r = tw.check_path(seg.q, "fork", seg.wafer, "CUR-HOT", "seat")
    hull = min(p.distance_mm for p in r.min_by_pair if p.a == "link2" and "P08" in p.b)
    sb = next(s for s in tw.static if "P08" in s.key)
    exact = tw.exact_link_min("link2", sb, sample_path(seg.q, "fork"), "fork", seg.wafer)
    return hull, exact


def test_cur_link2_to_p08_hull_bound_is_refined_to_the_exact_value(tw, plan_mode):
    # the lift from Z_s - 3 to z 190: a need between the hull minimum and the exact minimum is a miss on the hull alone
    # and not on the exact value. The numbers depend on whether the full vendor meshes are present (L1b), so the test
    # takes them from the twin
    _open(tw, 1.0)
    try:
        seg = _seg("corridor [836.7, 371.1, 190")
        hull, exact = _p08(tw, seg)
        assert exact >= hull - 0.01 and exact - hull > 0.05, (hull, exact)
        plan_mode((hull + exact) / 2 - 10.0, base=0.0)
        r = tw.check_path(seg.q, "fork", seg.wafer, "CUR-HOT", "seat")
        p08 = [p for p in r.min_by_pair if p.a == "link2" and "P08" in p.b]
        assert p08 and p08[0].distance_mm == pytest.approx(exact, abs=0.02), (p08, exact)
        assert not [v for v in r.violations if v.a == "link2" and "P08" in v.b]
    finally:
        _open(tw, 0.0)


def test_a_pair_still_short_after_refinement_stays_a_miss(tw, plan_mode):
    _open(tw, 1.0)
    try:
        seg = _seg("corridor [836.7, 371.1, 190")
        _hull, exact = _p08(tw, seg)
        plan_mode(exact - 10.0 + 1.0, base=0.0)      # need 1 mm above the exact value
        r = tw.check_path(seg.q, "fork", seg.wafer, "CUR-HOT", "seat")
        miss = [v for v in r.violations if v.a == "link2" and "P08" in v.b and v.b_part.startswith("plan clearance")]
        assert miss and miss[0].distance_mm == pytest.approx(exact, abs=0.02), (miss, exact)
    finally:
        _open(tw, 0.0)


def test_the_hull_is_never_above_the_exact_value(tw):
    """For a sample of poses near the structure and the stations, every link-to-static pair the base check reports on
    its hull is at or below the exact link value (the hull is the conservative side)."""
    rng = np.random.default_rng(266)
    lo, hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
    statics = {sb.key: sb for sb in tw.static}
    checked = 0
    for i in range(60):
        q = [float(v) for v in np.clip(np.array(K.PARK_DEG) + rng.normal(0, 35, 6), lo + 6, hi - 6)]
        r = tw.check_pose(q, "fork")
        for p in r.min_by_pair:
            # p.bound: the raw box gap, used only beyond rule + 25 mm (deviations not subtracted), not the hull
            if p.a not in LINKS or p.b not in statics or p.status != "ok" or p.bound or p.distance_mm > 40.0:
                continue
            exact = tw.exact_link_min(p.a, statics[p.b], [q], "fork", False)
            assert exact >= p.distance_mm - 0.02, (q, p.a, p.b, p.distance_mm, exact)
            checked += 1
    assert checked >= 20, checked


def test_near_self_pairs_are_contact_only_in_plan_mode(tw, plan_mode):
    # coordinator 2026-12-22 (N2): links i and i+2 keep rule 0 with no plan margin and no D; other self pairs keep theirs
    from mcore_orc.twin.selfcol import NEAR_PAIRS
    assert {tuple(sorted(p)) for p in NEAR_PAIRS} == {("base_link", "link2"), ("link1", "link3"), ("link2", "link4"),
                                                       ("link3", "link5"), ("link4", "link6")}
    plan_mode(1.0)
    tbl = tw.self_margin_table()
    assert all(tbl[p] == 0.0 for p in NEAR_PAIRS)
    assert tbl[frozenset(("link2", "link5"))] > tw.PLAN_MARGIN
    q = [-47.8, -72.0, -33.8, 39.1, -2.6, -29.2]   # J5 ~ 0: link4-link6 structurally ~0.06 mm apart
    r = tw.check_path([q, q], "fork", False, ("RCK",))
    assert not [v for v in r.violations if v.b == "SELF" and frozenset((v.a, v.b_part)) in NEAR_PAIRS]


def test_self_pair_bound_row_is_refined_at_its_need(tw):
    # e2e-smoke under the shipped table (2026-12-22), the transit to pick WIO-CAS slot 1: without a margin the self
    # check stops at link3-link6's hull bound (6.03 mm, clear of the plain 5 mm rule); the planner checks the same pair
    # at rule + need (1.74 mm) and reaches the exact distance. The whole-path check must measure it the same way, so a
    # self pair counts as a miss only on its exact value at its need.
    from mcore_orc.twin.selfcol import full_links
    q = [87.001, -118.357, -16.881, -62.036, -35.229, -24.17]
    tw._tilt_plan += 1
    try:
        if tw.plan_clearance() is None:
            pytest.skip("no shipped clearance table")
        r = tw.check_path([q, q], "fork", False, ("RCK", "WIO"))
        tbl = tw.self_margin_table()
        for v in r.violations:
            if v.b == "SELF" and v.b_part.startswith("plan clearance"):
                pair = v.b_part[len("plan clearance margin ("):-1]
                rows = [s for s in tw.selfcheck.check(q, "fork", False, margin={frozenset((v.a, pair)): 10.0})
                        if {s.a, s.b_part} == {v.a, pair}]
                assert rows and not rows[0].bound, (v, rows)
        if full_links():
            assert tw.pose_ok(q, "fork", False, ("RCK", "WIO"))
            assert tbl[frozenset(("link3", "link6"))] > 1.0
            assert not [v for v in r.violations if v.a == "link3" and "link6" in v.b_part], r.messages
    finally:
        tw._tilt_plan -= 1


def test_park_exit_seated_fit_is_not_a_plan_clearance_miss(tw):
    # e2e-smoke run 2 (2026-12-23), the transit out of park under the shipped table: link6 rests on its P09 cradle
    # head at park (-0.30 mm, a designed fit the base check skips). The plan-mode refinement took that sample as the
    # pair's minimum against the approach floor (5 mm + 1.10 mm); each sample now takes its own rule and the skipped
    # ones do not count.
    path = [list(K.PARK_DEG), list(K.PARK_EXIT_DEG), [-137.8, -75.3, -38.7, -9.4, -7.3, -77.5]]
    tw._tilt_plan += 1
    try:
        if tw.plan_clearance() is None:
            pytest.skip("no shipped clearance table")
        r = tw.check_path(path, "fork", False, ("RCK", "WIO"))
        p09 = [v for v in r.violations if v.a == "link6" and "P09" in v.b]
        assert not [v for v in p09 if v.distance_mm <= 0.0], (p09, r.messages)
    finally:
        tw._tilt_plan -= 1
    sb = next(s for s in tw.static if "P09" in s.key)
    assert tw.exact_link_min("link6", sb, [list(K.PARK_DEG)], "fork", False) <= 0.0   # the fit is still contact
