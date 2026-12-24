"""Run trajectory on the virtual clock, for playback in SW-UI's 3D view
([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)).

A simulated run can finish in minutes of wall time for hours of cell time (`SimClock`, speed inf), so the live
`/ws/state` stream cannot carry it. While a simulated run executes, `TrajectoryRecorder` samples the cell state
(`Cell.snapshot()`, the `/ws/state` frame without `arm.bodies`) on the virtual clock and the engine stores the frames
in the run record (`frames` table). `GET /runs/{id}/trajectory` returns them with `arm.bodies` added
(`twin.export.body_poses`, the same as the live stream), so the app plays them with its replay player.

**Bounded size (PM condition 2026-12-24).** At most `FPS` frames per virtual second, and only when something
changed (a joint by more than `Q_TOL_DEG`, a tool, a wafer, a lid or the shutter, the PackML state, an alarm): an
idle cell between moves costs nothing, and the frame before a change holds on playback (the player shows the last
frame at or before the cursor). Lid and shutter states are read from the IOB every `LID_REFRESH_S` virtual seconds.
The size measured for TV-1 slots 1-2 is in SW-ORC design 10.2. Real (wall-clock) runs record no trajectory: the live
stream and its replay buffer show them.
"""
from __future__ import annotations

import contextlib

FPS = 10.0               # frames per virtual second at most, while something changes
Q_TOL_DEG = 0.01         # a joint change below this is not a change
LID_REFRESH_S = 1.0      # lid / shutter read-back period, virtual seconds
LID_PATHS = (("CTS-SPN", "spin/0/lid"), ("WET-BNC", "wet/0/lid"), ("CUR-HOT", "heater/1/lid"))


def _key(f: dict) -> tuple:
    a = f["arm"]
    return (a["tool"], a["fault"], tuple(sorted(f["wafers"].items())), tuple(sorted(f["tools"].items())),
            tuple(sorted((k, v) for k, v in f["stations"].items() if k.endswith((".lid", ".shutter")))),
            f["packml"]["state"], f["packml"]["mode"], tuple(f["alarms"]))


class TrajectoryRecorder:
    """Clock stepper: one frame per 1/FPS virtual seconds at most, only on a change. `frames` is the result."""

    def __init__(self, cell, fps: float = FPS):
        self.cell = cell
        self.fps = fps
        self.frames: list[dict] = []
        self.active = False
        self._last_t = -1e9
        self._last_q: list[float] | None = None
        self._last_key: tuple | None = None
        self._lid_t = -1e9
        cell.clock.add_stepper(self.step)

    def start(self) -> None:
        self.frames, self.active = [], True
        self._last_t, self._last_q, self._last_key, self._lid_t = -1e9, None, None, -1e9
        self.sample(force=True)

    def stop(self) -> list[dict]:
        if self.active:
            self.sample(force=True)
        self.active = False
        return self.frames

    async def _refresh_lids(self) -> None:
        s = self.cell.station_state
        with contextlib.suppress(Exception):   # a read-back problem is the run's alarm, not the recorder's
            for st, path in LID_PATHS:
                v = await self.cell.iob.get(path)
                s[f"{st}.lid_state"], s[f"{st}.lid"] = v, 1.0 if v == "open" else 0.0
            sh = await self.cell.iob.get("wet/shutter")
            s["WET-EXH.shutter_state"], s["WET-EXH.shutter"] = sh, 1.0 if sh == "open" else 0.0

    async def step(self, dt: float) -> None:
        """Called by the clock with each advance (after the arm simulator stepped to t + dt)."""
        if not self.active:
            return
        t = self.cell.clock.now() + dt
        if t - self._lid_t >= LID_REFRESH_S:
            self._lid_t = t
            await self._refresh_lids()
        self.sample(t)

    def sample(self, t: float | None = None, force: bool = False) -> None:
        f = self.cell.snapshot()
        if t is not None:
            f["t"] = round(t, 3)
        q = f["arm"]["joints_deg"]
        key = _key(f)
        moved = self._last_q is None or max(abs(a - b) for a, b in zip(q, self._last_q)) > Q_TOL_DEG
        changed = key != self._last_key
        if not force and not changed and not (moved and f["t"] - self._last_t >= 1.0 / self.fps - 1e-9):
            return
        if self.frames and self.frames[-1]["t"] == f["t"]:
            self.frames.pop()
        f["arm"]["joints_deg"] = [round(float(v), 3) for v in q]
        f["seq"] = len(self.frames)
        self.frames.append(f)
        self._last_t, self._last_q, self._last_key = f["t"], q, key


def thin(frames: list[dict], max_frames: int) -> list[dict]:
    """At most `max_frames` frames for the app: the first and last, every frame where a tool, wafer, lid, shutter, the
    PackML state or an alarm changes (so playback never misses a hand-off), and the rest evenly from what is left."""
    n = len(frames)
    if n <= max_frames:
        return frames
    keep = {0, n - 1}
    keep |= {i for i in range(1, n) if _key(frames[i]) != _key(frames[i - 1])}
    if len(keep) >= max_frames:   # more changes than the budget: evenly over the change frames
        ks = sorted(keep)
        return [frames[ks[round(i * (len(ks) - 1) / (max_frames - 1))]] for i in range(max_frames)]
    rest = [i for i in range(n) if i not in keep]
    m = max_frames - len(keep)
    keep |= {rest[round(i * (len(rest) - 1) / max(1, m - 1))] for i in range(m)} if m > 0 and rest else set()
    return [frames[i] for i in sorted(keep)]


def with_bodies(twin, frames: list[dict]) -> list[dict]:
    """Add `arm.bodies` (bench 4x4 of every moving body) to each frame, as `/ws/state` does; cached per pose."""
    from .twin import export as twin_export
    cache: dict = {}
    out = []
    for f in frames:
        a = f["arm"]
        k = (tuple(a["joints_deg"]), a["tool"], "PADDLE" in f["wafers"].values())
        if k not in cache:
            cache[k] = twin_export.body_poses(twin, list(k[0]), k[1], k[2])
        out.append(dict(f, arm=dict(a, bodies=cache[k])))
    return out
