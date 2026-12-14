"""Camera protocol and simulator (SW-VIS-R07).

The real camera driver (`pylon.py`, Basler a2A2448-75umBAS via pypylon) implements the same protocol; it is not
exercised by the tests because no hardware exists yet (04-build).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from . import synth
from .stage import SimStage
from .types import Frame


class Camera(Protocol):
    serial: str

    def set_exposure(self, us: float) -> None: ...

    def set_roi(self, roi: tuple[int, int, int, int]) -> None: ...

    def grab(self, n: int = 1) -> list[Frame]: ...

    def close(self) -> None: ...


@dataclass
class SimCamera:
    """Renders the scene seen through the optics with the stage at its *true* position.

    vibration_um: 1-sigma white positional jitter added per frame (SYS-014 limit 0.1 um RMS).
    focus_z_um: stage Z at which the wafer surface is in focus (defocus = z - focus_z_um).
    """

    scene: synth.Scene
    stage: SimStage
    optics: synth.Optics = field(default_factory=synth.Optics)
    noise: synth.Noise | None = field(default_factory=synth.Noise)
    roi: tuple[int, int, int, int] = (968, 768, 512, 512)
    exposure_us: float = 207.0  # PRS-OPT calcs section 6 (70 % full well on Au)
    fps: float = 75.0
    vibration_um: float = 0.0
    focus_z_um: float = 0.0
    serial: str = "SIM-0001"
    seed: int = 0
    _n: int = 0

    def __post_init__(self) -> None:
        self._rng = np.random.default_rng(self.seed)

    def set_exposure(self, us: float) -> None:
        self.exposure_us = float(us)

    def set_roi(self, roi: tuple[int, int, int, int]) -> None:
        self.roi = tuple(int(x) for x in roi)  # type: ignore[assignment]

    def grab(self, n: int = 1) -> list[Frame]:
        out = []
        for _ in range(n):
            x, y, z = self.stage.true_position()
            jx, jy = self._rng.normal(size=2) * self.vibration_um
            data = synth.render(self.scene, (x + jx, y + jy), self.optics, self.roi, self.noise,
                                defocus_um=z - self.focus_z_um, rng=self._rng)
            if self.noise is None:
                data = np.rint(data / 10000.0 * 4095).astype(np.uint16)
            self.stage.clock[0] += 1.0 / self.fps
            self._n += 1
            out.append(Frame(data, self._n, int(self.stage.clock[0] * 1e9), time.monotonic_ns(),
                             self.exposure_us, self.serial, self.roi))
        return out

    def close(self) -> None:
        pass
