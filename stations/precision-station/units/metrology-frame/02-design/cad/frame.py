#!/usr/bin/env python3
"""PRS-MFR parametric CAD (CadQuery).  Generates one STEP per made/COTS part plus the assembly.

    pip install cadquery          (tested with cadquery 2.8, Python 3.12)
    python3 frame.py [clear_height_mm]      default 115 (R03 range 90-140 in 12.5 mm steps)

Outputs: step/<part>.step, step/PRS-MFR_assembly_h<h>.step, step/parts_report.md (bounding boxes, masses).
All dimensions come from ../calcs/params.py.  Station frame: origin = optical axis on the granite top
surface, X right, Y back, Z up.  Threads are modelled as tap-drill holes; the drawing notes carry the thread.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import params as P  # noqa: E402

OUT = HERE / "step"
TAP_M6, CLR_M6, CB_M6 = 5.0, 6.6, 11.0
TAP_M5, CLR_M5, CB_M5 = 4.2, 5.5, 9.5
DOWEL6 = 6.0


def holes(wp: cq.Workplane, pts, d, depth=None):
    return wp.pushPoints(pts).hole(d, depth)


# ---------------------------------------------------------------- bridge parts
def column():
    """1 x 4 in 6061 bar x 220.  Y faces: M6 column for web plates at 12.5 pitch + 2 M6 for the foot angle."""
    c = cq.Workplane("XY").box(P.COL_X, P.COL_Y, P.COL_Z, centered=(True, True, False))
    web_z = [P.CLEAR_HEIGHTS[0] + P.PLATE_T + P.BEAM_BOLT_Z[0] + i * P.HOLE_PITCH - P.COL_GAP for i in range(8)]
    foot_z = [20.0, 55.0]
    for face in (">Y", "<Y"):
        wp = c.faces(face).workplane(centerOption="CenterOfBoundBox")
        # workplane origin is at mid-height of the face; local y = global Z
        pts = [(0, z - P.COL_Z / 2) for z in web_z + foot_z]
        c = wp.pushPoints(pts).hole(TAP_M6, 12.5)   # <= 4 x 1/8 in tool (DR-08); hand-tap M6
    return c


def foot_angle(dowel: bool):
    """3 x 2 x 1/2 in 6061 angle x 50.  Modelled for the back (+Y) side: vertical leg against the column face."""
    v = cq.Workplane("XY").box(P.ANG_L, P.ANG_T, P.ANG_V_LEG, centered=(True, False, False))
    h = cq.Workplane("XY").box(P.ANG_L, P.ANG_LEG, P.ANG_T, centered=(True, False, False))
    a = v.union(h)
    a = a.faces(">Z[-2]").workplane(centerOption="CenterOfBoundBox")  # top of horizontal leg
    a = cq.Workplane("XY").add(v.union(h).val())
    by = P.FOOT_BOLT_Y - P.COL_Y / 2
    pts = [(-P.FOOT_BOLT_DX, by), (P.FOOT_BOLT_DX, by)]
    a = a.faces("<Z").workplane().pushPoints([(x, -y) for x, y in pts]).hole(CLR_M6)
    if dowel:
        a = a.faces("<Z").workplane().pushPoints([(0, -by)]).hole(DOWEL6)
    # vertical leg: 2 clearance holes to the column
    a = a.faces("<Y").workplane(centerOption="ProjectedOrigin", origin=(0, 0, 0)).pushPoints(
        [(0, 20.0 + P.COL_GAP), (0, 55.0 + P.COL_GAP)]).hole(CLR_M6)
    return a


def web_plate():
    """1/2 x 2-1/2 in 6061 flat bar x 260.8.  2 bolt holes per column + M5 edge holes for deck/tie."""
    w = cq.Workplane("XY").box(P.BEAM_L, P.BEAM_T, P.BEAM_H, centered=(True, True, False))
    pts = [(sx * P.COL_CX, z - P.BEAM_H / 2) for sx in (-1, 1) for z in P.BEAM_BOLT_Z]
    w = w.faces(">Y").workplane(centerOption="CenterOfBoundBox").pushPoints(pts).hole(CLR_M6)
    edge = [(x, 0) for x in (-90.0, -30.0, 30.0, 90.0)]
    w = w.faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints(edge).hole(TAP_M5, 12.0)
    w = w.faces("<Z").workplane(centerOption="CenterOfBoundBox").pushPoints(edge).hole(TAP_M5, 12.0)
    return w


def flange_plate(kind: str):
    """Deck (top, microscope mount) or tie (bottom, dock mount) plate, 3/8 in 6061, Ø50 objective window."""
    p = cq.Workplane("XY").box(P.PLATE_X, P.PLATE_Y, P.PLATE_T, centered=(True, True, False))
    p = p.faces(">Z").workplane(centerOption="CenterOfBoundBox").hole(P.WINDOW_D)
    screw = [(x, sy * P.BEAM_YC) for x in (-90.0, -30.0, 30.0, 90.0) for sy in (-1, 1)]
    face = ">Z" if kind == "deck" else "<Z"
    p = p.faces(face).workplane(centerOption="CenterOfBoundBox").pushPoints(
        [(x, y if kind == "deck" else -y) for x, y in screw]).cboreHole(CLR_M5, CB_M5, 5.5)
    if kind == "deck":   # PRS-OPT focus-rail mount, provisional until ICD-08
        p = p.faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints(
            [(sx * 40.0, sy * 40.0) for sx in (-1, 1) for sy in (-1, 1)]).hole(TAP_M6, P.PLATE_T)
        p = p.faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints([(-60.0, 0), (60.0, 0)]).hole(4.0, 8.0)
    else:                # PRS-DCK mount, in front of the axis, provisional until ICD-02/08
        p = p.faces("<Z").workplane(centerOption="CenterOfBoundBox").pushPoints(
            [(sx * 25.0, y) for sx in (-1, 1) for y in (25.0, 45.0)]).hole(TAP_M6, P.PLATE_T)
        p = p.faces("<Z").workplane(centerOption="CenterOfBoundBox").pushPoints([(-45.0, 45.0), (45.0, 45.0)]).hole(4.0, 8.0)
    return p


def stage_base():
    """6061 1/2 in plate 180 x 280: 6 counterbored M6 to granite, axis dowel + diamond dowel, M5 / 25 mm grid."""
    s = cq.Workplane("XY").box(P.SB_X, P.SB_Y, P.SB_T, centered=(True, True, False))
    top = lambda: s.faces(">Z").workplane(centerOption="CenterOfBoundBox")
    s = top().pushPoints([(x, y) for x, y in P.SB_INSERTS]).cboreHole(CLR_M6, CB_M6, 6.5)
    s = s.faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints([(x, y) for x, y, _ in P.SB_DOWELS]).hole(DOWEL6)
    grid = [(x, y) for x in (-62.5, -37.5, -12.5, 12.5, 37.5, 62.5) for y in [-112.5 + 25 * i for i in range(10)]]
    s = s.faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints(grid).hole(TAP_M5)
    return s


# ---------------------------------------------------------------- base, isolation, kinematic
def granite():
    g = cq.Workplane("XY").box(P.GRANITE["x"], P.GRANITE["y"], P.GRANITE["z"], centered=(True, True, False)).translate(
        (0, 0, -P.GRANITE["z"]))
    ins = [(sx * P.COL_CX + dx, sy * P.FOOT_BOLT_Y) for sx in (-1, 1) for dx in (-P.FOOT_BOLT_DX, P.FOOT_BOLT_DX)
           for sy in (-1, 1)] + list(P.SB_INSERTS)
    g = g.faces(">Z").workplane(centerOption="ProjectedOrigin", origin=(0, 0, 0)).pushPoints(ins).hole(10.0, 16.0)
    dw = [(x, y) for x, y, _ in P.BRIDGE_DOWELS] + [(x, y) for x, y, _ in P.SB_DOWELS]
    g = g.faces(">Z").workplane(centerOption="ProjectedOrigin", origin=(0, 0, 0)).pushPoints(dw).hole(8.0, 14.0)
    return g


def tray():
    """5052 1/4 in sheet (SendCutSend), 315 x 315 with 4 snubber tabs bent up 40 mm, spider cut-outs."""
    s = 2 * (P.GRANITE["x"] / 2 + P.SNUB_GAP + 3.0 + P.TRAY_T)   # outer at tab outer face
    t = cq.Workplane("XY").box(s, s, P.TRAY_T, centered=(True, True, False))
    # spider cut-outs between isolator arms (keeps 4 isolator pads, 3 ball-cup pads and a centre ring)
    for sx in (-1, 1):
        t = t.cut(cq.Workplane("XY").box(60, 150, P.TRAY_T, centered=(True, True, False)).translate((sx * 60, 0, 0)))
    for sy in (-1, 1):
        t = t.cut(cq.Workplane("XY").box(90, 50, P.TRAY_T, centered=(True, True, False)).translate((0, sy * 95, 0)))
    tab_h = 40.0
    for ang in (0, 90, 180, 270):
        tab = cq.Workplane("XY").box(60, P.TRAY_T, tab_h, centered=(True, False, False)).translate(
            (0, s / 2 - P.TRAY_T, P.TRAY_T)).rotate((0, 0, 0), (0, 0, 1), ang)
        t = t.union(tab)
    t = t.faces("<Z").workplane().pushPoints([(x, -y) for x, y, _ in P.KIN_XY]).hole(CLR_M5)
    return t


def isolator():
    return cq.Workplane("XY").circle(22.5).extrude(P.ISO_T)


def ball_cup():
    c = cq.Workplane("XY").box(30, 30, 12, centered=(True, True, False))
    c = c.faces("<Z").workplane().hole(10.0, 4.0)   # ball seat (ball epoxied, protrudes)
    return c.faces(">Z").workplane().pushPoints([(-10, 0), (10, 0)]).hole(TAP_M5, 8)


def deck_seat(kind: str):
    """Deck-side kinematic seat, 6061 block 50 x 30 x 12 on 2 x M6 at 25 mm (ICD-01 grid)."""
    b = cq.Workplane("XY").box(50, 30, 12, centered=(True, True, False))
    b = b.faces(">Z").workplane().pushPoints([(-12.5, 0), (12.5, 0)]).cboreHole(CLR_M6, CB_M6, 6.5)
    if kind == "cone":
        b = b.faces(">Z").workplane().cskHole(4.0, 14.0, 90)
    elif kind == "vee":
        for sx in (-1, 1):   # two Ø6 hardened pins parallel to Y form the vee
            b = b.faces(">Z").workplane().center(sx * 3.5, 0).rect(6, 30).cutBlind(-1.0)
    return b


# ---------------------------------------------------------------- assembly
def main(clear_h: float = 115.0):
    OUT.mkdir(exist_ok=True)
    parts = {
        "MFR-101_column": (column(), 2, "mill-carvera"),
        "MFR-102_foot_angle_plain": (foot_angle(False), 2, "mill-carvera"),
        "MFR-103_foot_angle_dowel": (foot_angle(True), 2, "mill-carvera"),
        "MFR-104_web_plate": (web_plate(), 2, "mill-carvera"),
        "MFR-105_deck_plate": (flange_plate("deck"), 1, "mill-carvera"),
        "MFR-106_tie_plate": (flange_plate("tie"), 1, "mill-carvera"),
        "MFR-107_stage_base": (stage_base(), 1, "mill-carvera"),
        "MFR-201_isolation_tray": (tray(), 1, "sendcutsend"),
        "MFR-202_ball_cup": (ball_cup(), 3, "mill-carvera"),
        "MFR-203_deck_seat_cone": (deck_seat("cone"), 1, "mill-carvera"),
        "MFR-204_deck_seat_vee": (deck_seat("vee"), 1, "mill-carvera"),
        "MFR-205_deck_seat_flat": (deck_seat("flat"), 1, "mill-carvera"),
        "MFR-001_granite": (granite(), 1, "cots"),
        "MFR-301_isolator": (isolator(), 4, "cots"),
    }
    rep = ["# Parts report (generated by frame.py — do not edit)", "",
           f"Assembly clear height {clear_h} mm.", "",
           "| Part | Qty | Route | Bounding box x × y × z (mm) | Volume (cm³) | Mass each (kg) |", "|---|---|---|---|---|---|"]
    dens = {"cots": None, "sendcutsend": 2.68e-6}
    for name, (wp, qty, route) in parts.items():
        cq.exporters.export(wp, str(OUT / f"{name}.step"))
        bb = wp.val().BoundingBox()
        vol = wp.val().Volume()
        rho = P.GR_RHO if "granite" in name else (1.3e-6 if "isolator" in name else dens.get(route, P.AL_RHO))
        rep.append(f"| {name} | {qty} | {route} | {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} | {vol/1e3:.1f} | {vol*rho:.3f} |")

    # place parts in the station frame
    z_web = clear_h + P.PLATE_T
    asm = cq.Assembly(name="PRS-MFR")
    asm.add(parts["MFR-001_granite"][0], name="granite", color=cq.Color(0.15, 0.15, 0.15))
    for sx in (-1, 1):
        asm.add(parts["MFR-101_column"][0], name=f"column_{sx}", loc=cq.Location((sx * P.COL_CX, 0, P.COL_GAP)))
        for sy in (-1, 1):
            part = "MFR-103_foot_angle_dowel" if sy < 0 else "MFR-102_foot_angle_plain"
            rot = 0 if sy > 0 else 180
            asm.add(parts[part][0], name=f"angle_{sx}_{sy}",
                    loc=cq.Location((sx * P.COL_CX, sy * P.COL_Y / 2, 0), (0, 0, 1), rot))
    for sy in (-1, 1):
        asm.add(parts["MFR-104_web_plate"][0], name=f"web_{sy}", loc=cq.Location((0, sy * P.BEAM_YC, z_web)))
    asm.add(parts["MFR-106_tie_plate"][0], name="tie", loc=cq.Location((0, 0, clear_h)))
    asm.add(parts["MFR-105_deck_plate"][0], name="deck", loc=cq.Location((0, 0, z_web + P.BEAM_H)))
    asm.add(parts["MFR-107_stage_base"][0], name="stage_base", loc=cq.Location((0, 0, 0)))
    z_tray = -P.GRANITE["z"] - P.ISO_T - P.TRAY_T
    asm.add(parts["MFR-201_isolation_tray"][0], name="tray", loc=cq.Location((0, 0, z_tray)))
    for i, (x, y) in enumerate(P.ISO_XY):
        asm.add(parts["MFR-301_isolator"][0], name=f"iso_{i}", loc=cq.Location((x, y, z_tray + P.TRAY_T)))
    for i, (x, y, kind) in enumerate(P.KIN_XY):
        asm.add(parts["MFR-202_ball_cup"][0], name=f"cup_{i}", loc=cq.Location((x, y, z_tray - 12)))
        asm.add(parts[f"MFR-20{3 + ['cone', 'vee', 'flat'].index(kind)}_deck_seat_{kind}"][0], name=f"seat_{kind}",
                loc=cq.Location((x, y, z_tray - 12 - 6 - 12)))
    asm.save(str(OUT / f"PRS-MFR_assembly_h{int(clear_h)}.step"))
    comp = asm.toCompound()
    # The SVG exporter draws the projection with world X up; rotating the model 90 deg about Y puts Z up.
    shown = comp.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90)
    for view, d in (("iso", (0.9, -1.4, -1.0)), ("front", (0, -1, 0)), ("side", (-1, 0, 0))):
        cq.exporters.export(cq.Workplane().add(shown), str(OUT / f"assembly_h{int(clear_h)}_{view}.svg"),
                            opt={"width": 900, "height": 700, "projectionDir": d, "showHidden": False,
                                 "strokeWidth": 0.4})
    bb = comp.BoundingBox()
    rep += ["", f"Assembly bounding box: {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} mm "
            f"(z from {bb.zmin:.1f} to {bb.zmax:.1f}, granite top = 0)."]
    (OUT / "parts_report.md").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 115.0)
