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


# ---------------------------------------------------------------- M1 calibration procedures (build-plan B3)

@dataclass
class MicrometerCertificate:
    """Stage micrometer LL-13 / ORD-012: 0.1 mm divisions over 50 mm.

    Until the certificate arrives (build-plan B5, review F2/Q3) each line is taken as +-1 um at k = 2, independent
    (sigma_line_um 0.5), and the whole 50 mm as +-1 um at each end (systematic pitch bound 2 um / 50 mm). If the
    certificate lists per-line deviations they go in `corrections_um` (graduation index -> um, + = towards higher
    index) and sigma_line_um becomes the certificate's own per-line uncertainty."""

    pitch_um: float = 100.0
    length_um: float = 50000.0
    sigma_line_um: float = 0.5
    end_error_um: float = 1.0
    corrections_um: dict[int, float] = field(default_factory=dict)

    @property
    def systematic_frac(self) -> float:
        """Bound on the mean pitch error (fraction): both end lines off by end_error_um in opposite senses."""
        return 2.0 * self.end_error_um / self.length_um

    def line_position_um(self, index: np.ndarray) -> np.ndarray:
        idx = np.asarray(index, dtype=int)
        return idx * self.pitch_um + np.array([self.corrections_um.get(int(i), 0.0) for i in idx])


@dataclass
class PixelScaleResult:
    """Pixel scale along one image axis from many micrometer sections (SW-VIS-R01, PRS-OPT-R06 <= 0.05 % k = 2)."""

    axis: str
    um_per_px: float
    sections_um_per_px: np.ndarray
    se_frac: float  # standard error of the mean over sections (k = 1), measured
    model_frac: float  # certificate per-line model / sqrt(N) (k = 1), calcs section 2
    systematic_frac: float
    residuals_um: np.ndarray  # line-centre residuals about each section's fit, all sections
    angle_rad: float  # mean tilt of the graduation lines in the image

    @property
    def expanded_frac(self) -> float:
        """k = 2: 2 x max(measured SE, certificate model), RSS with the systematic pitch bound."""
        return float(np.hypot(2.0 * max(self.se_frac, self.model_frac), self.systematic_frac))

    @property
    def passed(self) -> bool:
        return self.expanded_frac <= 5e-4


def calibrate_pixel_scale(camera, stage, band: tuple[int, int], line_px: float, axis: str = "u",
                          n_sections: int = 25, section_step_um: float = 2000.0, frames: int = 4,
                          cert: MicrometerCertificate | None = None, sigma_px: float = 1.32,
                          bright: bool = True, scale_sign: int = -1, index0: int = 0) -> PixelScaleResult:
    """Walk the micrometer through the field in n_sections steps of section_step_um along the stage axis that
    the scale lies on (X for axis 'u', Y for axis 'v'), fit the graduation lines of each section against their
    certified positions and average the sections (calcs section 2: 25 sections, 0.031 % k = 2).

    The graduation index of each line comes from the stage read-back (stage accuracy 3 um << 50 um half pitch);
    scale_sign is the sign of (line index increase) per (stage move) in the image: -1 when the scale's index runs
    along +stage axis, because moving the stage by +d shifts the scale by +d in the camera frame, so the line now
    on a given pixel has a lower index. index0 is the certificate index of the first line found in the first
    section (the operator starts with a long 5th line at the left edge). Both only matter for per-line
    certificate corrections."""
    cert = cert or MicrometerCertificate()
    k_ax = 0 if axis == "u" else 1
    start = stage.position()
    scales, resid, angles = [], [], []
    xs: np.ndarray | None = None
    for i in range(n_sections):
        target = list(start[:2])
        target[k_ax] = start[k_ax] + i * section_step_um
        stage.move_to(*target)
        moved = stage.position()[k_ax] - start[k_ax]
        imgs = [f.data.astype(np.float64) for f in camera.grab(frames)]
        img = np.mean(imgs, axis=0)
        f = find_graduations(img, band, line_px, sigma_px, axis, bright)
        base = int(np.rint(scale_sign * moved / cert.pitch_um))
        pos = cert.line_position_um(index0 + base + f.indices) - (index0 + base) * cert.pitch_um
        slope, icpt = np.polyfit(pos, f.centers_px, 1)  # px per um along the scale
        s = 1.0 / (slope * np.cos(f.angle_rad))
        scales.append(abs(s))
        resid.append((f.centers_px - (icpt + slope * pos)) * abs(s))
        angles.append(f.angle_rad)
        xs = pos
    stage.move_to(*start[:2])
    sc = np.array(scales)
    assert xs is not None
    sxx = float(np.sum((xs - xs.mean()) ** 2))
    model = cert.sigma_line_um / np.sqrt(sxx) / np.sqrt(len(sc))
    se = float(sc.std(ddof=1) / np.sqrt(len(sc)) / sc.mean()) if len(sc) > 1 else float("nan")
    return PixelScaleResult(axis, float(sc.mean()), sc, se, float(model), cert.systematic_frac,
                            np.concatenate(resid), float(np.mean(angles)))


def rotation_model_sigma_rad(span_um: float, n: int, read_noise_um: float) -> float:
    """Analytic 1-sigma of the camera rotation from one n x n grid of +-span_um, read-back noise per axis
    read_noise_um, using both matrix columns (calcs section 3). Checked in 04-build (R-f): a 3000-location
    Monte Carlo of `calibrate_stage_mapping` agrees to 0.2 %, the design's 1.5x factor was sampling error of a
    16-location estimate (04-build/calcs/rf_rotation_mc_results.md)."""
    xs = np.linspace(-span_um, span_um, n)
    return float(read_noise_um / np.sqrt(n * np.sum(xs**2)) / np.sqrt(2.0))


@dataclass
class RotationResult:
    """Camera-to-stage rotation over many grid locations (SW-VIS-R01, PRS-OPT-R06 <= 0.05 mrad k = 2)."""

    fits: list[AffineFit]
    locations_um: np.ndarray
    theta_rad: float
    theta_per_location_rad: np.ndarray
    sd_rad: float  # scatter between locations (k = 1)
    model_rad: float  # analytic per-grid sigma for the stated read-back noise
    stage_scale_err: tuple[float, float]
    shear_rad: float

    @property
    def expanded_rad(self) -> float:
        """k = 2 of the mean over locations, from the measured scatter."""
        return float(2.0 * self.sd_rad / np.sqrt(len(self.fits)))

    @property
    def model_ratio(self) -> float:
        """Measured / analytic scatter. ~1 when the read-back noise is as stated; the 95 % band for 25
        locations is 0.72-1.28 (chi distribution, 24 dof). Outside it, yaw between locations (risk R-c) or
        more read-back noise than stated."""
        return float(self.sd_rad / self.model_rad) if self.model_rad > 0 else float("nan")

    @property
    def passed(self) -> bool:
        return self.expanded_rad <= 0.05e-3


def calibrate_rotation(camera, stage, spec: CrossSpec, locations_um: np.ndarray, s_u: float, s_v: float,
                       span_um: float = 250.0, n: int = 5, frames: int = 1, a_nominal: np.ndarray | None = None,
                       read_noise_um: float = float(np.hypot(0.05, 0.085))) -> RotationResult:
    """M1 rotation calibration: a cross on the chuck, the coarse stage moved to each of `locations_um` (offsets
    from the start position, e.g. 25 spread over the travel) and an n x n grid of +-span_um fitted at each
    (calibrate_stage_mapping). s_u, s_v: micrometer pixel scales, used for the stage-scale information.
    read_noise_um: encoder noise RSS LUT ripple (PRS-CXY, calcs section 3) for the model check."""
    x0, y0, _ = stage.position()
    fits = []
    for dx, dy in np.asarray(locations_um, dtype=float):
        stage.move_to(x0 + dx, y0 + dy)
        fits.append(calibrate_stage_mapping(camera, stage, spec, span_um, n, frames, a_nominal))
    stage.move_to(x0, y0)
    th = np.array([f.decompose()["theta_rad"] for f in fits])
    _, info = combine(fits, s_u, s_v, getattr(camera, "serial", ""), (0.0, 0.0))
    return RotationResult(fits, np.asarray(locations_um, dtype=float), float(th.mean()), th,
                          float(th.std(ddof=1)) if len(th) > 1 else float("nan"),
                          rotation_model_sigma_rad(span_um, n, read_noise_um),
                          (info["stage_scale_err_x"], info["stage_scale_err_y"]), info["shear_rad"])


def build_calibration(scale_u: PixelScaleResult, scale_v: PixelScaleResult, rot: RotationResult, serial: str,
                      axis_px: tuple[float, float], fine: RotationResult | None = None) -> CameraCalibration:
    """calib/cam-scope.yaml contents: micrometer magnitudes, rotation and flip from the coarse-stage fits, the
    fine-stage matrix from its own fits (mean A, magnitude replaced by the micrometer)."""
    cal, _ = combine(rot.fits, scale_u.um_per_px, scale_v.um_per_px, serial, axis_px)
    cal.theta_rad = rot.theta_rad
    if fine is not None:
        c, s = np.cos(fine.theta_rad), np.sin(fine.theta_rad)
        sv = -scale_v.um_per_px if cal.flip_v else scale_v.um_per_px
        cal.a_fine = (np.array([[c, -s], [s, c]]) @ np.diag([scale_u.um_per_px, sv])).tolist()
    cal.notes = (f"scale u {scale_u.expanded_frac * 100:.4f} % k=2, v {scale_v.expanded_frac * 100:.4f} % k=2, "
                 f"rotation {rot.expanded_rad * 1e3:.4f} mrad k=2 over {len(rot.fits)} locations")
    return cal
