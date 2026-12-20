"""Feasibility of the wafer transit legs under a paddle tilt bound (MCORE-266 Step 0b, owner decision).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Every wafer transit the recipes need runs through the wafer hub (`kinematics.HUB_WAFER_DEG`, paddle level): from each
station's pick exit (the last pose of `poses.wafer_path(st, "pick")`, wafer on) to the hub, and from the hub to each
station's place entry (the first pose of `poses.wafer_path(st, "place")`). For each leg and bound: the cell's
candidates (`Cell._transit_candidates`: direct, level-paddle swings, lift / retract / swing / extend / lower), then
native RRT-Connect (`--seeds` x `--iters`, step 10 deg, shortcut), each result re-checked whole on the strict twin
(native) with the bound. Reported: found or not, how, the planning time, and the path's TCP length, joint length, move
time (ArmSim) and largest paddle tilt.

    PYTHONPATH=<native build> python bench/wafer_legs.py --bound 30 --json bench/wafer_legs_30.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import mcore_orc.kinematics as K
from mcore_orc import poses as P
from mcore_orc.actions import LID_OPEN
from mcore_orc.cell import LIDS, Cell
from mcore_orc.twin.validator import Twin
from tilt_bound import metrics

HELD = {"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}


def legs():
    out = []
    hub = K.hub(True)
    for st in P.handoffs():
        try:
            pick, place = P.wafer_path(st, "pick"), P.wafer_path(st, "place")
        except Exception:  # noqa: BLE001, S112
            continue
        own = tuple(sorted({P.twin_station(st), "RCK"}))
        lids = {LIDS.get(k, k) if k in LIDS else k: v for k, v in LID_OPEN.get(st, {}).items()}
        locs = dict(HELD, scribe="RCK:1") if st == "PRS-CHK" else HELD
        if pick.ok:
            out.append((f"{st} pick exit -> wafer hub", pick.segments[-1].q[-1], hub, own, lids, locs))
        if place.ok:
            out.append((f"wafer hub -> {st} place entry", hub, place.segments[0].q[0], own, lids, locs))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bound", type=float, required=True)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--iters", type=int, default=16000)
    ap.add_argument("--json", type=Path, required=True)
    a = ap.parse_args()
    tw = Twin(checker="native")
    tw.rules["wafer_paddle_tilt_deg"] = a.bound          # before the native model is built (planner bound)
    nat = tw.native()
    rows = []
    for name, qa, qb, own, lids, locs in legs():
        tw.sync_tools(locs)
        for k in tw.articulation_values:
            tw.set_articulation(k, lids.get(k, 0.0))
        t0 = time.time()
        row = {"leg": name, "own": list(own), "tilt_from_deg": round(Twin.paddle_tilt_deg(qa), 2),
               "tilt_to_deg": round(Twin.paddle_tilt_deg(qb), 2), "found": False}
        for i, path in enumerate(Cell._transit_candidates(Cell, qa, qb, "fork", True)):
            r = tw.check_path([qa] + path, "fork", True, own)
            if r.ok:
                row.update(found=True, how=f"candidate {i}", **metrics([qa] + path))
                break
        if not row["found"]:
            for k in range(a.seeds):
                p = nat.rrt_connect(qa, qb, "fork", True, own, iters=a.iters, step=10.0, seed=7 + 7 * k)
                if p is None:
                    continue
                r = tw.check_path(p, "fork", True, own)
                if r.ok:
                    row.update(found=True, how=f"RRT seed {k}", **metrics(p))
                    break
        row["plan_s"] = round(time.time() - t0, 1)
        rows.append(row)
        print(json.dumps({x: row.get(x) for x in ("leg", "found", "how", "time_s", "tcp_mm", "tilt_max_deg",
                                                    "plan_s")}), flush=True)
    found = [r for r in rows if r["found"]]
    out = {"plane_item": "MCORE-266", "bound_deg": a.bound, "hub_wafer_deg": K.hub(True),
           "rrt": {"seeds": a.seeds, "iters": a.iters, "step_deg": 10.0},
           "legs": len(rows), "found": len(found), "time_s_total_found": round(sum(r["time_s"] for r in found), 2),
           "tcp_mm_total_found": round(sum(r["tcp_mm"] for r in found), 1), "rows": rows}
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
