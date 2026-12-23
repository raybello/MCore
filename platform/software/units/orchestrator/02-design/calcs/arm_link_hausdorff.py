"""Rigorous one-sided Hausdorff bounds of the twin's decimated B601-DM link meshes (MCORE-266, L1a; SW-ORC design 8.3).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The twin subtracts each link's deviation `dev` (and `cdev` at the coarse screening level) from every distance it
measures on the decimated vendor mesh, so a reported distance never exceeds the true one. `arm_selfcol_cache.py`
took `dev` as the largest distance of 20 000 random surface samples of the full-resolution mesh to the decimated mesh:
a sampled maximum, so a lower estimate of the true one-sided Hausdorff distance (link2: 2.492 stored, 2.63 true).

Here the bound is rigorous. The distance to a mesh is 1-Lipschitz, and every point of a triangle with longest edge L
lies within L / sqrt(3) of one of its vertices, so over a full-resolution triangle T

    max_{x in T} d(x, D) <= max_i d(v_i, D) + L_T / sqrt(3).

Triangles whose bound is more than TOL above the largest distance seen so far are split at their edge midpoints until
it is within TOL. The result is an upper bound of the one-sided Hausdorff distance from the full mesh (the vendor's
nominal part) to D, within TOL of it. It is written into the `::dev` / `::cdev` fields of
`orc/mcore_orc/twin/data/b601dm_collision.npz` (the meshes are not touched) and into `arm_link_hausdorff.out.json`.

    python calcs/arm_link_hausdorff.py [--links link6 ...] [--check]   # --check: recompute, compare, write nothing
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import fcl
import numpy as np
import trimesh

from arm_selfcol_cache import LINKS, OUT, fetch

HERE = Path(__file__).resolve().parent
REPORT = HERE / "arm_link_hausdorff.out.json"
TOL = 0.02          # mm: the bound is within TOL of the true one-sided Hausdorff distance (decimated mesh)
TOL_COARSE = 0.1    # mm: the coarse screening mesh (its bound only screens; ~15 mm deviation)
SQ3 = math.sqrt(3.0)


def _dist(v, f):
    m = fcl.BVHModel()
    m.beginModel(len(v), len(f))
    m.addSubModel(np.asarray(v, float), np.asarray(f, np.int32))
    m.endModel()
    o = fcl.CollisionObject(m, fcl.Transform())
    s = fcl.Sphere(1e-9)
    req = fcl.DistanceRequest()

    def d(p) -> float:
        return float(fcl.distance(fcl.CollisionObject(s, fcl.Transform(np.asarray(p, float))), o, req,
                                  fcl.DistanceResult()))
    return d


def hausdorff_bound(src: trimesh.Trimesh, v, f, tol: float = TOL) -> dict:
    """Upper bound (within tol) of max over the src surface of the distance to the mesh (v, f)."""
    V, F = np.asarray(src.vertices, float), np.asarray(src.faces)
    if len(f) == len(F) and len(v) == len(V) and np.allclose(np.sort(np.asarray(v, float), axis=0), np.sort(V, axis=0),
                                                             atol=1e-3):
        # not decimated (the source is below TARGET triangles): the same surface, deviation exactly 0
        return {"bound_mm": 0.0, "max_seen_mm": 0.0, "vertex_max_mm": 0.0, "splits": 0, "identical": True}
    d = _dist(v, f)
    dv = np.array([d(p) for p in V])
    tri = V[F]
    L = np.max(np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2), axis=1)
    lo = float(dv.max())
    tb = dv[F].max(1) + L / SQ3
    order = np.argsort(-tb)                      # highest bound first: the running maximum rises early
    hi, splits = lo, 0
    for i in order:
        if tb[i] <= lo + tol:
            break                                # every remaining triangle is already within tol
        stack = [(tri[i], dv[F[i]])]
        while stack:                             # depth first: memory stays bounded
            t, vals = stack.pop()
            m_ = float(np.max(vals))
            lo = max(lo, m_)
            l_ = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0]))
            if m_ + l_ / SQ3 <= lo + tol:
                hi = max(hi, m_ + l_ / SQ3)
                continue
            m01, m12, m20 = (t[0] + t[1]) / 2, (t[1] + t[2]) / 2, (t[2] + t[0]) / 2
            d01, d12, d20 = d(m01), d(m12), d(m20)
            stack += [(np.array([t[0], m01, m20]), (vals[0], d01, d20)),
                      (np.array([m01, t[1], m12]), (d01, vals[1], d12)),
                      (np.array([m20, m12, t[2]]), (d20, d12, vals[2])),
                      (np.array([m01, m12, m20]), (d01, d12, d20))]
            splits += 1
    return {"bound_mm": round(max(lo, hi) + tol, 3), "max_seen_mm": round(lo, 3), "vertex_max_mm": round(float(dv.max()), 3),
            "splits": splits}


def compute(links) -> dict:
    z = np.load(OUT, allow_pickle=False)
    out = {}
    for ln in links:
        t0 = time.time()
        src = trimesh.load(fetch(f"Rebot_Arm_description/DM/meshes/collision/{ln}.STL"), force="mesh")
        src.apply_scale(1000.0)
        r = {"triangles_full": int(len(src.faces)),
             "dev": hausdorff_bound(src, z[f"{ln}::v"], z[f"{ln}::f"]),
             "sampled_dev_was": round(float(z[f"{ln}::dev"]), 3)}
        if f"{ln}::cv" in z.files:
            r["cdev"] = hausdorff_bound(src, z[f"{ln}::cv"], z[f"{ln}::cf"], TOL_COARSE)
            r["sampled_cdev_was"] = round(float(z[f"{ln}::cdev"]), 3)
        r["s"] = round(time.time() - t0, 1)
        out[ln] = r
        print(ln, json.dumps(r), flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--links", nargs="+", default=LINKS)
    ap.add_argument("--check", action="store_true", help="recompute and compare with the stored values only")
    a = ap.parse_args()
    res = compute(a.links)
    if a.check:
        z = np.load(OUT, allow_pickle=False)
        for ln, r in res.items():
            assert abs(float(z[f"{ln}::dev"]) - r["dev"]["bound_mm"]) <= 0.002, (ln, float(z[f"{ln}::dev"]), r["dev"])
        print("stored bounds match")
        return
    z = dict(np.load(OUT, allow_pickle=False))
    for ln, r in res.items():
        z[f"{ln}::dev"] = np.float32(r["dev"]["bound_mm"])
        if "cdev" in r:
            z[f"{ln}::cdev"] = np.float32(r["cdev"]["bound_mm"])
    z["dev_method"] = np.array("rigorous one-sided Hausdorff bound, calcs/arm_link_hausdorff.py (within 0.02 mm; coarse 0.1)")
    np.savez_compressed(OUT, **z)
    old = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    old.update(res)
    REPORT.write_text(json.dumps({k: old[k] for k in LINKS if k in old}, indent=1) + "\n")
    print("wrote", OUT.name, "and", REPORT.name)


if __name__ == "__main__":
    main()
