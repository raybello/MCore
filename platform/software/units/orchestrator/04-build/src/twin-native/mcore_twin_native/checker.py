"""Run mcore_orc.twin's path check and planner in C++ (Coal).

`NativeTwin(twin)` wraps a live `mcore_orc.twin.validator.Twin`. Meshes, rules, allowances, the scene (absent tools,
lid positions) and the results are the same objects and types as the Python checker, which stays the reference.
The configuration is read from the twin on every call, so lids and tool locations may change between calls.
"""
from __future__ import annotations

import ctypes
import math
import random
import sys
import sysconfig
from pathlib import Path

import numpy as np


def _load_coal() -> None:
    """Load libcoal from the `libcoal` wheel before the extension, so no rpath or environment variable is needed."""
    lib = "libcoal.dylib" if sys.platform == "darwin" else "libcoal.so"
    for key in ("purelib", "platlib"):
        p = Path(sysconfig.get_paths()[key]) / "cmeel.prefix" / "lib" / lib
        if p.exists():
            ctypes.CDLL(str(p), mode=ctypes.RTLD_GLOBAL)
            return


_load_coal()

from mcore_orc import kinematics as K
from mcore_orc.twin import selfcol
from mcore_orc.twin.validator import CheckResult, PairResult, Twin, _owns

from . import _core

TOOL_INDEX = {"fork": 0, None: 1, "none": 1}
SELF_NAMES = selfcol.LINKS + list(selfcol.TOOL_BODIES)
STATUS = ("ok", "amber", "red")


def _mesh(v, f):
    return _core.mesh(np.ascontiguousarray(v, float), np.ascontiguousarray(f, np.int64))


def point_model(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The arrays behind validator._spheres (which returns only the FCL object): icospheres at the ARM-INT points."""
    import trimesh

    ico = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
    iv, ifc = np.asarray(ico.vertices), np.asarray(ico.faces)
    vs, fs = [], []
    for k, (x, y, z, r) in enumerate(points):
        vs.append(iv * (max(r * 1000.0, 1.0) / 0.93) + np.array([x, y, z]) * 1000.0)
        fs.append(ifc + k * len(iv))
    return np.vstack(vs), np.vstack(fs)


class NativeTwin:
    def __init__(self, twin: Twin, threads: int = 1, prune: bool = True):
        self.twin = twin
        self.prune = prune  # False: every distance query runs to the end, as in Python (same results, slower)
        self.threads = threads
        self.bodies = twin.links + [twin.tools[n] for n in ("fork", "none", "docking")] + \
            [twin.neck, twin.tines, twin.wafer]
        self.model = self._build_model()

    # ------------------------------------------------------------------ one-off geometry
    def _build_model(self):
        m = _core.Model()
        m.mount = K.MOUNT.T()
        m.fixed = [np.ascontiguousarray(j) for j in K.JOINT_FIXED]
        m.axes = [np.array(j[2], float) for j in K.URDF_JOINTS]
        m.flange_z, m.deck_z_m, m.fork_crank = K.FLANGE_Z6, K.DECK_TOP_Z, K.FORK_CRANK
        m.q_lo, m.q_hi = list(K.Q_LO), list(K.Q_HI)
        m.t_tcp = [K.tool_model(n).t_tcp for n in ("fork", "none", "docking")]
        pts = K.link_points()
        moving = []
        for i, b in enumerate(self.bodies):
            fine = _mesh(*point_model(pts[K.LINK_NAMES[i + 1]])) if b.fine is not None else None
            kind = {"link": 0, "tool": 1, "wafer": 2}[b.kind]
            moving.append(_core.Moving(kind, _mesh(b.local_verts, b.local_faces), fine,
                                       np.ascontiguousarray(b.local_verts, float), b.deviation))
        m.moving = moving
        m.statics = [_core.Static(_mesh(s.verts, s.faces), s.seat_faces.astype(np.uint8).tolist(), s.deviation)
                     for s in self.twin.static]
        m.links = self._self_bodies()
        return m

    def _self_bodies(self):
        import trimesh

        z = np.load(selfcol.DATA, allow_pickle=False)
        out = []
        for ln in selfcol.LINKS:
            v = z[f"{ln}::v"].astype(float)
            h = trimesh.convex.convex_hull(v)
            hv = np.ascontiguousarray(h.vertices, float)
            coarse, cdev = None, 0.0
            if f"{ln}::cv" in z.files:
                coarse, cdev = _mesh(z[f"{ln}::cv"], z[f"{ln}::cf"]), float(z[f"{ln}::cdev"])
            out.append(_core.SelfBody(_mesh(v, z[f"{ln}::f"]), _mesh(hv, h.faces), coarse, hv,
                                      float(z[f"{ln}::dev"]), cdev))
        return out

    # ------------------------------------------------------------------ per-call scene
    def context(self, tool, wafer: bool, own_station=None, contact_ok=False, handoff: str | None = None):
        t = self.twin
        r, st = t.rules, (t.cfg.get("structure") or {})
        srules = st.get("rules", {})
        c = _core.Ctx()
        c.tool, c.wafer = TOOL_INDEX.get(tool, 2), bool(wafer)
        c.contact_ok = 0 if not contact_ok else (2 if contact_ok == "tool" else 1)
        owns = _owns(own_station)
        c.absent = [s.unit in t.absent for s in t.static]
        c.own = [s.station in owns for s in t.static]
        c.structure = [s.station in srules for s in t.static]
        tfs = []
        for s in t.static:
            a = s.articulation
            tfs.append(t.articulation_matrix(a, t.articulation_values[a], s) if a in t.articulation_values
                       else np.eye(4))
        c.tf = [np.ascontiguousarray(m, float) for m in tfs]
        c.lo, c.hi = [s.lo for s in t.static], [s.hi for s in t.static]

        contacts = []
        for e in t.scoped_contacts:
            legs = [(list(a), list(b)) for a, b in e["legs"]] if e.get("leg") else []
            contacts.append(_core.Contact(legs, np.asarray(e["anchors"], float).reshape(-1, 6).tolist(),
                                          float(e.get("near_deg", 0.0)), e.get("anchor") == "leg",
                                          bool(e.get("station")) and handoff == e.get("station")))
        c.contacts = contacts
        c.prune = self.prune

        rules, scoped = [], []
        for body in self.bodies:
            row, sc = [], []
            for s in t.static:
                own = s.station in owns
                if body.kind == "link":
                    rule = r["arm_own_station"] if own else r["arm_other_station"]
                elif own:
                    art = t.cfg["articulations"].get(s.articulation or "", {})
                    lid = art.get("overhead") and t.articulation_values.get(s.articulation, 0) > 0.5
                    rule = r["tool_raised_lid"] if lid else r["tool_own_station"]
                else:
                    rule = r["tool_other_station"]
                rule = t.pair_rules.get((body.name, s.key), t.pair_rules.get((body.name, s.unit), rule))
                ids: list[int] = []
                if s.station in srules:
                    part = s.key.split(":", 1)[1] if ":" in s.key else ""
                    mounted = "|mount:" in s.key and any(body.name in mc["bodies"] and part in mc["parts"]
                                                         for mc in st.get("mount_contact", []))
                    rule = math.nan if mounted else float(srules[s.station])
                    ids = [i for i, e in enumerate(t.scoped_contacts)
                           if body.name in e["bodies"] and part in e["parts"]]
                row.append(float(rule))
                sc.append(ids)
            rules.append(row)
            scoped.append(sc)
        c.rule, c.scoped = rules, scoped
        c.near_limit = max(srules.values(), default=0.0)
        wl = t.cfg["walls"]
        c.wx0, c.wx1 = wl["x"]
        c.wy0, c.wy1 = wl["y"]
        c.roof_z, c.deck_z = wl["roof_z"], wl["deck_z"]
        c.arm_walls, c.arm_deck, c.joint_margin = r["arm_walls"], r["arm_deck"], r["joint_margin_deg"]
        sc_ = t.selfcheck
        pairs = [(SELF_NAMES.index(a), SELF_NAMES.index(b)) for a in SELF_NAMES for b in SELF_NAMES if a != b]
        c.allowed = [(i, j) for i, j in pairs if frozenset((SELF_NAMES[i], SELF_NAMES[j])) in sc_.allowed]
        c.floors = {(i, j): sc_.floors[frozenset((SELF_NAMES[i], SELF_NAMES[j]))] for i, j in pairs
                    if frozenset((SELF_NAMES[i], SELF_NAMES[j])) in sc_.floors}
        return c

    # ------------------------------------------------------------------ results
    def _pair(self, row) -> PairResult:
        a, kind, b, face, dist, rule, status, bound = row
        if kind == 3:
            return PairResult(SELF_NAMES[a], "SELF", SELF_NAMES[b], dist, rule, STATUS[status], bound)
        name = self.bodies[a].name
        if kind == 1:
            return PairResult(name, "walls", "FRM-ENC inner faces", dist, rule, STATUS[status], bound)
        if kind == 2:
            return PairResult(name, "deck", "deck top", dist, rule, STATUS[status], bound)
        s = self.twin.static[b]
        part = s.part_of_face[face] if face >= 0 else ""
        return PairResult(name, s.key, part, dist, rule, STATUS[status], bound)

    def _result(self, pairs: list[PairResult], jm: float) -> tuple[list[PairResult], str]:
        violations = [p for p in pairs if p.status != "ok"]
        if jm < self.twin.rules["joint_margin_deg"]:
            violations.append(PairResult("joints", "limits", "", round(jm, 2), self.twin.rules["joint_margin_deg"],
                                         "amber"))
        status = "red" if any(v.status == "red" for v in violations) else ("amber" if violations else "ok")
        return violations, status

    def sample_path(self, path_deg, tool, step_mm: float = 4.0) -> list[list[float]]:
        return _core.sample_path(self.model, [list(map(float, q)) for q in path_deg], TOOL_INDEX.get(tool, 2), step_mm)

    def check_pose(self, q_deg, tool=None, wafer=False, own_station=None, contact_ok=False) -> CheckResult:
        handoff = own_station if contact_ok and isinstance(own_station, str) else None
        c = self.context(tool, wafer, own_station, contact_ok, handoff)
        rows, jm = _core.check_pose(self.model, c, list(map(float, q_deg)))
        pairs = [self._pair(x) for x in rows]
        violations, status = self._result(pairs, jm)
        res = CheckResult(status == "ok", status, pairs, violations, jm)
        if jm < self.twin.rules["joint_margin_deg"]:
            res.messages.append(f"joint margin {jm:.1f}° < {self.twin.rules['joint_margin_deg']}°")
        return res

    def check_path(self, path_deg, tool=None, wafer=False, own_station=None, contact_ok=False, step_mm: float = 4.0,
                   q_start=None) -> CheckResult:
        handoff = own_station if contact_ok and isinstance(own_station, str) else None
        c = self.context(tool, wafer, own_station, contact_ok, handoff)
        path = ([q_start] if q_start else []) + list(path_deg)
        rows, jm, worst_jm, n = _core.check_path(self.model, c, [list(map(float, q)) for q in path], step_mm,
                                                 self.threads)
        pairs = [self._pair(x) for x in rows]
        violations, status = self._result(pairs, jm)
        out = CheckResult(status == "ok", status, sorted(pairs, key=lambda p: p.distance_mm), violations, jm)
        out.messages = [f"{n} samples"]
        limit = self.twin.rules["joint_margin_deg"]
        if worst_jm < limit:
            out.messages.append(f"joint margin {worst_jm:.1f}° < {limit}°")
        return out

    # ------------------------------------------------------------------ planner
    def pose_ok(self, q_deg, tool=None, wafer=False, own_station=None) -> bool:
        return _core.pose_ok(self.model, self.context(tool, wafer, own_station), list(map(float, q_deg)))

    def edge_ok(self, a, b, tool=None, wafer=False, own=None) -> bool:
        return _core.edge_ok(self.model, self.context(tool, wafer, own), list(map(float, a)), list(map(float, b)))

    def rrt_connect(self, q_start, q_goal, tool, wafer, own=None, iters: int = 1500, step: float = 12.0,
                    seed: int = 7):
        state = random.Random(seed).getstate()[1]
        return _core.rrt_connect(self.model, self.context(tool, wafer, own), list(map(float, q_start)),
                                 list(map(float, q_goal)), list(state[:624]), state[624], iters, step)
