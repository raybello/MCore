#!/usr/bin/env python3
"""ARM-RCK plots from the calcs (matplotlib). Run from anywhere after calcs/rck_arm_check.py:

    python3 img/render_rck.py      # writes img/layout_before_after.png, arm_path_clearance.png, magnet_pull.png,
                                   # capture.png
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
CALC = HERE.parent / "calcs"
sys.path.insert(0, str(CALC))
import rck_params as P  # noqa: E402

plt.rcParams.update({"font.size": 9})


def plan_outline(pts):
    """2D convex hull of a cloud (for drawing)."""
    from scipy.spatial import ConvexHull
    xy = pts[:, :2]
    h = ConvexHull(xy)
    return xy[h.vertices]


def draw_layout(ax, slots, title, M):
    cl = M.slot_clouds(slots)
    # zone, keep-outs, stations
    ax.add_patch(Polygon([(155, 185), (395, 185), (395, 435), (260, 435), (260, 338), (155, 338)], closed=True,
                         fill=False, ls="--", ec="#444", lw=1.2, label="RCK zone (ICD-01 1.3)"))
    ax.add_patch(Rectangle((132, 186), 182, 78, fill=False, ls=":", ec="#8a5", lw=1.2, label="ARM-WEE bay (MCORE-187)"))
    ax.add_patch(Circle((480, 400), 100, fill=False, ec="#c33", lw=1.2, label="arm-base keep-out r 100"))
    for b in M.station_boxes():
        if b.station in ("ENC",):
            continue
        x0, y0, x1, y1 = b.lo[0] * 1e3, b.lo[1] * 1e3, b.hi[0] * 1e3, b.hi[1] * 1e3
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#ddd", ec="#999", lw=0.6, alpha=0.6))
        if b.station in ("CUR", "WIO", "FDR", "CTS", "WET") and ("housing" in b.name or "cassette" in b.name
                                                                   or "prealigner" in b.name or "feeders" in b.name):
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, b.name.split(" ")[0] + "\n" + " ".join(b.name.split(" ")[1:]),
                    ha="center", va="center", fontsize=7, color="#555")
    cols = plt.cm.tab10(np.linspace(0, 1, 10))
    for i, (k, v) in enumerate(sorted(cl.items())):
        c = cols[i]
        ax.add_patch(Polygon(plan_outline(v["tool"]), closed=True, fc=c, alpha=0.25, ec=c, lw=1))
        ax.add_patch(Polygon(plan_outline(v["cradle"]), closed=True, fc="none", ec=c, lw=1, ls="--"))
        x, y = v["xy"]
        ax.plot(x, y, "o", color=c, ms=4)
        hx, hy = math.cos(math.radians(v["yaw"] + 90)), math.sin(math.radians(v["yaw"] + 90))
        ax.annotate("", (x + 40 * hx, y + 40 * hy), (x, y), arrowprops=dict(arrowstyle="->", color=c, lw=1))
        ax.text(x - 8, y - 14, f"{k} {v['name']}", fontsize=8, color="k", weight="bold")
    ax.set_xlim(60, 640)
    ax.set_ylim(40, 640)
    ax.set_aspect("equal")
    ax.set_title(title)
    ax.set_xlabel("deck x (mm)")
    ax.set_ylabel("deck y (mm)")
    ax.grid(alpha=0.25)


def main():
    import rck_model as M
    M.use_scene(False)
    base = {1: ("scribe", "D", (195.0, 305.0), 150.0), 2: ("probe", "D", (275.0, 305.0), -150.0),
            3: ("dispense", "D", (355.0, 305.0), -150.0), 4: ("nozzle", "D", (355.0, 225.0), -120.0),
            5: ("fork", "F", (275.0, 225.0), 90.0), 6: ("spare", "D", (325.0, 395.0), -180.0)}
    fig, axs = plt.subplots(1, 2, figsize=(14, 7.2))
    draw_layout(axs[0], base, "Before: ICD-01 1.3 slots, ARM-ATC best yaws\n(docking-tool envelopes overlap: calc B)", M)
    draw_layout(axs[1], P.SLOTS, "After: 5 tools, docking plates at z 120, fork moved (design Q1, Q2)\n(pairs >= 5 mm, every pick path passes: arm check R, P)", M)
    axs[0].legend(loc="upper right", fontsize=7)
    fig.suptitle("ARM-RCK slot layout: parked tools (filled: tool envelope, dashed: cradle), arrow = Fm +Y (hanging side)")
    fig.tight_layout()
    fig.savefig(HERE / "layout_before_after.png", dpi=130)
    plt.close(fig)

    tr = json.loads((CALC / "rck_arm_check_traces.json").read_text())
    fig, axs = plt.subplots(2, 3, figsize=(14, 7), sharey=False)
    for ax, k in zip(axs.ravel(), sorted(P.SLOTS)):
        t = tr["traces"].get(f"slot {k}")
        if not t:
            continue
        s = np.array([r[1] for r in t])
        ax.plot(s, [r[2] for r in t], label="to other stations (>= 20)")
        ax.plot(s, [r[3] for r in t], label="arm links to the rack (>= 10)")
        ax.plot(s, [r[4] for r in t], label="master + tool to other slots (>= 5)")
        ax.plot(s, [r[5] for r in t], "--", label="joint margin deg (>= 10)")
        ax.axhline(20, color="r", lw=0.6)
        ax.axhline(10, color="r", lw=0.6, ls=":")
        ax.axvline(60, color="#888", lw=0.6)
        ax.set_title(f"slot {k} {P.SLOTS[k][0]}: approach 60 (empty) | lift 60 (tool)", fontsize=8)
        ax.set_ylim(0, 160)
        ax.set_xlabel("path (mm)")
        ax.grid(alpha=0.3)
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(HERE / "arm_path_clearance.png", dpi=130)
    plt.close(fig)

    import rck_calcs_lib as L  # noqa: E402
    g = np.linspace(0.2, 2.0, 50)
    F = [L.mag_pull(x)[1] for x in g]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.plot(g, F, label="N52 Ø10 x 4 on a Ø10 x 2 steel target (model)")
    ax.plot(g, 0.7 * np.array(F), "--", label="model - 30 %")
    ax.axvline(P.POLE_GAP, color="k", lw=0.7)
    ax.axhline(L.NEED, color="r", lw=0.8, label=f"needed for factor 2 on tipping ({L.NEED:.2f} N)")
    ax.axhline(10 - P.M_DOCK_TOOL / 1000 * P.G, color="#a50", lw=0.8, ls=":", label="R09 pick limit 10 N - tool weight")
    ax.set_xlabel("gap (mm)")
    ax.set_ylabel("pull (N)")
    ax.set_title("Docking-tool hold-down (calcs B, C)")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(HERE / "magnet_pull.png", dpi=130)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, subplot_kw=dict(projection="polar"), figsize=(9, 4.4))
    for ax, cls in zip(axs, ("D", "F")):
        th = np.radians(np.arange(0, 361, 1))
        for posts, ls in ((False, "--"), (True, "-")):
            r = [L.capture_dir(cls, t, posts) for t in th]
            ax.plot(th, r, ls, label="vees + posts" if posts else "vees only")
        ax.plot(th, np.full_like(th, 1.5), "r", lw=0.8, label="DR-03 1.5 mm")
        ax.set_ylim(0, 3)
        ax.set_title(f"class {cls}: capture (mm) vs direction in Fm")
    axs[0].legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(HERE / "capture.png", dpi=130)
    plt.close(fig)
    arm_gif(M)
    print("wrote layout_before_after.png, arm_path_clearance.png, magnet_pull.png, capture.png, rack_pick_paths.gif")


def arm_gif(M):
    """B601-DM (ARM-INT collision points) walking the pick path at every slot: approach with the empty master, lift
    with the tool; rack bodies and the other stations in grey. From rck_arm_check_traces.json (joint angles)."""
    import rck_paths as RP
    from matplotlib.animation import FuncAnimation, PillowWriter
    tr = json.loads((CALC / "rck_arm_check_traces.json").read_text())
    cl = M.slot_clouds()
    rack = np.vstack([np.vstack([v["tool"][::6], v["cradle"][::6]]) for v in cl.values()])
    frames = []
    for k in sorted(P.SLOTS):
        qs = tr["q"].get(f"slot {k}", [])
        t = tr["traces"].get(f"slot {k}", [])
        for i in range(0, len(qs), 5):
            seg, q = qs[i]
            frames.append((k, seg, np.array(q), t[i] if i < len(t) else None))
    fig = plt.figure(figsize=(7.5, 6))
    ax = fig.add_subplot(111, projection="3d")

    def draw(i):
        ax.cla()
        k, seg, q, row = frames[i]
        ax.scatter(rack[:, 0], rack[:, 1], rack[:, 2], s=0.3, c="#7a8fa6", alpha=0.25)
        for b in M.station_boxes():
            if b.station in ("ENC",):
                continue
            x0, y0, z0 = (v * 1e3 for v in b.lo)
            x1, y1, z1 = (v * 1e3 for v in b.hi)
            for xs, ys, zs in (([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], [z1] * 5),):
                ax.plot(xs, ys, zs, color="#bbb", lw=0.5)
        tool = RP.MASTER if seg.startswith("approach") else RP.CARRIED[P.SLOTS[k][1]]
        for n, w, r in M.AM.world_points(q, M.MOUNT, tool):
            w = w * 1e3
            c = "#e07b00" if n.endswith("-body") else "#333"
            ax.scatter(w[::2, 0], w[::2, 1], w[::2, 2], s=1.0, c=c, alpha=0.6)
        ax.set_xlim(100, 650)
        ax.set_ylim(100, 650)
        ax.set_zlim(0, 550)
        ax.view_init(elev=28, azim=-120)
        lab = "" if row is None else (f"other stations {row[2]:.0f} mm, arm-rack {row[3]:.0f}, tool-other slots "
                                      f"{row[4]:.0f}, joint margin {row[5]:.0f} deg")
        ax.set_title(f"slot {k} {P.SLOTS[k][0]}: {seg}\n{lab}", fontsize=8)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        return []

    anim = FuncAnimation(fig, draw, frames=len(frames), interval=150)
    anim.save(HERE / "rack_pick_paths.gif", writer=PillowWriter(fps=6), dpi=60)
    plt.close(fig)


if __name__ == "__main__":
    main()
