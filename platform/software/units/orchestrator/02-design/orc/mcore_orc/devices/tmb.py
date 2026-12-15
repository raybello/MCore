"""TMB (ELC-TMB: SMU + 16-needle relay matrix), ICD-06 §6.3 JSON-lines, and its simulator.

The simulator implements the ICD-06 TMB tree: smu/mode|level|compliance|range, smu/measure, matrix/connect|clear,
test/r4w|r2w|iso|vf (value + pass/fail against `limits`), selftest/run. Its device-under-test is a netlist of
resistances between needles (the TV-1 DFT array, SW-CAM probe list), with an optional open or short for tests.
"""
from __future__ import annotations

import random
from typing import Any

from .jsonlines import JsonTransport


class TmbSim:
    def __init__(self, seed: int = 4):
        self.rng = random.Random(seed)
        self.mode = "off"
        self.level = 0.0
        self.connected: dict[int, str] = {}
        self.dut: dict[tuple[int, int], float] = {}
        self.reply = None
        self.emit = None

    def load_dut(self, nets: dict[tuple[int, int], float]) -> None:
        self.dut = {tuple(sorted(k)): v for k, v in nets.items()}

    def _r(self, a: int, b: int) -> float:
        return self.dut.get(tuple(sorted((a, b))), 1e12)

    def handle(self, m: dict) -> dict:
        op, path, mid = m.get("op"), m.get("path"), m.get("id")
        ok = lambda v: {"id": mid, "ok": True, "value": v}  # noqa: E731
        if op == "hello":
            return ok({"fw": "sim", "schema": 1, "device": "tmb", "serial": "SIM-TMB-0001"})
        if op == "ping":
            return ok("pong")
        args = m.get("args") or {}
        if op == "set" and path == "smu/mode":
            self.mode = m["value"]
            return ok(self.mode)
        if op == "set" and path in ("smu/level", "smu/compliance", "smu/range"):
            return ok(m["value"])
        if op == "run" and path == "matrix/connect":
            self.connected[int(args["needle"])] = args["bus"]
            return ok(True)
        if op == "run" and path == "matrix/clear":
            self.connected.clear()
            return ok(True)
        if op == "run" and path in ("test/r4w", "test/r2w", "test/iso"):
            a, b = int(args["a"]), int(args["b"])
            r = self._r(a, b) * (1 + self.rng.gauss(0, 0.002))
            lo, hi = (args.get("limits") or [0, 1e18])
            return ok({"r_ohm": r, "pass": lo <= r <= hi})
        if op == "run" and path == "test/vf":
            return ok({"vf_v": 1.9 + self.rng.gauss(0, 0.01), "pass": True})
        if op == "run" and path == "selftest/run":
            return ok({"pass": True})
        return {"id": mid, "ok": False, "err": {"code": "E_PATH", "msg": f"{op} {path}"}}


class TmbDriver:
    name = "tmb"

    def __init__(self, transport: JsonTransport):
        self.t = transport

    async def connect(self) -> dict:
        return await self.t.request("hello")

    async def test(self, kind: str, a: int, b: int, limits: tuple[float, float]) -> dict[str, Any]:
        return await self.t.request("run", f"test/{kind}", args={"a": a, "b": b, "limits": list(limits)})
