"""IOB driver (ELC-IOB + FW-IO, ICD-06 §6.3 and the FW-IO design §3 resource rows).

Real cell: `/dev/mcore/iob` (USB-CDC). Simulation: the FW-IO host simulator binary from PR #74, started as a
subprocess and spoken to over its stdin/stdout with the same StreamJsonTransport; virtual time advances with the
simulator-only `sim advance` op, always after a `ping` (the FW-IO host watchdog trips after 2 s of silence).
"""
from __future__ import annotations

import asyncio
from typing import Any

from ..clock import Clock
from .base import DeviceError, DeviceTimeout, ReadbackUnavailable
from .jsonlines import JsonTransport, StreamJsonTransport

SCHEMA_MAJOR = 1
READBACK_KEYS = ("zero_cts", "zero_wet", "en_cts", "en_wet", "aqx", "slv", "overspeed", "limiter", "wd_ok")


class IobDriver:
    name = "iob"

    def __init__(self, transport: JsonTransport, clock: Clock):
        self.t = transport
        self.clock = clock
        self.hello_info: dict = {}
        self.faults_seen: list[dict] = []
        self.t.on_event = self._on_event
        self.listeners: list = []

    def _on_event(self, m: dict) -> None:
        if m.get("evt") == "fault":
            self.faults_seen.append(m)
        for fn in self.listeners:
            fn(m)

    async def connect(self) -> dict:
        self.hello_info = await self.t.request("hello")
        major = int(str(self.hello_info.get("schema", "0")).split(".")[0])
        if major != SCHEMA_MAJOR:
            raise DeviceError(self.name, "ORC_SCHEMA", f"unknown IOB schema {self.hello_info.get('schema')}")
        return self.hello_info

    # ---- primitive ops
    async def get(self, path: str) -> Any:
        return await self.t.request("get", path)

    async def set(self, path: str, value: Any) -> Any:
        return await self.t.request("set", path, value=value)

    async def run(self, path: str, **args: Any) -> Any:
        return await self.t.request("run", path, args=args)

    async def run_deferred(self, path: str, timeout: float = 10.0, **args: Any) -> Any:
        """Deferred run (lids, shutter, index, changer, feeders): waits on the engine clock, so it is the same code
        in real time and in virtual time."""
        fut = await self.t.start("run", path, args=args)
        t0 = self.clock.now()
        while not fut.done():
            if self.clock.now() - t0 > timeout:
                raise DeviceTimeout(self.name, f"run {path} not answered in {timeout} s")
            await self.clock.sleep(0.05)
        return self.t.value_of(fut.result())

    async def ping(self) -> Any:
        return await self.t.request("ping")

    async def faults(self) -> list:
        return await self.t.request("fault", "list")

    async def clear_faults(self) -> list:
        return await self.t.request("fault", "clear")

    # ---- read-back (SW-ORC-R26)
    async def readback(self) -> dict:
        rb = await self.get("hw/readback")
        if not isinstance(rb, dict) or any(k not in rb or rb[k] == "unavailable" for k in READBACK_KEYS):
            raise ReadbackUnavailable(self.name, "hw/readback")
        return rb

    async def safety(self) -> dict:
        s = await self.get("safety/inputs")
        if not isinstance(s, dict) or "inputs" not in s:
            raise ReadbackUnavailable(self.name, "safety/inputs")
        return s

    async def close(self) -> None:
        await self.t.close()


class SimIob:
    """Starts the FW-IO simulator and registers its virtual-time stepper on the SimClock."""

    def __init__(self, clock: Clock, readback_valid: bool = True):
        self.clock = clock
        self.readback_valid = readback_valid
        self.proc: asyncio.subprocess.Process | None = None
        self.driver: IobDriver | None = None

    async def start(self) -> IobDriver:
        from ..paths import import_iob_sim

        sim = import_iob_sim()
        exe = sim.build_host("iob_sim")
        self.proc = await asyncio.create_subprocess_exec(str(exe), stdin=asyncio.subprocess.PIPE,
                                                         stdout=asyncio.subprocess.PIPE, limit=1 << 16)
        tr = StreamJsonTransport(self.proc.stdout, self.proc.stdin, name="iob")
        self.driver = IobDriver(tr, self.clock)
        self.clock.add_stepper(self.advance)
        await self.driver.connect()
        if not self.readback_valid:
            await self.param("readback_valid", False)
        await self.advance(0.6)  # inputs settle, HB2 zero-speed timers elapse (as the FW-IO tests do)
        await self.driver.run_deferred("heater/1/lid", action="close", timeout=6.0)  # V21 opens at power-up
        return self.driver

    # The simulator's virtual-time stepper waits this long in real time. Its 5 s request default could trip while a
    # synchronous twin check holds the event loop (a test cell without the off-loop planner, Python checker under the
    # plan clearance table: ~8 s); the DeviceTimeout then ended the SimClock runner and every sleeper hung (MCORE-266).
    # The simulator still answers in milliseconds; this only bounds a dead subprocess.
    STEP_TIMEOUT_S = 60.0

    async def advance(self, dt: float) -> None:
        tr = self.driver.t
        await tr.request("ping", timeout=self.STEP_TIMEOUT_S)
        await tr.request("sim", "advance", timeout=self.STEP_TIMEOUT_S, args={"s": dt})

    async def param(self, name: str, value: float | bool) -> None:
        await self.driver.t.request("sim", "param", args={"name": name, "value": value})

    async def force(self, name: str, value: bool) -> None:
        await self.driver.t.request("sim", "input", args={"name": name, "value": value})

    async def release(self, name: str) -> None:
        await self.driver.t.request("sim", "release", args={"name": name})

    async def close(self) -> None:
        if self.proc and self.proc.returncode is None:
            self.proc.stdin.close()
            try:
                await asyncio.wait_for(self.proc.wait(), 5)
            except TimeoutError:  # pragma: no cover
                self.proc.kill()
