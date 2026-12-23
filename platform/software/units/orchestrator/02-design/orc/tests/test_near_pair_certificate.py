"""The near self pairs' static certificate (MCORE-266, coordinator 2026-12-23: interval proof decision (a)).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The interval proof no longer bisects the near pairs (links i and i+2, contact only); it accepts them on a certified
minimum distance over the guarded joint box (``calcs/near_pair_certificate.py`` -> ``config/near_pair_certificate.yaml``).
These tests check that the shipped certificate matches the current geometry and is positive for every near pair, and
that the calc measures the same distance as the twin: the full vendor meshes at the twin's own link poses.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc.twin import selfcol
from mcore_orc.twin.validator import load_config

CALCS = Path(__file__).resolve().parents[2] / "calcs"


def _need_meshes():
    if not selfcol.full_mesh_arrays():
        pytest.skip("full vendor meshes not fetched (calcs/arm_selfcol_cache.py --fetch-only)")


def test_the_shipped_certificate_is_current_and_positive():
    _need_meshes()
    guard = float(load_config()["rules"]["joint_margin_deg"])
    cert = selfcol.near_pair_certificate(guard)
    assert cert["ok"], cert["reason"]
    assert set(cert["pairs"]) == set(selfcol.NEAR_PAIRS)
    assert all(v > 0.0 for v in cert["pairs"].values()), cert["pairs"]


def test_a_stale_certificate_is_refused():
    _need_meshes()
    guard = float(load_config()["rules"]["joint_margin_deg"])
    assert not selfcol.near_pair_certificate(guard + 1.0)["ok"]         # made for another guard


def test_the_calc_measures_the_twin_distance():
    _need_meshes()
    import fcl
    sys.path.insert(0, str(CALCS))
    import near_pair_certificate as N
    full = selfcol.full_links()
    pairs = [N.Pair(a, b, 10.0) for a, b in N._pairs()]
    rng = np.random.default_rng(266)
    for _ in range(20):
        q = [float(v) for v in np.degrees(K.Q_LO + 0.1 + rng.random(6) * (K.Q_HI - K.Q_LO - 0.2))]
        poses = selfcol.link_poses_mm(q)
        for p in pairs:
            oa = fcl.CollisionObject(full[p.a], selfcol._tf(poses[p.a]))
            ob = fcl.CollisionObject(full[p.b], selfcol._tf(poses[p.b]))
            exact = fcl.distance(oa, ob, fcl.DistanceRequest(), fcl.DistanceResult())
            got = p.dist(tuple(np.radians([q[p.j[0]], q[p.j[1]]])))
            assert got == pytest.approx(exact, abs=1e-6), (p.a, p.b, q)


def test_no_guarded_pose_is_below_the_certified_minimum():
    _need_meshes()
    sys.path.insert(0, str(CALCS))
    import near_pair_certificate as N
    cert = selfcol.near_pair_certificate(float(load_config()["rules"]["joint_margin_deg"]))
    rng = np.random.default_rng(9266)
    for a, b in N._pairs():
        p = N.Pair(a, b, 10.0)
        lo = cert["pairs"][frozenset((a, b))]
        for _ in range(200):
            d = p.dist((rng.uniform(*p.box[0]), rng.uniform(*p.box[1])))
            assert d >= lo - 1e-9, (a, b, d, lo)
