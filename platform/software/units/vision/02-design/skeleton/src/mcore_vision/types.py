"""Shared data types (SW-VIS-R07, R12).

Coordinate conventions (design.md "Frames and conventions"):
* image: pixel (u, v), u = column (right), v = row (down); pixel centres at integer indices.
* stage: (X, Y, Z) in micrometres in the coarse (or fine) stage frame, as read back over ICD-06.
* the pixel -> stage matrix A (um/px) is defined by the motion it describes: when the stage moves by dS the
  image of a wafer feature moves by dp with dS = A @ dp.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np


@dataclass
class Frame:
    """One camera frame with the metadata SW-VIS-R07 requires."""

    data: np.ndarray  # uint16, Mono12 values 0..4095 (or uint8 for Mono8)
    frame_id: int
    t_device_ns: int  # camera tick in ns (pylon TimeStamp); simulator uses its virtual clock
    t_host_ns: int  # host monotonic clock when the frame was retrieved
    exposure_us: float
    serial: str
    roi: tuple[int, int, int, int]  # offset_x, offset_y, width, height on the sensor


@dataclass
class Measurement:
    """A measurement record for the run record (SW-VIS-R12, SYS-019)."""

    kind: str  # e.g. "fiducial", "line_width", "autofocus", "registration"
    values: dict[str, float]
    uncertainty: dict[str, float] = field(default_factory=dict)
    calibration_id: str = ""
    camera_serial: str = ""
    exposure_us: float = 0.0
    t_host_ns: int = field(default_factory=time.monotonic_ns)
    image_path: str = ""  # 16-bit PNG written by the caller (SW-ORC owns the run directory)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
