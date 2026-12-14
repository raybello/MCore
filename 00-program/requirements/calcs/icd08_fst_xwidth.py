#!/usr/bin/env python3
"""ICD-08 8.4: fine-stage X half-width over its work zone (MCORE-121, PRS-MFR 04-build entry condition 1).

Source CAD: PRS-FST `02-design/cad/fst_cad.py` (PR #10, review revision PR #29) and the upstream v4 STLs it loads
(MicroManipulatorStepper commit 552f7736). The script imports that module unchanged; it does not redraw anything.

Frame: fst_cad.py's stage ("user") frame. Its FST-BAS bolts sit at 0/120/240 deg and its dowels at 60/300 deg, the
same angles as ICD-08 8.4 in the station frame, so the stage X axis is the station X axis (checked below).
Moving parts (end effector) are swept over the R01 work zone (+-4.25 mm XY, +-6 mm Z); motor horns over +-45 deg.

Limit: 105 (column inner face, ICD-08 8.8 span 210) - 25 (coarse X travel) - 2 (clearance) = 78 mm.

Run (needs cadquery + numpy, as fst_cad.py):
    python3 icd08_fst_xwidth.py [UPSTREAM_DIR] [--render] > icd08_fst_xwidth.out.txt
(--render also writes ../img/icd08_fst_xwidth_sweep.gif and icd08_fst_xwidth_x25.png)
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "stations/precision-station/units/fine-stage/02-design/cad"))
_argv = sys.argv
sys.argv = _argv[:1]          # fst_cad reads sys.argv[1] as the upstream path at import
import fst_cad as F  # noqa: E402
sys.argv = _argv

_args = [a for a in sys.argv[1:] if not a.startswith('--')]
if _args:
    F.UP = _args[0]

COL_INNER_X = 105.0   # ICD-08 8.8: clear span 210 mm between the column inner faces
X_TRAVEL = 25.0       # PRS-CXY-R01 coarse X +-25 mm (soft limits +-25.5, hard stops at +-26.5, PRS-CXY review)
X_HARDSTOP = 26.5
CLEAR = 2.0
LIMIT = COL_INNER_X - X_TRAVEL - CLEAR

bolts = sorted((F.P["spa_az"] + 120 * k + 60) % 360 for k in range(3))
dowels = sorted([(F.P["spa_az"] + 120) % 360, (F.P["spa_az"] - 120) % 360])
assert bolts == [0.0, 120.0, 240.0] and dowels == [60.0, 300.0], "stage frame is rotated against ICD-08 8.4"
print(f"frame check: FST-BAS bolts at {bolts} deg, dowels at {dowels} deg = ICD-08 8.4 -> stage X = station X")

pts = F.upstream_points()
rows = []
for k, p in pts.items():
    rows.append((k, p[:, 0].min(), p[:, 0].max()))
for k, s in {"FST-BAS": F.base_frame(), "FST-EEA": F.ee_adapter()[0], "FST-TOP": F.top_plate()[0],
             "FST-SPA": F.spiral_anchor()}.items():
    bb = s.BoundingBox()
    rows.append((k, bb.xmin, bb.xmax))
print(f"\n{'part':22s} {'x min':>8s} {'x max':>8s}")
for k, lo, hi in rows:
    print(f"{k:22s} {lo:8.2f} {hi:8.2f}")
xneg = -min(r[1] for r in rows)
xpos = max(r[2] for r in rows)
hw = max(xneg, xpos)
print(f"\nX half-width: -x {xneg:.2f}, +x {xpos:.2f} -> {hw:.2f} mm (limit {LIMIT:.1f})")
print(f"clearance to the column at X travel +-{X_TRAVEL:.1f}: {COL_INNER_X - X_TRAVEL - hw:.2f} mm; "
      f"at the hard stop +-{X_HARDSTOP:.1f}: {COL_INNER_X - X_HARDSTOP - hw:.2f} mm")
print("RESULT:", "MET" if hw <= LIMIT else "NOT MET", f"({hw:.2f} <= {LIMIT:.1f})" if hw <= LIMIT else f"({hw:.2f} > {LIMIT:.1f})")
print("Not in the CAD: motor cables and connectors, the vacuum spiral; route them on -Y/+Y, not along +-X.")


# ------------------------------------------------------------------ visuals (AGENTS.md 6a), from the same CAD points
def _hull(p):
    p = sorted(set(map(tuple, np.round(p, 2))))
    def half(pts):
        h = []
        for q in pts:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lo, up = half(p), half(p[::-1])
    return np.array(lo[:-1] + up[:-1])


def render(out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    xy = [p[:, :2] for p in pts.values()]
    for s in (F.base_frame(), F.ee_adapter()[0], F.top_plate()[0], F.spiral_anchor()):
        v, _ = s.tessellate(0.5, 0.5)
        xy.append(np.array([(q.x, q.y) for q in v]))
    hull = _hull(np.vstack(xy))
    col_w, col_y = 44.45, 101.6   # ICD-08 8.8 columns 44.45 (X) x 101.6 (Y)
    os.makedirs(out_dir, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=110)

    def draw(dx):
        ax.clear()
        for sx in (-1, 1):
            x0 = sx * COL_INNER_X if sx > 0 else -COL_INNER_X - col_w
            ax.add_patch(plt.Rectangle((x0, -col_y / 2), col_w, col_y, fc="#9aa3b0", ec="k"))
        gap = COL_INNER_X - (hull[:, 0] + dx).max() if dx >= 0 else COL_INNER_X + (hull[:, 0] + dx).min()
        c = "#d33" if gap < CLEAR else "#2a7"
        ax.fill(hull[:, 0] + dx, hull[:, 1], fc=c, alpha=0.35, ec=c, lw=1.5)
        ax.axvline(dx + hw, color=c, ls=":", lw=1); ax.axvline(dx - hw, color=c, ls=":", lw=1)
        ax.plot(dx, 0, "k+", ms=12)
        ax.set_xlim(-160, 160); ax.set_ylim(-100, 100); ax.set_aspect("equal")
        ax.set_xlabel("x (mm, station frame)"); ax.set_ylabel("y (mm)")
        ax.set_title(f"PRS-FST plan outline (CAD, all parts) between the bridge columns — ICD-08 8.4 / MCORE-121\n"
                     f"half-width {hw:.2f} mm ≤ {LIMIT:.0f}; X = {dx:+.1f} mm, gap to column {gap:.2f} mm", fontsize=9)
        return []

    frames = list(np.linspace(0, X_HARDSTOP, 10)) + list(np.linspace(X_HARDSTOP, -X_HARDSTOP, 20)) + list(np.linspace(-X_HARDSTOP, 0, 10))
    FuncAnimation(fig, draw, frames=frames).save(os.path.join(out_dir, "icd08_fst_xwidth_sweep.gif"), writer=PillowWriter(fps=8))
    draw(X_TRAVEL)
    fig.savefig(os.path.join(out_dir, "icd08_fst_xwidth_x25.png"), bbox_inches="tight")
    plt.close(fig)


if "--render" in sys.argv:
    render(os.path.join(ROOT, "00-program", "requirements", "img"))
