"""Basler a2A2448-75umBAS driver over pypylon (SW-VIS-R07, ICD-06 section 6.4). UNTESTED: no hardware yet.

Feature names follow the ace 2 / SFNC naming (ExposureTime, Gain, PixelFormat, OffsetX/Y, Width, Height,
TriggerMode, TriggerSource). They are UNVERIFIED against the camera until 04-build (design.md UNVERIFIED list).
"""
from __future__ import annotations

import time

import numpy as np

from .types import Frame


class PylonCamera:
    def __init__(self, serial: str, pixel_format: str = "Mono12", trigger: str = "free-run",
                 timeout_ms: int = 1000) -> None:
        from pypylon import pylon  # optional dependency: pip install .[camera]

        self._pylon = pylon
        factory = pylon.TlFactory.GetInstance()
        devs = [d for d in factory.EnumerateDevices() if d.GetSerialNumber() == serial]
        if not devs:
            raise RuntimeError(f"camera {serial} not found (ICD-06: open by serial number)")
        self._cam = pylon.InstantCamera(factory.CreateDevice(devs[0]))
        self._cam.Open()
        self.serial = serial
        self._timeout = timeout_ms
        self._cam.PixelFormat.Value = pixel_format
        self._cam.Gain.Value = 0.0
        if trigger == "hardware":
            self._cam.TriggerSelector.Value = "FrameStart"
            self._cam.TriggerMode.Value = "On"
            self._cam.TriggerSource.Value = "Line1"
        else:
            self._cam.TriggerMode.Value = "Off"
        self._roi = (int(self._cam.OffsetX.Value), int(self._cam.OffsetY.Value),
                     int(self._cam.Width.Value), int(self._cam.Height.Value))

    def set_exposure(self, us: float) -> None:
        self._cam.ExposureTime.Value = float(us)

    def set_roi(self, roi: tuple[int, int, int, int]) -> None:
        ox, oy, w, h = roi
        self._cam.OffsetX.Value = 0
        self._cam.OffsetY.Value = 0
        self._cam.Width.Value = w
        self._cam.Height.Value = h
        self._cam.OffsetX.Value = ox
        self._cam.OffsetY.Value = oy
        self._roi = (ox, oy, w, h)

    def grab(self, n: int = 1) -> list[Frame]:
        pylon = self._pylon
        out = []
        self._cam.StartGrabbingMax(n, pylon.GrabStrategy_OneByOne)
        try:
            while self._cam.IsGrabbing():
                res = self._cam.RetrieveResult(self._timeout, pylon.TimeoutHandling_ThrowException)
                try:
                    if not res.GrabSucceeded():
                        raise RuntimeError(f"grab failed: {res.ErrorCode} {res.ErrorDescription}")
                    out.append(Frame(np.array(res.Array, dtype=np.uint16), int(res.ImageNumber),
                                     int(res.TimeStamp), time.monotonic_ns(),
                                     float(self._cam.ExposureTime.Value), self.serial, self._roi))
                finally:
                    res.Release()
        finally:
            self._cam.StopGrabbing()
        return out

    def close(self) -> None:
        self._cam.Close()
