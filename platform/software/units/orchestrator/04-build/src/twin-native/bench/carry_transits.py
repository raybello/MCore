"""Carry the stored transits over to a new geometry or plan-rules hash: keep every leg the current twin passes.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC); used again for
[MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (MCORE-246 ARM-ATC placement, MCORE-168 keep-out).

Every leg of `twin/data/transits.json` is re-checked whole in its stored context (tool, wafer, tool locations, lids,
stations served) in plan mode, as `Cell._plan_leg` re-checks a stored leg before it uses it (plan clearance table,
tilt margin, near-pair certificate). Passing legs are written back under the new geometry and plan-rules hashes;
failing legs are dropped and listed, so the next planning run (`mcore-orc plan-transits`) re-plans them. Writes the
list to `bench/carry_transits.json`.

    PYTHONPATH=<native build> MCORE_ORC_TWIN_CHECKER=native python bench/carry_transits.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

import mcore_orc.kinematics as K
from mcore_orc.cell import LIDS, TRANSITS, geometry_hash
from mcore_orc.twin.validator import Twin, plan_rules_hash, sample_path


def paddle_tilt_deg(q) -> float:
    f = K.flange_from_frames(K.fk_frames(K.rad(q)))
    R = f[:3, :3] @ K.R_FLANGE_PADDLE
    return math.degrees(math.acos(max(-1.0, min(1.0, R[2, 2]))))


def set_scene(tw: Twin, locs: dict, lids: dict) -> None:
    tw.sync_tools(locs)
    for st, k in LIDS.items():
        tw.set_articulation(k, lids.get(st, lids.get(k, 0.0)))
    tw.set_articulation("WET-EXH.shutter", lids.get("WET-EXH.shutter", 0.0))


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", type=Path, default=TRANSITS, help="the transit store to check (default: the committed one)")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing to the store")
    ap.add_argument("--json", type=Path, default=Path(__file__).with_name("carry_transits.json"))
    a = ap.parse_args()
    d = json.loads(a.store.read_text())
    tw = Twin()
    tw._tilt_plan += 1   # plan mode, as Cell.plan_transit / _plan_leg re-check a stored leg
    kept, dropped = {}, []
    for ctx, legs in d["legs"].items():
        tool, wafer, locs, _excl, own, lids = json.loads(ctx)
        set_scene(tw, dict(locs), dict(lids))
        for qa, qb, path in legs:
            r = tw.check_path([qa, *path, qb], tool=tool, wafer=wafer, own_station=tuple(own))
            tilt = max(paddle_tilt_deg(q) for q in sample_path([qa, *path, qb], tool)) if tool == "fork" else None
            if r.ok:
                kept.setdefault(ctx, []).append([qa, qb, path])
            else:
                v = min(r.violations, key=lambda p: p.distance_mm - p.rule_mm)
                dropped.append({"ctx": ctx, "q_from": qa, "q_to": qb, "status": r.status,
                                "worst": [v.a, v.b, v.b_part, v.distance_mm, v.rule_mm],
                                "paddle_tilt_max_deg": None if tilt is None else round(tilt, 2)})
    old, old_rules = d["geometry"], d.get("plan_rules")
    d = {"format": 2, "geometry": geometry_hash(), "plan_rules": plan_rules_hash(), "legs": kept}
    if not a.dry_run:
        TRANSITS.write_text(json.dumps(d, sort_keys=True))
    out = {"plane_item": "MCORE-54", "checker": tw.checker, "geometry_before": old, "geometry_after": d["geometry"],
           "plan_rules_before": old_rules, "plan_rules_after": d["plan_rules"],
           "legs_before": sum(len(v) for v in json.loads(json.dumps(kept)).values()) + len(dropped),
           "legs_kept": sum(len(v) for v in kept.values()), "dropped": dropped}
    out["store"] = str(a.store.name)
    out["dry_run"] = a.dry_run
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "dropped"}, indent=1))
    for x in dropped:
        print("dropped", json.loads(x["ctx"])[:2], x["status"], x["worst"], x["paddle_tilt_max_deg"])


if __name__ == "__main__":
    main()
