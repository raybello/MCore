#!/usr/bin/env python3
"""PRS bench test rig (PGM-BOM, MCORE-62): CadQuery model of the two rig-only parts and the rig assembly.

    pip install -r tools/requirements.txt
    python3 00-program/bom/test-rig/cad/rig.py

Outputs (next to this file): step/RIG-BAS.step, step/RIG-COL.step, step/RIG-P05.step (FRM-BAS-P05 blank),
step/PRS-RIG_assembly.step and step/rig_report.md (bounding boxes, masses, clearances).

Idea: the rig stands in for the granite and the 440 mm bridge columns (LL-21, quote pending) so the fine stage,
chuck, microscope, dock and scribe tool can be brought up before the precision station exists. Every station part
keeps its ICD-08 position *relative to the wafer surface H_w*; only the coarse stage (the 70 mm from the granite top
to the fine-stage interface plane, ICD-08 8.2) is left out. So on the rig:

    rig frame = ICD-08 station frame (origin on the optical axis, X right, Y back, Z up), z = 0 = rig base top
    fine-stage interface plane z = 0 (station 70.0)          -> everything above it moves down 70 mm
    H_w (wafer surface) = 170.0 (station 240.0)
    bridge plate underside = H_w + 32.5 = 202.5 (station nominal 272.5, PRS-MFR CLEAR_NOM)
    dock bolts on the column front faces at H_w + 18 / + 30 = 188 / 200 (ICD-08 8.7)
    column = MFR-101 cross-section 44.45 x 101.6 at x = +/-127.225 (ICD-08 8.8), 285 mm long instead of 440:
    the two lower bridge-plate rows (plate bottom + 15 / + 65 = 217.5 / 267.5) are used, the third (+115) is not.

All dimensions come from PRS-MFR's calcs/params.py and the ICDs; nothing of PRS-MFR is changed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MFR = ROOT / "stations/precision-station/units/metrology-frame/02-design"
sys.path.insert(0, str(MFR / "calcs"))
sys.path.insert(0, str(MFR / "cad"))
import params as P  # noqa: E402  PRS-MFR parameters (ICD-08 numbers)
import frame as F   # noqa: E402  PRS-MFR part generators (MFR-102 foot angle, MFR-108 bridge plate)

OUT = HERE / "step"

# ------------------------------------------------------------------ rig parameters (sources in the comments)
CXY_DROP = 70.0                       # ICD-08 8.2: fine-stage interface plane 70.0 above the granite; 0 on the rig
H_W = P.H_W - CXY_DROP                # 170.0
CLEAR = P.CLEAR_NOM - CXY_DROP        # 202.5: same H_w + 32.5 as the station nominal
IN = 25.4
# Base: 6061 plate, 11.75 x 7.75 x 0.5 in cut to size by the supplier (inside the Carvera's 300 x 200 x 130;
# 00-program/fab-routes.yaml); edges as supplied, the Carvera only drills and spot-faces it.
BAS_X, BAS_Y, BAS_T = 11.75 * IN, 7.75 * IN, 0.5 * IN       # 298.45 x 196.85 x 12.7
# Column: 1.75 x 4 in 6061 bar (MFR-101 cross-section), bought saw-cut to length; 285 fits the 300 mm X axis.
COL_L = 285.0
COL_PLATE_ROWS = [CLEAR + r for r in P.BP_ROWS if CLEAR + r + 15.0 <= COL_L]   # 217.5, 267.5
DOCK_Z = (H_W + 18.0, H_W + 30.0)     # ICD-08 8.7
TAP_M4, TAP_M6, CLR_M6, DOWEL4 = 3.3, 5.0, 6.6, 4.0
TAP_DEPTH = 12.7                      # 4 x 1/8 in tool (DR-08, PRS-MFR-R10); M6 x 12 hand-tapped
# FST interface on the base (ICD-08 8.4): 3 x M4 on R60 at 0/120/240 deg, 2 x Ø4 H7 on R60 at 60/300 deg,
# Ø16 cable recess + 12 mm channel to -Y. The station gets >= 7 mm passage from a 3 mm recess + 4 mm pad gap;
# the rig has no pads, so recess and channel are 7 mm deep.
FST_R, CABLE_D, CABLE_W, CABLE_DEPTH = 60.0, 16.0, 12.0, 7.0
FEET = [(sx * 120.0, sy * 75.0) for sx in (-1, 1) for sy in (-1, 1)]   # 4 x M6 for levelling/rubber feet
RHO_AL = 2.70e-3                      # g/mm3


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def cyl_y(x, y0, y1, z, d):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def polar(r, deg):
    import math
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def rig_base():
    """RIG-BAS. Rig frame: top face z = 0, centred on the optical axis."""
    b = box(-BAS_X / 2, BAS_X / 2, -BAS_Y / 2, BAS_Y / 2, -BAS_T, 0)
    for deg in (0, 120, 240):                                            # FST M4 (ICD-08 8.4)
        x, y = polar(FST_R, deg)
        b = b.cut(cyl_z(x, y, -TAP_DEPTH, 0, TAP_M4))
    for deg in (60, 300):                                                # FST Ø4 H7 dowels
        x, y = polar(FST_R, deg)
        b = b.cut(cyl_z(x, y, -8.0, 0, DOWEL4))
    b = b.cut(cyl_z(0, 0, -CABLE_DEPTH, 0, CABLE_D))                     # cable recess + channel to -Y
    b = b.cut(box(-CABLE_W / 2, CABLE_W / 2, -BAS_Y / 2, 0, -CABLE_DEPTH, 0))
    for sx in (-1, 1):                                                   # foot angles: as the granite inserts
        for dx in (-P.FOOT_BOLT_DX, P.FOOT_BOLT_DX):
            for sy in (-1, 1):
                b = b.cut(cyl_z(sx * P.COL_CX + dx, sy * P.FOOT_BOLT_Y, -BAS_T, 0, TAP_M6))
    for x, y in FEET:
        b = b.cut(cyl_z(x, y, -BAS_T, 0, TAP_M6))
    return b


def rig_column():
    """RIG-COL. Local frame as MFR-101: centre on (0, 0), bottom end z = 0, front face y = -COL_Y/2.
    Holes only (no lightening pockets): 2 setups on the Carvera, front face up then back face up."""
    w, d = P.COL_X, P.COL_Y
    c = box(-w / 2, w / 2, -d / 2, d / 2, 0, COL_L)
    for y0, y1 in ((-d / 2, -d / 2 + TAP_DEPTH), (d / 2 - TAP_DEPTH, d / 2)):   # foot-angle bolts, both faces
        for z in P.FOOT_COL_BOLT_Z:
            c = c.cut(cyl_y(0, y0, y1, z, TAP_M6))
    dx = P.COL_CX - P.DOCK_BOLT_X                                              # dock bolts toward the inner face
    for sx in (-1, 1):
        for z in DOCK_Z:
            c = c.cut(cyl_y(sx * dx, -d / 2, -d / 2 + TAP_DEPTH, z, TAP_M6))
    for sx in (-1, 1):                                                         # bridge-plate rows (back face)
        for z in COL_PLATE_ROWS:
            c = c.cut(cyl_y(sx * P.BP_BOLT_DX, d / 2 - TAP_DEPTH, d / 2, z, TAP_M6))
    return c


def p05_blank():
    """FRM-BAS-P05 WET pass-through cover, 100 x 60 x 3.18 HDPE (FRM-BAS bom.csv). Outline only: its tube and
    fixing holes are set by WET-EXH (ORD-017 note), so none are drawn."""
    return box(-50, 50, -30, 30, 0, 3.18)


def load_step(path: Path, names: list[str] | None = None):
    sys.path.insert(0, str(ROOT / "tools"))
    import render as R  # noqa: E402
    parts = R.read_step(path)
    return [(p.name, cq.Shape.cast(p.shape)) for p in parts if names is None or p.name in names]


def build():
    OUT.mkdir(exist_ok=True)
    base, col, p05 = rig_base(), rig_column(), p05_blank()
    for name, wp in (("RIG-BAS", base), ("RIG-COL", col), ("RIG-P05", p05)):
        cq.exporters.export(wp, str(OUT / f"{name}.step"))

    asm = cq.Assembly(name="PRS-RIG")
    asm.add(base, name="RIG-BAS", color=cq.Color(0.75, 0.77, 0.80))
    for sx in (-1, 1):
        asm.add(col, name=f"RIG-COL_{sx:+d}", loc=cq.Location((sx * P.COL_CX, 0, 0)),
                color=cq.Color(0.70, 0.72, 0.76))
    # Real station parts, from their units' STEP files (unchanged), moved to the rig heights.
    mfr = MFR / "cad/step/PRS-MFR_assembly_h272p5.step"
    for name, shp in load_step(mfr, ["angle_-1_-1", "angle_-1_1", "angle_1_-1", "angle_1_1"]):
        asm.add(shp, name=f"MFR-102_{name}", color=cq.Color(0.70, 0.72, 0.76))
    for name, shp in load_step(mfr, ["bridge_plate"]):
        asm.add(shp.moved(cq.Location((0, 0, -CXY_DROP))), name="MFR-108_bridge_plate",
                color=cq.Color(0.70, 0.72, 0.76))
    prs = ROOT / "stations/precision-station/units"
    others = [  # (unit STEP, station z offset of its frame (00-program/layout/placements.yaml), skip patterns)
        (prs / "fine-stage/02-design/cad/PRS-FST_mcore-parts_assembly.step", 188.86, ()),
        (prs / "vacuum-chuck/02-design/cad/PRS-CHK_assembly.step", 227.4, ("FST-",)),
        (prs / "microscope/02-design/cad/prs_opt_assembly.step", P.H_W, ("wafer",)),
        (prs / "tool-dock/02-design/cad/PRS-DCK_assembly.step", P.H_W, ("ref_",)),
        (prs / "tool-scribe/02-design/cad/PRS-T1S_assembly.step", P.H_W, ()),
    ]
    for path, z0, skip in others:
        for name, shp in load_step(path):
            if any(name.startswith(s) for s in skip):
                continue
            asm.add(shp.moved(cq.Location((0, 0, z0 - CXY_DROP))), name=f"{path.stem.split('_')[0]}/{name}")
    asm.save(str(OUT / "PRS-RIG_assembly.step"))
    report(base, col, p05, clashes(asm))


def clashes(asm):
    """Intersection volume of each rig-only part (base, columns) with every station part on the rig."""
    leaves = [(c.name, c.obj.val().moved(c.loc) if hasattr(c.obj, "val") else c.obj.moved(c.loc))
              for c in asm.children]
    rig = [(n, s) for n, s in leaves if n.startswith("RIG-")]
    out = []
    for rn, rs in rig:
        worst = 0.0
        for n, s in leaves:
            if n.startswith("RIG-") or n.startswith("MFR-102"):   # foot angles sit on the base by design (contact)
                continue
            a, b = rs.BoundingBox(), s.BoundingBox()
            if a.xmin < b.xmax and b.xmin < a.xmax and a.ymin < b.ymax and b.ymin < a.ymax and a.zmin < b.zmax and b.zmin < a.zmax:
                worst = max(worst, rs.intersect(s).Volume())
        out.append((rn, worst))
    return out


def report(base, col, p05, clash=()):
    lines = ["# PRS bench test rig: parts report (generated by rig.py)\n",
             f"Rig frame = ICD-08 station frame with the coarse stage left out: H_w = {H_W:.1f} mm, "
             f"bridge plate underside {CLEAR:.1f} mm, dock bolts z {DOCK_Z[0]:.0f} / {DOCK_Z[1]:.0f}, "
             f"bridge-plate rows used z {', '.join(f'{z:.1f}' for z in COL_PLATE_ROWS)}.\n",
             "| Part | Qty | Bounding box x × y × z [mm] | Volume [cm³] | Mass [kg] (6061 2.70 g/cm³; HDPE 0.95) |",
             "|---|---|---|---|---|"]
    for name, wp, qty, rho in (("RIG-BAS", base, 1, RHO_AL), ("RIG-COL", col, 2, RHO_AL),
                                ("RIG-P05 (FRM-BAS-P05 blank)", p05, 1, 0.95e-3)):
        s = wp.val()
        bb = s.BoundingBox()
        lines.append(f"| {name} | {qty} | {bb.xlen:.2f} × {bb.ylen:.2f} × {bb.zlen:.2f} | {s.Volume() / 1e3:.1f} | "
                     f"{s.Volume() * rho / 1e3:.2f} |")
    fit = sorted([BAS_X, BAS_Y, BAS_T]), sorted([P.COL_X, P.COL_Y, COL_L])
    lines += ["", "Carvera envelope 300 × 200 × 130 (fab-routes.yaml), sorted sizes: "
              f"RIG-BAS {[round(v, 2) for v in fit[0]]}, RIG-COL {[round(v, 2) for v in fit[1]]} -> both fit.",
              f"Column outer face x = ±{P.COL_CX + P.COL_X / 2:.2f}; base half-width {BAS_X / 2:.2f} "
              f"(column overhangs the base edge by {P.COL_CX + P.COL_X / 2 - BAS_X / 2:.2f} mm).",
              f"Foot-angle legs reach y = ±{P.COL_Y / 2 + P.ANG_LEG:.1f}; base half-depth {BAS_Y / 2:.2f} "
              f"(legs overhang by {P.COL_Y / 2 + P.ANG_LEG - BAS_Y / 2:.2f} mm; bolts at y ±{P.FOOT_BOLT_Y:.2f} are on the base).",
              f"Top bridge-plate row z {COL_PLATE_ROWS[-1]:.1f} = {COL_L - COL_PLATE_ROWS[-1]:.1f} mm below the column top.",
              f"Fine stage X half-width 77.43 (ICD-08 8.4) vs column inner face {P.CLEAR_SPAN / 2:.1f}: "
              f"{P.CLEAR_SPAN / 2 - 77.43:.2f} mm clear (no coarse travel on the rig)."]
    lines += ["", "Interference of the rig-only parts with the station parts on the rig (OpenCascade common volume, "
              "foot angles excluded: they bolt to the base and column faces):", ""]
    lines += [f"* {n}: {v:.1f} mm³ -> {'clear' if v < 1 else 'CLASH'}" for n, v in clash]
    (OUT / "rig_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    build()
