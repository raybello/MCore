"""Run mcore_orc.twin's path check and planner in C++ (Coal).

`NativeTwin(twin)` wraps a live `mcore_orc.twin.validator.Twin`. Meshes, rules, allowances, the scene (absent tools,
lid positions) and the results are the same objects and types as the Python checker, which stays the reference.
The configuration is read from the twin on every call, so lids and tool locations may change between calls.
"""
from __future__ import annotations

import ctypes
import math
import os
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
from mcore_orc.twin.validator import CheckResult, PairResult, Twin, _owns, fork_seat_faces

from . import _core

TOOL_INDEX = {"fork": 0, None: 1, "none": 1}
RANK = {"ok": 0, "amber": 1, "red": 2}


def _key(p) -> tuple:
    return p.a, p.b, p.b_part if p.b == "SELF" else ""


def differences(ref: CheckResult, got: CheckResult, tol_mm: float = 0.021) -> list[str]:
    """What differs between the Python result `ref` and the native result `got`; empty = they agree.

    Compared: verdict, status and messages; per pair the status, the rule and any positive distance (tol_mm, the
    0.01 mm rounding of both); the violation keys. Penetration depth (distance <= 0) and the triangle named in a
    penetration are not compared: neither engine defines them. Any difference refuses the call in shadow mode."""
    out = []
    if (got.ok, got.status) != (ref.ok, ref.status):
        out.append(f"verdict python {ref.status} native {got.status}")
    if got.messages != ref.messages:
        out.append(f"messages python {ref.messages} native {got.messages}")
    a, b = {_key(p): p for p in ref.min_by_pair}, {_key(p): p for p in got.min_by_pair}
    for k in sorted(a.keys() ^ b.keys()):
        out.append(f"pair {k} only in {'python' if k in a else 'native'}")
    for k in sorted(a.keys() & b.keys()):
        x, y = a[k], b[k]
        if (x.status, x.rule_mm) != (y.status, y.rule_mm):
            out.append(f"pair {k}: python {x.status} rule {x.rule_mm}, native {y.status} rule {y.rule_mm}")
        elif x.distance_mm > 0 and abs(x.distance_mm - y.distance_mm) > tol_mm:
            out.append(f"pair {k}: python {x.distance_mm} mm, native {y.distance_mm} mm")
    va, vb = sorted(map(_key, ref.violations)), sorted(map(_key, got.violations))
    if va != vb:
        out.append(f"violations python {va} native {vb}")
    return out


def never_less(ref: CheckResult, got: CheckResult) -> bool:
    """The safety direction: native's verdict is no better than Python's and it reports every Python violation."""
    return RANK[got.status] >= RANK[ref.status] and got.ok <= ref.ok and \
        set(map(_key, ref.violations)) <= set(map(_key, got.violations))


def default_threads() -> int:
    """Threads for one path: the cores this process may use (affinity on Linux, so `taskset` is honoured), at most
    MAX_THREADS; the planner child and the control loop keep the rest."""
    try:
        n = len(os.sched_getaffinity(0))
    except AttributeError:  # macOS: no affinity API
        n = os.cpu_count() or 1
    return max(1, min(n - 1, MAX_THREADS))


MAX_THREADS = 4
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
    """`prune=False`: the straight port (every query to the end, pose by pose). Default: pair by pair over the path
    with early exit and the query memo (`memo`), on `threads` threads (None: sized to
    the cores, `default_threads()`). `by_pose=True`: the pose-by-pose early-exit version first measured in PR #82.
    Every variant gives the same results (tests/test_parity.py, bench/compare.py)."""

    def __init__(self, twin: Twin, threads: int | None = 1, prune: bool = True, memo: bool = True,
                 by_pose: bool = False, memo_cap: int = 3_000_000):
        self.twin = twin
        self.prune = prune  # False: every distance query runs to the end, as in Python (same results, slower)
        self.threads = threads or default_threads()
        self.by_pose = by_pose
        self.memo = _core.Memo(memo_cap, True) if memo else None
        self._ctx: dict = {}
        self.bodies = twin.links + [twin.tools[n] for n in ("fork", "none", "docking")] + \
            [twin.neck, twin.tines, twin.wafer]
        self.model = self._build_model()

    def clear_cache(self) -> None:
        if self.memo is not None:
            self.memo.clear()
        self._ctx.clear()

    def stats(self) -> dict:
        return self.memo.stats() if self.memo is not None else {}

    # ------------------------------------------------------------------ one-off geometry
    def _build_model(self):
        m = _core.Model()
        m.mount = K.MOUNT.T()
        m.fixed = [np.ascontiguousarray(j) for j in K.JOINT_FIXED]
        m.axes = [np.array(j[2], float) for j in K.URDF_JOINTS]
        m.flange_z, m.deck_z_m, m.fork_crank = K.FLANGE_Z6, K.DECK_TOP_Z, K.FORK_CRANK
        m.r_fp = np.ascontiguousarray(K.R_FLANGE_PADDLE, float)   # MCORE-266 Step 0b: the true paddle frame
        bound = self.twin.tilt_bound_deg() if hasattr(self.twin, "tilt_bound_deg") else None
        # the planner's paddle tilt bound with a wafer (Twin.pose_ok); check_path gets the rule from Twin.check_path
        m.tilt_cos_plan = -2.0 if bound is None else math.cos(math.radians(bound - self.twin.TILT_PLAN_MARGIN_DEG))
        if hasattr(m, "joint_plan_margin"):
            m.joint_plan_margin = float(getattr(self.twin, "JOINT_PLAN_MARGIN_DEG", 0.0))
        m.plan_margin = float(self.twin.PLAN_MARGIN)   # twin.yaml rules.plan_margin_mm (MCORE-273)
        m.q_lo, m.q_hi = list(K.Q_LO), list(K.Q_HI)
        m.t_tcp = [K.tool_model(n).t_tcp for n in ("fork", "none", "docking")]
        pts = K.link_points()
        moving = []
        for i, b in enumerate(self.bodies):
            fine = _mesh(*point_model(pts[K.LINK_NAMES[i + 1]])) if b.fine is not None else None
            hull = _mesh(b.hull_verts, b.hull_faces) if getattr(b, "hull_verts", None) is not None else None
            av = b.aabb_verts if getattr(b, "aabb_verts", None) is not None else b.local_verts
            kind = {"link": 0, "tool": 1, "wafer": 2}[b.kind]
            planes = b.planes if b.planes is not None and (b.kind == "link" or hull is not None) else np.zeros((0, 4))
            moving.append(_core.Moving(kind, _mesh(b.local_verts, b.local_faces), fine,
                                       np.ascontiguousarray(av, float), b.deviation, hull,
                                       np.ascontiguousarray(planes, float)))
        m.moving = moving
        m.statics = [_core.Static(_mesh(s.verts, s.faces),
                                  (s.seat_faces.astype(np.uint8) + fork_seat_faces(s).astype(np.uint8)).tolist(),
                                  s.deviation,
                                  np.ascontiguousarray(s.reps if s.reps is not None else np.zeros((0, 3)), float),
                                  [(_mesh(v, f), dev) for v, f, dev in self.twin.part_arrays(s)])   # A1
                     for s in self.twin.static]   # reps: hull containment (MCORE-266 Step 0b)
        m.links = self._self_bodies()
        return m

    def _self_bodies(self):
        import trimesh
        from mcore_orc.twin.validator import hull_planes

        z = np.load(selfcol.DATA, allow_pickle=False)
        out = []
        for ln in selfcol.LINKS:
            v = z[f"{ln}::v"].astype(float)
            h = trimesh.convex.convex_hull(v)
            hv = np.ascontiguousarray(h.vertices, float)
            coarse, cdev = None, 0.0
            if f"{ln}::cv" in z.files:
                coarse, cdev = _mesh(z[f"{ln}::cv"], z[f"{ln}::cf"]), float(z[f"{ln}::cdev"])
            full = selfcol.full_mesh_arrays().get(ln)   # L1b: the full vendor mesh when the cache is present
            out.append(_core.SelfBody(_mesh(v, z[f"{ln}::f"]), _mesh(hv, h.faces), coarse, hv,
                                      float(z[f"{ln}::dev"]), cdev, hull_planes(hv),
                                      _mesh(*full) if full is not None else None))
        return out

    # ------------------------------------------------------------------ per-call scene
    def context(self, tool, wafer: bool, own_station=None, contact_ok=False, handoff: str | None = None):
        """The per-call constants, built once per scene: the same key as the Python pose memo (tool, wafer, own,
        contact, absent tools, articulation values, allowances off), plus the hand-off station."""
        t = self.twin
        own = tuple(own_station) if isinstance(own_station, (list, tuple)) else own_station
        key = (tool, bool(wafer), own, contact_ok, handoff, frozenset(t.absent),
               tuple(sorted(t.articulation_values.items())), bool(getattr(t, "_scoped_off", False)), self.prune)
        c = self._ctx.get(key)
        if c is None:
            if len(self._ctx) > 2000:
                self._ctx.clear()
            c = self._ctx[key] = self._context(tool, wafer, own_station, contact_ok, handoff)
        return c

    def _context(self, tool, wafer: bool, own_station=None, contact_ok=False, handoff: str | None = None):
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
        cr = st.get("cradle")
        c.has_cradle = bool(cr)
        c.cradle = [t._is_cradle(s) for s in t.static] if cr else [False] * len(t.static)
        if cr:
            seating = cr.get("seating") or {}
            c.park = list(K.PARK_DEG)
            c.park_exit = list(K.PARK_EXIT_DEG)
            c.exit_flange = np.asarray(K.flange(K.rad(list(K.PARK_EXIT_DEG)))[:3, 3] * 1000.0, float)
            c.cradle_zone_mm = float(cr["zone_mm"])
            c.cradle_fit_floor = float(cr["fit_floor"])
            c.cradle_zone_floor = float(cr["zone_floor"])
            c.cradle_seating = [
                [bool(c.cradle[si] and body.name in seating.get(s.key.split(":", 1)[1] if ":" in s.key else "", []))
                 for si, s in enumerate(t.static)]
                for body in self.bodies
            ]
        else:
            c.cradle_seating = [[False] * len(t.static) for _ in self.bodies]
        tfs = []
        for s in t.static:
            a = s.articulation
            tfs.append(t.articulation_matrix(a, t.articulation_values[a], s) if a in t.articulation_values
                       else np.eye(4))
        c.tf = [np.ascontiguousarray(m, float) for m in tfs]
        c.lo, c.hi = [s.lo for s in t.static], [s.hi for s in t.static]

        contacts = []
        for e in ([] if getattr(t, "_scoped_off", False) else t.scoped_contacts):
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
                           if body.name in e["bodies"] and part in e["parts"]] if contacts or not t.scoped_contacts \
                        else []  # allowances off (Twin._scoped_off): nothing is excused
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
        self._refine_extra()
        rows, jm, seated = _core.check_pose(self.model, c, list(map(float, q_deg)))
        pairs = [self._pair(x) for x in rows]
        violations, status = self._result(pairs, jm)
        res = CheckResult(status == "ok", status, pairs, violations, jm)
        if seated:
            res.messages.append("seated (designed fit)")
        if jm < self.twin.rules["joint_margin_deg"]:
            res.messages.append(f"joint margin {jm:.1f}° < {self.twin.rules['joint_margin_deg']}°")
        return self._joint_margin(self._tilt(res, [list(map(float, q_deg))], tool, wafer))

    def _joint_margin(self, res: CheckResult) -> CheckResult:
        """Planner joint-margin tracking buffer in plan mode (Twin._with_joint_margin, MCORE-268)."""
        f = getattr(self.twin, "_with_joint_margin", None)
        return f(res) if f is not None else res

    def _tilt(self, res: CheckResult, samples, tool, wafer) -> CheckResult:
        """The twin's paddle tilt rule with a wafer (Twin._with_tilt, MCORE-266 Step 0b): a function of the joint
        angles only, applied on this checker's samples, so native and Python results stay identical."""
        f = getattr(self.twin, "_with_tilt", None)
        return f(res, samples, tool, wafer) if f is not None else res

    def check_path(self, path_deg, tool=None, wafer=False, own_station=None, contact_ok=False, step_mm: float = 4.0,
                   q_start=None) -> CheckResult:
        handoff = own_station if contact_ok and isinstance(own_station, str) else None
        c = self.context(tool, wafer, own_station, contact_ok, handoff)
        self._refine_extra()
        path = ([q_start] if q_start else []) + list(path_deg)
        qs = [list(map(float, q)) for q in path]
        if self.by_pose and self.prune:
            rows, jm, worst_jm, n, seated = _core.check_path_by_pose(self.model, c, qs, step_mm, self.threads)
        else:
            rows, jm, worst_jm, n, seated = _core.check_path(self.model, c, qs, step_mm, self.threads, self.memo)
        pairs = [self._pair(x) for x in rows]
        violations, status = self._result(pairs, jm)
        out = CheckResult(status == "ok", status, sorted(pairs, key=lambda p: p.distance_mm), violations, jm)
        out.messages = [f"{n} samples"]
        if seated:
            out.messages.append("seated (designed fit)")
        limit = self.twin.rules["joint_margin_deg"]
        if worst_jm < limit:
            out.messages.append(f"joint margin {worst_jm:.1f}° < {limit}°")
        bound = self.twin.tilt_bound_deg() if hasattr(self.twin, "tilt_bound_deg") else None
        samples = None

        def get_samples():
            nonlocal samples
            if samples is None:
                samples = _core.sample_path(self.model, qs, TOOL_INDEX.get(tool, 2), step_mm)
            return samples
        if bound is not None and tool == "fork" and wafer:
            out = self._tilt(out, get_samples(), tool, wafer)
        out = self._joint_margin(out)
        # the plan clearance margin in plan mode (Twin._with_clearance, MCORE-266): same function, same samples
        f = getattr(self.twin, "_with_clearance", None)
        return f(out, get_samples, tool, wafer, own_station, contact_ok) if f is not None else out

    # ------------------------------------------------------------------ planner
    def _refine_extra(self) -> None:
        """A1: the twin's refinement threshold above the rule (0 outside plan mode), the same as Python's."""
        f = getattr(self.twin, "refine_extra", None)
        if hasattr(self.model, "refine_extra"):
            self.model.refine_extra = float(f() if f is not None else 0.0)

    def _plan_margin(self) -> None:
        """The model's planner margin follows the twin (Twin.rrt_margin_mm: + the tracking margin in plan mode)."""
        f = getattr(self.twin, "rrt_margin_mm", None)
        self.model.plan_margin = float(f() if f is not None else self.twin.PLAN_MARGIN)
        if hasattr(self.model, "self_plan_margin"):   # self pairs: the plain plan margin (the path check adds theirs)
            self.model.self_plan_margin = float(self.twin.PLAN_MARGIN)
        f = getattr(self.twin, "self_margin_table", None)
        if f is not None and hasattr(self.model, "self_margins"):   # the per-pair table (Twin.self_margin_table)
            tbl, n = f(), len(SELF_NAMES)
            m = [float(self.twin.PLAN_MARGIN)] * (n * n)
            for i, a in enumerate(SELF_NAMES):
                for j, b in enumerate(SELF_NAMES):
                    if i != j:
                        m[i * n + j] = float(tbl.get(frozenset((a, b)), self.twin.PLAN_MARGIN))
            self.model.self_margins = m

    def pose_ok(self, q_deg, tool=None, wafer=False, own_station=None) -> bool:
        self._plan_margin()
        return _core.pose_ok(self.model, self.context(tool, wafer, own_station), list(map(float, q_deg)))

    def edge_ok(self, a, b, tool=None, wafer=False, own=None) -> bool:
        self._plan_margin()
        return _core.edge_ok(self.model, self.context(tool, wafer, own), list(map(float, a)), list(map(float, b)))

    def rrt_connect(self, q_start, q_goal, tool, wafer, own=None, iters: int = 1500, step: float = 12.0,
                    seed: int = 7):
        state = random.Random(seed).getstate()[1]
        self._plan_margin()
        return _core.rrt_connect(self.model, self.context(tool, wafer, own), list(map(float, q_start)),
                                 list(map(float, q_goal)), list(state[:624]), state[624], iters, step)
