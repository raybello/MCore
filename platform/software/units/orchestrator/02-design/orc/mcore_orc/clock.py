"""One clock for real and simulated runs (SW-ORC-R34).

The engine and the station processes wait only through `clock.sleep()` (and poll, never block, on each other).
RealClock sleeps wall time. SimClock is a virtual-time scheduler: sleepers queue a wake time; a ticker task advances
virtual time only when every registered actor (the run, each station process) is asleep, in ticks of ≤ 0.5 s so the
simulators step with it (the FW-IO simulator gets a ping before every advance: its host watchdog trips at 2 s), and
wakes the due sleepers. `speed` = virtual seconds per wall second: 1 = real time, inf = as fast as possible.
"""
from __future__ import annotations

import asyncio
import contextlib
import heapq
import itertools
import math
import time
from collections.abc import Awaitable, Callable

Stepper = Callable[[float], Awaitable[None] | None]


class Clock:
    simulated = False

    def now(self) -> float:
        raise NotImplementedError

    async def sleep(self, dt: float) -> None:
        raise NotImplementedError

    def add_stepper(self, fn: Stepper) -> None:  # simulators only
        pass

    @contextlib.asynccontextmanager
    async def actor(self):
        yield


class RealClock(Clock):
    def __init__(self):
        self._t0 = time.monotonic()

    def now(self) -> float:
        return time.monotonic() - self._t0

    async def sleep(self, dt: float) -> None:
        await asyncio.sleep(max(0.0, dt))


class SimClock(Clock):
    simulated = True

    def __init__(self, speed: float = math.inf, tick: float = 0.5):
        self.t = 0.0
        self.speed = speed
        self.tick = tick
        self._steppers: list[Stepper] = []
        self._heap: list = []
        self._seq = itertools.count()
        self._actors = 0
        self._sleeping = 0
        self._task: asyncio.Task | None = None
        self._wake: asyncio.Event | None = None

    def now(self) -> float:
        return self.t

    def add_stepper(self, fn: Stepper) -> None:
        self._steppers.append(fn)

    @contextlib.asynccontextmanager
    async def actor(self):
        self._actors += 1
        try:
            yield
        finally:
            self._actors -= 1
            self._kick()

    def _kick(self) -> None:
        if self._wake is not None:
            self._wake.set()

    def _ensure(self) -> None:
        if self._task is None or self._task.done():
            self._wake = asyncio.Event()
            self._task = asyncio.get_running_loop().create_task(self._run())

    async def sleep(self, dt: float) -> None:
        self._ensure()
        fut = asyncio.get_running_loop().create_future()
        heapq.heappush(self._heap, (self.t + max(0.0, dt), next(self._seq), fut))
        self._sleeping += 1
        self._kick()
        try:
            await fut
        finally:
            self._sleeping -= 1

    async def _step(self, dt: float) -> None:
        for fn in self._steppers:
            r = fn(dt)
            if asyncio.iscoroutine(r):
                await r

    async def _run(self) -> None:
        while True:
            # drop cancelled sleepers
            while self._heap and self._heap[0][2].done():
                heapq.heappop(self._heap)
            if not self._heap:
                self._wake.clear()
                await self._wake.wait()
                continue
            if self._sleeping < self._actors:  # an actor is busy (device I/O, a computation): let it run
                await asyncio.sleep(0.0005)
                continue
            target = min(self._heap[0][0], self.t + self.tick)
            dt = target - self.t
            if dt > 0:
                await self._step(dt)
                self.t = target
                if math.isfinite(self.speed) and self.speed > 0:
                    await asyncio.sleep(dt / self.speed)
            while self._heap and self._heap[0][0] <= self.t + 1e-9:
                _, _, fut = heapq.heappop(self._heap)
                if not fut.done():
                    fut.set_result(None)
            await asyncio.sleep(0)

    async def close(self) -> None:
        if self._task:
            self._task.cancel()
