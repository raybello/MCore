"""Sub-pixel primitives (SW-VIS-R02, R05, R11).

Two estimators, chosen by line width relative to the blur (design.md "Sub-pixel method"):
* edges: the gradient of a blurred step is the PSF, a near-Gaussian with sigma >= 1.3 px. The sampling
  (aliasing) error of its centroid is ~exp(-2 pi^2 sigma^2) < 1e-6 px; window truncation at +-4 sigma adds
  < 1e-3 px. A line's centre is the mean of its two
  edges and its width is their difference (no blur bias for a symmetric PSF).
* centroid: for lines narrower than ~6 sigma the two edge peaks merge; the background-subtracted intensity
  centroid in a window re-centred on the estimate is used instead.
"""
from __future__ import annotations

import numpy as np


def parabolic_peak(y_m: float, y_0: float, y_p: float) -> float:
    """Offset (-0.5..0.5) of the vertex of the parabola through three equally spaced samples."""
    den = y_m - 2.0 * y_0 + y_p
    if den == 0:
        return 0.0
    return float(np.clip(0.5 * (y_m - y_p) / den, -0.5, 0.5))


def edges_rows(strip: np.ndarray, guess: np.ndarray, polarity: int, half_window: int = 6,
               iters: int = 2) -> np.ndarray:
    """Vectorised gradient_edge for every row of a 2-D strip; guess is one column position per row."""
    s = np.asarray(strip, dtype=np.float64)
    g = np.zeros_like(s)
    g[:, 1:-1] = 0.5 * (s[:, 2:] - s[:, :-2]) * polarity
    np.clip(g, 0.0, None, out=g)
    rows = np.arange(s.shape[0])[:, None]
    off = np.arange(-half_window, half_window + 1)[None, :]
    c = np.asarray(guess, dtype=np.float64).copy()
    for _ in range(iters + 1):
        idx = np.clip(np.rint(c).astype(int)[:, None] + off, 1, s.shape[1] - 2)
        w = g[rows, idx]
        tot = w.sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            c = np.where(tot > 0, (w * idx).sum(axis=1) / tot, np.nan)
        if np.isnan(c).all():
            break
        c = np.where(np.isnan(c), guess, c)
    return c


def centroid_rows(strip: np.ndarray, guess: np.ndarray, half_window: int, dark: bool, background: float,
                  iters: int = 3) -> np.ndarray:
    """Vectorised line_centroid for every row of a 2-D strip."""
    s = np.asarray(strip, dtype=np.float64)
    sig = (background - s) if dark else (s - background)
    np.clip(sig, 0.0, None, out=sig)
    rows = np.arange(s.shape[0])[:, None]
    off = np.arange(-half_window, half_window + 1)[None, :]
    c = np.asarray(guess, dtype=np.float64).copy()
    for _ in range(iters):
        idx = np.clip(np.rint(c).astype(int)[:, None] + off, 0, s.shape[1] - 1)
        w = sig[rows, idx]
        tot = w.sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            c = np.where(tot > 0, (w * idx).sum(axis=1) / tot, np.nan)
    return c


def fit_line(t: np.ndarray, x: np.ndarray, reject_sigma: float = 4.0) -> tuple[float, float, float]:
    """Least-squares x = a + b t with one pass of outlier rejection. Returns (a, b, rms) with t centred at 0."""
    t = np.asarray(t, dtype=np.float64)
    x = np.asarray(x, dtype=np.float64)
    ok = np.isfinite(x)
    for _ in range(2):
        b, a = np.polyfit(t[ok], x[ok], 1)
        r = x - (a + b * t)
        rms = float(np.sqrt(np.mean(r[ok] ** 2)))
        new = ok & (np.abs(r) <= reject_sigma * max(rms, 1e-9))
        if new.sum() == ok.sum():
            break
        ok = new
    return float(a), float(b), rms
