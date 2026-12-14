"""Up-camera part pose (SW-VIS-R06, FDR-UPC-R03). Interface only at this stage; the up-camera (FDR-UPC,
gate M4) is not designed yet. Method in design.md R06: threshold -> pads/body contour -> per-package model
(0402 two terminals, SOT-23 three leads, SOIC-8 two rows of four, WLCSP ball grid) -> least-squares similarity
of model to detected features (registration.fit_similarity) -> pose vs the calibrated nozzle axis.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PACKAGES = ("0402", "SOT-23", "SOIC-8", "WLCSP")


@dataclass
class PartPose:
    package: str
    dx_um: float
    dy_um: float
    dtheta_deg: float
    rms_um: float


def part_pose(img: np.ndarray, package: str, nozzle_axis_px: tuple[float, float], um_per_px: float) -> PartPose:
    if package not in PACKAGES:
        raise ValueError(f"unknown package {package}; v1.0 packages: {PACKAGES}")
    raise NotImplementedError("M4 (FDR-UPC): needs the up-camera optics and part images")
