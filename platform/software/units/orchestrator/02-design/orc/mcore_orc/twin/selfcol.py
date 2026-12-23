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
import math
import os
from functools import lru_cache
from pathlib import Path

import fcl
import numpy as np

from .. import kinematics as K

DATA = Path(__file__).resolve().parent / "data" / "b601dm_collision.npz"
LINKS = ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]
SELF_RULE_MM = 5.0
# Near pairs: links i and i+2, joined through one joint. They are kept apart on the real arm by the joint limits, not by
# clearance, and their closest approach is structural (link4-link6: certified >= 0.75 mm over the guarded joint box,
# 1.50 mm sampled; calcs/near_pair_certificate.py). Contact only: rule 0, no
# plan margin and no tracking D in plan mode (coordinator 2026-12-22, N2; ADR-0025, SW-ORC design 8.3). Explicit, not
# inferred; the native checker's index rule (b - a == 2 over LINKS) gives the same five pairs.
NEAR_PAIRS = frozenset(frozenset(p) for p in (("base_link", "link2"), ("link1", "link3"), ("link2", "link4"),
                                              ("link3", "link5"), ("link4", "link6")))
NEAR_RULE_MM = 0.0  # links one link apart (i, i+2): contact only, proven by the static certificate (NEAR_CERT)
TOOL_BODIES = ("tool-fork", "tool-none", "tool-docking", "fork-neck", "fork-tines", "wafer")
MOUNTED_ON = {"tool-fork": "link6", "tool-none": "link6", "tool-docking": "link6"}
# The near pairs' static certificate (coordinator 2026-12-23, interval proof decision (a)): each pair's certified
# minimum distance over its guarded joint box, on the full vendor meshes (calcs/near_pair_certificate.py). The interval
# proof does not bisect near pairs; it accepts them on this certificate while the path stays inside the guarded box.
NEAR_CERT = Path(__file__).resolve().parents[1] / "config" / "near_pair_certificate.yaml"


def near_pair_certificate(guard_deg: float) -> dict:
    """The near-pair certificate checked against the current geometry: ``ok`` (bool), ``reason`` and per pair
    (frozenset) the certified minimum [mm]. Not ok when the file is missing, made for another guard, URDF or mesh
    (SHA-256 of the full vendor meshes; absent meshes cannot be verified), or when a pair is not certified > 0."""
    import hashlib

    import yaml
    out = {"ok": False, "reason": "", "pairs": {}}
    if not NEAR_CERT.exists():
        out["reason"] = f"no certificate ({NEAR_CERT.name})"
        return out
    doc = yaml.safe_load(NEAR_CERT.read_text())
    if float(doc.get("guard_deg", -1)) != float(guard_deg):
        out["reason"] = f"certificate guard {doc.get('guard_deg')} deg != rules {guard_deg} deg"
        return out
    if doc.get("urdf_sha16") != hashlib.sha256(repr(K.URDF_JOINTS).encode()).hexdigest()[:16]:
        out["reason"] = "certificate made for another URDF"
        return out
    for ln, sha in (doc.get("mesh_sha256") or {}).items():
        f = FULL_DIR / f"{ln}.STL"
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != sha:
            out["reason"] = f"vendor mesh {ln}.STL missing or not the certified one"
            return out
    for key, row in (doc.get("pairs") or {}).items():
        out["pairs"][frozenset(key.split("|"))] = float(row["certified_min_mm"])
    missing = [sorted(p) for p in NEAR_PAIRS if out["pairs"].get(p, 0.0) <= 0.0]
    if missing:
        out["reason"] = f"near pairs not certified > 0: {missing}"
        return out
    out["ok"] = True
    return out


def _bvh(v, f) -> fcl.BVHModel:
    m = fcl.BVHModel()
    m.beginModel(len(v), len(f))
    m.addSubModel(np.asarray(v, float), np.asarray(f, np.int64))
    m.endModel()
    return m


ABS_ERR = 0.0  # mm: exact fcl distances (python-fcl exposes no error bound)

# L1b (MCORE-266, coordinator 2026-12-22): an exact link distance below REFINE_MM on the decimated mesh (less its
# rigorous Hausdorff bound, calcs/arm_link_hausdorff.py) is re-measured on the full-resolution vendor mesh, the
# nominal part, deviation 0. The full meshes come from the fetched vendor cache (calcs/arm_selfcol_cache.py, pinned
# SHA, not committed) or MCORE_VENDOR_MESHES; without them the decimated mesh and its bound decide (conservative).
REFINE_MM = 30.0
FULL_DIR = Path(os.environ.get("MCORE_VENDOR_MESHES", str(
    Path(__file__).resolve().parents[3] / "calcs" / ".rebot_cache" / "Rebot_Arm_description" / "DM" / "meshes" /
    "collision")))


@lru_cache(maxsize=1)
def full_mesh_arrays() -> dict:
    """Per link the full-resolution vendor collision mesh (vertices mm in the link frame, faces); {} when the cache
    is absent or incomplete (then the decimated mesh and its rigorous bound decide everywhere)."""
    import trimesh
    out = {}
    for ln in LINKS:
        f = FULL_DIR / f"{ln}.STL"
        if not f.exists():
            return {}
        m = trimesh.load(f, force="mesh")
        m.apply_scale(1000.0)
        out[ln] = (np.ascontiguousarray(m.vertices, float), np.ascontiguousarray(m.faces, np.int64))
    return out


@lru_cache(maxsize=1)
def full_links() -> dict:
    """Per link the full-resolution vendor mesh as a BVH (``full_mesh_arrays``); {} when the cache is absent."""
    return {ln: _bvh(v, f) for ln, (v, f) in full_mesh_arrays().items()}


def refine_pair(a: str, oa, da: float, b: str, ob, db: float, d_cons: float) -> float:
    """The self pair's exact distance on the full meshes where either is a link with one (else ``d_cons``)."""
    if d_cons >= REFINE_MM:
        return d_cons
    full = full_links()
    fa, fb = full.get(a), full.get(b)
    if fa is None and fb is None:
        return d_cons
    ca = fcl.CollisionObject(fa, oa.getTransform()) if fa is not None else oa
    cb = fcl.CollisionObject(fb, ob.getTransform()) if fb is not None else ob
    d = float(fcl.distance(ca, cb, fcl.DistanceRequest(), fcl.DistanceResult()))
    return min(d, 0.0) if d <= 0 else d - (0.0 if fa is not None else da) - (0.0 if fb is not None else db)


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


@lru_cache(maxsize=1)
def _link_planes() -> dict[str, np.ndarray]:
    """Half-spaces of each vendor link's convex hull (hull containment, MCORE-266 Step 0b)."""
    from .validator import hull_planes
    return {ln: hull_planes(v[2]) for ln, v in _links().items()}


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
PROVISIONAL: dict[str, dict] = {}   # arm-self-fold-arm-int-r06 and cts-handoff-link4-base removed with layout E
# (ADR-0023, MCORE-38): the CTS-SPN hand-off keeps the 5 mm self rule (6.5 mm on the strict twin)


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

    def _objects(self, q_deg, tool, wafer, precomputed=None):
        if precomputed is not None:
            fr, placed = precomputed
            dz = K.DECK_TOP_Z * 1000.0
            poses = {}
            for name, m in zip(LINKS, fr):
                mm = m.copy()
                mm[:3, 3] *= 1000.0
                mm[2, 3] += dz
                poses[name] = mm
        else:
            fr, placed = self.twin._placed_with_frames(q_deg, tool, wafer)
            dz = K.DECK_TOP_Z * 1000.0
            poses = {}
            for name, m in zip(LINKS, fr):
                mm = m.copy()
                mm[:3, 3] *= 1000.0
                mm[2, 3] += dz
                poses[name] = mm
        objs = {}
        for ln in LINKS:
            bvh, dev, hv, hull, coarse = self.links[ln]
            pm = poses[ln]
            tf = _tf(pm)
            w = hv @ pm[:3, :3].T + pm[:3, 3]
            objs[ln] = (fcl.CollisionObject(bvh, tf), dev, w.min(0), w.max(0),
                        fcl.CollisionObject(hull, tf),
                        (fcl.CollisionObject(coarse[0], tf), coarse[1]) if coarse else None,
                        (_link_planes()[ln], pm, w[:1]))
        for body, m in placed:
            if body.name in TOOL_BODIES:
                tf = _tf(m)
                o = fcl.CollisionObject(body.geom, tf)
                h = fcl.CollisionObject(body.hull_geom, tf) if body.hull_geom is not None else o
                av = body.aabb_verts if body.aabb_verts is not None else body.local_verts
                w = av @ m[:3, :3].T + m[:3, 3]
                objs[body.name] = (o, body.deviation, w.min(0), w.max(0), h, None,
                                   (body.planes if body.hull_geom is not None else None, m, w[:1]))
        return objs

    def check(self, q_deg, tool=None, wafer=False, margin: float = 0.0, first_failure: bool = False,
              report_allowed: bool = False, precomputed=None):
        """Pair results (a, "SELF", b, distance, rule, status); with first_failure, stop at the first failing pair."""
        mkey = margin if isinstance(margin, (int, float)) else ("table", id(margin))
        key = (tuple(round(float(v), 3) for v in q_deg), tool, bool(wafer), mkey, first_failure, report_allowed)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        if len(self._cache) > 50_000:
            self._cache.clear()
        out = self._check(q_deg, tool, wafer, margin, first_failure, report_allowed, precomputed=precomputed)
        self._cache[key] = out
        return out

    def _check(self, q_deg, tool, wafer, margin, first_failure, report_allowed, precomputed=None):
        from .validator import PairResult, inside_hull

        objs = self._objects(q_deg, tool, wafer, precomputed=precomputed)
        req = fcl.DistanceRequest()
        out = []
        for a, b in self.pairs(objs):
            oa, da, alo, ahi, ha, ca, pa = objs[a]
            ob, db, blo, bhi, hb, cb, pb = objs[b]
            near = frozenset((a, b)) in NEAR_PAIRS
            base_rule = NEAR_RULE_MM if near else SELF_RULE_MM
            # margin: a number, or the planner's per-pair table (Twin.self_margin_table); near pairs never get one
            m_ab = 0.0 if near else (float(margin) if isinstance(margin, (int, float))
                                     else float(margin.get(frozenset((a, b)), 0.0)))
            rule = base_rule + m_ab
            gx = max(blo[0] - ahi[0], alo[0] - bhi[0], 0.0)
            gy = max(blo[1] - ahi[1], alo[1] - bhi[1], 0.0)
            gz = max(blo[2] - ahi[2], alo[2] - bhi[2], 0.0)
            gd = math.sqrt(gx * gx + gy * gy + gz * gz)
            # every bound row is reported less both deviations, so it is a lower bound of the exact value
            # (d - da - db - ABS_ERR); the raw box gap / hull distance were up to da + db above it (MCORE-266)
            if gd > rule + da + db + 1.0:
                out.append(PairResult(a, "SELF", b, round(gd - da - db, 2), base_rule, "ok", True))
                continue
            if frozenset((a, b)) in self.allowed and not report_allowed:  # provisional allowance: skipped
                out.append(PairResult(a, "SELF", b, round(gd - da - db, 2), base_rule, "ok", True))
                continue
            hd = float(fcl.distance(ha, hb, req, fcl.DistanceResult()))
            if hd > 0 and (inside_hull(pa[0], pa[1], pb[2]) or inside_hull(pb[0], pb[1], pa[2])):
                hd = 0.0   # one convex hull inside the other: the hull distance is no bound (MCORE-266 0b)
            if hd - ABS_ERR > rule + da + db:
                out.append(PairResult(a, "SELF", b, round(hd - ABS_ERR - da - db, 2), base_rule, "ok", True))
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
            d_cons = refine_pair(a, oa, da, b, ob, db, d_cons)   # L1b: the full vendor mesh where it decides
            status = "red" if d_cons <= 0 else ("amber" if d_cons < rule else "ok")
            if near and d_cons > 0:   # contact only (NEAR_PAIRS)
                status = "ok"
            floor = self.floors.get(frozenset((a, b)))
            if floor is not None and status == "amber" and d_cons >= floor + m_ab:
                status = "ok"  # named provisional floor (simulation only, logged)
            if status != "ok" and frozenset((a, b)) in self.allowed:
                status = "ok"  # named provisional allowance (simulation only, logged in the twin warnings)
            pr = PairResult(a, "SELF", b, round(d_cons, 2), base_rule, status)
            out.append(pr)
            if first_failure and status != "ok":
                return out
        return out

    def ok(self, q_deg, tool=None, wafer=False, margin: float = 0.0, precomputed=None) -> bool:
        return all(p.status == "ok" for p in self.check(q_deg, tool, wafer, margin, first_failure=True,
                                                        precomputed=precomputed))
