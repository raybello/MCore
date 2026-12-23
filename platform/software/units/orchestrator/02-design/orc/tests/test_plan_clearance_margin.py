"""The plan clearance margin (measured DR tracking displacement per body and speed class) and the plan-rules hash
(MCORE-266, SW-ORC design Q18; owner decision 2026-12-21: the clearance rules apply to the executed arm).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Before: references were planned to margin >= 0, so the DR tracking error took the executed path through the rule
(the TOPP-RA control collided natively on fork legs from the park cradle, commanded margin 0.02 mm). In plan mode every
pair must now clear its rule by base + D(body, speed class) (``Twin._with_clearance``), and a change to the plan
rules invalidates the stored transits and the recipe-path cache even when the geometry hash is unchanged.
"""
import json
import types

import pytest

from mcore_orc import kinematics as K
from mcore_orc.twin import validator as V
from mcore_orc.twin.validator import PairResult, Twin

NAMES = ["<=20", "20-100", "100-250", "250-500", ">500"]


def _table(slow: float, fast: float, base: float = 0.5) -> dict:
    rows = {n: {"link4": slow if i < 2 else fast, "tool-fork": slow if i < 2 else fast} for i, n in enumerate(NAMES)}
    return {"version": 2, "base_mm": base, "speed_edges_mm_s": [20.0, 100.0, 250.0, 500.0], "speed_names": NAMES,
            "body_mm": rows}


@pytest.fixture(scope="module")
def tw():
    return Twin(checker="python")


@pytest.fixture
def table(tw):
    def use(t):
        tw._plan_clear, tw._plan_clear_loaded = t, True
    yield use
    tw._plan_clear, tw._plan_clear_loaded = None, False


def test_a_slow_motion_takes_the_classes_up_to_its_own_and_a_transit_takes_all(tw, table):
    table(_table(slow=1.0, fast=6.0))
    assert tw.tracking_margin_mm("link4", 20.0) == pytest.approx(1.0)      # corridor: <= 20 only
    assert tw.tracking_margin_mm("link4", 100.0) == pytest.approx(1.0)     # opening: <= 20 and 20-100
    assert tw.tracking_margin_mm("link4", 250.0) == pytest.approx(6.0)     # free
    assert tw.tracking_margin_mm("link4", None) == pytest.approx(6.0)      # transit: every class
    assert tw.tracking_margin_mm("link9", 20.0) == pytest.approx(1.0)      # no row: the largest body of the class


def test_self_pairs_use_the_measured_relative_displacement(tw, table):
    t = _table(slow=1.0, fast=6.0)
    table(t)
    p = PairResult("link4", "SELF", "tool-fork", 5.0, 0.0, "ok")
    assert tw.clearance_need_mm(p, None) == pytest.approx(0.5 + 6.0 + 6.0)   # no pair row: D(a) + D(b) bound
    t["pair_mm"] = {n: {"link4|tool-fork": 0.3 if i < 2 else 0.6} for i, n in enumerate(NAMES)}
    assert tw.clearance_need_mm(p, None) == pytest.approx(0.5 + 0.6)         # measured: the wrist joints only
    assert tw.clearance_need_mm(p, 20.0) == pytest.approx(0.5 + 0.3)
    p = PairResult("link4", "SELF", "base_link", 5.0, 0.0, "ok")
    assert tw.clearance_need_mm(p, None) == pytest.approx(0.5 + 6.0)         # the base is fixed: D(link4)


def test_plan_mode_adds_the_tracking_margin_only_inside_plan_mode(tw, table):
    q0 = list(K.HUB_WAFER_DEG)
    q1 = list(q0)
    q1[0] += 5.0
    base = tw.check_path([q0, q1], "fork", False)
    if not base.ok:
        pytest.skip("the test path does not pass the base rules in this geometry")
    table(_table(slow=0.0, fast=0.0, base=0.0))
    tw._tilt_plan += 1
    try:
        assert tw.check_path([q0, q1], "fork", False).ok              # zero margin: the base rules
        table(_table(slow=500.0, fast=500.0))                         # half a metre: every pair inside it
        r = tw.check_path([q0, q1], "fork", False)
        assert not r.ok and any("plan clearance" in m for m in r.messages)
        assert any(v.b_part.startswith("plan clearance margin") for v in r.violations)
    finally:
        tw._tilt_plan -= 1
    assert tw.check_path([q0, q1], "fork", False).ok                  # outside plan mode: unchanged


def test_the_shipped_table_is_complete_when_present(tw):
    pc = tw.plan_clearance()
    if pc is None:
        pytest.skip("no plan clearance table in this checkout")
    assert pc["base_mm"] == tw.PLAN_MARGIN
    # the measured classes cover every speed class the arm runs (devices/arm.SPEED_MM_S: free 250 mm/s at most); the
    # table keeps the edges above them unmeasured (the arm never moves faster), so no lookup reaches a missing class
    from mcore_orc.devices.arm import SPEED_MM_S
    names, edges = pc["speed_names"], pc["speed_edges_mm_s"]
    for sp in SPEED_MM_S.values():
        i = next((k for k, e in enumerate(edges) if sp <= e), len(names) - 1)
        assert i < len(names), (sp, names, edges)
    for n in pc["speed_names"]:
        assert pc["body_mm"].get(n), f"speed class {n} has no measured bodies"


def test_plan_rules_hash_changes_with_any_plan_rule(monkeypatch, tmp_path):
    h0 = V.plan_rules_hash()
    monkeypatch.setattr(Twin, "TILT_PLAN_MARGIN_DEG", Twin.TILT_PLAN_MARGIN_DEG + 0.5)
    h1 = V.plan_rules_hash()
    monkeypatch.undo()
    f = tmp_path / "plan_clearance.yaml"
    f.write_text("base_mm: 0.5\nbody_mm: {}\n")
    monkeypatch.setattr(Twin, "PLAN_CLEARANCE", f)
    h2 = V.plan_rules_hash()
    f.write_text("base_mm: 0.7\nbody_mm: {}\n")
    h3 = V.plan_rules_hash()
    assert len({h0, h1, h2, h3}) == 4


def test_stored_transits_from_other_plan_rules_are_not_loaded(monkeypatch, tmp_path):
    from mcore_orc import cell as C
    f = tmp_path / "transits.json"
    legs = {"ctx": [[[0.0] * 6, [1.0] * 6, [[1.0] * 6]]]}
    monkeypatch.setattr(C, "TRANSITS", f)
    obj = types.SimpleNamespace(transit_store={})
    f.write_text(json.dumps({"format": 2, "geometry": C.geometry_hash(), "plan_rules": "older-rules", "legs": legs}))
    C.Cell.load_transits(obj)
    assert obj.transit_store == {}                                   # same geometry, other plan rules: re-plan
    f.write_text(json.dumps({"format": 2, "geometry": C.geometry_hash(), "plan_rules": V.plan_rules_hash(),
                             "legs": legs}))
    C.Cell.load_transits(obj)
    assert obj.transit_store == legs


def test_the_shipped_transit_store_matches_the_plan_rules():
    from mcore_orc import cell as C
    d = json.loads(C.TRANSITS.read_text())
    assert d.get("plan_rules") == V.plan_rules_hash(), "re-plan transits.json (bench/replan_clearance.py --write)"


def test_the_recipe_path_cache_key_follows_the_plan_rules(monkeypatch):
    from mcore_orc import plan_cache as PC
    twin = types.SimpleNamespace(checker="python", geo=types.SimpleNamespace())
    a = PC.environment_fingerprint(twin)
    monkeypatch.setattr(V, "plan_rules_hash", lambda: "other-rules")
    b = PC.environment_fingerprint(twin)
    assert a != b


def test_a_self_pair_takes_the_smaller_of_the_corner_and_the_closest_point_bound(tw, table):
    t = _table(slow=1.0, fast=6.0)
    t["pair_mm"] = {n: {"link4|link6": 0.5} for n in NAMES}       # the corner bound
    t["pair_closest_mm"] = {"link4|link6": 0.061}                  # the normal-projected lever at the closest point
    table(t)
    p = PairResult("link4", "SELF", "link6", 0.66, 0.0, "ok")
    assert tw.clearance_need_mm(p, None) == pytest.approx(0.5 + 0.061)
    t["pair_closest_mm"] = {"link4|link6": 0.9}                    # a larger closest-point bound: the corner wins
    assert tw.clearance_need_mm(p, None) == pytest.approx(0.5 + 0.5)


def test_the_planner_uses_the_per_pair_self_margins(tw, table):
    # coordinator 2026-12-22: the planner's self pairs use each pair's own need (Twin.self_margin_table, native
    # Model.self_margins), not the plain plan margin; the near pairs (selfcol.NEAR_PAIRS) are contact only (0)
    from mcore_orc.twin.selfcol import NEAR_PAIRS
    table(_table(slow=5.0, fast=5.0))
    tw._tilt_plan += 1
    try:
        assert tw.rrt_margin_mm() == pytest.approx(tw.PLAN_MARGIN + 5.0)   # static pairs: + the tracking margin
        tbl = tw.self_margin_table()
        assert all(tbl[p] == 0.0 for p in NEAR_PAIRS)
        far = [v for p, v in tbl.items() if p not in NEAR_PAIRS]
        assert far and min(far) >= tw.PLAN_MARGIN
        import inspect
        assert "margin=self.self_margin_table()" in inspect.getsource(Twin.pose_ok)
    finally:
        tw._tilt_plan -= 1
