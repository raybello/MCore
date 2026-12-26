#!/usr/bin/env python3
"""FRM-STD: cutting diagrams and dimensioned part drawings for the build guide (MCORE-236).

  /Users/raybello/.venvs/mcore-cad/bin/python drawings.py      -> ../img/cut_*.png, ../img/part_*.png, holes.json

Everything is computed from stand_params.py (the same numbers the CAD model uses). Positions are measured from named
edges of each part as it lies on the bench; sizes are given in mm and inches (nearest 1/16 in).
"""
from __future__ import annotations

import json
import sys
import textwrap
from fractions import Fraction
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
sys.path.insert(0, str(HERE))
import stand_params as P  # noqa: E402

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 15, "svg.hashsalt": "frm-std",
                     "path.simplify": False})
INK, DIM, HOLE, CUT, WOOD, PLY = "#1f2328", "#0b5cad", "#c0392b", "#7a4b12", "#f1d9a8", "#e9d3a6"
MM_PER_IN = 25.4


def inch(mm: float) -> str:
    v = Fraction(round(mm / MM_PER_IN * 16), 16)
    whole, frac = divmod(v, 1)
    if frac == 0:
        return f'{whole}"'
    return f'{whole}-{frac.numerator}/{frac.denominator}"' if whole else f'{frac.numerator}/{frac.denominator}"'


def mi(mm: float) -> str:
    return f"{mm:.1f}".rstrip("0").rstrip(".") + f" ({inch(mm)})"


def dim(ax, p0, p1, off, text, horiz=True, fs=14):
    """Dimension line between p0 and p1, offset perpendicular by off (data units)."""
    (x0, y0), (x1, y1) = p0, p1
    if horiz:
        y = y0 + off
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=1.4, shrinkA=0, shrinkB=0))
        ax.plot([x0, x0], [y0, y], color=DIM, lw=0.7)
        ax.plot([x1, x1], [y1, y], color=DIM, lw=0.7)
        ax.text((x0 + x1) / 2, y, text, ha="center", va="bottom" if off > 0 else "top", color=DIM, fontsize=fs,
                bbox=dict(fc="white", ec="none", pad=0.5))
    else:
        x = x0 + off
        ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=1.4, shrinkA=0, shrinkB=0))
        ax.plot([x0, x], [y0, y0], color=DIM, lw=0.7)
        ax.plot([x1, x], [y1, y1], color=DIM, lw=0.7)
        ax.text(x, (y0 + y1) / 2, text, ha="right" if off < 0 else "left", va="center", color=DIM, fontsize=fs,
                rotation=90, bbox=dict(fc="white", ec="none", pad=0.5))


def save(fig, name):
    IMG.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG / name, dpi=100, metadata={"Software": None})
    plt.close(fig)


# ----------------------------------------------------------------------------------------------- cutting diagrams
SHEETS = [  # (sheet, [(part, x, y, w, h, note)]) in sheet coordinates (x along the 8 ft edge)
    (1, [("A", 0, 0, P.W, P.D, "top, lower"), ("C", P.W + P.KERF, 0, P.Z_PANEL1 - P.Z_PANEL0, P.Y1 - P.Y0,
                                                    "side panel")]),
    (2, [("B", 0, 0, P.W, P.D, "top, upper"), ("C", P.W + P.KERF, 0, P.Z_PANEL1 - P.Z_PANEL0, P.Y1 - P.Y0,
                                                    "side panel")]),
    (3, [("D", 0, 0, P.W, P.Z_PANEL1 - P.Z_PANEL0, "back panel"),
         ("R", P.W + 60, 60, P.part("R")[4], P.W4, "ballast lip")]),
    (4, [("E", 0, 0, P.X_IN1 - P.X_IN0, P.Y1 - P.Y0, "shelf")] +
        [("N", P.X_IN1 - P.X_IN0 + 60 + i * (P.W6 + 40), 60 + j * (P.BLOCK_L + 40), P.W6, P.BLOCK_L, "")
         for i in range(4) for j in range(2)]),
]
STORE_CUTS = {1: [("x", P.W + P.KERF / 2), ("y", P.D + P.KERF / 2, 0, P.W)],
              2: [("x", P.W + P.KERF / 2), ("y", P.D + P.KERF / 2, 0, P.W)],
              3: [("y", P.Z_PANEL1 - P.Z_PANEL0 + P.KERF / 2, 0, P.SHEET[0]), ("x", P.W + P.KERF / 2, 0, 623.0)],
              4: [("x", P.X_IN1 - P.X_IN0 + P.KERF / 2), ("y", P.Y1 - P.Y0 + P.KERF / 2, 0, P.X_IN1 - P.X_IN0)]}


def cut_sheets():
    for n, items in SHEETS:
        fig, ax = plt.subplots(figsize=(12, 7.6))
        Lx, Ly = P.SHEET
        ax.add_patch(Rectangle((0, 0), Lx, Ly, fc="#f7f7f5", ec=INK, lw=2))
        for pid, x, y, w, h, note in items:
            ax.add_patch(Rectangle((x, y), w, h, fc=PLY, ec=CUT, lw=2.2))
            if note:
                ax.text(x + w / 2, y + h / 2, f"{pid}\n{note}\n{mi(w)}\nx {mi(h)}", ha="center", va="center",
                        fontsize=16, weight="bold", color=INK)
            else:
                ax.text(x + w / 2, y + h / 2, pid, ha="center", va="center", fontsize=14, weight="bold", color=INK)
            if pid == "E":
                nx, ny = P.SHELF_NOTCH
                for cx in (x, x + w - nx):
                    for cy in (y, y + h - ny):
                        ax.add_patch(Rectangle((cx, cy), nx, ny, fc="white", ec=CUT, lw=1.5, hatch="//"))
                ax.text(x + w / 2, y + 30, f"4 corner notches {mi(nx)} x {mi(ny)} (jigsaw, at home)",
                        ha="center", fontsize=13, color=CUT)
        for c in STORE_CUTS[n]:
            if c[0] == "x":
                y0, y1 = (c[2], c[3]) if len(c) > 2 else (0, Ly)
                ax.plot([c[1], c[1]], [y0 - 40, y1 + 40], color="#d35400", lw=2.5, ls="--")
                ax.text(c[1], y1 + 55, "S", color="#d35400", ha="center", fontsize=16, weight="bold")
            else:
                x0, x1 = c[2], c[3]
                ax.plot([x0 - 40, x1 + 40], [c[1], c[1]], color="#d35400", lw=2.5, ls="--")
                ax.text(x1 + 70, c[1], "S", color="#d35400", va="center", fontsize=16, weight="bold")
        dim(ax, (0, Ly), (Lx, Ly), 140, "sheet 2438 (96\")", fs=14)
        dim(ax, (0, 0), (0, Ly), -120, "1219 (48\")", horiz=False, fs=14)
        if n == 4:
            ax.text(P.X_IN1 - P.X_IN0 + 60, 2 * (P.BLOCK_L + 40) + 80, f"8 x N foot block plies\n{mi(P.W6)} x "
                    f"{mi(P.BLOCK_L)}", fontsize=14, weight="bold")
        ax.text(Lx - 10, -60, "grey = offcut (keep: shims, test pieces, a threshold ramp)", ha="right", fontsize=12,
                color="#666")
        ax.set_xlim(-260, Lx + 200)
        ax.set_ylim(-140, Ly + 280)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(f"Sheet {n} of 4 · 3/4 in spruce plywood, 4 x 8 ft\nkerf {P.KERF} mm (1/8\") · "
                     "orange S = cut the store makes on its panel saw", fontsize=17, loc="left")
        save(fig, f"cut_sheet_{n}.png")


def _len(pid):
    return P.part(pid)[4]


BOARDS = [  # (stock, [(part, length)]) from the cut list in stand_params.py
    ("2x6", [("G", _len("G")), ("M", _len("M"))]), ("2x6", [("G", _len("G")), ("M", _len("M"))]),
    ("2x6", [("L", _len("L")), ("M", _len("M"))]), ("2x6", [("L", _len("L")), ("M", _len("M"))]),
    ("2x6", [("H", _len("H")), ("H", _len("H"))]), ("2x6", [("J", _len("J")), ("J", _len("J"))]),
    ("2x4", [("K", P.L_LEG)] * 4), ("2x4", [("K", P.L_LEG)] * 4),
    ("2x4", [("P", _len("P")), ("Q", _len("Q")), ("Q", _len("Q"))]),
]


def cut_boards():
    for (stock, items) in BOARDS:
        assert P.TRIM + sum(l for _, l in items) + P.KERF * len(items) <= P.BOARD, (stock, items)
    fig, ax = plt.subplots(figsize=(12, 11))
    y = 0.0
    for i, (stock, items) in enumerate(BOARDS):
        h = 140 if stock == "2x6" else 89
        y -= h + 120
        ax.add_patch(Rectangle((0, y), P.BOARD, h, fc="#f2efe8", ec=INK, lw=1.5))
        x = P.TRIM
        ax.add_patch(Rectangle((0, y), P.TRIM, h, fc="#cfcfcf", ec="none"))
        for pid, L in items:
            ax.add_patch(Rectangle((x, y), L, h, fc=WOOD, ec=CUT, lw=2))
            ax.text(x + L / 2, y + h / 2, f"{pid}  {mi(L)}", ha="center", va="center", fontsize=15, weight="bold")
            x += L + P.KERF
        ax.text(-20, y + h / 2, f"#{i + 1}\n{stock}", ha="right", va="center", fontsize=15)
        rest = P.BOARD - x
        ax.text(P.BOARD - 10, y + h + 12, f"offcut {rest:.0f}", ha="right", fontsize=12, color="#666")
    ax.set_xlim(-260, P.BOARD + 40)
    ax.set_ylim(y - 80, 60)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("8 ft boards (2438 mm): 6 x 2x6 + 3 x 2x4 · square one end first (grey 10 mm), then cut each part "
                 "to the line, kerf 3.2 mm\nCut both copies of a part with one stop block so they are identical "
                 "(all 8 K must match ±0.5 mm). Buy 1 spare 2x6 and 1 spare 2x4.", fontsize=14, loc="left")
    save(fig, "cut_boards.png")


# ----------------------------------------------------------------------------------------------- part drawings
HOLES: dict = {}


def _draw_face(ax, pid, L, Wd, holes, notches, extra, x0, x1, faces, show_faces=True, edge_dims=True, dim_keys=None):
    ax.add_patch(Rectangle((0, 0), L, Wd, fc=PLY if pid in "ABCDE" else WOOD, ec=INK, lw=2))
    for (x, y, w, h) in notches or []:
        ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=INK, lw=2, hatch="//"))
    if extra:
        extra(ax)
    vis = [(u, v, d, k) for u, v, d, k in holes if x0 - 1 <= u <= x1 + 1]
    for u, v, d, k in vis:
        ax.add_patch(Circle((u, v), max(d / 2, 4), fc="white", ec=HOLE, lw=2.2))
        ax.plot([u - 6, u + 6], [v, v], color=HOLE, lw=0.8)
        ax.plot([u, u], [v - 6, v + 6], color=HOLE, lw=0.8)
    span = max(x1 - x0, Wd)
    step = span * 0.06
    dv = [h for h in vis if dim_keys is None or h[3] in dim_keys]
    us = sorted({round(u, 1) for u, _, _, _ in dv})
    vs = sorted({round(v, 1) for _, v, _, _ in dv})
    ref = 0 if x0 == 0 else L
    if len(us) <= 10:
        for i, u in enumerate(us):
            dist = abs(u - ref)
            dim(ax, (ref, 0), (u, 0), -step * (1.0 + 0.9 * (i % 5)), f"{dist:.1f}".rstrip("0").rstrip("."), fs=13)
    if len(vs) <= 8:
        xe = 0 if x0 == 0 else L
        for i, v in enumerate(vs):
            dim(ax, (xe, 0), (xe, v), (-1 if x0 == 0 else 1) * step * (1.0 + 0.9 * (i % 5)),
                f"{v:.1f}".rstrip("0").rstrip("."), horiz=False, fs=13)
    ax.set_aspect("equal")
    pad = step * 5.5
    ax.set_xlim(x0 - (pad if x0 == 0 else step), x1 + (pad if x1 == L else step))
    ax.set_ylim(-step * 5.2, Wd + step * 2.0)
    ax.axis("off")


def draw_face(pid, title, L, Wd, T, holes, notes, faces, fname=None, extra=None, notches=None, window=None,
                 dim_keys=None):
    """Dimensioned face view, origin at the bottom-left corner named in `faces`.

    holes: [(u, v, dia_mm, legend key)]; window: show only the two end zones of this length (long thin parts).
    """
    HOLES[pid] = [(round(u, 1), round(v, 1), d, k) for u, v, d, k in holes]
    legend = []
    for k, n in notes.items():
        legend += textwrap.wrap(f"{k}: {n}", 92, subsequent_indent="    ")
    legend += ["Hole positions in mm from the named end and edge; part size in mm (inches)."]
    if window:
        fig = plt.figure(figsize=(12, 9.6 + 0.3 * len(legend)))
        gs = fig.add_gridspec(2, 2, height_ratios=[1, 2.3])
        top = fig.add_subplot(gs[0, :])
        top.add_patch(Rectangle((0, 0), L, Wd, fc=PLY if pid in "ABCDE" else WOOD, ec=INK, lw=2))
        if extra:
            extra(top)
        for u, v, d, k in holes:
            top.add_patch(Circle((u, v), max(d / 2, 5), fc="white", ec=HOLE, lw=1.5))
        for xa in (window, L - window):
            top.axvline(xa, color="#888", ls=":", lw=1.2)
        dim(top, (0, Wd), (L, Wd), L * 0.05, f"{mi(L)} long", fs=16)
        dim(top, (L, 0), (L, Wd), L * 0.02, mi(Wd), horiz=False, fs=14)
        top.text(0, -Wd * 0.25, faces.get("left", "left end"), ha="left", va="top", fontsize=14, style="italic",
                 color="#555")
        top.text(L, -Wd * 0.25, "other end", ha="right", va="top", fontsize=14, style="italic", color="#555")
        top.set_aspect("equal")
        top.set_xlim(-L * 0.02, L * 1.09)
        top.set_ylim(-Wd * 0.9, Wd * 2.0)
        top.axis("off")
        a1, a2 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
        _draw_face(a1, pid, L, Wd, holes, notches, extra, 0, window, faces)
        _draw_face(a2, pid, L, Wd, holes, notches, extra, L - window, L, faces)
        a1.set_title(f"{faces.get('left', 'left end')} (zoom)", fontsize=14, color="#555")
        a2.set_title("other end (zoom, measured from that end)", fontsize=14, color="#555")
        fig.text(0.02, 0.62 - 0.0, f"↓ {faces.get('bottom', 'bottom edge')}", fontsize=13, color="#555")
    else:
        ratio = Wd / L
        fig = plt.figure(figsize=(12, min(14.0, max(7.0, 12 * ratio * 0.9 + 3.6)) + 0.3 * len(legend)))
        ax = fig.add_subplot(111)
        _draw_face(ax, pid, L, Wd, holes, notches, extra, 0, L, faces, dim_keys=dim_keys)
        step = max(L, Wd) * 0.06
        dim(ax, (0, Wd), (L, Wd), step * 1.0, mi(L), fs=16)
        dim(ax, (L, 0), (L, Wd), step * 1.0, mi(Wd), horiz=False, fs=16)
        ax.set_xlim(-step * 5.5, L + step * 3.2)
        ax.set_ylim(-step * 5.4, Wd + step * 2.4)
        for side, name in faces.items():
            kw = dict(color="#555", fontsize=14, style="italic")
            if side == "bottom":
                ax.text(L / 2, -step * 4.9, name, ha="center", va="top", **kw)
            elif side == "top":
                ax.text(L / 2, Wd + step * 1.9, name, ha="center", va="bottom", **kw)
            elif side == "left":
                ax.text(-step * 5.3, Wd / 2, name, ha="left", va="center", rotation=90, **kw)
    head = textwrap.wrap(f"Part {pid} · {title}", 60)
    fig.suptitle("\n".join(head) + f"\n{mi(L)} x {mi(Wd)} x {mi(T)} thick", fontsize=19, weight="bold", x=0.02,
                 ha="left", y=0.995)
    fig.text(0.02, 0.01, "\n".join(legend), fontsize=13.5, va="bottom", ha="left", color=INK, family="DejaVu Sans",
             bbox=dict(fc="#f6f8fa", ec="#d0d7de"))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.86, bottom=0.03 + 0.024 * (len(legend) + 1))
    save(fig, fname or f"part_{pid}.png")


def drawings(only=None):
    def part_drawing(pid, *args, **kwargs):
        if only is None or pid == only:
            draw_face(pid, *args, **kwargs)

    IN = P.IN
    # --- G apron outer ply (front and back)
    u_b = [P.X_LEG_L[0] + P.BOLT_FROM_OUTER - P.X_IN0, P.X_LEG_R[1] - P.BOLT_FROM_OUTER - P.X_IN0]
    v_b = [z - P.Z_APRON0 for z in P.Z_BOLT_APRON]
    part_drawing("G", "apron outer ply (2 off: front and back)", P.X_IN1 - P.X_IN0, P.W6, P.T,
                 [(u, v, 3 / 8 * IN, "a") for u in u_b for v in v_b],
                 {"a": "Ø3/8\" (9.5) THROUGH for 3/8-16 x 6\" carriage bolt; drill through G AND the leg together "
                       "(step 5). BACK G only: 1\" (25.4) counterbore 7 mm deep on the outer face",
                  "b": f"inner ply H glued on the inner face from {P.X_H[0] - P.X_IN0:.0f} to "
                       f"{P.X_H[1] - P.X_IN0:.0f} (dashed)"},
                 {"bottom": "bottom edge (sits 585 above the floor)", "left": "left end", "top": "top edge (under the top A)"},
                 window=260, extra=lambda ax: ax.add_patch(Rectangle((P.X_H[0] - P.X_IN0, 0), P.X_H[1] - P.X_H[0], P.W6, fill=False,
                                                          ec="#888", ls="--", lw=1.5)))
    # --- H inner ply
    hL = P.X_H[1] - P.X_H[0]
    scr = [(u, v, 4.0, "s") for u in (60, 260, 460, 647, 847, 1047) for v in (35, 105)]
    part_drawing("H", "apron inner ply (2 off)", hL, P.W6, P.T, scr,
                 {"s": "#9 x 2-1/2\" GRK R4 screw into G (glued), 12 per ply; drive from this face; no pilot needed "
                       "(1/8\" pilot within 50 mm of an end)"},
                 {"bottom": "bottom edge", "left": "left end (butts the left leg)", "top": "top edge"})
    # --- L lower rail
    v_r = [z - P.Z_RAIL0 for z in P.Z_BOLT_RAIL]
    part_drawing("L", "lower rail (2 off: front and back)", P.X_IN1 - P.X_IN0, P.W6, P.T,
                 [(u, v, 3 / 8 * IN, "a") for u in u_b for v in v_r],
                 {"a": "Ø3/8\" THROUGH for 3/8-16 x 6\" carriage bolt; drill through L and the leg together. BACK L "
                       "only: 1\" counterbore 7 mm deep on the outer face"},
                 {"bottom": "bottom edge (stands on the sills)", "left": "left end", "top": "top edge (shelf E rests here)"},
                 window=260)
    # --- J side apron
    u_j = [yc - P.Y_GF[1] for yc in P.LEG_YC]
    v_j = [z - P.Z_APRON0 for z in P.Z_LAG_SIDE]
    part_drawing("J", "side apron (2 off)", P.Y_GB[0] - P.Y_GF[1], P.W6, P.T,
                 [(u, v, 3 / 8 * IN, "a") for u in u_j for v in v_j],
                 {"a": "Ø3/8\" THROUGH + 1\" counterbore 8 mm deep on the OUTER face, for 3/8 x 3\" lag screw; then "
                       "Ø1/4\" pilot 50 mm deep into the leg through this hole (step 6)"},
                 {"bottom": "bottom edge", "left": "front end", "top": "top edge"}, window=200)
    # --- K leg (laminated), drawn lying down: bottom end on the left
    def leg_extra(ax):
        ax.plot([0, P.L_LEG], [P.T, P.T], color="#888", ls="--", lw=1.5)
        ax.text(P.L_LEG / 2, P.T / 2, "outer ply", ha="center", va="center", fontsize=13, color="#555")
        ax.text(P.L_LEG / 2, P.T * 1.5, "inner ply", ha="center", va="center", fontsize=13, color="#555")
        for z in P.Z_LAG_SIDE:
            ax.plot([z - P.Z_SILL1] * 2, [0, 50], color="#7d3c98", lw=3)
        ax.text(P.Z_LAG_SIDE[1] - P.Z_SILL1 - 6, 52, "lag", fontsize=12, color="#7d3c98", ha="right")
    holes_k = [(z - P.Z_SILL1, P.BOLT_FROM_OUTER, 3 / 8 * IN, "a") for z in (*P.Z_BOLT_APRON, *P.Z_BOLT_RAIL)]
    part_drawing("K", "leg: 2 plies of 2x4 glued face to face (4 legs = 8 plies), shown lying down", P.L_LEG, 2 * P.T,
                 P.W4, holes_k,
                 {"a": "Ø3/8\" THROUGH the 89 mm depth (front to back) for the carriage bolts; match-drill with G and "
                       "L clamped on (step 5)",
                  "lag": "purple: the side lag screws enter from J at 60 and 100 mm below the top end (Ø1/4\" pilot, "
                         "50 mm deep, step 6)"},
                 {"bottom": "outer face (touches the side apron J)", "left": "bottom end (stands on the sill)",
                  "top": "inner face"}, extra=leg_extra)
    # --- M sill plies
    cu = [cy - P.Y0 + d for cy in P.CASTER_Y for d in (-P.CASTER_HOLES / 2, P.CASTER_HOLES / 2)]
    cv = [P.LEG_XC[0] - P.X_SILL_L[0] + d for d in (-P.CASTER_HOLES / 2, P.CASTER_HOLES / 2)]
    part_drawing("M", "sill, 2 plies of 2x6 laid flat and glued (2 sills, 4 plies) · underside view",
                 P.Y1 - P.Y0, P.W6, P.T, [(u, v, 3 / 16 * IN, "a") for u in cu for v in cv] +
                 [(fy - P.Y0, fx - P.X_SILL_L[0], 18.0, "f") for fx, fy in P.FEET_HARD if fx < P.W / 2],
                 {"a": "Ø3/16\" (4.8) pilot, 60 mm deep, for 5/16 x 2-1/2\" lag screws through the caster plate; drill "
                       "after laminating (step 2). Caster plates (dashed squares) are centred 152.5 mm in from each "
                       "end so the wheel never swings under a foot block (purple)",
                  "f": "Ø18 x 35 mm deep (BLIND) clearance for the M16 foot stud (step 2)",
                  "b": "upper ply: no holes; 6 x #9 x 2-1/2\" screws from the top ply into the lower ply"},
                 {"bottom": "outer edge (flush with the side panel C)", "left": "front end", "top": "inner edge"},
                 window=260, extra=lambda ax: [ax.add_patch(Rectangle((cy - P.Y0 - 45, P.LEG_XC[0] - P.X_SILL_L[0] - 45), 90, 90,
                                                          fill=False, ec="#555", ls="--", lw=1.5)) for cy in P.CASTER_Y] +
                 [ax.add_patch(Rectangle((y0, 0), P.BLOCK_L, P.W6, fill=False, ec="#7d3c98", ls="--", lw=1.5))
                  for y0 in (0, P.Y1 - P.Y0 - P.BLOCK_L)])
    # --- N foot block
    part_drawing("N", "foot block: 2 plies of 3/4 in plywood glued (4 blocks, 8 plies) · top face of the upper ply",
                 P.W6, P.BLOCK_L, P.TP, [(41.5, P.BLOCK_L / 2, 1.125 * IN, "b"), (41.5, P.BLOCK_L / 2, 17.0, "a")],
                 {"a": "Ø17 (11/16\") THROUGH both plies for the M16 stud, 41.5 mm from the OUTER edge, centred on the "
                       "75 mm width",
                  "b": "UPPER ply only: 1-1/8\" Forstner counterbore 14 mm deep from its top face; an M16 nut is set "
                       "in it with 2-part epoxy (it becomes the thread of the foot)",
                  "c": "glue both plies; glue the block under the sill end (outer edge and end flush) + 4 x #9 x "
                       "2-1/2\" screws up into the sill, clear of the hole"},
                 {"bottom": "front edge (= sill end)", "left": "outer edge (side panel side)", "top": "inner edge"})
    # --- C side panel
    h_p = P.Z_PANEL1 - P.Z_PANEL0
    us = [75 + 150 * i for i in range(6)]
    part_drawing("C", "side shear panel (2 off) · outside face", P.Y1 - P.Y0, h_p, P.TP,
                 [(u, P.Z_APRON0 + P.W6 / 2 - P.Z_PANEL0, 4.0, "s") for u in us] +
                 [(u, P.SILL_T / 2, 4.0, "s") for u in us] +
                 [(P.DUCT_EXIT[1] - P.Y0, P.DUCT_EXIT[2] - P.Z_PANEL0, P.HOLE_C, "t")],
                 {"s": "#9 x 1-3/4\" GRK R4, 1/8\" pilot + countersink, glue on the apron J and sill M faces (12 per "
                       "panel). Mirror for the right panel (front edge stays at the front)",
                  "t": f"RIGHT panel only: exhaust duct hole Ø{P.HOLE_C:.1f} (5-1/2\"), centre "
                       f"{P.DUCT_EXIT[1] - P.Y0:.0f} mm from the FRONT edge and {P.DUCT_EXIT[2] - P.Z_PANEL0:.0f} mm above "
                       "the BOTTOM edge; jigsaw from a 3/8\" start hole, sand to the line (drawing duct_cutouts.png). "
                       "The left panel has no hole"},
                 {"bottom": "bottom edge (= underside of the sill, 102 above the floor)", "left": "front edge",
                  "top": "top edge (under the top A)"})
    # --- D back panel
    ud = [70, 236, 386, 536, 686, 836, 986, 1136, 1302]
    part_drawing("D", "back shear panel · outside face", P.W, h_p, P.TP,
                 [(u, P.Z_APRON0 + P.W6 / 2 - P.Z_PANEL0 + 5, 4.0, "s") for u in ud] +
                 [(u, P.Z_RAIL0 + 30 - P.Z_PANEL0, 4.0, "s") for u in ud],
                 {"s": "#9 x 1-3/4\" GRK R4, 1/8\" pilot + countersink; top row into the back apron G, bottom row into "
                       "the back rail L; glue both bands; keep 30 mm clear of the bolt counterbores (18 screws)"},
                 {"bottom": "bottom edge (102 above the floor)", "left": "left edge (seen from behind: right!)",
                  "top": "top edge"})
    # --- E shelf (with the ballast cleat outline and their screw holes)
    nx, ny = P.SHELF_NOTCH
    ue = [150 + 148 * i for i in range(8)]
    cl_holes = []
    for name, _, (x0, x1, y0, y1), _ in P.CLEATS:
        cx, cy = (x0 + x1) / 2 - P.X_IN0, (y0 + y1) / 2 - P.Y0
        if name in ("front", "back"):
            pts = [(x0 - P.X_IN0 + 60, cy), (cx, cy), (x1 - P.X_IN0 - 60, cy)]
        else:
            pts = [(cx, y0 - P.Y0 + 60), (cx, cy), (cx, y1 - P.Y0 - 60)]
        cl_holes += [(u, v, 4.0, "c") for u, v in pts]

    def cleat_extra(ax):
        for name, _, (x0, x1, y0, y1), _ in P.CLEATS:
            ax.add_patch(Rectangle((x0 - P.X_IN0, y0 - P.Y0), x1 - x0, y1 - y0, fill=False, ec="#7d3c98", ls="--",
                                   lw=1.5))
        bx = P.BALLAST_BOX
        ax.text((bx[0] + bx[1]) / 2 - P.X_IN0, (bx[2] + bx[3]) / 2 - P.Y0, "ballast\n2 x 30 kg", ha="center",
                va="center", fontsize=13, color="#7d3c98")
    part_drawing("E", "bottom shelf · top face (ballast lip and cleats dashed; the duct passes above the back cleat)", P.X_IN1 - P.X_IN0, P.Y1 - P.Y0, P.TP,
                 [(u, P.T / 2, 4.0, "s") for u in ue] + [(u, P.Y1 - P.Y0 - P.T / 2, 4.0, "s") for u in ue] +
                 cl_holes,
                 {"s": "#9 x 1-3/4\" GRK R4 into the rail top edge, 1/8\" pilot + countersink, glue (16 screws)",
                  "c": "#9 x 1-3/4\" from UNDER the shelf up into the lip R and cleats P/Q (3 each, 1/8\" pilot; "
                       "#8 x 1-1/4\" into the 18.5 mm lip R), "
                       f"bags inside x {P.BALLAST_BOX[0] - P.X_IN0:.0f}-{P.BALLAST_BOX[1] - P.X_IN0:.0f}, "
                       f"y {P.BALLAST_BOX[2] - P.Y0:.0f}-{P.BALLAST_BOX[3] - P.Y0:.0f} from the left / front edges",
                  "n": f"4 corner notches {mi(nx)} x {mi(ny)} around the legs (jigsaw; test-fit first)"},
                 {"bottom": "front edge", "left": "left edge", "top": "back edge"}, extra=cleat_extra,
                 dim_keys={"c"},
                 notches=[(x, y, nx, ny) for x in (0, P.X_IN1 - P.X_IN0 - nx) for y in (0, P.Y1 - P.Y0 - ny)])
    # --- P, Q, R ballast cleats and lip
    for pid, nm, how, thick in (("P", "1 off: back, LAID FLAT so the duct passes 32 mm above it", "flat", P.T),
                                ("Q", "2 off: left and right, on edge", "edge", P.T),
                                ("R", "1 off: front lip, plywood strip on edge (offcut of sheet 3)", "edge", P.TP)):
        L = P.part(pid)[4]
        part_drawing(pid, f"ballast {'lip' if pid == 'R' else 'cleat'} ({nm})", L, P.W4, thick,
                     [(60.0, P.W4 / 2, 4.0, "c"), (L / 2, P.W4 / 2, 4.0, "c"), (L - 60.0, P.W4 / 2, 4.0, "c")],
                     {"c": ("screw positions on the 89 mm face that lies on the shelf: 1/8\" pilot 25 mm deep; the "
                            "#9 x 1-3/4\" screws come up through the shelf (drawing E)") if how == "flat" else
                           (f"screw positions on the {thick:.0f} mm bottom edge: 1/8\" pilot 25 mm deep; the screws "
                            "come up through the shelf (drawing E)")},
                     {"bottom": ("face on the shelf" if how == "flat" else "bottom edge (on the shelf)") +
                                ", shown as a view onto it", "left": "end"})
    # --- A top lower
    rows = []
    for yy in (P.Y_GF[0] + P.T / 2, P.Y_HF[0] + P.T / 2, P.Y_HB[0] + P.T / 2, P.Y_GB[0] + P.T / 2):
        rows += [(x, yy, 4.0, "s") for x in (80 + 151 * i for i in range(9))]
    for xx in ((P.X_J_L[0] + P.X_J_L[1]) / 2, (P.X_J_R[0] + P.X_J_R[1]) / 2):
        rows += [(xx, y, 4.0, "s") for y in (250, 470, 690)]
    for xc in P.LEG_XC:
        for yc in P.LEG_YC:
            rows.append((xc, yc, 4.0, "l"))
    duct_hole = [(P.DUCT_X_V, P.DUCT_Y_V, P.HOLE_TOP, "t")]
    t_note = (f"exhaust duct cutout Ø{P.HOLE_TOP:.1f} (4-1/2\") THROUGH A and B, centre {P.DUCT_X_V:.0f} mm from the LEFT "
              f"edge and {P.DUCT_Y_V:.0f} mm from the FRONT edge; cut after A and B are glued (step 13: one jigsaw cut "
              "through both layers from a 3/8\" start hole)")
    part_drawing("A", "top, lower layer · top face", P.W, P.D, P.TP, rows + duct_hole,
                 {"t": t_note,
                  "s": "#9 x 2-1/2\" GRK R4, 1/8\" pilot + countersink, into the beams G/H and the side aprons J (42)",
                  "l": "#9 x 2-1/2\" into each leg top (4); glue on every beam, apron and leg top",
                  "rows": "screw rows run along the beam centre lines 54.5, 92.5, 864.5 and 902.5 mm from the front edge, "
                          "9 screws each starting 80 mm from the left edge at 151 mm spacing; the side rows are 37.5 mm "
                          "in from each side at 250, 470, 690 mm from the front"},
                 {"bottom": "front edge", "left": "left edge", "top": "back edge"}, dim_keys={"l", "t"})
    # --- B upper backing
    pts = []
    for x in (70 + 205 * i for i in range(7)):
        for y in (70, 270, 470, 670, 770):
            if all((x - fx) ** 2 + (y - fy) ** 2 > 90 ** 2 for fx, fy in P.FEET) and \
                    (x - P.DUCT_X_V) ** 2 + (y - P.DUCT_Y_V) ** 2 > 100 ** 2:
                pts.append((x, y, 4.0, "s"))
    pockets = [(fx, fy, 20, "p") for fx, fy in P.FEET] + [(*P.PE_POINT, 12.25, "e")]
    part_drawing("B", "assembled backing · seat bores and duct", P.W, P.D, P.TP-P.METAL_T,
                 pockets + pts + duct_hole,
                 {"t": t_note,
                  "p": "Ø20 × 30 blind from B through into A after gluing. Bond flush Al inserts with captive heads.",
                  "e": "PE only, hex relief 10.6 across flats × 5 deep.",
                  "s": "#8 x 1-1/4\" flat-head screw, countersunk 1 mm below the surface, filled; glue the whole face "
                       "to A (screws are clamps). Keep screws 90 mm from the bolts"},
                 {"bottom": "front edge", "left": "left edge", "top": "back edge"}, dim_keys={"p", "t"})
    if only is None:
        (HERE / "holes.json").write_text(json.dumps(HOLES, indent=1))


def duct_cutouts():
    """One sheet for guide step 13: the two cutouts, dimensioned, and the duct line over the shelf (owner Q8)."""
    fig = plt.figure(figsize=(16, 13))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0])
    # (1) top, left wing, seen from above
    ax = fig.add_subplot(gs[0, 0])
    ax.add_patch(Rectangle((0, 0), 520, P.D, fc=PLY, ec=INK, lw=2))
    wall = P.OX + P.CELL_ENV[0]
    ax.add_patch(Rectangle((wall, 0), 520 - wall, P.D, fc="#e3e6ea", ec="#888", lw=1.2, hatch=".."))
    ax.text(wall + 10, P.D - 40, "cell", fontsize=14, color="#555", va="top")
    ax.add_patch(Rectangle((P.X_J_L[0], P.Y_GF[1]), P.X_J_L[1] - P.X_J_L[0], P.Y_GB[0] - P.Y_GF[1], fill=False,
                           ec="#888", ls="--", lw=1.2))
    ax.text(P.X_J_L[1] + 4, 150, "J below", fontsize=12, color="#888", rotation=90)
    tx = (24.0, 274.0, 60.0, 410.0)
    ax.add_patch(Rectangle((tx[0], tx[2]), tx[1] - tx[0], tx[3] - tx[2], fill=False, ec="#2e86c1", lw=1.8, ls="-."))
    ax.text((tx[0] + tx[1]) / 2, (tx[2] + tx[3]) / 2, "aqueous tray\n250 x 350", ha="center", fontsize=13,
            color="#2e86c1")
    ax.add_patch(Rectangle((8, 558), wall - 8, 795 - 558, fill=False, ec="#8e44ad", lw=1.8, ls=":"))
    ax.text(150, 676, "drawers pulled out", ha="center", fontsize=13, color="#8e44ad")
    cx, cy = P.DUCT_X_V, P.DUCT_Y_V
    ax.add_patch(Circle((cx, cy), P.HOLE_TOP / 2, fc="white", ec=HOLE, lw=2.5))
    ax.plot([cx - 70, cx + 70], [cy, cy], color=HOLE, lw=0.8)
    ax.plot([cx, cx], [cy - 70, cy + 70], color=HOLE, lw=0.8)
    dim(ax, (0, 0), (cx, 0), -45, f"{cx:.0f}")
    dim(ax, (0, 0), (0, cy), -45, f"{cy:.0f}", horiz=False)
    ax.annotate(f"Ø{P.HOLE_TOP:.1f} (4-1/2\")\nthrough A + B", (cx + P.HOLE_TOP / 2 * 0.7, cy - P.HOLE_TOP / 2 * 0.3),
                (wall + 20, cy - 40), fontsize=14, color=HOLE, arrowprops=dict(arrowstyle="->", color=HOLE),
                bbox=dict(fc="white", ec="none", pad=1))
    ax.set_xlim(-140, 540)
    ax.set_ylim(-120, P.D + 30)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("1 · Top A + B, left wing, from above", fontsize=16, loc="left")
    # (2) right side panel C, outside face (viewer at the right of the stand: front edge on the LEFT)
    ax = fig.add_subplot(gs[0, 1])
    h_p = P.Z_PANEL1 - P.Z_PANEL0
    Lc = P.Y1 - P.Y0
    ax.add_patch(Rectangle((0, 0), Lc, h_p, fc=PLY, ec=INK, lw=2))
    for z0, z1, lab in ((P.Z_SILL0, P.Z_SILL1, "sill M behind"), (P.Z_APRON0, P.Z_TOP0, "apron J behind")):
        ax.add_patch(Rectangle((P.Y_GF[1] if lab.startswith("apron") else 0, z0 - P.Z_PANEL0),
                               (P.Y_GB[0] - P.Y_GF[1]) if lab.startswith("apron") else Lc, z1 - z0, fill=False,
                               ec="#888", ls="--", lw=1.2))
        ax.text(Lc / 2, (z0 + z1) / 2 - P.Z_PANEL0, lab, ha="center", va="center", fontsize=12, color="#888")
    for y0, y1 in (P.Y_LEG_F, P.Y_LEG_B):
        ax.add_patch(Rectangle((y0, P.Z_SILL1 - P.Z_PANEL0), y1 - y0, P.Z_TOP0 - P.Z_SILL1, fill=False, ec="#888",
                               ls="--", lw=1.2))
    u, v = P.DUCT_EXIT[1] - P.Y0, P.DUCT_EXIT[2] - P.Z_PANEL0
    ax.add_patch(Circle((u, v), P.HOLE_C / 2, fc="white", ec=HOLE, lw=2.5))
    ax.plot([u - 85, u + 85], [v, v], color=HOLE, lw=0.8)
    ax.plot([u, u], [v - 85, v + 85], color=HOLE, lw=0.8)
    dim(ax, (0, 0), (u, 0), -45, f"{u:.0f} from the FRONT edge")
    dim(ax, (0, 0), (0, v), -45, f"{v:.0f}", horiz=False)
    dim(ax, (u, v + P.HOLE_C / 2), (u, P.Z_APRON0 - P.Z_PANEL0), 120,
        f"{P.Z_APRON0 - P.Z_PANEL0 - v - P.HOLE_C / 2:.0f}", horiz=False, fs=12)
    ax.annotate(f"Ø{P.HOLE_C:.1f} (5-1/2\")", (u + P.HOLE_C / 2 * 0.7, v - P.HOLE_C / 2 * 0.7), (u + 150, v - 200),
                fontsize=14, color=HOLE, arrowprops=dict(arrowstyle="->", color=HOLE))
    ax.set_xlim(-140, Lc + 40)
    ax.set_ylim(-120, h_p + 30)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("2 · RIGHT panel C, outside (front on the left)", fontsize=16, loc="left")
    # (3) section through the stand at the duct (looking from the front), the route and its slope
    ax = fig.add_subplot(gs[1, :])
    ax.plot([-150, P.W + 300], [0, 0], color=INK, lw=2)
    ax.text(-150, 12, "floor", fontsize=12, color="#555")
    ax.add_patch(Rectangle((0, P.Z_SHELF0), P.W, P.TP, fc=PLY, ec=INK, lw=1.2))
    ax.add_patch(Rectangle((0, P.Z_TOP0), P.W, P.TOP_T, fc=PLY, ec=INK, lw=1.2))
    for xa, xb in (P.X_J_L, P.X_J_R):
        ax.add_patch(Rectangle((xa, P.Z_APRON0), xb - xa, P.W6, fc=WOOD, ec=INK, lw=1.0))
    for xa, xb in (P.X_PANEL_L, P.X_PANEL_R):
        ax.add_patch(Rectangle((xa, P.Z_PANEL0), xb - xa, P.Z_PANEL1 - P.Z_PANEL0, fc=PLY, ec=INK, lw=1.0))
    for xa, xb in (P.X_SILL_L, P.X_SILL_R):
        ax.add_patch(Rectangle((xa, P.Z_SILL0), xb - xa, P.SILL_T, fc=WOOD, ec=INK, lw=1.0))
    bx = P.BALLAST_BOX
    ax.add_patch(Rectangle((bx[0], P.Z_SHELF1), bx[1] - bx[0], P.BALLAST["size"][2], fc="#d5d8dc", ec="#888", lw=1,
                           alpha=0.6))
    ax.text((bx[0] + bx[1]) / 2, P.Z_SHELF1 + 200, "ballast (in front of the duct)", ha="center", fontsize=12,
            color="#555")
    ax.add_patch(Rectangle((bx[0] - P.T, P.Z_SHELF1), bx[1] - bx[0] + 2 * P.T, P.T, fc=WOOD, ec=INK, lw=1))
    ax.text(bx[1] + 50, P.Z_SHELF1 + 10, "back cleat P (flat)", fontsize=12, color="#555")
    d4, d5 = P.DUCT_D4, P.DUCT_D5
    x0 = P.DUCT_X_V
    ax.add_patch(Rectangle((x0 - d4 / 2, P.DUCT_Z_INC), d4, P.H_TOP + 120 - P.DUCT_Z_INC, fc="#bfc5cc", ec=INK, lw=1.4))
    ax.add_patch(Polygon([(x0 - d4 / 2, P.DUCT_Z_INC), (x0 + d4 / 2, P.DUCT_Z_INC),
                          (x0 + d5 / 2, P.DUCT_Z_INC - P.INC_L), (x0 - d5 / 2, P.DUCT_Z_INC - P.INC_L)],
                         fc="#bfc5cc", ec=INK, lw=1.4))
    zr0, zr1 = P.DUCT_Z_RUN0, P.DUCT_EXIT[2]
    ax.add_patch(Polygon([(x0 - d5 / 2, P.DUCT_Z_INC - P.INC_L), (x0 + d5 / 2, P.DUCT_Z_INC - P.INC_L),
                          (x0 + d5 / 2, zr0 + d5 / 2), (P.W, zr1 + d5 / 2), (P.W, zr1 - d5 / 2),
                          (x0 - d5 / 2, zr0 - d5 / 2)], fc="#bfc5cc", ec=INK, lw=1.4))
    ax.plot([x0, x0, P.W + 200], [P.H_TOP + 120, zr0, zr1 + 2.0], color="#d35400", lw=1.5, ls="-.")
    ax.annotate("drain screw\n(low point)", (P.DRAIN_X, zr0 - d5 / 2), (P.DRAIN_X + 130, P.Z_SHELF1 + 5),
                fontsize=13, color=HOLE, arrowprops=dict(arrowstyle="->", color=HOLE))
    ax.annotate(f"rises {P.DUCT_SLOPE:.0%} → {zr1 - zr0:.1f} mm over the run", (800, zr0 + 8 + d5 / 2),
                (700, P.Z_APRON0 + 30), fontsize=13, color="#d35400", arrowprops=dict(arrowstyle="->", color="#d35400"))
    ax.annotate("4→5 in increaser", (x0 + d5 / 2, P.DUCT_Z_INC - P.INC_L / 2), (x0 + 180, P.DUCT_Z_INC - 40),
                fontsize=13, arrowprops=dict(arrowstyle="->"))
    ax.annotate("to the window\n(owner part, 5 in)", (P.W + 10, zr1), (P.W + 40, zr1 + 140), fontsize=13,
                arrowprops=dict(arrowstyle="->"))
    dim(ax, (P.W, 0), (P.W, zr1), 120, f"{zr1:.0f}", horiz=False, fs=13)
    dim(ax, (0, 0), (0, zr0), -60, f"{zr0:.0f}", horiz=False, fs=13)
    dim(ax, (0, 0), (x0, 0), -40, f"{x0:.0f}", fs=13)
    ax.set_xlim(-200, P.W + 380)
    ax.set_ylim(-80, P.H_TOP + 150)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"3 · Section at y {P.DUCT_Y_V:.0f}, looking from the front: 4 in through the top, 5 in from under it; "
                 "heights above the floor", fontsize=16, loc="left")
    fig.suptitle("Exhaust duct cutouts and route (owner Q8) · mm (inches)", fontsize=20, weight="bold", x=0.02,
                 ha="left")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.03, hspace=0.12, wspace=0.05)
    save(fig, "duct_cutouts.png")


if __name__ == "__main__":
    duct_cutouts()
    cut_sheets()
    cut_boards()
    drawings()
    print("drawings written to", IMG)
