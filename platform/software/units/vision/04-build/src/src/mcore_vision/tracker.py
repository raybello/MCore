"""Fiducial tracking service (SW-VIS-R02, R08-R10, R12): grab N frames, locate the cross in each, return the
mean in pixel and stage coordinates with its scatter. The previous position seeds the next search (no FFT).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .calibration import CameraCalibration
from .fiducial import CrossSpec, locate_cross
from .types import Measurement


@dataclass
class Tracker:
    camera: object  # camera.Camera protocol
    spec: CrossSpec
    calib: CameraCalibration | None = None
    frames: int = 25  # R02: <= 25 frames (0.33 s at 75 fps)
    _guess: tuple[float, float] | None = None  # full-sensor px

    def locate_px(self, n: int | None = None) -> tuple[np.ndarray, list]:
        fr = self.camera.grab(n or self.frames)
        pts = []
        for f in fr:
            g = None if self._guess is None else (self._guess[0] - f.roi[0], self._guess[1] - f.roi[1])
            r = locate_cross(f.data, self.spec, guess=g)
            if not r.ok:
                self._guess = None
                r = locate_cross(f.data, self.spec)
            p = (r.u + f.roi[0], r.v + f.roi[1])
            self._guess = p
            pts.append(p)
        return np.array(pts), fr

    def measure(self, stage_xy: tuple[float, float] = (0.0, 0.0), n: int | None = None) -> Measurement:
        pts, fr = self.locate_px(n)
        mean = pts.mean(0)
        sd = pts.std(0, ddof=1) if len(pts) > 1 else np.array([np.nan, np.nan])
        vals = {"u_px": float(mean[0]), "v_px": float(mean[1])}
        unc = {"u_px": float(sd[0] / np.sqrt(len(pts))), "v_px": float(sd[1] / np.sqrt(len(pts)))}
        cal_id = ""
        if self.calib is not None:
            xy = self.calib.feature_stage_position(tuple(mean), stage_xy)
            vals.update({"x_um": float(xy[0]), "y_um": float(xy[1])})
            cal_id = self.calib.id
        return Measurement("fiducial", vals, unc, cal_id, fr[0].serial, fr[0].exposure_us,
                           extra={"frames": len(pts), "frame_ids": [f.frame_id for f in fr]})


@dataclass
class TrackingNoise:
    """R02 / PRS-OPT-R07: RMS per axis of the means of `frames` frames of a static fiducial."""

    means_um: np.ndarray  # n_means x 2 (x, y) in stage um (u, v x pixel scale without a calibration)
    single_um: np.ndarray  # every frame, n_means * frames x 2
    frames: int
    limit_um: float = 0.020

    @property
    def rms_um(self) -> tuple[float, float]:
        sd = self.means_um.std(axis=0, ddof=1)
        return float(sd[0]), float(sd[1])

    @property
    def single_frame_rms_um(self) -> tuple[float, float]:
        """Scatter of single frames about their own 25-frame mean (the white part: algorithm + vibration)."""
        n = self.frames
        r = self.single_um.reshape(-1, n, 2)
        d = r - r.mean(axis=1, keepdims=True)
        sd = np.sqrt((d**2).sum(axis=(0, 1)) / (r.shape[0] * (n - 1)))
        return float(sd[0]), float(sd[1])

    @property
    def passed(self) -> bool:
        return bool(max(self.rms_um) <= self.limit_um)


def tracking_noise(tracker: Tracker, n_means: int = 30, frames: int = 25, um_per_px: float = 0.345
                   ) -> TrackingNoise:
    """M1 tracking-noise run (design.md M1 evidence plan): static chuck fiducial, n_means x `frames`-frame means.
    With a calibration the positions are in stage um through its matrix; otherwise u, v x um_per_px."""
    a = tracker.calib.matrix() if tracker.calib is not None else np.diag([um_per_px, um_per_px])
    singles = []
    for _ in range(n_means):
        pts, _ = tracker.locate_px(frames)
        singles.append(pts @ a.T)
    s = np.concatenate(singles)
    means = s.reshape(n_means, frames, 2).mean(axis=1)
    return TrackingNoise(means, s, frames)
