"""ICD-06 §6.3 JSON-lines transports (IOB, TMB).

`StreamJsonTransport` is the real transport: one asyncio reader task, replies matched by id (each id answered exactly
once, deferred replies allowed), events (`evt`) to a callback. It runs on a USB-CDC serial stream on the cell and on
the FW-IO simulator's stdin/stdout in simulation: the same code either way.
`LoopbackJsonTransport` connects a Python simulator object (TMB) without a process.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
from collections import deque
from collections.abc import Callable
from typing import Any

from .base import DeviceError, DeviceTimeout

MAX_LINE = 1024  # ICD-06 §6.3


class JsonTransport:
    name = "json"

    def __init__(self):
        self.on_event: Callable[[dict], None] | None = None
        self.events: deque[dict] = deque(maxlen=2000)

    async def start(self, op: str, path: str | None = None, **kw: Any) -> asyncio.Future:
        raise NotImplementedError

    async def request(self, op: str, path: str | None = None, timeout: float = 5.0, **kw: Any) -> Any:
        fut = await self.start(op, path, **kw)
        try:
            reply = await asyncio.wait_for(fut, timeout)
        except TimeoutError as e:
            raise DeviceTimeout(self.name, f"{op} {path}") from e
        return self.value_of(reply)

    def value_of(self, reply: dict) -> Any:
        if not reply.get("ok"):
            err = reply.get("err") or {}
            raise DeviceError(self.name, err.get("code", "E_?"), err.get("msg", ""))
        return reply.get("value")

    def _event(self, m: dict) -> None:
        self.events.append(m)
        if self.on_event:
            self.on_event(m)

    async def close(self) -> None:
        pass


class StreamJsonTransport(JsonTransport):
    def __init__(self, reader: asyncio.StreamReader, writer, name: str = "iob"):
        super().__init__()
        self.name = name
        self.reader, self.writer = reader, writer
        self._id = 0
        self._pending: dict[int, asyncio.Future] = {}
        self._task = asyncio.get_running_loop().create_task(self._read_loop())

    async def _read_loop(self) -> None:
        while True:
            line = await self.reader.readline()
            if not line:
                break
            if len(line) > MAX_LINE + 1:
                self._event({"evt": "fault", "path": "link", "code": "ORC_LINE_TOO_LONG"})
                continue
            try:
                m = json.loads(line)
            except json.JSONDecodeError:
                self._event({"evt": "fault", "path": "link", "code": "ORC_BAD_JSON"})
                continue
            if "evt" in m:
                self._event(m)
                continue
            fut = self._pending.pop(m.get("id"), None)
            if fut is None:
                self._event({"evt": "fault", "path": "link", "code": "ORC_UNEXPECTED_ID", "id": m.get("id")})
            elif not fut.done():
                fut.set_result(m)
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(DeviceError(self.name, "ORC_LINK_LOST", "device closed the link"))

    async def start(self, op: str, path: str | None = None, **kw: Any) -> asyncio.Future:
        self._id += 1
        msg: dict[str, Any] = {"id": self._id, "op": op}
        if path is not None:
            msg["path"] = path
        msg.update(kw)
        fut = asyncio.get_running_loop().create_future()
        self._pending[self._id] = fut
        try:
            self.writer.write((json.dumps(msg, separators=(",", ":")) + "\n").encode())
            await self.writer.drain()
        except (ConnectionError, RuntimeError) as e:
            self._pending.pop(self._id, None)
            raise DeviceError(self.name, "ORC_LINK_LOST", str(e)) from e
        return fut

    async def close(self) -> None:
        with contextlib.suppress(OSError, RuntimeError):  # already closed
            self.writer.close()
        self._task.cancel()


class LoopbackJsonTransport(JsonTransport):
    """For Python simulators with `handle(msg) -> reply | None` (None = deferred, finished later by `step`)."""

    def __init__(self, sim, name: str):
        super().__init__()
        self.sim, self.name = sim, name
        self._id = 0
        self._pending: dict[int, asyncio.Future] = {}
        sim.reply = self._reply
        sim.emit = self._event

    def _reply(self, m: dict) -> None:
        fut = self._pending.pop(m["id"], None)
        if fut and not fut.done():
            fut.set_result(m)

    async def start(self, op: str, path: str | None = None, **kw: Any) -> asyncio.Future:
        self._id += 1
        fut = asyncio.get_running_loop().create_future()
        self._pending[self._id] = fut
        msg = {"id": self._id, "op": op, **({"path": path} if path else {}), **kw}
        r = self.sim.handle(msg)
        if r is not None:
            self._reply(r)
        return fut
