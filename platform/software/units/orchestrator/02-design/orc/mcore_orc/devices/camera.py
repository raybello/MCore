"""Cameras (ICD-06 §6.4 roles cam-scope, cam-up, cam-spare) and the vision calls SW-ORC makes (SW-VIS API).

`CameraSim` renders a synthetic 8-bit frame (a fiducial cross offset by the plant's true wafer error) so the live
view and the run record have real PNGs; `VisionSim` answers the SW-VIS calls (registration, local fiducial,
autofocus, metrology) from the plant truth with the SW-VIS noise figures (R02 ≤ 20 nm, R03 ≤ 1 µm).
On the cell these are the vendor camera SDK and the SW-VIS library (MCORE-55).
"""
from __future__ import annotations

import io
import random
import struct
import zlib

import numpy as np


def png_bytes(img: np.ndarray) -> bytes:
    """Minimal grayscale (h, w) or RGB (h, w, 3) PNG encoder (no Pillow dependency on the cell PC)."""
    h, w = img.shape[:2]
    color_type = 2 if img.ndim == 3 else 0
    raw = b"".join(b"\x00" + img[r].astype(np.uint8).tobytes() for r in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    out = io.BytesIO()
    out.write(b"\x89PNG\r\n\x1a\n")
    out.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)))
    out.write(chunk(b"IDAT", zlib.compress(raw, 6)))
    out.write(chunk(b"IEND", b""))
    return out.getvalue()


class CameraSim:
    def __init__(self, role: str, size=(240, 320)):
        self.role, self.size = role, size
        self.offset_px = (0.0, 0.0)

    def frame(self) -> np.ndarray:
        h, w = self.size
        img = np.full((h, w), 40, np.uint8)
        cy, cx = int(h / 2 + self.offset_px[1]), int(w / 2 + self.offset_px[0])
        img[max(0, cy - 1):cy + 2, max(0, cx - 30):cx + 31] = 220
        img[max(0, cy - 30):cy + 31, max(0, cx - 1):cx + 2] = 220
        return img

    def png(self) -> bytes:
        return png_bytes(self.frame())


class VisionSim:
    def __init__(self, seed: int = 5):
        self.rng = random.Random(seed)

    def register(self, true_dx_um: float = 0.0, true_dy_um: float = 0.0) -> dict:
        n = lambda s: self.rng.gauss(0, s)
        return {"dx_um": true_dx_um + n(0.3), "dy_um": true_dy_um + n(0.3), "theta_deg": n(0.002),
                "scale": 1 + n(2e-6), "residual_um": abs(n(0.3)), "ok": True}

    def local_fiducial(self) -> dict:
        return {"dx_um": self.rng.gauss(0, 0.4), "dy_um": self.rng.gauss(0, 0.4), "ok": True}

    def autofocus(self) -> dict:
        return {"z_um": self.rng.gauss(0, 0.3), "time_s": 3.2, "ok": True}

    def metrology(self, nominal_um: float) -> dict:
        return {"width_um": nominal_um + self.rng.gauss(0, 0.6), "ok": True}
