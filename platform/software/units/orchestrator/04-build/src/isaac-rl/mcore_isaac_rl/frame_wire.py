"""Camera frame wire format shared with SW-ORC ``mcore_orc/devices/isaac_camera.py`` (MCORE-270).

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC Phase 2b)

One message per frame: uint32 big-endian header length N | N bytes UTF-8 JSON header | pixels, ``gray8`` (w x h)
or ``rgb8`` (w x h x 3, row-major RGB).
Kept here as a copy of the few lines SW-ORC defines so the Isaac venv needs no SW-ORC install; the tests pin the
exact bytes both sides produce.
"""

from __future__ import annotations

import json
import struct

ROLES = ("cam-scope", "cam-up", "cam-spare")
CHANNELS = {"gray8": 1, "rgb8": 3}


def encode_frame(header: dict, payload: bytes) -> bytes:
    h = json.dumps(header, separators=(",", ":")).encode()
    return struct.pack(">I", len(h)) + h + payload


def decode_frame(msg: bytes) -> tuple[dict, bytes]:
    (n,) = struct.unpack(">I", msg[:4])
    header = json.loads(msg[4:4 + n])
    size = int(header["w"]) * int(header["h"]) * CHANNELS.get(header.get("encoding", ""), 0)
    payload = msg[4 + n:4 + n + size]
    if size == 0 or len(payload) != size:
        raise ValueError(f"bad frame {header}")
    return header, payload
