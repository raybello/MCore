"""Level-paddle model of the twin's wafer and tine boxes vs the ARM-WEE paddle frame (MCORE-266 Step 0b finding).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

`Twin._placed_with_frames` places the wafer prism and the ICD-03 tine boxes LEVEL at the fork TCP, with the heading
`atan2(z_f) - FORK_CRANK` of the TCP z axis. That is the paddle frame only while the flange keeps the hand-off
orientation (`R_flange_fork`: the flange axis 30 deg below horizontal). Elsewhere the real paddle (rigid on the
flange: Fp = R_tcp R_flange_fork(0)^T Rp0, tests/test_fork_geometry.py) is tilted, and near a vertical flange axis
the level heading is ill-conditioned (the boxes spin). The fork body itself (ARM-WEE mesh on the flange) is exact.

For every stored path with the fork (hand-offs, RCK:5 couple / release, stored transits) this checks each path twice
on the Python twin: as the twin draws the wafer and tines, and with them at the true paddle frame. Reported: the paddle
tilt from level, the largest offset of a wafer / tine point between the two models, and every path whose verdict or
worst margin differs.

    python bench/paddle_frame.py --json bench/paddle_frame.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mcore_orc.kinematics as K
from mcore_orc.twin.validator import Twin, sample_path
from sampling_gap import scenes

RP0 = np.column_stack([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])   # paddle frame at heading 0 (level)
R_FL_FP = K.R_flange_fork(0.0).T @ RP0                                       # TCP frame -> paddle frame (rigid)


def true_paddle(q_deg) -> np.ndarray:
    f = K.flange_from_frames(K.fk_frames(K.rad(q_deg)))
    tcp, R = K.tcp_from_flange(f, K.TOOLS["fork"])
    m = np.eye(4)
    m[:3, :3] = R @ R_FL_FP
    m[:3, 3] = tcp * 1000.0
    m[2, 3] += K.DECK_TOP_Z * 1000.0
    return m


class TruePaddleTwin(Twin):
    """The same twin with the wafer and the tine boxes on the true paddle frame."""

    def _placed_with_frames(self, q_deg, tool, wafer):
        fr, out = super()._placed_with_frames(q_deg, tool, wafer)
        if tool != "fork":
            return fr, out
        mp = true_paddle(q_deg)
        return fr, [(b, mp if b.name in ("fork-tines", "wafer") else m) for b, m in out]


def margin(r):
    return min((p.distance_mm - p.rule_mm for p in r.min_by_pair if p.rule_mm > -1e8), default=math.inf)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=HERE / "paddle_frame.json")
    a = ap.parse_args()
    t0 = time.time()
    lvl, tru = Twin(checker="python"), TruePaddleTwin(checker="python")
    rows, worst_tilt, worst_off = [], {"wafer": 0.0, "nowafer": 0.0}, {"wafer": 0.0, "fork-tines": 0.0}
    for name, q, tool, wafer, own, contact, locs, lids in scenes():
        if tool != "fork":
            continue
        for tw in (lvl, tru):
            tw.sync_tools(locs)
            for art in tw.articulation_values:
                tw.set_articulation(art, lids.get(art, 0.0))
        tilt = 0.0
        off = {"wafer": 0.0, "fork-tines": 0.0}
        for qs in sample_path(q, tool):
            mp = true_paddle(qs)
            tilt = max(tilt, math.degrees(math.acos(max(-1.0, min(1.0, mp[2, 2])))))
            placed = {b.name: (b, m) for b, m in lvl.placed_moving(qs, "fork", True)}
            for k in off:  # noqa: PLC0206
                b, m = placed[k]
                v = b.local_verts
                off[k] = max(off[k], float(np.max(np.linalg.norm((v @ m[:3, :3].T + m[:3, 3]) -
                                                                  (v @ mp[:3, :3].T + mp[:3, 3]), axis=1))))
        key = "wafer" if wafer else "nowafer"
        worst_tilt[key] = max(worst_tilt[key], tilt)
        for k in off:  # noqa: PLC0206
            if k == "wafer" and not wafer:
                continue
            worst_off[k] = max(worst_off[k], off[k])
        rl = lvl.check_path(q, tool, wafer, own, contact)
        rt = tru.check_path(q, tool, wafer, own, contact)
        row = {"path": name, "wafer": wafer, "tilt_max_deg": round(tilt, 2),
               "offset_mm": {k: round(v, 2) for k, v in off.items()}, "level": rl.status, "true": rt.status,
               "margin_level": round(margin(rl), 2), "margin_true": round(margin(rt), 2)}
        if rt.violations:
            v = min(rt.violations, key=lambda p: p.distance_mm - p.rule_mm)
            row["true_worst"] = [v.a, v.b, v.b_part, v.distance_mm, v.rule_mm]
        rows.append(row)
    diff = [r for r in rows if r["level"] != r["true"]]
    out = {"plane_item": "MCORE-266", "paths": len(rows), "worst_tilt_deg": {k: round(v, 2) for k, v in worst_tilt.items()},
           "worst_offset_mm": {k: round(v, 2) for k, v in worst_off.items()},
           "verdict_differs": diff, "level_ok_true_fails": [r for r in diff if r["level"] == "ok"],
           "rows": rows, "seconds": round(time.time() - t0, 1)}
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1)[:6000])


if __name__ == "__main__":
    main()
