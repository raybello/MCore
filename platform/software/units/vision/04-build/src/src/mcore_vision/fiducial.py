"""Cross-fiducial locator (SW-VIS-R02, R03, R08-R10).

Method (design.md "Fiducial locator"):
1. coarse: FFT cross-correlation with a rendered template of the expected cross (integer peak + parabola),
   unless a guess is given (tracking: the previous position);
2. fine: every image row crossing the vertical arm gives a sub-pixel line centre (mean of the two gradient-
   centroid edges); every column crossing the horizontal arm likewise. Rows/columns near the cross centre and
   near the arm ends are excluded (margin = 4 sigma + 2 px). A straight line is fitted to each arm and the
   fiducial position is the intersection, so a small rotation of the cross costs nothing;
3. the fine step is repeated once from the refined position.
All rows of an arm average the noise: N rows x 2 edges, see calcs section 1.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .subpixel import centroid_rows, edges_rows, fit_line, parabolic_peak


@dataclass
class CrossSpec:
    """Expected cross geometry in pixels (from ICD-05 sizes divided by the pixel scale)."""

    arm_px: float  # full length of one bar
    line_px: float  # line width
    dark: bool = True  # scribed cross in Au = dark on bright
    sigma_px: float = 1.32  # effective blur (synth.Optics.sigma_um / um_per_px)

    @classmethod
    def from_um(cls, arm_um: float, line_um: float, um_per_px: float, dark: bool = True,
                sigma_um: float = 0.455) -> CrossSpec:
        return cls(arm_um / um_per_px, line_um / um_per_px, dark, sigma_um / um_per_px)


@dataclass
class FiducialResult:
    u: float
    v: float
    angle_v_rad: float  # tilt of the vertical arm (du/dv)
    angle_h_rad: float  # tilt of the horizontal arm (dv/du)
    rms_v_px: float  # residual of the per-row centres about the fitted vertical-arm line
    rms_h_px: float
    n_v: int
    n_h: int

    @property
    def ok(self) -> bool:
        return bool(np.isfinite(self.u) and np.isfinite(self.v) and self.n_v >= 10 and self.n_h >= 10)

    def sigma_px(self) -> tuple[float, float]:
        """Formal 1-sigma of (u, v) from the arm residuals (white-noise assumption)."""
        return self.rms_v_px / np.sqrt(max(self.n_v, 1)), self.rms_h_px / np.sqrt(max(self.n_h, 1))


def _template(spec: CrossSpec) -> np.ndarray:
    from .synth import _box

    n = int(2 ** np.ceil(np.log2(spec.arm_px * 1.3)))
    c = (n - 1) / 2.0
    y, x = np.mgrid[0:n, 0:n] - c
    s = max(spec.sigma_px, 0.8)
    b1 = _box(x, spec.line_px / 2, s) * _box(y, spec.arm_px / 2, s)
    b2 = _box(y, spec.line_px / 2, s) * _box(x, spec.arm_px / 2, s)
    sq = _box(x, spec.line_px / 2, s) * _box(y, spec.line_px / 2, s)
    t = b1 + b2 - sq
    t = -t if spec.dark else t
    return t - t.mean()


def coarse_locate(img: np.ndarray, spec: CrossSpec) -> tuple[float, float, float]:
    """FFT cross-correlation peak. Returns (u, v, normalised peak height)."""
    im = np.asarray(img, dtype=np.float64)
    im = im - im.mean()
    t = _template(spec)
    h, w = im.shape
    th, tw = t.shape
    ph, pw = h + th, w + tw
    f = np.fft.rfft2(im, (ph, pw)) * np.conj(np.fft.rfft2(t, (ph, pw)))
    cc = np.fft.irfft2(f, (ph, pw))
    k = int(np.argmax(cc))
    iy, ix = divmod(k, pw)
    dy = parabolic_peak(cc[(iy - 1) % ph, ix], cc[iy, ix], cc[(iy + 1) % ph, ix])
    dx = parabolic_peak(cc[iy, (ix - 1) % pw], cc[iy, ix], cc[iy, (ix + 1) % pw])
    cy = (iy + dy) % ph
    cx = (ix + dx) % pw
    cy = cy - ph if cy > h else cy
    cx = cx - pw if cx > w else cx
    c = (th - 1) / 2.0
    norm = cc[iy, ix] / (np.linalg.norm(im) * np.linalg.norm(t) + 1e-12)
    return float(cx + c), float(cy + c), float(norm)


def _arm(img: np.ndarray, spec: CrossSpec, u0: float, v0: float, slope: float, vertical: bool):
    """Per-row (vertical arm) or per-column (horizontal arm) line centres. Returns (t, centre) where t is the
    offset along the arm from the cross centre."""
    im = img if vertical else img.T
    a0, b0 = (u0, v0) if vertical else (v0, u0)  # a = across the arm, b = along the arm
    m = 4.0 * spec.sigma_px + 2.0
    half_l, half_w = spec.arm_px / 2.0, spec.line_px / 2.0
    ts = np.concatenate([np.arange(np.ceil(-half_l + m), np.floor(-half_w - m) + 1),
                         np.arange(np.ceil(half_w + m), np.floor(half_l - m) + 1)])
    rows = np.rint(b0 + ts).astype(int)
    ok = (rows >= 0) & (rows < im.shape[0])
    rows, ts = rows[ok], rows[ok] - b0
    guess = a0 + slope * ts
    pad = int(np.ceil(half_w + 4 * spec.sigma_px + 8))
    lo = int(max(0, np.floor(guess.min()) - pad))
    hi = int(min(im.shape[1], np.ceil(guess.max()) + pad + 1))
    strip = np.asarray(im[rows, lo:hi], dtype=np.float64)
    g = guess - lo
    hw = int(np.ceil(4.0 * spec.sigma_px))
    if spec.line_px > 6.0 * spec.sigma_px:
        pol = -1 if spec.dark else 1
        left = edges_rows(strip, g - half_w, pol, hw)
        right = edges_rows(strip, g + half_w, -pol, hw)
        c = 0.5 * (left + right)
    else:
        bg = float(np.median(strip[:, : max(2, hw)]))
        c = centroid_rows(strip, g, int(np.ceil(half_w + 3 * spec.sigma_px)), spec.dark, bg)
    return ts, c + lo


def locate_cross(img: np.ndarray, spec: CrossSpec, guess: tuple[float, float] | None = None,
                 passes: int = 2) -> FiducialResult:
    """Sub-pixel centre (u, v) of a cross fiducial in pixel coordinates of `img`."""
    if guess is None:
        u0, v0, _ = coarse_locate(img, spec)
    else:
        u0, v0 = guess
    sv = sh = 0.0
    res = None
    for _ in range(passes):
        tv, cv = _arm(img, spec, u0, v0, sv, vertical=True)
        th, ch = _arm(img, spec, u0, v0, sh, vertical=False)
        a1, b1, r1 = fit_line(tv, cv)  # u = a1 + b1 (v - v0)
        a2, b2, r2 = fit_line(th, ch)  # v = a2 + b2 (u - u0)
        du = ((a1 - u0) + b1 * (a2 - v0)) / (1.0 - b1 * b2)
        dv = (a2 - v0) + b2 * du
        u0, v0, sv, sh = u0 + du, v0 + dv, b1, b2
        res = FiducialResult(u0, v0, float(np.arctan(b1)), float(np.arctan(b2)), r1, r2,
                             int(np.isfinite(cv).sum()), int(np.isfinite(ch).sum()))
    assert res is not None
    return res


def find_cross(img: np.ndarray, spec: CrossSpec, min_score: float = 0.6) -> FiducialResult | None:
    """Acquisition (no guess): coarse correlation, accepted when the normalised peak is >= min_score (a full
    cross in a noisy frame scores 0.8-0.99; half out of view or empty < 0.4) and the centre is at least a line
    width inside the image; then the fine fit. None when no cross is found, so the caller can search."""
    u, v, score = coarse_locate(img, spec)
    h, w = img.shape
    m = spec.line_px
    if score < min_score or not (m <= u <= w - 1 - m and m <= v <= h - 1 - m):
        return None
    try:
        r = locate_cross(img, spec, guess=(u, v))
    except (IndexError, ValueError, np.linalg.LinAlgError):
        return None
    return r if r.ok else None
