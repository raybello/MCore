"""The action catalogue: every step a recipe, a JSON sequence, a script or a node graph can contain (SW-ORC-R02, R03,
R08-R24, R29, R36). Each action has

* a JSON Schema for its arguments (published through the API, SW-ORC-R35);
* `plan(ctx, args)`: pure, no device I/O. It checks the step against the (shadow) cell model, lists the interlocks
  it will check, returns its arm paths (validated on the twin by the engine and by the dry run) and a duration
  estimate, and applies its effect to the shadow model so the next step is planned in the right state;
* `run(cell, args)`: executes it on the devices (real or simulated, same code).

Names follow the teach-pendant / PackML vocabulary of design.md §2 (PTP vs linear motion, speed class, park, tool
couple / release, station procedures).
"""
from __future__ import annotations

import copy
import math
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import yaml

from . import kinematics as K
from . import poses as P
from .devices.base import DeviceError
from .interlocks import Refusal, run_checks
from .model import DOCKING_TOOLS, TOOL_BY_NAME, CellModel, ModelError, WaferState, classify_id
from .packml import Mode

ALL_MODES = {Mode.PRODUCTION, Mode.MANUAL, Mode.MAINTENANCE}
SEATS = ("WIO-CAS", "WIO-PAL", "CTS-SPN", "CUR-HOT", "WET-BNC", "PRS-CHK")
SPEED = {"free": 250.0, "opening": 100.0, "slow_zone": 100.0, "corridor": 20.0, "final": 5.0, "dock": 2.0}
WET_HANDOFF_MAX_S = 20.0     # SW-ORC-R11 (WET-EXH-R16)
SEAT_SHIFT_PER_MM = -0.6105  # WIO-CAS cas_calcs F: +0.306 mm at 99.5, −0.305 mm at 100.5 (linear)
# Process calibration (config/process_cal.yaml; PRC-RCP Q12, Q15, MCORE-276): dispense rates that turn a recipe volume
# into a valve pulse, and the hotplate offsets (PRC-RCP-R07 model values until DOE D8 measures them).
PROCESS_CAL = yaml.safe_load((Path(__file__).resolve().parent / "config" / "process_cal.yaml").read_text())
SOFTBAKE_OFFSET_C = float(PROCESS_CAL["hotplate_offset_k"]["soft_bake"])
CURE_OFFSET_C = float(PROCESS_CAL["hotplate_offset_k"]["cure"])
PLATE_SETPOINT_MAX_C = float(PROCESS_CAL["plate_setpoint_max_c"])   # PRC-RCP-R11
SCRIBE_FORCE_MN = 3.6   # PRC-RCP Q7: R 2 um tip, 1.25 x the clear force at 0.4 GPa (PRC-RCP calcs C); D3 confirms


def pulse_ms(line: str, ml: float) -> int:
    """Valve pulse for a dispense volume at the calibrated rate of that line (config/process_cal.yaml)."""
    return round(1000.0 * float(ml) / float(PROCESS_CAL["dispense_ml_per_s"][line]))


def solvent_ml_max(line: str) -> float:
    """Largest solvent volume one FW-IO pulse may dispense (solvent pulse <= 3500 ms, FW-IO, WET-BNC-R14)."""
    return float(PROCESS_CAL["solvent_pulse_max_ms"]) * float(PROCESS_CAL["dispense_ml_per_s"][line]) / 1000.0


class StepError(Exception):
    def __init__(self, code: str, message: str, refusals: list[Refusal] | None = None, motion: dict | None = None):
        super().__init__(f"{code}: {message}")
        self.code, self.message = code, message
        self.refusals = refusals or []
        self.motion = motion


@dataclass
class Motion:
    plan: P.PathPlan
    lids: dict[str, float] = field(default_factory=dict)
    tool: str | None = "auto"
    locs: dict | None = None  # tool locations when this motion runs (a step may change tools between motions)


@dataclass
class StepPlan:
    checks: list[str] = field(default_factory=list)
    motions: list[Motion] = field(default_factory=list)
    est_s: float = 0.0
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class PlanCtx:
    cell: Any
    model: CellModel
    mode: Mode = Mode.PRODUCTION
    lot_d_mm: float = 100.0


@dataclass
class Action:
    name: str
    summary: str
    schema: dict
    plan: Callable[[PlanCtx, dict], StepPlan]
    run: Callable[[Any, dict], Awaitable[dict]]
    modes: set = field(default_factory=lambda: set(ALL_MODES))
    category: str = "station"


ACTIONS: dict[str, Action] = {}


def action(name: str, summary: str, props: dict, required: list[str] | None = None, modes=None,
           category: str = "station"):
    schema = {"type": "object", "properties": props, "required": required or [], "additionalProperties": False}

    def deco(cls):
        ACTIONS[name] = Action(name, summary, schema, cls.plan, cls.run, set(modes or ALL_MODES), category)
        return cls
    return deco


def path_time(plan: P.PathPlan) -> float:
    t = 0.0
    from . import timing as T
    from .devices.arm import LEAD_IN_S, SLOW_ZONE_CLASSES
    for seg in plan.segments:
        if seg.speed == "lead-in":   # the slow-zone lead-in rest
            t += LEAD_IN_S
            continue
        tm = K.tool_model(plan.tool if plan.tool == "fork" else "none")
        if len(seg.q) >= 2:
            pts = [K.rad(q) for q in seg.q]
            t += sum(T.classic_durations(pts, SPEED[seg.speed], tm, slow_zone=seg.speed in SLOW_ZONE_CLASSES))
        if not seg.cartesian:
            t += 2.0  # PTP move from the previous point (joint-speed bound, ARM-INT §7 simulator)
    return t


def seat_shift(d_mm: float) -> float:
    """Pick-pose shift along the paddle heading for the lot diameter (SW-ORC-R15, WIO-CAS cas_calcs F)."""
    return round(SEAT_SHIFT_PER_MM * (d_mm - 100.0), 4)


def _loc(station: str, slot: int | None) -> str:
    return f"WIO-CAS:{slot}" if station == "WIO-CAS" else station


# ---------------------------------------------------------------------------------------------- wafer transfer
STATION_ENUM = {"type": "string", "enum": list(SEATS)}
SLOT = {"type": "integer", "minimum": 1, "maximum": 5}
PICK_CHECKS = {"WIO-CAS": ["carrier_ok", "cur_lid_closed"], "WIO-PAL": ["cur_lid_closed"], "CTS-SPN": ["cts_ready"],
               "CUR-HOT": ["air_ok", "cur_lid_open"], "WET-BNC": ["wet_ready"], "PRS-CHK": ["dock_empty"]}
LID_OPEN = {"CTS-SPN": {"CTS-SPN": 1.0}, "CUR-HOT": {"CUR-HOT": 1.0},
            "WET-BNC": {"WET-BNC": 1.0, "WET-EXH.shutter": 1.0}}


def _plan_handoff(ctx: PlanCtx, kind: str, station: str, slot: int | None, sp: StepPlan) -> None:
    shift = seat_shift(ctx.lot_d_mm) if (station == "WIO-CAS" and kind == "pick") else 0.0
    plan = P.wafer_path(station, kind, slot, shift)
    if not plan.ok:
        sp.errors.append(f"no path for {kind} at {station}: {plan.error}")
        return
    sp.motions.append(Motion(plan, LID_OPEN.get(station, {}), "fork"))
    sp.checks += ["safety_ok", "readback_ok"] + PICK_CHECKS[station]
    if station == "CUR-HOT" and kind == "pick" and ctx.model.wafer_at("CUR-HOT") and \
            "cure" in ctx.model.wafer_at("CUR-HOT").steps_done:
        sp.checks.append("cur_pick_cool")
    if kind == "pick":
        sp.checks.append("paddle_vacuum")
    sp.est_s += path_time(plan) + (4.0 if station in LID_OPEN else 0.0)


@action("transfer", "Move a wafer from one seat to another with the fork (pick, then place; ICD-03 §3.4 paths)",
        {"from": STATION_ENUM, "to": STATION_ENUM, "slot": SLOT, "to_slot": SLOT}, ["from", "to"], category="arm")
class Transfer:
    @staticmethod
    def plan(ctx: PlanCtx, a: dict) -> StepPlan:
        sp = StepPlan()
        m = ctx.model
        src, dst = a["from"], a["to"]
        w = m.wafer_at(_loc(src, a.get("slot")))
        ft = m.flange_tool()
        if ft is None or ft.name != "fork":
            sp.errors.append("the wafer fork must be on the flange (couple_tool fork first)")
        if w is None:
            sp.errors.append(f"no wafer at {_loc(src, a.get('slot'))}")
            return sp
        if src == "WIO-CAS" and dst != "WIO-PAL" and w.state is WaferState.LOADED:
            sp.errors.append("first pick from the carrier goes to WIO-PAL (SW-ORC-R13)")
        dloc = _loc(dst, a.get("to_slot") or (w.slot if dst == "WIO-CAS" else None))
        if m.wafer_at(dloc) is not None:
            sp.errors.append(f"{dloc} is occupied by {m.wafer_at(dloc).id}")
        if dst == "PRS-CHK" and m.dock_tool() is not None:
            sp.errors.append("PRS hand-off only with the dock EMPTY (ICD-02 §2.9 rule 5)")
        _plan_handoff(ctx, "pick", src, a.get("slot"), sp)
        _plan_handoff(ctx, "place", dst, a.get("to_slot") or (w.slot if dst == "WIO-CAS" else None), sp)
        if not sp.errors:
            try:
                m.move_wafer(w.id, "PADDLE")
                m.move_wafer(w.id, dloc)
                if dst == "WIO-CAS":
                    w.state = WaferState.DONE if a.get("final", False) or w.steps_done else w.state
            except ModelError as e:
                sp.errors.append(str(e))
        return sp

    @staticmethod
    async def run(cell, a: dict) -> dict:
        src, dst = a["from"], a["to"]
        w = cell.model.wafer_at(_loc(src, a.get("slot")))
        if w is None:
            raise StepError("ORC_MODEL", f"no wafer at {src}")
        to_slot = a.get("to_slot") or (w.slot if dst == "WIO-CAS" else None)
        r1 = await handoff(cell, "pick", src, a.get("slot"), w.id)
        if r1.get("empty"):
            return r1
        r2 = await handoff(cell, "place", dst, to_slot, w.id)
        return {"wafer": w.id, "pick": r1, "place": r2}


async def _prep_station(cell, station: str, kind: str) -> dict:
    """Open what the hand-off needs. WET: FFU high → shutter open → wait for shutter_open (SW-ORC-R11)."""
    iob = cell.iob
    info: dict = {}
    if station == "CTS-SPN":
        await cell.wait_station("CTS-SPN")
        await iob.run_deferred("spin/0/lid", action="open")
    elif station == "CUR-HOT":
        await cell.wait_station("CUR-HOT")
        await iob.run_deferred("heater/1/lid", action="open")
    elif station == "WET-BNC":
        await cell.wait_station("WET-BNC")
        await iob.run_deferred("wet/0/lid", action="open")  # FFU and shutter: _wet_handoff, at the staging pose
    elif station in ("WIO-CAS", "WIO-PAL"):
        await cell.wait_station("WIO-PAL")
        if (await iob.get("heater/1/lid")) != "closed" and not cell.station_tasks.get("CUR-HOT"):
            await iob.run_deferred("heater/1/lid", action="close")
    elif station == "PRS-CHK":
        await cell.mcb_b.move(X=0.0, Y=0.0, feed=10.0)  # coarse stage at mid-travel = load position (ICD-03)
    await cell.refresh_station_state()
    return info


async def _close_station(cell, station: str, info: dict) -> None:
    iob = cell.iob
    if station == "WET-BNC":
        pass  # the shutter closes inside _wet_handoff, at the exit staging pose
    elif station == "CUR-HOT":
        await iob.run_deferred("heater/1/lid", action="close")
    await cell.refresh_station_state()


WET_WINDOW_TARGET_S = 12.0  # PM review round 1 (Q11): shutter window target, 8 s margin to the FW-IO 20 s auto-close
WET_WINDOW_GUARD_S = 15.0   # never leave the arm in the band past this: retract first


class BandTimeout(Exception):
    pass


def _split_at_band(cell, path: list[list[float]], tool, wafer, first_clear_after: bool):
    """Densify a joint path (TCP <= 4 mm, <= 1 deg) and split it at the shutter band.
    first_clear_after=False (approach): index of the last sample before the first one inside the band.
    first_clear_after=True (exit): index of the first sample after which every sample is clear."""
    from .twin.validator import sample_path
    s = sample_path(path, tool)
    inside = [cell.twin.in_band(q, tool, wafer) for q in s]
    if not first_clear_after:
        i = next((k for k, v in enumerate(inside) if v), len(s))
        return s, max(0, i - 1)
    j = max((k for k, v in enumerate(inside) if v), default=-1) + 1
    return s, min(j, len(s) - 1)


async def _wet_handoff(cell, mot, on_seg, info: dict) -> None:
    """WET hand-off with the shutter open only while it must be (PM review round 1, Q11, F5, F7):
    transit to a staging pose where arm, fork and wafer are >= 10 mm outside the shutter band (shutter closed),
    FFU high, shutter open (read-back), wet_ready, straight entry / hand-off / exit at the designed speeds, back along
    the transit toward park until clear of the band again, shutter close (read-back), FFU normal, then park.
    The window (open command -> closed read-back) is timed; if the remaining in-band work would take the arm past
    15 s the engine retracts out of the band first and refuses the step."""
    from .engine import refuse_if
    iob, arm, tool = cell.iob, cell.arm, "fork"
    plan = mot.plan
    wafer_on = cell.model.wafer_at("PADDLE") is not None
    entry_q = plan.segments[0].q[0]
    via, chk = cell.plan_transit(arm.state().q_deg, entry_q, tool, wafer_on,
                                 own=tuple(sorted({cell.last_station, "WET-BNC"})), lids=mot.lids,
                                 from_station=cell.last_station, to_station="WET-BNC")
    if not chk.ok:
        raise StepError("ORC_MOTION", "transit to the WET entry: twin check " + chk.status, motion=chk.as_dict())
    samples, k = _split_at_band(cell, [arm.state().q_deg] + via, tool, wafer_on, first_clear_after=False)
    closed = dict(mot.lids, **{"WET-EXH.shutter": 0.0})
    cell._set_scene({n: t.location for n, t in cell.model.tools.items()}, closed)
    pre = cell.twin.check_path(samples[: k + 1], tool=tool, wafer=wafer_on,
                               own_station=tuple(sorted({cell.last_station, "WET-BNC", "RCK"})))
    if not pre.ok:
        raise StepError("ORC_MOTION", "approach to the WET staging pose with the shutter closed: " + pre.status,
                        motion=pre.as_dict())
    if k > 0:
        await cell.move_transit(
            samples[1: k + 1],
            check=pre,
            wafer=wafer_on,
            own=tuple(sorted({cell.last_station, "WET-BNC", "RCK"})),
            path_name="WET staging approach",
        )
    info["staging_q"] = arm.state().q_deg
    lead = [s_ for s_ in plan.segments if s_.speed == "lead-in"]
    if lead:   # the slow-zone lead-in at the staging pose, before the shutter opens: the window does not grow
        await cell._shielded_move(
            [arm.state().q_deg],
            "lead-in",
            wafer=wafer_on,
            own=("WET-BNC", "RCK"),
            existing_check=pre,
            path_name=f"WET {plan.name} (lead-in)",
        )
    # the exit, planned before the shutter opens, so the time left in the band is known at every step
    end_q = plan.segments[-1].q[-1]
    w_end = plan.segments[-1].wafer
    exit_via, ce = cell.plan_transit(end_q, K.park_hold(w_end), tool, w_end, own=("RCK", "WET-BNC"), lids=mot.lids,
                                     from_station="WET-BNC", to_station="RCK")
    if not ce.ok:
        raise StepError("ORC_MOTION", "exit from WET: twin check " + ce.status, motion=ce.as_dict())
    out_s, j = _split_at_band(cell, [end_q] + exit_via, tool, w_end, first_clear_after=True)
    moves: list[tuple[list[list[float]], str, object]] = []  # (path, speed, segment or None), in order
    rest = samples[k:]
    if len(rest) > 1:   # staging -> entry inside the slow zone when it has one (the integral stays on)
        moves.append((rest[1:], "opening" if lead else "free", None))
    moves += [(seg.q, seg.speed, seg) for seg in plan.segments[1:] if seg.speed != "lead-in"]
    if j > 0:
        moves.append((out_s[1: j + 1], "free", None))
    starts = [samples[k]] + [m[0][-1] for m in moves[:-1]]
    dur = [arm.estimate_s(m[0], m[1], q0) for m, q0 in zip(moves, starts)]
    info["band_plan_s"] = round(sum(dur), 2)

    await iob.set("ffu/speed", {"on": True, "high": True})
    t_cmd = cell.clock.now()
    info["t_open"] = t_cmd
    await iob.run_deferred("wet/shutter", action="open")
    refuse_if(await run_checks(cell, ["wet_ready"], {}))
    done: list[tuple[list[list[float]], str]] = []  # executed in-band moves, for a retract

    def retract_s() -> float:
        t, q = 0.0, arm.state().q_deg
        for path, speed in reversed(done):
            back = list(reversed(path[:-1]))
            t += arm.estimate_s(back, speed, q)
            q = back[-1] if back else q
        return t

    async def guard(i: int, extra: float = 0.0) -> None:
        """Continue only if the hand-off still leaves the band within 15 s; else retract now."""
        el = cell.clock.now() - t_cmd
        fwd = extra + sum(dur[i:])
        if el + fwd > WET_WINDOW_GUARD_S:
            raise BandTimeout(f"{el:.1f} s elapsed + {fwd:.1f} s to finish > {WET_WINDOW_GUARD_S:.0f} s "
                              f"(retract {retract_s():.1f} s)")

    plan_chk = cell.validate_plan(plan, lids=mot.lids)
    try:
        await on_seg(0, plan.segments[0])
        for n, (path, speed, seg) in enumerate(moves):
            if seg is not None:
                await on_seg(next(i for i, x in enumerate(plan.segments) if x is seg), seg)
                retry = cell.run_flags.pop("sim_wet_retry_s", 0.0) if seg.speed == "final" else 0.0
                await guard(n, retry)  # e.g. a vacuum retry: only if the hand-off still ends in time
                if retry:
                    await cell.clock.sleep(retry)
            else:
                await guard(n)
            q0 = arm.state().q_deg
            seg_w = seg.wafer if seg is not None else (wafer_on if n == 0 else w_end)
            seg_chk = plan_chk if seg is not None else (chk if n == 0 else ce)
            await cell._shielded_move(
                path,
                speed,
                wafer=seg_w,
                own=("WET-BNC", "RCK"),
                contact_ok="seat",
                existing_check=seg_chk,
                path_name=f"WET {plan.name}",
            )
            done.append(([q0] + list(path), speed))
    except BandTimeout as e:
        for path, speed in reversed(done):  # retract along the executed path, back to the staging pose
            await arm.move_path(list(reversed(path[:-1])), speed)
        await _shutter_close(cell, info, t_cmd)
        cell.alarm("ORC_WET_WINDOW", f"WET hand-off would keep the arm in the shutter band past "
                   f"{WET_WINDOW_GUARD_S:.0f} s ({e}); retracted, shutter closed", "SW-ORC-R11")
        raise StepError("ORC_WET_WINDOW", f"retracted out of the shutter band: {e}") from e
    w = cell.model.wafer_at("PADDLE") is not None
    if cell.twin.in_band(arm.state().q_deg, tool, w):
        raise StepError("ORC_MOTION", "arm still in the shutter band at the exit staging pose")
    await _shutter_close(cell, info, t_cmd)
    rem = out_s[j + 1:]
    if rem:
        await cell.move_transit(
            rem,
            check=ce,
            wafer=w_end,
            own=("RCK", "WET-BNC"),
            path_name="WET exit transit",
        )
    at_hold = max(abs(a - b) for a, b in zip(arm.state().q_deg, K.park_hold(w_end))) < 0.05
    cell.last_station = "RCK" if arm.state().parked or at_hold else "WET-BNC"


async def _shutter_close(cell, info: dict, t_cmd: float) -> None:
    if (await cell.iob.get("wet/shutter")) != "open":  # FW-IO closed it by itself (20 s): must never happen
        info["shutter_autoclosed"] = True
        cell.alarm("ORC_SHUTTER_AUTOCLOSED", "the WET shutter closed by itself during the hand-off (FW-IO 20 s "
                   "auto-close)", "SW-ORC-R11")
    await cell.iob.run_deferred("wet/shutter", action="close")
    if (await cell.iob.get("wet/shutter")) != "closed":
        raise StepError("E_LID", "WET shutter did not read back closed")
    win = cell.clock.now() - t_cmd
    info["shutter_window_s"] = round(win, 2)
    info["shutter_s"] = round(win, 2)
    await cell.iob.set("ffu/speed", {"on": True, "high": False})
    info["window_over_target"] = win > WET_WINDOW_TARGET_S
    cell.event("wet_window", {"window_s": round(win, 2), "target_s": WET_WINDOW_TARGET_S,
                              "over_target": win > WET_WINDOW_TARGET_S, "band_plan_s": info.get("band_plan_s")})
    if win > WET_WINDOW_GUARD_S:
        cell.alarm("ORC_WET_WINDOW", f"WET shutter window {win:.1f} s > {WET_WINDOW_GUARD_S:.0f} s", "SW-ORC-R11")
    if win > WET_HANDOFF_MAX_S:
        cell.alarm("ORC_WET_HANDOFF", f"WET shutter window {win:.1f} s > {WET_HANDOFF_MAX_S} s", "SW-ORC-R11")


async def handoff(cell, kind: str, station: str, slot: int | None, wafer_id: str) -> dict:
    """One ICD-03 hand-off: prepare the station, check interlocks, validate the path on the twin, move, switch the
    paddle vacuum at the seat, and close the station."""
    from .engine import refuse_if

    ctx = PlanCtx(cell, cell.model, cell.packml.mode, cell.run_flags.get("lot_d_mm", 100.0))
    sp = StepPlan()
    _plan_handoff(ctx, kind, station, slot, sp)
    if sp.errors:
        raise StepError("ORC_PATH", "; ".join(sp.errors))
    info = await _prep_station(cell, station, kind)
    checks = [c for c in sp.checks if c not in ("paddle_vacuum", "wet_ready")]  # wet_ready: after the shutter opens
    refuse_if(await run_checks(cell, checks, {}))
    mot = sp.motions[0]
    res = cell.validate_plan(mot.plan, mot.lids, tool="fork")
    if not res.ok:
        raise StepError("ORC_MOTION", f"{mot.plan.name}: twin check {res.status}", motion=res.as_dict())
    out = {"station": station, "kind": kind, "twin": res.status, "joint_margin_deg": round(res.joint_margin_deg, 1)}
    empty = False

    async def on_seg(i, seg):
        nonlocal empty
        prev = mot.plan.segments[i - 1].wafer if i > 0 else seg.wafer
        if kind == "pick" and seg.wafer and not prev:          # at the seat: vacuum on, touch check, lift
            await cell.iob.set("valve/6/on", True)
            cell.sensors.paddle_valve = True
            loc = _loc(station, slot)
            present = not (station == "WIO-CAS" and slot in getattr(cell.sensors, "empty_slots", set()))
            if present:
                cell.model.move_wafer(wafer_id, "PADDLE")
            r = await run_checks(cell, ["paddle_vacuum"], {})
            if r:
                if station == "WIO-CAS":  # touch check: S5 decides present or empty (SW-ORC-R16)
                    empty = True
                    w = cell.model.wafers[wafer_id]
                    w.state = WaferState.EMPTY_SLOT
                    w.location = f"EMPTY:{loc}"
                    await cell.iob.set("valve/6/on", False)
                    cell.sensors.paddle_valve = False
                else:
                    raise StepError("ARM_E06", "no paddle vacuum after pick", r)
        if kind == "place" and prev and not seg.wafer:          # at the seat: vacuum off, wafer stays
            await cell.iob.set("valve/6/on", False)
            cell.sensors.paddle_valve = False
            cell.model.move_wafer(wafer_id, _loc(station, slot))
            cell.event("wafer", {"id": wafer_id, "at": _loc(station, slot)})

    t0 = cell.clock.now()
    if station == "WET-BNC":
        await _wet_handoff(cell, mot, on_seg, info)
    else:
        await cell.execute_plan(mot.plan, on_seg, mot.lids)
    await _close_station(cell, station, info)
    out.update(duration_s=round(cell.clock.now() - t0, 2), empty=empty, **{k: v for k, v in info.items()
                                                                          if k != "t_open"})
    if empty:
        cell.event("wafer", {"id": wafer_id, "empty_slot": slot})
    return out


# ---------------------------------------------------------------------------------------------- tools
TOOL_ENUM = {"type": "string", "enum": ["scribe", "probe", "dispense", "nozzle", "fork", "teach"]}


def _slot_of(m: CellModel, name: str) -> int:
    return next(s for s, n in m.rack_slots.items() if n == name)


def _locs(m: CellModel) -> dict:
    return {n: t.location for n, t in m.tools.items()}


def _tool_moves(ctx: PlanCtx, want_on_flange: str | None, sp: StepPlan) -> None:
    """Plan release of the flange tool to its rack slot and coupling of `want_on_flange` (shadow model)."""
    m = ctx.model
    cur = m.flange_tool()
    if cur and cur.name == want_on_flange:
        return
    if cur:
        if cur.name not in m.rack_slots.values():
            sp.errors.append(f"{cur.name} has no rack slot")
            return
        slot = _slot_of(m, cur.name)
        plan = P.tool_path(f"RCK:{slot}", "release")
        sp.motions.append(Motion(plan, {}, cur.name, _locs(m)))
        sp.est_s += path_time(plan) + 6.0
        m.move_tool(cur.name, f"RCK:{slot}")
    if want_on_flange:
        t = m.tools.get(want_on_flange)
        if t is None:
            sp.errors.append(f"unknown tool {want_on_flange}")
            return
        if t.location == "DOCK":
            sp.errors.append(f"{want_on_flange} is in the dock: undock_tool first")
            return
        plan = P.tool_path(t.location, "couple")
        sp.motions.append(Motion(plan, {}, None, _locs(m)))
        sp.est_s += path_time(plan) + 6.0
        m.move_tool(want_on_flange, "FLANGE")
    sp.checks += ["safety_ok", "readback_ok"]


async def _do_tool_moves(cell, want: str | None) -> list[dict]:
    """Execute release/couple at the rack with the ARM-ATC rules (SW-ORC-R19, R20)."""
    from .engine import refuse_if

    out = []
    m = cell.model
    cur = m.flange_tool()
    if cur and cur.name == want:
        return out
    if cur:
        slot = _slot_of(m, cur.name)
        plan = P.tool_path(f"RCK:{slot}", "release")
        await _validated_move(cell, plan, cur.name, until_label="dock")
        m.move_tool(cur.name, f"RCK:{slot}")
        cell.arm.set_tool(None)
        await cell.sensors.sync_plant()
        await cell.iob.run_deferred("atc/run", action="open", permit=True, slot=slot)  # OPEN only on PRESENT
        await _validated_move(cell, plan, None, from_label="lift")
        out.append({"released": cur.name, "slot": slot})
    if want:
        t = m.tools[want]
        slot = int(t.location.split(":")[1])
        plan = P.tool_path(t.location, "couple")
        await _validated_move(cell, plan, None, until_label="dock")
        await cell.iob.run_deferred("atc/run", action="close")  # LOCK
        m.move_tool(want, "FLANGE")
        cell.arm.set_tool(want)
        await cell.sensors.sync_plant()
        code = classify_id(cell.sensors.atc_id_v())
        if code != TOOL_BY_NAME[want]:
            raise StepError("ARM_E07", f"tool ID {code} at the changer, expected {TOOL_BY_NAME[want]} ({want})")
        if want == "teach" and cell.packml.mode is Mode.PRODUCTION:
            raise StepError("ARM_E07", "teach pin tool (code 6) is refused in Production (SW-ORC-R20)")
        await _validated_move(cell, plan, want, from_label="lift")
        out.append({"coupled": want, "slot": slot, "id_code": code})
    refuse_if(await run_checks(cell, ["safety_ok"], {}))
    return out


async def _validated_move(cell, plan: P.PathPlan, tool: str | None, until_label: str | None = None,
                          from_label: str | None = None, lids: dict | None = None) -> None:
    segs = plan.segments
    if until_label:
        idx = next(i for i, s in enumerate(segs) if s.label.startswith(until_label))
        segs = segs[: idx + 1]
    if from_label:
        idx = next(i for i, s in enumerate(segs) if s.label.startswith(from_label))
        segs = segs[idx:]
    sub = P.PathPlan(plan.name + (f" ..{until_label}" if until_label else "") + (f" {from_label}.." if from_label else ""),
                     plan.station, plan.tool, list(segs))
    res = cell.validate_plan(sub, lids or {}, tool=tool)
    if not res.ok:
        raise StepError("ORC_MOTION", f"{sub.name}: twin check {res.status}", motion=res.as_dict())
    await cell.execute_plan(sub, None, lids or {})


@action("couple_tool", "Change the tool on the flange at the rack (release the current one, couple this one)",
        {"tool": TOOL_ENUM}, ["tool"], category="tool")
class CoupleTool:
    @staticmethod
    def plan(ctx: PlanCtx, a: dict) -> StepPlan:
        sp = StepPlan()
        if a["tool"] == "teach" and ctx.mode is Mode.PRODUCTION:
            sp.errors.append("teach pin tool only in Manual or Maintenance (SW-ORC-R20)")
            return sp
        _tool_moves(ctx, a["tool"], sp)
        return sp

    @staticmethod
    async def run(cell, a: dict) -> dict:
        return {"moves": await _do_tool_moves(cell, a["tool"])}


@action("dock_tool", "Put a PRS tool in the dock: rack → flange → side slide-in to the dock, OPEN on SEATED, rails on, "
        "WP check, then the fork back on the flange (ICD-02 §2.9, SW-ORC-R08, R19)", {"tool": {
            "type": "string", "enum": list(DOCKING_TOOLS)}}, ["tool"], category="tool")
class DockTool:
    @staticmethod
    def plan(ctx: PlanCtx, a: dict) -> StepPlan:
        sp = StepPlan()
        m = ctx.model
        if m.dock_tool() is not None:
            sp.errors.append(f"dock holds {m.dock_tool().name}: undock_tool first")
            return sp
        if m.wafer_at("PADDLE"):
            sp.errors.append("a wafer is on the paddle")
            return sp
        _tool_moves(ctx, a["tool"], sp)
        plan = P.tool_path("PRS-DCK", "release")
        sp.motions.append(Motion(plan, {}, a["tool"], _locs(m)))
        sp.est_s += path_time(plan) + 8.0
        if not sp.errors:
            m.move_tool(a["tool"], "DOCK")
        _tool_moves(ctx, "fork", sp)
        sp.checks += ["safety_ok", "readback_ok"]
        return sp

    @staticmethod
    async def run(cell, a: dict) -> dict:
        from .engine import refuse_if
        out = {"moves": await _do_tool_moves(cell, a["tool"])}
        plan = P.tool_path("PRS-DCK", "release")
        await _validated_move(cell, plan, a["tool"], until_label="dock")  # last 2 mm at 2 mm/s, changer latched
        cell.model.move_tool(a["tool"], "DOCK")
        cell.arm.set_tool(None)
        await cell.sensors.sync_plant()
        d = await cell.iob.get("dock/state")
        if d["state"] != "SEATED":
            await cell.clock.sleep(1.0)
            d = await cell.iob.get("dock/state")
            if d["state"] != "SEATED":  # NOT SEATED for 1 s: abort and lift (ICD-02 §2.9 rule 2)
                raise StepError("E_NOTSEATED", "dock not SEATED after 1 s: lifted with the tool latched")
        await cell.iob.run_deferred("atc/run", action="open", permit=True, slot=0)  # unlatch only on SEATED
        await cell.iob.set("dock/rails", True)  # tool rails on only on SEATED
        code = classify_id(cell.sensors.dock_id_v())
        if code != TOOL_BY_NAME[a["tool"]]:
            raise StepError("ARM_E07", f"dock tool ID {code}, expected {a['tool']}")
        await _validated_move(cell, plan, None, from_label="lift")
        wp = cell.vision.local_fiducial()  # WP check after every docking (rule 4): tool working point in the camera
        out["wp_check_um"] = [round(wp["dx_um"], 3), round(wp["dy_um"], 3)]
        if a["tool"] == "nozzle":
            await cell.mcb_b.command("M124 S1")  # attach θ with the nozzle identified (FW-MOT-R17)
        out["moves"] += await _do_tool_moves(cell, "fork")
        refuse_if(await run_checks(cell, ["safety_ok"], {}))
        cell.event("tool", {"dock": a["tool"]})
        return out


@action("undock_tool", "Take the docked tool back to the rack: couple at the dock (LOCK, ID, 3° rock, 5 mm tilted "
        "lift, ≥ 30 mm vertical), release at its rack slot, fork back on (SW-ORC-R19)", {}, category="tool")
class UndockTool:
    @staticmethod
    def plan(ctx: PlanCtx, a: dict) -> StepPlan:
        sp = StepPlan()
        m = ctx.model
        t = m.dock_tool()
        if t is None:
            sp.errors.append("dock is empty")
            return sp
        _tool_moves(ctx, None, sp)
        plan = P.tool_path("PRS-DCK", "couple")
        sp.motions.append(Motion(plan, {}, None, _locs(m)))
        sp.est_s += path_time(plan) + 10.0
        if not sp.errors:
            m.move_tool(t.name, "FLANGE")
        _tool_moves(ctx, "fork", sp)
        return sp

    @staticmethod
    async def run(cell, a: dict) -> dict:
        m = cell.model
        t = m.dock_tool()
        out = {"moves": await _do_tool_moves(cell, None)}
        if t.name == "nozzle":
            await cell.mcb_b.command("M124 S0")  # detach θ before the nozzle leaves the dock (ICD-02 §2.4)
        await cell.iob.set("dock/rails", False)
        plan = P.tool_path("PRS-DCK", "couple")
        await _validated_move(cell, plan, None, until_label="dock")
        await cell.iob.run_deferred("atc/run", action="close")  # LOCK
        code = classify_id(cell.sensors.dock_id_v())
        if code != t.code:
            raise StepError("ARM_E07", f"dock tool ID {code}, expected {t.name}")
        out["rock_deg"] = 3.0  # 3° rock about the ball 2-3 line, 5 mm tilted lift, level (wrist moves, ARM-ATC Q6)
        await cell.clock.sleep(2.0)
        m.move_tool(t.name, "FLANGE")
        cell.arm.set_tool(t.name)
        await cell.sensors.sync_plant()
        await _validated_move(cell, plan, t.name, from_label="lift")  # ≥ 30 mm vertical
        out["moves"] += await _do_tool_moves(cell, "fork")
        return out


# ---------------------------------------------------------------------------------------------- station processes
def _wafer_at(ctx: PlanCtx, station: str, sp: StepPlan):
    w = ctx.model.wafer_at(station)
    if w is None:
        sp.errors.append(f"no wafer at {station}")
    return w


@action("prealign", "WIO-PAL: scan the edge, centre and flat (MCB-C), check the radius against the lot (SW-ORC-R15)",
        {"timeout_s": {"type": "number", "minimum": 1, "maximum": 120}})
class Prealign:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok", "readback_ok"], est_s=10.0)
        w = _wafer_at(ctx, "WIO-PAL", sp)
        if w:
            w.flat_aligned = True
            w.steps_done.append("prealign")
        return sp

    @staticmethod
    async def run(cell, a):
        w = cell.model.wafer_at("WIO-PAL")
        sim = cell.sims.get("mcb-c")
        if sim is not None:  # plant: the edge sensor sees the wafer's true radius and a random centre error
            r_true = cell.sensors.true_d_mm / 2
            sim.align_result = {"R": r_true + sim.rng.gauss(0, 0.001), "DX": sim.rng.gauss(0, 0.3),
                                "DY": sim.rng.gauss(0, 0.3), "FLAT": sim.rng.gauss(0, 0.05)}
        await cell.mcb_c.move(A=360.0, feed=72.0)  # one turn at 72°/s: 5 s scan (WIO-PAL pal_calcs B, proposal)
        line = (await cell.mcb_c.command("M130"))[0]
        r = {k.lower(): float(v) for k, v in (kv.split("=") for kv in line.split())}
        await cell.mcb_c.move(A=0.0, feed=180.0)
        w.radius_mm, w.offset_mm, w.flat_aligned = r["r"], (r["dx"], r["dy"]), True
        w.steps_done.append("prealign")
        lot_r = cell.run_flags.get("lot_d_mm", 100.0) / 2
        if abs(r["r"] - lot_r) > 0.1:
            raise StepError("ORC_LOT_DIAMETER", f"WIO-PAL R {r['r']:.3f} mm vs lot {lot_r:.3f} mm (> 0.1)")
        return {"r_mm": round(r["r"], 4), "dx_mm": round(r["dx"], 3), "dy_mm": round(r["dy"], 3),
                "flat_deg": round(r["flat"], 3)}


@action("coat", "CTS-SPN: lid closed and locked, spin recipe (dispense, spread, EBR, dry), stop, index ±15°, lid open "
        "(runs in the background; the next pick from CTS waits for it)", {
            "spin_rpm": {"type": "number", "minimum": 300, "maximum": 6000},
            "spin_s": {"type": "number", "minimum": 1, "maximum": 120},
            # PRC-RCP Q12 (MCORE-276): defaults = the values SW-ORC used before (CTS-SPN design 4.2)
            "dispense_ml": {"type": "number", "minimum": 1.0, "maximum": 3.0},      # CTS-SPN-R04 1-3 ml
            "spread_rpm": {"type": "number", "minimum": 300, "maximum": 1000},
            "spread_s": {"type": "number", "minimum": 3, "maximum": 10},
            "ebr_ml": {"type": "number", "minimum": 0.3, "maximum": 1.0}})
class Coat:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok", "readback_ok", "not_maintenance"],
                      est_s=a.get("spin_s", 30) + 25.0 + (a.get("spread_s", 5) - 5))
        w = _wafer_at(ctx, "CTS-SPN", sp)
        if w:
            w.coated = True
            w.flat_aligned = False
            w.steps_done.append("coat")
        return sp

    @staticmethod
    async def run(cell, a):
        rpm, ts = a.get("spin_rpm", 4640), a.get("spin_s", 30)
        sr, ss = a.get("spread_rpm", 500), a.get("spread_s", 5)
        v9, v10 = pulse_ms("V9", a.get("dispense_ml", 2.0)), pulse_ms("V10", a.get("ebr_ml", 0.5))
        iob = cell.iob
        await iob.run_deferred("spin/0/lid", action="close")
        # CTS-SPN 4.2 default: dispense at the spread speed, spin, EBR 1000 rpm, dry 2000 rpm, stop
        await iob.set("spin/0/recipe", [[sr, 1000, ss, "V9", v9], [rpm, 3000, ts, None, 0],
                                        [1000, 3000, 2, "V10", v10], [2000, 3000, 10, None, 0], [0, 3000, 0, None, 0]])
        await iob.run("spin/0/recipe")
        w = cell.model.wafer_at("CTS-SPN")

        async def proc():
            while True:
                await cell.clock.sleep(1.0)
                st = await iob.get("spin/0/state")
                cell.station_state["CTS-SPN.rpm"] = st["rpm"]
                if st["state"] == "idle" and st["rpm"] == 0:
                    break
            await cell.clock.sleep(1.0)
            await iob.run_deferred("spin/0/index")      # flat back within ±15° (paddle-safe)
            await cell.clock.sleep(0.5)
            w.coated, w.flat_aligned = True, False
            w.steps_done.append("coat")
        cell.start_process("CTS-SPN", proc(), "coat")
        return {"recipe_rpm": rpm, "spin_s": ts, "spread_rpm": sr, "spread_s": ss, "v9_ms": v9, "v10_ms": v10,
                "background": True}


@action("hotplate", "CUR-HOT: set the plate to a process setpoint (recipe °C + PRC-RCP-R07 offset) and wait until it "
        "settles (±1 K)", {"process": {"type": "string", "enum": ["soft_bake", "cure"]},
                           "temp_c": {"type": "number", "minimum": 30, "maximum": 195},
                           # PRC-RCP Q12/Q15: plate offset; default from config/process_cal.yaml (R07, until D8)
                           "offset_c": {"type": "number", "minimum": 0.0, "maximum": 5.0},
                           "timeout_s": {"type": "number", "minimum": 10, "maximum": 3600}}, ["process"])
class Hotplate:
    @staticmethod
    def setpoint(a) -> float:
        base = a.get("temp_c", 115.0 if a["process"] == "soft_bake" else 150.0)
        off = a.get("offset_c", SOFTBAKE_OFFSET_C if a["process"] == "soft_bake" else CURE_OFFSET_C)
        return float(base) + float(off)

    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok", "readback_ok"], est_s=240.0)
        if Hotplate.setpoint(a) > PLATE_SETPOINT_MAX_C:   # PRC-RCP-R11: never above 195 °C at the plate
            sp.errors.append(f"plate setpoint {Hotplate.setpoint(a):.1f} °C above {PLATE_SETPOINT_MAX_C:.0f} °C "
                             "(PRC-RCP-R11)")
        return sp

    @staticmethod
    async def run(cell, a):
        await cell.wait_station("CUR-HOT")
        sp = Hotplate.setpoint(a)
        if sp > PLATE_SETPOINT_MAX_C:
            raise StepError("ORC_PLAN", f"plate setpoint {sp:.1f} °C above {PLATE_SETPOINT_MAX_C:.0f} °C (PRC-RCP-R11)")
        await cell.iob.set("heater/1/fans", False)
        await cell.iob.set("heater/1/setpoint_c", round(sp, 2))
        t0 = cell.clock.now()
        while True:
            st = await cell.iob.get("heater/1/state")
            cell.station_state["CUR-HOT.temp_c"] = st["temp_c"]
            if abs(st["temp_c"] - sp) <= 1.0:
                break
            if cell.clock.now() - t0 > a.get("timeout_s", 900):
                raise StepError("ORC_TIMEOUT", f"plate did not reach {sp:.1f} °C")
            await cell.clock.sleep(2.0)
        cell.run_flags["cur_process"] = a["process"]
        return {"setpoint_c": sp, "settle_s": round(cell.clock.now() - t0, 1)}


@action("soft_bake", "CUR-HOT soft bake: lid closed, purge 1 l/min, hold, lid open (CUR-HOT design 4.2)",
        {"time_s": {"type": "number", "minimum": 10, "maximum": 1800}})
class SoftBake:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok", "readback_ok"], est_s=a.get("time_s", 75) + 6.0)
        w = _wafer_at(ctx, "CUR-HOT", sp)
        if w:
            if not w.coated:
                sp.errors.append("soft bake needs a coated wafer")
            w.baked = True
            w.steps_done.append("soft_bake")
        return sp

    @staticmethod
    async def run(cell, a):
        if cell.run_flags.get("cur_process") != "soft_bake":
            raise StepError("ORC_SEQUENCE", "plate not at the soft-bake setpoint (hotplate soft_bake first)")
        iob, w = cell.iob, cell.model.wafer_at("CUR-HOT")
        await iob.run_deferred("heater/1/lid", action="close")
        await iob.set("heater/1/purge", True)

        async def proc():
            await cell.clock.sleep(a.get("time_s", 75))
            await iob.set("heater/1/purge", False)
            w.baked = True
            w.steps_done.append("soft_bake")
        cell.start_process("CUR-HOT", proc(), "soft bake")
        cell.event("cur", {"soft_bake": w.id})
        return {"wafer": w.id, "time_s": a.get("time_s", 75), "background": True}


@action("cure", "CUR-HOT cure: lid closed for the cure time, clean step (lid open, purge 3 l/min, 2 min at 150 °C), "
        "fans and cool to ≤ 58 °C for the pick (CUR-HOT-R04, R09; SW-ORC-R24)",
        {"time_s": {"type": "number", "minimum": 10, "maximum": 7200}})
class Cure:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok", "readback_ok"], est_s=a.get("time_s", 600) + 120 + 345)
        w = _wafer_at(ctx, "CUR-HOT", sp)
        if w:
            w.steps_done.append("cure")
        return sp

    @staticmethod
    async def run(cell, a):
        if cell.run_flags.get("cur_process") != "cure":
            raise StepError("ORC_SEQUENCE", "plate not at the cure setpoint (hotplate cure first)")
        iob, w = cell.iob, cell.model.wafer_at("CUR-HOT")
        await iob.run_deferred("heater/1/lid", action="close")

        async def proc():
            await cell.clock.sleep(a.get("time_s", 600))
            await iob.run_deferred("heater/1/lid", action="open")   # clean step (R24)
            await iob.set("heater/1/purge", True)
            await cell.clock.sleep(120.0)
            await iob.set("heater/1/purge", False)
            await iob.set("heater/1/setpoint_c", 0)
            await iob.set("heater/1/fans", True)
            while (await iob.get("heater/1/state"))["temp_c"] > 58.0:
                await cell.clock.sleep(5.0)
            await iob.set("heater/1/fans", False)
            cell.run_flags["cur_process"] = None
            w.steps_done.append("cure")
        cell.start_process("CUR-HOT", proc(), "cure + clean + cool")
        cell.event("cur", {"cure": w.id})
        return {"wafer": w.id, "time_s": a.get("time_s", 600), "background": True}


@action("di_check", "WET-BNC DI inlet check: rinse to AQ with no wafer and read the resistivity (≥ 5 MΩ·cm); resets "
        "the AQX/SLV latches (SW-ORC-R23)", {})
class DiCheck:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok", "readback_ok", "not_maintenance"], est_s=40.0)
        if ctx.model.wafer_at("WET-BNC"):
            sp.errors.append("DI check runs with no wafer in the bowl")
        ctx.model.__dict__["_di_ok"] = True
        return sp

    @staticmethod
    async def run(cell, a):
        iob = cell.iob
        await iob.set("wet/0/drain", "AQ")
        await cell.clock.sleep(0.2)
        await iob.run("wet/0/rinse", ms=30000)
        await cell.clock.sleep(10.0)
        v = await iob.run("wet/0/di_check")
        await cell.clock.sleep(21.0)
        cell.run_flags["di_ok"] = True
        await iob.set("wet/0/drain", "none")
        return {"di_mohm_cm": v}


@action("wet_process", "WET-BNC Au/Cr etch, rinse, strip, spin-dry (WET-BNC 4.3 default recipe, segregated drains; "
        "runs in the background)", {
            # PRC-RCP Q8/Q12 (MCORE-276): Au etch default 133 s (PRC-RCP calcs D: 200 nm clears in 71 s at
            # 2.8 nm/s, 70 % rate case and 30 % over-etch; until DOE D4); `etch_s` = au_etch_s (kept as an alias).
            # The other defaults are the values SW-ORC used before (WET-BNC design 4.3).
            "etch_s": {"type": "number", "minimum": 1, "maximum": 600},
            "au_etch_s": {"type": "number", "minimum": 1, "maximum": 600},
            "cr_etch_s": {"type": "number", "minimum": 1, "maximum": 300},
            "au_ml": {"type": "number", "minimum": 3, "maximum": 5},
            "cr_ml": {"type": "number", "minimum": 3, "maximum": 5},
            "strip_s": {"type": "number", "minimum": 30, "maximum": 120},
            "strip_puddles": {"type": "integer", "minimum": 1, "maximum": 3},
            "ipa_ml": {"type": "number", "minimum": 3, "maximum": 4}})   # 4 ml = the FW-IO 3500 ms solvent pulse
class WetProcess:
    DEFAULTS: ClassVar[dict] = {"au_etch_s": 133.0, "cr_etch_s": 30.0, "au_ml": 4.0, "cr_ml": 4.0, "strip_s": 60.0,
                "strip_puddles": 2, "ipa_ml": 4.0}
    BASE_EST_S = 456.0   # the WET sequence at 60 s Au, 30 s Cr, 2 x 60 s strip (the estimate SW-ORC used before)

    @staticmethod
    def values(a) -> dict:
        if "etch_s" in a and "au_etch_s" in a and float(a["etch_s"]) != float(a["au_etch_s"]):
            raise ValueError("etch_s and au_etch_s differ (etch_s is the alias of au_etch_s)")
        v = dict(WetProcess.DEFAULTS)
        v.update({k: a[k] for k in WetProcess.DEFAULTS if k in a})
        if "etch_s" in a:
            v["au_etch_s"] = a["etch_s"]
        return v

    @staticmethod
    def est_s(v) -> float:
        return (WetProcess.BASE_EST_S + (v["au_etch_s"] - 60.0) + (v["cr_etch_s"] - 30.0)
                + v["strip_puddles"] * v["strip_s"] - 120.0)

    @staticmethod
    def plan(ctx, a):
        try:
            v = WetProcess.values(a)
        except ValueError as e:
            sp = StepPlan(checks=["safety_ok"], est_s=0.0)
            sp.errors.append(str(e))
            return sp
        sp = StepPlan(checks=["safety_ok", "readback_ok", "not_maintenance", "di_checked"], est_s=WetProcess.est_s(v))
        if v["ipa_ml"] > solvent_ml_max("IPA") + 1e-9:
            sp.errors.append(f"ipa_ml {v['ipa_ml']} above one FW-IO solvent pulse ({solvent_ml_max('IPA'):.2f} ml)")
        if not ctx.model.__dict__.get("_di_ok") and ctx.cell is not None and not ctx.cell.run_flags.get("di_ok"):
            sp.errors.append("no DI inlet check before the wet steps (SW-ORC-R23)")
        w = _wafer_at(ctx, "WET-BNC", sp)
        if w:
            w.flat_aligned = False
            w.steps_done.append("wet")
        return sp

    @staticmethod
    async def run(cell, a):
        iob, w = cell.iob, cell.model.wafer_at("WET-BNC")
        v = WetProcess.values(a)
        await iob.run_deferred("wet/0/lid", action="close")
        etch = {"IOD": (v["au_etch_s"], pulse_ms("IOD", v["au_ml"])), "OX": (v["cr_etch_s"], pulse_ms("OX", v["cr_ml"]))}
        ace_ms, ipa_ms = pulse_ms("ACE", 3.0), pulse_ms("IPA", v["ipa_ml"])

        async def rinse(ms):
            await iob.set("wet/0/drain", "AQ")
            await cell.clock.sleep(0.2)
            await iob.run("wet/0/rinse", ms=ms)
            await cell.clock.sleep(ms / 1000 + 1.0)

        async def proc():
            # Au etch (KI/I2) puddle <= 60 rpm to the IOD drain; DI rinse to AQ; Cr etch (CAN) to OX; rinse;
            # acetone strip at <= 100 rpm to SOL (HB6 cap); DI flush (SLV reset); spin-dry; index (WET-BNC 4.3)
            for line, drain in (("IOD", "IOD"), ("OX", "OX")):
                t_etch, ms = etch[line]
                await iob.set("wet/0/drain", drain)
                await cell.clock.sleep(0.2)
                await iob.set("spin/1/rpm_set", 60)
                await cell.clock.sleep(1.0)
                await iob.run("wet/0/dispense", line=line, ms=ms)
                await cell.clock.sleep(t_etch)
                await iob.set("spin/1/rpm_set", 0)
                await cell.clock.sleep(2.0)
                await rinse(30000)
            await iob.set("wet/0/drain", "SOL")
            await cell.clock.sleep(0.2)
            await iob.set("spin/1/rpm_set", 100)
            await cell.clock.sleep(1.0)
            for _ in range(int(v["strip_puddles"])):
                await iob.run("wet/0/dispense", line="ACE", ms=ace_ms)
                await cell.clock.sleep(float(v["strip_s"]))
            await iob.run("wet/0/dispense", line="IPA", ms=ipa_ms)
            await cell.clock.sleep(10.0)
            await iob.set("spin/1/rpm_set", 0)
            await cell.clock.sleep(3.0)
            await rinse(30000)  # DI flush >= the 24 s (21.6-26.4) hardware timer resets SLV (WET-BNC 4.2, HB5)
            await iob.set("wet/0/drain", "AQ")
            await iob.set("spin/1/rpm_set", 3000)
            await iob.run("wet/0/dry", ms=45000)
            await cell.clock.sleep(45.0)
            await iob.set("spin/1/rpm_set", 0)
            await cell.clock.sleep(4.0)
            await iob.set("wet/0/drain", "none")
            w.flat_aligned = False
            w.steps_done.append("wet")
        cell.start_process("WET-BNC", proc(), "etch, strip, dry")
        return {"wafer": w.id, **v, "background": True}


# ---------------------------------------------------------------------------------------------- PRS steps
PRS_FINE = ["safety_ok", "readback_ok", "arm_parked", "coater_slow"]


async def go_park(cell, lids: dict | None = None, hold: bool = False) -> None:
    """Validated transit to the park pose (the cell's home position between stations). `hold`: keep the joints
    torque-held at the end (PRS fine steps, ARM-INT-R06); otherwise the driver may drop the torque once the arm is
    seated (MCORE-250, `config/arm.yaml`)."""
    if cell.arm.state().parked:
        if hold:
            await cell.arm.hold()
        return
    via, res = cell.plan_transit(cell.arm.state().q_deg, list(K.PARK_DEG), cell.flange_tool_name(),
                                 cell.model.wafer_at("PADDLE") is not None,
                                 own=tuple(sorted({cell.last_station, "RCK"})), lids=lids,
                                 from_station=cell.last_station, to_station="RCK")
    if not res.ok:
        raise StepError("ORC_MOTION", "move to park fails the twin check", motion=res.as_dict())
    await cell.arm.move_path(via, "corridor", hold_at_end=hold)
    if not cell.arm.state().parked:
        raise StepError("ARM_E08", "park not confirmed")
    cell.last_station = "RCK"


async def _park_for_prs(cell, checks: list[str] | None = None) -> None:
    """Park and torque-hold the arm, then check the PRS fine-step interlocks (ARM-INT-R06, SW-ORC-R12, R13)."""
    from .engine import refuse_if
    await go_park(cell, hold=True)
    await cell.arm.hold()
    if checks:
        refuse_if(await run_checks(cell, checks, {}))


def _prs_plan(ctx, sp: StepPlan, step: str, flat: bool = True, tool: str | None = None) -> None:
    sp.checks += PRS_FINE + (["flat_aligned"] if flat else [])
    w = _wafer_at(ctx, "PRS-CHK", sp)
    if flat and w is not None and not w.flat_aligned:
        sp.errors.append(f"{step}: wafer must come straight from WIO-PAL (SW-ORC-R13)")
    if tool and (ctx.model.dock_tool() is None or ctx.model.dock_tool().name != tool):
        sp.errors.append(f"{step} needs the {tool} tool in the dock (dock_tool {tool})")
    if w:
        w.steps_done.append(step)


@action("prs_scan", "PRS: global fiducial scan and registration on the bare wafer (SW-VIS-R03)", {})
class PrsScan:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(est_s=40.0)
        _prs_plan(ctx, sp, "prs_scan")
        return sp

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell, PRS_FINE + ["flat_aligned"])
        regs = []
        for x, y in ((-20, -20), (20, -20), (20, 20), (-20, 20)):  # 4 global fiducials
            await cell.mcb_b.move(X=x, Y=y, feed=10.0)
            regs.append(cell.vision.register())
        await cell.mcb_b.move(X=0, Y=0, feed=10.0)
        cell.model.wafer_at("PRS-CHK").steps_done.append("prs_scan")
        return {"fiducials": len(regs), "residual_um": round(max(r["residual_um"] for r in regs), 3)}


@action("scribe", "PRS scribe: per 4.8 mm tile, coarse move, read back the coarse encoder and offset the tile's fine "
        "moves (SW-ORC-R09), force-controlled scribe (M100/M101)", {
            "tiles": {"type": "integer", "minimum": 1, "maximum": 200},
            # PRC-RCP Q7 (MCORE-276): default 3.6 mN (R 2 um tip, PRC-RCP calcs C; Au plough onset 4.0-11.6 mN)
            "force_mn": {"type": "number", "minimum": 1, "maximum": 200},
            # PRC-RCP Q12: scribe speed (PRS-T1S-R02 <= 5 mm/s); default 1.0 = the feed SW-ORC used before
            "speed_mm_s": {"type": "number", "minimum": 0.5, "maximum": 5.0}})
class Scribe:
    @staticmethod
    def plan(ctx, a):
        # 3 x 3 mm scribe moves per tile at the scribe speed; 12 s per tile at the 1 mm/s used before
        sp = StepPlan(est_s=(3.0 + 9.0 / float(a.get("speed_mm_s", 1.0))) * a.get("tiles", 16) + 20)
        _prs_plan(ctx, sp, "scribe", tool="scribe")
        return sp

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell, PRS_FINE + ["flat_aligned"])
        await cell.iob.set("dock/rails", True)
        n = a.get("tiles", 16)
        side = math.ceil(math.sqrt(n))
        offs = []
        for i in range(n):
            tx, ty = (i % side) * 4.8 - 9.6, (i // side) * 4.8 - 9.6
            await cell.mcb_b.move(X=tx, Y=ty, feed=10.0)          # B G1 … ; B M53
            ax = float((await cell.mcb_b.command("M122 J0 N8"))[0])
            ay = float((await cell.mcb_b.command("M122 J1 N8"))[0])
            ox, oy = tx - ax, ty - ay                              # (target − actual) added to board-A XY
            offs.append((ox * 1000, oy * 1000))
            await cell.mcb_a.command(f"M100 S{a.get('force_mn', SCRIBE_FORCE_MN):g} L60 K1500")
            for (px, py) in ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5)):
                await cell.mcb_a.move(X=px + ox, Y=py + oy, feed=float(a.get("speed_mm_s", 1.0)))
            await cell.mcb_a.command("M101")
            await cell.mcb_a.move(X=0, Y=0, Z=0, feed=2.0)
        await cell.mcb_b.move(X=0, Y=0, feed=10.0)
        cell.model.wafer_at("PRS-CHK").steps_done.append("scribe")
        mx = max(math.hypot(*o) for o in offs)
        return {"tiles": n, "force_mn": a.get("force_mn", SCRIBE_FORCE_MN), "speed_mm_s": a.get("speed_mm_s", 1.0),
                "max_tile_offset_um": round(mx, 3), "offsets_um": [[round(x, 3), round(y, 3)]
                                                                                for x, y in offs]}


@action("inspect", "PRS inspection and line-width metrology (SW-VIS-R05)", {"sites": {"type": "integer", "minimum": 1,
                                                                                        "maximum": 50}})
class Inspect:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(est_s=6.0 * a.get("sites", 5))
        _prs_plan(ctx, sp, "inspect")
        return sp

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell, PRS_FINE + ["flat_aligned"])
        out = []
        for i in range(a.get("sites", 5)):
            await cell.mcb_b.move(X=-10 + 5 * i, Y=0, feed=10.0)
            out.append(cell.vision.metrology(20.0)["width_um"])
        await cell.mcb_b.move(X=0, Y=0, feed=10.0)
        cell.model.wafer_at("PRS-CHK").steps_done.append("inspect")
        return {"line_width_um": [round(v, 3) for v in out]}


async def _reacquire(cell) -> dict:
    """SW-ORC-R18: after the last coarse move, re-acquire the nearest local fiducial; the site is reached with the fine
    stage only."""
    return cell.vision.local_fiducial()


@action("dispense", "PRS dispense: epoxy dots from the job (local fiducial re-acquired after the last coarse move)",
        {"dots": {"type": "integer", "minimum": 1, "maximum": 500},
         # PRC-RCP Q12 (MCORE-276): pulse per dot (default 500 ms = the dwell SW-ORC used before); the pressure is set
         # on the IR1000 regulator (PRS-T3D, not commanded by SW-ORC) and recorded with the run
         "pulse_ms": {"type": "number", "minimum": 10, "maximum": 840},
         "pressure_bar": {"type": "number", "minimum": 1.5, "maximum": 3.5}})
class Dispense:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(est_s=(2.5 + float(a.get("pulse_ms", 500.0)) / 1000.0) * a.get("dots", 20) + 10)
        _prs_plan(ctx, sp, "dispense", tool="dispense")
        return sp

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell, PRS_FINE + ["flat_aligned"])
        await cell.mcb_b.move(X=2.0, Y=2.0, feed=10.0)
        fid = await _reacquire(cell)
        for i in range(a.get("dots", 20)):
            await cell.mcb_a.move(X=(i % 5) * 0.3 - 0.6, Y=(i // 5) * 0.3 - 0.6, feed=2.0)
            await cell.mcb_a.command("M3 T1 S1")
            await cell.clock.sleep(float(a.get("pulse_ms", 500.0)) / 1000.0)
        await cell.mcb_a.move(X=0, Y=0, feed=2.0)
        cell.model.wafer_at("PRS-CHK").steps_done.append("dispense")
        return {"dots": a.get("dots", 20), "pulse_ms": a.get("pulse_ms", 500.0), "pressure_bar": a.get("pressure_bar"),
                "reacquire_um": [round(fid["dx_um"], 3), round(fid["dy_um"], 3)]}


@action("place_parts", "PRS placement with the docked offset nozzle: per part, feeder advance, pick, up-camera pose, "
        "local fiducial re-acquire, place (ADR-0011, SW-ORC-R18)", {"parts": {"type": "integer", "minimum": 1,
                                                                                "maximum": 100}})
class PlaceParts:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(est_s=25.0 * a.get("parts", 8))
        _prs_plan(ctx, sp, "place_parts", tool="nozzle")
        return sp

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell, PRS_FINE + ["flat_aligned"])
        placed = []
        for i in range(a.get("parts", 8)):
            await cell.clock.sleep(2.0)                          # feeder advance (IOB RS-485 proxy, FDR-TAP)
            await cell.mcb_b.move(X=-5.0 + i, Y=3.0, feed=10.0)  # last coarse move
            fid = await _reacquire(cell)
            await cell.mcb_a.move(Z=-0.5, feed=1.0)
            await cell.mcb_a.move(Z=0.0, feed=1.0)
            placed.append((round(fid["dx_um"], 3), round(fid["dy_um"], 3)))
        await cell.mcb_b.move(X=0, Y=0, feed=10.0)
        cell.model.wafer_at("PRS-CHK").steps_done.append("place_parts")
        return {"parts": len(placed), "reacquire_um": placed}


@action("probe_test", "PRS probe-card test with the TMB: 2/4-wire R, isolation, Vf per the probe list (SYS-009)",
        {"tests": {"type": "integer", "minimum": 1, "maximum": 200}})
class ProbeTest:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(est_s=2.0 * a.get("tests", 16) + 15)
        _prs_plan(ctx, sp, "probe_test", tool="probe")
        return sp

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell, PRS_FINE + ["flat_aligned"])
        await cell.mcb_b.move(X=1.0, Y=-1.0, feed=10.0)
        await _reacquire(cell)
        sim = cell.sims.get("tmb")
        if sim is not None and not sim.dut:
            sim.load_dut({(i, i + 1): 10.0 + i for i in range(1, 16)})
        res = []
        for i in range(1, a.get("tests", 16) + 1):
            j = i % 16 + 1
            r = await cell.tmb.test("r4w", min(i, j), max(i, j), (0.0, 100.0))
            res.append(r["pass"])
        await cell.mcb_b.move(X=0, Y=0, feed=10.0)
        cell.model.wafer_at("PRS-CHK").steps_done.append("probe_test")
        return {"tests": len(res), "passed": sum(res), "yield": round(sum(res) / len(res), 3)}


# ---------------------------------------------------------------------------------------------- utility / manual
@action("park", "Move the arm to the park pose (corridor speed) and hold", {}, category="arm")
class Park:
    @staticmethod
    def plan(ctx, a):
        return StepPlan(checks=["safety_ok"], est_s=6.0)

    @staticmethod
    async def run(cell, a):
        await _park_for_prs(cell)
        return {"parked": cell.arm.state().parked}


@action("wait", "Wait (seconds on the cell clock)", {"s": {"type": "number", "minimum": 0, "maximum": 3600}}, ["s"],
        category="flow")
class Wait:
    @staticmethod
    def plan(ctx, a):
        return StepPlan(est_s=a["s"])

    @staticmethod
    async def run(cell, a):
        await cell.clock.sleep(a["s"])
        return {}


@action("wait_station", "Wait until a station's background process (coat, bake, cure, wet) has finished",
        {"station": STATION_ENUM}, ["station"], category="flow")
class WaitStation:
    @staticmethod
    def plan(ctx, a):
        return StepPlan()

    @staticmethod
    async def run(cell, a):
        await cell.wait_station(a["station"])
        return {}


@action("move_joints", "Joint (PTP) move to a joint vector in degrees; validated on the twin before it runs",
        {"q_deg": {"type": "array", "items": {"type": "number", "minimum": -180, "maximum": 180}, "minItems": 6,
                   "maxItems": 6}, "speed": {"type": "string", "enum": ["free", "corridor", "final"]}},
        ["q_deg"], modes={Mode.MANUAL, Mode.MAINTENANCE}, category="arm")
class MoveJoints:
    @staticmethod
    def plan(ctx, a):
        sp = StepPlan(checks=["safety_ok"], est_s=5.0)
        start = ctx.cell.arm.state().q_deg if ctx.cell is not None else list(K.PARK_DEG)
        plan = P.PathPlan("move_joints", "none", "none",
                          [P.Segment([start, list(a["q_deg"])], a.get("speed", "corridor"), "joint move", False)])
        sp.motions.append(Motion(plan, {}, "auto"))
        return sp

    @staticmethod
    async def run(cell, a):
        await cell.arm.move_path([a["q_deg"]], a.get("speed", "corridor"))
        return {"q_deg": cell.arm.state().q_deg}


IO_ALLOW = ("led/scope/current_a", "env/light", "heater/1/fans", "ffu/speed", "valve/6/on")


@action("set_io", "Write one IOB output from the allow-list (Manual/Maintenance); every IOB rule still applies",
        {"path": {"type": "string", "enum": list(IO_ALLOW)}, "value": {}}, ["path", "value"],
        modes={Mode.MANUAL, Mode.MAINTENANCE}, category="io")
class SetIo:
    @staticmethod
    def plan(ctx, a):
        return StepPlan(checks=["safety_ok", "readback_ok"], est_s=0.1)

    @staticmethod
    async def run(cell, a):
        return {"value": await cell.iob.set(a["path"], a["value"])}


@action("lid", "Open or close a station lid (CTS-SPN, WET-BNC, CUR-HOT); the IOB lock rules apply",
        {"station": {"type": "string", "enum": ["CTS-SPN", "WET-BNC", "CUR-HOT"]},
         "position": {"type": "string", "enum": ["open", "close"]}}, ["station", "position"], category="io")
class Lid:
    @staticmethod
    def plan(ctx, a):
        return StepPlan(checks=["safety_ok", "readback_ok"], est_s=3.0)

    @staticmethod
    async def run(cell, a):
        path = {"CTS-SPN": "spin/0/lid", "WET-BNC": "wet/0/lid", "CUR-HOT": "heater/1/lid"}[a["station"]]
        v = await cell.iob.run_deferred(path, action=a["position"])
        await cell.refresh_station_state()
        return {"lid": v}


@action("fan_proof_test", "Daily airflow-switch proof test at start-up: fan off 10 s, airflow and WET PERMIT must drop, "
        "fan back on (SW-ORC-R11, WET-EXH design §10)", {}, category="io")
class FanProofTest:
    @staticmethod
    def plan(ctx, a):
        return StepPlan(checks=["safety_ok"], est_s=45.0)

    @staticmethod
    async def run(cell, a):
        iob = cell.iob
        await iob.set("wet/fan_run", False)
        sim = cell.sims.get("iob")
        if sim is not None:  # plant: the site fan stops, the airflow contact opens, ELC-PWR drops WET PERMIT
            await sim.force("airflow", False)
            await sim.force("wet_permit", False)
        await cell.clock.sleep(10.0)
        inp = (await iob.safety())["inputs"]
        dropped = inp.get("airflow") is False and inp.get("wet_permit") is False
        await iob.set("wet/fan_run", True)
        if sim is not None:
            await sim.release("airflow")
        await cell.clock.sleep(31.0)
        if sim is not None:
            await sim.release("wet_permit")  # plant: ELC-PWR returns WET PERMIT after its 30 s on-delay
        await cell.clock.sleep(31.0)  # FW-IO 30 s hold-off after an airflow loss / permit return (FW-IO §5)
        if not dropped:
            raise StepError("ORC_PROOF_TEST", "airflow switch or WET PERMIT did not drop with the fan off")
        cell.run_flags["fan_proof_ok"] = cell.clock.now()
        return {"airflow_dropped": True, "wet_permit_dropped": True}


def shadow(model: CellModel) -> CellModel:
    return copy.deepcopy(model)


def apply_args_defaults(name: str, args: dict) -> dict:
    return dict(args)


def describe() -> list[dict]:
    return [{"name": a.name, "summary": a.summary, "category": a.category, "schema": a.schema,
             "modes": sorted(m.value for m in a.modes)} for a in ACTIONS.values()]


__all__ = ["ACTIONS", "DeviceError", "PlanCtx", "StepError", "StepPlan", "describe", "shadow"]
