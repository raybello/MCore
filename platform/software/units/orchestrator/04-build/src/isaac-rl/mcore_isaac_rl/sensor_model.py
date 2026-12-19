"""Camera sensor post-processing for RTX frames (MCORE-270): optics blur, distortion, exposure, noise, ADC.

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC Phase 2b)

RTX renders geometric optics: a perfect pinhole / orthographic image with no diffraction, no depth of field and
no sensor. This module turns a rendered linear luminance frame into what the camera delivers, with the same physics
SW-VIS uses for its synthetic images (``mcore_vision.synth``), so SW-VIS sees RTX frames and its own simulator
under one model:

1. pixel integration: the frame is rendered ``supersample`` x finer and box-averaged (pixel area);
2. optical blur: Gaussian, sigma^2 = (0.21 lambda / NA)^2 (Airy core) + (geometric thin-lens defocus radius / 2)^2,
   in object-space micrometres converted to pixels (``CameraSpec.psf_sigma_um``, ``defocus_sigma_um``);
3. radial distortion k1 with the quoted TV distortion at the sensor corner (FDR-UPC < 0.1 %), none if UNVERIFIED 0;
4. exposure: the bright reference (Au for cam-scope) at ``fill`` x full well;
5. photon shot noise (Poisson, normal approximation) + read noise, quantised to ``bits``.

All functions take an array module ``xp`` (``numpy`` or ``torch``) so the live bridge runs the identical code on the
GPU, and CI tests it with NumPy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from .camera_spec import CameraSpec


def _cat(xp: Any, arrs: list, axis: int):
    return xp.concatenate(arrs, axis)


def gaussian_kernel(sigma_px: float) -> np.ndarray:
    """Normalised 1-D Gaussian taps out to 4 sigma (at least the centre tap)."""
    if sigma_px <= 1e-6:
        return np.ones(1)
    r = max(1, int(math.ceil(4.0 * sigma_px)))
    x = np.arange(-r, r + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma_px) ** 2)
    return k / k.sum()


def _blur_torch(img, k: np.ndarray, xp: Any):
    """Same separable blur as ``blur`` as two ``conv2d`` passes with replicate padding (one kernel each, GPU)."""
    f = xp.nn.functional
    r = len(k) // 2
    w = xp.as_tensor(k, dtype=img.dtype, device=img.device)
    x = img[None, None]
    x = f.conv2d(f.pad(x, (r, r, 0, 0), mode="replicate"), w.view(1, 1, 1, -1))
    x = f.conv2d(f.pad(x, (0, 0, r, r), mode="replicate"), w.view(1, 1, -1, 1))
    return x[0, 0]


def blur(img, sigma_px: float, xp: Any = np):
    """Separable Gaussian blur with edge replication (numpy: shift-and-add; torch: two conv2d passes)."""
    k = gaussian_kernel(sigma_px)
    r = len(k) // 2
    if r == 0:
        return img
    if xp is not np and hasattr(xp, "nn"):
        return _blur_torch(img, k, xp)
    out = img
    for axis in (0, 1):
        n = out.shape[axis]
        first = out[0:1] if axis == 0 else out[:, 0:1]
        last = out[n - 1:n] if axis == 0 else out[:, n - 1:n]
        padded = _cat(xp, [first] * r + [out] + [last] * r, axis)
        acc = None
        for i, w in enumerate(k):
            sl = padded[i:i + n] if axis == 0 else padded[:, i:i + n]
            acc = sl * float(w) if acc is None else acc + sl * float(w)
        out = acc
    return out


def box_downsample(img, factor: int):
    """Average ``factor`` x ``factor`` blocks (pixel integration of a supersampled render)."""
    if factor <= 1:
        return img
    h, w = img.shape[0] // factor, img.shape[1] // factor
    v = img[: h * factor, : w * factor].reshape(h, factor, w, factor)
    return v.mean(3).mean(1)


def radial_distort_coords(h: int, w: int, distortion_pct: float):
    """Source sampling coordinates for barrel distortion with ``distortion_pct`` at the sensor corner."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    rmax2 = cx * cx + cy * cy
    k1 = -distortion_pct / 100.0  # barrel: r_d = r (1 + k1 (r / r_max)^2)
    rr = ((xx - cx) ** 2 + (yy - cy) ** 2) / rmax2
    s = 1.0 + k1 * rr
    return cy + (yy - cy) / s, cx + (xx - cx) / s


def bilinear_sample(img: np.ndarray, sy: np.ndarray, sx: np.ndarray) -> np.ndarray:
    h, w = img.shape
    y0 = np.clip(np.floor(sy).astype(int), 0, h - 2)
    x0 = np.clip(np.floor(sx).astype(int), 0, w - 2)
    fy, fx = np.clip(sy - y0, 0, 1), np.clip(sx - x0, 0, 1)
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


@dataclass
class SensorModel:
    """Camera sensor for one ``CameraSpec``. ``white_level`` = rendered luminance of the bright reference."""

    spec: CameraSpec
    white_level: float = 1.0
    supersample: int = 1
    noise: bool = True
    output_scale_px: float = 1.0  # object-space um per output px / spec um per px (1.0 = native sampling)

    @property
    def um_per_px(self) -> float:
        return self.spec.um_per_px * self.output_scale_px

    def blur_sigma_px(self, defocus_um: float = 0.0) -> float:
        s = math.hypot(self.spec.psf_sigma_um(), self.spec.defocus_sigma_um(defocus_um))
        return s / self.um_per_px

    def electrons(self, lum, defocus_um: float = 0.0, xp: Any = np):
        """Rendered linear luminance (supersampled) -> expected electrons per pixel (no noise)."""
        img = box_downsample(lum, self.supersample)
        img = blur(img, self.blur_sigma_px(defocus_um), xp)
        dist = self.spec.distortion_pct.value if self.spec.distortion_pct is not None else 0.0
        if dist and xp is np:
            sy, sx = radial_distort_coords(img.shape[0], img.shape[1], float(dist))
            img = bilinear_sample(np.asarray(img, dtype=np.float64), sy, sx)
        fw = float(self.spec.full_well_e.value)
        rel = img / max(self.white_level, 1e-12)
        e = rel * (fw * float(self.spec.fill.value))
        return e.clip(0.0, None) if xp is np else e.clamp(min=0.0)

    def digitise(self, e, rng: Any = None, xp: Any = np):
        """Electrons -> digital numbers with shot + read noise and ``bits`` quantisation."""
        fw = float(self.spec.full_well_e.value)
        read = float(self.spec.read_noise_e.value)
        dn_max = 2 ** self.spec.bits - 1
        if self.noise:
            if xp is np:
                rng = rng if rng is not None else np.random.default_rng()
                e = e + rng.normal(size=e.shape) * np.sqrt(e + read * read)
            else:
                e = e + xp.randn_like(e) * xp.sqrt(e + read * read)
        dn = e / fw * dn_max
        if xp is np:
            return np.clip(np.rint(dn), 0, dn_max).astype(np.uint16 if self.spec.bits > 8 else np.uint8)
        return dn.round().clamp(0, dn_max)

    def apply(self, lum, defocus_um: float = 0.0, rng: Any = None, xp: Any = np):
        return self.digitise(self.electrons(lum, defocus_um, xp), rng, xp)


def apply_rgb(model: SensorModel, rgb, rng: Any = None, xp: Any = np):
    """RGB overview camera (cam-spare): the tone-mapped 8-bit RTX colour frame (RTX auto exposure) as the signal,
    box-integrated by ``model.supersample``, with shot and read noise per channel at the camera's full well and
    8-bit quantisation. No lens blur: the wide-angle PSF is well below one pixel. Returns (h, w, 3) uint8."""
    c = rgb[..., :3]
    c = c.astype(np.float64) / 255.0 if xp is np else c.float() / 255.0
    f = model.supersample
    if f > 1:
        h, w = c.shape[0] // f, c.shape[1] // f
        v = c[: h * f, : w * f].reshape(h, f, w, f, 3)
        c = v.mean(3).mean(1)
    fw = float(model.spec.full_well_e.value)
    read = float(model.spec.read_noise_e.value)
    e = c * fw
    if model.noise:
        if xp is np:
            rng = rng if rng is not None else np.random.default_rng()
            e = e + rng.normal(size=e.shape) * np.sqrt(e + read * read)
        else:
            e = e + xp.randn_like(e) * xp.sqrt(e + read * read)
    dn = e / fw * 255.0
    if xp is np:
        return np.clip(np.rint(dn), 0, 255).astype(np.uint8)
    return dn.round().clamp(0, 255).to(xp.uint8)


def luminance(rgb, xp: Any = np):
    """Mono response of an RGB(A) render (equal weights: the scene is lit by one narrow-band source and the material
    albedos are set to their reflectance at that wavelength, so the three channels carry the same value)."""
    c = rgb[..., :3]
    c = c.astype(np.float64) if xp is np else c.float()
    return c.mean(-1) if xp is np else c.mean(dim=-1)


def to_display_u8(dn, bits: int, xp: Any = np):
    """Scale a ``bits``-deep frame to 8 bits for the operator stream."""
    shift = max(0, bits - 8)
    if xp is np:
        return (np.asarray(dn, dtype=np.uint32) >> shift).astype(np.uint8)
    return (dn / float(2**shift)).floor().clamp(0, 255).to(xp.uint8)
