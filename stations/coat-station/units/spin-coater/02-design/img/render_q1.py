#!/usr/bin/env python3
"""Q1 evidence (Project Manager review of PR #51): arm-link distance to the WET sub-enclosure (and the nearest other
station) along the whole coater hand-off path, for three cases, from the ARM-INT model (../calcs/cts_arm_check.py).

    python3 render_q1.py        # same venv as cts_arm_check.py + matplotlib -> q1_wet_clearance.png
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE
CALCS = HERE.parent / "calcs"
sys.argv = [sys.argv[0]]
src = (CALCS / "cts_arm_check.py").read_text().split('print("CTS-SPN hand-off check')[0]
src = src.replace("HERE = Path(__file__).resolve().parent", f"HERE = Path({str(CALCS)!r})")
exec(src)  # noqa: S102  (defines cts_boxes, use_scene, cts_segments, study, MOUNT, P, S, ...)


def profile(p, A, L, d, th, scene):
    scene()
    R = R_flange_fork(d)
    tool = study.TL["fork"]
    best = None
    for q0 in study.solve_pose(p, R, MOUNT, tool, study.MAP, k=8)[:4]:
        xs, wet, oth, ok, s0 = [], [], [], True, 0.0
        qprev = q0
        for nm, a, b, seed in cts_segments(p, A, L, d, th):
            q = q0 if seed == "q0" else qprev
            n = int(np.linalg.norm(b - a) / 0.002) + 2
            for s in np.linspace(0, 1, n):
                qn = study.follow(q, a + (b - a) * s, R, MOUNT, tool)
                if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                    ok = False
                    break
                q = qn
                e = study.evaluate(q, MOUNT, tool, "CTS")
                from arm_model import clearances as cl
                c = cl(q, MOUNT, tool, study.BOXES, S.WALLS, "CTS")
                xs.append(s0 + s * np.linalg.norm(b - a) * 1e3)
                wet.append(c["WET sub-enclosure"] * 1e3)
                oth.append(e["oth"] * 1e3)
            if not ok:
                break
            s0 += np.linalg.norm(b - a) * 1e3
            qprev = q
        if ok and (best is None or min(wet) > min(best[1])):
            best = (np.array(xs), np.array(wet), np.array(oth))
    return best


cases = [
    ("ARM-INT allocation (510, 775, 120), straight 130 mm retreat, ARM-INT scene",
     np.array((.510, .775, .120)), .040, .130, 70.4, 0.0, lambda: use_scene(False), "#c0392b"),
    ("first CTS design (525, 728, 120), heading 70°, straight 60 mm retreat",
     np.array((.525, .728, .120)), .020, .060, 70.0, 0.0, None, "#e69f00"),
    (f"this design ({ox:.0f}, {oy:.0f}, {P.Z_S:.0f}), heading {P.HEADING:.0f}°, 60 mm retreat turned "
     f"{P.RETREAT_TH:.0f}° to +X", np.array((ox * MM, oy * MM, P.Z_S * MM)), P.A_APPROACH * MM, P.RETREAT_L * MM,
     P.HEADING, P.RETREAT_TH, lambda: use_scene(True, True), "#1f77b4"),
]
fig, ax = plt.subplots(figsize=(10, 5.2))
for name, p, A, L, d, th, scene, col in cases:
    if scene is None:   # first design: its own bodies at (525, 728), seat 120
        def scene(p=p):
            S.other_boxes = lambda: [b for b in ORIG_OTHER() if b.station != "CTS"] + cts_boxes(525, 728, True)
            study.BOXES = S.boxes()
    r = profile(p, A, L, d, th, scene)
    xs, wet, oth = r
    ax.plot(xs, wet, color=col, lw=2, label=f"{name}: min {wet.min():.1f} mm")
ax.axhline(20, color="k", ls="--", lw=1)
ax.text(2, 21, "ARM-INT rule: arm links ≥ 20 mm from other stations", fontsize=8)
ax.axhline(0, color="r", lw=0.8)
ax.set_xlabel("path length from the hand-off pose (mm): approach up, back down, release, retreat, lift")
ax.set_ylabel("arm-link distance to the WET sub-enclosure (mm)")
ax.set_ylim(-15, 120)
ax.set_title("Q1: arm clearance to the WET arm-side wall along the coater hand-off path (ARM-INT B601-DM model)",
             fontsize=10)
ax.legend(fontsize=7.5, loc="upper right")
fig.tight_layout()
fig.savefig(OUT / "q1_wet_clearance.png", dpi=110)
print("wrote q1_wet_clearance.png")
