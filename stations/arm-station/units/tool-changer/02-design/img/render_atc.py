#!/usr/bin/env python3
"""ARM-ATC 2-D figures from the calcs (matplotlib). Run from anywhere after calcs/atc_arm_check.py:

    python3 render_atc.py   # writes arm_path_clearance.png, clamp_cases.png, latch_torque.png, dock_release.png

3-D renders and motion come from tools/render.py (commands in design.md section 10).
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import atc_params as P  # noqa: E402

plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})
BLUE, ORANGE, RED, GREY, GREEN = "#2a6fb0", "#e07b28", "#c0392b", "#7f8c8d", "#2e8b57"

# ---------------------------------------------------------------- arm path clearance
data = json.loads((HERE.parent / "calcs" / "atc_arm_check_traces.json").read_text())
tr = data["traces"]
fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
for nm, rows in tr.items():
    s = [r[1] for r in rows]
    ls = "-" if nm != "PRS dock" else "--"
    lw = 1.2 if nm != "PRS dock" else 2.0
    axs[0].plot(s, [min(r[2], 200) for r in rows], ls, lw=lw, label=nm)
    axs[1].plot(s, [min(r[3], 200) for r in rows], ls, lw=lw, label=nm)
    axs[2].plot(s, [r[4] for r in rows], ls, lw=lw, label=nm)
axs[0].axhline(20, color=RED, lw=1.5)
axs[0].set(title="arm + master + carried tool to OTHER stations (rule >= 20 mm)", xlabel="path position [mm]",
           ylabel="clearance [mm] (clipped at 200)")
axs[1].axhline(10, color=RED, lw=1.5)
axs[1].set(title="to the station served: cradle / PRS (rule >= 10 mm)", xlabel="path position [mm]")
axs[2].axhline(10, color=RED, lw=1.5)
axs[2].set(title="joint margin to the URDF limit (rule >= 10 deg)", xlabel="path position [mm]", ylabel="deg")
axs[0].legend(fontsize=7, loc="lower right")
fig.suptitle("ARM-ATC couple / decouple paths with the ARM-INT model (approach 60 mm, couple, lift 60 mm with the tool; "
             "PRS dock: approach 20, couple, 3 deg rock, lift 30) - calcs/atc_arm_check.py R, D", fontsize=10)
fig.tight_layout()
fig.savefig(HERE / "arm_path_clearance.png", dpi=130)
plt.close(fig)

# ---------------------------------------------------------------- clamp vs load cases (calcs A/B)
F_int = P.SPRING_PIN_N * P.SPRING_PIN_F + P.SEAL_F
r01 = P.M_PAYLOAD_R01 * P.ACC_R01_G * P.G * P.SF_R01 + F_int
yp = -P.PAD_R
straight = ((P.F_DOCK_STRAIGHT + P.M_TOOL_MAX * P.G) * (P.DOCK_OFFSET - yp)
            + P.SPRING_PIN_N * P.SPRING_PIN_F * (P.SPRING_PIN_STRIP_XY[1] - yp) + P.SEAL_F * (6.0 - yp)) / -yp
rock = 0.17e3 / -yp + 0.17 / 0.070 + P.M_TOOL_MAX * P.G + F_int
lat = (P.M_TOOL_MAX * P.ACC_R01_G * P.G * 0.06 + P.M_TOOL_MAX * P.G * 0.06) * 1e3 / -yp + F_int
fmin = P.SPRING_F0 - P.SPRING_F0_TOL + P.SPRING_K * (P.DELTA - P.DELTA_TOL)
fmax = P.SPRING_F0 + P.SPRING_F0_TOL + P.SPRING_K * (P.DELTA + P.DELTA_TOL)
cases = [("R01: 0.6 kg x 2 g x SF 3\n+ spring pins + seals", r01), ("dock release, 3 deg rock\n(mandatory, PM Q6)", rock),
         ("2 g lateral, tool CoG\n60 mm off", lat), ("dock straight lift 24.4 N\n(NOT PERMITTED, PM Q6)", straight)]
fig, ax = plt.subplots(figsize=(8.5, 4.2))
y = np.arange(len(cases))
ax.barh(y, [c[1] for c in cases], color=[GREEN, GREEN, GREEN, GREY])
ax.axvspan(fmin, fmax, color=BLUE, alpha=0.15, label=f"clamp locked {fmin:.0f}-{fmax:.0f} N (wave spring)")
ax.axvline(fmin, color=BLUE, lw=1.5)
for i, (n, v) in enumerate(cases):
    ax.text(v + 1.5, i, f"{v:.0f} N  (x{fmin / v:.2f})", va="center")
ax.set_yticks(y, [c[0] for c in cases])
ax.set_xlabel("clamp needed for no gap at the pads [N]")
ax.set_xlim(0, 160)
ax.legend(loc="lower right", fontsize=8)
ax.set_title("ARM-ATC clamp vs load cases at interface T (calcs A, B); the straight lift is not used (PM Q6)")
fig.tight_layout()
fig.savefig(HERE / "clamp_cases.png", dpi=130)
plt.close(fig)

# ---------------------------------------------------------------- latch drive torque (calcs D)
alpha = math.atan(P.RAMP_RISE / (math.radians(P.RAMP_W) * 0.5 * (P.LUG_R[0] + P.LUG_R[1])))
r_m = 0.5 * (P.LUG_R[0] + P.INS_R[1]) / 1e3
psi_max = math.degrees(math.acos(-P.CRANK_E / P.MOTOR_AXIS_R))
psis = np.linspace(-psi_max, psi_max, 211)
phis, Tr, Tm = [], [], []
F0 = P.SPRING_F0 + P.SPRING_F0_TOL
for psi in psis:
    phi = P.phi_of_psi(psi)
    c = P.insert_centre(phi)
    on = c + P.INS_W / 2 - (P.LUG_ANG[0] - P.LUG_W / 2)
    if on <= 0:
        T = 0.0
    elif on < P.RAMP_W:
        z = max(0.0, P.RAMP_RISE * on / P.RAMP_W - (P.RAMP_RISE - P.DELTA))
        F = F0 + P.SPRING_K * z
        T = (F * r_m * (math.tan(alpha) + P.MU_RAMP) / (1 - P.MU_RAMP * math.tan(alpha)) + F * .0265 * P.MU_SPRING_END
             if z > 0 else 0.0)
    else:
        F = F0 + P.SPRING_K * P.DELTA
        T = F * r_m * P.MU_RAMP + F * .0265 * P.MU_SPRING_END
    d = (P.phi_of_psi(psi + 0.01) - P.phi_of_psi(psi - 0.01)) / 0.02
    phis.append(phi)
    Tr.append(T)
    Tm.append(T * max(d, 0))
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
ax[0].plot(psis, phis, color=BLUE)
ax[0].axhline(P.PHI_LOCK, color=GREY, ls=":")
ax[0].axhline(P.PHI_OPEN, color=GREY, ls=":")
ax[0].annotate("LOCKED at dead centre:\nring torque cannot turn the crank", (psi_max, 15.07), (20, 3),
               arrowprops=dict(arrowstyle="->"))
ax[0].set(xlabel="crank angle psi [deg]", ylabel="ring angle phi [deg]", title="scotch-yoke drive: ring -15 -> +15 deg")
ax[1].plot(psis, Tr, color=ORANGE, label="ring torque [N m]")
ax[1].plot(psis, Tm, color=BLUE, lw=2, label="gearmotor output torque [N m]")
ax[1].axhline(P.MOTOR_STALL_NM, color=RED, ls="--", label=f"gearmotor stall spec {P.MOTOR_STALL_NM} N m")
ax[1].set(xlabel="crank angle psi [deg]", ylabel="N m", title=f"torque, spring F0 max {F0:.0f} N, mu {P.MU_RAMP}")
ax[1].legend(fontsize=8)
fig.suptitle("ARM-ATC latch drive (calcs D): max demand 0.14 N m, x4.2 to the stall spec; flat dwell + dead centre + "
             "self-locking worm hold the tool unpowered (calcs E)", fontsize=10)
fig.tight_layout()
fig.savefig(HERE / "latch_torque.png", dpi=130)
plt.close(fig)

# ---------------------------------------------------------------- dock release geometry (side + top)
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
a = ax[0]
a.add_patch(plt.Rectangle((-30, 0), 60, 35, fc="#444", ec="k", alpha=0.85))
a.text(0, 17, "master\nØ60 x 35", color="w", ha="center", va="center")
a.add_patch(plt.Rectangle((-25, -4.3), 50, 4.0, fc="#4F7FB0", ec="k"))
a.plot([0, 60], [-6, -6], color="#4F7FB0", lw=4)
a.add_patch(plt.Rectangle((32, -14.5), 56, 6, fc="#9bb7d4", ec="k"))
a.text(60, -19.5, "ball plate 56 x 56 at C", ha="center", fontsize=8)
a.annotate("", (60, -40), (60, -14.5), arrowprops=dict(arrowstyle="->", color=RED, lw=2))
a.text(62, -36, "magnet 25.6 N\n(lift 24.4 N)", color=RED, fontsize=8)
a.plot([-21], [0], "k^", ms=10)
a.text(-21, -10, "pivot pad\n(270 deg, r 21)", ha="center", fontsize=8)
a.annotate("", (0, 4), (0, -6), arrowprops=dict(arrowstyle="->", color=BLUE, lw=2))
a.text(-27, 38, "clamp >= 110 N on the axis", color=BLUE, fontsize=8)
a.annotate("", (-21, -27), (60, -27), arrowprops=dict(arrowstyle="<->"))
a.text(20, -31, "81 mm lever vs 21 mm", ha="center", fontsize=8)
a.plot([70, 70], [-14.5, -8], color=GREEN, lw=2)
a.text(71, -5, "ball 2-3 line\n(3 deg rock pivot)", color=GREEN, fontsize=8)
a.set(xlim=(-45, 110), ylim=(-45, 45), aspect="equal", title="dock release: side view (deck Y to the right)",
      xlabel="deck Y from the plate centre [mm]", ylabel="z from interface T [mm]")
b = ax[1]
th = np.linspace(0, 2 * np.pi, 200)
b.plot(32 * np.cos(th), 32 * np.sin(th), color=GREEN, ls="--", label="Ø64 corridor (ICD-02 2.10)")
b.fill(30 * np.cos(th), 30 * np.sin(th), color="#444", alpha=0.6, label="master Ø60")
b.plot(32.4 * np.cos(th), 32.4 * np.sin(th) + 0, color=RED, lw=0.8, label="master sweep during the 3 deg rock r 32.4")
b.add_patch(plt.Rectangle((-28, 32), 56, 56, fc="none", ec="#4F7FB0", lw=1.5))
b.plot([0], [60], "o", color="#4F7FB0")
b.text(2, 62, "C (ball plate 56 x 56)", fontsize=8)
b.add_patch(plt.Rectangle((-40, 20), 80, 75, fc=GREY, ec="k", alpha=0.25))
b.text(-38, 90, "dock pad |x| <= 40 (below the plate: H_w + 22.7..36.7)", fontsize=7)
b.set(xlim=(-70, 70), ylim=(-45, 95), aspect="equal", title="top view at the dock (plate centre = Fz (0, -120))",
      xlabel="deck X [mm]", ylabel="deck Y from the plate centre [mm]")
b.legend(fontsize=7, loc="lower right")
fig.tight_layout()
fig.savefig(HERE / "dock_release.png", dpi=130)
plt.close(fig)
# ---------------------------------------------------------------- dock J4 margin (PM review Q7), from the arm check
import re  # noqa: E402
out = (HERE.parent / "calcs" / "atc_arm_check_output.txt").read_text()
lifts = [(float(a), float(b)) for a, b in re.findall(r"lift\s+(\d+) mm: joint margin\s+([\d.]+) deg", out)]
opts = re.findall(r"^  ((?:no wedge|B:|C:)[^\n]*?)\s+score\s+(-?[\d.]+) \((?:pass|FAIL)\), min joint margin\s+([\d.]+)", out, re.M)
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
ax[0].plot([l[0] for l in lifts], [l[1] for l in lifts], "o-", color=BLUE, label="5 deg wedge (design)")
ax[0].plot([0, 10, 20, 30, 40], [16.0, 13.7, 11.4, 9.1, 6.7], "s--", color=GREY, label="no wedge (submitted, arm check before Q7)")
ax[0].axhline(10, color=RED, lw=1.5, label="rule >= 10 deg")
ax[0].axvspan(0, 30, color=GREEN, alpha=0.08, label="vertical segment (ICD-02 2.3)")
ax[0].set(xlabel="vertical lift above the docked plate [mm]", ylabel="J4 margin to the URDF limit [deg]",
          title="PRS dock: J4 margin along the vertical lift (flange to the tool plate level)")
ax[0].legend(fontsize=8)
names = [o[0].replace("  <- design", "").strip() for o in opts]
vals = [float(o[2]) for o in opts]
cols = [GREEN if "<-" in o[0] else (RED if v < 10 else GREY) for o, v in zip(opts, vals)]
ax[1].barh(range(len(vals)), vals, color=cols)
ax[1].axvline(10, color=RED, lw=1.5)
for i, v in enumerate(vals):
    ax[1].text(v + 0.2, i, f"{v:.1f} deg", va="center", fontsize=8)
ax[1].set_yticks(range(len(vals)), names, fontsize=8)
ax[1].invert_yaxis()
ax[1].set(xlabel="min J4 margin on the full dock path (couple, 3 deg rock, lift 30) [deg]",
          title="options tried (calcs/atc_arm_check.py W); green = adopted")
fig.tight_layout()
fig.savefig(HERE / "dock_j4_options.png", dpi=130)
plt.close(fig)
print("wrote arm_path_clearance.png, clamp_cases.png, latch_torque.png, dock_release.png, dock_j4_options.png")
