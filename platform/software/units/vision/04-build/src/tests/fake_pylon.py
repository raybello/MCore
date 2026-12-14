"""A fake `pypylon.pylon` module: enough of the API for PylonCamera, recording every node write."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

GrabStrategy_OneByOne = "OneByOne"
TimeoutHandling_ThrowException = "Throw"


class Node:
    def __init__(self, log, name, value, inc=1, lo=0, hi=1 << 30):
        self._log, self._name, self._v = log, name, value
        self.Inc, self.Min, self.Max = inc, lo, hi

    @property
    def Value(self):  # noqa: N802 - pypylon naming
        return self._v

    @Value.setter
    def Value(self, v):  # noqa: N802
        self._log.append((self._name, v))
        self._v = v


class Device:
    def __init__(self, serial):
        self.serial = serial

    def GetSerialNumber(self):  # noqa: N802
        return self.serial


class Result:
    def __init__(self, i, shape, ok=True):
        self.ImageNumber, self.TimeStamp = i, 1000 * i
        self.Array = np.full(shape, 100 + i, dtype=np.uint16)
        self._ok, self.ErrorCode, self.ErrorDescription = ok, 42, "buffer incomplete"
        self.released = False

    def GrabSucceeded(self):  # noqa: N802
        return self._ok

    def Release(self):  # noqa: N802
        self.released = True


class InstantCamera:
    fail_at: int | None = None

    def __init__(self, device):
        self.device, self.log, self.open = device, [], False
        lg = self.log
        for name, v, inc, hi in (("OffsetX", 0, 4, 2448), ("OffsetY", 0, 2, 2048), ("Width", 2448, 4, 2448),
                                 ("Height", 2048, 2, 2048)):
            setattr(self, name, Node(lg, name, v, inc, 4 if name in ("Width", "Height") else 0, hi))
        for name in ("PixelFormat", "Gain", "ExposureTime", "TriggerSelector", "TriggerMode", "TriggerSource",
                     "AcquisitionFrameRateEnable", "AcquisitionFrameRate"):
            setattr(self, name, Node(lg, name, 0))
        self._left = 0
        self._i = 0

    def Open(self):  # noqa: N802
        self.open = True

    def Close(self):  # noqa: N802
        self.open = False

    def StartGrabbingMax(self, n, strategy):  # noqa: N802
        assert strategy == GrabStrategy_OneByOne
        self._left = n

    def IsGrabbing(self):  # noqa: N802
        return self._left > 0

    def RetrieveResult(self, timeout, handling):  # noqa: N802
        self._left -= 1
        self._i += 1
        ok = self.fail_at is None or self._i != self.fail_at
        return Result(self._i, (self.Height.Value, self.Width.Value), ok)

    def StopGrabbing(self):  # noqa: N802
        self._left = 0


def make(serials=("40123456",)):
    devs = [Device(s) for s in serials]
    factory = SimpleNamespace(EnumerateDevices=lambda: devs, CreateDevice=lambda d: d)
    return SimpleNamespace(TlFactory=SimpleNamespace(GetInstance=lambda: factory), InstantCamera=InstantCamera,
                           GrabStrategy_OneByOne=GrabStrategy_OneByOne,
                           TimeoutHandling_ThrowException=TimeoutHandling_ThrowException)
