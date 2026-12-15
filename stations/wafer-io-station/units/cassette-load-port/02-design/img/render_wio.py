#!/usr/bin/env python3
"""WIO charts (matplotlib, deterministic): run from anywhere after calcs/wio_arm_check.py and the two CAD scripts.

    python3 render_wio.py      # writes img/arm_path_clearance.png, img/wio_layout.png (WIO-CAS) and
                               # ../../prealigner/02-design/img/edge_fit.png, edge_optics.png (WIO-PAL)
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
PAL = REPO / "stations/wafer-io-station/units/prealigner/02-design"
sys.path.insert(0, str(HERE.parent / "calcs"))
sys.path.insert(0, str(PAL / "calcs"))
import cas_params as CP  # noqa: E402
import pal_params as PP  # noqa: E402

plt.rcParams.update({"font.size": 9, "figure.dpi": 140})

# ---------------------------------------------------------------- 1 arm path clearance
tr = json.loads((HERE.parent / "calcs/wio_arm_check_traces.json").read_text())
traces = tr["traces"]
fig, ax = plt.subplots(2, 1, figsize=(10, 6.4), sharex=False)
for name, t in sorted(traces.items()):
    s = [r[1] for r in t]
    ax[0].plot(s, [r[2] for r in t], lw=1.2, label=name)
    ax[1].plot(s, [r[4] for r in t], lw=1.2, label=name)
ax[0].axhline(20, color="r", ls="--", lw=1)
ax[0].text(2, 21, "rule >= 20 mm (other stations, ARM-INT-R02)", color="r", fontsize=8)
ax[0].set_ylabel("arm + fork + wafer to the\nnearest other body [mm]")
ax[0].set_ylim(0, 120)
ax[1].axhline(10, color="r", ls="--", lw=1)
ax[1].text(2, 11, "joint margin rule >= 10 deg", color="r", fontsize=8)
ax[1].set_ylabel("joint margin [deg]")
ax[1].set_xlabel("distance along the path [mm] (set down / entry with the wafer, release, retreat, lift)")
ax[0].legend(fontsize=7, ncol=3, loc="upper right")
summ = tr["summary"]
worst = min((v["other_mm"], k) for k, v in summ.items() if isinstance(v, dict) and "other_mm" in v and k.startswith("WIO"))
fig.suptitle(f"WIO hand-off paths on the ARM-INT model with the designed fork + wafer (wio_arm_check.py V): "
             f"nearest other body {worst[0]:.1f} mm ({worst[1]}, CUR lid)", fontsize=9)
fig.tight_layout()
fig.savefig(HERE / "arm_path_clearance.png")
plt.close(fig)

# ---------------------------------------------------------------- 2 layout (bench top view)
fig, ax = plt.subplots(figsize=(8.5, 6.2))
ax.add_patch(Rectangle((30, 30), 940, 790, fill=False, ec="k", lw=1))
ax.add_patch(Rectangle((60, 60), 300, 200, fill=False, ec="0.6", ls=":", lw=0.8))
ax.add_patch(Rectangle((0, 0), 330, 150, fc="#4C8BF5", alpha=0.08, ec="#4C8BF5", lw=0.8))
ax.text(4, 4, "WIO zone x 0-330, y 0-150 (ICD-01 1.3)", color="#2D5DB8", fontsize=7)
ax.add_patch(Rectangle((0, 150), 155, 35, fc="#F5A04C", alpha=0.15, ec="#F5A04C", lw=0.8))
ax.text(4, 168, "requested: y 150-185 (Q2)", color="#B06010", fontsize=7)
ax.axhline(60, xmin=0, xmax=0.35, color="r", ls=":", lw=0.8)
ax.text(205, 52, "30 mm wall rule (y 60)", color="r", fontsize=7)
# CUR, rack slots
ax.add_patch(Rectangle((45, 338), 185, 210, fc="#B03A2E", alpha=0.12, ec="#B03A2E"))
ax.text(50, 525, "CUR-HOT", fontsize=7, color="#B03A2E")
for i, (x, y) in enumerate([(195, 305), (275, 305), (355, 305), (355, 225), (275, 225), (325, 395)]):
    ax.add_patch(Rectangle((x - 40, y - 40), 80, 80, fill=False, ec="0.4", lw=0.7))
    ax.text(x - 12, y - 4, f"RCK {i + 1}", fontsize=6, color="0.3")
ax.add_patch(Circle((480, 400), 100, fill=False, ec="0.3", ls="--"))
ax.text(455, 400, "arm", fontsize=8)


def wafer(xy, hd, col, lab, ls="-", dy=55):
    ax.add_patch(Circle(xy, 50, fill=False, ec=col, ls=ls, lw=1.3))
    u = (math.cos(math.radians(hd)), math.sin(math.radians(hd)))
    ax.annotate("", xy=(xy[0] + 45 * u[0], xy[1] + 45 * u[1]), xytext=(xy[0] - 45 * u[0], xy[1] - 45 * u[1]),
                arrowprops=dict(arrowstyle="->", color=col, lw=1))
    ax.text(xy[0] - 45, xy[1] + dy, lab, color=col, fontsize=7)


wafer((240, 80), -82, "0.55", "ARM-INT alloc. y 80", ls=":", dy=-68)
wafer((105, 80), -110, "0.55", "", ls=":")
wafer((240, 120), -75, "#8E44AD", "ARM-WEE Q5 (240,120) -75", ls="--", dy=70)
wafer(CP.SEAT_XY, CP.HEADING, "#1A7F37", "WIO-CAS carrier (130,120) -110")
wafer(PP.SEAT_XY, PP.HEADING, "#C0392B", "WIO-PAL (255,120) -70", dy=56)
for xy, hd, L in ((CP.SEAT_XY, CP.HEADING, CP.RETREAT_L), (PP.SEAT_XY, PP.HEADING, PP.RETREAT_L)):
    u = np.array((math.cos(math.radians(hd)), math.sin(math.radians(hd))))
    e = np.array(xy) - L * u
    ax.plot([xy[0], e[0]], [xy[1], e[1]], color="k", lw=0.8, ls="-.")
    ax.plot(*e, "k.")
ax.text(150, 215, "retreats 90 / 70 mm", fontsize=7)
ax.set_xlim(0, 560)
ax.set_ylim(0, 560)
ax.set_aspect("equal")
ax.set_xlabel("bench x [mm]")
ax.set_ylabel("bench y [mm] (front doors at y 0)")
ax.set_title("WIO layout: allocation (grey), ARM-WEE proposal (purple), this design (green/red); arrows = paddle heading",
             fontsize=8)
fig.tight_layout()
fig.savefig(HERE / "wio_layout.png")
plt.close(fig)

# ---------------------------------------------------------------- 3 prealigner optics and fit
import pal_calcs as PCALC  # noqa: E402  (runs its prints; cheap)

fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
a = ax[0]
r_led, z_led = PP.LED["r"], PP.LED["z"]
a.add_patch(Rectangle((0, 0), 50, PP.WAFER_T, fc="#D4AF37", ec="k"))
a.add_patch(Rectangle((0, -PP.CHUCK_T), 30, PP.CHUCK_T, fc="#B9BDC2", ec="k"))
b = PP.CCD_BLOCK
a.add_patch(Rectangle((b["r0"], b["z_top"] - 14), b["r1"] - b["r0"], 14, fc="#2E3136", ec="k"))
a.add_patch(Rectangle((PP.CCD_R[0], -PP.CCD_GAP - 0.4), PP.CCD_R[1] - PP.CCD_R[0], 0.4, fc="#1E5B3A"))
a.add_patch(Rectangle((r_led - 5, 0 - 160 + 0), 10, 160 + z_led - 6 + 6, fc="#B9BDC2", ec="k", alpha=0.4))
a.plot([r_led], [z_led], "ro")
for re_ in (47.29, 50.0, 52.0):
    a.plot([r_led, re_, re_ - (PP.WAFER_T + PP.CCD_GAP) * PCALC.slope], [z_led, PP.WAFER_T, -PP.CCD_GAP], "r-", lw=0.6)
a.annotate("TSL1401CL line, r 42.5-50.6", (46, -2.5), (20, -12), arrowprops=dict(arrowstyle="->"), fontsize=7)
a.annotate("850 nm LED + Ø0.5 pinhole", (r_led, z_led), (30, 24), arrowprops=dict(arrowstyle="->"), fontsize=7)
a.text(2, 1.5, "wafer", fontsize=7)
a.text(2, -6, "chuck Ø60", fontsize=7)
a.set_xlim(0, 75)
a.set_ylim(-18, 28)
a.set_aspect("equal")
a.set_xlabel("radius from the spindle axis [mm] (Fp angle 120 deg, tip side)")
a.set_ylabel("height above the seat [mm]")
a.set_title(f"Edge sensor: oblique light, shadow offset {PCALC.off:.2f} mm (calibrated), penumbra "
            f"{PCALC.pen * 1000:.0f} um", fontsize=8)
a = ax[1]
a.hist(PCALC.errs[:, 0] * 1000, bins=40, color="#2D5DB8", alpha=0.8, label="centre error [um]")
a2 = a.twiny()
a2.hist(np.abs(PCALC.errs[:, 1]) * 1000, bins=40, color="#C0392B", alpha=0.5, label="|flat error| [mdeg]")
a.set_xlabel("centre error [um] (blue)")
a2.set_xlabel("|flat angle error| [millidegree] (red)")
a.set_ylabel("wafers (of 2000)")
a.set_title(f"Monte Carlo fit: 99.7 % centre {PCALC.c99 * 1000:.1f} um (spec 100), flat {PCALC.f99:.3f} deg "
            f"(spec 0.2 incl. INL)", fontsize=8)
fig.tight_layout()
fig.savefig(PAL / "img/edge_sensor.png")
plt.close(fig)
print("wrote img/arm_path_clearance.png, img/wio_layout.png, prealigner img/edge_sensor.png")
