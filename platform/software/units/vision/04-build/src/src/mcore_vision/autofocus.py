"""Autofocus by Z sweep (SW-VIS-R04, PRS-OPT-R05). Time and repeat budget: design calcs section 5.

Metric: normalised Tenengrad, mean(|grad I|^2) / mean(I)^2, so that LED or exposure drift does not move the
peak. Sweep: coarse steps of ~DOF/2 over the search range, then fine steps around the best coarse point; the
peak is the vertex of a parabola fitted to log(metric) of the top points (a Gaussian in z).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def sharpness(img: np.ndarray) -> float:
    im = np.asarray(img, dtype=np.float64)
    gx = im[:, 2:] - im[:, :-2]
    gy = im[2:, :] - im[:-2, :]
    m = im.mean()
    return float(((gx[1:-1, :] ** 2).mean() + (gy[:, 1:-1] ** 2).mean()) / (m * m + 1e-12))


def gaussian_peak(z: np.ndarray, m: np.ndarray, n_top: int = 5) -> float:
    """Vertex of a parabola through log(metric) of the n_top best samples around the maximum."""
    z = np.asarray(z, dtype=float)
    m = np.asarray(m, dtype=float)
    i = int(np.argmax(m))
    lo = max(0, i - n_top // 2)
    hi = min(len(z), lo + n_top)
    lo = max(0, hi - n_top)
    zz, mm = z[lo:hi], np.log(np.clip(m[lo:hi], 1e-30, None))
    c2, c1, _ = np.polyfit(zz - z[i], mm, 2)
    if c2 >= 0:
        return float(z[i])
    return float(z[i] - c1 / (2 * c2))


@dataclass
class FocusResult:
    z_best: float
    frames: int
    moves: int
    z_samples: np.ndarray
    metric: np.ndarray

    def time_s(self, frame_s: float, move_settle_s: float) -> float:
        return self.frames * frame_s + self.moves * move_settle_s


def autofocus(camera, stage, z_center: float, search_um: float = 30.0, coarse_step: float = 4.0,
              fine_step: float = 0.5, fine_half: float = 5.0, frames_per_step: int = 1) -> FocusResult:
    """Sweep Z (fine stage) and return the best-focus Z. The caller restores X/Y; only Z moves."""
    zs, ms = [], []
    moves = frames = 0

    def sample(z: float) -> float:
        nonlocal moves, frames
        stage.move_to(z=z)
        moves += 1
        fr = camera.grab(frames_per_step)
        frames += len(fr)
        return float(np.mean([sharpness(f.data) for f in fr]))

    coarse = np.arange(z_center - search_um, z_center + search_um + 1e-9, coarse_step)
    cm = np.array([sample(z) for z in coarse])
    zs += list(coarse)
    ms += list(cm)
    zc = gaussian_peak(coarse, cm, 3)
    fine = np.arange(zc - fine_half, zc + fine_half + 1e-9, fine_step)
    fm = np.array([sample(z) for z in fine])
    zs += list(fine)
    ms += list(fm)
    zb = gaussian_peak(fine, fm, 7)
    stage.move_to(z=zb)
    moves += 1
    return FocusResult(zb, frames, moves, np.array(zs), np.array(ms))
