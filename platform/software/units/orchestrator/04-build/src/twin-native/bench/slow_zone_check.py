"""Hand-off slow zones: timing cost, WET shutter window and the plan clearance margin on the station motions.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Coordinator decision 2026-12-21: hand-offs run in slow zones (<= 100 mm/s, the settle integral on below 0.12 rad/s,
a 1 s lead-in rest at the zone entry, all in the reference).

1. **Timing** (simulated cell, SW-ORC timing law), with the lead-in and without it (``poses.SLOW_ZONE_LEAD_IN``):
   - the WET pick and place hand-off: shutter window (target 12 s, guard 15 s) and duration;
   - ``actions.path_time`` of every station and tool plan, as the per-hand-off cost.
2. **Margin.** Every station hand-off plan (``wafer_path`` place / pick, ``tool_path`` couple / release) is
   validated in plan mode with the clearance table: slow-zone D on the slow segments, transit D on the free
   approach. The worst pair is reported.

    PYTHONPATH=<native build>:<orc> python bench/slow_zone_check.py --json bench/slow_zone_check.json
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

STATIONS = ("WET-BNC", "CTS-SPN", "CUR-HOT", "PRS-CHK", "WIO-PAL", "WIO-CAS")
TOOL_SPOTS = ("RCK:1", "RCK:2", "RCK:3", "RCK:4", "PRS-DCK")


def _plans(P):
    out = []
    for st in STATIONS:
        for kind in ("place", "pick"):
            out.append(("wafer", st, kind, P.wafer_path(st, kind, 1 if st == "WIO-CAS" else None)))
    for spot in TOOL_SPOTS:
        for kind in ("couple", "release"):
            out.append(("tool", spot, kind, P.tool_path(spot, kind)))
    return out


async def wet_timing(lead_in: bool) -> dict:
    from mcore_orc import poses as P
    from mcore_orc.actions import handoff
    from mcore_orc.cell import Cell
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin
    P.SLOW_ZONE_LEAD_IN = lead_in
    P.wafer_path.cache_clear()
    P.tool_path.cache_clear()
    res = {}
    for kind in ("pick", "place"):
        tw = Twin(exclusions=SIM_EXCLUSIONS)
        tw._plan_clear, tw._plan_clear_loaded = None, True   # timing only: the margin is checked in margins()
        c = await Cell.simulated(twin=tw)
        try:
            (w,) = c.model.load_cassette([1])
            c.model.move_wafer(w.id, "PADDLE")
            if kind == "pick":
                c.model.move_wafer(w.id, "WET-BNC")
            t0 = c.clock.now()
            out = await handoff(c, kind, "WET-BNC", None, w.id)
            res[kind] = {"shutter_window_s": out.get("shutter_window_s"), "band_plan_s": out.get("band_plan_s"),
                         "duration_s": round(c.clock.now() - t0, 2)}
        finally:
            await c.close()
    return res


def margins() -> list[dict]:
    """Every station / tool plan in plan mode with the table (lids open where a station has one)."""
    from mcore_orc import poses as P
    from mcore_orc.cell import LIDS, Cell
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin
    P.SLOW_ZONE_LEAD_IN = True
    P.wafer_path.cache_clear()
    P.tool_path.cache_clear()
    cell = asyncio.run(Cell.simulated(twin=Twin(exclusions=SIM_EXCLUSIONS)))
    assert cell.twin.plan_clearance() is not None, "no clearance table"
    lids = {st: 1.0 for st in LIDS}
    lids["WET-EXH.shutter"] = 1.0
    out = []
    for what, where, kind, plan in _plans(P):
        if not plan.ok:
            out.append({"plan": plan.name, "ok": False, "error": plan.error})
            continue
        base = {n: t.location for n, t in cell.model.tools.items()}
        if what == "wafer":
            locs, tool = None, "fork"
        else:
            # the tool change's own scene (poses.tool_path, cell.tool_change_phases): couple = flange empty and the
            # tool at the spot; release = the tool on the flange and the spot empty (the fork parked in RCK:5). Every
            # non-fork tool has the twin's docking-tool geometry, so the nozzle stands in at the PRS dock.
            at = "DOCK" if where == "PRS-DCK" else where
            locs = dict(base, fork="RCK:5")
            name = next((n for n, l in base.items() if l == at), None) or "nozzle"
            if kind == "couple":
                locs[name] = at
                tool = None
            else:
                locs[name] = "FLANGE"
                tool = name
        t0 = time.time()
        cell._motion_cache = {}
        r = cell.validate_plan(plan, lids, tool=tool, locs=locs)
        clr = [v for v in r.violations if v.b_part.startswith("plan clearance margin")]
        oth = [v for v in r.violations if not v.b_part.startswith("plan clearance margin")]
        worst = min(clr, key=lambda v: v.distance_mm - v.rule_mm) if clr else None
        out.append({"plan": plan.name, "ok": bool(r.ok), "status": r.status, "s": round(time.time() - t0, 1),
                    "clearance": [{"a": v.a, "b": v.b, "part": v.b_part, "distance_mm": v.distance_mm,
                                   "need_mm": v.rule_mm} for v in clr],
                    "other": [{"a": v.a, "b": v.b, "part": v.b_part, "distance_mm": v.distance_mm,
                               "rule_mm": v.rule_mm, "status": v.status} for v in oth],
                    "worst": None if worst is None else f"{worst.a}-{worst.b} {worst.distance_mm} < {worst.rule_mm}"})
    return out


def path_times() -> list[dict]:
    from mcore_orc import poses as P
    from mcore_orc.actions import path_time
    rows = []
    for lead in (False, True):
        P.SLOW_ZONE_LEAD_IN = lead
        P.wafer_path.cache_clear()
        P.tool_path.cache_clear()
        for what, where, kind, plan in _plans(P):
            if plan.ok:
                rows.append({"plan": plan.name, "lead_in": lead, "path_time_s": round(path_time(plan), 2)})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--no-margins", action="store_true", help="timing only (run it with the stored transits valid)")
    ap.add_argument("--only-margins", action="store_true", help="the margin part only, added to --json")
    a = ap.parse_args()
    from mcore_orc.paths import import_iob_sim
    import_iob_sim()   # the FW-IO simulator, as the tests' conftest does
    res = json.loads(a.json.read_text()) if a.json.exists() else {"plane_item": "MCORE-266"}
    if not a.only_margins:
        res.update(wet={"without_lead_in": asyncio.run(wet_timing(False)),
                        "with_lead_in": asyncio.run(wet_timing(True))}, path_time=path_times())
    if not a.no_margins:
        res["margins"] = margins()
    a.json.write_text(json.dumps(res, indent=1))
    print(json.dumps(res.get("wet"), indent=1))
    pt = {}
    for r in res.get("path_time", []):
        pt.setdefault(r["plan"], {})[r["lead_in"]] = r["path_time_s"]
    print("plan time without / with lead-in:", {k: (v.get(False), v.get(True)) for k, v in pt.items()})
    if "margins" in res:
        print("margins:", sum(m["ok"] for m in res["margins"]), "of", len(res["margins"]), "plans pass")
        for m in res["margins"]:
            if not m["ok"]:
                print("  ", m["plan"], m.get("worst"), [o["a"] + "-" + o["b"] for o in m.get("other", [])][:3])


if __name__ == "__main__":
    main()
