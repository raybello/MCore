"""`config/cameras.yaml` loader and validator (ICD-06 section 6.4, SW-VIS-R07)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROLES = ("cam-scope", "cam-up", "cam-spare")
SDKS = ("pylon", "sim")  # sim = camera.SimCamera (CI and the other software units, SW-VIS-R07)
REQUIRED = ("serial", "sdk", "pixel_size_um", "magnification", "bit_depth", "fps", "exposure_us", "gain_db",
            "roi", "trigger", "calibration")


@dataclass
class CameraConfig:
    role: str
    serial: str
    sdk: str
    pixel_size_um: float
    magnification: float
    bit_depth: int
    fps: float
    exposure_us: float
    gain_db: float
    roi: tuple[int, int, int, int]
    trigger: str
    calibration: str

    @property
    def nominal_um_per_px(self) -> float:
        return self.pixel_size_um / self.magnification


def parse(doc: dict) -> dict[str, CameraConfig]:
    out = {}
    for role, d in doc.items():
        if role not in ROLES:
            raise ValueError(f"unknown camera role {role!r}; ICD-06 roles are {ROLES}")
        missing = [k for k in REQUIRED if k not in d]
        if missing:
            raise ValueError(f"{role}: missing {missing}")
        if d["sdk"] not in SDKS:
            raise ValueError(f"{role}: sdk must be one of {SDKS}")
        if d["trigger"] not in ("free-run", "hardware"):
            raise ValueError(f"{role}: trigger must be free-run or hardware")
        if int(d["bit_depth"]) not in (8, 10, 12):
            raise ValueError(f"{role}: bit_depth must be 8, 10 or 12")
        roi = tuple(int(x) for x in d["roi"])
        if len(roi) != 4:
            raise ValueError(f"{role}: roi is [offset_x, offset_y, width, height]")
        out[role] = CameraConfig(role, str(d["serial"]), str(d["sdk"]), float(d["pixel_size_um"]),
                                 float(d["magnification"]), int(d["bit_depth"]), float(d["fps"]),
                                 float(d["exposure_us"]), float(d["gain_db"]), roi,  # type: ignore[arg-type]
                                 str(d["trigger"]), str(d["calibration"]))
    return out


def load(path: str | Path) -> dict[str, CameraConfig]:
    return parse(yaml.safe_load(Path(path).read_text()))
