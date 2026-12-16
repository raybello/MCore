"""The native checker must give the Python checker's answers (strict twin and twin with the simulation allowances)."""
import itertools

import mcore_orc.kinematics as K
import numpy as np
import pytest
from conftest import random_poses
from mcore_orc.twin.planner import rrt_connect
from mcore_orc.twin.validator import sample_path

from mcore_twin_native import NativeTwin, differences, never_less

CASES = [("fork", False, None, False), ("fork", True, "CTS-SPN", "seat"), ("none", False, "WET-BNC", False),
         ("docking", False, "CUR-HOT", "tool"), (None, False, None, False)]


def key(p):
    return p.a, p.b, p.b_part if p.b == "SELF" else ""


def assert_same(ref, got):
    assert (got.ok, got.status) == (ref.ok, ref.status)
    assert got.messages == ref.messages
    a, b = {key(p): p for p in ref.min_by_pair}, {key(p): p for p in got.min_by_pair}
    assert a.keys() == b.keys()
    for k, x in a.items():
        y = b[k]
        assert (y.status, y.rule_mm) == (x.status, x.rule_mm), k
        if x.distance_mm > 0:  # penetration depth is not defined by either engine
            assert y.distance_mm == pytest.approx(x.distance_mm, abs=0.021), k
    assert sorted(map(key, got.violations)) == sorted(map(key, ref.violations))


@pytest.mark.parametrize("tool", ["fork", "none", "docking"])
def test_sample_path_is_identical(pair, tool):
    _twin, native = pair
    path = list(random_poses(6, seed=5))
    assert native.sample_path(path, tool) == sample_path(path, tool)


def test_single_poses(pair):
    twin, native = pair
    seen = set()
    for i, q in enumerate(random_poses(200)):
        tool, wafer, own, contact = CASES[i % len(CASES)]
        ref = twin.check_pose(q, tool, wafer, own, contact)
        assert_same(ref, native.check_pose(q, tool, wafer, own, contact))
        seen.add(ref.status)
    assert seen == {"ok", "amber", "red"}  # the poses exercise every verdict


VARIANTS = {"straight port": {"prune": False}, "pose by pose": {"by_pose": True}, "pairs": {"memo": False},
            "pairs + memo, 1 thread": {}, "pairs + memo, 3 threads": {"threads": 3}}


@pytest.mark.parametrize("variant", VARIANTS)
def test_paths(pair, variant):
    twin, _ = pair
    native = NativeTwin(twin, **VARIANTS[variant])
    park = list(K.PARK_DEG)
    poses = list(random_poses(12, seed=11))
    for _ in range(2):  # the second time from the memo
        for i in range(0, 12, 2):
            tool, wafer, own, contact = CASES[(i // 2) % len(CASES)]
            path = [park, poses[i], poses[i + 1]]
            ref = twin.check_path(path, tool, wafer, own, contact)
            got = native.check_path(path, tool, wafer, own, contact)
            assert_same(ref, got)
            assert differences(ref, got) == [] and never_less(ref, got)


def test_insertion_order_is_pythons(pair):
    """Violations and pairs come out in the Python checker's order (the dry run shows the first 20)."""
    twin, _ = pair
    native = NativeTwin(twin, threads=3)
    for i, q in enumerate(random_poses(16, seed=21)):
        tool, wafer, own, contact = CASES[i % len(CASES)]
        path = [list(K.PARK_DEG), q]
        ref, got = twin.check_path(path, tool, wafer, own, contact), native.check_path(path, tool, wafer, own, contact)
        assert [key(p) for p in got.violations] == [key(p) for p in ref.violations]
        assert [(key(p), p.status) for p in got.min_by_pair] == [(key(p), p.status) for p in ref.min_by_pair]


def test_moved_lid_and_absent_tool_are_seen(pair):
    twin, native = pair
    path = [list(K.PARK_DEG), list(K.PARK_EXIT_DEG)]
    before = dict(twin.articulation_values), set(twin.absent)
    try:
        for key_ in twin.cfg["articulations"]:
            twin.set_articulation(key_, 1.0)
        twin.sync_tools({})
        assert_same(twin.check_path(path, "fork"), native.check_path(path, "fork"))
    finally:
        for key_ in twin.cfg["articulations"]:
            twin.set_articulation(key_, before[0].get(key_, 0.0))
        twin.absent = before[1]


def test_pose_ok_and_edges(pair):
    twin, native = pair
    poses = list(random_poses(300, seed=2))
    answers = [twin.pose_ok(q, "fork") for q in poses]
    assert [native.pose_ok(q, "fork") for q in poses] == answers
    assert any(answers) and not all(answers)
    good = [q for q, ok in zip(poses, answers) if ok][:6]
    for a, b in itertools.pairwise(good):
        ref = all(twin.pose_ok(q, "fork") for q in sample_path([a, b], "fork")[1:])
        assert native.edge_ok(a, b, "fork") == ref


def test_planner_returns_the_same_path(pair):
    twin, native = pair
    lo, hi = np.degrees(K.Q_LO) + 10, np.degrees(K.Q_HI) - 10
    rng = np.random.default_rng(4)
    good = []
    while len(good) < 6:
        q = [round(float(v), 3) for v in np.clip(np.array(K.PARK_EXIT_DEG) + rng.normal(0, 25, 6), lo, hi)]
        if twin.pose_ok(q, "fork"):
            good.append(q)
    for a, b in zip(good[::2], good[1::2]):
        for seed in (7, 14):
            ref = rrt_connect(twin, a, b, "fork", False, iters=60, step=10.0, seed=seed)
            assert native.rrt_connect(a, b, "fork", False, iters=60, step=10.0, seed=seed) == ref
