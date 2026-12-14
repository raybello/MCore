"""Calibration (SW-VIS-R01, R11): pixel scale from the glass stage micrometer, stage-to-camera mapping, tool
working points and the nozzle offset. Error budgets: design calcs sections 2 and 3.

Calibration model
* A_coarse, A_fine (um/px, 2 x 2): dS = A @ dp, fitted from stage moves (affine least squares). They carry
  rotation, flip and shear exactly, but their magnitude inherits the stage scale error (coarse +-3 um over
  0.7 mm = 0.43 %, PRS-OPT calcs section 8), so
* the magnitude is replaced by the micrometer pixel scale: A = R(theta) . diag(s_u, +-s_v) with theta and the
  flip from the stage fit and s_u, s_v from the micrometer, measured with the scale along u and along v.
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import yaml

from .fiducial import CrossSpec, locate_cross
from .phasecorr import phase_correlate
from .subpixel import centroid_rows, fit_line


@dataclass
class CameraCalibration:
    """Contents of calib/cam-scope.yaml (ICD-06 section 6.4 `calibration:`)."""

    camera_serial: str
    um_per_px_u: float
    um_per_px_v: float
    theta_rad: float  # angle of the image u-axis in the stage frame
    flip_v: bool
    axis_px: tuple[float, float]  # optical-axis pixel (full-sensor coordinates)
    a_fine: list[list[float]] | None = None  # fine-stage mapping (own yaw, PRS-FST), um/px
    tool_wp_px: dict[str, tuple[float, float]] = field(default_factory=dict)
    nozzle_offset_um: tuple[float, float] | None = None
    created: str = field(default_factory=lambda: _dt.datetime.now(_dt.UTC).isoformat(timespec="seconds"))
    temperature_c: float | None = None
    notes: str = ""

    @property
    def id(self) -> str:
        return f"{self.camera_serial}@{self.created}"

    def matrix(self) -> np.ndarray:
        """A_coarse (um/px) with the micrometer magnitude."""
        c, s = np.cos(self.theta_rad), np.sin(self.theta_rad)
        sv = -self.um_per_px_v if self.flip_v else self.um_per_px_v
        return np.array([[c, -s], [s, c]]) @ np.diag([self.um_per_px_u, sv])

    def feature_stage_position(self, p_px: tuple[float, float], stage_xy: tuple[float, float],
                               fine: bool = False) -> np.ndarray:
        """Stage position that brings the feature seen at pixel p (full-sensor coordinates) onto the axis."""
        a = np.array(self.a_fine) if (fine and self.a_fine is not None) else self.matrix()
        return np.asarray(stage_xy, dtype=float) + a @ (np.asarray(self.axis_px) - np.asarray(p_px))

    def save(self, path: str | Path) -> None:
        d = asdict(self)
        d["axis_px"] = list(d["axis_px"])
        d["tool_wp_px"] = {k: list(v) for k, v in d["tool_wp_px"].items()}
        if d["nozzle_offset_um"] is not None:
            d["nozzle_offset_um"] = list(d["nozzle_offset_um"])
        Path(path).write_text(yaml.safe_dump(d, sort_keys=False))

    @classmethod
    def load(cls, path: str | Path) -> CameraCalibration:
        d = yaml.safe_load(Path(path).read_text())
        d["axis_px"] = tuple(d["axis_px"])
        d["tool_wp_px"] = {k: tuple(v) for k, v in (d.get("tool_wp_px") or {}).items()}
        if d.get("nozzle_offset_um") is not None:
            d["nozzle_offset_um"] = tuple(d["nozzle_offset_um"])
        return cls(**d)


# ---------------------------------------------------------------- stage mapping (R01: rotation, matrices)

@dataclass
class AffineFit:
    a: np.ndarray  # 2 x 2 um/px
    b: np.ndarray  # 2
    rms_um: float
    n: int

    def decompose(self) -> dict[str, float]:
        a = self.a
        su, sv = float(np.hypot(*a[:, 0])), float(np.hypot(*a[:, 1]))
        det = float(np.linalg.det(a))
        # rotation of the u-axis and of the v-axis; their mean is the camera rotation, half their
        # difference is the shear (zero for a square pixel grid), so both columns are used
        th_u = float(np.arctan2(a[1, 0], a[0, 0]))
        th_v = float(np.arctan2(a[0, 1], -a[1, 1])) if det < 0 else float(np.arctan2(-a[0, 1], a[1, 1]))
        theta = float(np.angle(np.exp(1j * th_u) + np.exp(1j * th_v)))
        # angle between the columns minus 90 deg (0 for a square pixel grid)
        cosang = float(a[:, 0] @ a[:, 1] / (su * sv))
        return {"um_per_px_u": su, "um_per_px_v": sv, "theta_rad": theta, "flip_v": float(det < 0),
                "shear_rad": float(np.arcsin(np.clip(cosang, -1, 1)))}


def fit_affine(pix: np.ndarray, stage: np.ndarray) -> AffineFit:
    """Least squares stage = A pix + b over N >= 3 non-collinear points."""
    pix = np.asarray(pix, dtype=float)
    stage = np.asarray(stage, dtype=float)
    m = np.hstack([pix, np.ones((len(pix), 1))])
    sol, *_ = np.linalg.lstsq(m, stage, rcond=None)
    res = stage - m @ sol
    return AffineFit(sol[:2].T, sol[2], float(np.sqrt(np.mean(np.sum(res**2, axis=1)))), len(pix))


def calibrate_stage_mapping(camera, stage, spec: CrossSpec, span_um: float = 300.0, n: int = 5,
                            frames: int = 1, a_nominal: np.ndarray | None = None) -> AffineFit:
    """Move the stage over an n x n grid of +-span_um around its current position with a cross in view, locate
    the cross (mean of `frames`) and fit dS = A dp against the stage *read-back* (the encoder sees the move
    error, so coarse repeatability does not enter; calcs section 3). Pixel positions are full-sensor px.
    a_nominal (um/px) predicts where the cross lands so the locator skips the coarse FFT search."""
    x0, y0, _ = stage.position()
    pix, pos = [], []
    first = None
    for dy in np.linspace(-span_um, span_um, n):
        for dx in np.linspace(-span_um, span_um, n):
            stage.move_to(x0 + dx, y0 + dy)
            s_now = stage.position()[:2]
            fr = camera.grab(frames)
            pts = []
            for f in fr:
                g = None
                if first is not None and a_nominal is not None:
                    pred = first[0] + np.linalg.solve(a_nominal, np.subtract(s_now, first[1]))
                    g = (pred[0] - f.roi[0], pred[1] - f.roi[1])
                r = locate_cross(f.data, spec, guess=g)
                pts.append((r.u + f.roi[0], r.v + f.roi[1]))
            p = np.mean(pts, axis=0)
            if first is None:
                first = (p, s_now)
            pix.append(p)
            pos.append(s_now)
    stage.move_to(x0, y0)
    return fit_affine(np.array(pix), np.array(pos))


def combine(fit: AffineFit | list[AffineFit], s_u: float, s_v: float, serial: str,
            axis_px: tuple[float, float]) -> tuple[CameraCalibration, dict[str, float]]:
    """Calibration = rotation/flip from the stage fit(s) (mean over locations) + magnitude from the micrometer.
    Also returns the stage scale error seen by the camera (information for PRS-CXY)."""
    fits = fit if isinstance(fit, list) else [fit]
    dec = [f.decompose() for f in fits]
    theta = float(np.mean([d["theta_rad"] for d in dec]))
    flip = dec[0]["flip_v"] > 0.5
    cal = CameraCalibration(serial, s_u, s_v, theta, flip, axis_px)
    info = {"theta_sd_rad": float(np.std([d["theta_rad"] for d in dec], ddof=1)) if len(dec) > 1 else np.nan,
            # true travel / encoder read-back - 1 (positive: the stage moves further than it reports)
            "stage_scale_err_x": float(s_u / np.mean([d["um_per_px_u"] for d in dec]) - 1.0),
            "stage_scale_err_y": float(s_v / np.mean([d["um_per_px_v"] for d in dec]) - 1.0),
            "shear_rad": float(np.mean([d["shear_rad"] for d in dec]))}
    return cal, info


# ---------------------------------------------------------------- pixel scale from the micrometer (R01, R11)

@dataclass
class MicrometerFit:
    um_per_px: float  # along the image axis that the scale was laid on
    pitch_px: float
    angle_rad: float  # tilt of the graduation lines from the perpendicular image axis
    n_lines: int
    rms_px: float  # residual of the line centres about the linear pitch model
    centers_px: np.ndarray  # line centres along the scale axis at the band centre
    indices: np.ndarray  # integer graduation index relative to the first line found


def find_graduations(img: np.ndarray, band: tuple[int, int], line_px: float, sigma_px: float = 1.32,
                     axis: str = "u", bright: bool = True) -> MicrometerFit:
    """Locate every graduation line crossing the row band [band[0], band[1]) (axis 'u': scale along u, lines
    along v). For axis 'v' the image is transposed. Each line: per-row centroid, straight-line fit, centre at
    the band middle. Then centre_k = a + pitch * k by least squares."""
    im = np.asarray(img, dtype=np.float64)
    if axis == "v":
        im = im.T
    b0, b1 = band
    strip = im[b0:b1]
    prof = strip.mean(axis=0)
    bg = float(np.median(prof))
    amp = (prof - bg) if bright else (bg - prof)
    thr = 0.5 * amp.max()
    above = amp > thr
    starts = np.flatnonzero(above[1:] & ~above[:-1]) + 1
    ends = np.flatnonzero(~above[1:] & above[:-1]) + 1
    if above[0]:
        starts = np.r_[0, starts]
    if above[-1]:
        ends = np.r_[ends, len(above)]
    hw = int(np.ceil(line_px / 2 + 3.0 * sigma_px))
    t = np.arange(b0, b1) - (b0 + b1 - 1) / 2.0
    centers, slopes = [], []
    for s, e in zip(starts, ends, strict=False):
        g = 0.5 * (s + e - 1)
        if g - hw < 0 or g + hw >= im.shape[1]:
            continue  # line cut by the image edge
        c = centroid_rows(strip, np.full(len(t), g), hw, dark=not bright, background=bg)
        a, b, _ = fit_line(t, c)
        centers.append(a)
        slopes.append(b)
    centers = np.array(centers)
    if len(centers) < 3:
        raise ValueError("fewer than 3 graduation lines found")
    d = np.diff(centers)
    p0 = float(np.median(d))
    k = np.rint((centers - centers[0]) / p0).astype(int)
    pitch, a0 = np.polyfit(k, centers, 1)
    rms = float(np.sqrt(np.mean((centers - (a0 + pitch * k)) ** 2)))
    ang = float(np.arctan(np.mean(slopes)))
    return MicrometerFit(float("nan"), float(pitch), ang, len(centers), rms, centers, k)


def pixel_scale_from_micrometer(img: np.ndarray, band: tuple[int, int], line_px: float, pitch_um: float = 100.0,
                                sigma_px: float = 1.32, axis: str = "u", bright: bool = True) -> MicrometerFit:
    f = find_graduations(img, band, line_px, sigma_px, axis, bright)
    f.um_per_px = pitch_um / (f.pitch_px * np.cos(f.angle_rad))
    return f


def combine_sections(fits: list[MicrometerFit]) -> tuple[float, float]:
    """Mean pixel scale over many scale sections and its standard error (k = 1). Averaging independent
    sections divides the per-line certificate error by sqrt(N) (calcs section 2)."""
    s = np.array([f.um_per_px for f in fits])
    return float(s.mean()), float(s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 1 else float("nan")


def nearest_line_offset(img: np.ndarray, band: tuple[int, int], line_px: float, um_per_px: float,
                        sigma_px: float = 1.32, axis: str = "u", bright: bool = True) -> tuple[float, int]:
    """R11 line finder for the PRS-CXY LUT: signed offset (um) of the graduation nearest the image centre
    from the centre column, and that line's index in the found set."""
    f = find_graduations(img, band, line_px, sigma_px, axis, bright)
    n = img.shape[1] if axis == "u" else img.shape[0]
    mid = (n - 1) / 2.0
    i = int(np.argmin(np.abs(f.centers_px - mid)))
    return float((f.centers_px[i] - mid) * um_per_px), i


# ---------------------------------------------------------------- tools (R01)

def tool_wp_update(ref_img: np.ndarray, ref_wp_px: tuple[float, float], img: np.ndarray) -> tuple[float, float]:
    """Working point after a re-docking: the tool tip image is phase-correlated against the reference image
    taken when the WP was first set (shift accuracy ~0.02 px = 7 nm, tests)."""
    du, dv, _ = phase_correlate(ref_img, img)
    return ref_wp_px[0] + du, ref_wp_px[1] + dv


def nozzle_offset_from_touch(touch_stage_xy: tuple[float, float], mark_stage_xy: tuple[float, float]
                             ) -> tuple[float, float]:
    """PRS-T4N-R06 test touch: the nozzle touches a sacrificial target with the stage at touch_stage_xy; the
    camera then finds the stage position that puts the mark on the optical axis (mark_stage_xy). The offset is
    the stage translation from 'under the nozzle' to 'under the camera'."""
    return (mark_stage_xy[0] - touch_stage_xy[0], mark_stage_xy[1] - touch_stage_xy[1])
