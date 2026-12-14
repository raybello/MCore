#!/usr/bin/env python3
"""CUR-HOT hand-off and layout visuals (AGENTS.md 6a), generated from ../calcs/cur_params.py and the calcs outputs,
never drawn by hand.

    python3 render_handoff.py                      # numpy + matplotlib + pillow
    python3 tools/render.py gif --script <this>:frame --param s --range 0 1 --frames 40 ...   # 3D hand-off GIF

Outputs (this folder):
  handoff.png             top view of the plate with the paddle footprint (+-1.5 mm DR-03), channels, pins, guides,
                          heaters; section along the tine line at release with the vertical clearances
  handoff.gif             the section animated: approach -> place -> release -> retreat -> lift, clearances per frame
  layout.png              CUR zone: housing, lid swing, RCK zone before/after (corner released), rack slots old/new,
                          WET envelope, enclosure inner face, arm base keep-out, insertion heading
  arm_path_clearance.png  arm-link distance to the nearest other station along the CUR hand-off path and the WIO
                          paths past CUR (cur_arm_check_traces.json), with the 20 mm rule
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import cur_params as P  # noqa: E402

Zs = P.Z_S
TIP = P.TINE_TIP_Y
TOP = P.PLATE_TOP_Z
FLOOR = TOP - P.GROOVE_D


def path_state(s):
    """Paddle pad-top height and position along y_p (0 = wafer centre) for s in [0, 1]; wafer on paddle or seat."""
    segs = [("approach", 0.15), ("descend", 0.25), ("place", 0.10), ("release", 0.10), ("retreat", 0.25), ("lift", 0.15)]
    acc = 0.0
    for nm, w in segs:
        if s <= acc + w or nm == "lift":
            u = min(max((s - acc) / w, 0.0), 1.0)
            break
        acc += w
    if nm == "approach":
        return nm, -60 * (1 - u), Zs + P.A_APPROACH, True
    if nm == "descend":
        return nm, 0.0, Zs + P.A_APPROACH - u * (P.A_APPROACH - 2.0), True
    if nm == "place":
        return nm, 0.0, Zs + 2.0 - 2.0 * u, u < 1.0
    if nm == "release":
        return nm, 0.0, Zs - P.RELEASE_DEPTH * u, False
    if nm == "retreat":
        return nm, -P.RETREAT_L * u, Zs - P.RELEASE_DEPTH, False
    return nm, -P.RETREAT_L, Zs - P.RELEASE_DEPTH + u * (P.A_APPROACH + P.RELEASE_DEPTH), False


# ---------------------------------------------------------------- 3D frame for tools/render.py gif --script
_CACHE = {}


def frame(s=0.0):
    import cadquery as cq
    if "unit" not in _CACHE:
        asm = cq.importers.importStep(str(HERE.parent / "cad" / "CUR-HOT_lid-open.step"))
        _CACHE["unit"] = asm
    nm, yp, zpad, won = path_state(float(s))
    rot = P.HEADING - 90.0

    def fpbox(x0, x1, y0, y1, z0, z1):
        return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0 + yp, z0))
                .rotate((0, 0, 0), (0, 0, 1), rot))
    pad = fpbox(P.TINE_X[0], P.TINE_X[1], P.ROOT_Y, TIP, zpad - P.TINE_T, zpad).union(
        fpbox(-P.TINE_X[1], -P.TINE_X[0], P.ROOT_Y, TIP, zpad - P.TINE_T, zpad)).union(
        fpbox(-P.TINE_X[1], P.TINE_X[1], P.ROOT_Y - 12, P.ROOT_Y, zpad - P.TINE_T, zpad)).union(
        fpbox(-10, 10, -104, P.ROOT_Y - 12, zpad - P.TINE_T, zpad)).union(
        fpbox(-10, 10, -150, -104, zpad - P.TINE_T, zpad + 40))
    out = [("CUR-HOT unit, lid open", _CACHE["unit"]), ("ARM-WEE paddle (allocation, ICD-03 3.2)", pad)]
    if won:
        wz = zpad + 0.5
        w = cq.Workplane("XY").workplane(offset=wz).circle(P.WAFER_D / 2).extrude(P.WAFER_T).translate(
            (0, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 0)
        cx, cy = P.fp_to_fh(0, yp)
        out.append(("wafer", w.translate((cx, cy, 0))))
    return out


# ---------------------------------------------------------------- 2-D figures
def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.animation import FuncAnimation, PillowWriter
    from matplotlib.patches import Circle, Polygon, Rectangle

    C_PL, C_CUT, C_PAD, C_WAF, C_HOUSE = "#b9bdc2", "#e8e9eb", "#5577aa", "#d4af37", "#8f949a"

    def fp_poly(pts):
        return [P.fp_to_fh(x, y) for x, y in pts]

    # ----------------------------------------------------- handoff.png
    fig, ax = plt.subplots(1, 2, figsize=(13, 6), dpi=130, gridspec_kw=dict(width_ratios=[1, 1.25]))
    a = ax[0]
    h = P.PLATE / 2
    a.add_patch(Rectangle((-P.HOUSING / 2, -P.HOUSING / 2), P.HOUSING, P.HOUSING, fc="none", ec=C_HOUSE, lw=1.5))
    a.add_patch(Rectangle((-h, -h), P.PLATE, P.PLATE, fc=C_PL, ec="k", lw=0.8))
    for sgn in (-1, 1):
        g0, g1 = sorted((sgn * P.GROOVE_X[0], sgn * P.GROOVE_X[1]))
        a.add_patch(Polygon(fp_poly([(g0, -150), (g1, -150), (g1, 150), (g0, 150)]), fc=C_CUT, ec="0.5", lw=0.5,
                            clip_on=True))
    a.add_patch(Polygon(fp_poly([(-P.GROOVE_X[1], -150), (P.GROOVE_X[1], -150), (P.GROOVE_X[1], P.ROOT_CUT_Y),
                                 (-P.GROOVE_X[1], P.ROOT_CUT_Y)]), fc=C_CUT, ec="0.5", lw=0.5))
    clip = Rectangle((-h, -h), P.PLATE, P.PLATE, transform=a.transData)
    for p_ in a.patches[2:]:
        p_.set_clip_path(clip)
    th = np.linspace(0, 2 * np.pi, 200)
    wx, wy = 50 * np.cos(th), 50 * np.sin(th)
    keep = wy <= P.FLAT_DIST
    a.plot(*zip(*[P.fp_to_fh(x, y) for x, y in zip(wx[keep], wy[keep])]), color=C_WAF, lw=2, label="wafer Ø100 (flat to the tip)")
    for sgn in (-1, 1):                          # tine footprint grown by DR-03
        x0, x1 = sorted((sgn * (P.TINE_X[0] - P.DR03), sgn * (P.TINE_X[1] + P.DR03)))
        a.add_patch(Polygon(fp_poly([(x0, P.ROOT_Y), (x1, P.ROOT_Y), (x1, TIP + P.DR03), (x0, TIP + P.DR03)]),
                            fc="none", ec=C_PAD, lw=1.2, ls="--"))
        hx = sgn * P.HEATER_X
        a.plot(*zip(P.fp_to_fh(hx, P.HEATER_Y[0]), P.fp_to_fh(hx, P.HEATER_Y[1])), "r-", lw=3, alpha=0.6)
    a.add_patch(Polygon(fp_poly([(-P.TINE_X[1] - P.DR03, P.ROOT_Y - 12), (P.TINE_X[1] + P.DR03, P.ROOT_Y - 12),
                                 (P.TINE_X[1] + P.DR03, P.ROOT_Y + P.DR03), (-P.TINE_X[1] - P.DR03, P.ROOT_Y + P.DR03)]),
                        fc="none", ec=C_PAD, lw=1.2, ls="--"))
    for ang in P.PIN_ANG:
        a.add_patch(Circle(P.fp_to_fh(P.PIN_R * math.cos(math.radians(ang)), P.PIN_R * math.sin(math.radians(ang))),
                           P.PIN_D / 2, color="w", ec="k", zorder=5))
    for (xp, yp) in P.GUIDE_FP:
        r = math.hypot(xp, yp)
        a.add_patch(Circle(P.fp_to_fh(xp * (r + P.GUIDE_D / 2) / r, yp * (r + P.GUIDE_D / 2) / r), P.GUIDE_D / 2,
                           color="#c9b48a", ec="k", zorder=5))
    a.annotate("", xy=P.fp_to_fh(0, 70), xytext=P.fp_to_fh(0, -120), arrowprops=dict(arrowstyle="->", color=C_PAD, lw=2))
    a.text(*P.fp_to_fh(6, -110), "paddle in, heading 135°", color=C_PAD, fontsize=8)
    # nearest guide to a grown tine, in Fp
    gmin = min(abs(abs(xp * (math.hypot(xp, yp) + P.GUIDE_D / 2) / math.hypot(xp, yp)) - (P.TINE_X[0] - P.DR03)) - P.GUIDE_D / 2
               for xp, yp in P.GUIDE_FP[:2])
    a.set_title(f"Top view (unit frame, bench axes). Channels |x_p| {P.GROOVE_X[0]:.1f}-{P.GROOVE_X[1]:.1f}, root cut "
                f"y_p < {P.ROOT_CUT_Y:.1f}\npins (white) r {P.PIN_R:.0f}, edge guides (tan) {gmin:.1f} mm from the "
                "grown tine footprint (dashed); heaters red", fontsize=8)
    a.set_xlim(-100, 100); a.set_ylim(-100, 100); a.set_aspect("equal"); a.legend(fontsize=7, loc="upper right")
    a.set_xlabel("x (mm)"); a.set_ylabel("y (mm)")

    def section(b, yp_pad, zpad, wafer_on, title=""):
        b.clear()
        # along the tine line x_p = 48: plate only where |x_p| outside the channel -> along the line the channel floor
        b.add_patch(Rectangle((-75 * math.sqrt(2), FLOOR - (P.PLATE_T - P.GROOVE_D)), 150 * math.sqrt(2),
                              P.PLATE_T - P.GROOVE_D, color=C_PL))
        b.add_patch(Rectangle((-75 * math.sqrt(2), P.RIM_Z - 30), 150 * math.sqrt(2), 2, color=C_HOUSE, alpha=0.4))
        b.plot([-130, 130], [P.RIM_Z, P.RIM_Z], color=C_HOUSE, lw=2)
        b.text(-128, P.RIM_Z - 3.5, f"housing rim z {P.RIM_Z:.0f}", fontsize=7, color="0.3")
        b.plot([-130, 130], [TOP, TOP], "k:", lw=0.8)
        b.text(-128, TOP + 0.6, f"plate top z {TOP:.1f} (island beside the channel)", fontsize=7)
        b.text(-128, FLOOR - 3.5, f"channel / root-cut floor z {FLOOR:.1f}", fontsize=7)
        b.add_patch(Rectangle((P.ROOT_Y - 12 + yp_pad, zpad - P.TINE_T), TIP - P.ROOT_Y + 12, P.TINE_T, color=C_PAD))
        b.plot([-104 + yp_pad, P.ROOT_Y - 12 + yp_pad], [zpad - 1.5, zpad - 1.5], color=C_PAD, lw=4)
        b.plot([-104 + yp_pad, -170 + yp_pad], [zpad - 1.5, zpad + 58], color=C_PAD, lw=4)
        wz = zpad + 0.5 if wafer_on else Zs
        b.add_patch(Rectangle((-50 + (yp_pad if wafer_on else 0), wz), 100, P.WAFER_T, color=C_WAF))
        b.add_patch(Rectangle((-1.5 + P.PIN_R * 0.5, TOP), 3, P.GAP_PIN, color="k"))
        clr = (zpad - P.TINE_T) - FLOOR
        b.set_title(title + f"\ntine underside {clr:.1f} mm above the channel floor; {zpad - P.TINE_T - P.RIM_Z:.1f} mm "
                    "above the rim", fontsize=8)
        b.set_xlim(-180, 120); b.set_ylim(P.RIM_Z - 12, Zs + 70)
        b.set_xlabel("y_p along the paddle (mm, 0 = wafer centre)"); b.set_ylabel("z above the deck (mm)")

    section(ax[1], 0.0, Zs - P.RELEASE_DEPTH, False, "Section along a tine at release (pad top Z_s - 3, ICD-03 3.4)")
    fig.suptitle(f"CUR-HOT hand-off: seat Z_s {Zs:.0f}, heading {P.HEADING:.0f}°, A {P.A_APPROACH:.0f}, retreat "
                 f"{P.RETREAT_L:.0f} mm; ICD-03 3.3 needs ≥ 8 mm under the paddle footprint: channel {P.GROOVE_D} mm, "
                 f"rim {Zs - P.RIM_Z:.0f} mm", fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE / "handoff.png")
    plt.close(fig)

    # ----------------------------------------------------- handoff.gif
    fig, b = plt.subplots(figsize=(8, 4.5), dpi=100)
    S = np.linspace(0, 1, 48)

    def upd(i):
        nm, yp, zp, won = path_state(S[i])
        section(b, yp, zp, won, f"{nm}: pad top z {zp:.1f}, paddle {yp:+.0f} mm along y_p")
        return []
    anim = FuncAnimation(fig, upd, frames=len(S), blit=False)
    anim.save(HERE / "handoff.gif", writer=PillowWriter(fps=8))
    plt.close(fig)

    # ----------------------------------------------------- layout.png
    fig, a = plt.subplots(figsize=(9, 7.5), dpi=130)
    a.add_patch(Rectangle((0, 0), 1000, 850, fc="none", ec="k"))
    a.add_patch(Rectangle((40, 40), 920, 770, fc="none", ec="0.5", ls="--"))
    a.text(42, 815, "enclosure inner face (40 mm band)", fontsize=7, color="0.4")
    a.add_patch(Rectangle((42, 552), 258, 256, fc="#7fa7d9", alpha=0.3, ec="#3b6fb6"))
    a.text(60, 700, "WET-EXH sub-enclosure\n(arm-side wall x ≤ 300; 285 fixed)", fontsize=7)
    a.add_patch(Polygon([(155, 185), (395, 185), (395, 435), (155, 435)], fc="none", ec="#c06030", ls=":", lw=1.2))
    a.add_patch(Polygon([(155, 185), (395, 185), (395, 435), (260, 435), (260, 338), (155, 338)], fc="#f0b080",
                        alpha=0.35, ec="#c06030", lw=1.5))
    a.text(300, 190, "RCK zone (proposed: corner x<260, y>338 to CUR)", fontsize=7, color="#c06030")
    for (x, y), lab in (((195, 305), "1"), ((275, 305), "2"), ((355, 305), "3"), ((325, 395), "6")):
        a.add_patch(Rectangle((x - 30, y - 30), 60, 60, fc="none", ec="#c06030")); a.text(x - 4, y - 4, lab, fontsize=8)
    for (x, y), lab in (((325, 225), "4"), ((245, 385), "5")):
        a.add_patch(Rectangle((x - 30, y - 30), 60, 60, fc="none", ec="0.6", ls=":")); a.text(x - 4, y - 4, lab, fontsize=8, color="0.5")
    for (x, y), lab in (((355, 225), "4'"), ((275, 225), "5'")):
        a.add_patch(Rectangle((x - 30, y - 30), 60, 60, fc="#f0b080", ec="#c06030", lw=1.5)); a.text(x - 6, y - 4, lab, fontsize=8)
    cx, cy = P.STATION_XY
    H = P.HOUSING / 2
    a.add_patch(Rectangle((35, 395), 150, 150, fc="none", ec="0.5", ls=":"))
    a.text(36, 548, "old CUR envelope (35-185, 395-545)", fontsize=6, color="0.4")
    a.add_patch(Rectangle((cx - H, cy - H), 2 * H, 2 * H, fc="#d9534f", alpha=0.25, ec="#b03a2e", lw=1.5))
    a.add_patch(Rectangle((cx - 75, cy - 75), 150, 150, fc="none", ec="#b03a2e"))
    ax0, ax1, ay0, ay1 = P.ACT_BOX
    a.add_patch(Rectangle((cx + ax0, cy + ay0), ax1 - ax0, ay1 - ay0, fc="#b03a2e", alpha=0.4))
    a.add_patch(Circle((cx, cy), 50, fc="none", ec="#d4af37", lw=1.5))
    a.text(cx - 60, cy - 5, f"CUR-HOT\nwafer ({cx:.0f}, {cy:.0f})\nhousing {cx - H:.0f}-{cx + H:.0f} x {cy - H:.0f}-{cy + H:.0f}",
           fontsize=7)
    hd = math.radians(P.HEADING)
    a.annotate("", xy=(cx, cy), xytext=(cx - 160 * math.cos(hd), cy - 160 * math.sin(hd)),
               arrowprops=dict(arrowstyle="->", color="#3355aa", lw=2))
    a.add_patch(Circle((480, 400), 100, fc="none", ec="k", ls="--")); a.plot(480, 400, "k+")
    a.text(470, 300, "arm base\nkeep-out r100", fontsize=7)
    a.add_patch(Rectangle((45, 42), 130, 106, fc="#9ccc65", alpha=0.3)); a.text(50, 90, "WIO cassette", fontsize=7)
    a.add_patch(Rectangle((190, 42), 135, 106, fc="#9ccc65", alpha=0.3)); a.text(195, 90, "WIO prealigner", fontsize=7)
    a.add_patch(Rectangle((357, 651), 260, 154, fc="#cccccc", alpha=0.4)); a.text(420, 720, "CTS-SPN", fontsize=7)
    a.set_xlim(0, 640); a.set_ylim(0, 850); a.set_aspect("equal")
    a.set_title("CUR-HOT position (bench frame, mm). Old CUR envelope dotted, rack slots 4/5 old dotted, new 4'/5'",
                fontsize=9)
    fig.tight_layout()
    fig.savefig(HERE / "layout.png")
    plt.close(fig)

    # ----------------------------------------------------- arm_path_clearance.png
    tr = json.loads((HERE.parent / "calcs" / "cur_arm_check_traces.json").read_text())
    fig, ax = plt.subplots(2, 1, figsize=(10, 6.5), dpi=130, sharex=False)
    d = tr.get("CUR hand-off (design)", [])
    if d:
        s_ = [r[1] for r in d]
        ax[0].plot(s_, [r[2] for r in d], label="other stations (rule ≥ 20)")
        ax[0].plot(s_, [r[3] for r in d], label="own station CUR (rule ≥ 10)")
        ax[0].plot(s_, [r[5] for r in d], label="walls (rule ≥ 30)")
        ax2 = ax[0].twinx(); ax2.plot(s_, [r[4] for r in d], "k:", lw=1, label="joint margin (deg, rule ≥ 10)")
        ax2.set_ylabel("joint margin (deg)")
        for x_, nm in ((0, "approach"), (P.A_APPROACH, "release"), (P.A_APPROACH + 3, "retreat"),
                       (P.A_APPROACH + 3 + P.RETREAT_L, "lift")):
            ax[0].axvline(x_, color="0.85"); ax[0].text(x_ + 1, 5, nm, fontsize=7)
        ax[0].axhline(20, color="r", ls="--", lw=0.8)
        mn = min(r[2] for r in d)
        ax[0].set_title(f"CUR hand-off (seat {Zs:.0f}, heading {P.HEADING:.0f}°): nearest other station ≥ {mn:.1f} mm, "
                        f"joint margin ≥ {min(r[4] for r in d):.1f}° along the whole path", fontsize=9)
        ax[0].set_ylim(0, 200); ax[0].legend(fontsize=7, loc="upper right"); ax[0].set_ylabel("arm-link clearance (mm)")
    for k, v in tr.items():
        if k.startswith("WIO"):
            ax[1].plot([r[1] for r in v], [r[2] for r in v], label=f"{k}: min {min(r[2] for r in v):.1f}")
    ax[1].axhline(20, color="r", ls="--", lw=0.8)
    ax[1].set_ylim(-10, 120); ax[1].legend(fontsize=7); ax[1].set_xlabel("path length (mm)")
    ax[1].set_ylabel("nearest other station (mm)")
    ax[1].set_title("WIO hand-offs past the CUR front edge: ARM-INT's generic 130 mm retreat vs seat-sized retreats (Q3)",
                    fontsize=9)
    fig.tight_layout()
    fig.savefig(HERE / "arm_path_clearance.png")
    plt.close(fig)
    print("wrote handoff.png, handoff.gif, layout.png, arm_path_clearance.png")


if __name__ == "__main__":
    main()
