#!/usr/bin/env python3
"""Measure the /api/v1/ws/state stream of a running SW-ORC (system-requirements.md).

    python3 docs/software/measure/ws_bandwidth.py --cell http://127.0.0.1:8000 --user op --password ... \
        --hz 30 60 --seconds 20 [--start-recipe e2e-smoke --speed 10] --out result.json

For each rate: frames received per second, mean and max frame size (bytes of the JSON text), and the payload
bandwidth in kB/s and Mbit/s (WebSocket and TCP/IP framing add a few bytes per frame on top). With --start-recipe the
script takes the control lock, sets the simulation speed and starts the recipe first, so the frames carry a moving
arm (every frame then has new `arm.bodies` poses). Needs the `websockets` package.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import time
import urllib.request

import websockets


def api(cell: str, path: str, token: str | None = None, body: dict | None = None, method: str = "POST") -> dict:
    req = urllib.request.Request(f"{cell}/api/v1{path}", method=method,
                                 data=json.dumps(body or {}).encode() if method == "POST" else None,
                                 headers={"content-type": "application/json",
                                          **({"authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


async def measure(cell: str, token: str, hz: int, seconds: float) -> dict:
    url = cell.replace("http", "ws", 1) + f"/api/v1/ws/state?token={token}&hz={hz}"
    sizes: list[int] = []
    moving = 0
    async with websockets.connect(url, max_size=None) as ws:
        await ws.recv()  # the first frame can carry a cold pose cache; start the clock after it
        t0 = time.monotonic()
        while time.monotonic() - t0 < seconds:
            msg = await ws.recv()
            sizes.append(len(msg.encode() if isinstance(msg, str) else msg))
            moving += json.loads(msg)["data"]["arm"]["moving"] is True
        dt = time.monotonic() - t0
    n = len(sizes)
    bps = sum(sizes) / dt
    return {"hz_requested": hz, "frames": n, "seconds": round(dt, 1), "fps": round(n / dt, 1),
            "frame_bytes_mean": round(sum(sizes) / n), "frame_bytes_max": max(sizes),
            "kB_per_s": round(bps / 1000, 1), "Mbit_per_s": round(bps * 8 / 1e6, 3), "frames_arm_moving": moving}


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", default="http://127.0.0.1:8000")
    ap.add_argument("--user", required=True)
    ap.add_argument("--password", default="")
    ap.add_argument("--hz", type=int, nargs="+", default=[30, 60])
    ap.add_argument("--seconds", type=float, default=20)
    ap.add_argument("--start-recipe", default="")
    ap.add_argument("--speed", type=float, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    password = a.password or os.environ.get("MCORE_WS_PASSWORD", "")
    if not password:
        ap.error("password is required via --password or MCORE_WS_PASSWORD")
    tok = api(a.cell, "/auth/login", body={"username": a.user, "password": password, "client": "ws_bandwidth"})["token"]
    if a.start_recipe:
        api(a.cell, "/control/acquire", tok, {"force": False})
        api(a.cell, f"/sim/speed?speed={a.speed}", tok)
        api(a.cell, "/runs", tok, {"recipe": a.start_recipe, "cassette_slots": [1], "wafer_d_mm": 100.0})
    res = {"cell": a.cell, "recipe_running": a.start_recipe or None, "speed": a.speed,
           "rates": [await measure(a.cell, tok, hz, a.seconds) for hz in a.hz]}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
