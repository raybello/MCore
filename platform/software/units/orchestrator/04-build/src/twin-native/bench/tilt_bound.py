"""Paddle tilt of the stored wafer transits, and what the tilt bound costs (MCORE-266 Step 0b, owner decision).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Owner decision 2026-12-19: SW-ORC bounds the paddle tilt while a wafer is on the fork (`rules.wafer_paddle_tilt_deg`,
twin.yaml); start at 30 deg, the final number after this cost. Each transit store is the result of the same planning
flows (`mcore-orc plan-transits`: e2e-smoke slot 1, TV-1 slots 1,2, TV-1 slot 1) from the carried-over store:

* ``unbounded``: the store re-planned for the true paddle frame, no bound (wafer legs through HUB_DEG, 65 deg);
* ``30 deg``: the committed store (wafer legs through the level wafer hub HUB_WAFER_DEG);
* ``6.84 deg``: the friction-only limit atan(mu_s 0.12), planned on a scratch copy of the orchestrator.

For every wafer leg: the largest paddle tilt from level (ARM-WEE paddle frame), the TCP path length, the joint path
length and the move time (devices/arm.py ArmSim: per waypoint pair max(TCP / 250 mm/s, joint / 60 deg/s)).

    python bench/tilt_bound.py --store unbounded=<json> --store "30 deg"=<json> --store "6.84 deg"=<json>
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

import mcore_orc.kinematics as K
from mcore_orc.devices.arm import JOINT_SPEED_DEG_S, SPEED_MM_S
from mcore_orc.twin.validator import sample_path


def tilt_deg(q) -> float:
    R = K.flange_from_frames(K.fk_frames(K.rad(q)))[:3, :3] @ K.R_FLANGE_PADDLE
    return math.degrees(math.acos(max(-1.0, min(1.0, R[2, 2]))))


def metrics(path, tool="fork") -> dict:
    tm = K.tool_model(tool)
    tcp_mm = joint_deg = t = 0.0
    for a, b in zip(path[:-1], path[1:]):  # noqa: RUF007
        la = float(np.linalg.norm(K.tcp(K.rad(b), tm)[0] - K.tcp(K.rad(a), tm)[0])) * 1000.0
        ja = float(np.max(np.abs(np.asarray(b) - np.asarray(a))))
        tcp_mm += la
        joint_deg += float(np.linalg.norm(np.asarray(b) - np.asarray(a)))
        t += max(la / SPEED_MM_S["free"], ja / JOINT_SPEED_DEG_S, 1e-3)
    return {"tcp_mm": round(tcp_mm, 1), "joint_deg": round(joint_deg, 1), "time_s": round(t, 2),
            "tilt_max_deg": round(max(tilt_deg(q) for q in sample_path(path, tool)), 2)}


def store_report(path: Path) -> dict:
    d = json.loads(path.read_text())
    legs = []
    for ctx, entries in d["legs"].items():
        tool, wafer, _locs, _excl, own, _lids = json.loads(ctx)
        if tool != "fork" or not wafer:
            continue
        for qa, qb, p in entries:
            legs.append({"own": own, "q_from": qa, "q_to": qb, **metrics([qa, *p, qb])})
    tot = {k: round(sum(x[k] for x in legs), 2) for k in ("tcp_mm", "joint_deg", "time_s")}
    return {"geometry": d["geometry"], "wafer_legs": len(legs), "all_legs": sum(len(v) for v in d["legs"].values()),
            "tilt_max_deg": max((x["tilt_max_deg"] for x in legs), default=None), "totals": tot, "legs": legs}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", action="append", default=[], help="label=path of a transits.json")
    ap.add_argument("--json", type=Path, default=Path(__file__).with_name("tilt_bound.json"))
    a = ap.parse_args()
    t0 = time.time()
    out = {"plane_item": "MCORE-266", "hub_tilt_deg": round(tilt_deg(list(K.HUB_DEG)), 2),
           "hub_wafer_tilt_deg": round(tilt_deg(list(K.HUB_WAFER_DEG)), 2),
           "friction_only_deg": round(math.degrees(math.atan(0.12)), 2), "stores": {}}
    for s in a.store:
        label, p = s.split("=", 1)
        out["stores"][label] = store_report(Path(p))
    out["seconds"] = round(time.time() - t0, 1)
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: ({n: {x: v[x] for x in v if x != "legs"} for n, v in out["stores"].items()}
                          if k == "stores" else v) for k, v in out.items()}, indent=1))


if __name__ == "__main__":
    main()
