"""Motion controllers MCB-A (fine stage), MCB-B (coarse X, Y, θ) and MCB-C (prealigner): ICD-06 §6.2 G-code.

`GcodeClient` implements the upstream framing: one command, wait for `ok` or `error: …`, `busy` = retry; lines that
start with `#` (telemetry) or `!` (fault) are out of band. The same client runs on a serial line or on `McbSim`
through `LoopbackLines`. `McbSim` is a kinematic simulator of FW-MOT: G0/G1 at feed F (mm/s), M53 done flag, M50
pose, M121 status, M122 raw encoder, M100/M101 force control, M124 θ attach, `!F` faults on enable loss.
MCB-C `M130`/`M131` (prealign scan / report) are this unit's proposal for the WIO-PAL `align/run` call (design Q4).
"""
from __future__ import annotations

import asyncio
import math
import random
import re
from collections import deque

from ..clock import Clock
from .base import DeviceError, DeviceTimeout

WORD = re.compile(r"([A-Z])\s*(-?\d+(?:\.\d+)?)")


class LoopbackLines:
    def __init__(self, sim: McbSim):
        self.sim = sim
        self.rx: deque[str] = deque()

    async def write_line(self, line: str) -> None:
        self.rx.extend(self.sim.handle(line))

    async def read_line(self) -> str:
        while not self.rx:
            await asyncio.sleep(0)
            self.rx.extend(self.sim.drain_async())
            if not self.rx:
                raise DeviceTimeout(self.sim.name, "no reply")
        return self.rx.popleft()


class GcodeClient:
    def __init__(self, lines: LoopbackLines, clock: Clock, name: str):
        self.lines, self.clock, self.name = lines, clock, name
        self.faults: list[str] = []
        self.telemetry: deque[str] = deque(maxlen=1000)

    async def command(self, cmd: str, retries: int = 50) -> list[str]:
        for _ in range(retries):
            await self.lines.write_line(cmd)
            data: list[str] = []
            while True:
                line = await self.lines.read_line()
                if line.startswith("#"):
                    self.telemetry.append(line)
                elif line.startswith("!"):
                    self.faults.append(line)
                elif line == "ok":
                    return data
                elif line == "busy":
                    break
                elif line.startswith("error:"):
                    raise DeviceError(self.name, "MCB_ERROR", line[6:].strip())
                else:
                    data.append(line)
            await self.clock.sleep(0.01)
        raise DeviceTimeout(self.name, f"busy: {cmd}")

    async def wait_done(self, timeout: float = 120.0) -> None:
        t0 = self.clock.now()
        while (await self.command("M53"))[0].strip() != "1":
            if self.clock.now() - t0 > timeout:
                raise DeviceTimeout(self.name, "motion not finished")
            await self.clock.sleep(0.02)

    async def pose(self) -> dict[str, float]:
        return {k: float(v) for k, v in WORD.findall((await self.command("M50"))[0])}

    async def move(self, feed: float | None = None, wait: bool = True, **axes: float) -> None:
        words = " ".join(f"{k}{v:.4f}" for k, v in axes.items())
        await self.command(f"G1 {words}" + (f" F{feed:g}" if feed else ""))
        if wait:
            await self.wait_done()


class McbSim:
    """Kinematic G-code simulator. Axes per board; moves are straight lines at feed F (mm/s or deg/s)."""

    def __init__(self, name: str, axes: dict[str, tuple[float, float]], feed: float = 10.0, seed: int = 1):
        self.name = name
        self.limits = axes
        self.pos = {a: 0.0 if lo <= 0 <= hi else lo for a, (lo, hi) in axes.items()}
        self.target = dict(self.pos)
        self.feed = feed
        self.enabled = True
        self.fault: int | None = None
        self.force_on = False
        self.theta_attached = False
        self.rng = random.Random(seed)
        self.enc_sigma_mm = 0.0015  # coarse in-position scatter (PRS-CXY ≤ 5 µm repeatable, plan 1.2)
        self._async: deque[str] = deque()
        self.align_result: dict | None = None

    # ---- time
    def step(self, dt: float) -> None:
        if not self.enabled:
            return
        d = {a: self.target[a] - self.pos[a] for a in self.pos}
        dist = math.sqrt(sum(v * v for v in d.values()))
        if dist < 1e-12:
            return
        frac = min(1.0, self.feed * dt / dist)
        for a in self.pos:
            self.pos[a] += d[a] * frac

    def busy(self) -> bool:
        return any(abs(self.target[a] - self.pos[a]) > 1e-9 for a in self.pos)

    def drain_async(self) -> list[str]:
        out = list(self._async)
        self._async.clear()
        return out

    def drop_enable(self) -> None:
        self.enabled = False
        self.fault = 1
        self.target = dict(self.pos)
        self._async.append("!F code=1 msg=enable lost")

    # ---- protocol
    def handle(self, line: str) -> list[str]:
        line = line.strip().upper()
        out = self.drain_async()
        head = line.split()[0] if line else ""
        words = {k: float(v) for k, v in WORD.findall(line[len(head):])}
        if self.fault is not None and head in ("G0", "G1", "G28", "M100") and head != "M17":
            return out + [f"error: fault {self.fault}"]
        if head in ("G0", "G1"):
            if "F" in words:
                self.feed = words.pop("F")
            for a, v in words.items():
                if a not in self.limits:
                    return out + [f"error: unknown axis {a}"]
                lo, hi = self.limits[a]
                if not lo <= v <= hi:
                    self.fault = 30
                    return out + ["!F code=30 msg=soft limit", "error: fault 30"]
            self.target.update(words)
            return out + ["ok"]
        if head == "G28":
            for a in self.limits:
                self.target[a] = 0.0 if self.limits[a][0] <= 0 <= self.limits[a][1] else self.limits[a][0]
            return out + ["ok"]
        if head == "M17":
            self.enabled, self.fault = True, None
            return out + ["ok"]
        if head == "M18":
            self.enabled = False
            return out + ["ok"]
        if head == "M53":
            return out + ["0" if self.busy() else "1", "ok"]
        if head == "M50":
            return out + [" ".join(f"{a}{self.pos[a]:.5f}" for a in self.pos), "ok"]
        if head == "M121":
            return out + [f"enable={int(self.enabled)} fault={self.fault or 0} crc=0,0,0", "ok"]
        if head == "M122":
            ax = "X" if int(words.get("J", 0)) == 0 else "Y"
            return out + [f"{self.pos[ax] + self.rng.gauss(0, self.enc_sigma_mm):.5f}", "ok"]
        if head == "M100":
            self.force_on = True
            return out + ["ok"]
        if head == "M101":
            self.force_on = False
            return out + ["ok"]
        if head == "M124":
            self.theta_attached = bool(int(words.get("S", 0)))
            return out + ["ok"]
        if head == "M130":  # MCB-C prealign scan (proposal)
            r = self.align_result or {"R": 50.0, "DX": 0.0, "DY": 0.0, "FLAT": 0.0}
            self.align_result = None
            return out + [" ".join(f"{k}={v:.4f}" for k, v in r.items()), "ok"]
        if head in ("M3", "M110", "M111", "M126", "M127", "M128", "G24", "G4", "M204"):
            return out + ["ok"]
        return out + [f"error: unknown command {head}"]


def mcb_a_sim() -> McbSim:  # Open Micro-Manipulator fine stage, mm (PRS-FST travel ±2 mm XY, ±1.5 Z; proposal)
    return McbSim("mcb-a", {"X": (-2.0, 2.0), "Y": (-2.0, 2.0), "Z": (-1.5, 1.5)}, feed=2.0)


def mcb_b_sim() -> McbSim:  # coarse X, Y 50 mm stages at mid-travel = 0 (PRS-CXY), θ in degrees
    return McbSim("mcb-b", {"X": (-25.0, 25.0), "Y": (-25.0, 25.0), "A": (-180.0, 180.0)}, feed=10.0, seed=2)


def mcb_c_sim() -> McbSim:  # prealigner spindle (WIO-PAL, MCB-C), degrees
    return McbSim("mcb-c", {"A": (-720.0, 720.0)}, feed=180.0, seed=3)
