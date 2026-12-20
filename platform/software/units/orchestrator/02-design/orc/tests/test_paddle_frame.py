"""MCORE-266 Step 0b: the twin's wafer and tine boxes sit on the ARM-WEE paddle frame in every pose.

Before, `Twin._placed_with_frames` drew them level at the fork TCP with the heading of the flange axis: the paddle frame
only in the hand-off orientation (flange axis 30 deg below horizontal). On the stored transits the real paddle tilts up
to 69.8 deg with a wafer (100.5 deg without); with the flange axis near vertical the level heading spun (a tine point
moved 126 mm in a 0.4 deg sample step). With the true frame two stored wafer legs were in contact (wafer -0.36 mm into
PRS-T3D T3D-AIRCAP, -0.73 mm into the RCK-C10 nozzle brush; bench/paddle_frame.py) and were re-planned.

The reference here is ARM-WEE's own definition (wee_params.flange_in_fp: the flange in the paddle frame Fp), not
kinematics.R_FLANGE_PADDLE, checked at the stored wafer-transit pose with the largest paddle tilt.
"""
import importlib.util
import math

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import paths
from mcore_orc.twin.validator import Twin


def _wee_params():
    f = paths.repo_root() / "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py"
    spec = importlib.util.spec_from_file_location("wee_params", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _fp_bench(q):
    """Fp in the bench frame from the flange and wee_params.flange_in_fp (p_flange = Rf^T (p_fp - o))."""
    Rf, o = _wee_params().flange_in_fp()
    f = K.flange_from_frames(K.fk_frames(K.rad(q)))
    fl = f.copy()
    fl[:3, 3] = fl[:3, 3] * 1000.0 + [0.0, 0.0, K.DECK_TOP_Z * 1000.0]
    fp = np.eye(4)
    fp[:3, :3] = Rf.T
    fp[:3, 3] = -Rf.T @ o
    return fl @ fp


def _tilt_deg(m):
    return math.degrees(math.acos(max(-1.0, min(1.0, m[2, 2]))))


# The stored wafer-transit sample with the largest paddle tilt before the tilt bound (CTS-SPN leg of the store
# re-planned for the true paddle frame, 105.7 deg: the paddle past vertical with a wafer on it). Fixed here because
# the bounded store no longer has such a pose.
TILTED_Q = [43.92, -67.984, -62.785, 38.292, 24.543, -128.371]


@pytest.fixture(scope="module")
def tilted_pose():
    return _tilt_deg(_fp_bench(TILTED_Q)), TILTED_Q


@pytest.mark.parametrize("checker", ["python"])
def test_wafer_and_tines_on_the_paddle_frame_away_from_the_seats(checker, tilted_pose):
    tilt, q = tilted_pose
    assert tilt > 100.0                                  # far from a hand-off seat (paddle level there)
    tw = Twin(checker=checker)
    placed = {b.name: m for b, m in tw.placed_moving(q, "fork", True)}
    ref = _fp_bench(q)
    for name in ("wafer", "fork-tines"):
        assert np.abs(placed[name][:3, :3] - ref[:3, :3]).max() < 1e-9
        assert np.abs(placed[name][:3, 3] - ref[:3, 3]).max() < 1e-6
    # the level model this replaces: off by tens of millimetres at the wafer rim here
    zf = K.tcp_from_flange(K.flange_from_frames(K.fk_frames(K.rad(q))), K.TOOLS["fork"])[1][:, 2]
    h = math.atan2(zf[1], zf[0]) - K.FORK_CRANK
    level = np.array([[math.sin(h), math.cos(h), 0.0], [-math.cos(h), math.sin(h), 0.0], [0.0, 0.0, 1.0]])
    rim = np.array([[50.0 * math.cos(a), 50.0 * math.sin(a), 0.0] for a in np.linspace(0, 2 * math.pi, 73)])
    assert np.max(np.linalg.norm(rim @ level.T - rim @ ref[:3, :3].T, axis=1)) > 40.0


def test_native_places_the_paddle_like_python(tilted_pose):
    pytest.importorskip("mcore_twin_native")
    _tilt, q = tilted_pose
    tw = Twin(checker="python")
    nat = tw.native()
    tw.sync_tools({"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"})
    rp = tw.check_path([q], "fork", True)
    rn = nat.check_path([q], "fork", True)
    a = {(p.a, p.b): p.distance_mm for p in rp.min_by_pair if p.a in ("wafer", "fork-tines") and not p.bound}
    b = {(p.a, p.b): p.distance_mm for p in rn.min_by_pair if p.a in ("wafer", "fork-tines") and not p.bound}
    common = a.keys() & b.keys()
    assert common
    assert max(abs(a[k] - b[k]) for k in common) <= 0.021


def _checkers():
    out = ["python"]
    try:
        import mcore_twin_native  # noqa: F401
        out.append("native")
    except ImportError:
        pass
    return out


@pytest.mark.parametrize("checker", _checkers())
def test_wafer_leg_above_the_tilt_bound_is_refused(checker):
    """Owner decision 2026-12-19: rules.wafer_paddle_tilt_deg bounds the paddle tilt while a wafer is on the fork.
    The transit hub HUB_DEG tilts the paddle 65 deg: a wafer leg into it is refused (amber, 'paddle-tilt'), the same
    leg without a wafer passes, and the level wafer hub HUB_WAFER_DEG passes with the wafer."""
    tw = Twin(checker=checker)
    bound = tw.tilt_bound_deg()
    assert bound == 30.0
    tw.sync_tools({"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"})
    for a in tw.articulation_values:
        tw.set_articulation(a, 0.0)
    assert Twin.paddle_tilt_deg(K.HUB_DEG) > 60.0 and Twin.paddle_tilt_deg(K.HUB_WAFER_DEG) < 1.0
    leg = [list(K.HUB_WAFER_DEG), list(K.HUB_DEG)]
    r = tw.check_path(leg, "fork", True, ("RCK",))
    v = [p for p in r.violations if p.b == "paddle-tilt"]
    assert not r.ok and v and v[0].distance_mm > bound and v[0].rule_mm == bound
    assert not any(p.b == "paddle-tilt" for p in tw.check_path(leg, "fork", False, ("RCK",)).violations)
    assert tw.check_path([list(K.HUB_WAFER_DEG)], "fork", True, ("RCK",)).ok
    planner = tw.native() if checker == "native" else tw
    assert not planner.pose_ok(list(K.HUB_DEG), "fork", True, ("RCK",))       # the planner never goes there
    assert planner.pose_ok(list(K.HUB_WAFER_DEG), "fork", True, ("RCK",))
    assert planner.pose_ok(list(K.HUB_DEG), "fork", False, ("RCK",))          # no wafer, no bound
