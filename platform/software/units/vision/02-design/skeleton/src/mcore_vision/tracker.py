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
