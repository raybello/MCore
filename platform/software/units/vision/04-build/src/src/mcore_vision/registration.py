"""Wafer registration (SW-VIS-R03): fiducials in the wafer frame Fw (ICD-03 section 3.1, ICD-05 sections 5.2
and 5.5) -> measured stage positions; similarity transform (x, y, theta, scale) by least squares.
Budget against SYS-006: design calcs section 4.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Similarity:
    tx: float
    ty: float
    theta_rad: float
    scale: float
    residuals_um: np.ndarray  # per fiducial, |measured - fitted|
    rms_um: float

    def apply(self, pts: np.ndarray) -> np.ndarray:
        c, s = np.cos(self.theta_rad), np.sin(self.theta_rad)
        r = self.scale * np.array([[c, -s], [s, c]])
        return np.asarray(pts, dtype=float) @ r.T + np.array([self.tx, self.ty])

    def inverse_apply(self, pts: np.ndarray) -> np.ndarray:
        c, s = np.cos(self.theta_rad), np.sin(self.theta_rad)
        r = self.scale * np.array([[c, -s], [s, c]])
        return (np.asarray(pts, dtype=float) - np.array([self.tx, self.ty])) @ np.linalg.inv(r).T


def fit_similarity(src: np.ndarray, dst: np.ndarray, fix_scale: bool = False) -> Similarity:
    """Umeyama (1991) closed form: dst ~= s R src + t. src = nominal wafer-frame positions (um),
    dst = measured stage positions (um). fix_scale=True gives a rigid fit (2 fiducials, local F1/F2)."""
    src = np.asarray(src, dtype=float)
    dst = np.asarray(dst, dtype=float)
    if len(src) < 2:
        raise ValueError("need >= 2 fiducials")
    ms, md = src.mean(0), dst.mean(0)
    xs, xd = src - ms, dst - md
    cov = xd.T @ xs / len(src)
    u, d, vt = np.linalg.svd(cov)
    sgn = np.diag([1.0, np.sign(np.linalg.det(u @ vt))])
    r = u @ sgn @ vt
    var = (xs**2).sum() / len(src)
    s = 1.0 if fix_scale else float(np.trace(np.diag(d) @ sgn) / var)
    t = md - s * r @ ms
    fit = dst - (src @ (s * r).T + t)
    res = np.sqrt((fit**2).sum(1))
    return Similarity(float(t[0]), float(t[1]), float(np.arctan2(r[1, 0], r[0, 0])), s, res,
                      float(np.sqrt(np.mean(res**2))))


# ICD-05 section 5.5: 4 global crosses at (+-24, +-24) mm in Fw.
GLOBAL_FIDUCIALS_UM = np.array([[-24000.0, -24000.0], [24000.0, -24000.0], [24000.0, 24000.0], [-24000.0, 24000.0]])


def local_fiducials_um(fa_um: tuple[float, float]) -> np.ndarray:
    """ICD-05 section 5.2: F1 = Fa + (+1500, -400) um, F2 = Fa + (-1500, +400) um."""
    fa = np.asarray(fa_um, dtype=float)
    return np.array([fa + (1500.0, -400.0), fa + (-1500.0, 400.0)])
