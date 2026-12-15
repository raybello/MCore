"""Fast clearance sweep for the WIO hand-off checks (cas_cad.py H, pal_cad.py H).

Screening: the moving bodies (fork parts, carried wafer) and the fixed bodies are sampled on their surfaces (trimesh,
SPACING mm); per frame the moving points are transformed and their nearest fixed point found with a KD-tree (scipy).
Exact value: for the worst frame of the whole sweep the exact OpenCascade distance (BRepExtrema) between the nearest
moving part and the nearest fixed part is computed and printed next to the sampled value (the sampled value is an upper
bound of the true distance by at most about the sample spacing, 0.7 mm).
"""
import math

import numpy as np
import trimesh
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from scipy.spatial import cKDTree

SPACING = 0.7


def sample(shape, spacing=SPACING, seed=0):
    vs, fs = shape.tessellate(0.05, 0.2)
    m = trimesh.Trimesh(np.array([(v.x, v.y, v.z) for v in vs]), np.array(fs), process=False)
    n = max(200, int(m.area / spacing ** 2))
    pts, _ = trimesh.sample.sample_surface_even(m, n, seed=seed)
    return np.vstack([pts, m.vertices])


class Fixed:
    def __init__(self, named_shapes):
        self.names, self.shapes = [], []
        pts, idx = [], []
        for i, (n, s) in enumerate(named_shapes):
            p = sample(s)
            pts.append(p)
            idx.append(np.full(len(p), i))
            self.names.append(n)
            self.shapes.append(s)
        self.pts = np.vstack(pts)
        self.idx = np.concatenate(idx)
        self.tree = cKDTree(self.pts)

    def query(self, P, exclude=()):
        """min distance from the points P to the fixed bodies: (d, fixed index, index of the moving point)."""
        d, i = self.tree.query(P, k=1, workers=-1)
        if exclude:
            bad = np.isin(self.idx[i], [self.names.index(e) for e in exclude if e in self.names])
            if bad.all():
                return 9e9, -1, -1
            d = np.where(bad, 9e9, d)
        j = int(np.argmin(d))
        return float(d[j]), int(self.idx[i[j]]), j


def sample_parts(named):
    """surface samples of several moving parts: (points, part index per point)."""
    pts, idx = [], []
    for k, (_, s) in enumerate(named):
        p = sample(s)
        pts.append(p)
        idx.append(np.full(len(p), k))
    return np.vstack(pts), np.concatenate(idx)


def rz(a_deg):
    c, s = math.cos(math.radians(a_deg)), math.sin(math.radians(a_deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def exact(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value()
