"""Link check model of the twin: enclosing hull and the vendor-mesh gap of the point model (MCORE-271).

Plane: [MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/) (SW-ORC)

The twin measures a link against the cell with the ARM-INT point model (icospheres at the ARM-INT link points,
``validator._spheres``), but that model does not enclose the B601-DM vendor collision mesh: vendor vertices of
link2..link5 lie up to 6.3 mm outside every sphere (MCORE-265, isaac-rl ``benchmarks/p3_twin_vendor_gap.json``). Before
this module the link's first check was a hull grown radially from its centroid, which encloses neither the spheres
nor the vendor mesh, and the vendor mesh was used only at the park cradle once the spheres were already under the
rule. So the twin could pass a pair whose real link was under the rule, or in contact.

Per link this module gives the two numbers that close that gap:

* ``hull``: the convex hull of the point model's icosphere vertices and the vendor-mesh vertices. It contains both
  models, so ``distance(hull) - vendor_dev`` is a lower bound of the sphere and the vendor-mesh distance (the true link
  surface lies within the vendor decimation deviation of the vendor mesh, as ``selfcol`` and the cradle floor assume).
* ``gap``: an upper bound of how far the vendor mesh surface (plus its decimation deviation) lies outside the point
  model: for every vendor surface point x, the distance to the nearest point-model ball (radius ``max(r, 1 mm)``, the
  inscribed sphere of the twin's icosphere) is at most ``gap``. Hence ``vendor distance >= sphere distance - gap``:
  where the spheres clear ``rule + gap`` the vendor mesh clears the rule and is not queried. The surface is sampled by
  longest-edge bisection with a known covering radius, which is added to the measured excess.

The values are cached in ``twin/data/link_model.npz`` with a hash of their inputs (ARM-INT point CSV, vendor mesh npz,
this module's ``VERSION``); a stale cache is rebuilt in memory (slower start, same result) and the warning says how to
refresh it: ``python -m mcore_orc.twin.linkmodel``.
"""
from __future__ import annotations

import hashlib
import logging
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from .. import kinematics as K
from .. import paths

log = logging.getLogger(__name__)

VERSION = "1"
DATA = Path(__file__).resolve().parent / "data" / "link_model.npz"
SAMPLE_RADIUS_MM = 0.5            # covering radius of the vendor surface samples, added to the measured gap
ICO_INRADIUS = 0.93               # validator._spheres: circumscribed icospheres, inradius 0.93 R
LINKS = ["link1", "link2", "link3", "link4", "link5", "link6"]


def _vendor_npz() -> Path:
    from .selfcol import DATA as VENDOR
    return VENDOR


def inputs_hash() -> str:
    h = hashlib.sha256(VERSION.encode())
    h.update(paths.text_bytes(paths.arm_points()))
    h.update(_vendor_npz().read_bytes())
    h.update(repr(SAMPLE_RADIUS_MM).encode())
    return h.hexdigest()[:16]


def _cover(a, b, c):
    la, lb, lc = (np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(a - b, axis=1))
    longest = np.maximum(np.maximum(la, lb), lc)
    area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    circ = la * lb * lc / np.maximum(2.0 * area2, 1e-300)
    s2 = np.sort(np.stack([la, lb, lc], 1) ** 2, axis=1)
    obtuse = (s2[:, 2] > s2[:, 0] + s2[:, 1]) | (area2 <= 1e-12 * np.maximum(longest, 1e-12) ** 2)
    return np.minimum(np.where(obtuse, longest / math.sqrt(2.0), circ), longest)


def surface_samples(v: np.ndarray, f: np.ndarray, radius: float) -> np.ndarray:
    """Corners of a longest-edge bisection of every triangle until each piece's covering radius is <= radius: every
    point of the surface is within ``radius`` of a sample (circumradius of a non-obtuse piece, longest/sqrt(2) of an
    obtuse one)."""
    tri = np.stack([v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]], 1).astype(float)
    done = []
    for _ in range(40):
        ok = _cover(tri[:, 0], tri[:, 1], tri[:, 2]) <= radius
        done.append(tri[ok])
        tri = tri[~ok]
        if not len(tri):
            break
        e = np.stack([np.linalg.norm(tri[:, 1] - tri[:, 2], axis=1), np.linalg.norm(tri[:, 2] - tri[:, 0], axis=1),
                      np.linalg.norm(tri[:, 0] - tri[:, 1], axis=1)], 1)
        k = np.argmax(e, 1)
        idx = np.arange(len(tri))
        apex, p1, p2 = tri[idx, k], tri[idx, (k + 1) % 3], tri[idx, (k + 2) % 3]
        mid = 0.5 * (p1 + p2)
        tri = np.concatenate([np.stack([apex, p1, mid], 1), np.stack([apex, mid, p2], 1)])
    else:
        raise RuntimeError("linkmodel: bisection did not converge")
    return np.unique(np.round(np.concatenate(done).reshape(-1, 3), 4), axis=0)


def _icosphere_verts(points_m: np.ndarray) -> np.ndarray:
    import trimesh

    iv = np.asarray(trimesh.creation.icosphere(subdivisions=1, radius=1.0).vertices)
    out = [iv * (max(r * 1000.0, 1.0) / ICO_INRADIUS) + np.array([x, y, z]) * 1000.0 for x, y, z, r in points_m]
    return np.vstack(out)


def build() -> dict[str, np.ndarray]:
    """Hull and gap of every link (mm, link frame), from the point model and the vendor meshes."""
    import trimesh
    from scipy.spatial import cKDTree

    pts = K.link_points()
    z = np.load(_vendor_npz(), allow_pickle=False)
    out: dict[str, np.ndarray] = {"hash": np.array(inputs_hash()), "sample_radius": np.array(SAMPLE_RADIUS_MM)}
    for ln in LINKS:
        P = pts[ln]
        c = P[:, :3] * 1000.0
        r = np.maximum(P[:, 3] * 1000.0, 1.0)              # inscribed ball of the twin's icosphere
        v, f, dev = z[f"{ln}::v"].astype(float), z[f"{ln}::f"].astype(np.int64), float(z[f"{ln}::dev"])
        s = surface_samples(v, f, SAMPLE_RADIUS_MM)
        tree = cKDTree(c)
        k = min(48, len(c))
        dd, ii = tree.query(s, k=k)
        excess = (dd - r[ii]).min(1)
        # a sample whose k nearest centres all miss might still lie in a farther, larger ball: k covers the radius
        # spread (max r - min r < the k-th neighbour distance is checked below), else fall back to the exact min
        far = dd[:, -1] - r.max() < excess
        if far.any():
            excess[far] = np.min(np.linalg.norm(s[far][:, None, :] - c[None], axis=2) - r[None], axis=1)
        gap = max(0.0, float(excess.max()) + SAMPLE_RADIUS_MM) + dev
        hv = np.vstack([_icosphere_verts(P), v])
        h = trimesh.convex.convex_hull(hv)
        out[f"{ln}::hull_v"] = np.asarray(h.vertices, float)
        out[f"{ln}::hull_f"] = np.asarray(h.faces, np.int64)
        out[f"{ln}::gap"] = np.array(gap)
        out[f"{ln}::dev"] = np.array(dev)
        out[f"{ln}::excess_max"] = np.array(float(excess.max()))
        out[f"{ln}::samples"] = np.array(len(s))
    return out


@lru_cache(maxsize=1)
def load() -> dict[str, np.ndarray]:
    """The link model, from the cache when its input hash matches, else rebuilt in memory (and logged)."""
    want = inputs_hash()
    if DATA.exists():
        z = dict(np.load(DATA, allow_pickle=False))
        if str(z["hash"]) == want:
            return z
        log.warning("twin link model cache is stale (point model or vendor meshes changed): rebuilding in memory; "
                    "refresh it with `python -m mcore_orc.twin.linkmodel`")
    else:
        log.warning("twin link model cache missing: building in memory; write it with "
                    "`python -m mcore_orc.twin.linkmodel`")
    return build()


def main() -> None:
    data = build()
    DATA.parent.mkdir(parents=True, exist_ok=True)
    np.savez(DATA, **data)
    for ln in LINKS:
        print(f"{ln}: excess {float(data[f'{ln}::excess_max']):.2f} mm over {int(data[f'{ln}::samples'])} samples, "
              f"vendor dev {float(data[f'{ln}::dev']):.2f}, gap {float(data[f'{ln}::gap']):.2f} mm, "
              f"hull {len(data[f'{ln}::hull_v'])} vertices")
    print(f"wrote {DATA} ({DATA.stat().st_size / 1e3:.0f} kB), hash {data['hash']!s}")


if __name__ == "__main__":
    main()
