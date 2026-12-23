"""Keep-out boxes around the roof SF-13 detectors, enforced for every arm move (SW-ORC-R27, ARM-INT-R02, ICD-09 9.7).

Plane: [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/) (ARM-INT / SW-ORC)

The B13 smoke and B18 heat detectors hang under the cell roof (ELC-PWR `pwr_params.DET`, `DET2`). In free jog
(development mode, 250 mm/s) the flange can reach both (ELC-PWR calc N, `pwr_arm_check_output.txt`), and the
enclosure wall/roof rule (30 mm to the roof underside) does not cover a body that hangs 45-55 mm below the roof.
Each detector therefore gets a keep-out box: its cylinder's bounding box grown by `margin_mm` (30 mm, the ICD-09 9.7
"detector + 30 mm" rule), defined once in `config/twin.yaml` `keepout:`. Two layers enforce it, both in every mode:

1. **The twin** (plan, dry run, every motion check, Python and native alike): each box is a static body of group
   `KEEPOUT` with structure rule 0 mm. Touching the box (so coming within 30 mm of the detector) is **red**.
2. **The arm driver** (`devices/arm.ArmDriver.move_path`, the last software gate before the arm): `KeepOut.check_path`
   walks the joint path from the arm's current joints in steps so short that no point of any arm body moves more than
   `SWEEP_MM` between two samples, and refuses the whole move with **ARM_E05** if any body (links, changer or tool,
   fork, wafer) would touch any box grown by its deviation and SWEEP_MM / 2. The arm does not start. So a free jog is
   refused before any part of the arm enters a box, independent of the twin.

Bodies are the twin's own moving bodies (`validator.Twin._build_moving`: link check hulls, changer cylinders, ARM-WEE
fork, ICD-03 tines, wafer prism), each tested as its convex hull. A convex hull and a box intersect when their
surfaces intersect (fcl), or one contains the other (a hull vertex inside the box is caught by fcl's solid box; the
box centre inside the hull by the hull's half-spaces).
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from functools import lru_cache

import fcl
import numpy as np

from .. import kinematics as K

SWEEP_MM = 4.0   # largest displacement of any body point between two checked samples (the ICD-03 4 mm path step)


@dataclass(frozen=True)
class Box:
    name: str
    lo: tuple[float, float, float]   # bench mm, already grown by the margin
    hi: tuple[float, float, float]
    source: str = ""


def boxes_from_config(cfg: dict) -> list[Box]:
    """Keep-out boxes from `config/twin.yaml` `keepout:` (detector cylinder bounding box + margin_mm, bench frame)."""
    ko = cfg.get("keepout") or {}
    m = float(ko.get("margin_mm", 0.0))
    deck = float(cfg["walls"]["deck_z"])
    out = []
    for name, d in (ko.get("detectors") or {}).items():
        r = float(d["d"]) / 2.0
        z_top = deck + float(d["top_above_deck"])
        lo = (float(d["cx"]) - r - m, float(d["cy"]) - r - m, z_top - float(d["h"]) - m)
        hi = (float(d["cx"]) + r + m, float(d["cy"]) + r + m, z_top + m)
        out.append(Box(name, lo, hi, str(d.get("source", ""))))
    return out


class _Bodies:
    """The twin's moving bodies without its cell geometry: the same construction and placement code as `Twin`
    (one source), borrowed as methods so the driver gate needs no cell scene."""

    def __init__(self):
        from .validator import Twin
        type(self)._build_moving = Twin._build_moving
        type(self)._placed_with_frames = Twin._placed_with_frames
        self._build_moving()
        from . import linkmodel
        lm = linkmodel.load()
        self.dev = {b.name: float(lm[f"{b.name}::dev"]) for b in self.links}
        for b in [*self.tools.values(), self.neck, self.tines, self.wafer]:
            self.dev[b.name] = float(b.deviation)
        self.hulls: dict[str, tuple[np.ndarray, fcl.BVHModel, np.ndarray]] = {}
        from .validator import _bvh, _hull, hull_planes
        for b in [*self.links, *self.tools.values(), self.neck, self.tines, self.wafer]:
            v = b.hull_verts if b.hull_verts is not None else b.local_verts
            hv, hf = _hull(np.asarray(v, float))
            self.hulls[b.name] = (hv, _bvh(hv, hf), hull_planes(hv))
        # Largest distance of any body point from any joint axis (mm): the sum of the joint offsets from J1 to the
        # flange plus the largest body extent from its own frame origin. A joint step dq moves every point by at most
        # sum_j |dq_j| * R_MAX (each point's lever about joint j is <= its distance from joint j's origin).
        chain = sum(float(np.linalg.norm(j[0])) for j in K.URDF_JOINTS) * 1000.0 + K.FLANGE_Z6 * 1000.0
        ext = max(float(np.linalg.norm(h[0], axis=1).max()) for h in self.hulls.values())
        tcp_ext = max(float(np.linalg.norm(t.t_tcp)) * 1000.0 for t in K.TOOLS.values())   # flange -> paddle frame
        self.r_max_mm = chain + ext + tcp_ext


@lru_cache(maxsize=1)
def _bodies() -> _Bodies:
    return _Bodies()


@dataclass
class Hit:
    box: str
    body: str
    sample: int
    q_deg: list[float]

    def message(self) -> str:
        return (f"keep-out {self.box}: {self.body} would enter it at sample {self.sample} "
                f"(q {[round(v, 2) for v in self.q_deg]})")


class KeepOut:
    """Driver-side keep-out gate (ARM_E05). `boxes` are already grown by the detector margin."""

    def __init__(self, boxes: list[Box], sweep_mm: float = SWEEP_MM):
        self.boxes = list(boxes)
        self.sweep_mm = float(sweep_mm)
        self._fcl = []
        for b in self.boxes:
            lo, hi = np.array(b.lo), np.array(b.hi)
            self._fcl.append((lo, hi))

    @classmethod
    def from_config(cls) -> KeepOut:
        from .validator import load_config
        return cls(boxes_from_config(load_config()))

    def _grow(self, body: str) -> float:
        return _bodies().dev.get(body, 0.0) + self.sweep_mm / 2.0

    def pose_hits(self, q_deg, tool: str | None, wafer: bool = True) -> list[tuple[str, str]]:
        """(box, body) pairs where a body's convex hull touches a box grown by that body's deviation + sweep / 2."""
        if not self.boxes:
            return []
        B = _bodies()
        out = []
        for body, m in B._placed_with_frames(q_deg, tool, wafer)[1]:
            hv, bvh, planes = B.hulls[body.name]
            w = hv @ m[:3, :3].T + m[:3, 3]
            g = self._grow(body.name)
            blo, bhi = w.min(0), w.max(0)
            for box, (lo, hi) in zip(self.boxes, self._fcl):
                lo_g, hi_g = lo - g, hi + g
                if np.any(bhi < lo_g) or np.any(blo > hi_g):
                    continue
                ext = hi_g - lo_g
                cen = (lo_g + hi_g) / 2.0
                o_box = fcl.CollisionObject(fcl.Box(*ext), fcl.Transform(cen))
                o_body = fcl.CollisionObject(bvh, fcl.Transform(m[:3, :3], m[:3, 3]))
                req = fcl.CollisionRequest()
                res = fcl.CollisionResult()
                hit = fcl.collide(o_body, o_box, req, res) > 0
                if not hit:   # the box wholly inside the hull: its centre in every half-space (body frame)
                    c_loc = (cen - m[:3, 3]) @ m[:3, :3]
                    hit = bool(np.all(planes[:, :3] @ c_loc + planes[:, 3] <= 0.0))
                if hit:
                    out.append((box.name, body.name))
        return out

    def samples(self, path_deg: list[list[float]]) -> list[list[float]]:
        """The joint path split so that no body point moves more than sweep_mm between two samples."""
        r = _bodies().r_max_mm
        out = [list(map(float, path_deg[0]))]
        for a, b in itertools.pairwise(path_deg):
            qa, qb = np.asarray(a, float), np.asarray(b, float)
            arc = float(np.abs(qb - qa).sum()) * K.D2R * r
            n = max(1, math.ceil(arc / self.sweep_mm))
            out += [list(qa + (qb - qa) * (k / n)) for k in range(1, n + 1)]
        return out

    def aabb_gap(self, q_deg, tool: str | None, wafer: bool = True) -> float:
        """A lower bound (mm) of the distance from every body to every grown box: the gap between each body hull's
        bounding box and the box grown by that body's deviation + sweep / 2 (0 where they overlap)."""
        if not self.boxes:
            return math.inf
        B = _bodies()
        g = math.inf
        for body, m in B._placed_with_frames(q_deg, tool, wafer)[1]:
            w = B.hulls[body.name][0] @ m[:3, :3].T + m[:3, 3]
            blo, bhi = w.min(0), w.max(0)
            grow = self._grow(body.name)
            for lo, hi in self._fcl:
                d = np.maximum(0.0, np.maximum(lo - grow - bhi, blo - hi - grow))
                g = min(g, float(np.sqrt((d * d).sum())))
        return g

    def check_path(self, path_deg: list[list[float]], tool: str | None, wafer: bool = True) -> Hit | None:
        """First pose of the joint path (current joints first) at which a body would enter a keep-out box; None if
        the whole path stays out.

        Adaptive and rigorous: a straight joint segment moves every body point by at most L = sum|dq| * r_max, and
        every point of it lies within L / 2 of one end. So a segment whose two ends both keep more than L / 2 from
        every grown box (bounding-box gap, a lower bound) is clear. Any other segment is halved until L <= sweep_mm,
        and its ends are then checked exactly against the boxes grown by sweep / 2. Same guarantee as checking every
        4 mm sample, far fewer checks away from the boxes (the arm driver runs this on the control loop)."""
        if not self.boxes:
            return None
        r = _bodies().r_max_mm
        n = [0]

        def exact(q):
            n[0] += 1
            hits = self.pose_hits(list(q), tool, wafer)
            return Hit(hits[0][0], hits[0][1], n[0], list(map(float, q))) if hits else None

        def gap(q):
            return self.aabb_gap(list(q), tool, wafer)

        q0 = np.asarray(path_deg[0], float)
        g0 = gap(q0)
        if g0 <= 0.0:
            h = exact(q0)
            if h:
                return h
        for a, b in itertools.pairwise(path_deg):
            qa, qb = np.asarray(a, float), np.asarray(b, float)
            stack = [(qa, qb, gap(qa), gap(qb))]
            while stack:
                x, y, gx, gy = stack.pop()
                half = float(np.abs(y - x).sum()) * K.D2R * r / 2.0
                if gx > half and gy > half:
                    continue
                if 2.0 * half <= self.sweep_mm:
                    for q, gq in ((x, gx), (y, gy)):
                        if gq <= 0.0:
                            h = exact(q)
                            if h:
                                return h
                    continue
                mid = (x + y) / 2.0
                gm = gap(mid)
                stack.append((mid, y, gm, gy))   # right half after the left one: the first hit in path order
                stack.append((x, mid, gx, gm))
        return None

    def min_gap_mm(self, q_deg, tool: str | None, wafer: bool = True) -> dict[str, float]:
        """Smallest distance (mm) from any body hull to each box (no growth), for reports and tests."""
        B = _bodies()
        out = {b.name: math.inf for b in self.boxes}
        for body, m in B._placed_with_frames(q_deg, tool, wafer)[1]:
            _hv, bvh, _p = B.hulls[body.name]
            o_body = fcl.CollisionObject(bvh, fcl.Transform(m[:3, :3], m[:3, 3]))
            for box, (lo, hi) in zip(self.boxes, self._fcl):
                o_box = fcl.CollisionObject(fcl.Box(*(hi - lo)), fcl.Transform((lo + hi) / 2.0))
                d = fcl.distance(o_body, o_box, fcl.DistanceRequest(), fcl.DistanceResult())
                out[box.name] = min(out[box.name], float(d) - B.dev.get(body.name, 0.0))
        return out
