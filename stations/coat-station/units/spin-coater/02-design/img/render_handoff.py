#!/usr/bin/env python3
"""CTS-SPN hand-off visuals (AGENTS.md 6a), generated from ../calcs/cts_params.py, never drawn by hand.

    python3 render_handoff.py        # numpy + matplotlib + pillow (tools/requirements.txt venv + matplotlib)

Outputs (this folder):
  handoff.png   side section along the paddle heading (approach, release, retreat, lift) + top view of the paddle
                over the chuck with the flat and the index window; key clearances written on the figure
  handoff.gif   the same section animated through approach -> place -> release -> retreat -> lift, with the minimum
                vertical clearance of the paddle to the bowl rim and to the raised lid on each frame
  layout.png    top view of the CTS zone: coater footprint, WET arm-side wall, PRS tray, arm base, insertion arrow
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.animation import FuncAnimation, PillowWriter  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import cts_params as P  # noqa: E402

Zs = P.Z_S
TIP = P.TINE_TIP_Y
C_BOWL, C_LID, C_PAD, C_WAF, C_CH = "#cfc8b4", "#b8b2a0", "#5577aa", "#d4af37", "#c9b48a"


def paddle_profile(s0, z_pad):
    """Side section of the paddle along its axis: tine (pad top at z_pad) from root to tip, level neck, rising neck.
    s0 = position of the paddle origin (wafer centre on the paddle) along the heading."""
    t = P.TINE_T
    pts_level = [(s0 + TIP, z_pad), (s0 - 104, z_pad), (s0 - 104, z_pad - t), (s0 + TIP, z_pad - t)]
    rise = [(s0 - 104, z_pad), (s0 - 170, z_pad + 60), (s0 - 176, z_pad + 56), (s0 - 104, z_pad - t)]
    return pts_level, rise


def draw_section(ax, s_pad, z_pad, wafer_on_paddle, lid_dz=P.LID_STROKE, title=""):
    ax.clear()
    r_in, r_out = P.BOWL_ID / 2, P.BOWL_OD / 2
    for sg in (-1, 1):
        ax.add_patch(Rectangle((sg * r_in if sg > 0 else -r_out, P.BOWL_FLOOR_Z[0]), r_out - r_in,
                               P.BOWL_RIM_Z - P.BOWL_FLOOR_Z[0], color=C_BOWL))
    ax.add_patch(Rectangle((-r_in, P.BOWL_FLOOR_Z[0]), 2 * r_in, P.BOWL_FLOOR_Z[1] - P.BOWL_FLOOR_Z[0], color=C_BOWL))
    ax.add_patch(Rectangle((-P.COLLAR_OD / 2, P.BOWL_FLOOR_Z[1]), P.COLLAR_OD, P.COLLAR_TOP - P.BOWL_FLOOR_Z[1],
                           color=C_BOWL))
    ax.add_patch(Rectangle((-P.CHUCK_D / 2, Zs - P.CHUCK_T), P.CHUCK_D, P.CHUCK_T, color=C_CH, zorder=2))
    ax.add_patch(Rectangle((-P.CHUCK_SKIRT_OD / 2, P.CHUCK_SKIRT_BOT), P.CHUCK_SKIRT_OD, Zs - P.CHUCK_T - P.CHUCK_SKIRT_BOT,
                           color=C_CH))
    # lid (raised by lid_dz)
    lu = P.LID_UNDERSIDE_Z + lid_dz
    ax.add_patch(Rectangle((-P.LID_TOP_D / 2, lu), P.LID_TOP_D, P.LID_TOP_T, color=C_LID))
    for sg in (-1, 1):
        x = P.SKIRT_OD / 2 - P.SKIRT_WALL if sg > 0 else -P.SKIRT_OD / 2
        ax.add_patch(Rectangle((x, P.SKIRT_BOT_Z + lid_dz), P.SKIRT_WALL, lu - P.SKIRT_BOT_Z - lid_dz, color=C_LID))
    ax.add_patch(Rectangle((-1.6, P.NOZZLE_TIP_Z + lid_dz), 3.2, lu - P.NOZZLE_TIP_Z - lid_dz, color="#888"))
    # wafer
    if wafer_on_paddle:
        ax.add_patch(Rectangle((s_pad - 50, z_pad + 0.5), 100, P.WAFER_T, color=C_WAF))
    else:
        ax.add_patch(Rectangle((-50, Zs), 100, P.WAFER_T, color=C_WAF))
    lvl, rise = paddle_profile(s_pad, z_pad)
    t = P.TINE_T
    # tines lie at |x_p| 43-53, beside the chuck (projected, light); root bar + neck on the section plane (solid)
    ax.add_patch(Rectangle((s_pad - 52, z_pad - t), 52 + TIP, t, color=C_PAD, alpha=0.35, zorder=1))
    ax.add_patch(Rectangle((s_pad - 104, z_pad - t), 104 - 44, t, color=C_PAD, zorder=3))
    ax.add_patch(Polygon(rise, color=C_PAD, alpha=0.6))
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xlim(-200, 110)
    ax.set_ylim(40, 215)
    ax.set_aspect("equal")
    ax.set_xlabel("along the insertion heading (mm, 0 = spindle axis)")
    ax.set_ylabel("z above the deck (mm)")
    ax.set_title(title, fontsize=9)
    ax.axhline(P.HEIGHT_CAP, color="r", lw=0.6, ls="--")
    ax.text(-198, P.HEIGHT_CAP + 2, "ICD-01 height cap 200", color="r", fontsize=7)


def clearances(s_pad, z_pad, wafer_on_paddle, lid_dz=P.LID_STROKE):
    """Vertical clearance of the paddle (tines) to the bowl rim where the tines overlap the rim, and of the wafer/paddle
    top to the raised skirt bottom where they overlap the lid footprint."""
    tine_bot = z_pad - P.TINE_T
    x0, x1 = s_pad - 176, s_pad + TIP
    over_rim = x1 > -P.BOWL_OD / 2 and x0 < P.BOWL_OD / 2
    c_rim = tine_bot - P.BOWL_RIM_Z if over_rim else float("nan")
    top = z_pad + (0.5 + P.WAFER_T if wafer_on_paddle else 0)
    c_lid = (P.SKIRT_BOT_Z + lid_dz) - top
    return c_rim, c_lid


# ---------------------------------------------------------------- key frames
A = P.A_APPROACH
far = -230.0
keys = [  # (name, s_pad, pad-top z, wafer on paddle)
    ("approach (free space, Z_s + A)", far, Zs + A, True),
    ("over the seat at Z_s + A", 0.0, Zs + A, True),
    ("hover Z_s + 2", 0.0, Zs + 2, True),
    ("place (pad top = Z_s)", 0.0, Zs, False),
    ("release (pad top Z_s - 3)", 0.0, Zs - P.RELEASE_DEPTH, False),
    (f"retreat {P.RETREAT_L:.0f} mm (turned {P.RETREAT_TH:.0f}° toward +X)", -P.RETREAT_L, Zs - P.RELEASE_DEPTH, False),
    ("lift to Z_s + A", -P.RETREAT_L, Zs + A, False),
    ("leave", far, Zs + A, False),
]

fig, axs = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw=dict(width_ratios=[1.35, 1]))
ax = axs[0]
draw_section(ax, 0.0, Zs - P.RELEASE_DEPTH, False, title=f"Section along the paddle heading: release pose, lid raised {P.LID_STROKE:.0f} mm")
lvl_r, _ = paddle_profile(-P.RETREAT_L, Zs - P.RELEASE_DEPTH)
ax.add_patch(Polygon(lvl_r, fill=False, ec=C_PAD, ls="--"))
lvl_a, _ = paddle_profile(0, Zs + A)
ax.add_patch(Polygon(lvl_a, fill=False, ec=C_PAD, ls=":"))
ax.add_patch(Rectangle((-50, Zs + A + 0.5), 100, P.WAFER_T, fill=False, ec=C_WAF, ls=":"))
ax.annotate(f"seat {Zs - P.BOWL_RIM_Z:.0f} mm proud of the rim (ICD-03 ≥ 8)", (60, P.BOWL_RIM_Z), (10, 70),
            fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.annotate(f"tine {Zs - P.RELEASE_DEPTH - P.TINE_T - P.BOWL_RIM_Z:.0f} mm over the rim at release",
            (-75, P.BOWL_RIM_Z), (-195, 90), fontsize=8, arrowprops=dict(arrowstyle="->"))
skirt_r = P.SKIRT_BOT_Z + P.LID_STROKE
ax.annotate(f"raised skirt {skirt_r - (Zs + A + 0.5 + P.WAFER_T):.0f} mm over the wafer at approach (A = {A:.0f})",
            (40, skirt_r), (-195, 180), fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.text(-195, 48, f"solid: release · dotted: approach (wafer on paddle) · dashed: after the {P.RETREAT_L:.0f} mm retreat\n"
        "light blue = tines, projected (they run at |x_p| 43-53, beside the Ø60 chuck); dark = root bar + neck", fontsize=7)

# top view: paddle Fp over the chuck, flat, root pad, index window
ax = axs[1]
ax.set_aspect("equal")
ax.add_patch(Circle((0, 0), P.BOWL_OD / 2, color=C_BOWL))
ax.add_patch(Circle((0, 0), P.BOWL_ID / 2, color="w"))
th = np.linspace(-math.pi, math.pi, 400)
wx, wy = 50 * np.cos(th), 50 * np.sin(th)
flat = wy > P.FLAT_DIST                       # flat toward +Y_p (ICD-03 3.2)
wy = np.where(flat, P.FLAT_DIST, wy)
ax.add_patch(Polygon(np.c_[wx, wy], color=C_WAF, alpha=0.7))
ax.add_patch(Circle((0, 0), P.CHUCK_D / 2, color=C_CH, alpha=0.9))
for sg in (-1, 1):
    ax.add_patch(Rectangle((sg * P.TINE_X[0] if sg > 0 else -P.TINE_X[1], -52), P.TINE_X[1] - P.TINE_X[0], 52 + TIP,
                           color=C_PAD, alpha=0.75))
ax.add_patch(Rectangle((-P.TINE_X[1], -56), 2 * P.TINE_X[1], 12, color=C_PAD, alpha=0.75))
ax.add_patch(Rectangle((-6, -104), 12, 48, color=C_PAD, alpha=0.75))
for (x, y) in (P.ROOT_PAD,) + P.TINE_PADS:
    ax.add_patch(Circle((x, y), P.PAD_D / 2, color="#1f2f4f"))
win = 180 - math.degrees(math.atan(P.FLAT_HALF_CHORD / P.FLAT_DIST)) - math.degrees(math.atan(4 / 48.5))
for a in (90 - 15, 90 + 15):
    ax.plot([0, 62 * math.cos(math.radians(a))], [0, 62 * math.sin(math.radians(a))], "g--", lw=1)
ax.text(-48, 64, "index stop ±15° (R08)", color="g", fontsize=8)
ax.text(-75, -118, f"flat may sit within ±{win:.0f}° of +Y_p and still miss the root pad", fontsize=8)
# retreat direction in Fp: -Y_p turned RETREAT_TH toward deck +X (= toward +x_p for a heading of about 68°)
lat = P.RETREAT_L * math.sin(math.radians(P.RETREAT_TH))
ax.annotate("", (lat, -P.RETREAT_L - 40), (0, -40), arrowprops=dict(arrowstyle="-|>", color="m", lw=1.5))
ax.text(lat + 3, -P.RETREAT_L - 38, f"retreat {P.RETREAT_L:.0f} mm, {P.RETREAT_TH:.0f}° → {lat:.1f} mm sideways\n"
        f"(tine–chuck gap {P.TINE_X[0] - P.CHUCK_D / 2 - lat:.1f} mm left)", color="m", fontsize=7)
ax.annotate("root pad (0, −48.5)", P.ROOT_PAD, (25, -75), fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.annotate(f"tine–chuck gap {P.TINE_X[0] - P.CHUCK_D / 2:.0f} mm", (P.TINE_X[0], 0), (55, 30), fontsize=8,
            arrowprops=dict(arrowstyle="->"))
ax.set_xlim(-95, 95)
ax.set_ylim(-125, 85)
ax.set_title(f"Paddle frame Fp over the chuck (insertion +Y_p = deck heading {P.HEADING:.0f}°)", fontsize=9)
ax.set_xlabel("x_p (mm)")
ax.set_ylabel("y_p (mm)")
fig.suptitle(f"CTS-SPN wafer hand-off (ICD-03): bowl rim 14 mm under the seat, lid raised {P.LID_STROKE:.0f} mm, "
             f"{P.RETREAT_L:.0f} mm retreat turned {P.RETREAT_TH:.0f}° toward +X, then lift",
             fontsize=11)
fig.tight_layout()
fig.savefig(HERE / "handoff.png", dpi=110)
plt.close(fig)

# ---------------------------------------------------------------- animation
frames = []
for (n0, s0, z0, w0), (n1, s1, z1, w1) in zip(keys[:-1], keys[1:]):
    steps = max(3, int(max(abs(s1 - s0), abs(z1 - z0)) / 12))
    for i in range(steps):
        f = i / steps
        frames.append((n1, s0 + (s1 - s0) * f, z0 + (z1 - z0) * f, w0 if f < 0.5 else w1))
frames.append(keys[-1][:1] + keys[-1][1:])
fig, ax = plt.subplots(figsize=(8.5, 5.2))


def upd(k):
    n, s, z, w = frames[k]
    c_rim, c_lid = clearances(s, z, w)
    rim = "—" if math.isnan(c_rim) else f"{c_rim:5.1f}"
    draw_section(ax, s, z, w, title=f"{n}   ·   tine over bowl rim: {rim} mm   ·   wafer/paddle under raised skirt: "
                 f"{c_lid:5.1f} mm")
    return []


anim = FuncAnimation(fig, upd, frames=len(frames))
anim.save(HERE / "handoff.gif", writer=PillowWriter(fps=6), dpi=80)
plt.close(fig)
mins = [clearances(s, z, w) for _, s, z, w in frames]
print(f"handoff.gif: {len(frames)} frames; min tine-over-rim {np.nanmin([m[0] for m in mins]):.1f} mm, "
      f"min under raised skirt {min(m[1] for m in mins):.1f} mm")

# ---------------------------------------------------------------- layout top view
fig, ax = plt.subplots(figsize=(9, 6))
ox, oy = P.STATION_XY
ax.add_patch(Rectangle((330, 650), 290, 200, fill=False, ec="#c8a46f", lw=1.5))
ax.text(335, 838, "CTS zone x 330–620, y 650–850", fontsize=8, color="#8a6a30", va="center")
ax.add_patch(Rectangle((0, 550), 300, 300, color="#6fb0c8", alpha=0.3))
ax.text(10, 560, "WET sub-enclosure,\narm-side wall x ≤ 300 (≤ 400 high)", fontsize=8)
ax.add_patch(Rectangle((790 - 162.75, 640 - 162.75), 325.5, 325.5, color="#7a8ca8", alpha=0.3))
ax.text(640, 790, "PRS-MFR tray", fontsize=8)
ax.add_patch(Rectangle((155, 185), 240, 250, color="#b08fc8", alpha=0.25))
ax.text(160, 420, "RCK", fontsize=8)
ax.axhline(810, color="k", lw=1)
ax.text(640, 818, "enclosure inner face y 810", fontsize=8)
B = P.BASE
ax.add_patch(Rectangle((ox + B["x0"], oy + B["y0"]), B["x1"] - B["x0"], B["y1"] - B["y0"], color="#c7cbd1"))
ax.add_patch(Circle((ox, oy), P.BOWL_OD / 2, color=C_BOWL))
ax.add_patch(Circle((ox, oy), P.CHUCK_D / 2, color=C_CH))
mx, my = P.MOTOR_XY
ax.add_patch(Circle((ox + mx, oy + my), 21, color="#2b2d31"))
cx, cy = P.CYL_XY
ax.add_patch(Rectangle((ox + cx - 15, oy + cy - 21), 30, 42, color="#9aa"))
ax.add_patch(Rectangle((ox + P.TRAY_X[0], oy - 77), P.TRAY_X[1] - P.TRAY_X[0], 154, color="#eee", ec="#999"))
ax.add_patch(Circle((480, 400), 46, color="#888"))
ax.text(440, 340, "arm base (480, 400)", fontsize=8)
u = (math.cos(math.radians(P.HEADING)), math.sin(math.radians(P.HEADING)))
ax.annotate("", (ox, oy), (ox - 160 * u[0], oy - 160 * u[1]), arrowprops=dict(arrowstyle="-|>", color=C_PAD, lw=2))
ax.text(ox - 150 * u[0] + 8, oy - 150 * u[1], f"paddle heading {P.HEADING:.0f}°", color=C_PAD, fontsize=8)
ax.plot([510, 510], [640, 820], "r--", lw=0.8)
ax.text(512, 625, "x = 510 (ARM-INT)", color="r", fontsize=7)
ax.text(ox - 60, oy - 5, f"spindle ({ox:.0f}, {oy:.0f})", fontsize=8)
ax.text(20, 320, f"coater base x {ox + B['x0']:.0f}–{ox + B['x1']:.0f}, "
        f"y {oy + B['y0']:.0f}–{oy + B['y1']:.0f}; {790 - 162.75 - ox - B['x1']:.0f} mm to the PRS tray, 5 mm to the back wall", fontsize=8)
ax.set_xlim(0, 1000)
ax.set_ylim(300, 850)
ax.set_aspect("equal")
ax.set_title("CTS-SPN in the bench frame (top view, mm)")
fig.tight_layout()
fig.savefig(HERE / "layout.png", dpi=110)
print("wrote handoff.png, handoff.gif, layout.png")
