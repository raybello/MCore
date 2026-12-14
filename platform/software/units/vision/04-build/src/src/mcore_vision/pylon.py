"""Basler a2A2448-75umBAS driver over pypylon (SW-VIS-R07, ICD-06 section 6.4).

The driver implements the `camera.Camera` protocol, so every procedure runs unchanged on the simulator
(`camera.SimCamera`) and on the real camera. It is exercised in CI against a fake pypylon module
(tests/fake_pylon.py) that records the GenICam node writes; the real camera checks follow at ORD-005 receipt
(build-plan B4, checklist in 04-build/build-log.md).

Feature names follow the ace 2 / SFNC naming (ExposureTime, Gain, PixelFormat, OffsetX/Y, Width, Height,
AcquisitionFrameRateEnable/AcquisitionFrameRate, TriggerSelector/Mode/Source). UNVERIFIED against the camera
until B4: the names, the Mono12p unpacking by pypylon (`GrabResult.Array` returns one uint16 per pixel), and the
`TimeStamp` tick (1 ns on ace 2 USB per the Basler docs; `tick_ns` makes it a parameter).
"""
from __future__ import annotations

import time
from typing import Any

import numpy as np

from .config import CameraConfig
from .types import Frame

PIXEL_FORMATS = {8: "Mono8", 10: "Mono10p", 12: "Mono12p"}


def _round_down(value: int, inc: int, lo: int = 0) -> int:
    return max(lo, (int(value) - lo) // inc * inc + lo)


class PylonCamera:
    """One Basler camera opened by serial number (ICD-06: never by enumeration order)."""

    def __init__(self, serial: str, pixel_format: str = "Mono12p", trigger: str = "free-run",
                 timeout_ms: int = 1000, fps: float | None = None, tick_ns: float = 1.0,
                 pylon: Any = None) -> None:
        if pylon is None:  # pragma: no cover - needs the optional dependency: pip install .[camera]
            from pypylon import pylon
        self._pylon = pylon
        factory = pylon.TlFactory.GetInstance()
        devs = [d for d in factory.EnumerateDevices() if d.GetSerialNumber() == serial]
        if not devs:
            raise RuntimeError(f"camera {serial} not found (ICD-06: opened by serial number)")
        self._cam = pylon.InstantCamera(factory.CreateDevice(devs[0]))
        self._cam.Open()
        self.serial = serial
        self._timeout = int(timeout_ms)
        self._tick_ns = float(tick_ns)
        self._cam.PixelFormat.Value = pixel_format
        self._cam.Gain.Value = 0.0  # ICD-06 6.4 gain_db 0: the photon budget assumes unity gain
        self.set_trigger(trigger)
        if fps is not None:
            self.set_fps(fps)
        self._roi = (int(self._cam.OffsetX.Value), int(self._cam.OffsetY.Value),
                     int(self._cam.Width.Value), int(self._cam.Height.Value))

    @classmethod
    def from_config(cls, cfg: CameraConfig, pylon: Any = None, **kw: Any) -> PylonCamera:
        cam = cls(cfg.serial, PIXEL_FORMATS[cfg.bit_depth], cfg.trigger, fps=cfg.fps, pylon=pylon, **kw)
        cam.set_exposure(cfg.exposure_us)
        cam.set_roi(cfg.roi)
        return cam

    # ------------------------------------------------------------------ settings
    def set_trigger(self, trigger: str) -> None:
        if trigger not in ("free-run", "hardware"):
            raise ValueError("trigger must be free-run or hardware (ICD-06 6.4)")
        self._cam.TriggerSelector.Value = "FrameStart"
        if trigger == "hardware":
            self._cam.TriggerMode.Value = "On"
            self._cam.TriggerSource.Value = "Line1"
        else:
            self._cam.TriggerMode.Value = "Off"

    def set_fps(self, fps: float) -> None:
        self._cam.AcquisitionFrameRateEnable.Value = True
        self._cam.AcquisitionFrameRate.Value = float(fps)

    def set_exposure(self, us: float) -> None:
        self._cam.ExposureTime.Value = float(us)

    def set_roi(self, roi: tuple[int, int, int, int]) -> None:
        """Offsets and sizes are rounded down to the camera increments; the ROI actually set is kept and
        reported in every Frame, so results stay in full-sensor coordinates."""
        ox, oy, w, h = (int(x) for x in roi)
        c = self._cam
        c.OffsetX.Value = 0
        c.OffsetY.Value = 0
        w = min(_round_down(w, c.Width.Inc, c.Width.Min), c.Width.Max)
        h = min(_round_down(h, c.Height.Inc, c.Height.Min), c.Height.Max)
        c.Width.Value = w
        c.Height.Value = h
        c.OffsetX.Value = min(_round_down(ox, c.OffsetX.Inc), c.OffsetX.Max)
        c.OffsetY.Value = min(_round_down(oy, c.OffsetY.Inc), c.OffsetY.Max)
        self._roi = (int(c.OffsetX.Value), int(c.OffsetY.Value), w, h)

    @property
    def roi(self) -> tuple[int, int, int, int]:
        return self._roi

    # ------------------------------------------------------------------ frames
    def grab(self, n: int = 1) -> list[Frame]:
        pylon = self._pylon
        out = []
        exposure = float(self._cam.ExposureTime.Value)
        self._cam.StartGrabbingMax(n, pylon.GrabStrategy_OneByOne)
        try:
            while self._cam.IsGrabbing():
                res = self._cam.RetrieveResult(self._timeout, pylon.TimeoutHandling_ThrowException)
                try:
                    if not res.GrabSucceeded():
                        raise RuntimeError(f"grab failed: {res.ErrorCode} {res.ErrorDescription}")
                    out.append(Frame(np.array(res.Array, dtype=np.uint16), int(res.ImageNumber),
                                     int(round(res.TimeStamp * self._tick_ns)), time.monotonic_ns(),
                                     exposure, self.serial, self._roi))
                finally:
                    res.Release()
        finally:
            self._cam.StopGrabbing()
        return out

    def close(self) -> None:
        self._cam.Close()
