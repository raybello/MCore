"""Surface point models with a guaranteed covering radius, for the GPU clearance evaluator (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

A moving body is a set of points ``p`` with radii ``r``: every point of its surface lies within ``r_p`` of some
sample ``p``. Signed distance to a static body is 1-Lipschitz, so ``min_p (d(p) - r_p)`` is a **lower bound** of the
body-to-body distance: the evaluator can be more conservative than the twin, never less (0 false negatives by
construction; the parity check measures how many false positives that costs).

* Triangle meshes are split by longest-edge bisection until every piece's covering radius is at most
  ``max_radius``. A point of a triangle is within its covering radius of one of its corners: the circumradius for a
  non-obtuse triangle, ``longest edge / sqrt(2)`` for an obtuse one (it lies inside the circle on the longest edge, so
  ``|PA|^2 + |PB|^2 <= |AB|^2``). Each sample gets the largest radius of the sub-triangles that use it.
* The ARM-INT link point models are spheres: the twin places circumscribed icospheres of radius ``max(r, 1 mm)/0.93``
  (``validator._spheres``), so the evaluator uses that radius (a sphere containing the twin's icosphere).
* Samples are grouped in cubic cells; each group has a centre and a radius covering its members (``|p - c| + r_p``),
  so a group query gives a lower bound for the whole group (coarse pass) before its members are queried (fine pass).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

ICOSPHERE_INRADIUS = 0.93   # validator._spheres: circumscribed icospheres, inradius 0.93 R
MIN_POINT_RADIUS_MM = 1.0   # validator._spheres: radius at least 1 mm


def cover_radius(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Covering radius of triangles (a, b, c) [N,3]: largest distance from a point of the triangle to its corners."""
    la = np.linalg.norm(b - c, axis=-1)
    lb = np.linalg.norm(c - a, axis=-1)
    lc = np.linalg.norm(a - b, axis=-1)
    longest = np.maximum(np.maximum(la, lb), lc)
    area2 = np.linalg.norm(np.cross(b - a, c - a), axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        circ = la * lb * lc / np.maximum(2.0 * area2, 1e-300)
    s2 = np.sort(np.stack([la, lb, lc], -1) ** 2, axis=-1)
    obtuse = s2[:, 2] > s2[:, 0] + s2[:, 1]
    out = np.where(obtuse | (area2 <= 1e-12 * np.maximum(longest, 1e-12) ** 2), longest / math.sqrt(2.0), circ)
    return np.minimum(out, longest)


def sample_mesh(verts: np.ndarray, faces: np.ndarray, max_radius: float,
                max_levels: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Points on the mesh surface and their covering radii (mm), every radius at most ``max_radius``.

    Triangles whose covering radius exceeds ``max_radius`` are split at the midpoint of their longest edge until none
    does (longest-edge bisection: the sample count grows with area / r^2 + length / r, so the long slivers of a
    decimated mesh stay cheap). The samples are the corners of the final triangles."""
    v = np.asarray(verts, float)
    f = np.asarray(faces, np.int64)
    tri = np.stack([v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]], 1)          # [T,3,3]
    done_t, done_r = [], []
    for _ in range(max_levels):
        r = cover_radius(tri[:, 0], tri[:, 1], tri[:, 2])
        ok = r <= max_radius
        done_t.append(tri[ok])
        done_r.append(r[ok])
        tri = tri[~ok]
        if not len(tri):
            break
        e = np.stack([np.linalg.norm(tri[:, 1] - tri[:, 2], axis=1), np.linalg.norm(tri[:, 2] - tri[:, 0], axis=1),
                      np.linalg.norm(tri[:, 0] - tri[:, 1], axis=1)], 1)
        k = np.argmax(e, 1)                                           # vertex opposite the longest edge
        idx = np.arange(len(tri))
        apex = tri[idx, k]
        p1 = tri[idx, (k + 1) % 3]
        p2 = tri[idx, (k + 2) % 3]
        mid = 0.5 * (p1 + p2)
        tri = np.concatenate([np.stack([apex, p1, mid], 1), np.stack([apex, mid, p2], 1)])
    else:
        raise RuntimeError("sample_mesh: bisection did not converge (degenerate triangles?)")
    T = np.concatenate(done_t)
    R = np.repeat(np.concatenate(done_r), 3)
    P = T.reshape(-1, 3)
    key = np.round(P * 1e4).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    m = inv.max() + 1
    out_p = np.zeros((m, 3))
    out_r = np.zeros(m)
    out_p[inv] = P
    np.maximum.at(out_r, inv, R)
    return out_p, out_r


def sample_edges(verts: np.ndarray, faces: np.ndarray, spacing: float) -> tuple[np.ndarray, np.ndarray]:
    """Vertices and points along every edge, each with the radius of the edge pieces it ends (at most ``spacing / 2``).

    For two closed polyhedra the closest pair of points is vertex-face, face-vertex or edge-edge, so querying the
    vertices and edge points of **both** meshes against the other mesh bounds the distance from below to within
    ``spacing / 2``. It also catches any overlap: a surface intersection crosses an
    edge of one of the two meshes. Use it in both directions (one direction alone can miss an edge of the other mesh
    piercing a face)."""
    v = np.asarray(verts, float)
    f = np.asarray(faces, np.int64)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    e = np.unique(e, axis=0)
    a, b = v[e[:, 0]], v[e[:, 1]]
    length = np.linalg.norm(b - a, axis=1)
    n = np.maximum(1, np.ceil(length / spacing).astype(np.int64))
    pts, rad = [v], [np.zeros(len(v))]
    for k in np.unique(n[n > 1]):
        sel = n == k
        A, B = a[sel], b[sel]
        r = length[sel] / k / 2.0
        for i in range(1, k):
            pts.append(A + (B - A) * (i / k))
            rad.append(r)
    P = np.concatenate(pts)
    R = np.concatenate(rad)
    one = n == 1   # an edge with no interior sample: its points are within length/2 of an end vertex
    if one.any():
        r_end = np.zeros(len(v))
        np.maximum.at(r_end, e[one, 0], length[one] / 2.0)
        np.maximum.at(r_end, e[one, 1], length[one] / 2.0)
        R[: len(v)] = r_end
    multi = n > 1
    if multi.any():
        r_end = R[: len(v)]
        np.maximum.at(r_end, e[multi, 0], length[multi] / n[multi] / 2.0)
        np.maximum.at(r_end, e[multi, 1], length[multi] / n[multi] / 2.0)
    return P, R


def sphere_points(spheres_mm: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """ARM-INT link point model ``[x, y, z, r]`` (mm) -> centres and the radius of the twin's icospheres."""
    s = np.asarray(spheres_mm, float)
    return s[:, :3].copy(), np.maximum(s[:, 3], MIN_POINT_RADIUS_MM) / ICOSPHERE_INRADIUS


@dataclass
class GroupedPoints:
    """Points sorted by group and subgroup. Group g holds subgroups ``sub0[g]:sub0[g+1]``; subgroup k holds points
    ``start[k]:start[k+1]``. Every level has a centre and a radius covering its members (``|p - c| + r_p``)."""

    points: np.ndarray        # [N,3]
    radius: np.ndarray        # [N]
    start: np.ndarray         # [K+1] first point of each subgroup
    centre: np.ndarray        # [G,3] group centres
    group_radius: np.ndarray  # [G]
    sub0: np.ndarray          # [G+1] first subgroup of each group
    sub_centre: np.ndarray    # [K,3]
    sub_radius: np.ndarray    # [K]

    @property
    def n_groups(self) -> int:
        return len(self.centre)


def _cover(p: np.ndarray, r: np.ndarray, gid: np.ndarray, g: int) -> tuple[np.ndarray, np.ndarray]:
    counts = np.bincount(gid, minlength=g)
    centre = np.zeros((g, 3))
    np.add.at(centre, gid, p)
    centre /= counts[:, None]
    gr = np.zeros(g)
    np.maximum.at(gr, gid, np.linalg.norm(p - centre[gid], axis=1) + r)
    return centre, gr


def group_points(points: np.ndarray, radius: np.ndarray, cell_mm: float, sub_mm: float | None = None) -> GroupedPoints:
    """Group points in cubic cells of ``cell_mm`` and subgroups of ``sub_mm`` (default cell / 4)."""
    p = np.asarray(points, float)
    r = np.asarray(radius, float)
    sub_mm = sub_mm or cell_mm / 4.0
    cell = np.floor(p / cell_mm).astype(np.int64)
    sub = np.floor(p / sub_mm).astype(np.int64)
    _, gid = np.unique(cell, axis=0, return_inverse=True)
    gid = gid.reshape(-1)
    _, sid = np.unique(np.column_stack([gid, sub]), axis=0, return_inverse=True)
    sid = sid.reshape(-1)          # unique rows sort by gid first: subgroups of a group are contiguous
    order = np.lexsort((sid, gid))
    p, r, gid, sid = p[order], r[order], gid[order], sid[order]
    g, k = gid.max() + 1, sid.max() + 1
    centre, gr = _cover(p, r, gid, g)
    sc, sr = _cover(p, r, sid, k)
    start = np.concatenate([[0], np.cumsum(np.bincount(sid, minlength=k))])
    sub_gid = np.zeros(k, np.int64)
    sub_gid[sid] = gid
    sub0 = np.concatenate([[0], np.cumsum(np.bincount(sub_gid, minlength=g))])
    return GroupedPoints(p, r, start, centre, gr, sub0, sc, sr)


def wafer_prism(t_mm: float, n: int = 64, flat_y: float = 47.29, d_mm: float = 100.0) -> tuple[np.ndarray, np.ndarray]:
    """Wafer (circumscribed n-gon of ``d_mm``, SEMI flat ``flat_y`` toward +Y in Fp) from the pad-top plane up by
    ``t_mm``: ``validator.wafer_prism`` with the thickness as a parameter (true 0.525 / 0.550 mm, not 0.6)."""
    rr = d_mm / 2.0 / math.cos(math.pi / n)
    ring = [(rr * math.cos(a), rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    poly: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if y0 <= flat_y:
            poly.append((x0, y0))
        if (y0 - flat_y) * (y1 - flat_y) < 0:
            s = (flat_y - y0) / (y1 - y0)
            poly.append((x0 + s * (x1 - x0), flat_y))
    k = len(poly)
    v = np.array([(x, y, 0.0) for x, y in poly] + [(x, y, t_mm) for x, y in poly])
    f = [(0, i + 1, i) for i in range(1, k - 1)] + [(k, k + i, k + i + 1) for i in range(1, k - 1)]
    for i in range(k):
        j = (i + 1) % k
        f += [(i, j, k + j), (i, k + j, k + i)]
    return v, np.array(f, np.int64)
