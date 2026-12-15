"""Motion validation on the cell twin (SW-ORC-R27, R28, R29).

Engine: python-fcl (FCL 0.7, BVH of OBB-RSS over triangles, GJK/EPA on primitive pairs): exact minimum distance between
the tessellated meshes. Conservative: each reported distance subtracts the tessellation deviation of both bodies (the
true B-rep surface lies within it), and the moving bodies are built outside the geometry they stand for (convex hulls
of the ARM-INT link point clouds grown by the voxel radius; circumscribed spheres; the wafer as a circumscribed prism).
Why fcl over OCP BRepExtrema (exact but ~0.1-1 s per pair) and trimesh (point-to-mesh only, no mesh-mesh distance):
design.md §8 and calcs/twin_benchmark.out.md.

Static bodies: one BVH per (unit, articulation) with a triangle -> part-name map. An AABB pre-filter skips pairs whose
box gap already exceeds the rule + 25 mm (the reported value is then the box gap, a lower bound, marked `bound`).
"""
from __future__ import annotations

import fnmatch
import itertools
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

import fcl
import numpy as np
import yaml

from .. import kinematics as K
from .geometry import CellGeometry, load_cell

CONFIG = Path(__file__).resolve().parents[1] / "config" / "twin.yaml"


def load_config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def _bvh(v: np.ndarray, f: np.ndarray) -> fcl.BVHModel:
    m = fcl.BVHModel()
    m.beginModel(len(v), len(f))
    m.addSubModel(np.ascontiguousarray(v, float), np.ascontiguousarray(f, np.int64))
    m.endModel()
    return m


@dataclass
class StaticBody:
    key: str               # "<unit>" or "<unit>|<articulation>"
    unit: str
    station: str
    verts: np.ndarray      # bench mm, at value 0
    faces: np.ndarray
    part_of_face: list[str]
    deviation: float
    obj: fcl.CollisionObject
    lo: np.ndarray
    hi: np.ndarray
    seat_faces: np.ndarray  # bool per face: designed contact for the wafer/paddle at its own seat
    articulation: str | None = None


@dataclass
class MovingBody:
    name: str
    kind: str              # link | tool | wafer
    geom: fcl.CollisionGeometry
    local_verts: np.ndarray  # mm, body frame, for the AABB
    deviation: float
    fine: fcl.CollisionGeometry | None = None  # ARM-INT point model (spheres of r_vox), checked when the hull fails
    local_faces: np.ndarray | None = None  # triangles of local_verts, for the app's 3D view (GET /twin/arm)


@dataclass
class PairResult:
    a: str
    b: str
    b_part: str
    distance_mm: float
    rule_mm: float
    status: str            # ok | amber | red
    bound: bool = False

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class CheckResult:
    ok: bool
    status: str
    min_by_pair: list[PairResult] = field(default_factory=list)
    violations: list[PairResult] = field(default_factory=list)
    joint_margin_deg: float = 180.0
    messages: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"ok": self.ok, "status": self.status, "joint_margin_deg": round(self.joint_margin_deg, 2),
                "violations": [v.as_dict() for v in self.violations], "messages": self.messages,
                "pairs": [p.as_dict() for p in self.min_by_pair]}


def _hull(points: np.ndarray):
    import trimesh

    h = trimesh.convex.convex_hull(points)
    return np.asarray(h.vertices, float), np.asarray(h.faces, np.int64)


def wafer_prism(n: int = 64, flat_y: float = 47.29, t: float = 0.6) -> tuple[np.ndarray, np.ndarray]:
    """Ø100 wafer (circumscribed n-gon) with the SEMI flat 47.29 mm from the centre toward +Y in Fp (ICD-03 3.1),
    from the pad-top plane up by t mm. Convex, so a fan triangulates each face."""
    rr = 50.0 / math.cos(math.pi / n)
    ring = [(rr * math.cos(a), rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    poly: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if y0 <= flat_y:
            poly.append((x0, y0))
        if (y0 - flat_y) * (y1 - flat_y) < 0:
            s = (flat_y - y0) / (y1 - y0)
            poly.append((x0 + s * (x1 - x0), flat_y))
    k = len(poly)
    v = np.array([(x, y, 0.0) for x, y in poly] + [(x, y, t) for x, y in poly])
    f = [(0, i + 1, i) for i in range(1, k - 1)] + [(k, k + i, k + i + 1) for i in range(1, k - 1)]
    for i in range(k):
        j = (i + 1) % k
        f += [(i, j, k + j), (i, k + j, k + i)]
    return v, np.array(f, np.int64)


def _spheres(P: np.ndarray) -> fcl.BVHModel:
    """Union of circumscribed icospheres (80 faces; inradius 0.93 R) at the ARM-INT link points, radius r_vox
    (at least 1 mm): the same point model ARM-INT and the station path checks used."""
    import trimesh

    ico = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
    iv, ifc = np.asarray(ico.vertices), np.asarray(ico.faces)
    vs, fs = [], []
    for k, (x, y, z, r) in enumerate(P):
        rr = max(r * 1000.0, 1.0) / 0.93
        vs.append(iv * rr + np.array([x, y, z]) * 1000.0)
        fs.append(ifc + k * len(iv))
    return _bvh(np.vstack(vs), np.vstack(fs))


def _rot(R: np.ndarray, t: np.ndarray) -> fcl.Transform:
    return fcl.Transform(np.ascontiguousarray(R, float), np.ascontiguousarray(t, float))


class Twin:
    def __init__(self, geo: CellGeometry | None = None, config: dict | None = None,
                 exclusions: tuple[str, ...] = ()):
        self.cfg = config or load_config()
        self.geo = geo or load_cell()
        self.exclusions = []
        self.self_exclusions: list[str] = []  # provisional self-collision allowances (kept out of transit contexts)
        extra_rules = []
        from .selfcol import PROVISIONAL as SELF_PROVISIONAL
        for name in exclusions:
            if name in SELF_PROVISIONAL:
                self.self_exclusions.append(name)
                self.geo.warnings.append(f"twin exclusion '{name}': {SELF_PROVISIONAL[name]['reason']}")
                continue
            ex = self.cfg["provisional_exclusions"][name]
            self.exclusions.append(name)
            self.geo.warnings.append(f"twin exclusion '{name}': {ex['reason']}")
            if "pair_rule" in ex:
                extra_rules.append(ex["pair_rule"])
                continue
            self.geo.parts = [p for p in self.geo.parts if not (p.unit == ex["unit"] and
                              any(fnmatch.fnmatch(p.name, x) for x in ex["parts"]))]
        self._extra_rules = extra_rules
        self.rules = self.cfg["rules"]
        self.articulation_values: dict[str, float] = {k: 0.0 for k in self.cfg.get("articulations", {})}
        self.absent: set[str] = set()  # units not in the scene now (a parked tool that is on the flange)
        self.pair_rules = {(p["body"], p["unit"]): p["rule"] for p in self.cfg.get("pair_rules", []) + self._extra_rules}
        self.static: list[StaticBody] = []
        self._build_static()
        self._build_moving()
        from .selfcol import SelfCheck
        self.selfcheck = SelfCheck(self, self.self_exclusions)

    # ------------------------------------------------------------------ static scene
    def _station(self, unit: str) -> str:
        return self.cfg["stations"].get(unit, unit)

    def _build_static(self) -> None:
        ignore = set(self.cfg.get("ignore", []))
        arts = self.cfg.get("articulations", {})
        groups: dict[str, list] = {}
        for p in self.geo.parts:
            if p.unit in ignore:
                continue
            key = p.unit
            for ak, a in arts.items():
                if a["unit"] == p.unit and any(fnmatch.fnmatch(p.name, x) for x in a["parts"]):
                    key = f"{p.unit}|{ak}"
                    break
            groups.setdefault(key, []).append(p)
        for key, parts in groups.items():
            vs, fs, names, seat, off = [], [], [], [], 0
            unit = parts[0].unit
            seat_pats = self.cfg.get("seat_parts", {}).get(self._station(unit), []) + \
                self.cfg.get("seat_parts", {}).get(unit, [])
            for p in parts:
                vs.append(p.verts)
                fs.append(p.faces + off)
                off += len(p.verts)
                names += [p.name] * len(p.faces)
                seat += [any(fnmatch.fnmatch(p.name, x) for x in seat_pats)] * len(p.faces)
            v, f = np.vstack(vs), np.vstack(fs)
            obj = fcl.CollisionObject(_bvh(v, f), fcl.Transform())
            self.static.append(StaticBody(key, unit, self._station(unit), v, f, names,
                                          max(p.deviation for p in parts), obj, v.min(0), v.max(0),
                                          np.array(seat, bool), key.split("|")[1] if "|" in key else None))

    def articulation_matrix(self, key: str, value: float, body: StaticBody) -> np.ndarray:
        a = self.cfg["articulations"][key]
        m = np.eye(4)
        if "translate" in a:
            m[:3, 3] = np.asarray(a["translate"], float) * value
        if "rotate_y_deg" in a:
            ang = math.radians(a["rotate_y_deg"] * value)
            c, s = math.cos(ang), math.sin(ang)
            piv = np.array([body.verts[:, 0].min(), 0.0, float(a.get("hinge_z", body.verts[:, 2].max()))])
            R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            m[:3, :3] = R
            m[:3, 3] = piv - R @ piv
        return m

    def band_box(self) -> tuple[np.ndarray, np.ndarray]:
        """The WET shutter band grown by the clearance (config `shutter_band`), bench mm."""
        b = self.cfg["shutter_band"]
        c = b["clearance"]
        body = next(sb for sb in self.static if sb.articulation == "WET-EXH.shutter")
        lo = np.array([b["x"][0] - c, body.verts[:, 1].min() - c, body.verts[:, 2].min() - c])
        hi = np.array([b["x"][1] + c, body.verts[:, 1].max() + c, body.verts[:, 2].max() + c])
        return lo, hi

    def in_band(self, q_deg, tool: str | None, wafer: bool) -> bool:
        """True if any part of the arm, tool or wafer lies within the shutter band (+ clearance)."""
        lo, hi = self.band_box()
        for body, m in self.placed_moving(q_deg, tool, wafer):
            w = body.local_verts @ m[:3, :3].T + m[:3, 3]
            if np.any(np.all((w >= lo) & (w <= hi), axis=1)):
                return True
        return False

    def sync_tools(self, tool_locations: dict[str, str]) -> None:
        """Show each parked tool's CAD only where the cell model has it (fork on the flange -> no ARM-WEE in the
        rack; dock EMPTY -> no PRS-T1S)."""
        self.absent = {tu["unit"] for name, tu in self.cfg.get("tool_units", {}).items()
                       if tool_locations.get(name) != tu["at"]}

    def set_articulation(self, key: str, value: float) -> None:
        """0 = closed (as exported), 1 = open. Lids follow the live lid read-back (SW-ORC-R30)."""
        self.articulation_values[key] = float(value)
        for b in self.static:
            if b.articulation == key:
                m = self.articulation_matrix(key, value, b)
                b.obj.setTransform(_rot(m[:3, :3], m[:3, 3]))
                w = b.verts @ m[:3, :3].T + m[:3, 3]
                b.lo, b.hi = w.min(0), w.max(0)

    # ------------------------------------------------------------------ moving bodies
    def _build_moving(self) -> None:
        pts = K.link_points()
        self.links: list[MovingBody] = []
        for i in range(1, 7):
            P = pts[K.LINK_NAMES[i]]
            grow = float(P[:, 3].max()) * 1000.0
            v, f = _hull(P[:, :3] * 1000.0)
            c = v.mean(0)
            d = v - c
            n = np.linalg.norm(d, axis=1, keepdims=True)
            v = v + d / np.maximum(n, 1e-9) * grow  # grow outward by the voxel radius (conservative)
            self.links.append(MovingBody(K.LINK_NAMES[i], "link", _bvh(v, f), v, 0.0, _spheres(P), f))
        self.tools: dict[str, MovingBody] = {}
        import trimesh
        _a, Rft = K.wedge_frame()

        def cyl(r, z0, z1, R=None):
            c = trimesh.creation.cylinder(radius=r / math.cos(math.pi / 24), height=z1 - z0, sections=24)
            c.apply_translation([0, 0, (z0 + z1) / 2])
            if R is not None:
                m4 = np.eye(4)
                m4[:3, :3] = R
                c.apply_transform(m4)
            return c

        atc = K.ATC * 1000.0
        fork = K.tool_model("fork")
        parts = {"fork": [cyl(30.0, 0.0, atc)], "none": [cyl(30.0, 0.0, atc, Rft)],
                 "docking": [cyl(30.0, 0.0, atc, Rft), cyl(20.0, atc, atc + 90.0, Rft)]}
        neck = []
        for p, rr in zip(fork.pts[24:] * 1000.0, np.asarray(fork.rad)[24:]):  # neck and root (ARM-INT points)
            sph = trimesh.creation.icosphere(subdivisions=1, radius=rr * 1000.0 / 0.9)
            sph.apply_translation(p)
            neck.append(sph)
        nm = trimesh.util.concatenate(neck)
        self.neck = MovingBody("fork-neck", "tool", _bvh(np.asarray(nm.vertices), np.asarray(nm.faces)),
                               np.asarray(nm.vertices), 0.0, None, np.asarray(nm.faces))
        for name, meshes in parts.items():
            msh = trimesh.util.concatenate(meshes)
            self.tools[name] = MovingBody(f"tool-{name}", "tool", _bvh(np.asarray(msh.vertices),
                                          np.asarray(msh.faces)), np.asarray(msh.vertices), 0.0, None,
                                          np.asarray(msh.faces))
        tines = [trimesh.creation.box(bounds=[[-53, -44, -3.0], [-43, 28, 0.0]]),
                 trimesh.creation.box(bounds=[[43, -44, -3.0], [53, 28, 0.0]])]  # ICD-03 3.2 tines in Fp
        tm_ = trimesh.util.concatenate(tines)
        self.tines = MovingBody("fork-tines", "tool", _bvh(np.asarray(tm_.vertices), np.asarray(tm_.faces)),
                                np.asarray(tm_.vertices), 0.0, None, np.asarray(tm_.faces))
        v, f = wafer_prism()
        self.wafer = MovingBody("wafer", "wafer", _bvh(v, f), v, 0.0, None, f)

    def placed_moving(self, q_deg, tool: str | None, wafer: bool) -> list[tuple[MovingBody, np.ndarray]]:
        """Moving bodies with their 4x4 bench-frame transforms for joint angles q (degrees)."""
        q = K.rad(q_deg)
        fr = K.fk_frames(q)
        off = np.eye(4)
        off[2, 3] = K.DECK_TOP_Z
        out = []
        for i, body in enumerate(self.links, start=1):
            m = off @ fr[i]
            m[:3, 3] *= 1000.0
            out.append((body, m))
        fl = off @ K.flange(q)
        fl[:3, 3] *= 1000.0
        tname = "fork" if tool == "fork" else ("none" if tool in (None, "none") else "docking")
        out.append((self.tools[tname], fl))
        if tool == "fork":
            out.append((self.neck, fl))
            tcp, R = K.tcp(q, K.tool_model("fork"))
            zf = R[:, 2]
            heading = math.atan2(zf[1], zf[0]) - K.FORK_CRANK
            yp = np.array([math.cos(heading), math.sin(heading), 0.0])
            zp = np.array([0, 0, 1.0])
            Rp = np.column_stack([np.cross(yp, zp), yp, zp])
            mp = np.eye(4)
            mp[:3, :3] = Rp
            mp[:3, 3] = K.to_bench(tcp)
            out.append((self.tines, mp))
            if wafer:
                out.append((self.wafer, mp))
        return out

    # ------------------------------------------------------------------ checks
    PLAN_MARGIN = 0.5  # mm added to every rule in the planner's test, so planned paths pass the full check

    def pose_ok(self, q_deg, tool: str | None = None, wafer: bool = False, own_station=None) -> bool:
        """Fast yes/no for the planner: every pair rule + PLAN_MARGIN met (early exit on the first failure)."""
        if K.joint_margin_deg(K.rad(q_deg)) < self.rules["joint_margin_deg"]:
            return False
        if not self.selfcheck.ok(q_deg, tool, wafer, margin=self.PLAN_MARGIN):  # arm self-collision (R37)
            return False
        r = self.rules
        req = fcl.DistanceRequest()
        wl = self.cfg["walls"]
        for body, m in self.placed_moving(q_deg, tool, wafer):
            w = body.local_verts @ m[:3, :3].T + m[:3, 3]
            blo, bhi = w.min(0), w.max(0)
            if min(blo[0] - wl["x"][0], wl["x"][1] - bhi[0], blo[1] - wl["y"][0], wl["y"][1] - bhi[1],
                   wl["roof_z"] - bhi[2]) < r["arm_walls"] + self.PLAN_MARGIN:
                return False
            if body.kind == "link" and body.name != "link1" and \
                    float(w[:, 2].min() - wl["deck_z"]) < r["arm_deck"] + self.PLAN_MARGIN:
                return False
            obj = None
            for sb in self.static:
                if sb.unit in self.absent:
                    continue
                own = sb.station in _owns(own_station)
                if body.kind == "link":
                    rule = r["arm_own_station"] if own else r["arm_other_station"]
                elif own:
                    art = self.cfg["articulations"].get(sb.articulation or "", {})
                    lid = art.get("overhead") and self.articulation_values.get(sb.articulation, 0) > 0.5
                    rule = r["tool_raised_lid"] if lid else r["tool_own_station"]
                else:
                    rule = r["tool_other_station"]
                rule = self.pair_rules.get((body.name, sb.key), self.pair_rules.get((body.name, sb.unit), rule))
                rule += self.PLAN_MARGIN
                gap = np.maximum(np.maximum(sb.lo - bhi, blo - sb.hi), 0.0)
                if float(np.linalg.norm(gap)) > rule + 1.0:
                    continue
                if obj is None:
                    obj = fcl.CollisionObject(body.geom, _rot(m[:3, :3], m[:3, 3]))
                d = fcl.distance(obj, sb.obj, req, fcl.DistanceResult())
                if d - sb.deviation < rule and body.fine is not None:
                    d = fcl.distance(fcl.CollisionObject(body.fine, _rot(m[:3, :3], m[:3, 3])), sb.obj, req,
                                     fcl.DistanceResult())
                if d - sb.deviation < rule:
                    return False
        return True

    def check_pose(self, q_deg, tool: str | None = None, wafer: bool = False, own_station: str | None = None,
                   contact_ok: bool = False) -> CheckResult:
        """All pair rules at one pose. `own_station` = the station this move serves (its 10 mm / 3 mm rules);
        `contact_ok` = designed contact at the seat (wafer/paddle with the seat parts, tool with the cradle)."""
        r = self.rules
        res = CheckResult(True, "ok", joint_margin_deg=K.joint_margin_deg(K.rad(q_deg)))
        mins: dict[tuple[str, str], PairResult] = {}
        req = fcl.DistanceRequest(enable_nearest_points=False)
        for body, m in self.placed_moving(q_deg, tool, wafer):
            w = body.local_verts @ m[:3, :3].T + m[:3, 3]
            blo, bhi = w.min(0), w.max(0)
            obj = fcl.CollisionObject(body.geom, _rot(m[:3, :3], m[:3, 3]))
            for sb in self.static:
                if sb.unit in self.absent:
                    continue
                own = sb.station in _owns(own_station)
                if body.kind == "link":
                    rule = r["arm_own_station"] if own else r["arm_other_station"]
                elif own:
                    art = self.cfg["articulations"].get(sb.articulation or "", {})
                    lid = art.get("overhead") and self.articulation_values.get(sb.articulation, 0) > 0.5
                    rule = r["tool_raised_lid"] if lid else r["tool_own_station"]
                else:
                    rule = r["tool_other_station"]
                rule = self.pair_rules.get((body.name, sb.key), self.pair_rules.get((body.name, sb.unit), rule))
                gap = np.maximum(np.maximum(sb.lo - bhi, blo - sb.hi), 0.0)
                gap_d = float(np.linalg.norm(gap))
                key = (body.name, sb.key)
                if gap_d > rule + 25.0:
                    pr = PairResult(body.name, sb.key, "", round(gap_d, 2), rule, "ok", True)
                else:
                    dres = fcl.DistanceResult()
                    d = fcl.distance(obj, sb.obj, req, dres)
                    if body.fine is not None and d - sb.deviation < rule:  # refine with the point model
                        dres = fcl.DistanceResult()
                        d = fcl.distance(fcl.CollisionObject(body.fine, _rot(m[:3, :3], m[:3, 3])), sb.obj, req, dres)
                    part = sb.part_of_face[dres.b2] if 0 <= dres.b2 < len(sb.part_of_face) else ""
                    seat = 0 <= dres.b2 < len(sb.seat_faces) and bool(sb.seat_faces[dres.b2])
                    d_cons = d - sb.deviation - body.deviation
                    if d <= 0:
                        cres = fcl.CollisionResult()
                        fcl.collide(fcl.CollisionObject(body.fine, obj.getTransform()) if body.fine is not None
                                    else obj, sb.obj, fcl.CollisionRequest(num_max_contacts=1, enable_contact=True), cres)
                        if cres.contacts:
                            c = cres.contacts[0]
                            part = sb.part_of_face[c.b2] if 0 <= c.b2 < len(sb.part_of_face) else part
                            seat = 0 <= c.b2 < len(sb.seat_faces) and bool(sb.seat_faces[c.b2])
                        d_cons = min(d_cons, 0.0)
                    if own and contact_ok and body.kind != "link" and (
                            (seat and body.name in ("wafer", "fork-tines", "fork-neck")) or
                            (contact_ok == "tool" and body.name.startswith("tool-") and body.name != "tool-fork")):
                        rule = -math.inf  # designed fit: wafer/paddle on its seat parts, a tool in its cradle or dock
                    status = "red" if d_cons <= 0 and rule > -1e8 else (
                        "amber" if d_cons < rule else "ok")
                    pr = PairResult(body.name, sb.key, part, round(float(d_cons), 2), rule, status)
                if key not in mins or pr.distance_mm < mins[key].distance_mm:
                    mins[key] = pr
            # walls and deck (planes)
            wl = self.cfg["walls"]
            dw = min(blo[0] - wl["x"][0], wl["x"][1] - bhi[0], blo[1] - wl["y"][0], wl["y"][1] - bhi[1],
                     wl["roof_z"] - bhi[2])
            pr = PairResult(body.name, "walls", "FRM-ENC inner faces", round(float(dw), 2), r["arm_walls"],
                            "ok" if dw >= r["arm_walls"] else ("red" if dw <= 0 else "amber"))
            mins[(body.name, "walls")] = pr
            if body.kind == "link" and body.name != "link1":
                dd = float(w[:, 2].min() - wl["deck_z"])
                mins[(body.name, "deck")] = PairResult(body.name, "deck", "deck top", round(dd, 2), r["arm_deck"],
                                                       "ok" if dd >= r["arm_deck"] else ("red" if dd <= 0 else "amber"))
        for p in self.selfcheck.check(q_deg, tool, wafer):  # arm self-collision (SW-ORC-R37): link-link, tool-link
            mins[(p.a, f"SELF:{p.b_part}")] = p
        res.min_by_pair = sorted(mins.values(), key=lambda p: p.distance_mm - (p.rule_mm if p.rule_mm > -1e9 else 0))
        res.violations = [p for p in mins.values() if p.status != "ok"]
        if res.joint_margin_deg < r["joint_margin_deg"]:
            res.messages.append(f"joint margin {res.joint_margin_deg:.1f}° < {r['joint_margin_deg']}°")
            res.violations.append(PairResult("joints", "limits", "", round(res.joint_margin_deg, 2),
                                             r["joint_margin_deg"], "amber"))
        if any(v.status == "red" for v in res.violations):
            res.status, res.ok = "red", False
        elif res.violations:
            res.status, res.ok = "amber", False
        return res

    def check_path(self, path_deg: list[list[float]], tool: str | None = None, wafer: bool = False,
                   own_station: str | None = None, contact_ok: bool = False, step_mm: float = 4.0,
                   q_start: list[float] | None = None) -> CheckResult:
        """Whole-path check (ICD-03 path rule): straight joint-space segments split so the TCP moves ≤ step_mm and
        no joint more than 1° between samples; every sample checked. Returns the worst result over the path."""
        samples = sample_path(([q_start] if q_start else []) + list(path_deg), tool, step_mm)
        worst: CheckResult | None = None
        allv: dict[tuple[str, str], PairResult] = {}
        jm = 180.0
        for qd in samples:
            c = self.check_pose(qd, tool, wafer, own_station, contact_ok)
            jm = min(jm, c.joint_margin_deg)
            rank = {"ok": 0, "amber": 1, "red": 2}
            for p in c.min_by_pair:
                k = (p.a, p.b, p.b_part) if p.b == "SELF" else (p.a, p.b)  # self pairs: one entry per body pair
                if k not in allv or (rank[p.status], -p.distance_mm) > (rank[allv[k].status], -allv[k].distance_mm):
                    allv[k] = p
            if worst is None or rank[c.status] > rank[worst.status]:
                worst = c
        out = CheckResult(worst.ok if worst else True, worst.status if worst else "ok", joint_margin_deg=jm)
        out.min_by_pair = sorted(allv.values(), key=lambda p: p.distance_mm)
        out.violations = [p for p in allv.values() if p.status != "ok"]
        if jm < self.rules["joint_margin_deg"]:
            out.violations.append(PairResult("joints", "limits", "", round(jm, 2), self.rules["joint_margin_deg"],
                                             "amber"))
        out.messages = [f"{len(samples)} samples"] + (worst.messages if worst else [])
        if any(v.status == "red" for v in out.violations):
            out.status, out.ok = "red", False
        elif out.violations:
            out.status, out.ok = "amber", False
        return out


def _owns(own) -> tuple:
    if own is None:
        return ()
    return (own,) if isinstance(own, str) else tuple(own)


def sample_path(path_deg: list[list[float]], tool: str | None, step_mm: float = 4.0) -> list[list[float]]:
    tm = K.tool_model(tool)
    out = [list(path_deg[0])]
    for a, b in itertools.pairwise(path_deg):
        qa, qb = K.rad(a), K.rad(b)
        la = np.linalg.norm(K.tcp(qb, tm)[0] - K.tcp(qa, tm)[0]) * 1000.0
        ja = float(np.max(np.abs(qb - qa))) / K.D2R
        n = max(1, math.ceil(max(la / step_mm, ja / 1.0)))
        for i in range(1, n + 1):
            out.append(K.deg(qa + (qb - qa) * i / n))
    return out
