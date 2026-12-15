"""Common device errors."""
from __future__ import annotations


class DeviceError(Exception):
    """A device refused or failed a request. `code` is the device's code (ICD-06 E_*, ARM_E*, MCB fault)."""

    def __init__(self, device: str, code: str, msg: str = ""):
        super().__init__(f"{device}: {code} {msg}".strip())
        self.device = device
        self.code = code
        self.msg = msg


class ReadbackUnavailable(DeviceError):
    """A hardware barrier's read-back is missing, stale or "unavailable" (SW-ORC-R26). Never treated as OK."""

    def __init__(self, device: str, what: str):
        super().__init__(device, "ORC_READBACK", f"read-back unavailable: {what}")
        self.what = what


class DeviceTimeout(DeviceError):
    def __init__(self, device: str, what: str):
        super().__init__(device, "ORC_TIMEOUT", what)
