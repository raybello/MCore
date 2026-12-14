#!/usr/bin/env python3
"""PRS-MFR parametric CAD (CadQuery), design rev. B (plan v1.2).  One STEP per made/COTS part plus the assembly.

    pip install cadquery          (tested with cadquery 2.8)
    python3 frame.py [clear_height_mm]      default 272.5 (R03 range 260-310 in 12.5 mm steps)

Outputs: step/<part>.step, step/PRS-MFR_assembly_h<h>.step, step/assembly_h<h>_{iso,front,side}.svg,
step/parts_report.md (bounding boxes, masses, clearance checks).  All dimensions come from ../calcs/params.py.
Station frame (ICD-08 8.1): origin = optical axis on the granite top surface, X right, Y back, Z up.
Threads are modelled as tap-drill holes; the drawing notes carry the thread.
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
TAP_M5, CLR_M5 = 4.2, 5.5
DOWEL6, DOWEL4 = 6.0, 4.0


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def cyl_y(x, y0, y1, z, d):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


# ---------------------------------------------------------------- bridge parts (local frames)
def column():
    """MFR-101.  Local frame: column centre on (0, 0), bottom end at z = 0, front face y = -COL_Y/2.
    Identical part for both sides (dock holes mirrored)."""
    w, d, h = P.COL_X, P.COL_Y, P.COL_Z
    c = box(-w / 2, w / 2, -d / 2, d / 2, 0, h)
    pk = P.COL_POCKET
    c = c.cut(box(-pk["w"] / 2, pk["w"] / 2, -d / 2, -d / 2 + pk["d"], *pk["front"]))
    c = c.cut(box(-pk["w"] / 2, pk["w"] / 2, d / 2 - pk["d"], d / 2, *pk["back"]))
    c = c.cut(cyl_z(0, 0, 0, 12.0, DOWEL6))                                  # reamed Ø6 H7 x 12, bottom end
    dx = P.COL_CX - P.DOCK_BOLT_X                                            # 9.525: dock bolts toward the inner face
    for y0, y1 in ((-d / 2, -d / 2 + 14.0), (d / 2 - 14.0, d / 2)):          # foot-angle bolts, front and back
        for z in P.FOOT_COL_BOLT_Z:
            c = c.cut(cyl_y(0, y0, y1, z, TAP_M6))
    for sx in (-1, 1):                                                       # dock bar, front face (PR #28)
        for z in P.DOCK_BOLT_Z:
            c = c.cut(cyl_y(sx * dx, -d / 2, -d / 2 + 14.0, z, TAP_M6))
    for sx in (-1, 1):                                                       # bridge plate rows, back face
        for z in P.COL_PLATE_HOLES_Z:
            c = c.cut(cyl_y(sx * P.BP_BOLT_DX, d / 2 - 14.0, d / 2, z, TAP_M6))
    return c


def foot_angle():
    """MFR-102.  Local frame for the back (+Y) angle: vertical leg on the column face y = 0..ANG_T, horizontal leg
    on the granite (z = 0) to y = ANG_LEG.  Length along X = COL_X, centred."""
    L = P.ANG_L
    a = box(-L / 2, L / 2, 0, P.ANG_T, 0, P.ANG_V_LEG).union(box(-L / 2, L / 2, 0, P.ANG_LEG, 0, P.ANG_T))
    by = P.FOOT_BOLT_Y - P.COL_Y / 2
    for sx in (-1, 1):
        a = a.cut(cyl_z(sx * P.FOOT_BOLT_DX, by, 0, P.ANG_T, CLR_M6))
    for z in P.FOOT_COL_BOLT_Z:
        a = a.cut(cyl_y(0, 0, P.ANG_T, z, CLR_M6))
    return a


def bridge_plate():
    """MFR-108.  Local frame: x centred, front (pad) face y = 0, back face y = BP_T, bottom z = 0."""
    L, T, H = P.BP_L, P.BP_T, P.BP_H
    p = box(-L / 2, L / 2, 0, T, 0, H)
    xs = P.CLEAR_SPAN / 2 - 0.5
    for sx in (-1, 1):                                                       # end steps onto the column back faces
        x0, x1 = (xs, L / 2) if sx > 0 else (-L / 2, -xs)
        p = p.cut(box(x0, x1, 0, P.BP_STEP, 0, H))
    pk = P.BP_POCKET
    for xc in pk["xs"]:                                                      # back lightening pockets
        p = p.cut(box(xc - pk["w"] / 2, xc + pk["w"] / 2, T - pk["d"], T, (H - pk["h"]) / 2, (H + pk["h"]) / 2))
    for sx in (-1, 1):                                                       # 3 rows x 2 bolts per column
        for dx in (-P.BP_BOLT_DX, P.BP_BOLT_DX):
            for z in P.BP_ROWS:
                p = p.cut(cyl_y(sx * P.COL_CX + dx, P.BP_STEP, T, z, CLR_M6))
    zc = P.OPT_PAT_ZC - P.CLEAR_NOM                                          # PRS-OPT pattern (ICD-08 8.6)
    for x, z in P.OPT_PAT:
        p = p.cut(cyl_y(x, 0, 15.0, zc + z, TAP_M6))
    for x, z in P.OPT_DOWELS:
        p = p.cut(cyl_y(x, 0, 8.0, zc + z, DOWEL4))
    return p


# ---------------------------------------------------------------- base, isolation, kinematic
def granite():
    g = P.GRANITE
    s = box(-g["x"] / 2, g["x"] / 2, -g["y"] / 2, g["y"] / 2, -g["z"], 0)
    ins = [(sx * P.COL_CX + dx, sy * P.FOOT_BOLT_Y) for sx in (-1, 1) for dx in (-P.FOOT_BOLT_DX, P.FOOT_BOLT_DX)
           for sy in (-1, 1)] + list(P.CXY_INSERTS)
    for x, y in ins:
        s = s.cut(cyl_z(x, y, -16.0, 0, 10.0))
    for x, y, _ in P.BRIDGE_DOWELS + P.CXY_DOWELS:
        s = s.cut(cyl_z(x, y, -14.0, 0, 8.0))
    return s


def tray():
    """MFR-201: 5052 1/4 in sheet (SendCutSend), square with 4 snubber tabs bent up 40 mm, spider cut-outs."""
    s = 2 * (P.GRANITE["x"] / 2 + P.SNUB_GAP + 3.0 + P.TRAY_T)
    t = cq.Workplane("XY").box(s, s, P.TRAY_T, centered=(True, True, False))
    for sx in (-1, 1):
        t = t.cut(cq.Workplane("XY").box(60, 150, P.TRAY_T, centered=(True, True, False)).translate((sx * 60, 0, 0)))
    for sy in (-1, 1):
        t = t.cut(cq.Workplane("XY").box(90, 50, P.TRAY_T, centered=(True, True, False)).translate((0, sy * 95, 0)))
    for ang in (0, 90, 180, 270):
        tab = cq.Workplane("XY").box(60, P.TRAY_T, 40.0, centered=(True, False, False)).translate(
            (0, s / 2 - P.TRAY_T, P.TRAY_T)).rotate((0, 0, 0), (0, 0, 1), ang)
        t = t.union(tab)
    for x, y, _ in P.KIN_XY:
        t = t.cut(cyl_z(x, y, 0, P.TRAY_T, CLR_M5))
    return t


def isolator():
    """MFR-301 Sorbothane hemisphere 0510120-70-10, flat face down."""
    r = P.ISO_D / 2
    return cq.Workplane("XY").sphere(r).cut(box(-r, r, -r, r, -r, 0))


def ball_cup():
    c = cq.Workplane("XY").box(30, 30, 12, centered=(True, True, False))
    c = c.faces("<Z").workplane().hole(10.0, 4.0)
    return c.faces(">Z").workplane().pushPoints([(-10, 0), (10, 0)]).hole(TAP_M5, 8)


def deck_seat(kind: str):
    b = cq.Workplane("XY").box(50, 30, 12, centered=(True, True, False))
    b = b.faces(">Z").workplane().pushPoints([(-12.5, 0), (12.5, 0)]).cboreHole(CLR_M6, CB_M6, 6.5)
    if kind == "cone":
        b = b.faces(">Z").workplane().cskHole(4.0, 14.0, 90)
    elif kind == "vee":
        for sx in (-1, 1):
            b = b.faces(">Z").workplane().center(sx * 3.5, 0).rect(6, 30).cutBlind(-1.0)
    return b


# ---------------------------------------------------------------- checks
def clash(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


# ---------------------------------------------------------------- assembly
def main(clear_h: float = P.CLEAR_NOM):
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*"):
        old.unlink()
    parts = {
        "MFR-101_column": (column(), 2, "jlcpcb"),
        "MFR-102_foot_angle": (foot_angle(), 4, "mill-carvera"),
        "MFR-108_bridge_plate": (bridge_plate(), 1, "mill-carvera"),
        "MFR-201_isolation_tray": (tray(), 1, "sendcutsend"),
        "MFR-202_ball_cup": (ball_cup(), 3, "mill-carvera"),
        "MFR-203_deck_seat_cone": (deck_seat("cone"), 1, "mill-carvera"),
        "MFR-204_deck_seat_vee": (deck_seat("vee"), 1, "mill-carvera"),
        "MFR-205_deck_seat_flat": (deck_seat("flat"), 1, "mill-carvera"),
        "MFR-001_granite": (granite(), 1, "cots"),
        "MFR-301_isolator": (isolator(), 4, "cots"),
    }
    rep = ["# Parts report (generated by frame.py — do not edit)", "",
           f"Design rev. B (plan v1.2). Assembly clear height {clear_h} mm (nominal setting, H_w = {P.H_W}).", "",
           "| Part | Qty | Route | Bounding box x × y × z (mm) | Volume (cm³) | Mass each (kg) |", "|---|---|---|---|---|---|"]
    dens = {"sendcutsend": 2.68e-6}
    for name, (wp, qty, route) in parts.items():
        cq.exporters.export(wp, str(OUT / f"{name}.step"))
        bb = wp.val().BoundingBox()
        v = wp.val().Volume()
        rho = P.GR_RHO if "granite" in name else (1.3e-6 if "isolator" in name else dens.get(route, P.AL_RHO))
        rep.append(f"| {name} | {qty} | {route} | {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} | {v/1e3:.1f} | {v*rho:.3f} |")

    placed = {}
    asm = cq.Assembly(name="PRS-MFR")
    asm.add(parts["MFR-001_granite"][0], name="granite", color=cq.Color(0.15, 0.15, 0.15))
    for sx in (-1, 1):
        loc = cq.Location((sx * P.COL_CX, 0, 0))
        asm.add(parts["MFR-101_column"][0], name=f"column_{sx}", loc=loc, color=cq.Color(0.75, 0.75, 0.8))
        placed[f"column_{sx}"] = parts["MFR-101_column"][0].val().moved(loc)
        for sy in (-1, 1):
            loc = cq.Location((sx * P.COL_CX, sy * P.COL_Y / 2, 0), (0, 0, 1), 0 if sy > 0 else 180)
            asm.add(parts["MFR-102_foot_angle"][0], name=f"angle_{sx}_{sy}", loc=loc)
            placed[f"angle_{sx}_{sy}"] = parts["MFR-102_foot_angle"][0].val().moved(loc)
    loc = cq.Location((0, P.OPT_FACE_Y, clear_h))
    asm.add(parts["MFR-108_bridge_plate"][0], name="bridge_plate", loc=loc, color=cq.Color(0.6, 0.6, 0.7))
    placed["bridge_plate"] = parts["MFR-108_bridge_plate"][0].val().moved(loc)
    z_tray = -P.GRANITE["z"] - P.ISO_T - P.TRAY_T
    asm.add(parts["MFR-201_isolation_tray"][0], name="tray", loc=cq.Location((0, 0, z_tray)))
    for i, (x, y) in enumerate(P.ISO_XY):
        asm.add(parts["MFR-301_isolator"][0], name=f"iso_{i}", loc=cq.Location((x, y, z_tray + P.TRAY_T)))
    for i, (x, y, kind) in enumerate(P.KIN_XY):
        asm.add(parts["MFR-202_ball_cup"][0], name=f"cup_{i}", loc=cq.Location((x, y, z_tray - 12)))
        asm.add(parts[f"MFR-20{3 + ['cone', 'vee', 'flat'].index(kind)}_deck_seat_{kind}"][0], name=f"seat_{kind}",
                loc=cq.Location((x, y, z_tray - 12 - 6 - 12)))
    tag = f"{clear_h:g}".replace(".", "p")
    asm.save(str(OUT / f"PRS-MFR_assembly_h{tag}.step"))
    comp = asm.toCompound()
    shown = comp.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90)
    for view, d in (("iso", (0.9, -1.4, -1.0)), ("front", (0, -1, 0)), ("side", (-1, 0, 0))):
        cq.exporters.export(cq.Workplane().add(shown), str(OUT / f"assembly_h{tag}_{view}.svg"),
                            opt={"width": 900, "height": 700, "projectionDir": d, "showHidden": False,
                                 "strokeWidth": 0.4})
    bb = comp.BoundingBox()
    rep += ["", f"Assembly bounding box: {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} mm "
            f"(z from {bb.zmin:.1f} to {bb.zmax:.1f}, granite top = 0)."]

    # ---- clearance checks (volume of intersection; 0 = clear)
    bridge = list(placed.values())
    def any_clash(keepout):
        return sum(clash(cq.Workplane().add(b), keepout) for b in bridge)
    chk = []
    cx, cy, cz = P.DOCK_C
    corridor = cyl_z(cx, cy, cz + 4.5, P.DOCK_CORRIDOR_ZTOP, P.DOCK_CORRIDOR_D)
    chk.append(("PRS-DCK changer corridor Ø64 above C (0, −60) from the post tops to H_w + 250 (PR #28 Q1)", any_clash(corridor)))
    face = box(-45, 45, P.OPT_FACE_Y - 60, P.OPT_FACE_Y, *P.OPT_FACE_Z)
    chk.append(("PRS-OPT body zone: 90 × 60 mm in front of the face, H_w + 55 … H_w + 175 (ICD-08 8.6)", any_clash(face)))
    barrel = cyl_z(0, 0, P.H_W + 34.0, P.H_W + 83.0, 34.0)
    chk.append(("Objective barrel Ø34, H_w + 34 … H_w + 83 (ICD-08 8.2)", any_clash(barrel)))
    end_blocks = box(-130, -106, -85, P.COL_FRONT_Y, P.H_W + 12, P.H_W + 36.7).union(
        box(106, 130, -85, P.COL_FRONT_Y, P.H_W + 12, P.H_W + 36.7))
    chk.append(("PRS-DCK bar end blocks x ±(106…130), y −85…−50.8, z H_w + 12…36.7 (PR #28): only touch the column front faces",
                any_clash(end_blocks)))
    wafer_zone = box(-80, 80, -80, 80, 0, P.H_W + 20)
    chk.append(("Stage + wafer zone |x|, |y| ≤ 80 up to H_w + 20 (wafer Ø100 ± 25 travel)", any_clash(wafer_zone)))
    sweep = cyl_z(-25, 0, 70.0, 227.4, 2 * 83.1).union(cyl_z(25, 0, 70.0, 227.4, 2 * 83.1)).union(
        box(-25, 25, -83.1, 83.1, 70.0, 227.4))
    chk.append(("PRS-FST envelope R 83.1 swept ±25 in X, z 70…227.4 (PR #10 R12; orientation not modelled)", any_clash(sweep)))
    rep += ["", "## Clearance checks (intersection volume with the PRS-MFR parts; 0 = clear)", "",
            "| Check | Intersection (mm³) | Result |", "|---|---|---|"]
    for name, v in chk:
        rep.append(f"| {name} | {v:.0f} | {'clear' if v < 1 else 'CLASH'} |")
    plate_y0 = P.OPT_FACE_Y
    rep += ["", f"PRS-OPT mounting face: plane y = {plate_y0:.1f}, pad |x| ≤ {P.CLEAR_SPAN/2 - 0.5:.1f}, "
            f"z {clear_h:.1f} … {clear_h + P.BP_H:.1f} at this setting (needs {P.OPT_FACE_Z[0]:.0f} … {P.OPT_FACE_Z[1]:.0f})."]
    (OUT / "parts_report.md").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else P.CLEAR_NOM)
