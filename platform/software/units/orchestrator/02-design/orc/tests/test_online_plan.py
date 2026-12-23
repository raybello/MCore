"""Online planning stays covered in CI (MCORE-266, coordinator 2026-12-22).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The slow tests now find their legs in ``twin/data/transits.json`` (``twin-native/bench/store_test_legs.py``), so this
test plans a short leg online through the Python checker: the Python RRT-Connect (``planner.rrt_connect`` with the
``python`` checker) between two open poses above the deck, then the whole-path check of its result. A regression in
online planning still fails CI. Budget: under 2 minutes.
"""
import time

from mcore_orc.twin.planner import rrt_connect
from mcore_orc.twin.validator import Twin

FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
HOME = [0.0, -70.0, -35.0, 60.0, 0.0, 0.0]
NEAR = [-45.0, -70.0, -35.0, 60.0, 0.0, 0.0]   # J1 -45 deg: open space above the deck (pose_ok)


def test_a_short_leg_is_planned_online_through_the_python_checker():
    tw = Twin(checker="python")
    tw.sync_tools(FORK)
    t0 = time.monotonic()
    path = rrt_connect(tw, HOME, NEAR, "fork", False, ("RCK",), iters=300, seed=7)
    assert path is not None, "RRT found no path between two open poses"
    assert max(abs(a - b) for a, b in zip(path[0], HOME)) < 1e-3
    assert max(abs(a - b) for a, b in zip(path[-1], NEAR)) < 1e-3
    r = tw.check_path(path, "fork", False, ("RCK",))
    assert r.ok, [v.as_dict() for v in r.violations]
    assert time.monotonic() - t0 < 120.0
