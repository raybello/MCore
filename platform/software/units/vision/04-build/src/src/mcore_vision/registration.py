"""Wafer registration (SW-VIS-R03): fiducials in the wafer frame Fw (ICD-03 section 3.1, ICD-05 sections 5.2
and 5.5) -> measured stage positions; similarity transform (x, y, theta, scale) by least squares.
Budget against SYS-006: design calcs section 4.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .fiducial import find_cross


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


# ---------------------------------------------------------------- registration procedures (R03)

@dataclass
class RegistrationResult:
    fit: Similarity
    nominal_um: np.ndarray  # wafer-frame positions used
    measured_um: np.ndarray  # stage position that puts each fiducial on the optical axis
    limit_um: float = 1.0  # R03: <= 1 um (3 sigma) location and fit residual

    @property
    def passed(self) -> bool:
        return bool(self.fit.residuals_um.max() <= self.limit_um)

    def site_stage_position(self, site_um: tuple[float, float]) -> np.ndarray:
        """Stage position that puts the wafer-frame point `site_um` on the optical axis."""
        return self.fit.apply(np.atleast_2d(site_um))[0]


def _spiral(rings: int) -> list[tuple[int, int]]:
    pts = [(0, 0)]
    for r in range(1, rings + 1):
        pts += [(i, j) for j in range(-r, r + 1) for i in range(-r, r + 1) if max(abs(i), abs(j)) == r]
    return pts


def acquire(tracker, stage, s0: np.ndarray, rings: int = 2, overlap: float = 0.5) -> np.ndarray:
    """Find a cross near stage position s0: one frame per stage position on a square spiral of steps of
    `overlap` x the smaller ROI side, until `fiducial.find_cross` accepts it. Returns the stage position that
    puts it on the optical axis. The search covers +-rings x step (2 rings x 0.5 x 1200 px x 0.345 um = +-414 um
    with a 1200 px ROI; full frame +-706 um), enough for the 0.5 deg prealign error at 34 mm (297 um)."""
    cal = tracker.calib
    roi = tracker.camera.roi
    step = overlap * min(roi[2], roi[3]) * float(np.mean([cal.um_per_px_u, cal.um_per_px_v]))
    for i, j in _spiral(rings):
        stage.move_to(float(s0[0] + i * step), float(s0[1] + j * step))
        f = tracker.camera.grab(1)[0]
        r = find_cross(f.data, tracker.spec)
        if r is not None:
            x, y, _ = stage.position()
            return cal.feature_stage_position((r.u + f.roi[0], r.v + f.roi[1]), (x, y))
    raise RuntimeError(f"fiducial not found within +-{rings * step:.0f} um of {tuple(np.round(s0, 1))}")


def measure_fiducials(tracker, stage, nominal_um: np.ndarray, guess: Similarity, frames: int | None = None,
                      ) -> np.ndarray:
    """Move the coarse stage so each fiducial should sit on the optical axis (from `guess`, e.g. the prealigner
    pose of ICD-03 within +-0.5 deg; refined after every fiducial found), acquire it (`acquire`), centre it on
    the axis, measure it with the tracker (25-frame mean, R02) and return the stage position that puts it
    exactly on the axis (CameraCalibration.feature_stage_position)."""
    if tracker.calib is None:
        raise ValueError("registration needs a camera calibration (stage coordinates)")
    nominal = np.asarray(nominal_um, dtype=float)
    out: list[tuple[float, float]] = []
    cur = guess
    for i, w in enumerate(nominal):
        if i == 1:  # one fiducial found: correct the translation of the guess
            d = np.array(out[0]) - guess.apply(nominal[:1])[0]
            cur = Similarity(guess.tx + d[0], guess.ty + d[1], guess.theta_rad, guess.scale, np.zeros(1), 0.0)
        elif i >= 2:  # two or more: rigid fit so far, so the rotation error of the guess is gone too
            cur = fit_similarity(nominal[:i], np.array(out), fix_scale=True)
        on_axis = acquire(tracker, stage, cur.apply(w[None, :])[0])
        stage.move_to(float(on_axis[0]), float(on_axis[1]))
        tracker._guess = tuple(tracker.calib.axis_px)
        x, y, _ = stage.position()
        m = tracker.measure((x, y), frames)
        out.append((m.values["x_um"], m.values["y_um"]))
    return np.array(out)


def register_global(tracker, stage, guess: Similarity, nominal_um: np.ndarray = GLOBAL_FIDUCIALS_UM,
                    frames: int | None = None, fix_scale: bool = False) -> RegistrationResult:
    """Wafer registration on the 4 ICD-05 section 5.5 global fiducials (review Q5): similarity (x, y, theta,
    scale) by least squares, residual per fiducial reported (SYS-006 case A, calcs section 4)."""
    meas = measure_fiducials(tracker, stage, nominal_um, guess, frames)
    return RegistrationResult(fit_similarity(nominal_um, meas, fix_scale), np.asarray(nominal_um, float), meas)


def reacquire_local(tracker, stage, glob: RegistrationResult, fa_um: tuple[float, float],
                    frames: int | None = None) -> RegistrationResult:
    """Re-acquire the local F1/F2 of field Fa after the last coarse move (system-requirements G-04, SYS-006
    case B): rigid fit (x, y, theta) of the two crosses, the scale kept from the global fit. Sites in that
    field are then reached with the fine stage from this result (calcs section 4: 2.62 um 3 sigma)."""
    nom = local_fiducials_um(fa_um)
    meas = measure_fiducials(tracker, stage, nom, glob.fit, frames)
    loc = fit_similarity(nom * glob.fit.scale, meas, fix_scale=True)
    loc.scale = glob.fit.scale
    return RegistrationResult(loc, nom, meas)
