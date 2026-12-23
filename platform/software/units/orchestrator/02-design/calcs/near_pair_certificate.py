"""Static certificate of the near self pairs (MCORE-266, coordinator 2026-12-23: interval proof decision (a)).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The near pairs (links i and i+2, ``selfcol.NEAR_PAIRS``) are contact only (rule 0, no plan margin, no D; ADR-0025, SW-ORC
design 8.3). The interval proof cannot certify them between path samples: they sit structurally within 0.01-1.6 mm and
the proof gives up at 0.05 mm of arc. So each pair is proven once, statically, over its whole guarded joint box, and the
proof checks this certificate instead of bisecting the pair.

What is certified. The pose of link i+2 in link i's frame depends only on joints i+1 and i+2 (``kinematics.fk_frames``:
joint k rotates link k about the local z axis through link k's origin). Over the box

    q_(i+1), q_(i+2) in [URDF lower + guard, URDF upper - guard]   (guard = twin.yaml rules.joint_margin_deg, 10 deg)

the distance between the two full-resolution vendor meshes (nominal part, deviation 0, as L1b) is bounded below by
branch and bound: a cell with centre c and half-widths h1, h2 [rad] has

    d(q) >= d(c) - (R1 h1 + R2 h2)

for every q in it, since distance is 1-Lipschitz in the motion of one body and a point at radius r from a rotation axis
moves at most r * angle (chord <= arc). R2 is the largest distance of a link i+2 vertex from its own origin (on joint
i+2's axis); R1 is that plus the fixed offset from joint i+1's origin to joint i+2's (both bound the radius about the
axis from above). The lowest cell is split until its bound is within the tolerance of the smallest sampled distance;
the certified minimum is that bound (a lower bound of the true minimum over the whole box, not a sampled value).
The true minimum lies between the certified and the sampled minimum; the split stops once the certified one is
within max(tol, rel-tol x sampled) of it (default 0.05 mm, 50 %): a certificate needs a positive bound, not the
exact minimum, and the flat regions of the long links (base_link-link2: 366 / 299 mm/rad) cost 8 ms per query.

A pair whose certified minimum is <= 0 is not accepted (real contact inside the guarded range is possible): the script
exits non-zero and reports the sampled contact pose for a narrower guard (the coordinator's decision).

Output: ``orc/mcore_orc/config/near_pair_certificate.yaml``, with the mesh SHA-256s, the guard, the URDF limits and the
plan rules version it was made with; the proof refuses a leg on a near pair if the certificate is missing, stale or not
positive, or if the leg leaves the guarded box.

    MCORE_VENDOR_MESHES=<cache>/collision python near_pair_certificate.py [--tol-mm 0.05] [--rel-tol 0.5] [--cell-deg 4]
"""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ORC = HERE.parent / "orc"
sys.path.insert(0, str(ORC))

from mcore_orc import kinematics as K
from mcore_orc.twin import selfcol

OUT = ORC / "mcore_orc" / "config" / "near_pair_certificate.yaml"
FORMAT = 1


def _pairs() -> list[tuple[str, str]]:
    names = K.LINK_NAMES
    out = []
    for p in selfcol.NEAR_PAIRS:
        a, b = sorted(p, key=names.index)
        out.append((a, b))
    return sorted(out, key=lambda ab: names.index(ab[0]))


def mesh_sha256() -> dict[str, str]:
    return {ln: hashlib.sha256((selfcol.FULL_DIR / f"{ln}.STL").read_bytes()).hexdigest() for ln in K.LINK_NAMES}


def urdf_sha16() -> str:
    return hashlib.sha256(repr(K.URDF_JOINTS).encode()).hexdigest()[:16]


class Pair:
    """Distance of link i+2 to link i (full vendor meshes, link i's frame) as a function of joints i+1, i+2."""

    def __init__(self, a: str, b: str, guard_deg: float):
        import fcl
        self.fcl = fcl
        self.a, self.b = a, b
        self.i = K.LINK_NAMES.index(a)
        assert K.LINK_NAMES.index(b) == self.i + 2, (a, b)
        self.j = (self.i, self.i + 1)                 # 0-based joint indices: joints i+1 and i+2
        arr = selfcol.full_mesh_arrays()
        if not arr:
            raise SystemExit(f"full vendor meshes not found in {selfcol.FULL_DIR} (arm_selfcol_cache.py --fetch-only)")
        (va, fa), (vb, fb) = arr[a], arr[b]
        self.oa = fcl.CollisionObject(selfcol._bvh(va, fa), fcl.Transform())
        self.gb = selfcol._bvh(vb, fb)
        r2 = float(np.max(np.linalg.norm(vb, axis=1)))                    # about joint i+2's axis, through b's origin
        off = float(np.linalg.norm(np.asarray(K.URDF_JOINTS[self.j[1]][0], float))) * 1000.0
        self.R = (r2 + off, r2)                                           # mm per rad
        g = guard_deg * K.D2R
        self.box = [(float(K.Q_LO[k] + g), float(K.Q_HI[k] - g)) for k in self.j]
        self.evals = 0

    def rel(self, q2: tuple[float, float]) -> np.ndarray:
        q = np.zeros(6)
        q[self.j[0]], q[self.j[1]] = q2
        fr = K.fk_frames(q)
        m = np.linalg.inv(fr[self.i]) @ fr[self.i + 2]
        m[:3, 3] *= 1000.0
        return m

    def dist(self, q2: tuple[float, float]) -> float:
        fcl = self.fcl
        m = self.rel(q2)
        ob = fcl.CollisionObject(self.gb, fcl.Transform(np.ascontiguousarray(m[:3, :3]), np.ascontiguousarray(m[:3, 3])))
        self.evals += 1
        return float(fcl.distance(self.oa, ob, fcl.DistanceRequest(), fcl.DistanceResult()))

    def certify(self, cell_deg: float, tol_mm: float, rel_tol: float, max_evals: int) -> dict:
        (l1, u1), (l2, u2) = self.box
        n1 = max(1, math.ceil((u1 - l1) / (cell_deg * K.D2R)))
        n2 = max(1, math.ceil((u2 - l2) / (cell_deg * K.D2R)))
        h1, h2 = (u1 - l1) / n1 / 2, (u2 - l2) / n2 / 2
        heap, seq = [], 0
        best = (math.inf, None)
        R1, R2 = self.R

        def push(c1, c2, a, b):
            nonlocal seq, best
            d = self.dist((c1, c2))
            if d < best[0]:
                best = (d, (c1, c2))
            heapq.heappush(heap, (d - (R1 * a + R2 * b), seq, c1, c2, a, b, d))
            seq += 1

        for k1 in range(n1):
            for k2 in range(n2):
                push(l1 + (2 * k1 + 1) * h1, l2 + (2 * k2 + 1) * h2, h1, h2)
        while True:
            lb, _s, c1, c2, a, b, _d = heap[0]
            if best[0] <= 0.0:
                break                                    # real contact inside the guarded box: not certifiable
            if lb >= best[0] - max(tol_mm, rel_tol * best[0]) or self.evals >= max_evals:
                break
            heapq.heappop(heap)
            for s1 in (-0.5, 0.5):
                for s2 in (-0.5, 0.5):
                    push(c1 + s1 * a, c2 + s2 * b, a / 2, b / 2)
        lb = heap[0][0]
        return {"joints": [f"J{k + 1}" for k in self.j],
                "box_deg": [[round(lo / K.D2R, 3), round(hi / K.D2R, 3)] for lo, hi in self.box],
                "certified_min_mm": round(float(lb), 4), "sampled_min_mm": round(float(best[0]), 4),
                "at_deg": [round(v / K.D2R, 3) for v in best[1]],
                "lipschitz_mm_per_rad": [round(R1, 2), round(R2, 2)],
                "evals": self.evals, "cells_open": len(heap),
                "converged": bool(lb >= best[0] - max(tol_mm, rel_tol * best[0]))}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tol-mm", type=float, default=0.05)
    ap.add_argument("--rel-tol", type=float, default=0.50)
    ap.add_argument("--cell-deg", type=float, default=4.0)
    ap.add_argument("--max-evals", type=int, default=300_000)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    from mcore_orc.twin.validator import PLAN_RULES_VERSION, load_config
    guard = float(load_config()["rules"]["joint_margin_deg"])
    rows, bad = {}, []
    t0 = time.time()
    for x, y in _pairs():
        p = Pair(x, y, guard)
        t = time.time()
        r = p.certify(a.cell_deg, a.tol_mm, a.rel_tol, a.max_evals)
        r["seconds"] = round(time.time() - t, 1)
        rows[f"{x}|{y}"] = r
        print(f"{x}-{y}: certified {r['certified_min_mm']} mm (sampled {r['sampled_min_mm']} at {r['at_deg']}), "
              f"{r['evals']} evals, {r['seconds']} s, converged {r['converged']}", flush=True)
        if r["certified_min_mm"] <= 0.0:   # not converged but > 0 is still a certificate (a lower bound)
            bad.append((x, y, r))
    doc = {"format": FORMAT, "plane_item": "MCORE-266",
           "source": "02-design/calcs/near_pair_certificate.py",
           "rule": "near pairs: contact only; certified minimum over the guarded joint box (> 0 required)",
           "guard_deg": guard, "plan_rules_version": PLAN_RULES_VERSION, "urdf_sha16": urdf_sha16(),
           "q_lo_deg": [round(v / K.D2R, 4) for v in K.Q_LO], "q_hi_deg": [round(v / K.D2R, 4) for v in K.Q_HI],
           "mesh_sha256": mesh_sha256(), "tol_mm": a.tol_mm, "rel_tol": a.rel_tol, "cell_deg": a.cell_deg,
           "pairs": rows, "seconds": round(time.time() - t0, 1)}
    import yaml
    a.out.write_text("# Generated by 02-design/calcs/near_pair_certificate.py (MCORE-266); do not edit.\n"
                     + yaml.safe_dump(json.loads(json.dumps(doc)), sort_keys=False))
    print(f"wrote {a.out}")
    for x, y, r in bad:
        print(f"NOT CERTIFIED {x}-{y}: certified {r['certified_min_mm']} mm, sampled {r['sampled_min_mm']} mm at "
              f"{dict(zip(r['joints'], r['at_deg']))}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
