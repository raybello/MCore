"""Planning in its own process (MCORE-248): the dry run, `/plan` and the transit planner (RRT) never share a core
or the GIL with the control loop.

The control loop (station poll every 0.2 s, FW-IO watchdog ping at least every 1.0 s, ICD-06 6.3) runs on the asyncio
loop of the main process. A dry run in a worker thread of the same interpreter starved it: the GIL hands the loop a
5 ms slice at a time, so a poll of eight requests waited seconds on a loaded machine (system requirements 2.1,
`ORC_READBACK ... ORC_TIMEOUT get heater/1/lid`). Here the planning runs in a child process with its own twin, at a
lower priority (nice +5).

The child is a planning-only `Cell` (no devices) with the same twin exclusions and checker. Each job carries a
snapshot of what planning reads from the live cell (model, mode, arm pose, last station, run flags, stored transits)
and returns its result together with the twin checks it computed (the motion cache entries and new stored transit
legs). The parent merges those into the live cell, exactly as an in-process dry run fills them; the checker, its
inputs and its cache keys are the same, so a run after a dry run hits the same cache it did before.

`prefetch(cell, step)` does the same for one step of a running sequence: the twin checks that step will need
(including any RRT transit) are computed in the child before the step runs, so the run never plans on the loop. A
check the prefetch did not cover is still computed in the run itself (same result, only slower).
"""
from __future__ import annotations

import asyncio
import logging
import multiprocessing as mp
import os
import time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from typing import Any

from . import kinematics as K

log = logging.getLogger("mcore_orc.planproc")

ENV = "MCORE_ORC_PLAN_PROCESS"  # "0": dry runs in a worker thread of the main process (the old behaviour)
NICE = 5


def enabled() -> bool:
    return os.environ.get(ENV, "1") != "0"


# ---------------------------------------------------------------------------------------------------------- child
_CELL = None


class _Arm:
    """The arm as planning sees it: the pose the snapshot says it is in."""

    def __init__(self):
        self.q = list(K.PARK_DEG)

    def state(self):
        from types import SimpleNamespace
        return SimpleNamespace(q_deg=list(self.q))


def _init(exclusions: tuple[str, ...], nice: int, cache_dir: str | None = None,
          policy_opt_in: dict | None = None) -> None:
    global _CELL
    if nice:
        try:
            os.nice(nice)
        except OSError:  # pragma: no cover - not permitted: run at the parent's priority
            pass
    from pathlib import Path

    from .cell import Cell
    from .plan_cache import PlanCache, default_cache_dir
    from .twin.validator import Twin

    if policy_opt_in and policy_opt_in.get("enable"):
        from .policy_loader import load_registered_policy
        load_registered_policy(
            model_id=policy_opt_in.get("model_id"),
            simulated=bool(policy_opt_in.get("simulated", True)),
            dry_run=True,
            allow_candidate_in_sim=bool(policy_opt_in.get("allow_candidate", False)),
            register=True,
        )
    cdir = Path(cache_dir) if cache_dir else default_cache_dir()
    _CELL = Cell(clock=None, iob=None, mcb_a=None, mcb_b=None, mcb_c=None, tmb=None, arm=_Arm(),
                 twin=Twin(exclusions=exclusions), plan_cache=PlanCache(cdir))


@dataclass
class Snapshot:
    model: Any
    mode: Any
    q_deg: list
    last_station: str
    run_flags: dict
    transit_store: dict


def _ready() -> dict:
    return {"pid": os.getpid(), "checker": getattr(_CELL.twin, "checker", "python")}


def _job(kind: str, snap: Snapshot, payload: dict):
    from .engine import SequenceError, dry_run

    cell = _CELL
    cell.model = snap.model
    cell.packml.mode = snap.mode
    cell.arm.q = list(snap.q_deg)
    cell.last_station = snap.last_station
    cell.run_flags = dict(snap.run_flags)
    cell.transit_store = {k: list(v) for k, v in snap.transit_store.items()}
    known = set(cell._motion_cache)
    n_legs = {k: len(v) for k, v in cell.transit_store.items()}
    t0 = time.process_time()
    out: dict = {}
    try:
        if kind == "plan":
            steps = payload.get("steps") or []
            model = None
            recipe_meta = None
            if payload.get("recipe") is not None:
                from .actions import shadow
                from .recipes_lib import schedule
                rec = payload["recipe"]
                model = shadow(cell.model)
                if not model.wafers:
                    model.load_cassette(payload["slots"])
                steps = schedule(rec, payload["slots"], cell, payload["d_mm"])
                recipe_meta = {"name": rec.name, "version": rec.version, "sha256": rec.sha256,
                               "slots": list(payload["slots"])}
            out["result"] = dry_run(cell, steps, mode=snap.mode, lot_d_mm=payload["d_mm"], model=model,
                                    force_recompute=bool(payload.get("force_recompute", False)),
                                    recipe_meta=recipe_meta, timing=payload.get("timing"))
        elif kind == "prefetch":
            dry_run(cell, [payload["step"]], mode=snap.mode, lot_d_mm=payload["d_mm"])
    except SequenceError as e:  # its constructor takes the error list: send the list, not the exception
        out["sequence_errors"] = e.errors
    out["cache"] = {k: v for k, v in cell._motion_cache.items() if k not in known}
    out["legs"] = {k: v[n_legs.get(k, 0):] for k, v in cell.transit_store.items() if len(v) > n_legs.get(k, 0)}
    out["cpu_s"] = time.process_time() - t0
    return out


# --------------------------------------------------------------------------------------------------------- parent
class PlanProcess:
    """One planning child per cell. Jobs run one at a time (the twin has one user)."""

    def __init__(self, exclusions: tuple[str, ...], nice: int = NICE, cache_dir: Any = None,
                 policy_opt_in: dict | None = None):
        self.exclusions = tuple(exclusions)
        self.nice = nice
        self.cache_dir = str(cache_dir) if cache_dir is not None else None
        self.policy_opt_in = dict(policy_opt_in) if policy_opt_in else None
        self.pool: ProcessPoolExecutor | None = None
        self.lock = asyncio.Lock()
        self.info: dict = {}
        self.jobs = 0

    def _pool(self) -> ProcessPoolExecutor:
        if self.pool is None:
            self.pool = ProcessPoolExecutor(1, mp_context=mp.get_context("spawn"), initializer=_init,
                                            initargs=(self.exclusions, self.nice, self.cache_dir, self.policy_opt_in))
        return self.pool

    async def start(self) -> dict:
        """Start the child and build its twin (seconds); later jobs reuse it and its caches."""
        self.info = await asyncio.get_running_loop().run_in_executor(self._pool(), _ready)
        return self.info

    @staticmethod
    def snapshot(cell) -> Snapshot:
        return Snapshot(cell.model, cell.packml.mode, list(cell.arm.state().q_deg), cell.last_station,
                        dict(cell.run_flags), cell.transit_store)

    async def _run(self, cell, kind: str, payload: dict) -> dict:
        from .engine import SequenceError

        snap = self.snapshot(cell)
        async with self.lock:
            try:
                out = await asyncio.get_running_loop().run_in_executor(self._pool(), _job, kind, snap, payload)
            except BrokenProcessPool:
                self.pool = None  # a new child on the next job
                raise
        self.jobs += 1
        cell._motion_cache.update(out["cache"])
        for ctx, legs in out["legs"].items():
            have = cell.transit_store.setdefault(ctx, [])
            have.extend(leg for leg in legs if leg not in have)
            cell.transit_store_dirty = True
        if "sequence_errors" in out:
            raise SequenceError(out["sequence_errors"])
        return out

    async def plan(self, cell, recipe=None, slots=None, steps=None, d_mm: float = 100.0,
                   force_recompute: bool = False, timing: str | None = None) -> dict:
        """`dry_run` of a recipe (scheduled on a shadow model with the cassette loaded) or of a step list."""
        out = await self._run(cell, "plan", {"recipe": recipe, "slots": slots or [], "steps": steps, "d_mm": d_mm,
                                             "force_recompute": force_recompute, "timing": timing})
        return out["result"]

    async def prefetch(self, cell, step: dict) -> None:
        """Compute the twin checks one step needs, off the loop. Never raises: on any failure the step computes them
        itself, as without a planning process."""
        try:
            await self._run(cell, "prefetch", {"step": step, "d_mm": cell.run_flags.get("lot_d_mm", 100.0)})
        except Exception as e:  # noqa: BLE001 - prefetch is an optimisation; the run still checks every motion
            log.warning("plan prefetch of %s failed: %s", step.get("id"), e)

    def close(self) -> None:
        if self.pool is not None:
            procs = list(getattr(self.pool, "_processes", {}).values())
            self.pool.shutdown(wait=False, cancel_futures=True)
            for p in procs:  # a dry run still running is abandoned, not waited for
                if p.is_alive():
                    p.terminate()
            self.pool = None
