"""Every distance the twin reports is a lower bound of the exact value (MCORE-266, coordinator 2026-12-22).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The check reports cheap bounds where a pair is far from its rule (the box gap, a convex hull, a coarse mesh) and the
exact value near it. A bound must never sit above the exact value, or a later step that reads it (the plan clearance
margin, a path's pruning memo) can pass a pose that is closer than reported. The box-gap rows and the self-check hull
rows were reported raw, without the tessellation deviations the exact value subtracts (link6 to the ARM-INT P01 riser
plate: 38.22 reported, 37.84 exact). Over random poses, every reported row is compared with the exact value:

- link to static: ``Twin.link_value`` (the vendor mesh at the park cradle, else the smaller of point model and vendor);
- tool, fork or wafer to static: the body mesh distance less both deviations, per static part with its own bound (A1);
- self pairs: the full-resolution vendor mesh when the vendor cache is present (L1b), else the decimated mesh less its
  rigorous bound; a tool body less its own deviation.
"""
import fcl
import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc.twin import selfcol
from mcore_orc.twin.validator import Twin, _rot

FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
N_POSES = 300
TOL = 0.011    # results are rounded to 0.01 mm


@pytest.fixture(scope="module")
def tw():
    t = Twin(checker="python")
    t.sync_tools(FORK)
    return t


def _poses(n, seed):
    rng = np.random.default_rng(seed)
    lo, hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
    for i in range(n):
        q = rng.uniform(lo + 6, hi - 6) if i % 3 == 0 else np.clip(np.array(K.PARK_DEG) + rng.normal(0, 35, 6),
                                                                  lo + 6, hi - 6)
        yield [float(v) for v in q], bool(i % 2)


def _exact_static(tw, body, m, sb):
    if body.kind == "link":
        return float(tw.link_value(body, m, sb, _rot(m[:3, :3], m[:3, 3]), 0.0, tw._is_cradle(sb))[0])
    g = body.fine if body.fine is not None else body.geom
    tf = _rot(m[:3, :3], m[:3, 3])
    d = float(fcl.distance(fcl.CollisionObject(g, tf), sb.obj, fcl.DistanceRequest(), fcl.DistanceResult()))
    d -= sb.deviation + body.deviation
    parts = tw._part_bvhs(sb)          # A1: each part with its own tessellation bound (no distance threshold)
    if parts and d > 0:
        st = sb.obj.getTransform()
        d = max(d, min(float(fcl.distance(fcl.CollisionObject(g, tf), fcl.CollisionObject(b, st),
                                          fcl.DistanceRequest(), fcl.DistanceResult())) - dev - body.deviation
                       for b, dev in parts))
    return d


def _exact_self(a, oa, da, b, ob, db):
    """The true self-pair distance: the full-resolution vendor mesh (deviation 0) for a link when the vendor cache is
    present (L1b), else the decimated mesh less its rigorous bound; a tool body less its own deviation."""
    full = selfcol.full_links()
    fa, fb = full.get(a), full.get(b)
    ca = fcl.CollisionObject(fa, oa.getTransform()) if fa is not None else oa
    cb = fcl.CollisionObject(fb, ob.getTransform()) if fb is not None else ob
    d = float(fcl.distance(ca, cb, fcl.DistanceRequest(), fcl.DistanceResult()))
    return d - (0.0 if fa is not None else da) - (0.0 if fb is not None else db)


def test_every_reported_static_and_self_distance_is_a_lower_bound(tw):
    statics = {sb.key: sb for sb in tw.static}
    n_static = n_self = n_bound = 0
    bad = []
    for q, wafer in _poses(N_POSES, 266):
        r = tw.check_pose(q, "fork", wafer)
        placed = {b.name: (b, m) for b, m in tw.placed_moving(q, "fork", wafer)}
        objs = None
        for p in r.min_by_pair:
            if p.status != "ok" or p.distance_mm > 80.0:
                continue
            if p.b == "SELF":
                if objs is None:
                    objs = tw.selfcheck._objects(q, "fork", wafer)
                if p.a not in objs or p.b_part not in objs:
                    continue
                oa, da = objs[p.a][:2]
                ob, db = objs[p.b_part][:2]
                exact = _exact_self(p.a, oa, da, p.b_part, ob, db)
                n_self += 1
            elif p.b in statics and p.a in placed:
                body, m = placed[p.a]
                exact = _exact_static(tw, body, m, statics[p.b])
                n_static += 1
            else:
                continue
            n_bound += bool(p.bound)
            if p.distance_mm > exact + TOL:
                bad.append((q, wafer, p.a, p.b, p.b_part, p.distance_mm, round(exact, 3), p.bound))
    assert not bad, bad[:10]
    assert n_static > 500 and n_self > 200 and n_bound > 100, (n_static, n_self, n_bound)
