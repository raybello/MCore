"""`mcore-orc` command line.

    mcore-orc serve --sim [--host 0.0.0.0 --port 8000 --speed 1]   the engine + API (simulated cell)
    mcore-orc run --recipe e2e-smoke --slots 1 [--gantt out.png]     one simulated run, report and timeline
                  --timing classic  --report perf.json            optional: arm timing; performance read-out as JSON
    mcore-orc plan --recipe tv1 --slots 1,2 --timing classic         dry run, per-step status and read-out
    mcore-orc timings                                                the arm timings (classic = default)
    mcore-orc add-user NAME ROLE                                     write data/users.yaml (asks for the password)
    mcore-orc plan-transits --recipe tv1 --slots 1,2                 plan free transits once and store them
"""
from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import math
import os
import sys
from pathlib import Path

SIM_EXCLUSIONS: tuple[str, ...] = ()  # none: the simulated cell runs the strict (real-cell) twin. F10 closed by the
# ARM-INT park cradle (MCORE-240); F9, F11 by layout E (ADR-0023, MCORE-38); F3 by the ARM-WEE fork in the twin


def _opt_in_policy(
    *,
    enable: bool = False,
    allow_candidate: bool = False,
    model_id: str | None = None,
    simulated: bool = True,
    dry_run: bool = False,
) -> None:
    """Opt-in registration of the verified pure-NumPy RL policy (MCORE-269; classic stays default)."""
    env_enable = os.environ.get("MCORE_ORC_ENABLE_RL_POLICY", "").strip().lower() in ("1", "true", "yes")
    env_cand = os.environ.get("MCORE_ORC_ALLOW_CANDIDATE_POLICY", "").strip().lower() in ("1", "true", "yes")
    env_model = os.environ.get("MCORE_ORC_POLICY_MODEL", "").strip() or None
    if not (enable or env_enable):
        return
    from .policy_loader import load_registered_policy

    res = load_registered_policy(
        model_id=model_id or env_model,
        simulated=simulated,
        dry_run=dry_run,
        allow_candidate_in_sim=bool(allow_candidate or env_cand),
        register=True,
    )
    if not res.loaded:
        print(f"mcore-orc: RL policy refused ({res.reason_code}): {res.detail}", file=sys.stderr, flush=True)
    else:
        print(f"mcore-orc: RL policy opted in: {res.model_id} (stage={res.stage}; default stays classic)", flush=True)


async def _sim_cell(speed: float = math.inf, exclusions=SIM_EXCLUSIONS, cameras: dict | None = None):
    from .cell import Cell
    return await Cell.simulated(speed=speed, twin_exclusions=tuple(exclusions), cameras=cameras)


async def simulate(recipe: str, slots: list[int], data: Path, d_mm: float = 100.0, speed: float = math.inf,
                   exclusions=SIM_EXCLUSIONS, save_transits: bool = False, timing: str | None = None) -> dict:
    """One simulated run: dry run, run on the virtual clock, and the performance read-out (MCORE-261)."""
    from .engine import Engine, dry_run
    from .performance import run_performance
    from .recipes_lib import load_recipe, schedule
    from .record import Recorder
    from .timing import get as get_timing

    get_timing(timing)   # an unknown or unavailable timing is refused before the cell starts
    cell = await _sim_cell(speed, exclusions)
    try:
        r = load_recipe(recipe)
        cell.model.load_cassette(slots)
        steps = schedule(r, slots, cell, d_mm)
        plan = dry_run(cell, steps, lot_d_mm=d_mm, timing=timing)
        rec = Recorder(data)
        eng = Engine(cell, rec, on_error="abort")
        eng.start(steps, r.name, r.version, r.text, "cli", d_mm, slots, timing=timing, plan=plan)
        rs = await eng.wait()
        pr = run_performance(rec, rs.run_id)
        out = {"run_id": rs.run_id, "state": rs.state, "steps_done": rs.index, "steps": len(steps),
               "virtual_s": round(cell.clock.now(), 1), "cycle_s": pr["cycle_s"], "timing": pr["timing"],
               "error": rs.error, "plan_status": plan["status"],
               "plan_est_s": plan["est_total_s"], "alarms": [(a.code, a.message) for a in cell.alarms],
               "warnings": cell.twin.geo.warnings, "summary": pr["summary"],
               "frames": pr["trajectory"]["frames"], "performance": pr}
        rec.close()
        if save_transits and cell.transit_store_dirty:
            cell.save_transits()
        return out
    finally:
        await cell.close()


def _perf_cols(p: dict | None) -> str:
    """`min clearance (slack) pair | tilt / bound` for the console read-out."""
    if not p:
        return "-"
    m = p.get("min_clearance")
    c = (f"tightest {m['distance_mm']:6.2f} mm (rule {m['rule_mm']:g}, slack {m['slack_mm']:+.2f}) {m['a']}~{m['b']}"
         if m else "tightest -")
    t = f" | tilt {p['tilt_deg']:.1f}/{p['tilt_bound_deg']:g} deg" if p.get("tilt_deg") is not None else ""
    return c + t + (f" | amber {p['amber']}" if p.get("amber") else "") + (f" | red {p['red']}" if p.get("red") else "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mcore-orc", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--sim", action="store_true", required=True, help="simulated cell (the real cell is 04-build)")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--speed", type=float, default=1.0)
    s.add_argument("--data", default="data")
    s.add_argument("--ui-dir", default="", help="serve the SW-UI web build (operator-ui app dist/) at /")
    s.add_argument("--isaac-cameras", default="", metavar="HOST:PORT",
                   help="live cam-scope/cam-up/cam-spare frames from the Isaac Sim bridge (isaac-rl camera_bridge.py) "
                        "on this TCP endpoint instead of the synthetic CameraSim (MCORE-270)")
    for sub_p in (s,):
        sub_p.add_argument("--enable-rl-policy", action="store_true",
                           help="opt in to loading the registry-verified pure-NumPy rl-policy timing (classic stays default)")
        sub_p.add_argument("--allow-candidate-policy", action="store_true",
                           help="explicitly permit a stage=candidate model in simulation / dry-run (forbidden on hardware)")
        sub_p.add_argument("--policy-model", default="", help="registered model ID (default: active production or candidate)")
    tp = sub.add_parser("timings")
    tp.add_argument("--enable-rl-policy", action="store_true")
    tp.add_argument("--allow-candidate-policy", action="store_true")
    tp.add_argument("--policy-model", default="")
    for name in ("run", "plan", "plan-transits"):
        p = sub.add_parser(name)
        p.add_argument("--timing", default=None, help="arm timing (default classic; `mcore-orc timings` lists them)")
        p.add_argument("--enable-rl-policy", action="store_true",
                       help="opt in to loading the registry-verified pure-NumPy rl-policy timing")
        p.add_argument("--allow-candidate-policy", action="store_true",
                       help="explicitly permit a stage=candidate model in simulation / dry-run")
        p.add_argument("--policy-model", default="")
        p.add_argument("--report", default="", help="write the performance read-out (JSON) to this file")
        p.add_argument("--recipe", default="e2e-smoke")
        p.add_argument("--slots", default="1")
        p.add_argument("--wafer-d", type=float, default=100.0)
        p.add_argument("--data", default="data")
        p.add_argument("--gantt", default="")
        p.add_argument("--no-cache", action="store_true", help="force dry-run recomputation (bypass plan cache)")
    u = sub.add_parser("add-user")
    u.add_argument("name")
    u.add_argument("role", choices=["viewer", "operator", "engineer"])
    u.add_argument("--data", default="data")
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        import uvicorn

        from .api import create_app
        _opt_in_policy(
            enable=a.enable_rl_policy,
            allow_candidate=a.allow_candidate_policy,
            model_id=a.policy_model or None,
            simulated=bool(a.sim),
        )
        hub = None
        if a.isaac_cameras:
            from .devices.isaac_camera import FrameHub, isaac_cameras, parse_endpoint
            host, port = parse_endpoint(a.isaac_cameras)
            hub = FrameHub(host, port).start()
            print(f"mcore-orc: Isaac Sim camera hub on {host}:{hub.port}", flush=True)
        app = create_app(lambda: _sim_cell(a.speed, cameras=isaac_cameras(hub) if hub else None), Path(a.data),
                         ui_dir=Path(a.ui_dir) if a.ui_dir else None, camera_hub=hub)
        try:
            # No per-message deflate: camera frames (/ws/camera) are noisy and do not compress; deflating a 0.4 MB
            # frame cost ~40 ms per frame and broke the < 50 ms glass-to-UI budget (MCORE-270). State frames are a
            # few kB at 30-60 Hz, so the cell LAN does not need compression either.
            uvicorn.run(app, host=a.host, port=a.port, ws_per_message_deflate=False)
        finally:
            if hub is not None:
                hub.close()
        return 0
    if a.cmd == "add-user":
        from .auth import Auth
        Path(a.data).mkdir(parents=True, exist_ok=True)
        pw = getpass.getpass("password: ")
        Auth.write_user(Path(a.data) / "users.yaml", a.name, pw, a.role)
        return 0
    if a.cmd == "timings":
        _opt_in_policy(
            enable=a.enable_rl_policy,
            allow_candidate=a.allow_candidate_policy,
            model_id=a.policy_model or None,
            simulated=True,
            dry_run=True,
        )
        from .timing import catalogue
        for t in catalogue():
            print(f"{t['name']:12s} {'available' if t['available'] else 'unavailable':12s}"
                  f"{'default  ' if t['default'] else '         '}{t['description']}")
        return 0
    _opt_in_policy(
        enable=getattr(a, "enable_rl_policy", False),
        allow_candidate=getattr(a, "allow_candidate_policy", False),
        model_id=getattr(a, "policy_model", "") or None,
        simulated=True,
        dry_run=a.cmd == "plan",
    )
    from .timing import TimingError
    from .timing import get as get_timing
    try:
        get_timing(a.timing)
    except TimingError as e:
        print(f"mcore-orc: {e}; valid: {', '.join(e.valid)}", file=sys.stderr)
        return 2
    slots = [int(x) for x in a.slots.split(",")]
    if a.cmd == "plan":
        async def go():
            from .engine import dry_run
            from .plan_cache import PlanCache
            from .recipes_lib import load_recipe, schedule
            cell = await _sim_cell()
            cell.plan_cache = PlanCache(Path(a.data) / "plan_cache")
            try:
                r = load_recipe(a.recipe)
                cell.model.load_cassette(slots)
                steps = schedule(r, slots, cell, a.wafer_d)
                rmeta = {"name": r.name, "version": r.version, "sha256": r.sha256, "slots": list(slots)}
                return dry_run(cell, steps, lot_d_mm=a.wafer_d, force_recompute=a.no_cache, recipe_meta=rmeta,
                               timing=a.timing)
            finally:
                await cell.close()
        d = asyncio.run(go())
        for st in d["steps"]:
            print(f"{st['index']:3d} {st['id']:28s} {st['status']:5s} {st.get('est_s', 0):7.1f} s  "
                  f"{_perf_cols(st.get('perf'))}  {'; '.join(st['errors'])}")
        cinfo = d.get("cache") or {}
        ctag = f" (cache {cinfo.get('source', 'miss')})" if cinfo else ""
        print(f"status {d['status']}, timing {d['timing']}, estimated {d['est_total_s'] / 60:.1f} min{ctag}")
        if a.report:
            Path(a.report).write_text(json.dumps(d, indent=1, default=str))
        return 0 if d["ok"] else 1
    out = asyncio.run(simulate(a.recipe, slots, Path(a.data), a.wafer_d, save_transits=a.cmd == "plan-transits",
                               timing=a.timing))
    perf_out = out.pop("performance")
    for st in perf_out["steps"]:
        print(f"{st['index']:3d} {st['id']:28s} {st['status']:5s} {st['t0']:8.1f} {st['duration_s']:7.1f} s  "
              f"{_perf_cols(st['perf'])}")
    print(json.dumps({k: v for k, v in out.items() if k != "alarms"}, indent=1, default=str))
    if a.report:
        Path(a.report).write_text(json.dumps(perf_out, indent=1, default=str))
    if a.gantt:
        from .timeline import gantt
        gantt(Path(a.data), out["run_id"], Path(a.gantt))
    return 0 if out["state"] == "Complete" else 1


if __name__ == "__main__":
    sys.exit(main())
