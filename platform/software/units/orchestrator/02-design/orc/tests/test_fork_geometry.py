# The twin's fork is the ARM-WEE fork as designed (finding F3, design Q5; PM decision 2026-12-16 option (a), ADR-0023,
# MCORE-38): its frame against ARM-WEE's own definition, the F3 pair at its 10 mm rule, and every hand-off TV-1 and
# e2e-smoke use on the strict (real-cell) twin, including the three re-taught for the real fork (CUR-HOT root cut,
# WET-BNC heading 169, WIO-CAS slot 1 raised exit).
import importlib.util

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import paths
from mcore_orc import poses as P
from mcore_orc.twin.validator import fork_parts

LIDS = {"CTS-SPN": {"CTS-SPN.lid": 1.0}, "CUR-HOT": {"CUR-HOT.lid": 1.0},
        "WET-BNC": {"WET-BNC.lid": 1.0, "WET-EXH.shutter": 1.0}}
TOOLS = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}


def _wee_params():
    f = paths.repo_root() / "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py"
    spec = importlib.util.spec_from_file_location("wee_params", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_fork_frame_matches_arm_wee_and_the_paddle_lands_on_the_tines():
    W = _wee_params()
    Rf, o = W.flange_in_fp()
    ref = np.eye(4)
    ref[:3, :3] = Rf.T @ W.R_PM
    ref[:3, 3] = Rf.T @ (W.T_PM - o)
    m = K.fork_fm_to_flange()
    assert np.abs(ref - m).max() < 1e-9
    parts, dev, src = fork_parts()
    assert src == "fork_cache.npz" and dev == pytest.approx(0.1)        # the cache matches the ARM-WEE STEP
    R = K.R_flange_fork(0.0)
    Rp = np.column_stack([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])   # paddle frame at heading 0
    t = K.tool_model("fork").t_tcp * 1000.0
    v = next(v for n, v, _f in parts if "paddle" in n)
    fp = ((v @ m[:3, :3].T + m[:3, 3]) - t) @ (R.T @ Rp)
    assert np.allclose(fp.min(0), [-53.0, -132.0, -3.0], atol=0.2) and np.allclose(fp.max(0), [53.0, 28.0, -0.5], atol=0.2)


def _check(twin, st, kind, slot=None):
    plan = P.wafer_path(st, kind, slot)
    assert plan.ok, plan.error
    twin.sync_tools(TOOLS)
    for k in twin.articulation_values:
        twin.set_articulation(k, LIDS.get(st, {}).get(k, 0.0))
    out, prev = [], None
    try:
        for seg in plan.segments:
            r = twin.check_path(seg.q, "fork", seg.wafer, P.twin_station(st), "seat", q_start=prev)
            prev = seg.q[-1]
            out.append(r)
    finally:
        for k in twin.articulation_values:
            twin.set_articulation(k, 0.0)
    return out


def test_f3_fork_to_the_raised_cts_lid_keeps_10_mm(strict_twin):
    rs = _check(strict_twin, "CTS-SPN", "place")
    lid = [p for r in rs for p in r.min_by_pair if p.b == "CTS-SPN|CTS-SPN.lid"]
    assert lid and min(p.distance_mm for p in lid) >= 10.0 and {p.rule_mm for p in lid} == {10.0}


@pytest.mark.parametrize("st,kind,slot", [("WIO-CAS", "pick", 1), ("WIO-CAS", "pick", 2), ("WIO-CAS", "place", 1),
                                          ("WIO-PAL", "place", None), ("WIO-PAL", "pick", None),
                                          ("CTS-SPN", "place", None), ("CTS-SPN", "pick", None),
                                          ("CUR-HOT", "place", None), ("CUR-HOT", "pick", None),
                                          ("WET-BNC", "place", None), ("WET-BNC", "pick", None),
                                          ("PRS-CHK", "place", None), ("PRS-CHK", "pick", None)])
def test_every_handoff_passes_the_strict_twin(strict_twin, st, kind, slot):
    for r in _check(strict_twin, st, kind, slot):
        assert r.ok, (st, kind, slot, [v.as_dict() for v in r.violations])


def test_retaught_handoffs_stay_inside_icd_03():
    h = P.handoffs()
    assert h["CTS-SPN"]["xy"] == [528, 140] and h["CTS-SPN"]["heading"] == -22      # ADR-0023
    assert h["WET-BNC"]["xy"] == [805, 690] and h["WET-BNC"]["heading"] == 11       # ADR-0024 (MCORE-257, mirrored)
    assert h["CUR-HOT"]["xy"] == [860, 458] and h["CUR-HOT"]["heading"] == 75       # ADR-0024 (MCORE-257, mirrored)
    assert h["PRS-CHK"]["xy"] == [210, 650] and h["PRS-CHK"]["heading"] == 180      # ADR-0024 (MCORE-257, +90 deg)
    assert P.RACK[3] == ((435, 675), 120.0, -120.0)                                 # ADR-0024 (MCORE-257)
    pick = P.wafer_path("WIO-CAS", "pick", 1)
    z = [round(K.to_bench(K.tcp(K.rad(q), K.tool_model("fork"))[0])[2] - P.DECK, 1) for q in pick.all_q()]
    assert max(z) == pytest.approx(180 + 52, abs=0.2) and pick.segments[-2].label.startswith("corridor")
