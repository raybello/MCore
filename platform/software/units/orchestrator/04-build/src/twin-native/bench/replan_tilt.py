"""Re-plan the stored wafer transits that break the planner's paddle-tilt margin, then dry-run every recipe (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

SW-ORC design Q15: ``Cell.plan_transit`` accepted direct and lift / retract / swing candidates at the 30 deg tilt
rule; only ``Twin.pose_ok`` (RRT, shortcut) kept ``TILT_PLAN_MARGIN_DEG``. The fix runs every check of a plan in
plan mode (bound - margin on dense samples). This tool:

1. measures every stored wafer-on-fork leg of ``twin/data/transits.json`` on dense samples
   (``Twin.TILT_PLAN_DENSE_DEG``);
2. re-plans each leg above bound - margin with the fixed planner in the leg's stored context (``Cell._plan_leg``),
   with the time per leg, and with ``--write`` stores the result in ``transits.json``;
3. dry-runs every recipe (one wafer, slot 1) with the new store: the ``plan_transit`` calls, failures and planning
   time (what a recipe needs at run time).

    PYTHONPATH=<native build> python bench/replan_tilt.py --json bench/replan_tilt.json [--write]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def _max_tilt(tw, path) -> float:
    from mcore_orc.twin.validator import dense_samples
    return max(tw.paddle_tilt_deg(q) for q in dense_samples(path, tw.TILT_PLAN_DENSE_DEG))


def replan_store(cell, write: bool) -> dict:
    tw = cell.twin
    lim = tw.tilt_bound_deg() - tw.TILT_PLAN_MARGIN_DEG
    legs_out = []
    for ctx in list(cell.transit_store):
        tool, wafer, locs, _excl, own, lids = json.loads(ctx)
        if not (wafer and tool == "fork"):
            continue
        for qa, qb, path in list(cell.transit_store[ctx]):
            t_old = _max_tilt(tw, [qa] + path)
            row = {"tool": tool, "own": own, "lids": lids, "q0": qa, "q1": qb, "tilt_deg": round(t_old, 3),
                   "over": t_old > lim}
            if t_old > lim:
                cell.transit_store[ctx] = [x for x in cell.transit_store[ctx] if x[0] != qa or x[1] != qb]
                cell._set_scene(dict(locs), dict(lids))
                t0 = time.time()
                tw._tilt_plan += 1
                try:
                    new, r = cell._plan_leg(list(qa), list(qb), tool, True, dict(locs), tuple(own), dict(lids))
                finally:
                    tw._tilt_plan -= 1
                row.update(replan_s=round(time.time() - t0, 2), ok=bool(r.ok),
                           new_tilt_deg=round(_max_tilt(tw, [qa] + new), 3) if r.ok else None,
                           new_waypoints=len(new) if r.ok else None, status=r.status)
                if not r.ok:   # keep the old leg (it still passes the 30 deg rule) and report
                    cell.transit_store.setdefault(ctx, []).append([qa, qb, path])
            legs_out.append(row)
    if write:
        cell.save_transits()
    over = [x for x in legs_out if x["over"]]
    return {"tilt_limit_deg": lim, "wafer_legs": len(legs_out), "over_limit": len(over),
            "replanned_ok": sum(bool(x.get("ok")) for x in over), "legs": legs_out,
            "replan_s_total": round(sum(x.get("replan_s", 0.0) for x in over), 1)}


def dry_run_recipes() -> dict:
    from mcore_orc.cell import Cell
    from mcore_orc.engine import dry_run
    from mcore_orc.recipes_lib import list_recipes, load_recipe, schedule
    from policy_eval import _twin
    out = []
    for r in list_recipes():
        cell = asyncio.run(Cell.simulated(twin=_twin()))
        orig = cell.plan_transit
        st = {"calls": 0, "fail": 0, "s": 0.0, "max_tilt": 0.0}

        def rec(q_from, q_to, tool, wafer, locs=None, own=(), lids=None, from_station=None, to_station=None,
                _orig=orig, _st=st, _cell=cell):
            t0 = time.time()
            path, chk = _orig(q_from, q_to, tool, wafer, locs, own, lids, from_station, to_station)
            _st["calls"] += 1
            _st["s"] += time.time() - t0
            _st["fail"] += not chk.ok
            if wafer and tool == "fork" and chk.ok:
                _st["max_tilt"] = max(_st["max_tilt"], _max_tilt(_cell.twin, [list(q_from)] + path))
            return path, chk
        cell.plan_transit = rec
        t0 = time.time()
        err = None
        try:
            cell.model.load_cassette([1])
            steps = schedule(load_recipe(r["name"]), [1], cell, 100.0)
            dry_run(cell, steps, lot_d_mm=100.0, use_cache=False)
        except Exception as e:  # noqa: BLE001 - reported per recipe
            err = f"{type(e).__name__}: {e}"[:300]
        out.append({"recipe": r["name"], "plan_transit_calls": st["calls"], "failed": st["fail"],
                    "plan_s": round(st["s"], 1), "wall_s": round(time.time() - t0, 1),
                    "max_wafer_tilt_deg": round(st["max_tilt"], 3), "error": err})
    return {"recipes": out, "failed_calls": sum(x["failed"] for x in out),
            "errors": sum(x["error"] is not None for x in out)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--write", action="store_true", help="store the re-planned legs in transits.json")
    ap.add_argument("--no-recipes", action="store_true")
    a = ap.parse_args()
    from mcore_orc.cell import Cell
    from policy_eval import _twin
    cell = asyncio.run(Cell.simulated(twin=_twin()))
    res = {"plane_item": "MCORE-266", "store": replan_store(cell, a.write)}
    if not a.no_recipes:
        res["recipes"] = dry_run_recipes()
    a.json.write_text(json.dumps(res, indent=1))
    s = res["store"]
    print(json.dumps({k: v for k, v in s.items() if k != "legs"} | ({"recipes": {k: v for k, v in res["recipes"].items()
                                                                                if k != "recipes"}}
                                                                    if "recipes" in res else {}), indent=1))


if __name__ == "__main__":
    main()
