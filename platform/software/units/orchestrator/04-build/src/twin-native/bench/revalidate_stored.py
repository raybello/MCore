"""Re-validate every stored plan and transit with the MCORE-266 Step 0b twin (Python and native).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

* every taught hand-off plan (`poses.wafer_path`, place and pick, lids as `actions.LID_OPEN`, PRS-CHK with the dock
  empty) and every tool plan (`poses.tool_path`, couple and release at RCK:2-5 and PRS-DCK) through
  `Cell.validate_plan`, as the engine checks a step: before (the whole plan in its starting state, the pre-Step-0b
  behaviour) and after (the scene follows the tool change at the dock segment);
* every stored transit leg of `twin/data/transits.json` (`check_path` of the whole leg in its stored context).

    PYTHONPATH=<native build> python bench/revalidate_stored.py --json bench/revalidate_stored.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

from mcore_orc import poses as P
from mcore_orc.actions import LID_OPEN
from mcore_orc.cell import LIDS, TRANSITS, Cell, geometry_hash
from mcore_orc.twin.validator import Twin

PARKED = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
TOOLS = [("RCK:5", "fork"), ("RCK:2", "probe"), ("RCK:3", "dispense"), ("RCK:4", "nozzle"), ("PRS-DCK", "scribe")]


def plans():
    """(plan, lids as validate_plan takes them, tool, locs)."""
    out = []
    held = dict(PARKED, fork="FLANGE")
    for st in P.handoffs():
        for kind in ("place", "pick"):
            try:
                plan = P.wafer_path(st, kind)
            except Exception:  # noqa: BLE001, S112 - a station without that hand-off
                continue
            locs = dict(held, scribe="RCK:1") if st == "PRS-CHK" else held
            out.append((plan, LID_OPEN.get(st, {}), "fork", locs))
    for where, tool in TOOLS:
        at = "DOCK" if where == "PRS-DCK" else where
        out.append((P.tool_path(where, "couple"), {}, None, dict(PARKED)))
        rel = {n: ("FLANGE" if n == tool else loc) for n, loc in PARKED.items()}
        assert rel[tool] == "FLANGE" and at
        out.append((P.tool_path(where, "release"), {}, tool, rel))
    return out


def plain(plan):
    return P.PathPlan("plain " + plan.name, plan.station, plan.tool, list(plan.segments))


def worst(r):
    if not r.violations:
        return None
    v = min(r.violations, key=lambda p: p.distance_mm - (p.rule_mm if p.rule_mm > -1e8 else 0))
    return [v.a, v.b, v.b_part, v.distance_mm, v.rule_mm]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=Path(__file__).with_name("revalidate_stored.json"))
    a = ap.parse_args()
    t0 = time.time()
    out = {"plane_item": "MCORE-266", "geometry": geometry_hash(), "plans": [], "transits": []}
    stored = json.loads(TRANSITS.read_text())
    out["transits_geometry"] = stored["geometry"]
    for checker in ("python", "native"):
        tw = Twin(checker=checker)
        for plan, lids, tool, locs in plans():
            cell = SimpleNamespace(twin=tw, _motion_cache={}, model=None)
            row = {"checker": checker, "plan": plan.name, "ok_plan": plan.ok}
            if plan.ok:
                before = Cell.validate_plan(cell, plain(plan), lids, tool=tool, locs=locs)
                after = Cell.validate_plan(cell, plan, lids, tool=tool, locs=locs)
                row.update(before=before.status, after=after.status, worst_after=worst(after),
                           min_after=min((p.distance_mm - p.rule_mm for p in after.min_by_pair
                                          if p.rule_mm > -1e8), default=None) if after.min_by_pair else None)
            out["plans"].append(row)
        for ctx, legs in stored["legs"].items():
            tool, wafer, locs, _excl, own, lids = json.loads(ctx)
            tw.sync_tools(dict(locs))
            ld = dict(lids)
            for st, k in LIDS.items():
                tw.set_articulation(k, ld.get(st, ld.get(k, 0.0)))
            tw.set_articulation("WET-EXH.shutter", ld.get("WET-EXH.shutter", 0.0))
            for qa, qb, path in legs:
                r = tw.check_path([qa, *path, qb], tool=tool, wafer=wafer, own_station=tuple(own))
                out["transits"].append({"checker": checker, "tool": tool, "wafer": wafer, "own": own,
                                        "status": r.status, "worst": worst(r)})
    for k in ("plans", "transits"):
        rows = out[k]
        out[f"{k}_summary"] = {c: {"n": sum(r["checker"] == c for r in rows),
                                   "fail": sum(r["checker"] == c and (r.get("after", r.get("status")) != "ok")
                                               for r in rows)} for c in ("python", "native")}
    out["changed_by_step0b"] = [r for r in out["plans"] if r.get("before") != r.get("after")]
    out["seconds"] = round(time.time() - t0, 1)
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("geometry", "transits_geometry", "plans_summary", "transits_summary",
                                          "changed_by_step0b", "seconds")}, indent=1))
    for r in out["plans"]:
        if r.get("after") != "ok":
            print("FAIL", r)


if __name__ == "__main__":
    main()
