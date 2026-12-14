"""Metrology on scribed lines (SW-VIS-R05). Line width and gap are implemented; vernier readout and defect
detection are specified in design.md and implemented in 04-build (they need TV-0 images to tune).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .subpixel import edges_rows


@dataclass
class WidthResult:
    width_um: float
    width_sd_um: float  # along-line scatter (edge roughness + noise)
    center_um: float  # relative to the ROI origin along the profile axis
    n_rows: int
    min_um: float
    max_um: float


def line_width(img: np.ndarray, guess_center_px: float, guess_width_px: float, um_per_px: float,
               dark: bool, sigma_px: float = 1.32, axis: str = "u") -> WidthResult:
    """Width of a straight line running along v (axis 'u' = profiles across u). For a scribed gap in Au the
    line is dark (dark=True); a remaining Au trace on oxide is bright. Edge = gradient centroid (no blur bias)."""
    im = np.asarray(img, dtype=np.float64)
    if axis == "v":
        im = im.T
    hw = int(np.ceil(4 * sigma_px))
    g = np.full(im.shape[0], float(guess_center_px))
    pol = -1 if dark else 1
    left = edges_rows(im, g - guess_width_px / 2, pol, hw)
    right = edges_rows(im, g + guess_width_px / 2, -pol, hw)
    w = (right - left) * um_per_px
    ok = np.isfinite(w)
    w = w[ok]
    c = 0.5 * (left + right)[ok] * um_per_px
    return WidthResult(float(w.mean()), float(w.std(ddof=1)), float(c.mean()), int(ok.sum()),
                       float(w.min()), float(w.max()))


def gap(img: np.ndarray, guess_center_px: float, guess_width_px: float, um_per_px: float,
        sigma_px: float = 1.32, axis: str = "u") -> WidthResult:
    """Scribed isolation gap in Au = a dark line on bright Au (SYS-004/005)."""
    return line_width(img, guess_center_px, guess_width_px, um_per_px, True, sigma_px, axis)


def vernier_readout(img: np.ndarray, pitch_main_um: float, pitch_vernier_um: float) -> float:
    """Overlay offset from the ICD-05 section 5.5 vernier pair. 04-build: per-bar centres via edges_rows, then
    the coincidence index from a parabola through |main - vernier| residuals (design.md R05)."""
    raise NotImplementedError("04-build: needs the ICD-05 vernier geometry (TBD-SW-CAM) and TV-0 images")


def scribe_defects(img: np.ndarray, nominal_width_um: float, um_per_px: float, tol_um: float = 2.0):
    """Opens/bridges/width excursions >= tol_um along a scribed line (design.md R05). 04-build."""
    raise NotImplementedError("04-build: tuned on TV-0 images (M2)")
