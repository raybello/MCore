"""Arm driver (ARM-INT driver API, ICD-06 §6.5 and ARM-INT design §7) and its kinematic simulator.

SW-ORC drives the arm through `ArmDriver`; the backend is the ARM-INT `rebot_driver` on the cell (vendor SDK over
USB-CAN, 04-build) or `ArmSim` here. The driver adds what SW-ORC owns: every move is a joint path that the engine has
validated on the twin first (SW-ORC-R27); speed classes cap the TCP speed (free 250, corridor 20, final 5 mm/s,
ICD-03 §3.4; development mode 250, SYS-016); `parked` = joints within 0.5° of the park pose and speed 0 (ARM-INT-R06).

Two more gates live here, in every mode, because every move passes this driver:

* **Keep-out (ARM_E05).** Every path, the free jog included, is checked against the roof SF-13 detector keep-out boxes
  before the arm moves (`twin/keepout.py`, [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/)).
* **Holding torque at park** ([MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/), SW-ORC design §7, holding torque at park).
  Once the arm is seated on the park cradle (parked, still, not held for a PRS fine step, no fault, the ELC-IOB
  `arm_park_seated` input true) the driver may disable the joint servos: the cradle carries every joint (ARM-INT LP
  residual 0.000 N m). Before any move, or a PRS torque hold, it re-enables them with the command set to the measured
  joints, holds RESTORE_HOLD_S and verifies the arm is still seated and still; else it refuses (ARM_E08). This is
  not a safety function: E-stop, ARM STOP and K5 are hardware and unchanged. It is off by default
  (`config/arm.yaml` `park_torque_off: false`): the B601-DM behaviour at servo disable is UNVERIFIED (bench check B-250).
"""
from __future__ import annotations

import inspect
import math
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from .. import kinematics as K
from .. import timing as T
from ..clock import Clock
from .base import DeviceError

# "opening": the straight WET entry/exit through the shutter opening (100 mm/s, 60 deg/s joint cap; design Q11, F7;
#            passes the full 20-100 mm/s DR variation table by +1.06 to +1.40 mm and stays at 100 mm/s to keep the
#            WET shutter window under the 12 s target / 15 s guard / 20 s FW-IO auto-close).
# "slow_zone": transit slow zones (park cradle ARM-INT-P09 and the flange tool's own rack slot; 100 mm/s TCP and
#              SLOW_ZONE_V_RAD_S = 0.12 rad/s joint cap, after LEAD_IN_S = 1.0 s settle).
SPEED_MM_S = {"free": 250.0, "opening": 100.0, "slow_zone": 100.0, "corridor": 20.0, "final": 5.0, "dock": 2.0}
# Hand-off and transit slow zones (MCORE-266 Q18, MCORE-261): every segment in SLOW_ZONE_CLASSES runs in the
# slow-zone drive mode with the joint speed capped to SLOW_ZONE_V_RAD_S (0.12 rad/s) after a LEAD_IN_S (1.0 s) settle
# rest at the zone entry or departure from rest inside a slow zone (s = 0). Measured under the Phase 4 DR: largest body
# displacement 0.3-0.7 mm in the zone against about 8 mm without the integral.
SLOW_ZONE_CLASSES = ("lead-in", "slow_zone", "corridor", "final", "dock")
SLOW_ZONE_V_RAD_S = 0.12
SLOW_ZONE_JOINT_DEG_S = math.degrees(SLOW_ZONE_V_RAD_S)
LEAD_IN_S = 1.0
JOINT_SPEED_DEG_S = 60.0  # joint-space cap for free / opening moves (below URDF 50 rad/s; UNVERIFIED for real arm)
FAULTS = {"ARM_E01": "CAN timeout", "ARM_E02": "joint over-current", "ARM_E03": "following error / collision",
          "ARM_E04": "soft limit", "ARM_E05": "keep-out violation refused", "ARM_E06": "vacuum lost on the paddle",
          "ARM_E07": "tool ID mismatch", "ARM_E08": "park not confirmed", "ARM_E09": "mode refused (key not in MAINT)",
          "ARM_E10": "motor over-temperature"}
ARM_CONFIG = Path(__file__).resolve().parents[1] / "config" / "arm.yaml"


def load_arm_config() -> dict:
    """Driver settings (`config/arm.yaml`): the park holding-torque rule (MCORE-250)."""
    return yaml.safe_load(ARM_CONFIG.read_text()) or {}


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
    torque: bool = True    # joint servos enabled (False only while seated on the park cradle, MCORE-250)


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
    torque: bool = True                       # servos enabled; off = no holding torque (the cradle carries the arm)
    off_drift_deg: np.ndarray | None = None   # test hook: joint drift while the servos are off (plant)
    enable_jump_deg: np.ndarray | None = None  # test hook: joint jump when the servos are re-enabled (plant)
    torque_log: list = field(default_factory=list)   # (t, "off" | "on") for the tests and the run record
    timing: T.TimingModel = field(default_factory=lambda: T.get(T.DEFAULT))  # MCORE-261 timing selector

    def set_torque(self, on: bool, t: float = 0.0) -> None:
        """Servo enable / disable. Enable commands the measured joints (no step to an old setpoint)."""
        if on == self.torque:
            return
        if not on and self.off_drift_deg is not None:
            self.q = self.q + K.rad(self.off_drift_deg)
        if on and self.enable_jump_deg is not None:
            self.q = self.q + K.rad(self.enable_jump_deg)
        self.torque = on
        self.torque_log.append((t, "on" if on else "off"))

    def plan(self, path: list[np.ndarray], speed_mm_s: float, slow_zone: bool = False,
             durations_override: list[float] | None = None) -> None:
        if not self.torque:
            raise RuntimeError("ArmSim: move commanded with the servos disabled")
        pts = [self.q] + [np.asarray(p, float) for p in path]
        # the selected timing, every segment clamped to its speed-class cap (timing.segment_durations, design 7;
        # includes SLOW_ZONE_V_RAD_S = 0.12 rad/s when slow_zone is True)
        floor = T.classic_durations(pts, speed_mm_s, K.tool_model(self.tool), slow_zone=slow_zone)
        if durations_override is not None and len(durations_override) == len(floor):
            durs = [max(float(d), f) for d, f in zip(durations_override, floor)]
        else:
            durs = T.segment_durations(self.timing, pts, speed_mm_s, K.tool_model(self.tool), slow_zone=slow_zone)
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


PARKED_TOL_DEG = 0.5   # ARM-INT-R06: parked = every joint within 0.5 deg of the park pose and speed 0


class ArmDriver:
    name = "arm"

    def __init__(self, backend: ArmSim, clock: Clock, keepout=None, config: dict | None = None,
                 seated_input: Callable[[], Awaitable[bool | None]] | None = None):
        self.b = backend
        self.clock = clock
        self.mode = "auto"
        self.speed_class = "free"
        self.slow_zone = False   # the slow-zone drive mode (settle integral on, joint speed capped to SLOW_ZONE_V_RAD_S)
        self.joint_speed_cap_rad_s = math.radians(JOINT_SPEED_DEG_S)
        self.held = False
        self._keepout = keepout  # twin/keepout.KeepOut; loaded from config/twin.yaml on the first move if None
        cfg = load_arm_config() if config is None else config
        pt = cfg.get("park_torque") or {}
        self.park_torque_off = bool(pt.get("off_when_seated", False))
        self.restore_hold_s = float(pt.get("restore_hold_s", 1.0))
        self.restore_still_deg = float(pt.get("restore_still_deg", 0.1))
        self.seated_input = seated_input   # async () -> din/arm_park_seated (True / False / None = not readable)
        clock.add_stepper(self.b.step)

    @property
    def keepout(self):
        if self._keepout is None:
            from ..twin.keepout import KeepOut
            self._keepout = KeepOut.from_config()
        return self._keepout

    def _at_park(self, q) -> bool:
        return bool(np.max(np.abs(q - K.rad(K.PARK_DEG))) / K.D2R <= PARKED_TOL_DEG)

    def state(self) -> ArmState:
        q = self.b.q
        p, _ = K.tcp(q, K.tool_model(self.b.tool))
        parked = (not self.b.moving()) and self._at_park(q)
        return ArmState(K.deg(q), [round(float(v), 3) for v in K.to_bench(p)], self.b.tool, parked, self.mode,
                        self.speed_class, self.b.moving(), self.b.fault, self.held, self.b.torque)

    # ---------------------------------------------------------------- holding torque at park (MCORE-250)
    async def release_on_cradle(self) -> bool:
        """Disable the joint servos if, and only if, the arm is seated on the park cradle: the rule is on
        (`park_torque_off`), the arm is parked (0.5 deg, speed 0), not held for a PRS fine step, has no fault, and the
        `arm_park_seated` input reads true. Returns True when the torque was dropped. Any doubt keeps the torque."""
        if not self.park_torque_off or not self.b.torque:
            return False
        st = self.state()
        if not st.parked or st.moving or self.held or self.b.fault or self.b.stopped:
            return False
        seated = await self.seated_input() if self.seated_input is not None else None
        if seated is not True:
            return False
        self.b.set_torque(False, self.clock.now())
        return True

    async def restore_torque(self) -> None:
        """Re-enable the servos at the measured joints and hold before any move (the SW-ORC-R37 power-restore re-seat
        rule: hold position first). Refuses with ARM_E08 unless the arm is still seated and still after the hold."""
        if self.b.torque:
            return
        q0 = self.b.q.copy()
        self.b.set_torque(True, self.clock.now())
        await self.clock.sleep(self.restore_hold_s)
        q1 = self.b.q
        still = float(np.max(np.abs(q1 - q0))) / K.D2R
        if self.b.fault or not self.b.torque or not self._at_park(q1) or still > self.restore_still_deg:
            raise DeviceError(self.name, "ARM_E08", f"torque restore not verified at park (moved {still:.3f} deg, "
                                                    f"parked {self._at_park(q1)}, fault {self.b.fault})")

    def estimate_s(self, path_deg: list[list[float]], speed_class: str, q_start: list[float] | None = None) -> float:
        """Duration of a joint path with the arm's timing (the selected one, clamped to the speed-class caps,
        including SLOW_ZONE_V_RAD_S = 0.12 rad/s on SLOW_ZONE_CLASSES; classic = TCP length / speed, joint angle /
        joint speed)."""
        tm = K.tool_model(self.b.tool)
        pts = [K.rad(q_start if q_start is not None else self.state().q_deg)] + [K.rad(q) for q in path_deg]
        if speed_class == "lead-in":
            return LEAD_IN_S
        model = getattr(self.b, "timing", None) or T.get(T.DEFAULT)
        return float(sum(T.segment_durations(model, pts, SPEED_MM_S[speed_class], tm,
                                             slow_zone=speed_class in SLOW_ZONE_CLASSES)))

    def set_timing(self, name: str | None) -> str:
        """Select the arm timing for the next moves (MCORE-261). Unknown or unavailable names raise TimingError."""
        if self.b.moving():
            raise DeviceError(self.name, "ARM_BUSY", "timing changes only while the arm is still")
        self.b.timing = T.get(name)
        return self.b.timing.name

    @property
    def timing(self) -> str:
        return self.b.timing.name

    def set_tool(self, name: str | None) -> None:
        self.b.tool = name

    async def move_path(self, path_deg: list[list[float]], speed_class: str = "free", timeout: float = 600.0,
                        hold_at_end: bool = False, durations_override: list[float] | None = None) -> None:
        if self.b.fault:
            raise DeviceError(self.name, self.b.fault, FAULTS.get(self.b.fault, ""))
        self.slow_zone = speed_class in SLOW_ZONE_CLASSES   # the drive mode: settle integral on, 0.12 rad/s joint cap
        self.joint_speed_cap_rad_s = SLOW_ZONE_V_RAD_S if self.slow_zone else math.radians(JOINT_SPEED_DEG_S)
        if speed_class == "lead-in":   # rest at the zone entry or departure while the integral settles
            self.speed_class = speed_class
            await self.clock.sleep(LEAD_IN_S)
            return
        hit = self.keepout.check_path([K.deg(self.b.q)] + [list(q) for q in path_deg], self.b.tool,
                                      wafer=self.b.tool == "fork")
        if hit is not None:   # MCORE-168: refused before the arm moves, in every mode (free jog included)
            raise DeviceError(self.name, "ARM_E05", f"{FAULTS['ARM_E05']}: {hit.message()}")
        await self.restore_torque()   # MCORE-250: servos on and verified before the arm leaves the cradle
        speed = SPEED_MM_S[speed_class]
        if self.mode == "maintenance":
            speed = min(speed, 250.0)  # SYS-016 development mode cap (driver side; hold-to-run is hardware)
        self.speed_class = speed_class
        self.held = False
        q_rad_path = [K.rad(q) for q in path_deg]
        # Enforce the slow-zone joint-speed cap in the driver path (holds on both ArmSim and real backends).
        plan_fn = self.b.plan
        sig_params = inspect.signature(plan_fn).parameters
        if "durations_override" in sig_params and "slow_zone" in sig_params:
            plan_fn(q_rad_path, speed, slow_zone=self.slow_zone, durations_override=durations_override)
        elif "slow_zone" in sig_params:
            plan_fn(q_rad_path, speed, slow_zone=self.slow_zone)
        else:
            plan_fn(q_rad_path, speed)
        traj = getattr(self.b, "traj", None)
        if self.slow_zone and traj is not None and getattr(traj, "durations", None) is not None:
            pts = traj.path
            traj.durations = [
                max(float(d), float(np.max(np.abs(np.asarray(b) - np.asarray(a)))) / SLOW_ZONE_V_RAD_S)
                for a, b, d in zip(pts[:-1], pts[1:], traj.durations)
            ]
        t0 = self.clock.now()
        while self.b.moving():
            if self.clock.now() - t0 > timeout:
                raise DeviceError(self.name, "ARM_E03", "move timeout")
            await self.clock.sleep(0.02)
        if self.b.stopped:
            raise DeviceError(self.name, "ARM_STOPPED", "move stopped")
        if hold_at_end:
            self.held = True   # torque hold for a PRS fine step (ARM-INT-R06): the torque stays on
        else:
            await self.release_on_cradle()   # drops the torque only when seated on the cradle (MCORE-250)

    async def park(self) -> None:
        await self.move_path([list(K.PARK_DEG)], "corridor")
        if not self.state().parked:
            raise DeviceError(self.name, "ARM_E08", FAULTS["ARM_E08"])

    async def hold(self) -> None:
        await self.restore_torque()   # ARM-INT-R06: PRS fine steps need the joints torque-held, not only seated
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
