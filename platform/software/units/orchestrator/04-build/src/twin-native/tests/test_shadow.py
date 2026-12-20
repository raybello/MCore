"""The engine flag (MCORE_ORC_TWIN_CHECKER): python by default; shadow runs both and refuses any disagreement; native
answers alone. Hand-offs pass and strict (real cell) refusals stay identical across both checkers."""
import mcore_orc.kinematics as K
import pytest
from mcore_orc import poses as P
from mcore_orc.cli import SIM_EXCLUSIONS
from mcore_orc.twin import planner
from mcore_orc.twin.validator import CHECKER_ENV, CheckResult, Twin

import mcore_twin_native
from mcore_twin_native import NativeTwin

# a level wafer on the fork inside the riser tube C01 (orc tests/test_structure.py; MCORE-266: the wafer sits on the
# true paddle frame, the old pose [0, -120, -30, 30, 0, 0] holds the paddle vertical and misses the tube)
THROUGH_RISER = [-98.6, -128.7, -54.0, 73.5, -18.4, -168.9]


def test_default_is_python(monkeypatch):
    monkeypatch.delenv(CHECKER_ENV, raising=False)
    assert Twin().checker == "python"
    monkeypatch.setenv(CHECKER_ENV, "fast")
    with pytest.raises(ValueError):
        Twin()


@pytest.fixture(scope="module", params=["strict", "sim"] if SIM_EXCLUSIONS else ["strict"])
def shadow(request):
    t = Twin(exclusions=SIM_EXCLUSIONS if request.param == "sim" else (), checker="shadow")
    t.sync_tools({"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"})
    return request.param, t


def test_shadow_agrees_on_handoffs_and_keeps_refusals(shadow):
    _, t = shadow
    t.set_articulation("CTS-SPN.lid", 1.0)
    try:
        approach = P.wafer_path("CTS-SPN", "place", None).segments[0].q
        r = t.check_path(approach, "fork", True, "CTS-SPN", "seat")
        assert r.ok  # layout E (ADR-0023, MCORE-38): CTS hand-off passes on the strict twin with no allowance
        park = list(K.PARK_DEG)
        r = t.check_path([park, list(K.PARK_EXIT_DEG)], "fork")
        assert r.ok  # the park cradle's fixed leg: designed fit of the default twin (SW-ORC-R37, MCORE-240)
        riser_hit = [list(K.HUB_WAFER_DEG), THROUGH_RISER]  # wafer through the riser tube C01
        r = t.check_path(riser_hit, "fork", True)
        assert r.status == "red" and {"ARM-INT-C01 riser tube"} <= {v.b_part for v in r.violations}
    finally:
        t.set_articulation("CTS-SPN.lid", 0.0)
    assert t.shadow_log["check_path"] >= 3 and t.shadow_log["disagreements"] == []


def test_native_mode_keeps_the_strict_refusals():
    t = Twin(checker="native")
    path = [list(K.HUB_WAFER_DEG), THROUGH_RISER]   # the wafer through the riser tube C01
    r = t.check_path(path, "fork", True)
    assert not r.ok and t._check_path(path, "fork", True).status == r.status


def test_shadow_refuses_a_disagreement(shadow, monkeypatch):
    _, t = shadow
    path = [list(K.PARK_EXIT_DEG), [10.0, -100.0, -20.0, 70.0, 0.0, 0.0]]
    ref = t._check_path(path, "fork")
    real = NativeTwin.check_path

    def wrong(self, *a, **kw):  # a native result that passes what Python refuses (or the reverse)
        r = real(self, *a, **kw)
        return CheckResult(not r.ok, "red" if r.ok else "ok", r.min_by_pair, [] if not r.ok else r.violations,
                           r.joint_margin_deg, r.messages)

    monkeypatch.setattr(NativeTwin, "check_path", wrong)
    n = len(t.shadow_log["disagreements"])
    got = t.check_path(path, "fork")
    assert got.status == "red" and not got.ok and "disagree" in got.messages[-1]
    assert len(t.shadow_log["disagreements"]) == n + 1
    assert ref.min_by_pair == got.min_by_pair


def test_shadow_planner(shadow):
    _, t = shadow
    a, b = list(K.PARK_EXIT_DEG), [40.0, -95.0, -15.0, 75.0, 10.0, 0.0]
    if not (t.pose_ok(a, "fork") and t.pose_ok(b, "fork")):
        pytest.skip("end poses not free on this twin")
    n, bad = t.shadow_log["rrt_connect"], len(t.shadow_log["disagreements"])
    planner.rrt_connect(t, a, b, "fork", False, iters=60, step=10.0, seed=7)
    assert t.shadow_log["rrt_connect"] == n + 1 and len(t.shadow_log["disagreements"]) == bad


def test_exports():
    assert {"NativeTwin", "differences", "never_less", "default_threads"} <= set(mcore_twin_native.__all__)
