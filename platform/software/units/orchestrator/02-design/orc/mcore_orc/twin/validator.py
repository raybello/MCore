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
import logging
import math
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import ClassVar

import fcl
import numpy as np
import yaml

from .. import kinematics as K
from . import linkmodel
from .exclusions import fixed_legs, on_leg
from .geometry import CellGeometry, load_cell

log = logging.getLogger(__name__)

CONFIG = Path(__file__).resolve().parents[1] / "config" / "twin.yaml"

# Which checker answers check_path and the transit planner (MCORE-54, MCORE-248). "python" (default): this module,
# the authoritative safety checker. "shadow": this module answers and the native C++/Coal checker
# (04-build/src/twin-native) runs on the same call; any disagreement is logged and the call is refused (red).
# "native": the native checker answers. Switching the engine to "native" needs its own owner review (PR #82).
CHECKER_ENV = "MCORE_ORC_TWIN_CHECKER"
CHECKERS = ("python", "shadow", "native", "auto")


def resolve_checker(checker: str | None = None) -> str:
    """Resolve the twin checker mode: 'auto' uses 'native' when mcore_twin_native is importable, else 'python'."""
    mode = checker or os.environ.get(CHECKER_ENV, "python") or "python"
    if mode not in CHECKERS:
        raise ValueError(f"{CHECKER_ENV}={mode!r}: one of {', '.join(CHECKERS)}")
    if mode == "auto":
        try:
            import mcore_twin_native  # noqa: F401
            return "native"
        except ImportError:
            return "python"
    return mode


def load_config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


# Bump when the plan-mode rules change in code (Twin._with_tilt / Twin._with_clearance / Twin._with_joint_margin):
# stored transits and the recipe-path cache planned under other rules are invalid even when the geometry hash is the
# same (MCORE-266, MCORE-268).
PLAN_RULES_VERSION = "5"   # 1: tilt margin + DR tracking clearance margin; 2: the fork seat rule (ADR-0025); 3: twin
# distances as lower bounds (bound rows, rigorous link deviations, full-mesh and plan-mode refinement; design 8.3);
# 4: near self pairs contact only, the planner's per-pair self margins (coordinator 2026-12-22);
# 5: planner joint-margin tracking buffer JOINT_PLAN_MARGIN_DEG = 1.0 deg (PM-approved 2026-12-29, MCORE-268)


def plan_rules_hash() -> str:
    """Hash of everything plan mode adds to the check: the code version above, the tilt and joint-margin buffers, the
    twin rules that plan mode reads (plan margin, tilt bound) and the plan clearance table (LF bytes)."""
    import hashlib
    import json as _json
    rules = load_config()["rules"]
    h = hashlib.sha256(_json.dumps({"v": PLAN_RULES_VERSION, "tilt_margin": Twin.TILT_PLAN_MARGIN_DEG,
                                    "tilt_dense": Twin.TILT_PLAN_DENSE_DEG,
                                    "joint_margin": Twin.JOINT_PLAN_MARGIN_DEG,
                                    "plan_margin_mm": rules.get("plan_margin_mm"),
                                    "tilt_bound": rules.get("wafer_paddle_tilt_deg")}, sort_keys=True).encode())
    p = Twin.PLAN_CLEARANCE
    h.update(p.read_bytes().replace(b"\r\n", b"\n") if p.exists() else b"no-plan-clearance")
    return h.hexdigest()[:16]


def _bvh(v: np.ndarray, f: np.ndarray) -> fcl.BVHModel:
    m = fcl.BVHModel()
    m.beginModel(len(v), len(f))
    m.addSubModel(np.ascontiguousarray(v, float), np.ascontiguousarray(f, np.int64))
    m.endModel()
    return m


def hinge_x(a: dict, verts: np.ndarray) -> float:
    """Bench x of a revolute articulation's hinge axis: the moving parts' edge on `hinge_side` (max or min x),
    moved outward by `hinge_offset` mm when the axis is not on the edge (CUR-HOT: pin 4 mm outboard, MCORE-270)."""
    off = float(a.get("hinge_offset", 0.0))
    if a.get("hinge_side") == "max":
        return float(verts[:, 0].max()) + off
    return float(verts[:, 0].min()) - off


SEAT_BODIES = ("wafer", "fork-tines", "fork-neck")
# Seat faces the fork (neck, tines) may touch by design (MCORE-266, ADR-0025): every seat face of its own rack cradle
# (ARM-RCK slot 5), and a wafer modelled in a station's CAD (PRS-CHK "WAFER": the paddle under the wafer it carries).
# Every other seat part (hotplate, chucks, pins, guides, shelves, nests) is designed for the wafer, not the paddle:
# the fork against it keeps rule 0.
FORK_SEAT_STATIONS = ("RCK",)
FORK_SEAT_PARTS = ("WAFER*", "*wafer*")


def fork_seat_faces(sb) -> np.ndarray:
    """Bool per face of a static: a seat face the fork may touch (FORK_SEAT_STATIONS / FORK_SEAT_PARTS)."""
    ff = getattr(sb, "_fork_faces", None)
    if ff is None:
        seat = np.asarray(sb.seat_faces, bool)
        if sb.station in FORK_SEAT_STATIONS:
            ff = seat.copy()
        else:
            names = sorted(set(sb.part_of_face))
            ok = {n for n in names if any(fnmatch.fnmatch(n, x) for x in FORK_SEAT_PARTS)}
            ff = seat & np.array([n in ok for n in sb.part_of_face], bool) if len(sb.part_of_face) == len(seat) \
                else np.zeros_like(seat)
        sb._fork_faces = ff
    return ff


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
    reps: np.ndarray | None = None   # one vertex per connected component, bench mm at value 0 (hull containment)
    pose: np.ndarray | None = None   # current articulation transform (None = as exported)
    part_devs: dict | None = None    # A1: each part's own tessellation bound (``deviation`` is their maximum)

    def reps_world(self) -> np.ndarray:
        if self.reps is None:
            return np.zeros((0, 3))
        return self.reps if self.pose is None else self.reps @ self.pose[:3, :3].T + self.pose[:3, 3]


@dataclass
class MovingBody:
    name: str
    kind: str              # link | tool | wafer
    geom: fcl.CollisionGeometry
    local_verts: np.ndarray  # mm, body frame, for the AABB
    deviation: float
    fine: fcl.CollisionGeometry | None = None  # ARM-INT point model (spheres of r_vox), checked when the hull fails
    local_faces: np.ndarray | None = None  # triangles of local_verts, for the app's 3D view (GET /twin/arm)
    aabb_verts: np.ndarray | None = None   # convex hull vertices (exact same AABB under any rigid transform)
    hull_geom: fcl.CollisionGeometry | None = None  # convex hull BVH for fast conservative broadphase
    hull_verts: np.ndarray | None = None
    hull_faces: np.ndarray | None = None
    planes: np.ndarray | None = None  # (F, 4) half-spaces n.x + d <= 0 of the convex hull used as a lower bound

    def __post_init__(self):
        if self.planes is None:
            if self.kind == "link":            # geom is the convex check hull (MCORE-271)
                self.planes = hull_planes(self.local_verts)
            elif self.hull_verts is not None:  # hull_geom is the convex hull of the body
                self.planes = hull_planes(self.hull_verts)


def hull_planes(v: np.ndarray) -> np.ndarray:
    """Half-spaces (n, d) of the convex hull of v, inside where n.x + d <= 0 (Qhull, unit normals)."""
    from scipy.spatial import ConvexHull
    return np.ascontiguousarray(ConvexHull(np.asarray(v, float)).equations, float)


def component_reps(v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """One vertex of every connected component of a triangle mesh (vertices merged by position, 1e-5 mm)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    if not len(f):
        return np.zeros((0, 3))
    _, inv = np.unique(np.round(np.asarray(v, float), 5), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    ff = inv[np.asarray(f, np.int64)]
    n = int(inv.max()) + 1
    a = np.concatenate([ff[:, 0], ff[:, 1], ff[:, 2]])
    b = np.concatenate([ff[:, 1], ff[:, 2], ff[:, 0]])
    _, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
    first = np.full(lab.max() + 1, -1, np.int64)
    used = np.unique(ff)
    for vi in used[::-1]:
        first[lab[vi]] = vi
    first = first[first >= 0]
    pos = np.zeros((n, 3))
    pos[inv] = np.asarray(v, float)
    return np.ascontiguousarray(pos[first], float)


def inside_hull(planes: np.ndarray | None, m: np.ndarray, pts: np.ndarray) -> bool:
    """True if any of the bench-frame points `pts` lies inside (or on) the convex hull `planes` placed at `m`.

    MCORE-266 Step 0b: fcl's mesh-to-mesh distance is surface to surface. A small static part wholly inside a link's
    convex check hull (or a tool's broadphase hull) has a positive hull distance while the link mesh itself may be
    millimetres from it (parity state 313: link3 hull 12.9 mm, vendor mesh 2.56 mm from the C15 spigot, rule 10).
    One vertex per connected component decides: a part that crosses the hull surface reads 0 already."""
    if planes is None or pts is None or not len(pts):
        return False
    loc = (np.asarray(pts, float) - m[:3, 3]) @ m[:3, :3]
    return bool(np.any(np.all(loc @ planes[:, :3].T + planes[:, 3] <= 1e-9, axis=1)))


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
    tilt_max_deg: float | None = None   # largest paddle tilt from level on the samples, with a wafer (MCORE-261)

    def as_dict(self) -> dict:
        return {"ok": self.ok, "status": self.status, "joint_margin_deg": round(self.joint_margin_deg, 2),
                "violations": [v.as_dict() for v in self.violations], "messages": self.messages,
                "pairs": [p.as_dict() for p in self.min_by_pair],
                "tilt_max_deg": None if self.tilt_max_deg is None else round(self.tilt_max_deg, 2)}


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


FORK_CACHE = Path(__file__).resolve().parent / "data" / "fork_cache.npz"


def fork_parts() -> tuple[list[tuple[str, np.ndarray, np.ndarray]], float, str]:
    """The ARM-WEE fork parts in its frame Fm: from twin/data/fork_cache.npz (the export STEP tessellated at 0.1 mm,
    calcs/fork_cache.py) while its hash matches the STEP, else from the export GLB (with that GLB's tessellation
    bound, 0.003 x the part diagonal). Returns (parts, deviation, source)."""
    import hashlib

    from .. import paths
    from .geometry import load_glb, tess_deviation

    if FORK_CACHE.exists():
        z = np.load(FORK_CACHE, allow_pickle=False)
        step = paths.repo_root() / str(z["step"])
        if step.exists() and hashlib.sha256(paths.text_bytes(step)).hexdigest()[:16] == str(z["hash"]):
            parts = [(str(n), z[f"{k}::v"].astype(float), z[f"{k}::f"].astype(np.int64))
                     for k, n in enumerate(z["names"])]
            return parts, float(z["tol"]), "fork_cache.npz"
        log.warning("twin fork cache is stale (ARM-WEE STEP changed): re-run calcs/fork_cache.py; using the GLB")
    parts = load_glb(paths.fork_export())
    return parts, max(tess_deviation(v) for _n, v, _f in parts), "ARM-WEE.glb"


def fork_body() -> MovingBody:
    """The fork as designed: every part of the ARM-WEE CAD export (neck M01, paddle M02, vacuum pads, film, fittings,
    tube, screws, ATC-TP tool plate; Fm frame, MCORE-34) placed in the flange frame (kinematics.fork_fm_to_flange).
    Finding F3, SW-ORC design Q5, PM decision 2026-12-16 option (a) (ADR-0023): it replaces the ARM-INT neck
    allocation (r 4 mm spheres on the neck points), which passed 7.4 mm under the raised CTS lid. The body keeps the
    name "fork-neck" (pair rules, seat fits, native checker, UI); its deviation is the tessellation bound, subtracted
    from every distance like a static part's. The ICD-03 3.2 tine boxes (fork-tines) stay as well."""
    parts, dev, _src = fork_parts()
    m = K.fork_fm_to_flange()
    vs, fs, off = [], [], 0
    for _name, v, f in parts:
        vs.append(v @ m[:3, :3].T + m[:3, 3])
        fs.append(f + off)
        off += len(v)
    v, f = np.vstack(vs), np.vstack(fs).astype(np.int64)
    hv, hf = _hull(v)
    return MovingBody("fork-neck", "tool", _bvh(v, f), v, dev, None, f,
                      aabb_verts=hv, hull_geom=_bvh(hv, hf), hull_verts=hv, hull_faces=hf)


def _rot(R: np.ndarray, t: np.ndarray) -> fcl.Transform:
    return fcl.Transform(np.ascontiguousarray(R, float), np.ascontiguousarray(t, float))


_REACH: list = []


class Twin:
    def __init__(self, geo: CellGeometry | None = None, config: dict | None = None,
                 exclusions: tuple[str, ...] = (), checker: str | None = None):
        self.checker = resolve_checker(checker)
        self._native = None
        self.shadow_log: dict = {"check_path": 0, "rrt_connect": 0, "disagreements": []}
        self.cfg = config or load_config()
        self.geo = geo or load_cell()
        from .selfcol import FULL_DIR, full_mesh_arrays
        if not full_mesh_arrays():   # L1b: without them every close link distance keeps the decimation bound
            self.geo.warnings.append(f"vendor link meshes absent ({FULL_DIR}): close link distances use the decimated "
                                     "mesh less its Hausdorff bound (conservative); run calcs/arm_selfcol_cache.py "
                                     "--fetch-only")
        self.exclusions = []
        self.self_exclusions: list[str] = []  # provisional self-collision allowances (kept out of transit contexts)
        self.scoped_contacts: list[dict] = []  # named provisional structure allowances (simulation only, logged)
        self._q_now = None
        self._scoped_off = False   # True while measuring the raw distances the allowances excuse
        self._handoff_now = None   # station whose taught hand-off segment is being checked (contact_ok and own)
        extra_rules = []
        from .exclusions import CELL_PROVISIONAL
        from .selfcol import PROVISIONAL as SELF_PROVISIONAL
        for name in exclusions:
            if name in CELL_PROVISIONAL:
                self.exclusions.append(name)
                from .exclusions import scoped_anchor_poses
                e = dict(CELL_PROVISIONAL[name], name=name)
                e["anchors"] = np.asarray(scoped_anchor_poses(e), float)
                self.scoped_contacts.append(e)
                self.geo.warnings.append(f"twin exclusion '{name}': {CELL_PROVISIONAL[name]['reason']}")
                continue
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
        self.PLAN_MARGIN = float(self.rules["plan_margin_mm"])
        self.articulation_values: dict[str, float] = {k: 0.0 for k in self.cfg.get("articulations", {})}
        self.absent: set[str] = set()  # units not in the scene now (a parked tool that is on the flange)
        self.pair_rules = {(p["body"], p["unit"]): p["rule"] for p in self.cfg.get("pair_rules", []) + self._extra_rules}
        self.static: list[StaticBody] = []
        self._build_moving()   # first: the structure reach test uses the moving bodies
        self._build_static()
        from .selfcol import SelfCheck
        self.selfcheck = SelfCheck(self, self.self_exclusions)
        for e in self.scoped_contacts:
            if e.get("leg"):
                self._bound_leg(e)
        if self.checker != "python":
            self.native()  # fail at start-up, not on the first motion, if the native module is missing

    def native(self):
        """The native checker on this twin (built once; it reads the live scene on every call)."""
        if self._native is None:
            from mcore_twin_native import NativeTwin
            self._native = NativeTwin(self, threads=int(os.environ.get("MCORE_ORC_TWIN_THREADS", "0")) or None)
        return self._native

    def shadow_disagree(self, what: str, detail: str) -> None:
        self.shadow_log["disagreements"].append({"call": what, "detail": detail[:2000]})
        log.error("twin shadow: native and Python %s disagree: %s", what, detail[:2000])

    # ------------------------------------------------------------------ static scene
    def _station(self, unit: str) -> str:
        return self.cfg["stations"].get(unit, unit)

    def part_station(self, unit: str, name: str) -> str:
        for pat, station in (self.cfg.get("part_stations", {}).get(unit) or {}).items():
            if fnmatch.fnmatch(name, pat):
                return station
        return self._station(unit)

    def in_reach(self, verts: np.ndarray) -> bool:
        """Reach test (owner direction 2026-12-15): a structure part is checked unless it lies entirely below the deck
        top (shielded by the deck plates, which are checked) or entirely outside the reach cylinder of every moving
        body (radius about the J1 axis and height range over 4000 random joint vectors with the fork, wafer and
        docking tool) grown by `structure.reach_margin`."""
        deck = float(self.cfg["walls"]["deck_z"])
        if float(verts[:, 2].max()) < deck - 1.0:  # under the deck plates (which are checked)
            return False
        r_max, z_lo, z_hi = self.reach()
        m = float((self.cfg.get("structure") or {}).get("reach_margin", 30.0))
        cx, cy = K.MOUNT.x * 1000.0, K.MOUNT.y * 1000.0
        lo, hi = verts.min(0), verts.max(0)
        dx = max(lo[0] - cx, 0.0, cx - hi[0])
        dy = max(lo[1] - cy, 0.0, cy - hi[1])
        if (dx * dx + dy * dy) ** 0.5 > r_max + m:
            return False
        return not (lo[2] > z_hi + m or hi[2] < z_lo - m)

    def reach(self) -> tuple[float, float, float]:
        if getattr(self, "_reach", None) is None and _REACH:
            self._reach = _REACH[0]
        if getattr(self, "_reach", None) is None:
            rng = np.random.default_rng(0)
            lo, hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
            cx, cy = K.MOUNT.x * 1000.0, K.MOUNT.y * 1000.0
            r_max, z_lo, z_hi = 0.0, 1e9, -1e9
            for _ in range(4000):
                q = list(rng.uniform(lo, hi))
                for tool, wafer in (("fork", True), ("docking", False)):
                    for body, m in self.placed_moving(q, tool, wafer):
                        av = body.aabb_verts if body.aabb_verts is not None else body.local_verts
                        w = av @ m[:3, :3].T + m[:3, 3]
                        r_max = max(r_max, float(np.max(np.hypot(w[:, 0] - cx, w[:, 1] - cy))))
                        z_lo, z_hi = min(z_lo, float(w[:, 2].min())), max(z_hi, float(w[:, 2].max()))
            self._reach = (r_max, z_lo, z_hi)
            _REACH.append(self._reach)  # the moving bodies are the same for every twin in the process
        return self._reach

    def _build_static(self) -> None:
        ignore = set(self.cfg.get("ignore", []))
        ign_parts = self.cfg.get("ignore_parts", {})
        st = self.cfg.get("structure") or {}
        mount = {pt for mc in st.get("mount_contact", []) for pt in mc["parts"]}
        arts = self.cfg.get("articulations", {})
        groups: dict[str, list] = {}
        self.out_of_reach: list[str] = []
        from .geometry import Part, box
        from .keepout import boxes_from_config
        keepout = []   # MCORE-168: detector keep-out boxes, static bodies of group KEEPOUT (rule 0, the margin is in the box)
        for kb in boxes_from_config(self.cfg):
            v, f = box(kb.lo, kb.hi)
            keepout.append(Part("SW-ORC-KEEPOUT", f"keep-out {kb.name}", v, f, 0.0, "config"))
        for p in [*self.geo.parts, *keepout]:
            if p.unit in ignore or any(fnmatch.fnmatch(p.name, x) for x in ign_parts.get(p.unit, [])):
                continue
            key = p.unit
            if self.part_station(p.unit, p.name) in st.get("rules", {}):
                if not self.in_reach(p.verts):
                    self.out_of_reach.append(f"{p.unit}/{p.name}")
                    continue
                key = f"{p.unit}|{'mount' if p.name in mount else 'part'}:{p.name}"  # structure: one body per part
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
            self.static.append(StaticBody(key, unit, self.part_station(unit, parts[0].name), v, f, names,
                                          max(p.deviation for p in parts), obj, v.min(0), v.max(0),
                                          np.array(seat, bool), key.split("|")[1] if "|" in key else None,
                                          component_reps(v, f)))
            pdev: dict = {}
            for p in parts:
                pdev[p.name] = max(pdev.get(p.name, 0.0), float(p.deviation))
            self.static[-1].part_devs = pdev
        # Precompute vectorized AABB tables and per-body flags for fast pose/path checks.
        srules = st.get("rules", {})
        self._srules = srules
        self._struct_max_rule = float(max(srules.values())) if srules else 0.0
        self._static_lo = np.array([sb.lo for sb in self.static], float) if self.static else np.zeros((0, 3))
        self._static_hi = np.array([sb.hi for sb in self.static], float) if self.static else np.zeros((0, 3))
        self._is_structure = [sb.station in srules for sb in self.static]
        self._struct_idx = [i for i, flag in enumerate(self._is_structure) if flag]
        self._static_art_idx: dict[str, list[int]] = {}
        for i, sb in enumerate(self.static):
            if sb.articulation is not None:
                self._static_art_idx.setdefault(sb.articulation, []).append(i)
        self._is_cradle_arr = [self._is_cradle(sb) for sb in self.static]
        self._is_mount_arr = ["|mount:" in sb.key for sb in self.static]
        self._static_part = [sb.key.split(":", 1)[1] if ":" in sb.key else "" for sb in self.static]
        self._mount_contact_set = {(b, pt) for mc in st.get("mount_contact", [])
                                   for b in mc["bodies"] for pt in mc["parts"]}
        self._overhead_art = [bool(arts.get(sb.articulation or "", {}).get("overhead")) for sb in self.static]

    def articulation_matrix(self, key: str, value: float, body: StaticBody) -> np.ndarray:
        a = self.cfg["articulations"][key]
        m = np.eye(4)
        if "translate" in a:
            m[:3, 3] = np.asarray(a["translate"], float) * value
        if "rotate_y_deg" in a:
            ang = math.radians(a["rotate_y_deg"] * value)
            c, s = math.cos(ang), math.sin(ang)
            piv = np.array([hinge_x(a, body.verts), 0.0, float(a.get("hinge_z", body.verts[:, 2].max()))])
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
        rack; dock EMPTY -> no PRS-T1S). Also records the tool on the flange (its own rack slot is a slow zone)."""
        self.absent = {tu["unit"] for name, tu in self.cfg.get("tool_units", {}).items()
                       if tool_locations.get(name) != tu["at"]}
        self.flange_tool_name = next((n for n, at in tool_locations.items() if at == "FLANGE"), None)

    # ------------------------------------------------------------------ slow zones on transits (MCORE-266, Q18)
    # The park-cradle approach and the rack docking approach at the flange tool's own slot are slow zones (coordinator
    # 2026-12-21): the arm runs them at <= 100 mm/s with the settle integral, after a lead-in rest at the zone entry
    # (Cell.move_transit), and plan mode checks those samples with the slow-zone D (check_path splits at the zone).
    HOME_SLOT: ClassVar[dict[str, int]] = {"scribe": 1, "probe": 2, "dispense": 3, "nozzle": 4, "fork": 5}
    RACK_ZONE_MM = 200.0      # changer interface within this of its own slot's top (the yoke is a long part)
    flange_tool_name: str | None = None
    zone_split = True         # plan mode: check slow-zone runs of a path with the slow-zone D

    def slow_zone_at(self, q_deg, tool: str | None) -> bool:
        """True in the park-cradle approach / fit zone, or with the changer interface within RACK_ZONE_MM of the
        flange tool's own rack slot."""
        if self.cradle_zone(q_deg) is not None:
            return True
        slot = self.HOME_SLOT.get(self.flange_tool_name or "")
        if slot is None or tool is None:
            return False
        from .. import poses as P
        (x, y), zt, _ = P.RACK[slot]
        p = K.tcp(K.rad(list(q_deg)), K.tool_model("none"))[0] * 1000.0
        return float(np.linalg.norm(p - np.array([x, y, zt], float))) <= self.RACK_ZONE_MM

    def set_articulation(self, key: str, value: float) -> None:
        """0 = closed (as exported), 1 = open. Lids follow the live lid read-back (SW-ORC-R30)."""
        self.articulation_values[key] = float(value)
        for idx in self._static_art_idx.get(key, ()):
            b = self.static[idx]
            m = self.articulation_matrix(key, value, b)
            b.obj.setTransform(_rot(m[:3, :3], m[:3, 3]))
            b.pose = m
            w = b.verts @ m[:3, :3].T + m[:3, 3]
            b.lo, b.hi = w.min(0), w.max(0)
            self._static_lo[idx] = b.lo
            self._static_hi[idx] = b.hi

    # ------------------------------------------------------------------ moving bodies
    def _build_moving(self) -> None:
        pts = K.link_points()
        lm = linkmodel.load()
        self.links: list[MovingBody] = []
        for i in range(1, 7):
            ln = K.LINK_NAMES[i]
            P = pts[ln]
            # check hull (MCORE-271): convex hull of the point model's icospheres and the vendor mesh vertices, so a
            # hull distance minus the vendor deviation bounds both models from below (linkmodel.py). It replaced a
            # hull grown radially from the centroid, which enclosed neither.
            v, f = lm[f"{ln}::hull_v"].astype(float), lm[f"{ln}::hull_f"].astype(np.int64)
            self.links.append(MovingBody(ln, "link", _bvh(v, f), v, 0.0, _spheres(P), f))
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
        parts = {"fork": [cyl(30.0, 0.0, atc)], "none": [cyl(30.0, 0.0, atc, Rft)],
                 "docking": [cyl(30.0, 0.0, atc, Rft), cyl(20.0, atc, atc + 90.0, Rft)]}
        self.neck = fork_body()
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

    def _placed_with_frames(self, q_deg, tool: str | None, wafer: bool) -> tuple[list[np.ndarray], list[tuple[MovingBody, np.ndarray]]]:
        """Compute FK frames once and return (fr, placed_moving) for joint angles q (degrees)."""
        q = K.rad(q_deg)
        fr = K.fk_frames(q)
        dz = K.DECK_TOP_Z * 1000.0
        out = []
        for i, body in enumerate(self.links, start=1):
            m = fr[i].copy()
            m[:3, 3] *= 1000.0
            m[2, 3] += dz
            out.append((body, m))
        f = K.flange_from_frames(fr)
        fl = f.copy()
        fl[:3, 3] *= 1000.0
        fl[2, 3] += dz
        tname = "fork" if tool == "fork" else ("none" if tool in (None, "none") else "docking")
        out.append((self.tools[tname], fl))
        if tool == "fork":
            out.append((self.neck, fl))
            tcp, R = K.tcp_from_flange(f, K.TOOLS["fork"])
            # the ARM-WEE paddle frame, rigid on the flange (MCORE-266 Step 0b; it was drawn level at the TCP with
            # the heading of the flange axis, which is Fp only in the hand-off orientation and spins near vertical)
            mp = np.eye(4)
            mp[:3, :3] = R @ K.R_FLANGE_PADDLE
            mp[0, 3] = tcp[0] * 1000.0
            mp[1, 3] = tcp[1] * 1000.0
            mp[2, 3] = tcp[2] * 1000.0 + dz
            out.append((self.tines, mp))
            if wafer:
                out.append((self.wafer, mp))
        return fr, out

    def placed_moving(self, q_deg, tool: str | None, wafer: bool) -> list[tuple[MovingBody, np.ndarray]]:
        """Moving bodies with their 4x4 bench-frame transforms for joint angles q (degrees)."""
        return self._placed_with_frames(q_deg, tool, wafer)[1]

    def _bound_leg(self, e: dict) -> None:
        """PM decisions 2026-12-15: along a named fixed leg the excused pairs penetrate at most `max_penetration_mm`;
        measured here for every tool state (and with the wafer, which is never excused) and logged; a larger
        penetration refuses to start."""
        e["legs"] = fixed_legs(e["leg"])
        states = ((None, False), ("fork", False), ("docking", False)) if e["leg"] == "park" else \
            (("fork", True), ("fork", False))
        worst, where = 1e9, None
        self._scoped_off = True
        try:
            for inner, outer in e["legs"]:
                for tool, wafer in states:
                    for qd in sample_path([inner, outer], tool):
                        for v in self.check_pose(qd, tool, wafer).violations:
                            if v.a in e["bodies"] and v.b_part in e["parts"] and v.distance_mm < worst:
                                worst, where = v.distance_mm, (tool, v.a, v.b_part, [round(x, 1) for x in qd])
        finally:
            self._scoped_off = False
        e["measured_worst_mm"] = round(worst, 2)
        msg = (f"twin exclusion '{e['name']}': worst on the {e['leg']} leg {worst:.2f} mm "
               f"(bound -{e['max_penetration_mm']} mm) at {where}")
        self.geo.warnings.append(msg)
        log.info(msg)
        if worst < -e["max_penetration_mm"]:
            raise ValueError(msg + ": penetration beyond the bound; the allowance does not excuse it")

    def _near_structure(self, blo: np.ndarray, bhi: np.ndarray, extra: float) -> set[int]:
        """Indices (into self.static) of structure bodies whose AABB is within the largest structure rule + extra of
        the moving body's AABB; the others cannot violate any structure rule (one vectorized test, no rule lookup)."""
        if not self._struct_idx:
            return set()
        idx = self._struct_idx
        diff = np.maximum(np.maximum(self._static_lo[idx] - bhi, blo - self._static_hi[idx]), 0.0)
        gap = np.sqrt((diff * diff).sum(axis=1))
        lim = self._struct_max_rule + extra
        return {i for i, g in zip(idx, gap) if g <= lim}

    # ------------------------------------------------------------------ checks
    def _structure_rule(self, body_name: str, sb) -> float | None:
        """Rule for a moving body against a structure part (arm riser and pedestal 10 mm, enclosure 30 mm, deck 10 mm,
        electronics 20 mm; `structure.rules`); None = the named designed mount contact or a named provisional
        allowance (not checked)."""
        a = self.cfg.get("structure") or {}
        part = sb.key.split(":", 1)[1] if ":" in sb.key else ""
        if "|mount:" in sb.key and any(body_name in mc["bodies"] and part in mc["parts"] for mc in a.get("mount_contact", [])):
            return None
        cr = a.get("cradle")
        if cr and self._q_now is not None and any(fnmatch.fnmatch(part, x) for x in cr["parts"]):
            zone = self.cradle_zone(self._q_now)
            if zone == "fit":
                if body_name in (cr.get("seating") or {}).get(part, []):
                    return None  # the seating link on its own head: designed fit (SW-ORC-R37)
                return float(cr["fit_floor"])
            if zone == "approach":
                return float(cr["zone_floor"])
        for c in self.scoped_contacts:
            if body_name not in c["bodies"] or part not in c["parts"] or self._scoped_off:
                continue
            if c.get("leg") and self._q_now is not None and any(on_leg(self._q_now, a, b) for a, b in c["legs"]):
                return None  # on the named fixed leg (park exit / CTS staging; bounded, simulation only, logged)
            if c.get("anchor") == "leg":
                continue
            if c.get("station") and self._handoff_now == c["station"]:
                return None  # on the station's taught hand-off segment (named, simulation only, logged)
            if self._q_now is not None and len(c["anchors"]) and float(np.min(np.max(np.abs(
                    c["anchors"] - np.asarray(self._q_now, float)), axis=1))) <= c["near_deg"]:
                return None  # within near_deg of an anchor pose (park, or a hand-off segment end)
        return float(a["rules"][sb.station])

    def _is_cradle(self, sb) -> bool:
        cr = (self.cfg.get("structure") or {}).get("cradle")
        part = sb.key.split(":", 1)[1] if ":" in sb.key else ""
        return bool(cr) and any(fnmatch.fnmatch(part, x) for x in cr["parts"])

    def vendor_dev(self, body) -> float:
        """Decimation deviation of a link's vendor mesh (selfcol), 0 for tools and the wafer: subtracted from the
        link's check-hull, wall and deck distances (the true link surface lies within it, MCORE-271)."""
        return float(self.selfcheck.links[body.name][1]) if body.kind == "link" else 0.0

    def link_value(self, body, m, sb, tf, dh: float, is_cradle: bool, memo=None):
        """The twin's distance for a link and a static body (MCORE-271), after the check-hull distance ``dh`` (raw)
        failed its rule: the point model (spheres) and the vendor mesh are both measured; at the park cradle the
        vendor mesh alone decides (SW-ORC-R37 exact floor), elsewhere the smaller of the two. Returns
        (distance minus deviations, fcl result of the deciding model)."""
        req = fcl.DistanceRequest()
        rs = fcl.DistanceResult()
        ds = float(fcl.distance(fcl.CollisionObject(body.fine, tf), sb.obj, req, rs)) - sb.deviation
        ds = self.static_part_refine(body.fine, tf, sb, ds, 0.0)   # A1
        dv, rv = self._vendor_distance(body.name, m, sb)
        if is_cradle or dv <= ds:
            return dv, rv
        return ds, rs

    def self_margin_table(self) -> dict:
        """The planner's per-pair self margin over the self rule (coordinator 2026-12-22): in plan mode with the clearance
        table each pair's need (base + its measured relative D over every speed class, as a transit), else the plain
        plan margin; near pairs (selfcol.NEAR_PAIRS) 0, contact only. Cached per plan state."""
        from .selfcol import LINKS, NEAR_PAIRS, TOOL_BODIES
        pc = self.plan_clearance() if self._tilt_plan > 0 else None
        key = (pc is not None, id(pc), self.PLAN_MARGIN)
        hit = getattr(self, "_self_margin_cache", None)
        if hit is not None and hit[0] == key:
            return hit[1]
        names = list(LINKS) + list(TOOL_BODIES)
        tbl = {}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                fs = frozenset((a, b))
                if fs in NEAR_PAIRS:
                    tbl[fs] = 0.0
                elif pc is None:
                    tbl[fs] = float(self.PLAN_MARGIN)
                else:
                    tbl[fs] = max(float(self.PLAN_MARGIN),
                                  self.clearance_need_mm(PairResult(a, "SELF", b, 0.0, 0.0, "ok"), None))
        self._self_margin_cache = (key, tbl)
        return tbl

    def refine_extra(self) -> float:
        """How far above its rule a static distance can still decide a check: 0 outside plan mode, else the clearance
        table's largest need over the rule (base + the largest D). A1 re-measures a fork or tool distance per part
        only below rule + this (the same in the native checker, ``Model.refine_extra``)."""
        if self._tilt_plan <= 0:
            return 0.0
        pc = self.plan_clearance()
        if not pc:
            return 0.0
        vals = [float(v) for row in (pc.get("body_mm") or {}).values() for v in row.values()]
        vals += [float(v) for v in (pc.get("slow_zone_mm") or {}).values()]
        return float(pc["base_mm"]) + max(vals + [0.0])

    def part_arrays(self, sb) -> list:
        """A1: per part of a static body (grouped by name): (vertices, faces, its own deviation), static frame. Empty
        when every part has the body's deviation (nothing to gain). The native checker gets the same list."""
        hit = getattr(sb, "_part_arrays", None)
        if hit is not None:
            return hit
        out = []
        devs = sb.part_devs or {}
        if devs and min(devs.values()) < sb.deviation - 1e-9:
            names = np.asarray(sb.part_of_face)
            F = np.asarray(sb.faces)
            for name in sorted(devs):
                fm = F[names == name]
                if not len(fm):
                    continue
                vi = np.unique(fm)
                remap = np.full(len(sb.verts), -1, np.int64)
                remap[vi] = np.arange(len(vi))
                out.append((np.ascontiguousarray(np.asarray(sb.verts, float)[vi]), remap[fm], float(devs[name])))
        sb._part_arrays = out
        return out

    def _part_bvhs(self, sb) -> list:
        hit = getattr(sb, "_parts_cache", None)
        if hit is None:
            hit = sb._parts_cache = [(_bvh(v, f), dev) for v, f, dev in self.part_arrays(sb)]
        return hit

    def static_part_refine(self, geom, tf, sb, d_cons: float, extra: float) -> float:
        """A1 (MCORE-266): a static distance less the body's largest part deviation (``d_cons``), re-measured per part
        with each part's own deviation when it is below ``selfcol.REFINE_MM`` and positive; the minimum over the
        parts. Never below ``d_cons``: a part's distance is at least the body's and its deviation at most the body's.
        ``extra`` = the moving body's own deviation."""
        from .selfcol import REFINE_MM
        if not (0.0 < d_cons < REFINE_MM):
            return d_cons
        parts = self._part_bvhs(sb)
        if not parts:
            return d_cons
        st = sb.obj.getTransform()
        o = fcl.CollisionObject(geom, tf)
        best = math.inf
        for bvh, dev in parts:
            d = float(fcl.distance(o, fcl.CollisionObject(bvh, st), fcl.DistanceRequest(), fcl.DistanceResult()))
            best = min(best, d - dev - extra)
        return max(d_cons, best)

    def _vendor_distance(self, link: str, m, sb) -> tuple[float, fcl.DistanceResult]:
        """Distance from the vendor B601-DM link mesh to a static body, less the part's deviation: the decimated mesh
        less its rigorous Hausdorff bound, re-measured on the full-resolution mesh below ``REFINE_MM`` when the vendor
        cache is present (L1b). Used for the cradle floors and ``link_value``."""
        from .selfcol import REFINE_MM, full_links
        bvh, dev = self.selfcheck.links[link][:2]
        r = fcl.DistanceResult()
        tf = _rot(m[:3, :3], m[:3, 3])
        d = float(fcl.distance(fcl.CollisionObject(bvh, tf), sb.obj, fcl.DistanceRequest(), r)) - dev - sb.deviation
        full = full_links().get(link)
        if full is not None and d < REFINE_MM:   # L1b: the full-resolution vendor mesh, deviation 0
            r = fcl.DistanceResult()
            d = float(fcl.distance(fcl.CollisionObject(full, tf), sb.obj, fcl.DistanceRequest(), r)) - sb.deviation
            d = self.static_part_refine(full, tf, sb, d, 0.0)          # A1: each static part with its own bound
        else:
            d = self.static_part_refine(bvh, tf, sb, d, dev)
        return d, r

    CRADLE_NEAR_MM = 12.0    # a moving body's box this close to a cradle part's box: the cradle rules may apply

    def cradle_near(self, q_deg) -> bool:
        """True where the cradle rules (pose-dependent floors, the vendor-mesh link distance) can change a check:
        inside the fit or approach zone, or any moving body's box within the ARM rule + 2 mm of a cradle part's box.
        The native checker hands such queries to this module (its rules are per pair, not per pose)."""
        cr = (self.cfg.get("structure") or {}).get("cradle")
        if not cr:
            return False
        if self.cradle_zone(q_deg) is not None:
            return True
        if getattr(self, "_cradle_box", None) is None:
            boxes = [(sb.lo, sb.hi) for sb in self.static if self._is_cradle(sb)]
            self._cradle_box = (np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)) if boxes else ()
        if not self._cradle_box:
            return False
        lo, hi = self._cradle_box
        _fr, placed = self._placed_with_frames(q_deg, "fork", True)
        # Also include the docking tool body at the same flange frame (placed[6][1]).
        fl = placed[6][1]
        for body, m in (*placed, (self.tools["docking"], fl)):
            av = body.aabb_verts if body.aabb_verts is not None else body.local_verts
            w = av @ m[:3, :3].T + m[:3, 3]
            wlo, whi = w.min(0), w.max(0)
            gx = max(lo[0] - whi[0], wlo[0] - hi[0], 0.0)
            gy = max(lo[1] - whi[1], wlo[1] - hi[1], 0.0)
            gz = max(lo[2] - whi[2], wlo[2] - hi[2], 0.0)
            if gx * gx + gy * gy + gz * gz <= self.CRADLE_NEAR_MM * self.CRADLE_NEAR_MM:
                return True
        return False

    def cradle_zone(self, q_deg) -> str | None:
        """'fit' at park (within 0.5 deg) and on the fixed leg park <-> PARK_EXIT; 'approach' inside the cradle
        approach zone (flange within zone_mm of its PARK_EXIT position, J1 within 15 deg of park); else None."""
        cr = (self.cfg.get("structure") or {}).get("cradle")
        if not cr:
            return None
        q = np.asarray(q_deg, float)
        park, exit_ = np.asarray(K.PARK_DEG, float), np.asarray(K.PARK_EXIT_DEG, float)
        from .exclusions import on_leg
        if float(np.max(np.abs(q - park))) <= 0.5 or on_leg(q, park, exit_, tol_deg=0.05):
            return "fit"
        if abs(q[0] - park[0]) > 15.0:
            return None
        if getattr(self, "_exit_flange", None) is None:
            self._exit_flange = K.flange(K.rad(list(exit_)))[:3, 3] * 1000.0
        f = K.flange(K.rad(list(q)))[:3, 3] * 1000.0
        return "approach" if float(np.linalg.norm(f - self._exit_flange)) <= float(cr["zone_mm"]) else None

    # mm added to every rule in the planner's test, so planned paths pass the full check: twin.yaml
    # rules.plan_margin_mm (set in __init__; the native planner reads the same value, MCORE-273)
    PLAN_MARGIN: float

    def pose_ok(self, q_deg, tool: str | None = None, wafer: bool = False, own_station=None) -> bool:
        """Fast yes/no for the planner: every pair rule + the planner margin met (early exit on the first failure).
        The margin is PLAN_MARGIN, and in plan mode with the clearance table PLAN_MARGIN + the largest tracking
        displacement of the motion's speed class (`rrt_margin_mm`). Joint margin keeps JOINT_PLAN_MARGIN_DEG above
        `rules.joint_margin_deg` (MCORE-268)."""
        pm = self.rrt_margin_mm()
        if K.joint_margin_deg(K.rad(q_deg)) < self.rules["joint_margin_deg"] + self.JOINT_PLAN_MARGIN_DEG:
            return False
        bound = self.tilt_bound_deg()
        if bound is not None and wafer and tool == "fork" and \
                self.paddle_tilt_deg(q_deg) > bound - self.TILT_PLAN_MARGIN_DEG:
            return False
        fr, placed = self._placed_with_frames(q_deg, tool, wafer)
        # self pairs: each at its own need (Twin.self_margin_table: in plan mode with the table, base + its measured
        # relative D; near pairs 0), so planned paths meet the whole-path check (native pose_ok: Model.self_margins)
        if not self.selfcheck.ok(q_deg, tool, wafer, margin=self.self_margin_table(), precomputed=(fr, placed)):
            return False
        self._q_now = q_deg
        self._handoff_now = None   # the planner never plans a hand-off segment
        r = self.rules
        req = fcl.DistanceRequest()
        wl = self.cfg["walls"]
        owns_set = set(_owns(own_station))
        near_lim = self._struct_max_rule + pm + 1.0
        static_lo, static_hi = self._static_lo, self._static_hi
        is_struct = self._is_structure
        is_cradle_arr = self._is_cradle_arr
        overhead_art = self._overhead_art
        absent = self.absent
        art_vals = self.articulation_values
        pair_rules = self.pair_rules
        for body, m in placed:
            av = body.aabb_verts if body.aabb_verts is not None else body.local_verts
            w = av @ m[:3, :3].T + m[:3, 3]
            blo, bhi = w.min(0), w.max(0)
            vdev = self.vendor_dev(body)
            if min(blo[0] - wl["x"][0], wl["x"][1] - bhi[0], blo[1] - wl["y"][0], wl["y"][1] - bhi[1],
                   wl["roof_z"] - bhi[2]) - vdev < r["arm_walls"] + pm:
                return False
            if body.kind == "link" and body.name != "link1" and \
                    float(blo[2] - wl["deck_z"]) - vdev < r["arm_deck"] + pm:
                return False
            obj = None
            hull_obj = None
            tf = None
            diff = np.maximum(np.maximum(static_lo - bhi, blo - static_hi), 0.0)
            gaps = np.sqrt((diff * diff).sum(axis=1))
            for i, sb in enumerate(self.static):
                if sb.unit in absent:
                    continue
                gap_d = float(gaps[i])
                if is_struct[i] and gap_d > near_lim:
                    continue
                own = sb.station in owns_set
                if body.kind == "link":
                    rule = r["arm_own_station"] if own else r["arm_other_station"]
                elif own:
                    lid = overhead_art[i] and art_vals.get(sb.articulation, 0) > 0.5
                    rule = r["tool_raised_lid"] if lid else r["tool_own_station"]
                else:
                    rule = r["tool_other_station"]
                rule = pair_rules.get((body.name, sb.key), pair_rules.get((body.name, sb.unit), rule))
                if is_struct[i]:
                    ar = self._structure_rule(body.name, sb)
                    if ar is None:
                        continue
                    rule = ar
                rule += pm
                if gap_d > rule + 1.0 + vdev:
                    continue
                if tf is None:
                    tf = _rot(m[:3, :3], m[:3, 3])
                if body.kind == "link":   # check hull, then the point model and the vendor mesh (MCORE-271)
                    if obj is None:
                        obj = fcl.CollisionObject(body.geom, tf)
                    dh = float(fcl.distance(obj, sb.obj, req, fcl.DistanceResult()))
                    if dh > 0 and inside_hull(body.planes, m, sb.reps_world()):
                        dh = 0.0   # a part inside the check hull: the hull is no bound (MCORE-266 0b)
                    if dh - sb.deviation - vdev >= rule:
                        continue
                    if self.link_value(body, m, sb, tf, dh, is_cradle_arr[i])[0] < rule:
                        return False
                    continue
                if body.hull_geom is not None:
                    if hull_obj is None:
                        hull_obj = fcl.CollisionObject(body.hull_geom, tf)
                    dh = fcl.distance(hull_obj, sb.obj, req, fcl.DistanceResult())
                    if dh > 0 and inside_hull(body.planes, m, sb.reps_world()):
                        dh = 0.0
                    if dh - body.deviation - sb.deviation >= rule:
                        continue
                if obj is None:
                    obj = fcl.CollisionObject(body.geom, tf)
                d = fcl.distance(obj, sb.obj, req, fcl.DistanceResult())
                d -= body.deviation   # the moving body's own tessellation bound (the ARM-WEE fork mesh; 0 for the rest)
                if d - sb.deviation < rule and body.fine is not None:
                    d = fcl.distance(fcl.CollisionObject(body.fine, tf), sb.obj, req,
                                     fcl.DistanceResult())
                if d - sb.deviation < rule and body.kind == "link" and is_cradle_arr[i]:
                    d = self._vendor_distance(body.name, m, sb)[0] + sb.deviation   # exact link mesh (R37 floor)
                if d - sb.deviation < rule:
                    return False
        return True

    POSE_CACHE_MAX = 50_000

    def check_pose(self, q_deg, tool: str | None = None, wafer: bool = False, own_station: str | None = None,
                   contact_ok: bool = False) -> CheckResult:
        """`_check_pose`, memoized on everything its result depends on: the pose and its arguments, the tools absent
        from the scene and the articulation values. A dry run checks the same samples several times (a stored leg,
        the whole transit, the fixed-leg wrapper); the result is identical, so it is computed once."""
        own = tuple(own_station) if isinstance(own_station, (list, tuple)) else own_station
        key = (tuple(float(v) for v in q_deg), tool, bool(wafer), own, contact_ok, frozenset(self.absent),
               tuple(sorted(self.articulation_values.items())), self._scoped_off)
        cache = self.__dict__.setdefault("_pose_cache", {})
        hit = cache.get(key)
        if hit is None:
            hit = self._check_pose(q_deg, tool, wafer, own_station, contact_ok)
            if len(cache) >= self.POSE_CACHE_MAX:
                cache.clear()
            cache[key] = hit
        return self._with_joint_margin(
            self._with_tilt(CheckResult(ok=hit.ok, status=hit.status, min_by_pair=list(hit.min_by_pair),
                                        violations=list(hit.violations), joint_margin_deg=hit.joint_margin_deg,
                                        messages=list(hit.messages)), [q_deg], tool, wafer)
        )

    def _check_pose(self, q_deg, tool: str | None = None, wafer: bool = False, own_station: str | None = None,
                    contact_ok: bool = False, best: dict[tuple[str, str], float] | None = None) -> CheckResult:
        """All pair rules at one pose. `own_station` = the station this move serves (its 10 mm / 3 mm rules);
        `contact_ok` = designed contact at the seat (wafer/paddle with the seat parts, tool with the cradle).
        When `best` is supplied by `_check_path`, pairs whose lower bound cannot beat the path minimum so far
        are skipped (exact same path result; non-excusable, non-cradle pairs only)."""
        self._q_now = q_deg
        self._handoff_now = own_station if contact_ok and isinstance(own_station, str) else None
        r = self.rules
        res = CheckResult(True, "ok", joint_margin_deg=K.joint_margin_deg(K.rad(q_deg)))
        mins: dict[tuple[str, str], PairResult] = {}
        req = fcl.DistanceRequest(enable_nearest_points=False)
        owns_set = set(_owns(own_station))
        wl = self.cfg["walls"]
        near_lim = self._struct_max_rule + 25.0
        static_lo, static_hi = self._static_lo, self._static_hi
        is_struct = self._is_structure
        is_cradle_arr = self._is_cradle_arr
        overhead_art = self._overhead_art
        absent = self.absent
        art_vals = self.articulation_values
        pair_rules = self.pair_rules
        has_scoped = bool(self.scoped_contacts)
        dist_memo = self.__dict__.setdefault("_dist_memo", {})
        if len(dist_memo) >= 500_000:
            dist_memo.clear()
        q_key = tuple(round(float(v), 3) for v in q_deg)
        use_memo = all(abs(float(v) - r) < 1e-9 for v, r in zip(q_deg, q_key))
        fr, placed = self._placed_with_frames(q_deg, tool, wafer)
        for body, m in placed:
            av = body.aabb_verts if body.aabb_verts is not None else body.local_verts
            w = av @ m[:3, :3].T + m[:3, 3]
            blo, bhi = w.min(0), w.max(0)
            tf = None
            obj = None
            hull_obj = None
            diff = np.maximum(np.maximum(static_lo - bhi, blo - static_hi), 0.0)
            gaps = np.sqrt((diff * diff).sum(axis=1))
            for i, sb in enumerate(self.static):
                if sb.unit in absent:
                    continue
                gap_d = float(gaps[i])
                if is_struct[i] and gap_d > near_lim:
                    continue
                own = sb.station in owns_set
                if body.kind == "link":
                    rule = r["arm_own_station"] if own else r["arm_other_station"]
                elif own:
                    lid = overhead_art[i] and art_vals.get(sb.articulation, 0) > 0.5
                    rule = r["tool_raised_lid"] if lid else r["tool_own_station"]
                else:
                    rule = r["tool_other_station"]
                rule = pair_rules.get((body.name, sb.key), pair_rules.get((body.name, sb.unit), rule))
                if is_struct[i]:
                    ar = self._structure_rule(body.name, sb)
                    if ar is None:
                        continue
                    rule = ar
                key = (body.name, sb.key)
                if gap_d > rule + 25.0:
                    # the box gap less both deviations (the static's tessellation, the link's vendor mesh or the
                    # tool's): a lower bound of the exact value, as every other row (MCORE-266; it was the raw gap)
                    bdev = sb.deviation + (self.vendor_dev(body) if body.kind == "link" else body.deviation)
                    pr = PairResult(body.name, sb.key, "", round(gap_d - bdev, 2), rule, "ok", True)
                elif body.kind == "link":
                    bval = best.get(key) if best is not None and not is_cradle_arr[i] and not has_scoped else None
                    pr = self._link_pair(body, m, sb, i, rule, gap_d, bval, q_key if use_memo else None,
                                         art_vals.get(sb.articulation, 0.0) if sb.articulation else None, dist_memo)
                    if pr is None:
                        continue
                else:
                    excusable = own and contact_ok and body.kind != "link" and (
                        body.name in ("wafer", "fork-tines", "fork-neck") or
                        (contact_ok == "tool" and body.name.startswith("tool-") and body.name != "tool-fork"))
                    art_v = art_vals.get(sb.articulation, 0.0) if sb.articulation else None
                    if best is not None and not excusable and not is_cradle_arr[i] and not has_scoped:
                        bval = best.get(key)
                        if bval is not None:
                            u = bval + 0.005 + sb.deviation + body.deviation
                            first = max(u, rule + sb.deviation) if body.fine is not None else u
                            if gap_d >= first:
                                continue
                            if body.hull_geom is not None:
                                hkey = (q_key, body.name, i, art_v, 2) if use_memo else None
                                dh = dist_memo.get(hkey) if hkey is not None else None
                                if dh is None:
                                    if tf is None:
                                        tf = _rot(m[:3, :3], m[:3, 3])
                                    if hull_obj is None:
                                        hull_obj = fcl.CollisionObject(body.hull_geom, tf)
                                    dh = float(fcl.distance(hull_obj, sb.obj, req, fcl.DistanceResult()))
                                    if dh > 0 and inside_hull(body.planes, m, sb.reps_world()):
                                        dh = 0.0   # MCORE-266 0b
                                    if hkey is not None:
                                        dist_memo[hkey] = dh
                                if dh >= first:
                                    continue
                    gkey = (q_key, body.name, i, art_v, 0) if use_memo else None
                    hit = dist_memo.get(gkey) if gkey is not None else None
                    if hit is not None:
                        d, b2 = hit
                    else:
                        if tf is None:
                            tf = _rot(m[:3, :3], m[:3, 3])
                        if obj is None:
                            obj = fcl.CollisionObject(body.geom, tf)
                        dres = fcl.DistanceResult()
                        d = float(fcl.distance(obj, sb.obj, req, dres))
                        b2 = dres.b2
                        if gkey is not None:
                            dist_memo[gkey] = (d, b2)
                    if body.fine is not None and d - sb.deviation < rule:  # refine with the point model
                        fkey = (q_key, body.name, i, art_v, 1) if use_memo else None
                        fhit = dist_memo.get(fkey) if fkey is not None else None
                        if fhit is not None:
                            d, b2 = fhit
                        else:
                            if tf is None:
                                tf = _rot(m[:3, :3], m[:3, 3])
                            dres = fcl.DistanceResult()
                            d = float(fcl.distance(fcl.CollisionObject(body.fine, tf), sb.obj, req, dres))
                            b2 = dres.b2
                            if fkey is not None:
                                dist_memo[fkey] = (d, b2)
                    part = sb.part_of_face[b2] if 0 <= b2 < len(sb.part_of_face) else ""
                    seat = 0 <= b2 < len(sb.seat_faces) and bool(sb.seat_faces[b2])
                    fork_seat = seat and bool(fork_seat_faces(sb)[b2])
                    d_cons = d - sb.deviation - body.deviation
                    if d > 0 and body.kind != "link" and d_cons < rule + self.refine_extra():   # A1: per part
                        if tf is None:
                            tf = _rot(m[:3, :3], m[:3, 3])
                        d_cons = self.static_part_refine(body.fine if body.fine is not None else body.geom, tf, sb,
                                                         d_cons, body.deviation)
                    if d_cons < rule and body.kind == "link" and is_cradle_arr[i]:
                        # the cradle floor is on exact geometry (SW-ORC-R37): the vendor link mesh, its decimation
                        # deviation subtracted, replaces the point model against the cradle parts
                        d_cons, vres = self._vendor_distance(body.name, m, sb)
                        d = d_cons + sb.deviation
                        b2 = vres.b2
                        part = sb.part_of_face[b2] if 0 <= b2 < len(sb.part_of_face) else part
                    if d <= 0:
                        # In contact. Where the contact may be excused as a designed seat fit, look at every contacting
                        # triangle: the excuse holds only if all of them are seat faces (MCORE-249: with one contact,
                        # a seat triangle could hide the tines 0.91 mm into the CTS spindle shaft). The part named is
                        # the first non-seat triangle, else the first contact.
                        if tf is None:
                            tf = _rot(m[:3, :3], m[:3, 3])
                        if obj is None and body.fine is None:
                            obj = fcl.CollisionObject(body.geom, tf)
                        cres = fcl.CollisionResult()
                        fcl.collide(fcl.CollisionObject(body.fine, tf) if body.fine is not None
                                    else obj, sb.obj, fcl.CollisionRequest(
                                        num_max_contacts=len(sb.seat_faces) if excusable else 1, enable_contact=True),
                                    cres)
                        if cres.contacts:
                            faces = [c.b2 for c in cres.contacts]
                            is_seat = [0 <= f < len(sb.seat_faces) and bool(sb.seat_faces[f]) for f in faces]
                            f = next((f for f, ok in zip(faces, is_seat) if not ok), faces[0])
                            part = sb.part_of_face[f] if 0 <= f < len(sb.part_of_face) else part
                            seat = all(is_seat)
                            ffs = fork_seat_faces(sb)
                            fork_seat = seat and all(bool(ffs[f]) for f in faces)
                        d_cons = min(d_cons, 0.0)
                    if own and contact_ok and body.kind != "link" and seat and body.name in SEAT_BODIES:
                        # designed fit: the wafer on its seat parts anywhere; the fork (neck, tines) only on its fork
                        # seat faces (fork_seat_faces). The fork against any other seat part: rule 0 (MCORE-266, ADR-0025)
                        rule = -math.inf if (body.name == "wafer" or fork_seat) else 0.0
                    elif own and contact_ok == "tool" and body.kind != "link" and body.name.startswith("tool-") and \
                            body.name != "tool-fork":
                        rule = -math.inf  # designed fit: a tool in its cradle or dock
                    status = "red" if d_cons <= 0 and rule > -1e8 else (
                        "amber" if d_cons < rule else "ok")
                    pr = PairResult(body.name, sb.key, part, round(float(d_cons), 2), rule, status)
                if key not in mins or pr.distance_mm < mins[key].distance_mm:
                    mins[key] = pr
            # walls and deck (planes); a link's box is its check hull's, the vendor deviation subtracted (MCORE-271)
            vdev = self.vendor_dev(body)
            dw = min(blo[0] - wl["x"][0], wl["x"][1] - bhi[0], blo[1] - wl["y"][0], wl["y"][1] - bhi[1],
                     wl["roof_z"] - bhi[2]) - vdev
            pr = PairResult(body.name, "walls", "FRM-ENC inner faces", round(float(dw), 2), r["arm_walls"],
                            "ok" if dw >= r["arm_walls"] else ("red" if dw <= 0 else "amber"))
            mins[(body.name, "walls")] = pr
            if body.kind == "link" and body.name != "link1":
                dd = float(blo[2] - wl["deck_z"]) - vdev
                mins[(body.name, "deck")] = PairResult(body.name, "deck", "deck top", round(dd, 2), r["arm_deck"],
                                                       "ok" if dd >= r["arm_deck"] else ("red" if dd <= 0 else "amber"))
        if self.cradle_zone(q_deg) == "fit" and float(np.max(np.abs(np.asarray(q_deg, float) -
                                                                  np.asarray(K.PARK_DEG, float)))) <= 0.5:
            res.messages.append("seated (designed fit)")   # SW-ORC-R37: the parked arm rests on the park cradle
        for p in self.selfcheck.check(q_deg, tool, wafer, precomputed=(fr, placed)):  # arm self-collision (SW-ORC-R37)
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

    def _link_pair(self, body, m, sb, i: int, rule: float, gap_d: float, bval: float | None, q_key, art_v,
                   dist_memo: dict) -> PairResult | None:
        """One link against one static body (MCORE-271). The check hull (point-model icospheres and vendor-mesh
        vertices) minus the vendor deviation bounds both link models from below: where it clears the rule its value
        is the result. Otherwise the point model and the vendor mesh are both measured (``link_value``). ``bval``:
        the path minimum of this pair so far (a sample that cannot go below it is skipped, as the native checker
        does); None = no pruning. Returns None for a skipped sample."""
        vdev = self.vendor_dev(body)
        u = bval + 0.005 if bval is not None else math.inf
        if u < math.inf and gap_d - sb.deviation - vdev >= max(u, rule):
            return None
        tf = _rot(m[:3, :3], m[:3, 3])
        gkey = (q_key, body.name, i, art_v, 0) if q_key is not None else None
        hit = dist_memo.get(gkey) if gkey is not None else None
        if hit is None:
            res = fcl.DistanceResult()
            hit = (float(fcl.distance(fcl.CollisionObject(body.geom, tf), sb.obj,
                                      fcl.DistanceRequest(enable_nearest_points=False), res)), res.b2)
            if hit[0] > 0 and inside_hull(body.planes, m, sb.reps_world()):
                hit = (0.0, hit[1])   # a part inside the check hull: no bound, measure both models (MCORE-266 0b)
            if gkey is not None:
                dist_memo[gkey] = hit
        dh, b2 = hit
        dc = dh - sb.deviation - vdev
        if dc < rule:
            vkey = (q_key, body.name, i, art_v, 3) if q_key is not None else None
            vhit = dist_memo.get(vkey) if vkey is not None else None
            if vhit is None:
                d_, r_ = self.link_value(body, m, sb, tf, dh, self._is_cradle_arr[i])
                vhit = (d_, r_.b2)
                if vkey is not None:
                    dist_memo[vkey] = vhit
            dc, b2 = vhit
        if dc >= u:
            return None
        part = sb.part_of_face[b2] if 0 <= b2 < len(sb.part_of_face) else ""
        if dc <= 0:
            cres = fcl.CollisionResult()
            fcl.collide(fcl.CollisionObject(body.fine, tf), sb.obj,
                        fcl.CollisionRequest(num_max_contacts=1, enable_contact=True), cres)
            if cres.contacts:
                f = cres.contacts[0].b2
                part = sb.part_of_face[f] if 0 <= f < len(sb.part_of_face) else part
            dc = min(dc, 0.0)
        status = "red" if dc <= 0 and rule > -1e8 else ("amber" if dc < rule else "ok")
        return PairResult(body.name, sb.key, part, round(float(dc), 2), rule, status)

    # ------------------------------------------------------------------ paddle tilt & joint margin in plan mode
    TILT_PLAN_MARGIN_DEG = 1.0   # the planner keeps this much below the bound (samples are <= 1 deg per joint apart)
    TILT_PLAN_DENSE_DEG = 0.05   # planner tilt check: dense samples (Chebyshev) between the path samples
    # Planner tracking buffer [deg] added to `rules.joint_margin_deg` (10.0 deg) in plan mode and planner pose/RRT
    # checks (PM-approved 2026-12-29, MCORE-268). Sized from measured tracking error across 10,099 policy + 10,099
    # TOPP-RA Phase 6 episodes (max joint-margin drop 0.4439 deg, max per-joint polyline tracking error 0.5610 deg;
    # production classic timing dipped 0.1815 deg to 9.8365 deg on heldout-rnd-39266-00097). 1.0 deg provides 2.25x
    # margin over max margin drop and 1.78x over max per-joint tracking error; the runtime 10.0 deg rule is unchanged.
    JOINT_PLAN_MARGIN_DEG = 1.0
    _tilt_plan = 0               # > 0 inside Cell.plan_transit: every planned path (direct, candidate, RRT, whole)
    #                              keeps paddle tilt <= bound - TILT_PLAN_MARGIN_DEG on dense samples (MCORE-266 Q15)
    #                              and joint margin >= rules.joint_margin_deg + JOINT_PLAN_MARGIN_DEG (MCORE-268)

    def _with_joint_margin(self, r: CheckResult) -> CheckResult:
        """Add the planner joint-margin tracking buffer inside plan mode (MCORE-268, PM-approved 2026-12-29):
        the runtime rule stays ``rules.joint_margin_deg`` (10.0 deg); in plan mode (``_tilt_plan > 0``) every
        planned path keeps ``joint_margin_deg >= rule + JOINT_PLAN_MARGIN_DEG`` (11.0 deg)."""
        if self._tilt_plan <= 0 or self.JOINT_PLAN_MARGIN_DEG <= 0.0:
            return r
        base = float(self.rules["joint_margin_deg"])
        lim = base + float(self.JOINT_PLAN_MARGIN_DEG)
        if r.joint_margin_deg >= lim or r.joint_margin_deg < base:
            return r
        r.violations = list(r.violations) + [
            PairResult("joints", "limits", "plan joint margin [deg]", round(r.joint_margin_deg, 2), lim, "amber")
        ]
        r.messages = list(r.messages) + [
            f"joint margin {r.joint_margin_deg:.2f}° < {lim}° (planner: rule + tracking buffer)"
        ]
        if r.status == "ok":
            r.status = "amber"
        r.ok = False
        return r

    def tilt_bound_deg(self) -> float | None:
        """`rules.wafer_paddle_tilt_deg` of twin.yaml (owner decision 2026-12-19): the largest paddle tilt from level
        while a wafer is on the fork; None = no bound."""
        v = self.rules.get("wafer_paddle_tilt_deg")
        return None if v is None else float(v)

    @staticmethod
    def paddle_tilt_deg(q_deg) -> float:
        """Angle of the ARM-WEE paddle normal from vertical (the paddle frame is rigid on the flange)."""
        R = K.flange_from_frames(K.fk_frames(K.rad(q_deg)))[:3, :3] @ K.R_FLANGE_PADDLE
        return math.degrees(math.acos(max(-1.0, min(1.0, float(R[2, 2])))))

    def _with_tilt(self, r: CheckResult, samples, tool, wafer) -> CheckResult:
        """Add the paddle tilt rule to a result: a pure function of the joint angles, so the Python and the native
        checker get it from this one place, on the same samples."""
        bound = self.tilt_bound_deg()
        if bound is None or tool != "fork" or not wafer or not samples:
            return r
        plan = self._tilt_plan > 0
        lim = bound - self.TILT_PLAN_MARGIN_DEG if plan else bound
        pts = dense_samples(samples, self.TILT_PLAN_DENSE_DEG) if plan else samples
        tilt = max(self.paddle_tilt_deg(q) for q in pts)
        r.tilt_max_deg = tilt if r.tilt_max_deg is None else max(r.tilt_max_deg, tilt)   # the read-out (MCORE-261)
        if tilt <= lim:
            return r
        r.violations = list(r.violations) + [PairResult("wafer", "paddle-tilt", "paddle tilt from level [deg]",
                                                        round(tilt, 2), lim, "amber")]
        r.messages = list(r.messages) + [f"paddle tilt {tilt:.2f}° > {lim}° with a wafer"
                                         + (" (planner: bound - plan margin, dense samples)" if plan else "")]
        if r.status == "ok":
            r.status = "amber"
        r.ok = False
        return r

    # ------------------------------------------------------------------ plan clearance margin (MCORE-266, SW-ORC Q18)
    # Owner decision 2026-12-21: the ICD-03 / ICD-10 / design 8.3 clearance rules apply to the EXECUTED arm. Inside
    # plan mode (Cell.plan_transit, Cell.validate_plan) the commanded path therefore keeps, for every pair,
    #     d_commanded - rule >= base_mm + D(body, speed class)       (self pairs: D_rel(a, b))
    # D = the measured maximum executed-vs-reference displacement of the body (over its bounding-box corners, an
    # upper bound for its closest-to-obstacle point) under the Isaac Lab DR, per TCP speed class; a self pair takes
    # the measured relative displacement of its two bodies (one's corners in the other's frame)
    # (config/plan_clearance.yaml, written by 02-design/calcs/plan_clearance_margin.py from p4_eval --track-stats).
    # A motion at a speed class takes the largest D over the classes up to its own (a slow motion still has slow
    # steps, and the sag-driven error does not fall with speed); transits (plan_speed_mm_s None) take every class.
    # base_mm = rules.plan_margin_mm (0.5 mm).
    PLAN_CLEARANCE = Path(__file__).resolve().parents[1] / "config" / "plan_clearance.yaml"
    _plan_clear: dict | None = None
    _plan_clear_loaded = False
    plan_speed_mm_s: float | None = None   # the speed class of the motion being planned (None: transit, every class)
    plan_slow_zone = False                 # the segment runs in a hand-off slow zone (integral on): slow_zone_mm

    def plan_clearance(self) -> dict | None:
        """The plan clearance margin table (config/plan_clearance.yaml), None when absent (margin off)."""
        if not self._plan_clear_loaded:
            self._plan_clear = (yaml.safe_load(self.PLAN_CLEARANCE.read_text())
                                if self.PLAN_CLEARANCE.exists() else None)
            self._plan_clear_loaded = True
        return self._plan_clear

    def rrt_margin_mm(self) -> float:
        """The planner's uniform margin for RRT / shortcut poses (pose_ok, the native rrt_connect): PLAN_MARGIN, plus
        in plan mode with the clearance table the largest D over the bodies for the motion's speed class, so RRT paths
        meet the per-body rule of `_with_clearance` (which checks every planned path whole)."""
        if self._tilt_plan <= 0 or self.plan_clearance() is None:
            return self.PLAN_MARGIN
        pc = self.plan_clearance()
        bodies = {b for row in pc["body_mm"].values() for b in row}
        return self.PLAN_MARGIN + max((self.tracking_margin_mm(b, self.plan_speed_mm_s) for b in bodies), default=0.0)

    def tracking_margin_mm(self, body: str, speed_mm_s: float | None = None) -> float:
        """D(body, speed class) [mm]: the largest measured displacement of the body over the speed classes up to the
        motion's (all classes for None). A body without its own row takes the largest of all bodies."""
        pc = self.plan_clearance()
        if self.plan_slow_zone and pc.get("slow_zone_mm"):
            z = pc["slow_zone_mm"]
            return float(z.get(body, max(z.values())))
        names = pc["speed_names"]
        edges = pc["speed_edges_mm_s"]
        top = len(names) - 1 if speed_mm_s is None else next(
            (i for i, e in enumerate(edges) if speed_mm_s <= e), len(names) - 1)
        best = 0.0
        for i in range(top + 1):
            row = pc["body_mm"].get(names[i]) or {}
            v = row.get(body)
            if v is None and row:
                v = max(row.values())
            best = max(best, float(v or 0.0))
        return best

    def pair_margin_mm(self, a: str, b: str, speed_mm_s: float | None = None) -> float | None:
        """The measured relative displacement of two moving bodies (self pair), the largest over the speed classes
        up to the motion's; None when the table has no row for the pair."""
        pc = self.plan_clearance()
        key = "|".join(sorted((a, b)))
        closest = (pc.get("pair_closest_mm") or {}).get(key)   # the lever at the closest point (calcs/self_pair_lever)
        if self.plan_slow_zone and pc.get("slow_zone_pair_mm"):
            v = pc["slow_zone_pair_mm"].get(key)
            return v if closest is None else (closest if v is None else min(v, closest))
        rows = pc.get("pair_mm")
        if not rows:
            return closest
        names, edges = pc["speed_names"], pc["speed_edges_mm_s"]
        top = len(names) - 1 if speed_mm_s is None else next(
            (i for i, e in enumerate(edges) if speed_mm_s <= e), len(names) - 1)
        vals = [rows.get(names[i], {}).get(key) for i in range(top + 1)]
        vals = [v for v in vals if v is not None]
        corner = max(vals) if vals else None
        if closest is None:
            return corner
        return closest if corner is None else min(corner, closest)   # both are upper bounds: the smaller holds

    def clearance_need_mm(self, p: PairResult, speed_mm_s: float | None = None) -> float:
        """base + D(a) for a static pair; for a self pair the measured relative displacement of the two bodies (the
        joints between them only), else D(a) + D(b) as an upper bound; base_link is fixed (D(a)) [mm]."""
        pc = self.plan_clearance()
        if p.b == "SELF":
            if p.b_part == "base_link" or p.a == "base_link":
                d = self.tracking_margin_mm(p.b_part if p.a == "base_link" else p.a, speed_mm_s)
            else:
                d = self.pair_margin_mm(p.a, p.b_part, speed_mm_s)
                if d is None:
                    d = self.tracking_margin_mm(p.a, speed_mm_s) + self.tracking_margin_mm(p.b_part, speed_mm_s)
        else:
            d = self.tracking_margin_mm(p.a, speed_mm_s)
        return float(pc["base_mm"]) + d

    def _with_clearance(self, r: CheckResult, samples=None, tool=None, wafer=False, own_station=None,
                        contact_ok=False) -> CheckResult:
        """Add the plan clearance margin to a result inside plan mode (no-op outside it or without the table). The
        need is a constant per pair, so the path minimum of each pair decides (no extra distance queries)."""
        if self._tilt_plan <= 0 or self.plan_clearance() is None:
            return r
        bad = []
        from .selfcol import NEAR_PAIRS
        for p in r.min_by_pair:
            if p.status != "ok" or p.rule_mm <= -1e8 or p.a == "joints":
                continue
            if p.b == "SELF" and frozenset((p.a, p.b_part)) in NEAR_PAIRS:
                continue   # near pairs: contact only, no plan margin and no D (coordinator 2026-12-22)
            need = self.clearance_need_mm(p, self.plan_speed_mm_s)
            if p.distance_mm - p.rule_mm < need:
                bad.append((p, need))
        if bad and samples is not None:   # the native checker passes its samples lazily (a function)
            qs = samples() if callable(samples) else samples
            bad = self._refine_self_pairs(bad, qs, tool, wafer)
            if bad:
                bad = self._refine_link_pairs(r, bad, qs, tool, wafer)
        if not bad:
            return r
        r.violations = list(r.violations)
        r.messages = list(r.messages)
        for p, need in bad:
            r.violations.append(PairResult(p.a, p.b, f"plan clearance margin ({p.b_part or p.b})",
                                           p.distance_mm, round(p.rule_mm + need, 2), "amber"))
            other = f"{p.b}:{p.b_part}" if p.b == "SELF" and p.b_part else p.b
            r.messages.append(f"plan clearance: {p.a}-{other} {p.distance_mm:.2f} mm < rule {p.rule_mm} + tracking "
                              f"{need:.2f} mm (speed {self.plan_speed_mm_s or 'transit'})")
        if r.status == "ok":
            r.status = "amber"
        r.ok = False
        return r

    def _refine_self_pairs(self, bad, samples, tool, wafer):
        """A self pair below rule + need is re-measured at that need (MCORE-266). The whole-path check runs the self
        check without a margin, so a pair whose hull or coarse bound clears the plain rule keeps that bound row (a
        lower bound, never refined), while the planner (pose_ok, per-pair table) checks the same pair at rule + need
        and reaches the exact vendor-mesh distance. Measured the same way here, the pair's exact minimum over the
        samples decides, so a planned path does not fail the check on a bound (e2e-smoke, pick WIO-CAS slot 1:
        link3-link6 bound 6.03 mm, exact >= 6.74 mm). Pairs still short stay in ``bad`` with that minimum."""
        keep, todo = [], []
        for p, need in bad:
            (todo if p.b == "SELF" and p.b_part else keep).append((p, need))
        if not todo:
            return bad
        tbl = {frozenset((p.a, p.b_part)): need for p, need in todo}
        worst = {}
        for q in samples:
            # the base check's own rows at this sample (cached): a pair clear of rule + need here needs no exact query
            rows0 = self.selfcheck.check(q, tool, wafer)
            if not any(frozenset((s.a, s.b_part)) in tbl and s.distance_mm - s.rule_mm < tbl[frozenset((s.a, s.b_part))]
                       for s in rows0):
                continue
            for s in self.selfcheck.check(q, tool, wafer, margin=tbl):
                k = frozenset((s.a, s.b_part))
                if k in tbl and s.status != "ok" and s.distance_mm < worst.get(k, math.inf):
                    worst[k] = s.distance_mm
        for p, need in todo:
            k = frozenset((p.a, p.b_part))
            if k in worst:
                keep.append((PairResult(p.a, p.b, p.b_part, worst[k], p.rule_mm, p.status, False), need))
        return keep

    def _refine_link_pairs(self, r: CheckResult, bad, samples, tool, wafer):
        """A link-to-static pair below rule + need on its check-hull distance is re-measured with the twin's exact link
        value (``link_value``: the vendor mesh at the park cradle, else the smaller of the point model and the vendor
        mesh), the minimum over the samples. The base check refines a link only when the hull fails the rule; plan
        mode needs the same refinement at rule + need, or the hull bound counts as a miss (MCORE-266). The exact
        value is the minimum over all the samples, not the value at the hull's worst pose (CUR lift, link2 to the
        ARM-INT P08 cradle head: hull 10.14 mm; exact 18.40 mm at that pose but 10.23 mm over the samples). The pair's
        distance in the result becomes the exact one; pairs still short stay in ``bad``."""
        statics = {sb.key: sb for sb in self.static}
        keep = []
        for p, need in bad:
            sb = statics.get(p.b)
            if sb is None or not self._is_link_name(p.a):
                keep.append((p, need))
                continue
            slack, exact = self._exact_link_slack(p.a, sb, samples, tool, wafer, p.rule_mm)
            if not math.isfinite(exact):
                keep.append((p, need))
                continue
            q = PairResult(p.a, p.b, p.b_part, round(exact, 2), p.rule_mm, p.status, p.bound)
            r.min_by_pair = [q if x is p else x for x in r.min_by_pair]
            if slack < need:
                keep.append((q, need))
        return keep

    def _exact_link_slack(self, link: str, sb, samples, tool, wafer, rule_mm: float) -> tuple[float, float]:
        """The smallest exact distance less the pair's rule over the samples, and the exact distance there. A
        structure part's rule depends on the pose (``_structure_rule``: the park cradle's fit and approach floors,
        the seated link on its own head, named scoped contacts), so each sample takes its own rule, and samples
        where the base check skips the pair do not count. The park exit shows why: link6 rests on its P09 cradle head
        at park (-0.30 mm exact, a designed fit the base check skips) and that sample is not a miss of the approach
        floor (MCORE-266)."""
        i = next((k for k, s in enumerate(self.static) if s is sb), None)
        struct = i is not None and bool(self._is_structure[i])
        cradle = self._is_cradle(sb)
        best, at = math.inf, math.inf
        q_now = self._q_now
        try:
            for q in samples:
                rule = rule_mm
                if struct:
                    self._q_now = q
                    rule = self._structure_rule(link, sb)
                    if rule is None:
                        continue
                for b_, m in self.placed_moving(q, tool, wafer):
                    if b_.name == link:
                        v, _res = self.link_value(b_, m, sb, _rot(m[:3, :3], m[:3, 3]), 0.0, cradle)
                        if float(v) - rule < best:
                            best, at = float(v) - rule, float(v)
        finally:
            self._q_now = q_now
        return best, at

    def exact_link_min(self, link: str, sb, samples, tool, wafer) -> float:
        """The twin's exact distance (``link_value``) of a link to a static body, the minimum over the samples."""
        exact = math.inf
        cradle = self._is_cradle(sb)
        for q in samples:
            for b_, m in self.placed_moving(q, tool, wafer):
                if b_.name == link:
                    v, _res = self.link_value(b_, m, sb, _rot(m[:3, :3], m[:3, 3]), 0.0, cradle)
                    exact = min(exact, float(v))
        return exact

    def _is_link_name(self, name: str) -> bool:
        return name.startswith("link") or name == "base_link"

    def _split_zones(self, path_deg, tool, step_mm, q_start):
        """The path's samples in runs of the same slow-zone flag (neighbouring runs share their boundary sample)."""
        S = sample_path(([q_start] if q_start else []) + list(path_deg), tool, step_mm)
        flags = [self.slow_zone_at(q, tool) for q in S]
        # a zone run takes the samples on both sides of its boundary (the arm stops into a zone entry for the lead-in
        # and leaves it from the zone speed); a free run stops short of them
        runs, i, n = [], 0, len(S)
        while i < n:
            j = i
            while j + 1 < n and flags[j + 1] == flags[i]:
                j += 1
            if flags[i]:
                runs.append((S[max(0, i - 1): min(n, j + 2)], True))
            else:
                a_, b_ = i + (1 if i > 0 else 0), j - (1 if j < n - 1 else 0)
                if b_ >= a_:
                    runs.append((S[a_: b_ + 1], False))
            i = j + 1
        return runs, flags

    @staticmethod
    def _merge(results: list[CheckResult]) -> CheckResult:
        rank = {"ok": 0, "amber": 1, "red": 2}
        worst = max(results, key=lambda r: rank[r.status])
        out = CheckResult(all(r.ok for r in results), worst.status,
                          joint_margin_deg=min(r.joint_margin_deg for r in results))
        tilts = [r.tilt_max_deg for r in results if r.tilt_max_deg is not None]
        out.tilt_max_deg = max(tilts) if tilts else None
        best: dict[tuple, PairResult] = {}
        for r in results:
            for p in r.min_by_pair:
                k = (p.a, p.b, p.b_part) if p.b == "SELF" else (p.a, p.b)
                if k not in best or p.distance_mm < best[k].distance_mm:
                    best[k] = p
            out.violations += list(r.violations)
            out.messages += list(r.messages)
        out.min_by_pair = sorted(best.values(), key=lambda p: p.distance_mm)
        return out

    def check_path(self, path_deg: list[list[float]], tool: str | None = None, wafer: bool = False,
                   own_station: str | None = None, contact_ok: bool = False, step_mm: float = 4.0,
                   q_start: list[float] | None = None) -> CheckResult:
        pc = self.plan_clearance() if self._tilt_plan > 0 else None
        if pc and pc.get("slow_zone_mm") and self.zone_split and not self.plan_slow_zone:
            runs, flags = self._split_zones(path_deg, tool, step_mm, q_start)
            if any(flags):   # the slow-zone runs with the slow-zone D, the rest as transit
                res = []
                for samples, zone in runs:
                    self.plan_slow_zone = zone
                    try:
                        res.append(self._check_path_any(samples if len(samples) > 1 else samples * 2, tool, wafer,
                                                        own_station, contact_ok, step_mm, None))
                    finally:
                        self.plan_slow_zone = False
                return self._merge(res)
        return self._check_path_unsplit(path_deg, tool, wafer, own_station, contact_ok, step_mm, q_start)

    def _check_path_unsplit(self, path_deg: list[list[float]], tool: str | None = None, wafer: bool = False,
                            own_station: str | None = None, contact_ok: bool = False, step_mm: float = 4.0,
                            q_start: list[float] | None = None) -> CheckResult:
        """`_check_path` (Python) or the native checker, per `self.checker` (CHECKER_ENV). Both apply the paddle tilt
        rule with a wafer (`tilt_bound_deg`) on their samples (`_with_tilt`), and in plan mode the plan clearance
        margin (`_with_clearance`)."""
        return self._check_path_any(path_deg, tool, wafer, own_station, contact_ok, step_mm, q_start)

    def _check_path_any(self, path_deg, tool=None, wafer=False, own_station=None, contact_ok=False, step_mm=4.0,
                        q_start=None) -> CheckResult:
        if self.checker == "python":
            return self._check_path(path_deg, tool, wafer, own_station, contact_ok, step_mm, q_start)
        got = self.native().check_path(path_deg, tool, wafer, own_station, contact_ok, step_mm, q_start)
        if self.checker == "native":
            return got
        ref = self._check_path(path_deg, tool, wafer, own_station, contact_ok, step_mm, q_start)
        self.shadow_log["check_path"] += 1
        from mcore_twin_native import differences
        diff = differences(ref, got)
        if diff:
            self.shadow_disagree("check_path", f"tool={tool} wafer={wafer} own={own_station} contact={contact_ok} "
                                 f"path={[[round(v, 3) for v in q] for q in ([q_start] if q_start else []) + list(path_deg)]}: "
                                 + "; ".join(diff))
            out = CheckResult(False, "red", list(ref.min_by_pair), list(ref.violations), ref.joint_margin_deg,
                              list(ref.messages) + ["twin shadow: native and Python checkers disagree (refused)"],
                              tilt_max_deg=ref.tilt_max_deg)
            return out
        return ref

    def _check_path(self, path_deg: list[list[float]], tool: str | None = None, wafer: bool = False,
                    own_station: str | None = None, contact_ok: bool = False, step_mm: float = 4.0,
                    q_start: list[float] | None = None) -> CheckResult:
        """Whole-path check (ICD-03 path rule): straight joint-space segments split so the TCP moves ≤ step_mm and
        no joint more than 1° between samples; every sample checked. Returns the worst result over the path."""
        samples = sample_path(([q_start] if q_start else []) + list(path_deg), tool, step_mm)
        worst: CheckResult | None = None
        allv: dict[tuple[str, ...], PairResult] = {}
        best: dict[tuple[str, str], float] = {}
        jm = 180.0
        rank = {"ok": 0, "amber": 1, "red": 2}
        own = tuple(own_station) if isinstance(own_station, (list, tuple)) else own_station
        scene_key = (tool, bool(wafer), own, contact_ok, frozenset(self.absent),
                     tuple(sorted(self.articulation_values.items())), self._scoped_off, self.refine_extra())
        cache = self.__dict__.setdefault("_pose_cache", {})
        for qd in samples:
            pkey = (tuple(float(v) for v in qd), *scene_key)
            c = cache.get(pkey)
            if c is None:
                c = self._check_pose(qd, tool, wafer, own_station, contact_ok, best=best if best else None)
                if not best:  # first sample is unpruned: safe to memoize
                    if len(cache) >= self.POSE_CACHE_MAX:
                        cache.clear()
                    cache[pkey] = c
            jm = min(jm, c.joint_margin_deg)
            for p in c.min_by_pair:
                k = (p.a, p.b, p.b_part) if p.b == "SELF" else (p.a, p.b)  # self pairs: one entry per body pair
                if k not in allv or (rank[p.status], -p.distance_mm) > (rank[allv[k].status], -allv[k].distance_mm):
                    allv[k] = p
                if p.b not in ("SELF", "walls", "deck"):
                    bk = (p.a, p.b)
                    prev_b = best.get(bk)
                    if prev_b is None or p.distance_mm < prev_b:
                        best[bk] = p.distance_mm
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
        return self._with_clearance(
            self._with_joint_margin(self._with_tilt(out, samples, tool, wafer)),
            samples, tool, wafer, own_station, contact_ok,
        )


def dense_samples(samples, step_deg: float) -> list[list[float]]:
    """The samples with every straight joint segment between two of them split to <= step_deg (largest joint)."""
    out = [list(map(float, samples[0]))]
    for a, b in itertools.pairwise(samples):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, math.ceil(float(np.abs(b - a).max()) / step_deg))
        out += [list(a + (b - a) * (k / n)) for k in range(1, n + 1)]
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
