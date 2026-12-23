"""Re-teach the station hand-off plans in the twin to the plan clearance margin (MCORE-266, SW-ORC Q18).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Coordinator 2026-12-21: re-teach in the twin everything the slow zones do not cover, within the ICD hand-off
tolerance, with the clearance before and after.

**What is scored**, per station (``poses.wafer_path``, place and pick; WIO-CAS slots 1 and 5):
- the plan, validated in plan mode with the clearance table (the slow-zone D on its slow segments);
- its first and last poses checked alone at transit speed: a free transit arrives at the first one and leaves from
  the last one.

The objective is the summed shortfall (need minus distance) of every clearance miss, plus a large penalty for a
base-rule miss or a plan the IK cannot build.

**The search** is a coordinate descent over ``poses.TEACH``, with steps of 4, 2, 1 and 0.5 mm. It tries the first
point (the zone entry) first, then the approach points, then the seat. The seat is limited to
``TEACH_SEAT_MAX_MM`` (ICD-03 3.4: +-1.5 mm capture less the +-0.2 mm repeatability). It stops at zero shortfall.

    PYTHONPATH=<native build>:<orc> python bench/reteach.py --json bench/reteach.json [--station WET-BNC ...]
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
PARAMS = [("first", 0), ("first", 1), ("first", 2), ("approach", 0), ("approach", 1), ("approach", 2),
          ("seat", 0), ("seat", 1)]
BOUND = {"first": 25.0, "approach": 6.0}
BIG = 100.0


def plans_of(P, st):
    slots = (1, 5) if st == "WIO-CAS" else (None,)
    out = []
    for kind in ("place", "pick"):
        for s in slots:
            P.wafer_path.cache_clear()
            out.append(P.wafer_path(st, kind, s))
    return out


def score(cell, P, st, lids) -> tuple[float, list[dict]]:
    tw = cell.twin
    rows, total = [], 0.0
    try:
        plans = plans_of(P, st)
    except ValueError as e:      # a seat move beyond the ICD tolerance
        return BIG * 10, [{"error": str(e)}]
    for plan in plans:
        if not plan.ok:
            total += BIG
            rows.append({"plan": plan.name, "error": plan.error})
            continue
        cell._motion_cache = {}
        r = cell.validate_plan(plan, lids, tool="fork")
        miss = []
        for v in r.violations:
            if v.b_part.startswith("plan clearance margin"):
                short = v.rule_mm - v.distance_mm
                total += short
                miss.append({"a": v.a, "b": v.b, "part": v.b_part[22:-1], "distance_mm": v.distance_mm,
                             "need_mm": v.rule_mm})
            else:
                total += BIG
                miss.append({"a": v.a, "b": v.b, "part": v.b_part, "distance_mm": v.distance_mm, "rule_mm": v.rule_mm,
                             "base": True})
        # the first and last poses at transit speed (a free transit arrives / leaves there)
        for name, q, w in (("first", plan.segments[0].q[0], plan.segments[0].wafer),
                           ("last", plan.segments[-1].q[-1], plan.segments[-1].wafer)):
            tw._tilt_plan += 1
            try:
                rr = tw.check_path([q, q], "fork", w, (P.twin_station(st),))
            finally:
                tw._tilt_plan -= 1
            for v in rr.violations:
                if v.b_part.startswith("plan clearance margin"):
                    short = v.rule_mm - v.distance_mm
                    total += short
                    miss.append({"pose": name, "a": v.a, "b": v.b, "part": v.b_part[22:-1],
                                 "distance_mm": v.distance_mm, "need_mm": v.rule_mm})
        rows.append({"plan": plan.name, "misses": miss})
    return round(total, 4), rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--station", action="append", default=None)
    ap.add_argument("--max-evals", type=int, default=120)
    a = ap.parse_args()
    from mcore_orc import poses as P
    from mcore_orc.cell import LIDS, Cell
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.paths import import_iob_sim
    from mcore_orc.twin.validator import Twin
    import_iob_sim()
    cell = asyncio.run(Cell.simulated(twin=Twin(exclusions=SIM_EXCLUSIONS)))
    assert cell.twin.plan_clearance() is not None, "no clearance table"
    lids = {s_: 1.0 for s_ in LIDS}
    lids["WET-EXH.shutter"] = 1.0
    res = json.loads(a.json.read_text()) if a.json.exists() else {}
    for st in a.station or STATIONS:
        t0 = time.time()
        P.TEACH.pop(st, None)
        base, before = score(cell, P, st, lids)
        teach = {"first": [0.0, 0.0, 0.0], "approach": [0.0, 0.0, 0.0], "seat": [0.0, 0.0]}
        best, evals = base, 1
        for step in (4.0, 2.0, 1.0, 0.5):
            improved = True
            while improved and best > 0 and evals < a.max_evals:
                improved = False
                for key, i in PARAMS:
                    if key == "seat" and step > 1.0:
                        continue
                    for sgn in (1.0, -1.0):
                        trial = {k: list(v) for k, v in teach.items()}
                        trial[key][i] = round(trial[key][i] + sgn * step, 3)
                        if key in BOUND and abs(trial[key][i]) > BOUND[key]:
                            continue
                        if key == "seat" and (trial["seat"][0] ** 2 + trial["seat"][1] ** 2) ** 0.5 > \
                                P.TEACH_SEAT_MAX_MM + 1e-9:
                            continue
                        P.TEACH[st] = trial
                        sc, _ = score(cell, P, st, lids)
                        evals += 1
                        if sc < best - 1e-6:
                            best, teach, improved = sc, trial, True
                            break
                    if improved or best <= 0:
                        break
        P.TEACH[st] = teach
        after_score, after = score(cell, P, st, lids)
        res[st] = {"teach": teach, "shortfall_before_mm": base, "shortfall_after_mm": after_score,
                   "before": before, "after": after, "evals": evals, "s": round(time.time() - t0, 1)}
        P.TEACH.pop(st, None)
        a.json.write_text(json.dumps(res, indent=1))
        print(f"{st}: shortfall {base} -> {after_score} mm with {teach} ({evals} evals, {time.time() - t0:.0f} s)",
              flush=True)


if __name__ == "__main__":
    main()
