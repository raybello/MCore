"""The run engine: PackML unit machine + step execution (SW-ORC-R03, R04, R29, R31, R33, R34).

* `dry_run(cell, steps)` plans every step on a shadow copy of the cell model: schema, mode, model rules (routing,
  seats, tools), the twin check of every arm path, and the interlocks it will check at run time; nothing moves.
* `Engine.run(...)` walks Idle → Starting → Execute; each step is re-planned on the live model, refused if its plan
  or its twin check fails, executed, recorded; any refusal or device error holds the unit (Held) with an alarm.
  Unhold retries the failed step; Abort brings the cell to a safe state (Aborting → Aborted); Clear → Stopped.
  A run can be resumed from its last completed step from the run record.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import uuid
from dataclasses import dataclass, field

import jsonschema

from . import kinematics as K
from . import performance as perf
from . import timing as T
from .actions import ACTIONS, PlanCtx, StepError, shadow
from .devices.base import DeviceError
from .interlocks import Refusal, run_checks
from .packml import Command, Mode, State, TransitionError
from .record import Recorder
from .trajectory import TrajectoryRecorder

PARK = K.PARK_DEG  # ARM-INT-R06 park pose (seated on the cradle)

RANK = {"ok": 0, "amber": 1, "red": 2}


def refuse_if(refusals: list[Refusal]) -> None:
    if refusals:
        raise StepError(refusals[0].code, "; ".join(f"{r.check}: {r.message}" for r in refusals), refusals)


class SequenceError(Exception):
    def __init__(self, errors: list[dict]):
        super().__init__("; ".join(f"{e['path']}: {e['reason']}" for e in errors))
        self.errors = errors


def validate_steps(steps: list[dict]) -> list[dict]:
    """Schema check of a step list: every step names a known action and its args match the action's JSON Schema.
    Errors carry the field path (SW-ORC-R35)."""
    errs = []
    out = []
    for i, s in enumerate(steps):
        if not isinstance(s, dict) or "action" not in s:
            errs.append({"path": f"steps[{i}]", "reason": "a step is an object with an 'action'"})
            continue
        a = ACTIONS.get(s["action"])
        if a is None:
            errs.append({"path": f"steps[{i}].action", "reason": f"unknown action '{s['action']}'"})
            continue
        args = s.get("args", {}) or {}
        v = jsonschema.Draft202012Validator(a.schema)
        for e in v.iter_errors(args):
            p = "".join(f"[{x}]" if isinstance(x, int) else f".{x}" for x in e.absolute_path)
            errs.append({"path": f"steps[{i}].args{p}", "reason": e.message})
        out.append({"id": s.get("id", f"s{i:03d}"), "action": s["action"], "args": args,
                    "pre": list(s.get("pre", [])), "post": list(s.get("post", [])), "wafer": s.get("wafer"),
                    "label": s.get("label", s["action"])})
    if errs:
        raise SequenceError(errs)
    return out


def _twin_station(st: str) -> str:
    from .poses import twin_station
    return twin_station(st)


REPORT_VIOLATIONS = 100


def _worst(violations) -> list[dict]:
    """The dry-run report's violations: the worst REPORT_VIOLATIONS (red first, then the furthest under their rule),
    so a deep self-collision is not crowded out by contacts listed before it; ``parts`` still names every one."""
    def key(v):
        return (-RANK.get(v.status, 0), v.distance_mm - (v.rule_mm if v.rule_mm > -1e8 else 0.0))
    return [v.as_dict() for v in sorted(violations, key=key)[:REPORT_VIOLATIONS]]


def _motion(path: str, chk, tilt_bound: float | None, shield_dec=None) -> dict:
    """One checked motion of the dry-run report: status, worst violations, parts to colour, the performance
    read-out (tightest clearance (least slack to its rule), paddle tilt; MCORE-261), and shield verdict."""
    out = {"path": path, "status": chk.status, "joint_margin_deg": round(chk.joint_margin_deg, 1),
           "violations": _worst(chk.violations),
           "parts": sorted({f"{v.b}/{v.b_part}" for v in chk.violations if v.b_part}),
           **perf.motion_perf(chk, tilt_bound)}
    if shield_dec is not None:
        out["shield"] = shield_dec.as_dict()
    return out


def dry_run(cell, steps: list[dict], mode: Mode | None = None, lot_d_mm: float = 100.0, model=None,
            use_cache: bool = True, force_recompute: bool = False, recipe_meta: dict | None = None,
            timing: str | None = None) -> dict:
    """Plan every step without moving anything; returns per-step status, failing pairs, parts and refusals, and the
    performance read-out per step (`perf`) and over the run (`summary`). `timing` names the arm timing the run will
    use (MCORE-261; unknown or unavailable names raise `timing.TimingError`). The estimate `est_s` is the serial
    plan estimate at the speed-class caps, i.e. classic timing (a slower timing only adds to it)."""
    from . import plan_cache as pc
    from .shield import summarize_shield_decisions

    timing_model = T.get(timing)
    timing_name = timing_model.name
    steps = validate_steps(steps)
    mode = mode or cell.packml.mode
    m = shadow(model or cell.model)
    checker = getattr(cell.twin, "checker", "python")
    caching_active = pc.enabled() and use_cache and checker != "shadow"
    cache_key: str | None = None
    env_fp: str | None = None
    if caching_active or force_recompute:
        cache_key, env_fp = pc.plan_cache_key(cell, steps, mode, lot_d_mm, m, recipe_meta)
    if caching_active and not force_recompute and cache_key is not None and env_fp is not None:
        hit, source = cell.get_plan_cache().get(cache_key, env_fp)
        cached_shield_timing = (hit.get("result", {}).get("shield") or {}).get("timing") if hit is not None else None
        if hit is not None and cached_shield_timing == timing_name:
            cell._motion_cache.update(hit.get("motion_cache", {}))
            for ctx_k, legs in hit.get("transit_legs", {}).items():
                have = cell.transit_store.setdefault(ctx_k, [])
                have.extend(leg for leg in legs if leg not in have)
            res_hit = dict(hit["result"], timing=timing_name)
            res_hit["cache"] = {
                "hit": True,
                "key": cache_key[:16],
                "source": source,
                "fingerprint": env_fp[:16],
            }
            return res_hit

    known_mc = set(cell._motion_cache) if caching_active else set()
    known_legs = {k: len(v) for k, v in cell.transit_store.items()} if caching_active else {}
    tilt_bound = cell.twin.tilt_bound_deg()
    saved_arts = dict(cell.twin.articulation_values)
    saved_absent = set(cell.twin.absent)
    shield_obj = cell.get_shield() if hasattr(cell, "get_shield") else None
    shield_decisions = []
    out, t = [], 0.0
    worst = "ok"
    q_cur = cell.arm.state().q_deg
    last = cell.last_station
    try:
        for i, s in enumerate(steps):
            a = ACTIONS[s["action"]]
            res = {"index": i, "id": s["id"], "action": s["action"], "status": "ok", "errors": [], "motions": [],
                   "checks": [], "start_s": round(t, 1)}
            if mode not in a.modes:
                res["errors"].append(f"'{s['action']}' is not allowed in {mode.value} mode")
            ctx = PlanCtx(cell, m, mode, lot_d_mm)
            try:
                sp = a.plan(ctx, s["args"])
            except Exception as e:  # noqa: BLE001 - a planner bug must show as a red step, never pass silently
                res["errors"].append(f"plan failed: {e}")
                sp = None
            if sp is not None:
                res["errors"] += sp.errors
                res["checks"] = sorted(set(sp.checks + s["pre"]))
                for mo in sp.motions:
                    c = cell.validate_plan(mo.plan, mo.lids, model=m, tool=mo.tool, locs=mo.locs)
                    locs_mo = mo.locs or {n: tt.location for n, tt in m.tools.items()}
                    tool_mo = next((n for n, at in locs_mo.items() if at == "FLANGE"), None) if mo.tool == "auto" else mo.tool
                    if mo.plan.ok and mo.plan.segments and not mo.plan.segments[0].cartesian:
                        via_t, ct = cell.plan_transit(q_cur, mo.plan.segments[0].q[0], tool_mo, mo.plan.segments[0].wafer,
                                                      locs=locs_mo, own=tuple(sorted({last, _twin_station(mo.plan.station)})),
                                                      lids=mo.lids, from_station=last,
                                                      to_station=_twin_station(mo.plan.station))
                        sd_t = None
                        if shield_obj is not None and via_t:
                            sd_t = shield_obj.verify_and_select(
                                [q_cur] + via_t, speed_class="free", tool=tool_mo,
                                wafer=mo.plan.segments[0].wafer, vacuum_on=True, timing_model=timing_model,
                                dry_run=True, path_name=f"transit to {mo.plan.name}",
                                existing_check=ct, check_disk_weights=False, raise_on_hold=False,
                            )
                            shield_decisions.append(sd_t)
                        res["motions"].append(_motion(f"transit to {mo.plan.name}", ct, tilt_bound, sd_t))
                        if RANK[ct.status] > RANK[res["status"]]:
                            res["status"] = ct.status
                    if mo.plan.ok and mo.plan.segments:
                        q_cur = mo.plan.segments[-1].q[-1]
                        last = _twin_station(mo.plan.station)
                        if mo.plan.station == "WET-BNC":  # the run parks with the shutter open, then closes it (F5)
                            tool_w = next((n for n, at in locs_mo.items() if at == "FLANGE"), None)
                            hold = K.park_hold(mo.plan.segments[-1].wafer)
                            via_p, cp = cell.plan_transit(q_cur, hold, tool_w, mo.plan.segments[-1].wafer,
                                                          locs=locs_mo, own=("RCK", "WET-BNC"), lids=mo.lids,
                                                          from_station="WET-BNC", to_station="RCK")
                            sd_p = None
                            if shield_obj is not None and via_p:
                                sd_p = shield_obj.verify_and_select(
                                    [q_cur] + via_p, speed_class="free", tool=tool_w,
                                    wafer=mo.plan.segments[-1].wafer, vacuum_on=True, timing_model=timing_model,
                                    dry_run=True, path_name="WET exit to park (shutter open)",
                                    existing_check=cp, check_disk_weights=False, raise_on_hold=False,
                                )
                                shield_decisions.append(sd_p)
                            res["motions"].append(_motion("WET exit to park (shutter open)", cp, tilt_bound, sd_p))
                            if RANK[cp.status] > RANK[res["status"]]:
                                res["status"] = cp.status
                            q_cur, last = hold, "RCK"
                    sd_m = None
                    if shield_obj is not None and mo.plan.ok and mo.plan.segments:
                        pts_m = mo.plan.all_q()
                        if len(pts_m) >= 2:
                            seg0 = mo.plan.segments[0]
                            sd_m = shield_obj.verify_and_select(
                                pts_m, speed_class=seg0.speed if seg0.speed != "lead-in" else "corridor",
                                tool=tool_mo, wafer=any(sg.wafer for sg in mo.plan.segments), vacuum_on=True,
                                timing_model=timing_model, dry_run=True, path_name=mo.plan.name,
                                existing_check=c, check_disk_weights=False, raise_on_hold=False,
                            )
                            shield_decisions.append(sd_m)
                    res["motions"].append(_motion(mo.plan.name, c, tilt_bound, sd_m))
                    if RANK[c.status] > RANK[res["status"]]:
                        res["status"] = c.status
                t += sp.est_s
                res["est_s"] = round(sp.est_s, 1)
            if res["errors"]:
                res["status"] = "red"
            res["perf"] = perf.step_perf(res["motions"])
            if RANK[res["status"]] > RANK[worst]:
                worst = res["status"]
            out.append(res)
    finally:
        for ak, av in saved_arts.items():
            if cell.twin.articulation_values.get(ak) != av:
                cell.twin.set_articulation(ak, av)
        cell.twin.absent = saved_absent
    shield_summary = summarize_shield_decisions(shield_decisions, timing_name=timing_name)
    base_result = {"ok": worst == "ok", "status": worst, "steps": out, "est_total_s": round(t, 1),
                   "summary": perf.summary(out), "shield": shield_summary}
    if caching_active and cache_key is not None and env_fp is not None and timing_name == T.DEFAULT:
        delta_mc = {k: v for k, v in cell._motion_cache.items() if k not in known_mc}
        delta_legs = {k: v[known_legs.get(k, 0):] for k, v in cell.transit_store.items()
                      if len(v) > known_legs.get(k, 0)}
        cell.get_plan_cache().put(cache_key, env_fp, base_result, delta_mc, delta_legs)
    result = dict(base_result, timing=timing_name)
    result["cache"] = {
        "hit": False,
        "key": cache_key[:16] if cache_key else "",
        "source": "computed" if caching_active else "bypassed",
        "fingerprint": env_fp[:16] if env_fp else "",
    }
    return result


@dataclass
class RunState:
    run_id: str
    steps: list[dict]
    index: int = 0
    state: str = "Execute"
    error: dict | None = None
    results: list = field(default_factory=list)


class Engine:
    def __init__(self, cell, recorder: Recorder, on_error: str = "hold"):
        self.cell = cell
        self.rec = recorder
        self.on_error = on_error  # "hold" (operator decides) or "abort" (tests)
        self.current: RunState | None = None
        self._hold = False
        self._abort = False
        self.task: asyncio.Task | None = None
        # simulated cells record each run on the virtual clock for 3D playback (MCORE-261, trajectory.py)
        self.trajectory = TrajectoryRecorder(cell) if cell.clock.simulated else None
        cell.packml.listeners.append(self._on_state)
        cell.alarm_listeners.append(self._on_alarm)

    def _on_alarm(self, a) -> None:
        if self.current:
            self.rec.event(self.current.run_id, a.t, "alarm", {"code": a.code, "message": a.message,
                                                               "source": a.source})

    def _on_state(self, old: State, new: State, cause: str) -> None:
        self.cell.event("packml", {"from": old.value, "to": new.value, "cause": cause})
        if self.current:
            self.rec.event(self.current.run_id, self.cell.clock.now(), "packml",
                           {"from": old.value, "to": new.value, "cause": cause})

    # ---- PackML commands
    def reset(self) -> None:
        pk = self.cell.packml
        pk.command(Command.RESET)
        pk.state_complete()  # Resetting → Idle (devices answered at construction)

    def hold(self) -> None:
        self.cell.packml.command(Command.HOLD)
        self._hold = True

    def unhold(self) -> None:
        self.cell.packml.command(Command.UNHOLD)
        self._hold = False

    def abort(self) -> None:
        self._abort = True
        pk = self.cell.packml
        if pk.state not in (State.ABORTING, State.ABORTED):
            pk.command(Command.ABORT)
        self.cell.arm.stop()  # stop the current move now; the step fails and the run loop ends in Aborted
        if self.task is None or self.task.done():
            asyncio.get_running_loop().create_task(self._safe_state_and_aborted())

    async def _safe_state_and_aborted(self) -> None:
        await self.safe_state()
        if self.cell.packml.state is State.ABORTING:
            self.cell.packml.state_complete()

    def clear(self) -> None:
        self.cell.packml.command(Command.CLEAR)
        self.cell.packml.state_complete()

    async def safe_state(self) -> dict:
        """Abort to a safe state: stop the arm, stop both spindles (controlled), heater off, WET shutter closed and
        the FFU back to normal, coarse stage stopped. Hardware barriers stay as they are; nothing is overridden."""
        c = self.cell
        c.arm.stop()
        for t in list(c.station_tasks.values()):
            t.cancel()
        c.station_tasks.clear()
        done = {}
        for path, val in (("spin/0/rpm_set", 0), ("spin/1/rpm_set", 0), ("heater/1/setpoint_c", 0),
                          ("ffu/speed", {"on": True, "high": False})):
            try:
                done[path] = await c.iob.set(path, val)
            except DeviceError as e:
                done[path] = f"refused {e.code}"
        try:
            await c.iob.run_deferred("wet/shutter", action="close", timeout=5.0)
        except DeviceError as e:
            done["wet/shutter"] = f"refused {e.code}"
        c.event("safe_state", done)
        return done

    # ---- run
    def start(self, steps: list[dict], recipe: str = "sequence", version: str = "0", source_text: str = "",
              operator: str = "system", lot_d_mm: float = 100.0, slots: list[int] | None = None,
              run_id: str | None = None, start_index: int = 0, timing: str | None = None,
              plan: dict | None = None) -> RunState:
        """Start a run. `timing`: the arm timing (MCORE-261, default classic; unknown or unavailable names raise
        `timing.TimingError` before anything starts). `plan`: the dry-run result, kept in the run record so the
        performance read-out can show the estimate next to the virtual cycle time."""
        steps = validate_steps(steps)
        timing_model = T.get(timing)
        pk = self.cell.packml
        if pk.state is State.STOPPED:
            self.reset()
        if pk.state is not State.IDLE:
            raise TransitionError(f"start needs Idle (now {pk.state.value})")
        run_id = run_id or uuid.uuid4().hex[:12]
        self.cell.run_flags["lot_d_mm"] = lot_d_mm
        if start_index == 0:
            self.rec.start_run(run_id, recipe, version, hashlib.sha256(source_text.encode()).hexdigest(),
                               pk.mode.value, operator, self.cell.clock.simulated, lot_d_mm, slots or [], steps,
                               self.cell.clock.now())
        self.cell.arm.set_timing(timing_model.name)
        if start_index == 0 or "timing" not in self.rec.meta(run_id):
            self.rec.set_meta(run_id, "timing", timing_model.name)
        if plan is not None:
            self.rec.set_meta(run_id, "plan", {"status": plan.get("status"), "est_total_s": plan.get("est_total_s"),
                                               "summary": plan.get("summary")})
        self.current = RunState(run_id, steps, start_index)
        self._hold = self._abort = False
        if self.trajectory is not None:
            self.trajectory.start()
        pk.command(Command.START)
        pk.state_complete()  # Starting → Execute
        self.task = asyncio.get_running_loop().create_task(self._run())
        return self.current

    async def wait(self) -> RunState:
        if self.task:
            await self.task
        return self.current

    async def _run(self) -> None:
        c, rs, pk = self.cell, self.current, self.cell.packml
        async with c.clock.actor():
            while rs.index < len(rs.steps):
                if self._abort:
                    break
                if self._hold:
                    if pk.state is State.HOLDING:
                        pk.state_complete()  # Holding → Held
                    await c.clock.sleep(0.2)
                    continue
                if pk.state is State.UNHOLDING:
                    pk.state_complete()
                s = rs.steps[rs.index]
                ok = await self._step(rs.index, s)
                if ok:
                    self.rec.done(rs.run_id, rs.index, c.model.snapshot())
                    rs.index += 1
                elif self.on_error == "abort":
                    self._abort = True
                elif not self._abort:
                    self.hold()
            if self._abort:
                if pk.state not in (State.ABORTING, State.ABORTED):
                    pk.command(Command.ABORT)
                await self.safe_state()
                pk.state_complete()
                rs.state = "Aborted"
            else:
                # wait for station processes still running (a run ends with every station idle)
                for st in list(c.station_tasks):
                    await c.wait_station(st)
                pk.state_complete()          # Execute → Completing (Production) or Stopping (Manual/Maintenance)
                pk.state_complete()          # → Complete / Stopped
                rs.state = pk.state.value
            for p in c.process_log:
                self.rec.event(rs.run_id, p.get("t1", c.clock.now()), "process", p)
            c.process_log.clear()
            if self.trajectory is not None:
                frames = self.trajectory.stop()
                self.rec.put_frames(rs.run_id, frames)
                self.rec.set_meta(rs.run_id, "trajectory", {"frames": self.rec.frames_count(rs.run_id),
                                                            "fps": self.trajectory.fps})
            self.rec.end_run(rs.run_id, c.clock.now(), rs.state)

    async def _step(self, idx: int, s: dict) -> bool:
        c, rs = self.cell, self.current
        a = ACTIONS[s["action"]]
        t0 = c.clock.now()
        c.event("step", {"index": idx, "id": s["id"], "action": s["action"], "state": "start"})
        try:
            if c.packml.mode not in a.modes:
                raise StepError("ORC_MODE", f"{s['action']} not allowed in {c.packml.mode.value}")
            if getattr(c, "planner", None) is not None:  # twin checks and transit planning for this step off the loop (MCORE-248)
                await c.planner.prefetch(c, s)
            sp = a.plan(PlanCtx(c, shadow(c.model), c.packml.mode, c.run_flags.get("lot_d_mm", 100.0)), s["args"])
            if sp.errors:
                raise StepError("ORC_PLAN", "; ".join(sp.errors))
            c.motion_log = []   # every twin check of this step (station plans and transits) for the read-out
            for mo in sp.motions:  # the authoritative motion check, with or without a UI connected (SW-ORC-R27)
                chk = c.validate_plan(mo.plan, mo.lids, tool=mo.tool, locs=mo.locs)
                if not chk.ok:
                    raise StepError("ORC_MOTION", f"{mo.plan.name}: twin check {chk.status}", motion=chk.as_dict())
            refuse_if(await run_checks(c, ["safety_ok", "readback_ok"] + s["pre"], s["args"]))
            result = await a.run(c, s["args"])
            refuse_if(await run_checks(c, s["post"], s["args"]))
            wafer = s.get("wafer")
            motions = c.motion_log or []
            self.rec.step(rs.run_id, idx, s, wafer, t0, c.clock.now(), "done", result,
                          motion={"motions": motions, "perf": perf.step_perf(motions)})
            if result:
                self.rec.measurement(rs.run_id, c.clock.now(), wafer, s["action"], result)
            if s["action"] in ("prs_scan", "inspect", "scribe", "probe_test"):
                self.rec.image(rs.run_id, c.clock.now(), wafer, "cam-scope", c.cameras["cam-scope"].png())
            c.motion_log = None
            c.event("step", {"index": idx, "id": s["id"], "action": s["action"], "state": "done",
                             "t0": t0, "t1": c.clock.now(), "wafer": wafer})
            rs.results.append(result)
            return True
        except (StepError, DeviceError) as e:
            c.motion_log = None
            code = e.code
            msg = getattr(e, "message", None) or str(e)
            refs = [r.as_dict() for r in getattr(e, "refusals", [])]
            motion = getattr(e, "motion", None)
            c.alarm(code, f"step {idx} {s['action']}: {msg}", s["id"])
            rs.error = {"index": idx, "code": code, "message": msg, "refusals": refs, "motion": motion}
            self.rec.step(rs.run_id, idx, s, s.get("wafer"), t0, c.clock.now(), "refused", None, refs, motion)
            c.event("step", {"index": idx, "id": s["id"], "action": s["action"], "state": "refused", "code": code})
            return False

    # ---- resume (SW-ORC-R04)
    def resume_from_record(self, run_id: str) -> RunState:
        r = self.rec.run(run_id)
        if r is None:
            raise KeyError(run_id)
        steps = json.loads(r["steps_json"])
        snap = json.loads(r["model_json"]) if r["model_json"] else None
        if snap:
            restore_model(self.cell.model, snap)
        pk = self.cell.packml
        if pk.state is State.ABORTED:
            self.clear()
        return self.start(steps, r["recipe"], r["version"], lot_d_mm=r["lot_d_mm"], run_id=run_id,
                          start_index=int(r["last_done"]) + 1, timing=self.rec.meta(run_id).get("timing"))


def restore_model(model, snap: dict) -> None:
    from .model import Wafer, WaferState
    for t in snap["tools"]:
        model.tools[t["name"]].location = t["location"]
    model.wafers.clear()
    for w in snap["wafers"]:
        w = dict(w)
        w["state"] = WaferState(w["state"])
        w["offset_mm"] = tuple(w.get("offset_mm", (0, 0)))
        model.wafers[w["id"]] = Wafer(**w)
