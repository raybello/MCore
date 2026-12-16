"""Collisions must be reported whatever the Python checker says: known colliding and near-miss cases."""
import mcore_orc.kinematics as K
import numpy as np
from conftest import random_poses

from mcore_twin_native import NativeTwin, _core

CUBE_V = np.array([[x, y, z] for x in (0, 10) for y in (0, 10) for z in (0, 10)], float)
CUBE_F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
                   [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def at(x):
    m = np.eye(4)
    m[0, 3] = x
    return m


def test_coal_distance_on_known_cubes():
    cube = _core.mesh(CUBE_V, CUBE_F)
    assert _core.distance(cube, at(0), cube, at(13.5)) == 3.5  # 3.5 mm gap
    assert _core.distance(cube, at(0), cube, at(5)) <= 0  # overlapping


def test_bad_mesh_is_rejected():
    import pytest

    with pytest.raises((IndexError, ValueError)):
        _core.mesh(CUBE_V, np.array([[0, 1, 8]]))


def test_colliding_path_is_never_ok(pair):
    twin, _native = pair
    # drive the wrist far below the deck: a certain collision
    path = [list(K.PARK_DEG), [0.0, 170.0, 10.0, 0.0, 0.0, 0.0]]
    path[1] = [float(np.clip(v, lo + 1, hi - 1)) for v, lo, hi in zip(path[1], np.degrees(K.Q_LO), np.degrees(K.Q_HI))]
    assert not twin.check_path(path, "fork").ok
    for prune in (False, True):
        res = NativeTwin(twin, prune=prune).check_path(path, "fork")
        assert not res.ok and res.violations


def test_early_exit_never_changes_a_result(pair):
    twin, _ = pair
    plain, fast = NativeTwin(twin, prune=False), NativeTwin(twin)
    poses = list(random_poses(20, seed=9))
    for a, b in zip(poses[::2], poses[1::2]):
        for tool, wafer, own, contact in (("fork", True, "CTS-SPN", "seat"), ("none", False, None, False)):
            x = plain.check_path([a, b], tool, wafer, own, contact)
            y = fast.check_path([a, b], tool, wafer, own, contact)
            assert (x.ok, x.status, x.messages) == (y.ok, y.status, y.messages)
            assert [(p.a, p.b, p.b_part, p.distance_mm, p.status) for p in x.min_by_pair] == \
                   [(p.a, p.b, p.b_part, p.distance_mm, p.status) for p in y.min_by_pair]


def test_joint_limit_margin_is_enforced(pair):
    _, native = pair
    q = list(K.PARK_DEG)
    q[0] = float(np.degrees(K.Q_HI)[0]) - 1.0
    res = native.check_pose(q, "fork")
    assert not res.ok and any(v.a == "joints" for v in res.violations)
    assert not native.pose_ok(q, "fork")


def test_empty_path_is_an_error(pair):
    import pytest

    _, native = pair
    with pytest.raises(ValueError):
        native.check_path([], "fork")
