#!/usr/bin/env python3
"""ELC-PWR calc N, park pose before/after (MCORE-277): the B601-DM link and fork points of the ARM-INT arm model at
the retired park [0, -75, -10, 70, 0, 0] deg and at the seated park (ARM-INT calcs/data/park.json, MCORE-240),
against the ELC-PWR bodies inside the cell (pwr_arm_check.py: SF-13 B13 smoke, B18 heat, wet-side e-stop).
Same bodies, same arm model, same distance function as pwr_arm_check.py; prints the distances and writes
../../04-build/img/park_before_after.png.

Run from the repo root (numpy + matplotlib, a few seconds):
    python3 platform/electronics/units/power-safety/02-design/calcs/pwr_park_before_after.py
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
ARM = REPO / "stations/arm-station/units/arm-integration/02-design/calcs"
sys.path.insert(0, str(ARM))
sys.path.insert(0, str(HERE))
import pwr_params as P  # noqa: E402
import scene as S  # noqa: E402
from arm_model import Box, D2R, Mount, box_dist, world_points, TOOLS  # noqa: E402

MM = 1e-3
RETIRED_PARK = [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]   # ARM-INT park before MCORE-240 (arm_calcs F2)
PARK = json.loads((ARM / "data/park.json").read_text())["q_deg"]
OUT = HERE.parents[1] / "04-build/img/park_before_after.png"
RULE = 0.079                                          # park >= 79 mm (pwr_arm_check.py, ARM-INT arm_calcs F2)


def det_box(name, d):
    return Box(name, ((d["cx"] - d["d"] / 2) * MM, (d["cy"] - d["d"] / 2) * MM, (P.CEIL_ABOVE_DECK - d["h"]) * MM),
               ((d["cx"] + d["d"] / 2) * MM, (d["cy"] + d["d"] / 2) * MM, P.CEIL_ABOVE_DECK * MM), "ELC")


ELC = [det_box("SF-13 B13 smoke", P.DET), det_box("SF-13 B18 heat", P.DET2),
       Box("wet-side e-stop", (P.ES2["x0"] * MM, (P.ES2["y0"] - 34.0) * MM, (P.ES2["z0"] - P.DECK_TOP) * MM),
           (P.ES2["x1"] * MM, P.ES2["y1"] * MM, (P.ES2["z1"] - P.DECK_TOP) * MM), "ELC")]
MOUNT = Mount(riser=S.RISER)


def pose(q_deg):
    wp = world_points(np.array(q_deg) * D2R, MOUNT, TOOLS["fork"])
    return np.concatenate([w for _, w, _ in wp]), {b.name: min(box_dist(w, r, b) for _, w, r in wp) for b in ELC}


res = {}
for label, q in (("before: retired park", RETIRED_PARK), ("after: seated park", PARK)):
    pts, d = pose(q)
    res[label] = (q, pts, d)
    print(f"{label} {q}: " + ", ".join(f"{k} {v / MM:.1f} mm" for k, v in d.items())
          + f" -> {'PASS' if min(d.values()) >= RULE else 'FAIL'} (>= {RULE / MM:.0f} mm)")

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

fig, ax = plt.subplots(2, 2, figsize=(13, 11), dpi=120)
for row, (label, (q, pts, d)) in enumerate(res.items()):
    col_pts = "#d62728" if row == 0 else "#2ca02c"
    for a, (i, j, view) in zip(ax[row], ((0, 1, "top view (x-y, deck frame)"), (0, 2, "front view (x-z above the deck)"))):
        for b in S.boxes():
            a.add_patch(Rectangle((b.lo[i] / MM, b.lo[j] / MM), (b.hi[i] - b.lo[i]) / MM, (b.hi[j] - b.lo[j]) / MM,
                                  fc="none", ec="#bbb", lw=0.6))
        for b, c in zip(ELC, ("#1f77b4", "#9467bd", "#ff7f0e")):
            a.add_patch(Rectangle((b.lo[i] / MM, b.lo[j] / MM), (b.hi[i] - b.lo[i]) / MM, (b.hi[j] - b.lo[j]) / MM,
                                  fc=c, ec="k", alpha=0.85, label=f"{b.name}: {d[b.name] / MM:.0f} mm"))
        a.scatter(pts[:, i] / MM, pts[:, j] / MM, s=1.5, c=col_pts, label="arm links + fork")
        a.set_xlim(-20, 1020)
        a.set_ylim(-20, 870 if j == 1 else 850)
        a.set_aspect("equal")
        a.set_xlabel("x [mm]")
        a.set_ylabel(("y" if j == 1 else "z above deck") + " [mm]")
        a.set_title(f"{label} {[round(v, 1) for v in q]}\n{view}", fontsize=9)
    ax[row][0].legend(loc="lower left", fontsize=7, markerscale=4)
fig.suptitle("ELC-PWR calc N (MCORE-277): park pose vs ELC-PWR bodies, need >= 79 mm. "
             + "  ".join(f"{k}: {res['before: retired park'][2][k] / MM:.0f} -> {res['after: seated park'][2][k] / MM:.0f}"
                         for k in res["before: retired park"][2]) + " mm", fontsize=10)
fig.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT)
print(f"wrote {OUT.relative_to(REPO)}")
