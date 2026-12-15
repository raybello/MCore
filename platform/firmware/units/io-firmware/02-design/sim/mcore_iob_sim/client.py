"""Python client for the IOB simulator (FW-IO-R18; for SW-ORC-R01 drivers and tests). Plane: MCORE-53 (FW-IO).

The simulator speaks the ICD-06 §6.3 JSON-lines protocol on stdin/stdout, exactly like the board on USB-CDC,
plus the sim-only op `sim` (advance the virtual clock, force inputs, inject faults). Example:

    from mcore_iob_sim import IobSim
    with IobSim() as iob:
        iob.request("set", "spin/0/rpm_set", value=3000)
        iob.advance(2.0)                      # keeps the host watchdog fed
        print(iob.get("spin/0/rpm"))

    iob-sim --realtime                         # the same binary on the console (wall clock)
"""
from __future__ import annotations

import json
import subprocess
import sys
from collections import deque
from pathlib import Path
from typing import Any, Self

from .build import build_host


class IobError(Exception):
    """A request answered with ok: false. `code` is the ICD-06 error code (E_INTERLOCK, E_NOVAC, ...)."""

    def __init__(self, code: str, msg: str, reply: dict):
        super().__init__(f"{code}: {msg}")
        self.code = code
        self.msg = msg
        self.reply = reply


class IobSim:
    def __init__(self, binary: Path | None = None, realtime: bool = False):
        exe = binary or build_host("iob_sim")
        args = [str(exe)] + (["--realtime"] if realtime else [])
        self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self._id = 0
        self.events: deque[dict] = deque(maxlen=10000)
        self._pending: dict[int, dict] = {}

    # ---- context manager
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if self.proc.poll() is None:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)

    # ---- raw protocol
    def send(self, msg: dict) -> int:
        """Sends a request (an id is added) and returns the id without waiting."""
        self._id += 1
        msg = {"id": self._id, **msg}
        self.proc.stdin.write(json.dumps(msg, separators=(",", ":")) + "\n")
        self.proc.stdin.flush()
        return self._id

    def _read(self) -> dict:
        line = self.proc.stdout.readline()
        if not line:
            raise EOFError("simulator exited")
        m = json.loads(line)
        if len(line.encode()) > 1025:
            raise AssertionError("line longer than 1024 bytes (ICD-06)")
        return m

    def wait(self, rid: int) -> dict:
        """Reads lines until the reply for `rid`; events and other replies are kept."""
        while rid not in self._pending:
            m = self._read()
            if "evt" in m:
                self.events.append(m)
            else:
                if m.get("id") in self._pending:
                    raise AssertionError(f"id {m['id']} answered twice")
                self._pending[m.get("id")] = m
        return self._pending.pop(rid)

    def raw(self, op: str, path: str | None = None, **kw: Any) -> dict:
        msg: dict[str, Any] = {"op": op}
        if path is not None:
            msg["path"] = path
        msg.update(kw)
        return self.wait(self.send(msg))

    def request(self, op: str, path: str | None = None, **kw: Any) -> Any:
        """Sends a request and returns its value; raises IobError for ok: false."""
        r = self.raw(op, path, **kw)
        if not r.get("ok"):
            e = r.get("err", {})
            raise IobError(e.get("code", "?"), e.get("msg", ""), r)
        return r.get("value")

    # ---- convenience
    def hello(self) -> dict:
        return self.request("hello")

    def get(self, path: str) -> Any:
        return self.request("get", path)

    def set(self, path: str, value: Any) -> Any:
        return self.request("set", path, value=value)

    def run(self, path: str, **args: Any) -> Any:
        return self.request("run", path, args=args)

    def ping(self) -> Any:
        return self.request("ping")

    def faults(self) -> list:
        return self.request("fault", "list")

    def clear_faults(self) -> list:
        return self.request("fault", "clear")

    def sim(self, path: str, **args: Any) -> Any:
        return self.request("sim", path, args=args)

    def advance(self, seconds: float, keepalive: bool = True, step: float = 0.5) -> None:
        """Advances the virtual clock. With keepalive the host pings every `step` s (a healthy SW-ORC)."""
        if not keepalive:
            self.sim("advance", s=seconds)
            return
        t = 0.0
        while t < seconds - 1e-9:
            dt = min(step, seconds - t)
            self.ping()
            self.sim("advance", s=dt)
            t += dt

    def start_run(self, path: str, **args: Any) -> int:
        """Starts a deferred run (lids, index, feeders) and returns the id; finish with wait()."""
        return self.send({"op": "run", "path": path, "args": args})

    def force(self, name: str, value: bool) -> None:
        self.sim("input", name=name, value=value)

    def release(self, name: str) -> None:
        self.sim("release", name=name)

    def param(self, name: str, value: float | bool) -> None:
        self.sim("param", name=name, value=value)

    def state(self) -> dict:
        return self.sim("state")

    def fault_events(self, code: str | None = None) -> list[dict]:
        return [e for e in self.events if e["evt"] == "fault" and (code is None or e["code"] == code)]


def main(argv: list[str] | None = None) -> int:
    """`iob-sim [--realtime]`: build the simulator and run it on this console."""
    argv = sys.argv[1:] if argv is None else argv
    exe = build_host("iob_sim")
    return subprocess.call([str(exe), *argv])


if __name__ == "__main__":
    sys.exit(main())
