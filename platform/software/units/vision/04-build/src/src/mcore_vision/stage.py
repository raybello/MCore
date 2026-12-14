"""Stage protocol used by calibration, autofocus and step measurement, plus a simulator.

SW-VIS never talks G-code itself: SW-ORC owns the MCB-A/MCB-B drivers (ICD-06 section 6.2) and passes an
object with this protocol. Positions are micrometres in the stage frame.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np


class Stage(Protocol):
    def move_to(self, x: float | None = None, y: float | None = None, z: float | None = None) -> None:
        """Absolute move (um); returns when motion is finished (G1 ... then M53 == 1)."""

    def position(self) -> tuple[float, float, float]:
        """Read-back position (um) (M50 or the encoder position)."""


@dataclass
class SimStage:
    """Coarse or fine stage simulator.

    repeat_um: 1-sigma random positioning error per move (PRS-CXY-R04 5 um 3-sigma -> 1.67; PRS-FST-R03 0.5 um
    3-sigma -> 0.17). scale_err: fractional scale error of the axes (e.g. 4.3e-3, PRS-OPT calcs section 8).
    drift_um_per_s: linear drift of the true position (thermal, SYS-013).
    The move error is seen by the encoder, so the read-back is commanded + move error + encoder noise
    (enc_noise_um, PRS-CXY step 1: <= 50 nm RMS). The true position adds the scale error, yaw and drift that
    the encoder cannot see; the simulated camera images the true position.
    """

    repeat_um: float = 0.0
    scale_err: float = 0.0
    enc_noise_um: float = 0.0
    yaw_rad: float = 0.0  # axes rotated vs the true stage frame (fine stage yaw, PRS-FST)
    drift_um_per_s: tuple[float, float] = (0.0, 0.0)
    clock: list[float] = field(default_factory=lambda: [0.0])  # shared virtual clock [s]
    move_time_s: float = 0.03  # move + settle charged to the virtual clock
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))
    _cmd: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    _err: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])

    def move_to(self, x: float | None = None, y: float | None = None, z: float | None = None) -> None:
        for i, val in enumerate((x, y, z)):
            if val is not None:
                self._cmd[i] = float(val)
                self._err[i] = float(self.rng.normal() * self.repeat_um)
        self.clock[0] += self.move_time_s

    def position(self) -> tuple[float, float, float]:
        n = self.rng.normal(size=3) * self.enc_noise_um
        return tuple(float(c + e + k) for c, e, k in zip(self._cmd, self._err, n, strict=True))  # type: ignore

    def true_position(self) -> tuple[float, float, float]:
        c, s = np.cos(self.yaw_rad), np.sin(self.yaw_rad)
        k = 1.0 + self.scale_err
        x, y = (self._cmd[0] + self._err[0]) * k, (self._cmd[1] + self._err[1]) * k
        t = self.clock[0]
        tx = c * x - s * y + self.drift_um_per_s[0] * t
        ty = s * x + c * y + self.drift_um_per_s[1] * t
        return (tx, ty, self._cmd[2] + self._err[2])
