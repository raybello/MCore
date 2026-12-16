#!/usr/bin/env python3
"""Plot out/reach_map.jsonl (reach_map.py): where a low fork hand-off clears the 5 mm arm self rule."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in open(HERE / "out" / "reach_map.jsonl")]
fig, axs = plt.subplots(1, 3, figsize=(16, 6), sharey=True)
for ax, dh in zip(axs, (0, 45, -45)):
    for r in rows:
        if r["dh"] != dh: continue
        b = r["best"]
        c = "#bbbbbb" if b is None else ("#2a9d4b" if b[0] >= 5 and b[1] >= 10 else ("#e8a33d" if b[0] >= 5 else "#d23a3a"))
        ax.plot(r["x"], r["y"], "o", color=c, ms=7)
    ax.add_patch(Circle((480, 400), 45, fill=False, ec="k"))
    for (x0, y0, x1, y1, nm) in ((357, 651, 617, 805, "CTS-SPN"), (2, 552, 325, 808, "WET-EXH"), (620, 465, 960, 815, "PRS-MFR"),
                                 (45, 338, 230, 548, "CUR"), (62, 60, 322, 179, "WIO"), (640, 42, 958, 295, "FDR")):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#555", ls="--"))
        ax.text(x0 + 5, y1 - 20, nm, fontsize=8, color="#555")
    ax.plot(535, 728, "k*", ms=14)
    ax.set_title(f"heading = radial outward {dh:+d} deg")
    ax.set_xlim(0, 1000); ax.set_ylim(0, 850); ax.set_aspect("equal"); ax.set_xlabel("x mm")
axs[0].set_ylabel("y mm")
fig.suptitle("Low fork hand-off (z_s 125, 140 mm entry, 60 mm retreat): green self >= 5 mm and joint margin >= 10, amber self ok / "
             "margin < 10, red self < 5, grey no IK. Star: CTS-SPN seat today (heading 68 = radial -12.5)", fontsize=10)
fig.tight_layout(); fig.savefig(HERE.parents[1] / "img" / "f9_reach_map.png", dpi=110)
print("wrote img/f9_reach_map.png")
