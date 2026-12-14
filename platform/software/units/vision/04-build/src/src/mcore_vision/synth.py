"""Synthetic image renderer for tests and simulators (SW-VIS-R07, R14).

Model: the scene is a set of rectangles (bars) in the wafer plane, in micrometres. Each pixel's intensity is
the background plus the contrast of every bar convolved with a Gaussian effective PSF. The effective PSF is
the diffraction PSF (Gaussian fit to the Airy core, sigma = 0.21 lambda / NA) combined with the pixel box
(variance 1/12 px^2) and with defocus blur (geometric blur radius z * NA / sqrt(1 - NA^2), sigma = radius / 2).
A Gaussian is rotation invariant and separable in any orthonormal frame, so a blurred rotated rectangle is
exactly the product of two erf differences. This keeps sub-pixel positions exact, which the bias tests need.

Noise: photon shot noise (Poisson, normal approximation), read noise, 12-bit quantisation. Parameters default to
the PRS-OPT photon budget (optics_results.md section 6, 7): full well 10 ke-, 70 % fill on Au.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

# Abramowitz & Stegun 7.1.26 has 1.5e-7 absolute error; that is 1.5e-7 of the contrast, far below shot noise.
_P = 0.3275911
_A = (0.254829592, -0.284496736, 1.421413741, -1.453152027, 1.061405429)


def erf(x: np.ndarray) -> np.ndarray:
    """Vectorised error function (A&S 7.1.26), odd-symmetric by construction so it adds no position bias."""
    x = np.asarray(x, dtype=np.float64)
    s = np.sign(x)
    a = np.abs(x)
    t = 1.0 / (1.0 + _P * a)
    poly = t * (_A[0] + t * (_A[1] + t * (_A[2] + t * (_A[3] + t * _A[4]))))
    return s * (1.0 - poly * np.exp(-a * a))


def _box(d: np.ndarray, half: float, sigma: float) -> np.ndarray:
    """1-D box of half-width `half` blurred by a Gaussian of `sigma`, evaluated at distance d from its centre."""
    k = 1.0 / (np.sqrt(2.0) * sigma)
    return 0.5 * (erf((d + half) * k) - erf((d - half) * k))


@dataclass
class Bar:
    """A rectangle in the wafer plane (um). angle_rad rotates its length axis from +X."""

    cx: float
    cy: float
    length: float
    width: float
    angle_rad: float = 0.0
    contrast: float = -1.0  # fraction of background: -1 = dark feature on bright (scribed Au), +k = bright


def cross(cx: float, cy: float, arm: float, line: float, angle_rad: float = 0.0,
          contrast: float = -0.6) -> list[Bar]:
    """ICD-05 cross fiducial: two bars of full length `arm` and width `line`. The centre square is counted
    once (inclusion-exclusion with a negative overlap bar)."""
    return [
        Bar(cx, cy, arm, line, angle_rad, contrast),
        Bar(cx, cy, arm, line, angle_rad + np.pi / 2, contrast),
        Bar(cx, cy, line, line, angle_rad, -contrast),
    ]


def micrometer(x0: float, y0: float, pitch: float = 100.0, n: int = 12, line: float = 3.0, length: float = 60.0,
               angle_rad: float = 0.0, contrast: float = 3.0, line_errors: np.ndarray | None = None) -> list[Bar]:
    """Glass stage micrometer: n graduation lines along the scale axis (angle_rad from +X), each `line` wide and
    `length` long (every 5th 1.5x longer), chrome (bright) on glass. line_errors (um) perturb each line position
    along the scale axis, to model the certificate tolerance."""
    bars = []
    ca, sa = np.cos(angle_rad), np.sin(angle_rad)
    for k in range(n):
        e = 0.0 if line_errors is None else float(line_errors[k])
        s = k * pitch + e
        ln = length * (1.5 if k % 5 == 0 else 1.0)
        # lines are perpendicular to the scale axis; their long side sits on the scale baseline
        bars.append(Bar(x0 + s * ca - (ln / 2) * sa, y0 + s * sa + (ln / 2) * ca, ln, line,
                        angle_rad + np.pi / 2, contrast))
    return bars


@dataclass
class Optics:
    """Camera + optics as seen by the renderer. Defaults: PRS-OPT 10x / 200 mm, Basler a2A2448 (IMX250)."""

    um_per_px: float = 0.345
    theta_rad: float = 0.0  # rotation of image u-axis in the stage frame
    flip_v: bool = True  # image rows run opposite to stage +Y (typical camera mounting)
    aspect: float = 1.0  # v pixel scale / u pixel scale
    na: float = 0.28
    wavelength_um: float = 0.590
    sensor: tuple[int, int] = (2448, 2048)  # width, height

    def matrix(self) -> np.ndarray:
        """A (um/px): dS = A @ dp."""
        c, s = np.cos(self.theta_rad), np.sin(self.theta_rad)
        rot = np.array([[c, -s], [s, c]])
        sv = -self.aspect if self.flip_v else self.aspect
        return self.um_per_px * rot @ np.diag([1.0, sv])

    def axis_px(self) -> tuple[float, float]:
        """Pixel on the optical axis (sensor centre in full-frame coordinates)."""
        w, h = self.sensor
        return (w - 1) / 2.0, (h - 1) / 2.0

    def sigma_um(self, defocus_um: float = 0.0) -> float:
        psf = 0.21 * self.wavelength_um / self.na
        pix2 = self.um_per_px**2 / 12.0
        r = abs(defocus_um) * self.na / np.sqrt(1.0 - self.na**2)
        return float(np.sqrt(psf**2 + pix2 + (r / 2.0) ** 2))


@dataclass
class Noise:
    full_well_e: float = 10000.0
    fill: float = 0.70  # background level as a fraction of full well (PRS-OPT calcs section 6)
    read_e: float = 2.5
    bits: int = 12
    enabled: bool = True


@dataclass
class Scene:
    bars: list[Bar] = field(default_factory=list)
    texture_amp: float = 0.0  # optional low-amplitude random texture (for phase-correlation tests)
    texture_seed: int = 0
    period_um: float | None = None  # repeat the bars on a square lattice (a pattern over the whole chuck, e.g.
    # for the flatness map); bars must lie within +-period/2 of the origin


def render(scene: Scene, stage_xy_um: tuple[float, float], optics: Optics, roi: tuple[int, int, int, int],
           noise: Noise | None = None, defocus_um: float = 0.0, rng: np.random.Generator | None = None,
           ) -> np.ndarray:
    """Render the ROI (offset_x, offset_y, width, height) with the stage at stage_xy_um.

    A wafer point with chuck coordinate w appears at physical offset o = w + S from the optical axis and at
    pixel p = c0 + A^-1 o. Returns float electrons if noise is None, else uint16 digital numbers.
    """
    ox, oy, w, h = roi
    c0u, c0v = optics.axis_px()
    u = np.arange(ox, ox + w, dtype=np.float64) - c0u
    v = np.arange(oy, oy + h, dtype=np.float64) - c0v
    uu, vv = np.meshgrid(u, v)
    a = optics.matrix()
    px = a[0, 0] * uu + a[0, 1] * vv - stage_xy_um[0]  # wafer (chuck) coordinates of each pixel, um
    py = a[1, 0] * uu + a[1, 1] * vv - stage_xy_um[1]
    sig = optics.sigma_um(defocus_um)
    if scene.period_um:
        h = scene.period_um / 2.0
        px = np.mod(px + h, scene.period_um) - h
        py = np.mod(py + h, scene.period_um) - h
    rel = np.ones_like(px)
    xlo, xhi, ylo, yhi = px.min(), px.max(), py.min(), py.max()
    for b in scene.bars:
        # skip bars that cannot reach the ROI (exact to the erf tail at 8 sigma, < 1e-15 of the contrast)
        reach = 0.5 * np.hypot(b.length, b.width) + 8.0 * sig
        if b.cx + reach < xlo or b.cx - reach > xhi or b.cy + reach < ylo or b.cy - reach > yhi:
            continue
        c, s = np.cos(b.angle_rad), np.sin(b.angle_rad)
        dx, dy = px - b.cx, py - b.cy
        along = c * dx + s * dy
        across = -s * dx + c * dy
        rel += b.contrast * _box(along, b.length / 2, sig) * _box(across, b.width / 2, sig)
    if scene.texture_amp:
        trng = np.random.default_rng(scene.texture_seed)
        k = trng.normal(size=(6, 4))
        for kx, ky, ph, amp in k:
            rel += scene.texture_amp * 0.25 * amp * np.cos(0.05 * kx * px + 0.05 * ky * py + ph)
    nz = noise or Noise(enabled=False)
    sig_e = np.clip(rel, 0.0, None) * nz.full_well_e * nz.fill
    if noise is None:
        return sig_e
    rng = rng or np.random.default_rng()
    if nz.enabled:
        sig_e = sig_e + rng.normal(size=sig_e.shape) * np.sqrt(sig_e + nz.read_e**2)
    dn_max = 2**nz.bits - 1
    dn = np.clip(np.rint(sig_e / nz.full_well_e * dn_max), 0, dn_max)
    return dn.astype(np.uint16)
