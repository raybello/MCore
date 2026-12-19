"""Live Isaac Sim camera frames for the simulated cell (MCORE-270): replaces `CameraSim` when the RBPC bridge runs.

`isaac-rl/scripts/camera_bridge.py` renders cam-scope, cam-up and cam-spare in Isaac Sim (RTX) and pushes every
frame over TCP to this hub. The hub keeps the latest frame per ICD-06 role; `IsaacCamera` exposes the same
`frame()` / `png()` calls as `CameraSim`, so the run record and `GET /cameras/{role}/frame` need no change, and
`GET /ws/camera/{role}` streams each new frame to SW-UI as it arrives.

Wire format (one message per frame, no dependency):
    uint32 big-endian header length N | N bytes UTF-8 JSON header | payload
    header: {"role": "cam-scope", "frame_id": 12, "t_glass_ns": 1765..., "w": 640, "h": 535, "encoding": "gray8"}
    payload: gray8 = w x h bytes (cam-scope, cam-up: mono measurement cameras); rgb8 = w x h x 3 (cam-spare overview)
`t_glass_ns` is the wall clock (time.time_ns) on the bridge host when the renderer delivered the frame; the hub adds
`t_orc_ns` on receipt. With bridge, SW-ORC and SW-UI on one host (RBPC) the clocks are the same, so SW-UI computes
glass-to-UI latency as Date.now() - t_glass_ns / 1e6.
"""
from __future__ import annotations

import json
import socket
import struct
import threading
import time
from dataclasses import dataclass, field

import numpy as np

from .camera import CameraSim, png_bytes

ROLES = ("cam-scope", "cam-up", "cam-spare")
MAX_HEADER = 4096
MAX_PAYLOAD = 64 * 1024 * 1024
CHANNELS = {"gray8": 1, "rgb8": 3}


def encode_frame(header: dict, payload: bytes) -> bytes:
    """One wire message (used by the bridge and the tests)."""
    h = json.dumps(header, separators=(",", ":")).encode()
    return struct.pack(">I", len(h)) + h + payload


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(min(n - len(buf), 1 << 20))
        if not chunk:
            raise ConnectionError("bridge closed the connection")
        buf += chunk
    return bytes(buf)


def read_frame(sock: socket.socket) -> tuple[dict, bytes]:
    (n,) = struct.unpack(">I", _recv_exact(sock, 4))
    if n > MAX_HEADER:
        raise ValueError(f"header of {n} bytes")
    header = json.loads(_recv_exact(sock, n))
    size = int(header["w"]) * int(header["h"]) * CHANNELS.get(header.get("encoding", "gray8"), 0)
    if size == 0 or size > MAX_PAYLOAD:
        raise ValueError(f"unsupported frame {header}")
    return header, _recv_exact(sock, size)


@dataclass
class Latest:
    header: dict
    pixels: np.ndarray  # uint8 (h, w) gray8 or (h, w, 3) rgb8


@dataclass
class FrameHub:
    """TCP server the bridge connects to; latest frame per role, condition variable for streaming consumers."""

    host: str = "127.0.0.1"
    port: int = 5571
    latest: dict[str, Latest] = field(default_factory=dict)
    stats: dict[str, dict] = field(default_factory=dict)
    _cv: threading.Condition = field(default_factory=threading.Condition)
    _stop: threading.Event = field(default_factory=threading.Event)
    _sock: socket.socket | None = None
    _thread: threading.Thread | None = None

    def start(self) -> FrameHub:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self.port = self._sock.getsockname()[1]
        self._sock.listen(4)
        self._sock.settimeout(0.2)
        self._thread = threading.Thread(target=self._serve, name="isaac-frame-hub", daemon=True)
        self._thread.start()
        return self

    def close(self) -> None:
        self._stop.set()
        if self._sock is not None:
            self._sock.close()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        with self._cv:
            self._cv.notify_all()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()  # type: ignore[union-attr]
            except (TimeoutError, OSError):
                continue
            threading.Thread(target=self._client, args=(conn,), daemon=True).start()

    def _client(self, conn: socket.socket) -> None:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with conn:
            while not self._stop.is_set():
                try:
                    header, payload = read_frame(conn)
                except (ConnectionError, OSError, ValueError, json.JSONDecodeError):
                    return
                self.put(header, payload)

    def put(self, header: dict, payload: bytes) -> None:
        role = str(header["role"])
        header = dict(header, t_orc_ns=time.time_ns())
        shape = (int(header["h"]), int(header["w"]))
        if header.get("encoding", "gray8") == "rgb8":
            shape += (3,)
        px = np.frombuffer(payload, np.uint8).reshape(shape)
        with self._cv:
            prev = self.stats.get(role)
            now = time.monotonic()
            st = {"frames": 1, "fps": 0.0, "t_last": now, "latency_ms": []} if prev is None else prev
            if prev is not None:
                dt = now - prev["t_last"]
                st["fps"] = 0.9 * prev["fps"] + 0.1 * (1.0 / dt) if dt > 0 else prev["fps"]
                st["frames"] = prev["frames"] + 1
                st["t_last"] = now
            st["latency_ms"] = (st["latency_ms"] + [(header["t_orc_ns"] - int(header["t_glass_ns"])) / 1e6])[-300:]
            self.stats[role] = st
            self.latest[role] = Latest(header, px)
            self._cv.notify_all()

    def wait_new(self, role: str, after_frame_id: int, timeout: float = 1.0) -> Latest | None:
        """Block until a frame of `role` newer than `after_frame_id` exists (or the timeout); returns it or None."""
        deadline = time.monotonic() + timeout
        with self._cv:
            while True:
                cur = self.latest.get(role)
                if cur is not None and int(cur.header["frame_id"]) != after_frame_id:
                    return cur
                left = deadline - time.monotonic()
                if left <= 0 or self._stop.is_set():
                    return None
                self._cv.wait(left)

    def summary(self) -> dict:
        with self._cv:
            out = {}
            for role, st in self.stats.items():
                lat = sorted(st["latency_ms"])
                out[role] = {"frames": st["frames"], "fps": round(st["fps"], 2),
                             "bridge_to_orc_ms_p50": round(lat[len(lat) // 2], 2) if lat else None}
            return out


class IsaacCamera:
    """`CameraSim` interface on live Isaac Sim frames; falls back to the synthetic frame until the bridge sends."""

    def __init__(self, role: str, hub: FrameHub):
        self.role, self.hub = role, hub
        self._fallback = CameraSim(role)
        self.offset_px = (0.0, 0.0)

    def latest(self) -> Latest | None:
        return self.hub.latest.get(self.role)

    def frame(self) -> np.ndarray:
        cur = self.latest()
        if cur is None:
            self._fallback.offset_px = self.offset_px
            return self._fallback.frame()
        return cur.pixels

    def png(self) -> bytes:
        return png_bytes(self.frame())


def isaac_cameras(hub: FrameHub) -> dict[str, IsaacCamera]:
    return {r: IsaacCamera(r, hub) for r in ROLES}


def parse_endpoint(text: str) -> tuple[str, int]:
    """'HOST:PORT' or 'PORT' -> (host, port)."""
    host, _, port = text.rpartition(":")
    return (host or "127.0.0.1"), int(port)
