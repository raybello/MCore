"""The cell: devices, cell model, twin, PackML unit and alarms in one object (SW-ORC-R01, R03, R27, R34).

`Cell.simulated()` starts every device simulated on one SimClock; `Cell.real()` (04-build) opens the serial ports and
the vendor SDKs. Everything above the drivers is the same object and the same code in both cases.
"""
from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import kinematics as K
from . import poses as P
from .clock import Clock, SimClock
from .devices.arm import ArmDriver, ArmSim
from .devices.base import DeviceError
from .devices.camera import CameraSim, VisionSim
from .devices.gcode import GcodeClient, LoopbackLines, mcb_a_sim, mcb_b_sim, mcb_c_sim
from .devices.iob import IobDriver, SimIob
from .devices.jsonlines import LoopbackJsonTransport
from .devices.tmb import TmbDriver, TmbSim
from .model import CellModel
from .packml import PackMLUnit
from .twin.validator import CheckResult, Twin

log = logging.getLogger("mcore_orc.transit")
LIDS = {"CTS-SPN": "CTS-SPN.lid", "WET-BNC": "WET-BNC.lid", "CUR-HOT": "CUR-HOT.lid"}
TRANSITS = Path(__file__).resolve().parent / "twin" / "data" / "transits.json"
PLANNER_VERSION = "3"   # 2: link check hull + vendor mesh on every link pair (MCORE-271); 3: true paddle frame, hull containment (MCORE-266 Step 0b)


_TAUGHT_OK: dict = {}


class TaughtPoseError(RuntimeError):
    """A taught or stored pose fails the arm self-collision check (SW-ORC-R37): the engine refuses to run."""


def geometry_hash() -> str:
    """Stored transits are valid only for the geometry, the twin rules and the planner they were planned with."""
    from . import paths
    h = hashlib.sha256(PLANNER_VERSION.encode())
    for p in (paths.placements(), Path(__file__).resolve().parent / "config" / "twin.yaml"):
        h.update(paths.text_bytes(p))   # LF on every OS (Windows checkouts have CRLF)
    for cache in ("step_cache.npz", "fork_cache.npz", "link_model.npz"):
        c = Path(__file__).resolve().parent / "twin" / "data" / cache
        if c.exists():
            h.update(c.read_bytes())
    return h.hexdigest()[:16]


@dataclass
class Alarm:
    t: float
    code: str
    message: str
    source: str = ""
    active: bool = True


class SimSensors:
    """Plant-side sensors the FW-IO simulator does not model (requirements C11): the paddle vacuum S5 and the tool ID
    voltages follow the plant (where wafers and tools physically are); rack PRESENT inputs and the dock Hall state are
    pushed into the FW-IO simulator so its own interlocks (ATC OPEN, tool rails) see them."""

    def __init__(self, cell: Cell):
        self.cell = cell
        self.paddle_valve = False
        self.empty_slots: set[int] = set()   # plant: cassette slots with no wafer (touch check, SW-ORC-R16)
        self.true_d_mm: float = 100.0        # plant: real wafer diameter (lot feed-forward, SW-ORC-R15)

    async def paddle_kpa(self) -> float:
        on = self.paddle_valve and self.cell.model.wafer_at("PADDLE") is not None
        return -70.0 if on else -5.0

    def dock_id_v(self) -> float:
        from .model import id_voltage
        t = self.cell.model.dock_tool()
        return id_voltage(t.code if t else None)

    def atc_id_v(self) -> float:
        from .model import id_voltage
        t = self.cell.model.flange_tool()
        return id_voltage(t.code if t else None)

    async def sync_plant(self) -> None:
        siob = self.cell.sims["iob"]
        for slot, name in self.cell.model.rack_slots.items():
            present = self.cell.model.tools[name].location == f"RCK:{slot}"
            await siob.force(f"rck_present_{slot}", present)
        await siob.param("dock_state", 1 if self.cell.model.dock_tool() else 0)
        await siob.force("arm_park_seated", bool(self.cell.arm.state().parked))   # plant: the cradle seat switch
        await self.cell.clock.sleep(0.05)  # one simulator tick: the IOB reads its inputs every 1 ms


class RealSensors:  # pragma: no cover - cell hardware (04-build)
    def __init__(self, cell: Cell):
        self.cell = cell

    async def paddle_kpa(self) -> float:
        return float(await self.cell.iob.get("ain/5/kpa"))

    def dock_id_v(self) -> float:
        return self._dock_id_v

    def atc_id_v(self) -> float:
        return self._atc_id_v

    async def sync_plant(self) -> None:
        self._dock_id_v = (await self.cell.iob.get("dock/state"))["id_v"]
        self._atc_id_v = (await self.cell.iob.get("atc/state"))["id_v"]


@dataclass
class Cell:
    clock: Clock
    iob: IobDriver
    mcb_a: GcodeClient
    mcb_b: GcodeClient
    mcb_c: GcodeClient
    tmb: TmbDriver
    arm: ArmDriver
    twin: Twin
    model: CellModel = field(default_factory=CellModel.default)
    packml: PackMLUnit = field(default_factory=PackMLUnit)
    cameras: dict = field(default_factory=dict)
    vision: VisionSim = field(default_factory=VisionSim)
    alarms: list[Alarm] = field(default_factory=list)
    run_flags: dict = field(default_factory=dict)
    station_tasks: dict = field(default_factory=dict)
    station_state: dict = field(default_factory=dict)
    sims: dict = field(default_factory=dict)
    _motion_cache: dict = field(default_factory=dict)
    sensors: object = None
    last_station: str = "RCK"
    transit_store: dict = field(default_factory=dict)
    process_log: list = field(default_factory=list)
    alarm_listeners: list = field(default_factory=list)
    transit_store_dirty: bool = False
    events: list = field(default_factory=list)  # (t, kind, data) for the stream and the record
    planner: object = None  # planproc.PlanProcess: dry runs and step planning in their own process (MCORE-248)
    plan_cache: object = None  # plan_cache.PlanCache: safe dry-run cache (MCORE-256)
    motion_log: list | None = None  # during a run step: every twin check of the step, for the read-out (MCORE-261)
    shield: object = None  # shield.RuntimeShield: deterministic runtime safety shield (MCORE-269)

    def get_shield(self):
        if self.shield is None:
            from .shield import RuntimeShield
            # Fail-safe: an unknown or missing clock counts as real hardware (simulated=False),
            # so the production-stage requirement can never be skipped by a missing attribute.
            sim = bool(getattr(self.clock, "simulated", False)) if self.clock is not None else False
            self.shield = RuntimeShield(self.twin, simulated=sim)
        return self.shield

    def get_plan_cache(self):
        if self.plan_cache is None:
            from .plan_cache import PlanCache, default_cache_dir
            self.plan_cache = PlanCache(default_cache_dir())
        return self.plan_cache

    # ------------------------------------------------------------------ construction
    @classmethod
    async def simulated(cls, speed: float = math.inf, twin_exclusions: tuple[str, ...] = (),
                        readback_valid: bool = True, twin: Twin | None = None, cameras: dict | None = None) -> Cell:
        """Simulated cell. `cameras` replaces the synthetic `CameraSim`s (e.g. live Isaac Sim frames from
        `devices.isaac_camera.isaac_cameras`, MCORE-270)."""
        clock = SimClock(speed=speed)
        siob = SimIob(clock, readback_valid=readback_valid)
        iob = await siob.start()
        sims = {"iob": siob, "mcb-a": mcb_a_sim(), "mcb-b": mcb_b_sim(), "mcb-c": mcb_c_sim(), "tmb": TmbSim()}
        for k in ("mcb-a", "mcb-b", "mcb-c"):
            clock.add_stepper(sims[k].step)
        arm = ArmDriver(ArmSim(tool="fork"), clock)
        tw = twin or Twin(exclusions=twin_exclusions)
        from .twin.keepout import KeepOut, boxes_from_config
        arm._keepout = KeepOut(boxes_from_config(tw.cfg))   # the same keep-out boxes as the twin (MCORE-168)
        cell = cls(clock=clock, iob=iob,
                   mcb_a=GcodeClient(LoopbackLines(sims["mcb-a"]), clock, "mcb-a"),
                   mcb_b=GcodeClient(LoopbackLines(sims["mcb-b"]), clock, "mcb-b"),
                   mcb_c=GcodeClient(LoopbackLines(sims["mcb-c"]), clock, "mcb-c"),
                   tmb=TmbDriver(LoopbackJsonTransport(sims["tmb"], "tmb")), arm=arm, twin=tw, sims=sims,
                   cameras=cameras or {r: CameraSim(r) for r in ("cam-scope", "cam-up", "cam-spare")})
        cell.sensors = SimSensors(cell)
        arm.seated_input = cell.arm_park_seated   # ELC-IOB din/arm_park_seated, the seat confirmation (MCORE-250)
        cell.model.tools["fork"].location = "FLANGE"
        cell.load_transits()
        failures = cell.validate_taught()
        if failures:  # SW-ORC-R37: never run with a taught or stored pose that self-collides
            await cell.close()
            raise TaughtPoseError("taught / stored poses fail the self-collision check: " + "; ".join(failures[:10]))
        await cell.tmb.connect()
        return cell

    async def close(self) -> None:
        for t in self.station_tasks.values():
            t.cancel()
        if "iob" in self.sims:
            await self.sims["iob"].close()
        if hasattr(self.clock, "close"):
            await self.clock.close()

    async def arm_park_seated(self) -> bool | None:
        """The ELC-IOB park-seated input (ICD-06 din/arm_park_seated, ICD-09 9.5); None when it cannot be read."""
        try:
            await self.sensors.sync_plant()
            return bool(await self.iob.get("din/arm_park_seated"))
        except Exception:   # noqa: BLE001 - unreadable = not confirmed: the driver keeps the torque
            return None

    # ------------------------------------------------------------------ alarms and events
    def alarm(self, code: str, message: str, source: str = "") -> Alarm:
        a = Alarm(self.clock.now(), code, message, source)
        self.alarms.append(a)
        for fn in self.alarm_listeners:
            fn(a)
        self.event("alarm", {"code": code, "message": message, "source": source})
        return a

    def event(self, kind: str, data: dict) -> None:
        self.events.append((self.clock.now(), kind, data))
        if len(self.events) > 5000:
            del self.events[:1000]

    # ------------------------------------------------------------------ twin
    def sync_twin(self, lids: dict[str, float] | None = None) -> None:
        self.twin.sync_tools({n: t.location for n, t in self.model.tools.items()})
        for st, key in LIDS.items():
            self.twin.set_articulation(key, (lids or {}).get(st, self.station_state.get(f"{st}.lid", 0.0)))
        sh = (lids or {}).get("WET-EXH.shutter", self.station_state.get("WET-EXH.shutter", 0.0))
        self.twin.set_articulation("WET-EXH.shutter", sh)

    def validate_plan(self, plan: P.PathPlan, lids: dict[str, float] | None = None, model: CellModel | None = None,
                      tool: str | None = "auto", locs: dict | None = None) -> CheckResult:
        """Validate a whole path plan on the twin (cached by plan, tools and lid state). `model` = the (shadow)
        model whose tool locations apply, so a dry run checks each step in the state it will run in. Runs in plan
        mode: the planner's tilt and clearance margins apply to station motions as to transits (MCORE-266)."""
        self.twin._tilt_plan += 1
        try:
            r = Cell._validate_plan(self, plan, lids, model, tool, locs)   # unbound: tests pass a stand-in cell
        finally:
            self.twin._tilt_plan -= 1
        _log_motion(self, plan.name, r)
        return r

    def _validate_plan(self, plan, lids=None, model=None, tool="auto", locs=None) -> CheckResult:
        if not plan.ok:
            return CheckResult(False, "red", messages=[f"no path: {plan.error}"])
        m = model or self.model
        locs = dict(locs) if locs is not None else {n: t.location for n, t in m.tools.items()}
        if tool == "auto":
            tool = next((n for n, at in locs.items() if at == "FLANGE"), None)
        qhash = hashlib.sha1(json.dumps([[round(v, 2) for v in q] for q in plan.all_q()]).encode()).hexdigest()
        key = (plan.name, qhash, tool, tuple(sorted(locs.items())), tuple(sorted((lids or {}).items())),
               tuple(self.twin.exclusions))
        if key in self._motion_cache:
            return self._motion_cache[key]
        try:
            phases = tool_change_phases(plan, tool, locs)
        except ValueError as e:
            return CheckResult(False, "red", messages=[f"{plan.name}: {e}"])
        for st, k in LIDS.items():
            self.twin.set_articulation(k, (lids or {}).get(st, 0.0))
        self.twin.set_articulation("WET-EXH.shutter", (lids or {}).get("WET-EXH.shutter", 0.0))
        own = P.twin_station(plan.station)
        worst = CheckResult(True, "ok")
        best: dict[tuple, object] = {}
        rank = {"ok": 0, "amber": 1, "red": 2}
        prev = None
        cur = None
        for seg, (seg_tool, seg_locs) in zip(plan.segments, phases):
            if seg_locs is not cur:  # the tool changed hands at the dock segment: the scene follows (MCORE-266 0b)
                self.twin.sync_tools(seg_locs)
                cur = seg_locs
            from .devices.arm import SLOW_ZONE_CLASSES, SPEED_MM_S
            self.twin.plan_speed_mm_s = SPEED_MM_S.get(seg.speed, 0.0)   # the segment's speed class (plan clearance)
            # a segment in SLOW_ZONE_CLASSES (slow_zone, corridor, final, dock) after the plan's lead-in runs at
            # <= 0.12 rad/s with the settle integral on: slow_zone_mm applies. WET "opening" (100 mm/s, 60 deg/s) is
            # not in SLOW_ZONE_CLASSES and is checked against the full 20-100 mm/s variation table (MCORE-261).
            self.twin.plan_slow_zone = seg.speed in SLOW_ZONE_CLASSES and any(
                s_.speed == "lead-in" for s_ in plan.segments)
            try:
                r = self.twin.check_path(seg.q, tool=seg_tool, wafer=seg.wafer, own_station=own,
                                         contact_ok="tool" if plan.tool == "none" else "seat", q_start=prev)
            finally:
                self.twin.plan_speed_mm_s = None
                self.twin.plan_slow_zone = False
            prev = seg.q[-1]
            worst.violations += r.violations
            worst.joint_margin_deg = min(worst.joint_margin_deg, r.joint_margin_deg)
            for pr in r.min_by_pair:   # the closest approach of each pair over the plan (performance read-out)
                k = (pr.a, pr.b, pr.b_part) if pr.b == "SELF" else (pr.a, pr.b)
                if k not in best or pr.distance_mm < best[k].distance_mm:
                    best[k] = pr
            if r.tilt_max_deg is not None:
                worst.tilt_max_deg = max(worst.tilt_max_deg or 0.0, r.tilt_max_deg)
            if rank[r.status] > rank[worst.status]:
                worst.status, worst.ok = r.status, False
        if cur is not None and cur is not locs:
            self.twin.sync_tools(locs)  # leave the scene in the plan's starting state, as before
        worst.messages = [f"{plan.name}: {len(plan.segments)} segments"]
        worst.min_by_pair = sorted(best.values(), key=lambda p: p.distance_mm)
        self._motion_cache[key] = worst
        return worst

    async def _measured_paddle_vacuum_ok(self) -> bool:
        """Read the measured S5 paddle vacuum pressure against PADDLE_VAC_KPA (-50 kPa); fail-safe False on missing."""
        from .interlocks import PADDLE_VAC_KPA

        sensor = getattr(self, "sensors", None)
        read_kpa = getattr(sensor, "paddle_kpa", None)
        if not callable(read_kpa):
            return False
        try:
            val = read_kpa()
            if inspect.isawaitable(val):
                val = await val
            kpa = float(val)
        except Exception:  # noqa: BLE001 - unreadable/missing vacuum sensor fails safe to friction-only
            return False
        return math.isfinite(kpa) and kpa <= PADDLE_VAC_KPA

    async def _shielded_move(self, path_deg: list[list[float]], speed_class: str, *, wafer: bool = False,
                             own: tuple | None = None, contact_ok: object = False, existing_check=None,
                             path_name: str = "") -> None:
        """Verify every arm move through the deterministic runtime shield before commanding ARM-INT (MCORE-269)."""
        if not path_deg:
            return
        from .actions import StepError
        from .shield import ShieldHoldError

        sh = self.get_shield()
        q0 = self.arm.state().q_deg
        full_path = [list(q0)] + [list(q) for q in path_deg]
        tool = self.flange_tool_name()
        vac_on = await self._measured_paddle_vacuum_ok() if wafer else False
        try:
            dec = sh.verify_and_select(
                full_path,
                speed_class=speed_class,
                tool=tool,
                wafer=wafer,
                vacuum_on=vac_on,
                own_station=own,
                contact_ok=contact_ok,
                timing_model=self.arm.b.timing,
                dry_run=False,
                path_name=path_name,
                timestamp_s=self.clock.now() if self.clock is not None else 0.0,
                existing_check=existing_check,
                check_disk_weights=False,
                raise_on_hold=True,
            )
        except ShieldHoldError as exc:
            self.arm.stop()
            self.event("shield", exc.decision.as_dict())
            self.alarm("SHIELD_HOLD", str(exc), path_name or "shield")
            raise StepError("SHIELD_HOLD", str(exc)) from exc
        if dec.status != "pass":
            self.event("shield", dec.as_dict())
        await self.arm.move_path(path_deg, speed_class, durations_override=dec.durations_s)

    async def move_transit(self, path: list[list[float]], *, check=None, wafer: bool | None = None,
                           own: tuple | None = None, path_name: str = "transit") -> None:
        """A transit, with its slow zones (MCORE-266 Q18, MCORE-261): the park-cradle approach and the rack docking
        approach at the flange tool's own slot run at the ``slow_zone`` class (100 mm/s TCP, 0.12 rad/s joint cap,
        settle integral on), after a 1.0 s ``lead-in`` rest both when entering a zone from free motion and when
        departing from rest inside a slow zone (s = 0); the rest runs free."""
        tool = self.flange_tool_name()
        has_wafer = (self.model.wafer_at("PADDLE") is not None) if wafer is None else bool(wafer)
        tw = self.twin
        tw.sync_tools({n: t.location for n, t in self.model.tools.items()})
        q0 = self.arm.state().q_deg
        tclass = "fork" if tool == "fork" else (None if tool is None else "docking")
        from .twin.validator import sample_path
        pts = sample_path([q0] + [list(q) for q in path], tclass, 4.0)   # dense, as the plan-mode check splits
        flags = [tw.slow_zone_at(q, tclass) for q in pts]
        if not any(flags):
            await self._shielded_move(path, "free", wafer=has_wafer, own=own, existing_check=check,
                                      path_name=path_name)
            return
        if not any(flags[1:]):
            # starts inside a slow zone (flags[0] True) and exits on the first sample: settle before moving
            await self._shielded_move([self.arm.state().q_deg], "lead-in", wafer=has_wafer, own=own,
                                      existing_check=check, path_name=f"{path_name} (lead-in)")
            await self._shielded_move(pts[1:2], "slow_zone", wafer=has_wafer, own=own, existing_check=check,
                                      path_name=f"{path_name} (slow_zone)")
            if len(pts) > 2:
                await self._shielded_move(pts[2:], "free", wafer=has_wafer, own=own, existing_check=check,
                                          path_name=f"{path_name} (free)")
            return
        run, zone = [], flags[1]
        prev_zone = False   # False at s = 0 so departing from rest inside a slow zone also gets the 1.0 s lead-in
        for q, z in zip(pts[1:], flags[1:]):
            if z != zone and run:
                if zone and not prev_zone:
                    await self._shielded_move([self.arm.state().q_deg], "lead-in", wafer=has_wafer, own=own,
                                              existing_check=check, path_name=f"{path_name} (lead-in)")
                await self._shielded_move(run, "slow_zone" if zone else "free", wafer=has_wafer, own=own,
                                          existing_check=check, path_name=path_name)
                prev_zone, run, zone = zone, [], z
            run.append(q)
        if run:
            if zone and not prev_zone:
                await self._shielded_move([self.arm.state().q_deg], "lead-in", wafer=has_wafer, own=own,
                                          existing_check=check, path_name=f"{path_name} (lead-in)")
            await self._shielded_move(run, "slow_zone" if zone else "free", wafer=has_wafer, own=own,
                                      existing_check=check, path_name=path_name)

    def flange_tool_name(self) -> str | None:
        t = self.model.flange_tool()
        return t.name if t else None

    TRANSIT_Z_DECK = (330.0, 300.0, 360.0, 270.0)  # transit heights tried, deck mm (above the rack and the lids)

    @staticmethod
    def _fork_heading_deg(R) -> float:
        """Heading of a level fork orientation (inverse of kinematics.R_flange_fork; the flange axis is pitched)."""
        z = R[:, 2]
        return math.degrees(math.atan2(z[1], z[0]) - K.FORK_CRANK)

    @staticmethod
    def _level_arc(a_mm, b_mm, ha_deg, hb_deg, tm, q_seed, base, turn: int, step=4.0, step_deg=2.0):
        """Joint path of a level-paddle swing (MCORE-266 Step 0b, wafer tilt bound): the TCP on an arc about the arm
        axis from a to b (radius, height and the paddle heading relative to the azimuth interpolated), orientation
        R_flange_fork(heading) at every sample (paddle level), continuous IK; `turn` +1 / -1 picks the direction."""
        va, vb = a_mm[:2] - base, b_mm[:2] - base
        ra, rb = float(np.linalg.norm(va)), float(np.linalg.norm(vb))
        aa, ab = math.atan2(va[1], va[0]), math.atan2(vb[1], vb[0])

        def wrap(x):
            return (x + math.pi) % (2 * math.pi) - math.pi
        d = wrap(ab - aa)
        if (turn > 0) != (d >= 0):
            d -= math.copysign(2 * math.pi, d) if d != 0 else -turn * 2 * math.pi
        rel_a, rel_b = wrap(math.radians(ha_deg) - aa), wrap(math.radians(hb_deg) - ab)
        dr = wrap(rel_b - rel_a)
        length = abs(d) * max(ra, rb) + abs(rb - ra) + abs(b_mm[2] - a_mm[2])
        n = max(1, math.ceil(max(length / step, math.degrees(abs(d)) / step_deg, math.degrees(abs(dr)) / step_deg)))
        out, q = [], K.rad(q_seed)
        for i in range(1, n + 1):
            t = i / n
            az, r = aa + d * t, ra + (rb - ra) * t
            p = np.array([base[0] + r * math.cos(az), base[1] + r * math.sin(az), a_mm[2] + (b_mm[2] - a_mm[2]) * t])
            q_new, ok = K.ik(p / 1000.0, K.R_flange_fork(math.degrees(az + rel_a + dr * t)), tm, q)
            if not ok or float(np.max(np.abs(q_new - q))) > math.radians(10.0):
                raise P.PoseError(f"no continuous level IK at {np.round(p, 1).tolist()}")
            q = q_new
            out.append(K.deg(q))
        return out

    def _transit_candidates(self, q_from, q_to, tool, wafer: bool = False):
        """Candidate joint paths, in order: the direct PTP; with a wafer on the fork, lift, retract toward the arm
        axis, a level-paddle swing about the arm axis (both ways), extend, lower (MCORE-266: the paddle tilt bound);
        lift, retract, swing, extend, lower (straight TCP lines sampled every 4 mm with continuous IK, PTP for the
        swing); the same through the hub."""
        yield [q_to]
        tm = K.tool_model(tool)
        pa, Ra = K.tcp(K.rad(q_from), tm)
        pb, Rb = K.tcp(K.rad(q_to), tm)
        Ra, Rb = Ra @ K.tool_R(tm), Rb @ K.tool_R(tm)
        base = np.array([K.MOUNT.x, K.MOUNT.y]) * 1000

        def inward(p_mm, r_in):
            v = p_mm[:2] - base
            n = float(np.linalg.norm(v))
            return p_mm[:2] if n <= r_in else base + v / n * r_in

        if wafer and tool == "fork":
            ha, hb = self._fork_heading_deg(Ra), self._fork_heading_deg(Rb)
            for zt in self.TRANSIT_Z_DECK:
                for r_in in (None, 230.0, 180.0, 280.0):
                    for turn in (1, -1):
                        try:
                            a_mm, b_mm = pa * 1000, pb * 1000
                            za, zb = max(zt, a_mm[2]), max(zt, b_mm[2])
                            a_up = np.array([a_mm[0], a_mm[1], za])
                            b_up = np.array([b_mm[0], b_mm[1], zb])
                            path = P._line(a_mm, a_up, Ra, tm, q_from)[1:]
                            qa = path[-1] if path else q_from
                            a_in = np.array([*inward(a_mm, r_in), za]) if r_in is not None else a_up
                            b_in = np.array([*inward(b_mm, r_in), zb]) if r_in is not None else b_up
                            if r_in is not None:
                                seg = P._line(a_up, a_in, Ra, tm, qa)
                                path += seg[1:]
                                qa = seg[-1]
                            arc = self._level_arc(a_in, b_in, ha, hb, tm, qa, base, turn)
                            path += arc
                            if r_in is not None:
                                path += P._line(b_in, b_up, Rb, tm, arc[-1])[1:]
                            path += P._line(b_up, b_mm, Rb, tm, path[-1])[1:]
                        except P.PoseError:
                            continue
                        path[-1] = list(q_to)
                        yield path

        for zt in self.TRANSIT_Z_DECK:
            for r_in in (None, 230.0, 180.0, 280.0):
                try:
                    a_mm, b_mm = pa * 1000, pb * 1000
                    za, zb = max(zt, a_mm[2]), max(zt, b_mm[2])
                    a_up = np.array([a_mm[0], a_mm[1], za])
                    b_up = np.array([b_mm[0], b_mm[1], zb])
                    path = P._line(a_mm, a_up, Ra, tm, q_from)[1:]
                    qa = path[-1] if path else q_from
                    if r_in is not None:
                        a_in = np.array([*inward(a_mm, r_in), za])
                        seg = P._line(a_up, a_in, Ra, tm, qa)
                        path += seg[1:]
                        qa = seg[-1]
                        b_in = np.array([*inward(b_mm, r_in), zb])
                        q_bin = K.deg(K.ik(b_in / 1000, Rb, tm, K.rad(q_to))[0])
                        out = P._line(b_in, b_up, Rb, tm, q_bin)
                    else:
                        out = [K.deg(K.ik(b_up / 1000, Rb, tm, K.rad(q_to))[0])]
                    down = P._line(b_up, b_mm, Rb, tm, out[-1])
                except P.PoseError:
                    continue
                yield path + out + down[1:]
                yield path + [K.hub(wafer)] + out + down[1:]

    def plan_transit(self, q_from: list[float], q_to: list[float], tool: str | None, wafer: bool,
                     locs: dict | None = None, own: tuple = (), lids: dict | None = None,
                     from_station: str | None = None, to_station: str | None = None
                     ) -> tuple[list[list[float]], CheckResult]:
        """A free-space transit, validated on the twin (SW-ORC-R27): the direct joint move if it passes, else two
        planned legs through the park pose (the cell's home position between stations), each leg found by the
        lift / retract / swing candidates or by RRT-Connect, stored, and re-checked whole."""
        self.twin._tilt_plan += 1   # planner tilt margin on every check of this plan (MCORE-266, SW-ORC Q15)
        try:
            out = self._plan_transit(q_from, q_to, tool, wafer, locs, own, lids, from_station, to_station)
            _log_motion(self, f"transit {from_station or '?'} to {to_station or '?'}", out[1])
            return out
        finally:
            self.twin._tilt_plan -= 1

    def _plan_transit(self, q_from, q_to, tool, wafer, locs=None, own=(), lids=None, from_station=None,
                      to_station=None):
        locs = dict(locs) if locs is not None else {n: t.location for n, t in self.model.tools.items()}
        key = ("transit", tuple(round(v, 1) for v in q_from), tuple(round(v, 1) for v in q_to), tool, wafer,
               tuple(sorted(locs.items())), tuple(self.twin.exclusions), tuple(own), tuple(sorted((lids or {}).items())))
        if key in self._motion_cache:
            return self._motion_cache[key]
        self._set_scene(locs, lids)
        hub = K.hub(wafer)
        oa, ob = _leg_outer(q_from), _leg_outer(q_to)
        if (oa is not None or ob is not None) and not np.allclose(q_from, q_to, atol=0.05):
            # fixed straight legs (PM decisions 2026-12-15): the arm reaches park only along its leg (the cradle's
            # final leg); the transit itself is planned between the outer ends
            a, b = (oa if oa is not None else q_from), (ob if ob is not None else q_to)
            mid = self.plan_transit(a, b, tool, wafer, locs, own, lids, from_station, to_station)[0] \
                if not np.allclose(a, b, atol=0.05) else []
            path = ([oa] if oa is not None else []) + mid + ([list(q_to)] if ob is not None else [])
            whole = self.twin.check_path([q_from] + path, tool=tool, wafer=wafer, own_station=own + ("RCK",))
            self._set_scene(locs, lids)
            self._motion_cache[key] = (path, whole)
            return path, whole
        if np.allclose(q_from, q_to, atol=0.05):
            direct = self.twin.check_path([q_from, q_to], tool=tool, wafer=wafer, own_station=own)
        else:
            from .twin.validator import sample_path
            samples = sample_path([q_from, q_to], tool)
            direct = None
            if len(samples) >= 8:
                # Exact early-rejection probe: if the midpoint or quarter-points fail the full check_path
                # rules, the direct path cannot pass (and its CheckResult is discarded when not ok).
                for idx in (len(samples) // 2, len(samples) // 4, (3 * len(samples)) // 4):
                    probe = self.twin.check_path([samples[idx]], tool=tool, wafer=wafer, own_station=own)
                    if not probe.ok:
                        direct = probe
                        break
            if direct is None:
                direct = self.twin.check_path([q_from, q_to], tool=tool, wafer=wafer, own_station=own)
        if direct.ok or np.allclose(q_from, q_to, atol=0.05):
            best = ([q_to], direct)
        else:
            legs = []
            fs = from_station or (own[0] if own else "RCK")
            ts = to_station or (own[-1] if own else "RCK")
            for a, b, st in ((q_from, hub, fs), (hub, q_to, ts)):
                if np.allclose(a, b, atol=0.05):
                    continue
                leg = self._plan_leg(a, b, tool, wafer, locs, tuple(sorted({st, "RCK"})), lids)
                if not leg[1].ok and wafer and tool == "fork":
                    leg = self._plan_leg_via(a, b, tool, wafer, locs, tuple(sorted({st, "RCK"})), lids) or leg
                legs.append(leg)
            path = [q for leg in legs for q in leg[0]]
            whole = self.twin.check_path([q_from] + path, tool=tool, wafer=wafer, own_station=own + ("RCK",))
            best = (path, whole) if whole.ok or not direct.ok else ([q_to], direct)
        self._motion_cache[key] = best
        return best

    def _set_scene(self, locs: dict, lids: dict | None) -> None:
        self.twin.sync_tools(locs)
        for st, k in LIDS.items():
            self.twin.set_articulation(k, (lids or {}).get(st, 0.0))
        self.twin.set_articulation("WET-EXH.shutter", (lids or {}).get("WET-EXH.shutter", 0.0))

    VIA_MAX_DEG = 45.0   # a taught place entry within this joint distance of a leg end may serve as its via pose

    def _plan_leg_via(self, q_from, q_to, tool, wafer, locs, own, lids):
        """A wafer leg to or from the hub that cannot be planned directly, through the nearest taught hand-off place
        entry pose (paddle level, checked with the hand-off): end -> place entry -> other end, each part planned and
        stored as a leg (MCORE-266 Step 0b: the WIO-CAS pick exit reaches the level wafer hub only this way). None if
        no via pose within VIA_MAX_DEG of the station end gives a path."""
        hub = np.asarray(K.hub(True), float)
        end = np.asarray(q_to if np.allclose(q_from, hub, atol=0.05) else q_from, float)
        vias = []
        for st in P.handoffs():
            try:
                v = P.wafer_path(st, "place").segments[0].q[0]
            except Exception:  # noqa: BLE001, S112 - a station without that hand-off
                continue
            dv = float(np.max(np.abs(np.asarray(v, float) - end)))
            if 0.05 < dv <= self.VIA_MAX_DEG:
                vias.append((dv, list(v)))
        for _dv, v in sorted(vias):
            first = self._plan_leg(q_from, v, tool, wafer, locs, own, lids)
            if not first[1].ok:
                continue
            second = self._plan_leg(v, q_to, tool, wafer, locs, own, lids)
            if not second[1].ok:
                continue
            path = first[0] + second[0]
            r = self.twin.check_path([q_from] + path, tool=tool, wafer=wafer, own_station=own)
            if r.ok:
                log.info("leg %s -> %s via place entry %s: found", [round(x) for x in q_from], [round(x) for x in q_to],
                         [round(x) for x in v])
                # stored as the direct leg too: the next plan finds it before RRT, which fails on this leg after
                # 5 seeds (~17 min native, e2e-smoke / TV-1 hub -> WIO place entry, MCORE-266); re-checked on use
                self.transit_store.setdefault(self._leg_ctx(tool, wafer, locs, own, lids), []).append(
                    ([round(x, 3) for x in q_from], [round(x, 3) for x in q_to], path))
                self.transit_store_dirty = True
                return path, r
        return None

    def _leg_ctx(self, tool, wafer, locs, own, lids) -> str:
        """The transit store key of a leg: tool, wafer, tool locations, exclusions, own stations and lid states."""
        return json.dumps([tool, wafer, sorted(locs.items()), sorted(self.twin.exclusions), sorted(own),
                           sorted((lids or {}).items())])

    def _plan_leg(self, q_from, q_to, tool, wafer, locs, own, lids):
        rank = {"ok": 0, "amber": 1, "red": 2}
        ctx = self._leg_ctx(tool, wafer, locs, own, lids)
        best = None
        for qa, qb, path in self.transit_store.get(ctx, []):  # planned earlier or offline; re-checked here
            if max(abs(a - b) for a, b in zip(qa + qb, list(q_from) + list(q_to))) <= 0.5:
                r = self.twin.check_path([q_from] + path, tool=tool, wafer=wafer, own_station=own)
                if r.ok:
                    return path, r
            if max(abs(a - b) for a, b in zip(qb + qa, list(q_from) + list(q_to))) <= 0.5:
                back = ([qa] + path[:-1])[::-1]  # the same joint path driven the other way, ending at q_to
                back[-1] = list(q_to)
                r = self.twin.check_path([q_from] + back, tool=tool, wafer=wafer, own_station=own)
                if r.ok:
                    return back, r
        for path in self._transit_candidates(q_from, q_to, tool, wafer):
            r = self.twin.check_path([q_from] + path, tool=tool, wafer=wafer, own_station=own)
            if best is None or rank[r.status] < rank[best[1].status]:
                best = (path, r)
            if r.ok:
                break
        if not best[1].ok:
            from .twin.planner import rrt_connect
            seed = int(hashlib.sha256((ctx + str([round(v) for v in list(q_from) + list(q_to)])).encode())
                       .hexdigest()[:6], 16)
            t0 = __import__("time").time()
            path = None
            # wafer legs keep the paddle within the tilt bound (MCORE-266): a narrower space, twice the iterations
            iters = 16000 if wafer and tool == "fork" else 8000
            for k in range(5):  # RRT is randomised: up to five seeds before the leg is declared unplannable
                path = rrt_connect(self.twin, q_from, q_to, tool, wafer, own, iters=iters, step=10.0, seed=seed + 7 * k)
                if path is not None:
                    break
            log.info("leg %s -> %s tool=%s wafer=%s own=%s: %s in %.1f s", [round(v) for v in q_from],
                     [round(v) for v in q_to], tool, wafer, own, "found" if path else "NOT FOUND",
                     __import__("time").time() - t0)
            if path is not None:
                r = self.twin.check_path(path, tool=tool, wafer=wafer, own_station=own)
                if r.ok:
                    best = (path[1:], r)
        if best[1].ok:
            self.transit_store.setdefault(ctx, []).append(
                ([round(v, 3) for v in q_from], [round(v, 3) for v in q_to], best[0]))
            self.transit_store_dirty = True
        return best

    def validate_taught(self) -> list[str]:
        """Park (every tool state on the flange) and every stored transit leg's waypoints against the arm
        self-collision check (SW-ORC-R37). Cached per process for the same exclusions and transit store."""
        key = (tuple(self.twin.self_exclusions), TRANSITS.stat().st_mtime if TRANSITS.exists() else 0.0)
        if key in _TAUGHT_OK:
            return _TAUGHT_OK[key]
        sc = self.twin.selfcheck
        fails = []
        for tool, wafer in (("fork", False), ("fork", True), (None, False), ("docking", False)):
            bad = [p for p in sc.check(list(K.PARK_DEG), tool, wafer) if p.status != "ok"]
            fails += [f"park tool={tool} wafer={wafer}: {p.a}-{p.b_part} {p.distance_mm} mm {p.status}" for p in bad]
        for ctx, legs in self.transit_store.items():
            tool, wafer = json.loads(ctx)[0], json.loads(ctx)[1]
            for qa, qb, path in legs:
                for q in [qa, *path, qb]:
                    if not sc.ok(q, tool, wafer):
                        fails.append(f"stored transit tool={tool} wafer={wafer} at {[round(v, 1) for v in q]}")
                        break
        _TAUGHT_OK[key] = fails
        return fails

    def load_transits(self) -> None:
        if TRANSITS.exists():
            d = json.loads(TRANSITS.read_text())
            from .twin.validator import plan_rules_hash
            # valid only for the same geometry AND the same plan rules (tilt and clearance margins, MCORE-266)
            if d.get("geometry") == geometry_hash() and d.get("format") == 2 and \
                    d.get("plan_rules") == plan_rules_hash():
                for ctx, legs in d["legs"].items():
                    self.transit_store.setdefault(ctx, []).extend(legs)

    def save_transits(self) -> None:
        from .twin.validator import plan_rules_hash
        TRANSITS.write_text(json.dumps({"format": 2, "geometry": geometry_hash(), "plan_rules": plan_rules_hash(),
                                        "legs": self.transit_store}, sort_keys=True))
        self.transit_store_dirty = False

    async def execute_plan(self, plan: P.PathPlan, on_segment=None, lids: dict | None = None) -> None:
        """Move along a validated plan: a free (PTP) move to the first point, then each Cartesian segment at its
        speed class. `on_segment(i, seg)` runs before segment i (vacuum switching at the seat)."""
        for i, seg in enumerate(plan.segments):
            if on_segment:
                await on_segment(i, seg)
            if i == 0 and not seg.cartesian:  # free-space transit from wherever the arm is: validated first
                tool = self.flange_tool_name()
                own = tuple(sorted({P.twin_station(plan.station), self.last_station}))
                via, chk = self.plan_transit(self.arm.state().q_deg, seg.q[0], tool,
                                             self.model.wafer_at("PADDLE") is not None, own=own, lids=lids,
                                             from_station=self.last_station,
                                             to_station=P.twin_station(plan.station))
                if not chk.ok:
                    from .actions import StepError
                    raise StepError("ORC_MOTION", f"transit to {plan.name}: twin check {chk.status}",
                                    motion=chk.as_dict())
                await self.move_transit(via, check=chk, wafer=self.model.wafer_at("PADDLE") is not None,
                                        own=own, path_name=f"transit to {plan.name}")
                continue
            await self._shielded_move(seg.q, seg.speed, wafer=seg.wafer, own=(P.twin_station(plan.station),),
                                      contact_ok="tool" if plan.tool == "none" else "seat",
                                      existing_check=self.validate_plan(plan, lids=lids),
                                      path_name=f"{plan.name}:{seg.label}")
        self.last_station = P.twin_station(plan.station)

    # ------------------------------------------------------------------ state snapshot (live stream)
    def snapshot(self) -> dict:
        st = self.arm.state()
        a = self.sims.get("mcb-a")
        b = self.sims.get("mcb-b")
        return {
            "t": round(self.clock.now(), 3),
            "packml": {"state": self.packml.state.value, "mode": self.packml.mode.value},
            "arm": {"joints_deg": st.q_deg, "tcp_mm": st.tcp_mm, "tool": st.tool, "parked": st.parked,
                    "moving": st.moving, "speed_class": st.speed_class, "fault": st.fault},
            "stages": {"fine_mm": dict(a.pos) if a else None, "coarse_mm": dict(b.pos) if b else None},
            "stations": dict(self.station_state),
            "wafers": {w.id: w.location for w in self.model.wafers.values()},
            "tools": {n: t.location for n, t in self.model.tools.items()},
            "alarms": [x.code for x in self.alarms if x.active],
            "shield": self.get_shield().telemetry(active_timing=self.arm.timing),
        }

    async def refresh_station_state(self) -> None:
        """Read lids, shutter, spindles, heater (one poll) into station_state, for the twin and the stream."""
        try:
            s = self.station_state
            for st, path in (("CTS-SPN", "spin/0/lid"), ("WET-BNC", "wet/0/lid"), ("CUR-HOT", "heater/1/lid")):
                v = await self.iob.get(path)
                s[f"{st}.lid_state"] = v
                s[f"{st}.lid"] = 1.0 if v == "open" else 0.0
            sh = await self.iob.get("wet/shutter")
            s["WET-EXH.shutter_state"] = sh
            s["WET-EXH.shutter"] = 1.0 if sh == "open" else 0.0
            h = await self.iob.get("heater/1/state")
            s["CUR-HOT.temp_c"] = h.get("temp_c")
            s["CUR-HOT.setpoint_c"] = h.get("setpoint_c")
            for i, st in ((0, "CTS-SPN"), (1, "WET-BNC")):
                s[f"{st}.rpm"] = (await self.iob.get(f"spin/{i}/state")).get("rpm")
        except DeviceError as e:
            self.alarm("ORC_READBACK", str(e), "station poll")

    async def wait_station(self, station: str) -> None:
        """Wait for a station process by polling on the clock (never block on it: virtual time must advance)."""
        t = self.station_tasks.get(station)
        if t is None:
            return
        while not t.done():
            await self.clock.sleep(0.5)
        self.station_tasks.pop(station, None)
        t.result()  # re-raise a station failure in the engine

    def start_process(self, station: str, coro, name: str = "") -> None:
        w = self.model.wafer_at(station)
        rec = {"station": station, "name": name or station, "wafer": w.id if w else None, "t0": self.clock.now()}

        async def wrapped():
            async with self.clock.actor():
                out = await coro
                rec["t1"] = self.clock.now()
                self.process_log.append(rec)
                self.event("process", rec)
                return out
        self.station_tasks[station] = asyncio.get_running_loop().create_task(wrapped())


def _log_motion(cell, path: str, chk) -> None:
    """Keep the read-out of a twin check made during a run step (`Cell.motion_log`, MCORE-261); a no-op otherwise."""
    log = getattr(cell, "motion_log", None)
    if log is None:
        return
    from .performance import motion_perf
    log.append({"path": path, "status": chk.status, "joint_margin_deg": round(chk.joint_margin_deg, 1),
                **motion_perf(chk, cell.twin.tilt_bound_deg())})


TOOL_CHANGE_KINDS = ("couple", "release")


def tool_change_phases(plan: P.PathPlan, tool: str | None, locs: dict) -> list[tuple[str | None, dict]]:
    """(flange tool, tool locations) for each segment of `plan`.

    A rack or dock tool path (`poses.tool_path`, named "couple <where>" / "release <where>") changes the tool on the
    flange at its "dock" segment: the segments up to and including it run in the starting state, the "lift" segments
    after it in the state after the change. Couple: the tool that sits at <where> is carried on the lift (its racked
    copy is gone). Release: the flange is empty on the lift and the released tool stands at <where>. Before MCORE-266
    the whole plan was checked in its starting state, so a tool carried out of (or left in) the rack was never seen.
    A plan without a dock segment followed by more segments (an ordinary plan, or one half of a tool path as the
    engine runs it) gets the starting state for every segment. Raises ValueError for a couple at an empty place or a
    release with nothing on the flange."""
    start = (tool, locs)
    kind, _, where = plan.name.partition(" ")
    where = where.split(" ")[0]
    idx = next((i for i, s in enumerate(plan.segments) if s.label.startswith("dock")), None)
    if kind not in TOOL_CHANGE_KINDS or idx is None or idx == len(plan.segments) - 1:
        return [start] * len(plan.segments)
    at = "DOCK" if where == "PRS-DCK" else where
    after = dict(locs)
    if kind == "couple":
        held = [n for n, loc in locs.items() if loc == "FLANGE"]
        if held:
            raise ValueError(f"couple at {where} with {held[0]} already on the flange")
        carried = next((n for n, loc in locs.items() if loc == at), None)
        if carried is None:
            raise ValueError(f"couple at {where}: no tool there")
        after[carried] = "FLANGE"
        end = (carried, after)
    else:
        released = tool or next((n for n, loc in locs.items() if loc == "FLANGE"), None)
        if released is None:
            raise ValueError(f"release at {where} with nothing on the flange")
        if any(loc == at for n, loc in locs.items() if n != released):
            raise ValueError(f"release at {where}: the place is occupied")
        after[released] = at
        end = (None, after)
    return [start] * (idx + 1) + [end] * (len(plan.segments) - idx - 1)


def _leg_outer(q) -> list[float] | None:
    """The outer end of the fixed leg whose inner end is q (park), else None."""
    from .twin.exclusions import fixed_legs
    for inner, outer in fixed_legs():
        if np.allclose(q, inner, atol=0.05):
            return list(outer)
    return None


def park_deg() -> list[float]:
    return list(K.PARK_DEG)
