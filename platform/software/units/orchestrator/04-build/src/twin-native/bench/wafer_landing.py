"""Where a wafer that leaves the fork lands, an AABB estimate (MCORE-266, coordinator 2026-12-21).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The wafer's last position on the paddle (``TransitCore`` episode stats ``wafer_x/y/z``, recorded until it is past 60
mm, off the fork) is dropped vertically onto the highest surface below it: a static unit's box in the episode's scene,
an arm or tool body's box at the final pose, or the deck. Boxes, not meshes; no bounce or slide: an estimate of where,
not a trajectory.

    PYTHONPATH=<native build> python bench/wafer_landing.py <episodes.json> <out.json>
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, "platform/software/units/orchestrator/02-design/orc")
sys.path.insert(0, "platform/software/units/orchestrator/04-build/src/twin-native/bench")
from mcore_orc import kinematics as K
from mcore_orc.twin.validator import Twin
from policy_eval import set_scene

src, dst = sys.argv[1], sys.argv[2]
E = json.loads(Path(src).read_text())["episodes"]
tw = Twin(checker="python")
deck = K.DECK_TOP_Z * 1000.0
rows = []
for e in E:
    o = e["outcome"]
    if not (e["wafer"] and e["tool"] == "fork"):
        continue
    left = o["wafer_off"] > 0
    row = {"src": e["source"], "loss": e.get("t_loss") is not None, "slip_mm": round(o["max_slip"], 2),
           "on_fork": not left, "held": bool(o["success"] > 0), "drop": bool(o["drop"] > 0),
           "tilt_at_loss": round(o["tilt_at_loss"], 2), "mu": round(e["mu_s"], 3)}
    if left:
        p = np.array([o["wafer_x"] * 1000.0, o["wafer_y"] * 1000.0, o["wafer_z"] * 1000.0 + deck])
        set_scene(tw, e)
        best, where = deck, "deck"
        for sb in tw.static:
            if sb.unit in tw.absent:
                continue
            lo, hi = getattr(sb, "lo", None), getattr(sb, "hi", None)
            if lo is None:
                continue
            if lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1] and hi[2] < p[2] and hi[2] > best:
                best, where = float(hi[2]), f"station {sb.unit}"
        q = e["traj"][-1] if e.get("traj") else None
        if q is not None:
            for body, m in tw.placed_moving(q, "fork", False):
                av = body.aabb_verts if body.aabb_verts is not None else body.local_verts
                w = av @ m[:3, :3].T + m[:3, 3]
                lo, hi = w.min(0), w.max(0)
                if lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1] and hi[2] < p[2] - 1.0 and hi[2] > best:
                    best, where = float(hi[2]), f"moving {body.name}"
        row.update(exit_mm=np.round(p, 1).tolist(), lands_on=where, fall_mm=round(float(p[2] - best), 1))
    rows.append(row)
loss = [r for r in rows if r["loss"]]
summ = {"episodes": len(loss), "held_on_fork": sum(r["held"] for r in loss), "on_fork": sum(r["on_fork"] for r in loss),
        "left_fork": sum(not r["on_fork"] for r in loss), "drop": sum(r["drop"] for r in loss),
        "slip_p50_mm": float(np.median([r["slip_mm"] for r in loss])) if loss else None,
        "slip_le_0_25": sum(r["slip_mm"] <= 0.25 for r in loss),
        "lands_on": Counter(r.get("lands_on") for r in loss if not r["on_fork"])}
Path(dst).write_text(json.dumps({"summary": summ, "episodes": rows}, indent=1, default=str))
print(json.dumps(summ, default=str))
