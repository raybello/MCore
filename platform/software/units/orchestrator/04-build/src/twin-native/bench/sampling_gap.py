"""Path sampling and containment study of the twin (MCORE-266 Step 0b).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The twin checks a path at samples (`validator.sample_path`: 4 mm of TCP chord and 1 deg per joint) and measures
distances surface to surface. Two ways a real contact could pass:

1. **Containment.** A static part wholly inside a closed moving surface (a link's vendor mesh, the docking-tool or
   tool-none cylinders, the fork mesh, the tine boxes, the wafer prism) has a positive surface distance. Convex check
   hulls are guarded since this step (`validator.inside_hull`); the closed non-convex meshes are not.
2. **Sampling.** Between two samples a body point can move more than the 4 mm TCP chord (points far from the TCP,
   1 deg joint steps) and could pass a small part.

Both need, inside one sample interval, a moving-body point to travel at least the distance measured at the start of
that interval: a body cannot reach or swallow a part it is d_k away from while every one of its points moves less
than d_k (distance is 1-Lipschitz in rigid motion). So by induction from a verified start pose an interval is proven
when, for every pair, L < d_k, where L = the largest arc length of any vertex of the body's convex hull over the
interval (exact for a rigid body: the displacement of a point is affine in the point, so its maximum over the hull
is at a vertex; arc length from 16 sub-steps, x 1.02). Self pairs use the arc of one body's hull vertices
in the other's frame (the relative motion; MCORE-266 Phase 4), else L_a + L_b. Intervals that are not proven are
bisected (each half re-checked by the twin) down to 0.05 mm of arc; a sub-sample under its rule is a real miss.

Part A lists the smallest static parts (connected components of the twin's static meshes, oriented extents) and which
of them fit inside a closed moving piece.

    PYTHONPATH=<native build> python bench/sampling_gap.py --json bench/sampling_gap.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

import mcore_orc.kinematics as K
from mcore_orc import poses as P
from mcore_orc.actions import LID_OPEN
from mcore_orc.cell import TRANSITS, tool_change_phases
from mcore_orc.twin.selfcol import NEAR_PAIRS
from mcore_orc.twin.validator import Twin, sample_path

PARKED = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
LIDS = {"CTS-SPN": "CTS-SPN.lid", "WET-BNC": "WET-BNC.lid", "CUR-HOT": "CUR-HOT.lid"}
SUB = 16
ARC_FACTOR = 1.02
MIN_ARC = 0.05
FAR_MM = 35.0   # a pair the twin does not list is beyond the structure near limit (rule + 25)


# ---------------------------------------------------------------------------------------------- scenes
def scenes():
    """(name, waypoints, tool, wafer, own, contact, locs, lids) for every stored path, per tool-change phase."""
    out = []
    held = dict(PARKED, fork="FLANGE")
    for st in P.handoffs():
        for kind in ("place", "pick"):
            try:
                plan = P.wafer_path(st, kind)
            except Exception:  # noqa: BLE001, S112 - a station without that hand-off
                continue
            if not plan.ok:
                continue
            # as the engine validates the hand-off (actions._plan_handoff): LID_OPEN, and PRS-CHK only with the dock
            # empty (PICK_CHECKS "dock_empty": the scribe tool back in RCK:1)
            lids = {(LIDS.get(k, k)): v for k, v in LID_OPEN.get(st, {}).items()}
            held_st = dict(held, scribe="RCK:1") if st == "PRS-CHK" else held
            prev = None
            for seg in plan.segments:
                q = ([prev] if prev is not None else []) + seg.q
                out.append((f"{plan.name} / {seg.label}", q, "fork", seg.wafer, P.twin_station(st), "seat", held_st,
                            lids))
                prev = seg.q[-1]
    tools = [("RCK:5", "fork"), ("RCK:2", "probe"), ("RCK:3", "dispense"), ("RCK:4", "nozzle"), ("PRS-DCK", "scribe")]
    for where, tool in tools:
        at = "DOCK" if where == "PRS-DCK" else where
        for kind in ("couple", "release"):
            plan = P.tool_path(where, kind)
            if not plan.ok:
                continue
            locs = dict(PARKED) if kind == "couple" else {**PARKED, tool: "FLANGE"}
            if kind == "release":
                locs = {n: ("FLANGE" if n == tool else loc) for n, loc in locs.items()}
            ph = tool_change_phases(plan, None if kind == "couple" else tool, locs)
            prev = None
            for seg, (t, lc) in zip(plan.segments, ph):
                q = ([prev] if prev is not None else []) + seg.q
                out.append((f"{plan.name} / {seg.label}", q, t, False, P.twin_station(where), "tool", lc, {}))
                prev = seg.q[-1]
            assert at
    d = json.loads(TRANSITS.read_text())
    for ctx, legs in d["legs"].items():
        tool, wafer, locs, _excl, own, lids = json.loads(ctx)
        for qa, qb, path in legs:
            out.append((f"transit {tool} wafer={wafer} own={','.join(own)}", [qa, *path, qb], tool, wafer,
                        tuple(own) if own else None, False, dict(locs), dict(lids)))
    return out


# ---------------------------------------------------------------------------------------------- motion bound
def hull_points(twin: Twin, q, tool, wafer, frames: dict | None = None):
    out = {}
    for b, m in twin.placed_moving(q, tool, wafer):
        av = b.aabb_verts if b.aabb_verts is not None else b.local_verts
        out[b.name] = av @ m[:3, :3].T + m[:3, 3]
        if frames is not None:
            frames[b.name] = m
    return out


class Arcs(dict):
    """World arc per moving body (the dict), plus ``rel(a, b)``: the arc of b's hull vertices in a's frame, computed
    on demand from the cached sub-step poses. The surface distance of a self pair changes by at most that relative
    displacement (MCORE-266 Phase 4: link4-link6 sit 0.6 mm apart at a 0 mm rule; L_a + L_b bisected every
    interval)."""

    def __init__(self, world: dict, pts: list, frames: list):
        super().__init__(world)
        self._pts, self._frames, self._rel = pts, frames, {}

    def rel(self, a: str, b: str) -> float | None:
        if a not in self._frames[0] or b not in self._pts[0]:
            return None
        if (a, b) not in self._rel:
            total, prev = 0.0, None
            for pts, fr in zip(self._pts, self._frames):
                m = fr[a]
                cur = (pts[b] - m[:3, 3]) @ m[:3, :3]
                if prev is not None:
                    total += float(np.max(np.linalg.norm(cur - prev, axis=1)))
                prev = cur
            self._rel[(a, b)] = total * ARC_FACTOR
        return self._rel[(a, b)]


def arcs(twin: Twin, qa, qb, tool, wafer) -> Arcs:
    qa, qb = np.asarray(qa, float), np.asarray(qb, float)
    fr: dict = {}
    pts = [hull_points(twin, qa, tool, wafer, fr)]
    frames = [fr]
    L = {k: 0.0 for k in pts[0]}
    for i in range(1, SUB + 1):
        fr = {}
        cur = hull_points(twin, qa + (qb - qa) * i / SUB, tool, wafer, fr)
        for k in L:
            L[k] += float(np.max(np.linalg.norm(cur[k] - pts[-1][k], axis=1)))
        pts.append(cur)
        frames.append(fr)
    return Arcs({k: v * ARC_FACTOR for k, v in L.items()}, pts, frames)


SELF_ALIAS = {"tool-fork": "tool-fork", "tool-none": "tool-none", "tool-docking": "tool-docking"}


def _world(L: dict) -> list[float]:
    return list(L.values())


def pair_L(p, L: dict) -> float:
    if p.b == "SELF":
        a, b = p.a, p.b_part
        bound = L.get(a, 0.0) + L.get(b, max(_world(L)))
        if bound >= p.distance_mm and isinstance(L, Arcs):   # only then the (sharper) relative arc
            rel = [v for v in (L.rel(a, b), L.rel(b, a)) if v is not None]
            if rel:
                return min(bound, *rel)
        return bound
    return L.get(p.a, max(_world(L)))


def pose_pairs(nt, q, tool, wafer, own, contact):
    r = nt.check_pose(q, tool, wafer, own, contact)
    return r, {(p.a, p.b, p.b_part if p.b == "SELF" else ""): p for p in r.min_by_pair}


def interval(nt, twin, qa, qb, tool, wafer, own, contact, pa, depth, stats, name):
    """Prove (qa, qb] clear given the pairs `pa` measured at qa; bisect where L >= d."""
    L = arcs(twin, qa, qb, tool, wafer)
    worst = None
    for k, p in pa.items():
        if p.rule_mm < -1e8:
            continue   # designed contact (seat, a tool in its cradle or dock): touching is allowed
        if p.b == "SELF" and frozenset((p.a, p.b_part)) in NEAR_PAIRS:
            continue   # near pairs: the static certificate over the guarded joint box, not bisection (policy_eval.prove)
        lp = pair_L(p, L)
        if lp >= p.distance_mm and (worst is None or p.distance_mm - lp < worst[0]):
            worst = (p.distance_mm - lp, k, p, lp)
    if depth == 0:
        stats["max_L"] = max(stats["max_L"], max(_world(L)))
        for k, v in L.items():
            kind = "link" if k.startswith("link") else ("wafer" if k == "wafer" else "tool")
            if v > stats["max_L_kind"].get(kind, (0.0,))[0]:
                stats["max_L_kind"][kind] = (v, k, name, [round(x, 3) for x in qa], [round(x, 3) for x in qb])
    if worst is None:
        return
    if depth == 0:
        stats["unproven_intervals"] += 1
        stats["unproven_examples"].append({"path": name, "pair": list(worst[1]), "d_mm": worst[2].distance_mm,
                                           "rule_mm": worst[2].rule_mm, "L_mm": round(worst[3], 3)})
    if max(_world(L)) < MIN_ARC:
        stats["unresolved"].append({"path": name, "q": [round(v, 4) for v in qb], "pair": list(worst[1])})
        return
    qm = list((np.asarray(qa, float) + np.asarray(qb, float)) / 2)
    stats["subsamples"] += 1
    rm, pm = pose_pairs(nt, qm, tool, wafer, own, contact)
    bad = [p for p in rm.violations if p.rule_mm > -1e8 and p.a != "joints"]
    for p in bad:   # under its rule between two passing samples
        rec = {"path": name, "q": [round(v, 4) for v in qm], "pair": [p.a, p.b, p.b_part],
               "d_mm": p.distance_mm, "rule_mm": p.rule_mm, "depth": depth + 1}
        (stats["misses"] if p.distance_mm <= 0 else stats["breaches"]).append(rec)
    if any(p.distance_mm <= 0 for p in bad):
        return
    interval(nt, twin, qa, qm, tool, wafer, own, contact, pa, depth + 1, stats, name)
    interval(nt, twin, qm, qb, tool, wafer, own, contact, pm, depth + 1, stats, name)


# ---------------------------------------------------------------------------------------------- part A
def small_parts(twin: Twin, n: int = 15) -> dict:
    import trimesh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    rows = []
    for sb in twin.static:
        v, f = sb.verts, sb.faces
        _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        ff = inv[f]
        nv = int(inv.max()) + 1
        a = np.concatenate([ff[:, 0], ff[:, 1], ff[:, 2]])
        b = np.concatenate([ff[:, 1], ff[:, 2], ff[:, 0]])
        _, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(nv, nv)), directed=False)
        flab = lab[ff[:, 0]]
        for c in np.unique(flab):
            fi = np.nonzero(flab == c)[0]
            pts = v[np.unique(f[fi])]
            try:
                ext = np.sort(trimesh.points.PointCloud(pts).bounding_box_oriented.primitive.extents)
            except Exception:  # noqa: BLE001 - degenerate (flat) component
                ext = np.sort(pts.max(0) - pts.min(0))
            rows.append({"body": sb.key, "part": sb.part_of_face[fi[0]], "faces": len(fi),
                         "extents_mm": [round(float(x), 2) for x in ext]})
    rows.sort(key=lambda r: r["extents_mm"][2])
    pieces = {"wafer prism (twin, 0.6 thick)": [0.6, 94.6, 100.0],
              "fork-tines box": [3.0, 10.0, 72.0],
              "tool-none / tool-fork cylinder": [60.0, 60.0, K.ATC * 1000.0],
              "tool-docking nose cylinder": [40.0, 40.0, 90.0]}
    for name, ext in pieces.items():
        e = np.sort(ext)
        fits = [r for r in rows if all(np.asarray(r["extents_mm"]) < e)]
        pieces[name] = {"extents_mm": [round(float(x), 2) for x in e], "static_parts_that_fit": len(fits),
                        "examples": [(r["part"] or r["body"], r["extents_mm"]) for r in fits[:5]]}
    distinct = {}
    for r in rows:   # rows are sorted by largest extent: the first of each part is its smallest component
        k = (r["body"], r["part"])
        if k not in distinct:
            distinct[k] = dict(r, count=0)
        distinct[k]["count"] += 1
    by_size = list(distinct.values())
    return {"components": len(rows), "smallest_distinct": by_size[:n],
            "thinnest_distinct": sorted(by_size, key=lambda r: r["extents_mm"][0])[:n], "closed_pieces": pieces}


# ---------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=Path(__file__).with_name("sampling_gap.json"))
    ap.add_argument("--limit", type=int, default=0, help="first N scenes only (smoke)")
    a = ap.parse_args()
    t0 = time.time()
    twin = Twin(checker="native")
    nt = twin.native()
    out = {"plane_item": "MCORE-266", "geometry": json.loads(TRANSITS.read_text())["geometry"],
           "sample_step": "validator.sample_path: 4 mm TCP chord, 1 deg per joint", "part_a": small_parts(twin)}
    stats = {"paths": 0, "intervals": 0, "subsamples": 0, "unproven_intervals": 0, "max_L": 0.0, "max_L_kind": {},
             "unproven_examples": [], "unresolved": [], "misses": [], "breaches": [],
             "paths_failing_at_samples": []}
    sc = scenes()
    if a.limit:
        sc = sc[: a.limit]
    for name, q, tool, wafer, own, contact, locs, lids in sc:
        twin.sync_tools(locs)
        for art in twin.articulation_values:
            twin.set_articulation(art, lids.get(art, 0.0))
        s = sample_path(q, tool)
        stats["paths"] += 1
        r, pa = pose_pairs(nt, s[0], tool, wafer, own, contact)
        red = [p for p in r.violations if p.a != "joints"]
        for qa, qb in zip(s, s[1:]):  # noqa: RUF007
            stats["intervals"] += 1
            interval(nt, twin, qa, qb, tool, wafer, own, contact, pa, 0, stats, name)
            r, pa = pose_pairs(nt, qb, tool, wafer, own, contact)
            red += [p for p in r.violations if p.a != "joints"]
        if red:   # the path itself fails at its samples in this scene (not a between-sample question)
            w = min(red, key=lambda p: p.distance_mm - p.rule_mm)
            stats["paths_failing_at_samples"].append({"path": name, "worst": [w.a, w.b, w.distance_mm, w.rule_mm]})
    stats["max_L"] = round(stats["max_L"], 3)
    stats["max_L_kind"] = {k: {"L_mm": round(v[0], 3), "body": v[1], "path": v[2], "qa": v[3], "qb": v[4]}
                           for k, v in stats["max_L_kind"].items()}
    ex = sorted(stats["unproven_examples"], key=lambda e: e["d_mm"] - e["L_mm"])
    stats["unproven_examples"] = ex[:25]
    out["part_b"] = stats
    out["seconds"] = round(time.time() - t0, 1)
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in stats.items() if k not in ("unproven_examples",)}, indent=1)[:4000])
    print("smallest parts:", [(r["part"][:40], r["count"], r["extents_mm"]) for r in out["part_a"]["smallest_distinct"]])
    print({k: (v["static_parts_that_fit"], v["examples"][:2]) for k, v in out["part_a"]["closed_pieces"].items()})


if __name__ == "__main__":
    main()
