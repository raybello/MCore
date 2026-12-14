"""Build FRM-BAS fabrication drafts from layout.py.

Outputs (in this folder):
  deck_plate_1.dxf, deck_plate_2.dxf   SendCutSend cut files, plate-local coords (0,0 = plate front-left), mm;
                                        grid + hold-down holes at layout.D_GRID (5.0 mm tap drill, tapped by hand)
  deck_plate_*_tapped.dxf               same with 5.16 mm holes for SendCutSend M6 tapping (quote variant)
  corner_bracket_flat.dxf               FRM-BAS-P07 bent 5052 angle (structural + hold-down)
  arm_pedestal.dxf                      SendCutSend cut file
  foot_bracket_flat.dxf                 flat pattern sketch (bend line on layer BEND; SendCutSend bends from the STEP)
  deck_layout.dxf                       review drawing: both plates, zones, members, legs (not for cutting)
  deck_layout.png                       preview of deck_layout
  step/*.step                           3D: deck plates, pedestal, foot bracket, corner bracket, frame assembly
  export/FRM-BAS.step                   ADR-0018 export (bench frame = this unit's frame); GLB via tools/render.py
  feature_report.md                     feature counts and min web check

Requires: ezdxf, cadquery, matplotlib  (pip install ezdxf cadquery matplotlib)
Run: python3 build.py [--no-step]
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path

import ezdxf

import layout as LY

HERE = Path(__file__).resolve().parent


# ------------------------------------------------------------------------------------------
# geometry helpers
# ------------------------------------------------------------------------------------------
def plate_outline(plate: int) -> list[tuple[float, float, float]]:
    """Closed outline as (x, y, bulge) in plate-local coords, CCW, with seam notches."""
    w, h = LY.PLATE_W, LY.CELL_Y
    notches = sorted(n.y for n in LY.deck_layout().notches)
    r = LY.D_CLR_M6 / 2
    pts: list[tuple[float, float, float]] = []
    if plate == 1:   # seam on the right edge (local x = 500), traverse upward
        pts += [(0, 0, 0), (w, 0, 0)]
        for y in notches:
            pts += [(w, y - r, -1.0), (w, y + r, 0)]
        pts += [(w, h, 0), (0, h, 0)]
    else:            # seam on the left edge (local x = 0), traverse downward
        pts += [(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0)]
        for y in reversed(notches):
            pts += [(0, y + r, -1.0), (0, y - r, 0)]
    return pts


def obround(cx, cy, length, width):
    r = width / 2
    hl = length / 2 - r
    return [(cx - hl, cy - r, 0), (cx + hl, cy - r, 1.0), (cx + hl, cy + r, 0), (cx - hl, cy + r, 1.0)]


def plate_features(plate: int, d_grid: float | None = None):
    L = LY.deck_layout(d_grid)
    x0 = 0.0 if plate == 1 else LY.SEAM_X
    holes = [h for h in L.holes if LY.plate_of(h.x) == plate]
    slots = [s for s in L.slots if LY.plate_of(s.cx) == plate]
    return x0, holes, slots


# ------------------------------------------------------------------------------------------
# DXF
# ------------------------------------------------------------------------------------------
def new_doc():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    return doc


def write_plate_dxf(plate: int, d_grid: float | None = None, suffix: str = "") -> Counter:
    doc = new_doc()
    msp = doc.modelspace()
    msp.add_lwpolyline(plate_outline(plate), format="xyb", close=True)
    x0, holes, slots = plate_features(plate, d_grid)
    for h in holes:
        msp.add_circle((h.x - x0, h.y), h.d / 2)
    for s in slots:
        msp.add_lwpolyline(obround(s.cx - x0, s.cy, s.length, s.width), format="xyb", close=True)
    doc.saveas(HERE / f"deck_plate_{plate}{suffix}.dxf")
    c = Counter(f"{h.kind} d{h.d}" for h in holes)
    c["pass-through slot"] = len(slots)
    return c


def write_pedestal_dxf() -> None:
    doc = new_doc()
    msp = doc.modelspace()
    w, h = LY.PED_X1 - LY.PED_X0, LY.PED_Y1 - LY.PED_Y0
    rc = 5.0
    msp.add_lwpolyline([(rc, 0, 0), (w - rc, 0, 0.4142), (w, rc, 0), (w, h - rc, 0.4142), (w - rc, h, 0),
                        (rc, h, 0.4142), (0, h - rc, 0), (0, rc, 0.4142)], format="xyb", close=True)
    for x, y in LY.ARM_SCREWS:
        msp.add_circle((x - LY.PED_X0, y - LY.PED_Y0), LY.D_CLR_M4 / 2)
    for x, y in LY.PED_FRAME_BOLTS:
        msp.add_circle((x - LY.PED_X0, y - LY.PED_Y0), LY.D_CLR_M6 / 2)
    doc.saveas(HERE / "arm_pedestal.dxf")


# foot bracket (bent 5052): base flange under the leg end, vertical flange on the leg outer face
FB_W, FB_BASE, FB_UP, FB_T = 40.0, 60.0, 60.0, LY.T_FOOT_BRACKET
FB_STUD_FROM_BEND = FB_T + LY.P / 2          # foot stud on the leg axis (enters the 6.8 mm centre bore)
FB_UP_HOLES = (FB_T + 20.0, FB_T + 45.0)     # M6 into the leg side T-slot


def write_foot_bracket_dxf() -> None:
    doc = new_doc()
    doc.layers.add("BEND", color=1)
    msp = doc.modelspace()
    # Approximate flat length: outside dims minus one thickness (k-factor/bend deduction set by SendCutSend)
    total = FB_BASE + FB_UP - FB_T
    msp.add_lwpolyline([(0, 0), (FB_W, 0), (FB_W, total), (0, total)], close=True)
    bend_y = FB_BASE - FB_T / 2
    msp.add_line((0, bend_y), (FB_W, bend_y), dxfattribs={"layer": "BEND"})
    msp.add_circle((FB_W / 2, FB_BASE - FB_STUD_FROM_BEND), LY.D_TAP_M6 / 2)
    for z in FB_UP_HOLES:
        msp.add_circle((FB_W / 2, bend_y + (z - FB_T / 2)), LY.D_CLR_M6 / 2)
    doc.saveas(HERE / "foot_bracket_flat.dxf")


def write_corner_bracket_dxf() -> None:
    """FRM-BAS-P07 flat blank: two 40 mm legs, width 36, one 6.6 hole per leg 20 mm from the other leg's outer face."""
    doc = new_doc()
    doc.layers.add("BEND", color=1)
    msp = doc.modelspace()
    t, w = LY.CB_T, LY.CB_W
    total = 2 * LY.CB_LEG - t          # approximate flat length; SendCutSend applies its own bend deduction
    msp.add_lwpolyline([(0, 0), (w, 0), (w, total), (0, total)], close=True)
    bend_y = LY.CB_LEG - t / 2
    msp.add_line((0, bend_y), (w, bend_y), dxfattribs={"layer": "BEND"})
    for yy in (LY.CB_LEG - LY.CB_HOLE_FROM_BEND, total - (LY.CB_LEG - LY.CB_HOLE_FROM_BEND)):
        msp.add_circle((w / 2, yy), LY.D_CLR_M6 / 2)
    doc.saveas(HERE / "corner_bracket_flat.dxf")


def write_layout_dxf() -> None:
    doc = new_doc()
    for name, col in (("PLATES", 7), ("HOLES", 3), ("SLOTS", 5), ("ZONES", 2), ("MEMBERS", 8),
                      ("LEGS", 1), ("PEDESTAL", 6), ("TEXT", 7)):
        doc.layers.add(name, color=col)
    msp = doc.modelspace()
    for plate in (1, 2):
        x0 = 0.0 if plate == 1 else LY.SEAM_X
        msp.add_lwpolyline([(x + x0, y, b) for x, y, b in plate_outline(plate)], format="xyb", close=True,
                           dxfattribs={"layer": "PLATES"})
    L = LY.deck_layout()
    for h in L.holes:
        msp.add_circle((h.x, h.y), h.d / 2, dxfattribs={"layer": "HOLES"})
    for s in L.slots:
        msp.add_lwpolyline(obround(s.cx, s.cy, s.length, s.width), format="xyb", close=True,
                           dxfattribs={"layer": "SLOTS"})
    for z, rects in LY.ZONES.items():
        for a, b, c, d in rects:
            msp.add_lwpolyline([(a, b), (c, b), (c, d), (a, d)], close=True, dxfattribs={"layer": "ZONES"})
        a, b, c, d = rects[0] if z != "ARM" else rects[1]
        msp.add_text(z, height=18, dxfattribs={"layer": "TEXT"}).set_placement((a + 8, d - 26))
    for name, (xa, ya), (xb, yb) in LY.member_segments():
        if xa == xb:
            pts = [(xa - LY.H, ya), (xa + LY.H, ya), (xa + LY.H, yb), (xa - LY.H, yb)]
        else:
            pts = [(xa, ya - LY.H), (xb, ya - LY.H), (xb, ya + LY.H), (xa, ya + LY.H)]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "MEMBERS", "linetype": "DASHED"})
    for x, y in LY.LEG_XY:
        msp.add_lwpolyline([(x - LY.H, y - LY.H), (x + LY.H, y - LY.H), (x + LY.H, y + LY.H), (x - LY.H, y + LY.H)],
                           close=True, dxfattribs={"layer": "LEGS"})
    msp.add_lwpolyline([(LY.PED_X0, LY.PED_Y0), (LY.PED_X1, LY.PED_Y0), (LY.PED_X1, LY.PED_Y1), (LY.PED_X0, LY.PED_Y1)],
                       close=True, dxfattribs={"layer": "PEDESTAL"})
    doc.layers.add("UNDERDECK", color=1)
    for name, a, b, c, d, z, _u in LY.UNDER_DECK:
        msp.add_lwpolyline([(a, b), (c, b), (c, d), (a, d)], close=True, dxfattribs={"layer": "UNDERDECK"})
        msp.add_text(f"{name} z<={z:.0f}", height=8, dxfattribs={"layer": "UNDERDECK"}).set_placement((a + 4, b + 4))
    msp.add_text("DATUM (0,0)", height=10, dxfattribs={"layer": "TEXT"}).set_placement((15, -20))
    doc.saveas(HERE / "deck_layout.dxf")


def write_png() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon, Rectangle

    L = LY.deck_layout()
    fig, ax = plt.subplots(figsize=(14, 12.5), dpi=110)
    colors = {"WET": "#9ecae1", "CTS": "#c7e9c0", "PRS": "#fdd0a2", "CUR": "#fcbba1", "RCK": "#dadaeb",
              "WIO": "#f2f0b5", "FDR": "#d9d9d9", "ARM": "#ffffff"}
    for z, rects in LY.ZONES.items():
        for a, b, c, d in rects:
            ax.add_patch(Rectangle((a, b), c - a, d - b, fc=colors[z], ec="#555", lw=0.8, alpha=0.6, zorder=0))
        a, b, c, d = rects[0] if z != "ARM" else rects[1]
        ax.text(a + 6, d - 22, z, fontsize=13, weight="bold", zorder=5)
    for name, (xa, ya), (xb, yb) in LY.member_segments():
        if xa == xb:
            ax.add_patch(Rectangle((xa - LY.H, ya), LY.P, yb - ya, fc="none", ec="#7f2704", ls="--", lw=1, zorder=2))
        else:
            ax.add_patch(Rectangle((xa, ya - LY.H), xb - xa, LY.P, fc="none", ec="#7f2704", ls="--", lw=1, zorder=2))
    for x, y in LY.LEG_XY:
        ax.add_patch(Rectangle((x - LY.H, y - LY.H), LY.P, LY.P, fc="#7f2704", alpha=0.35, zorder=2))
    for name, a, b, c, d, _z, _u in LY.UNDER_DECK:
        ax.add_patch(Rectangle((a, b), c - a, d - b, fc="none", ec="#d62728", ls=":", lw=1.6, zorder=3))
        ax.text(a + 4, b + 6, f"under deck: {name}", fontsize=8, color="#d62728", zorder=6)
    ax.add_patch(Rectangle((LY.PED_X0, LY.PED_Y0), LY.PED_X1 - LY.PED_X0, LY.PED_Y1 - LY.PED_Y0,
                           fc="#bcbddc", ec="#54278f", lw=1.5, alpha=0.6, zorder=3))
    ax.text(LY.PED_X0 + 4, LY.PED_Y0 + 4, "arm pedestal", fontsize=8, zorder=6)
    kc = {"grid": "#2171b5", "hold": "#e6550d", "perim": "#31a354", "ped_bolt": "#54278f",
          "head_relief": "#756bb1", "mark": "#000000"}
    for h in L.holes:
        ax.add_patch(Circle((h.x, h.y), h.d / 2, fc="none" if h.kind == "grid" else kc[h.kind],
                            ec=kc[h.kind], lw=0.6, zorder=4))
    for n in L.notches:
        ax.add_patch(Circle((n.x, n.y), n.d / 2, fc=kc["ped_bolt"], ec=kc["ped_bolt"], zorder=4))
    for s in L.slots:
        r, hl = s.width / 2, s.length / 2 - s.width / 2
        ts = [math.pi * k / 24 for k in range(25)]
        pts = [(s.cx + hl + r * math.sin(t), s.cy - r * math.cos(t)) for t in ts]
        pts += [(s.cx - hl - r * math.sin(t), s.cy + r * math.cos(t)) for t in ts]
        ax.add_patch(Polygon(pts, closed=True, fc="#08306b", ec="#08306b", alpha=0.8, zorder=4))
    ax.add_patch(Rectangle((0, 0), LY.PLATE_W, LY.CELL_Y, fc="none", ec="k", lw=2, zorder=5))
    ax.add_patch(Rectangle((LY.PLATE_W, 0), LY.PLATE_W, LY.CELL_Y, fc="none", ec="k", lw=2, zorder=5))
    ax.plot(*LY.ARM_C, marker="+", ms=18, color="#54278f", zorder=6)
    ax.set_xlim(-30, 1030)
    ax.set_ylim(-60, 880)
    ax.set_aspect("equal")
    ax.set_xticks(range(0, 1001, 100))
    ax.set_yticks(range(0, 851, 50))
    ax.grid(alpha=0.25)
    ax.set_title("FRM-BAS deck layout (top view, datum front-left). Blue o = M6 grid 25 mm (Ø5.0 tap drill, tapped per station); orange = M6 hold-downs;\n"
                 "green = M6 clearance (perimeter / FRM-ENC band); navy = pass-throughs; dashed = 4040 members; brown = legs; "
                 "red dotted = under-deck reservations",
                 fontsize=10)
    ax.text(0, -45, "FRONT (doors)", fontsize=11)
    fig.tight_layout()
    fig.savefig(HERE / "deck_layout.png")


# ------------------------------------------------------------------------------------------
# STEP (cadquery)
# ------------------------------------------------------------------------------------------
def build_step() -> None:
    import cadquery as cq

    out = HERE / "step"
    out.mkdir(exist_ok=True)

    def deck_solid(plate: int):
        x0, holes, slots = plate_features(plate)
        wp = cq.Workplane("XY").box(LY.PLATE_W, LY.CELL_Y, LY.T_DECK, centered=False)
        by_d: dict[float, list] = {}
        for h in holes:
            by_d.setdefault(h.d, []).append((h.x - x0, h.y))
        for d, pts in by_d.items():
            wp = wp.faces(">Z").workplane(origin=(0, 0, LY.T_DECK)).pushPoints(pts).hole(d)
        for s in slots:
            cut = (cq.Workplane("XY").center(s.cx - x0, s.cy).slot2D(s.length, s.width)
                   .extrude(LY.T_DECK))
            wp = wp.cut(cut)
        for n in LY.deck_layout().notches:
            cyl = cq.Workplane("XY").center(n.x - x0, n.y).circle(n.d / 2).extrude(LY.T_DECK)
            wp = wp.cut(cyl)
        return wp

    def pedestal_solid():
        w, h = LY.PED_X1 - LY.PED_X0, LY.PED_Y1 - LY.PED_Y0
        wp = cq.Workplane("XY").box(w, h, LY.T_PED, centered=False).edges("|Z").fillet(5.0)
        wp = wp.faces(">Z").workplane(origin=(0, 0, LY.T_PED)).pushPoints(
            [(x - LY.PED_X0, y - LY.PED_Y0) for x, y in LY.ARM_SCREWS]).hole(LY.D_CLR_M4)
        wp = wp.faces(">Z").workplane(origin=(0, 0, LY.T_PED)).pushPoints(
            [(x - LY.PED_X0, y - LY.PED_Y0) for x, y in LY.PED_FRAME_BOLTS]).hole(LY.D_CLR_M6)
        return wp

    def foot_bracket_solid():
        # local: X across width, Y = along base away from the bend (outer face of up-flange at Y=0), Z up
        base = cq.Workplane("XY").box(FB_W, FB_BASE, FB_T, centered=(True, False, False))
        up = cq.Workplane("XY").box(FB_W, FB_T, FB_UP, centered=(True, False, False))
        s = base.union(up)
        s = s.cut(cq.Workplane("XY").center(0, FB_STUD_FROM_BEND).circle(LY.D_TAP_M6 / 2).extrude(FB_T))
        for z in FB_UP_HOLES:
            s = s.cut(cq.Workplane("XZ").center(0, z).circle(LY.D_CLR_M6 / 2).extrude(-FB_T))
        return s

    def corner_bracket_solid():
        # local: bend outer corner at the origin; leg A in the XY plane along +Y, leg B in the XZ plane along +Z
        t, w, leg = LY.CB_T, LY.CB_W, LY.CB_LEG
        a = cq.Workplane("XY").box(w, leg, t, centered=(True, False, False))
        b = cq.Workplane("XY").box(w, t, leg, centered=(True, False, False))
        s_ = a.union(b)
        s_ = s_.cut(cq.Workplane("XY").center(0, LY.CB_HOLE_FROM_BEND).circle(LY.D_CLR_M6 / 2).extrude(t))
        s_ = s_.cut(cq.Workplane("XZ").center(0, LY.CB_HOLE_FROM_BEND).circle(LY.D_CLR_M6 / 2).extrude(-t))
        return s_

    cb = corner_bracket_solid()
    cq.exporters.export(cb, str(out / "corner_bracket.step"))

    d1, d2 = deck_solid(1), deck_solid(2)
    ped = pedestal_solid()
    fb = foot_bracket_solid()
    cq.exporters.export(d1, str(out / "deck_plate_1.step"))
    cq.exporters.export(d2, str(out / "deck_plate_2.step"))
    cq.exporters.export(ped, str(out / "arm_pedestal.step"))
    cq.exporters.export(fb, str(out / "foot_bracket.step"))

    # Frame assembly (extrusions simplified as 40 x 40 solid bars)
    asm = cq.Assembly(name="FRM-BAS")
    zt = LY.Z_GRID_BOTTOM
    for name, (xa, ya), (xb, yb) in LY.member_segments():
        if xa == xb:
            bar = cq.Workplane("XY").box(LY.P, yb - ya, LY.P, centered=False).translate((xa - LY.H, ya, zt))
        else:
            bar = cq.Workplane("XY").box(xb - xa, LY.P, LY.P, centered=False).translate((xa, ya - LY.H, zt))
        asm.add(bar, name=name, color=cq.Color(0.75, 0.75, 0.78))
    zl = LY.H_FOOT_NOM + LY.T_FOOT_BRACKET
    for i, (x, y) in enumerate(LY.LEG_XY):
        leg = cq.Workplane("XY").box(LY.P, LY.P, LY.L_LEG, centered=False).translate((x - LY.H, y - LY.H, zl))
        asm.add(leg, name=f"leg_{i}", color=cq.Color(0.75, 0.75, 0.78))
        # levelling foot: Elesa LS.A-40-8.5-AS base (D 40, h3 20 incl. NBR disk) + exposed M6 stem
        base = cq.Workplane("XY").circle(LY.FOOT_D / 2).extrude(LY.FOOT_BASE_H).translate((x, y, 0))
        stem = cq.Workplane("XY").circle(3.0).extrude(LY.FOOT_STEM_NOM).translate((x, y, LY.FOOT_BASE_H))
        asm.add(base, name=f"foot_{i}", color=cq.Color(0.1, 0.1, 0.1))
        asm.add(stem, name=f"foot_stem_{i}", color=cq.Color(0.55, 0.55, 0.58))
        # up-flange on the leg face towards X = 500 (MCORE-127: never on the outer Y face, which passed the
        # 850 mm footprint by FB_T); base flange runs under the leg end away from that face
        inner_pos = x < LY.CELL_X / 2       # leg at X = 250: flange on its +X face, base towards -X
        xf = x + LY.H + FB_T if inner_pos else x - LY.H - FB_T
        loc = cq.Location(cq.Vector(xf, y, LY.H_FOOT_NOM), cq.Vector(0, 0, 1), 90 if inner_pos else -90)
        asm.add(fb, name=f"foot_bracket_{i}", loc=loc, color=cq.Color(0.6, 0.6, 0.65))
    asm.add(d1, name="deck_plate_1", loc=cq.Location(cq.Vector(0, 0, LY.Z_GRID_TOP)), color=cq.Color(0.85, 0.85, 0.9))
    asm.add(d2, name="deck_plate_2", loc=cq.Location(cq.Vector(LY.SEAM_X, 0, LY.Z_GRID_TOP)), color=cq.Color(0.85, 0.85, 0.9))
    asm.add(ped, name="arm_pedestal", loc=cq.Location(cq.Vector(LY.PED_X0, LY.PED_Y0, LY.Z_DECK_TOP)),
            color=cq.Color(0.5, 0.4, 0.7))
    asm.save(str(out / "frm_bas_assembly.step"))
    exp = HERE / "export"
    exp.mkdir(exist_ok=True)
    asm.save(str(exp / "FRM-BAS.step"))      # ADR-0018 export; this unit's frame is the bench frame
    return cb


# ------------------------------------------------------------------------------------------
def min_web_report() -> list[str]:
    L = LY.deck_layout()
    worst = (1e9, None, None)
    hs = L.holes
    for i, a in enumerate(hs):
        for b in hs[i + 1:]:
            if LY.plate_of(a.x) != LY.plate_of(b.x):
                continue
            web = math.hypot(a.x - b.x, a.y - b.y) - (a.d + b.d) / 2
            if web < worst[0]:
                worst = (web, a, b)
    edge = min(min(h.x, LY.CELL_X - h.x, h.y, LY.CELL_Y - h.y, abs(h.x - LY.SEAM_X)) - h.d / 2 for h in hs)
    w, a, b = worst
    return [f"* Minimum web between two holes: {w:.2f} mm ({a.kind} at ({a.x}, {a.y}) / {b.kind} at ({b.x}, {b.y}))",
            f"* Minimum hole edge to plate edge or seam: {edge:.2f} mm",
            f"* Grid positions removed for clearance (pedestal, pass-throughs, other holes): {L.removed_grid}"]


def main() -> None:
    lines = ["# FRM-BAS deck feature report (generated by cad/build.py; do not edit)", ""]
    lines.append(f"Grid and hold-down holes: Ø{LY.D_GRID} mm ({'SendCutSend-tapped M6' if LY.TAP_AT_SENDCUTSEND else 'M6 tap drill, cut only; tapped by hand per station'}); "
                 f"`deck_plate_N_tapped.dxf` is the Ø{LY.D_TAP_M6} SendCutSend-tapping variant for the quote.")
    lines.append("")
    for p in (1, 2):
        c = write_plate_dxf(p)
        write_plate_dxf(p, LY.D_TAP_M6, "_tapped")
        lines.append(f"## deck_plate_{p}.dxf")
        lines += [f"* {k}: {v}" for k, v in sorted(c.items())]
        lines.append("")
    write_pedestal_dxf()
    write_foot_bracket_dxf()
    write_corner_bracket_dxf()
    write_layout_dxf()
    write_png()
    taps = sum(1 for h in LY.deck_layout().holes if h.kind in ("grid", "hold"))
    lines += ["## Checks", f"* Total M6 holes, grid + hold-down (both plates): {taps}"] + min_web_report()
    (HERE / "feature_report.md").write_text("\n".join(lines) + "\n")
    if "--no-step" not in sys.argv:
        build_step()
    print("\n".join(lines))


if __name__ == "__main__":
    main()
