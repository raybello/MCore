"""Arm driver (ARM-INT driver API, ICD-06 §6.5 and ARM-INT design §7) and its kinematic simulator.

SW-ORC drives the arm through `ArmDriver`; the backend is the ARM-INT `rebot_driver` on the cell (vendor SDK over
USB-CAN, 04-build) or `ArmSim` here. The driver adds what SW-ORC owns: every move is a joint path that the engine has
validated on the twin first (SW-ORC-R27); speed classes cap the TCP speed (free 250, corridor 20, final 5 mm/s,
ICD-03 §3.4; development mode 250, SYS-016); `parked` = joints within 0.5° of the park pose and speed 0 (ARM-INT-R06).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np

from .. import kinematics as K
from ..clock import Clock
from .base import DeviceError

# "opening": the straight WET entry/exit through the shutter opening (proposal 100 mm/s, design Q11, finding F7)
SPEED_MM_S = {"free": 250.0, "opening": 100.0, "corridor": 20.0, "final": 5.0, "dock": 2.0}
# Hand-off slow zones (MCORE-266, coordinator 2026-12-21; SW-ORC design 8.3, Q18): every segment at <= 100 mm/s runs
# in the slow-zone drive mode, the settle integral on below SLOW_ZONE_V_RAD_S, after a LEAD_IN_S rest at the zone entry
# (the "lead-in" segment) so the integral has removed the gravity sag before the close approach. Measured under the
# Phase 4 DR: largest body displacement 0.3-0.6 mm in the zone against about 8 mm without the integral.
SLOW_ZONE_CLASSES = ("lead-in", "opening", "corridor", "final", "dock")
SLOW_ZONE_V_RAD_S = 0.12
LEAD_IN_S = 1.0
JOINT_SPEED_DEG_S = 60.0  # joint-space cap for the simulator (below the URDF 50 rad/s; UNVERIFIED for the real arm)
FAULTS = {"ARM_E01": "CAN timeout", "ARM_E02": "joint over-current", "ARM_E03": "following error / collision",
          "ARM_E04": "soft limit", "ARM_E05": "keep-out violation refused", "ARM_E06": "vacuum lost on the paddle",
          "ARM_E07": "tool ID mismatch", "ARM_E08": "park not confirmed", "ARM_E09": "mode refused (key not in MAINT)",
          "ARM_E10": "motor over-temperature"}


@dataclass
class ArmState:
    q_deg: list[float]
    tcp_mm: list[float]
    tool: str | None
    parked: bool
    mode: str
    speed_class: str
    moving: bool
    fault: str | None
    held: bool = False


@dataclass
class _Traj:
    path: list[np.ndarray]
    durations: list[float]
    seg: int = 0
    t: float = 0.0


@dataclass
class ArmSim:
    """Joint-path integrator: each segment lasts max(TCP length / speed, joint angle / joint speed)."""

    q: np.ndarray = field(default_factory=lambda: K.rad(K.PARK_DEG))
    traj: _Traj | None = None
    fault: str | None = None
    tool: str | None = None
    stopped: bool = False

    def plan(self, path: list[np.ndarray], speed_mm_s: float) -> None:
        pts = [self.q] + [np.asarray(p, float) for p in path]
        tm = K.tool_model(self.tool)
        durs = []
        for a, b in itertools.pairwise(pts):
            la = np.linalg.norm(K.tcp(b, tm)[0] - K.tcp(a, tm)[0]) * 1000.0
            ja = float(np.max(np.abs(b - a))) / K.D2R
            durs.append(max(la / speed_mm_s, ja / JOINT_SPEED_DEG_S, 1e-3))
        self.traj = _Traj(pts, durs)
        self.stopped = False

    def step(self, dt: float) -> None:
        tr = self.traj
        if tr is None or self.stopped:
            return
        tr.t += dt
        while tr.seg < len(tr.durations) and tr.t >= tr.durations[tr.seg]:
            tr.t -= tr.durations[tr.seg]
            tr.seg += 1
        if tr.seg >= len(tr.durations):
            self.q = tr.path[-1].copy()
            self.traj = None
            return
        a, b = tr.path[tr.seg], tr.path[tr.seg + 1]
        self.q = a + (b - a) * (tr.t / tr.durations[tr.seg])

    def moving(self) -> bool:
        return self.traj is not None and not self.stopped


class ArmDriver:
    name = "arm"

    def __init__(self, backend: ArmSim, clock: Clock):
        self.b = backend
        self.clock = clock
        self.mode = "auto"
        self.speed_class = "free"
        self.slow_zone = False   # the slow-zone drive mode (settle integral on below SLOW_ZONE_V_RAD_S)
        self.held = False
        clock.add_stepper(self.b.step)

    def state(self) -> ArmState:
        q = self.b.q
        p, _ = K.tcp(q, K.tool_model(self.b.tool))
        parked = (not self.b.moving()) and bool(np.max(np.abs(q - K.rad(K.PARK_DEG))) / K.D2R <= 0.5)
        return ArmState(K.deg(q), [round(float(v), 3) for v in K.to_bench(p)], self.b.tool, parked, self.mode,
                        self.speed_class, self.b.moving(), self.b.fault, self.held)

    def estimate_s(self, path_deg: list[list[float]], speed_class: str, q_start: list[float] | None = None) -> float:
        """Duration of a joint path with the simulator's timing law (TCP length / speed, joint angle / joint speed)."""
        tm = K.tool_model(self.b.tool)
        pts = [K.rad(q_start if q_start is not None else self.state().q_deg)] + [K.rad(q) for q in path_deg]
        t = 0.0
        if speed_class == "lead-in":
            return LEAD_IN_S
        for a, b in itertools.pairwise(pts):
            la = float(np.linalg.norm(K.tcp(b, tm)[0] - K.tcp(a, tm)[0])) * 1000.0
            t += max(la / SPEED_MM_S[speed_class], float(np.max(np.abs(b - a))) / K.D2R / JOINT_SPEED_DEG_S, 1e-3)
        return t

    def set_tool(self, name: str | None) -> None:
        self.b.tool = name

    async def move_path(self, path_deg: list[list[float]], speed_class: str = "free", timeout: float = 600.0) -> None:
        if self.b.fault:
            raise DeviceError(self.name, self.b.fault, FAULTS.get(self.b.fault, ""))
        self.slow_zone = speed_class in SLOW_ZONE_CLASSES   # the drive mode: settle integral on below the slow speed
        if speed_class == "lead-in":   # rest at the zone entry while the integral settles
            self.speed_class = speed_class
            await self.clock.sleep(LEAD_IN_S)
            return
        speed = SPEED_MM_S[speed_class]
        if self.mode == "maintenance":
            speed = min(speed, 250.0)  # SYS-016 development mode cap (driver side; hold-to-run is hardware)
        self.speed_class = speed_class
        self.held = False
        self.b.plan([K.rad(q) for q in path_deg], speed)
        t0 = self.clock.now()
        while self.b.moving():
            if self.clock.now() - t0 > timeout:
                raise DeviceError(self.name, "ARM_E03", "move timeout")
            await self.clock.sleep(0.02)
        if self.b.stopped:
            raise DeviceError(self.name, "ARM_STOPPED", "move stopped")

    async def park(self) -> None:
        await self.move_path([list(K.PARK_DEG)], "corridor")
        if not self.state().parked:
            raise DeviceError(self.name, "ARM_E08", FAULTS["ARM_E08"])

    async def hold(self) -> None:
        self.held = True  # torque hold for PRS fine steps (ARM-INT-R06)

    def stop(self) -> None:
        """Controlled stop (the Cat 1 stop itself is hardware, ARM STOP input + K5)."""
        self.b.stopped = True
        self.b.traj = None

    def set_mode(self, mode: str, key_in_maint: bool) -> None:
        if mode == "maintenance" and not key_in_maint:
            raise DeviceError(self.name, "ARM_E09", FAULTS["ARM_E09"])
        self.mode = mode

    def faults(self) -> list[str]:
        return [self.b.fault] if self.b.fault else []

    def clear_faults(self) -> None:
        self.b.fault = None
