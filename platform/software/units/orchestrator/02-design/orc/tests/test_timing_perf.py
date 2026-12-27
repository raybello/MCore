# MCORE-261: the arm timing selector (classic default, the trained-policy hook, the speed-class clamp), the
# performance read-out of a dry run and of a run, and the run trajectory for 3D playback.
import itertools
import json
import math
from pathlib import Path

import jsonschema
import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import timing as T
from mcore_orc.clock import SimClock
from mcore_orc.devices.arm import (
    JOINT_SPEED_DEG_S,
    SLOW_ZONE_CLASSES,
    SLOW_ZONE_V_RAD_S,
    SPEED_MM_S,
    ArmDriver,
    ArmSim,
)
from mcore_orc.performance import SLIP_REASON, min_clearance, run_performance, step_perf
from mcore_orc.record import Recorder
from mcore_orc.trajectory import FPS

from .conftest import run, sim_cell

SCHEMAS = Path(__file__).resolve().parents[1] / "mcore_orc" / "schemas"
PATH = [[10.0, -60.0, -20.0, 60.0, 5.0, 5.0], [25.0, -50.0, -30.0, 50.0, 0.0, 10.0], list(K.PARK_DEG)]


def schema(name):
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text())


def pre_261_law(path_deg, speed_mm_s, tool, slow_zone: bool = False):
    """The classic timing law: TCP cap or joint-speed cap (SLOW_ZONE_V_RAD_S in slow zones, else 60 deg/s)."""
    tm = K.tool_model(tool)
    pts = [K.rad(q) for q in path_deg]
    jcap = math.degrees(SLOW_ZONE_V_RAD_S) if slow_zone else JOINT_SPEED_DEG_S
    out = []
    for a, b in itertools.pairwise(pts):
        la = np.linalg.norm(K.tcp(b, tm)[0] - K.tcp(a, tm)[0]) * 1000.0
        ja = float(np.max(np.abs(b - a))) / K.D2R
        out.append(max(la / speed_mm_s, ja / jcap, 1e-3))
    return out


class _Stub:
    """A trained-policy stand-in: scales the classic durations by `k` (k < 1 asks for more than the cap)."""

    def __init__(self, name, k):
        self.name, self.k, self.description = name, k, f"test stub x{k}"

    def durations(self, pts, speed, tm):
        return [d * self.k for d in T.classic_durations(pts, speed, tm)]


@pytest.fixture
def stub():
    made = []

    def make(name, k):
        s = _Stub(name, k)
        T.register(s)
        made.append(name)
        return s
    yield make
    for n in made:
        T.unregister(n)


@pytest.mark.parametrize("speed", sorted(SPEED_MM_S))
def test_classic_is_the_old_timing_law(speed):
    pts = [K.PARK_DEG] + PATH
    sz = speed in SLOW_ZONE_CLASSES
    got = T.segment_durations(T.get(None), [K.rad(q) for q in pts], SPEED_MM_S[speed], K.tool_model("fork"),
                              slow_zone=sz)
    assert got == pre_261_law(pts, SPEED_MM_S[speed], "fork", slow_zone=sz)


def test_catalogue_default_and_refusals():
    cat = {t["name"]: t for t in T.catalogue()}
    assert cat["classic"]["available"] and cat["classic"]["default"]
    assert not cat[T.POLICY_SLOT]["available"]                 # the trained-policy slot is listed, unavailable
    jsonschema.validate({"default": T.DEFAULT, "timings": T.catalogue()}, schema("timings"))
    assert T.get(None).name == T.get("classic").name == "classic"
    for bad in ("warp", T.POLICY_SLOT, ""):
        with pytest.raises(T.TimingError) as e:
            T.get(bad)                                          # never replaced by classic
        assert e.value.valid == ["classic"]
    with pytest.raises(ValueError):
        T.register(_Stub("classic", 0.5))                       # classic cannot be replaced


def test_speed_class_clamp_holds_against_a_policy_that_asks_for_more(stub):
    """Safety rule (design 7, MCORE-261): a timing can never move the TCP faster than its speed-class cap."""
    fast = stub("stub-fast", 0.1)
    pts = [K.rad(q) for q in [K.PARK_DEG] + PATH]
    tm = K.tool_model("fork")
    for speed in SPEED_MM_S.values():
        assert T.segment_durations(fast, pts, speed, tm) == T.classic_durations(pts, speed, tm)

    async def go():
        clock = SimClock()
        arm = ArmDriver(ArmSim(tool="fork"), clock)
        assert arm.set_timing("stub-fast") == "stub-fast" and arm.timing == "stub-fast"
        est = arm.estimate_s(PATH, "corridor")
        t0 = clock.now()
        await arm.move_path(PATH, "corridor")
        took = clock.now() - t0
        classic = sum(pre_261_law([K.PARK_DEG] + PATH, SPEED_MM_S["corridor"], "fork", slow_zone=True))
        assert est == pytest.approx(classic)
        assert took >= classic - 0.05                           # the move took at least the capped time
        # the simulator's own segment durations are the capped ones, so the TCP and joints never beat the slow-zone cap
        arm.b.plan([K.rad(q) for q in PATH], SPEED_MM_S["corridor"], slow_zone=True)
        pts = [K.PARK_DEG] + PATH
        assert arm.b.traj.durations == pre_261_law(pts, SPEED_MM_S["corridor"], "fork", slow_zone=True)
        tm = K.tool_model("fork")
        for a, b, d in zip(pts, pts[1:], arm.b.traj.durations):
            mm = float(np.linalg.norm(K.tcp(K.rad(b), tm)[0] - K.tcp(K.rad(a), tm)[0])) * 1000.0
            assert mm / d <= SPEED_MM_S["corridor"] + 1e-9
            jrad = float(np.max(np.abs(K.rad(b) - K.rad(a))))
            assert jrad / d <= SLOW_ZONE_V_RAD_S + 1e-9
    run(go())


def test_policy_hook_slower_timing_and_bad_outputs(stub):
    slow = stub("stub-slow", 2.0)
    pts = [K.rad(q) for q in [K.PARK_DEG] + PATH]
    tm = K.tool_model("fork")
    c = T.classic_durations(pts, 250.0, tm)
    assert T.segment_durations(slow, pts, 250.0, tm) == pytest.approx([2 * x for x in c])
    assert any(t["name"] == "stub-slow" and t["available"] for t in T.catalogue())

    class Bad:
        name, description = "stub-bad", "returns NaN"

        def durations(self, pts, speed, tm):
            return [math.nan] * (len(pts) - 1)

    class Short:
        name, description = "stub-short", "one duration too few"

        def durations(self, pts, speed, tm):
            return [1.0] * (len(pts) - 2)
    for m in (Bad(), Short()):
        T.register(m)
        try:
            with pytest.raises(T.TimingError):
                T.segment_durations(m, pts, 250.0, tm)
        finally:
            T.unregister(m.name)

    async def go():
        clock = SimClock()
        arm = ArmDriver(ArmSim(tool="fork"), clock)
        arm.set_timing("stub-slow")
        await arm.move_path(PATH, "free")
        assert clock.now() == pytest.approx(2 * sum(pre_261_law([K.PARK_DEG] + PATH, 250.0, "fork")), abs=0.05)
        with pytest.raises(T.TimingError):
            arm.set_timing("warp")
    run(go())


def test_read_out_helpers():
    from mcore_orc.twin.validator import CheckResult, PairResult
    c = CheckResult(True, "ok", min_by_pair=[PairResult("link6", "ARM-RCK", "P1", 31.0, 20.0, "ok"),
                                             PairResult("fork-tines", "CTS-SPN", "lid", 12.5, 10.0, "ok"),
                                             PairResult("wafer", "CTS-SPN", "seat", 0.0, -1e9, "ok")],
                    tilt_max_deg=4.25)
    m = min_clearance(c)
    assert (m["a"], m["slack_mm"], m["rule_mm"]) == ("fork-tines", 2.5, 10.0)      # least slack, not least distance
    p = step_perf([{"path": "x", "status": "ok", "min_clearance": m, "tilt_deg": 4.25, "tilt_bound_deg": 30.0},
                   {"path": "y", "status": "amber", "min_clearance": None, "tilt_deg": None, "tilt_bound_deg": None}])
    assert p["slip"] is None and p["slip_reason"] == SLIP_REASON and p["amber"] == 1 and p["red"] == 0
    assert p["min_clearance"]["path"] == "x" and p["tilt_deg"] == 4.25
    jsonschema.validate(p, schema("performance")["$defs"]["stepPerf"] | {"$defs": schema("performance")["$defs"]})


def test_shared_read_out_defs_are_identical():
    """plan-result and performance carry the same read-out definitions (one TS interface each in SW-UI)."""
    assert schema("plan-result")["$defs"] == schema("performance")["$defs"]


def test_manual_run_records_read_out_and_bounded_trajectory(tmp_path, twin):
    from mcore_orc.engine import Engine, dry_run
    from mcore_orc.packml import Mode

    async def go():
        cell = await sim_cell(twin)
        try:
            cell.packml.mode = Mode.MANUAL
            steps = [{"action": "move_joints", "args": {"q_deg": list(K.PARK_EXIT_DEG), "speed": "corridor"}},
                     {"action": "wait", "args": {"s": 2}}]
            plan = dry_run(cell, steps, timing="classic")
            jsonschema.validate(plan, schema("plan-result"))
            assert plan["timing"] == "classic" and plan["summary"]["slip"] is None
            assert plan["steps"][0]["perf"]["min_clearance"]["rule_mm"] >= 0
            with pytest.raises(T.TimingError):
                dry_run(cell, steps, timing=T.POLICY_SLOT)
            rec = Recorder(tmp_path)
            eng = Engine(cell, rec, on_error="abort")
            eng.start(steps, "sequence", "0", "", "test", 100.0, timing="classic", plan=plan)
            rs = await eng.wait()
            assert rs.state == "Stopped", rs.error
            pr = run_performance(rec, rs.run_id)
            jsonschema.validate(pr, schema("performance"))
            assert pr["timing"] == "classic" and pr["plan_est_s"] == plan["est_total_s"]
            assert pr["virtual_end_s"] == pytest.approx(cell.clock.now(), abs=0.1)
            assert pr["cycle_s"] == pytest.approx(pr["virtual_end_s"] - pr["virtual_start_s"], abs=0.1)
            assert pr["steps"][0]["perf"]["min_clearance"]["rule_mm"] >= 0
            for st in pr["steps"]:
                assert st["result"] == "done" and st["perf"]["slip"] is None
            frames = rec.frames(rs.run_id)
            assert 3 <= len(frames) <= FPS * pr["cycle_s"] + 10            # bounded: <= FPS per virtual second
            ts = [f["t"] for f in frames]
            assert ts == sorted(ts) and frames[-1]["arm"]["joints_deg"] == pytest.approx(K.PARK_EXIT_DEG, abs=1e-3)
            moving = [b["t"] - a["t"] for a, b in itertools.pairwise(frames) if a["arm"]["moving"]]
            assert moving and min(moving) >= 1.0 / FPS - 1e-6
            assert pr["trajectory"]["frames"] == len(frames)
            rec.close()
        finally:
            await cell.close()
    run(go())


def test_old_run_record_without_frames_loads(tmp_path):
    rec = Recorder(tmp_path)
    rec.start_run("old", "e2e-smoke", "0.1.0", "x", "Production", "op", True, 100.0, [1], [], 0.0)
    rec.step("old", 0, {"id": "s0", "action": "wait", "args": {}}, None, 0.0, 2.0, "done", None)
    rec.end_run("old", 2.0, "Complete")
    pr = run_performance(rec, "old")
    assert pr["timing"] == "classic" and pr["cycle_s"] == 2.0 and pr["trajectory"]["frames"] == 0
    assert pr["steps"][0]["perf"] is None and rec.frames("old") == []
    jsonschema.validate(pr, schema("performance"))
    assert run_performance(rec, "nope") is None
    rec.close()


def test_thin_keeps_every_change_and_the_ends():
    from mcore_orc.trajectory import thin

    def f(t, wafer_at="WIO-CAS", q=0.0):
        return {"t": t, "arm": {"tool": "fork", "fault": None, "joints_deg": [q] * 6}, "wafers": {"W01": wafer_at},
                "tools": {}, "stations": {}, "packml": {"state": "Execute", "mode": "Production"}, "alarms": []}
    frames = [f(i * 0.1, "PADDLE" if 300 <= i < 700 else "WIO-CAS", i) for i in range(1000)]
    out = thin(frames, 50)
    assert len(out) <= 50 and out[0] is frames[0] and out[-1] is frames[-1]
    ts = {x["t"] for x in out}
    assert frames[300]["t"] in ts and frames[700]["t"] in ts          # the pick and the place are never dropped
    assert thin(frames, 2000) is frames
