"""Arm self-collision (SW-ORC-R37; owner direction 2026-12-15).

Geometry: the reBot B601-DM vendor collision meshes (`data/b601dm_collision.npz`, made by
`calcs/arm_selfcol_cache.py` from Seeed-Projects/reBot-DevArm @ 99255f66, CERN-OHL-W-2.0), in their URDF link frames,
posed by `kinematics.fk_frames` exactly as the twin's link bodies; plus the twin's own tool bodies (changer, fork
neck, tines, wafer prism).

Pairs: every non-adjacent link pair (base_link..link6; adjacent links share a joint and touch by design; links one
link apart, e.g. link4-link6 across the short link5, have a structural closest approach and get a contact-only rule,
as a MoveIt self-collision matrix would treat them), and the
changer, fork neck, tines and wafer against every link except the one they are mounted on (the changer and link6).
Distance = python-fcl mesh-mesh distance minus the decimation deviation of both bodies (conservative). Rule: contact
(≤ 0 mm) is **red**, below **SELF_RULE_MM = 5 mm** is **amber**; either refuses the pose or path in every mode.
5 mm: the vendor states no self-clearance; 5 mm covers the decimation and print tolerance of the B601-DM printed
covers (±0.5 mm class), the cable bundle on link2-link4 (Ø4-5 mm, ARM-INT cable plan) and the 2 mm servo backlash
at the 270 mm reach (DM4310 ≤ 0.3°), the same order as the ICD-03 3 mm fork-to-station rule.
"""
from __future__ import annotations

import itertools
from functools import lru_cache
from pathlib import Path

import fcl
import numpy as np

from .. import kinematics as K

DATA = Path(__file__).resolve().parent / "data" / "b601dm_collision.npz"
LINKS = ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]
SELF_RULE_MM = 5.0
NEAR_RULE_MM = 0.0  # links one link apart (i, i+2): their closest approach is structural (link4-link6 1.6 mm at J5 = 0)
TOOL_BODIES = ("tool-fork", "tool-none", "tool-docking", "fork-neck", "fork-tines", "wafer")
MOUNTED_ON = {"tool-fork": "link6", "tool-none": "link6", "tool-docking": "link6"}


def _bvh(v, f) -> fcl.BVHModel:
    m = fcl.BVHModel()
    m.beginModel(len(v), len(f))
    m.addSubModel(np.asarray(v, float), np.asarray(f, np.int64))
    m.endModel()
    return m


ABS_ERR = 0.0  # mm: exact fcl distances (python-fcl exposes no error bound)


@lru_cache(maxsize=1)
def _links():
    """Per link: exact BVH, deviation, vertices, and the convex hull BVH (a hull distance never exceeds the mesh
    distance, so a hull pair clear of the rule is clear; only close pairs need the exact query)."""
    import trimesh

    z = np.load(DATA, allow_pickle=False)
    out = {}
    for ln in LINKS:
        v = z[f"{ln}::v"].astype(float)
        h = trimesh.convex.convex_hull(v)
        hv = np.asarray(h.vertices)
        coarse = (_bvh(z[f"{ln}::cv"].astype(float), z[f"{ln}::cf"]), float(z[f"{ln}::cdev"])) \
            if f"{ln}::cv" in z.files else None
        out[ln] = (_bvh(v, z[f"{ln}::f"]), float(z[f"{ln}::dev"]), hv, _bvh(hv, np.asarray(h.faces)), coarse)
    return out


def link_poses_mm(q_deg) -> dict[str, np.ndarray]:
    fr = K.fk_frames(K.rad(q_deg))
    off = np.eye(4)
    off[2, 3] = K.DECK_TOP_Z
    out = {}
    for name, m in zip(LINKS, fr):
        mm = off @ m
        mm[:3, 3] *= 1000.0
        out[name] = mm
    return out


def _tf(m: np.ndarray) -> fcl.Transform:
    return fcl.Transform(np.ascontiguousarray(m[:3, :3], float), np.ascontiguousarray(m[:3, 3], float))


# Named provisional allowances, applied only when the engine starts with twin_exclusions=[name] (simulation), as the
# twin.yaml provisional_exclusions; the real cell refuses. Kept here (not in twin.yaml) so the stored transit legs
# keep their geometry hash; each stored leg is re-checked on use anyway.
PROVISIONAL = {
    "arm-self-fold-arm-int-r06": {
        "families": [["base_link", "link1", "link2"],
                     ["link5", "link6", "tool-fork", "tool-none", "tool-docking", "fork-neck", "fork-tines", "wafer"]],
        "reason": "the ARM-INT park [0, -75, -10, 70, 0, 0] deg (ARM-INT-R06) and the stored transits through it fold "
                  "the wrist into the upper arm and hang the changer / fork neck into the arm's own base on the vendor "
                  "B601-DM meshes (park: link2-link6, link1-link6, base_link-link6, link2-link5, link1-link5, "
                  "base_link/link1 vs the changer and neck). Until ARM-INT re-teaches park and the transits are "
                  "re-planned, the simulation accepts this fold family only (base_link, link1, link2 against link5, "
                  "link6 and the tool bodies); every other self pair is checked (SW-ORC-R37, owner direction "
                  "2026-12-15; SW-UI calcs/park_search.out.md)",
    },
    "cts-handoff-link4-base": {
        "floors": {("base_link", "link4"): 0.5},
        "reason": "the CTS-SPN hand-off paths (place and pick, CTS-SPN design 3 / ARM-INT teach) bring link4 to "
                  "1.0 mm (conservative; about 2.5 mm on the exact vendor meshes) from the arm's own base_link, under "
                  "the 5 mm self rule (SW-ORC-R37). Until ARM-INT / CTS-SPN re-teach the hand-off, the simulation "
                  "accepts this pair down to 0.5 mm; contact stays red (SW-ORC finding F9)",
    },
}


class SelfCheck:
    def __init__(self, twin, exclusions: list[str] | tuple[str, ...] = ()):
        self.twin = twin
        self.links = _links()
        self.allowed: set[frozenset] = set()
        self.floors: dict[frozenset, float] = {}
        self._cache: dict = {}
        for n in exclusions:
            ex = PROVISIONAL[n]
            if "families" in ex:
                fa, fb = ex["families"]
                self.allowed |= {frozenset((x, y)) for x in fa for y in fb}
            for pair, floor in ex.get("floors", {}).items():
                self.floors[frozenset(pair)] = float(floor)

    def pairs(self, bodies: dict[str, tuple]) -> list[tuple[str, str]]:
        out = [(a, b) for a, b in itertools.combinations(LINKS, 2) if LINKS.index(b) - LINKS.index(a) > 1]
        for t in TOOL_BODIES:
            if t in bodies:
                out += [(ln, t) for ln in LINKS if MOUNTED_ON.get(t) != ln]
        return out

    def _objects(self, q_deg, tool, wafer):
        poses = link_poses_mm(q_deg)
        objs = {}
        for ln in LINKS:
            bvh, dev, hv, hull, coarse = self.links[ln]
            tf = _tf(poses[ln])
            objs[ln] = (fcl.CollisionObject(bvh, tf), dev, hv @ poses[ln][:3, :3].T + poses[ln][:3, 3],
                        fcl.CollisionObject(hull, tf),
                        (fcl.CollisionObject(coarse[0], tf), coarse[1]) if coarse else None)
        for body, m in self.twin.placed_moving(q_deg, tool, wafer):
            if body.name in TOOL_BODIES:
                o = fcl.CollisionObject(body.geom, _tf(m))
                objs[body.name] = (o, body.deviation, body.local_verts @ m[:3, :3].T + m[:3, 3], o, None)
        return objs

    def check(self, q_deg, tool=None, wafer=False, margin: float = 0.0, first_failure: bool = False,
              report_allowed: bool = False):
        """Pair results (a, "SELF", b, distance, rule, status); with first_failure, stop at the first failing pair."""
        key = (tuple(round(float(v), 3) for v in q_deg), tool, bool(wafer), margin, first_failure, report_allowed)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        if len(self._cache) > 50_000:
            self._cache.clear()
        out = self._check(q_deg, tool, wafer, margin, first_failure, report_allowed)
        self._cache[key] = out
        return out

    def _check(self, q_deg, tool, wafer, margin, first_failure, report_allowed):
        from .validator import PairResult

        objs = self._objects(q_deg, tool, wafer)
        req = fcl.DistanceRequest()
        out = []
        for a, b in self.pairs(objs):
            oa, da, wa, ha, ca = objs[a]
            ob, db, wb, hb, cb = objs[b]
            near = a in LINKS and b in LINKS and LINKS.index(b) - LINKS.index(a) == 2
            base_rule = NEAR_RULE_MM if near else SELF_RULE_MM
            rule = base_rule + margin
            gap = np.maximum(np.maximum(wb.min(0) - wa.max(0), wa.min(0) - wb.max(0)), 0.0)
            gd = float(np.linalg.norm(gap))
            if gd > rule + da + db + 1.0:
                out.append(PairResult(a, "SELF", b, round(gd, 2), base_rule, "ok", True))
                continue
            if frozenset((a, b)) in self.allowed and not report_allowed:  # provisional allowance: skipped
                out.append(PairResult(a, "SELF", b, round(gd, 2), base_rule, "ok", True))
                continue
            hd = float(fcl.distance(ha, hb, req, fcl.DistanceResult()))
            if hd - ABS_ERR > rule + da + db:
                out.append(PairResult(a, "SELF", b, round(hd - ABS_ERR, 2), base_rule, "ok", True))
                continue
            if ca or cb:  # coarse screening: clear on the coarse meshes minus their deviations -> clear
                co_a, cd_a = ca if ca else (oa, da)
                co_b, cd_b = cb if cb else (ob, db)
                cd = float(fcl.distance(co_a, co_b, req, fcl.DistanceResult()))
                if cd - cd_a - cd_b > rule:
                    out.append(PairResult(a, "SELF", b, round(cd - cd_a - cd_b, 2), base_rule, "ok", True))
                    continue
            d = float(fcl.distance(oa, ob, req, fcl.DistanceResult()))
            d_cons = min(d, 0.0) if d <= 0 else d - da - db - ABS_ERR
            status = "red" if d_cons <= 0 else ("amber" if d_cons < rule else "ok")
            if near and margin == 0.0 and d_cons > 0:
                status = "ok"
            floor = self.floors.get(frozenset((a, b)))
            if floor is not None and status == "amber" and d_cons >= floor + margin:
                status = "ok"  # named provisional floor (simulation only, logged)
            if status != "ok" and frozenset((a, b)) in self.allowed:
                status = "ok"  # named provisional allowance (simulation only, logged in the twin warnings)
            pr = PairResult(a, "SELF", b, round(d_cons, 2), base_rule, status)
            out.append(pr)
            if first_failure and status != "ok":
                return out
        return out

    def ok(self, q_deg, tool=None, wafer=False, margin: float = 0.0) -> bool:
        return all(p.status == "ok" for p in self.check(q_deg, tool, wafer, margin, first_failure=True))
