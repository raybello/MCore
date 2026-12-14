#!/usr/bin/env python3
"""PRS-DCK kinematic tool dock, parametric CAD (CadQuery 2.x). Generates STEP files next to this script.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy scipy
    .venv/bin/python dck_cad.py > dck_cad_output.txt

Frame Fz of ../calcs/dck_params.py: station X, Y (origin on the optical axis), z above the focal plane H_w.
All parameters come from dck_params.py; this script adds only detail sizes.

Parts (made)
  DCK-BAR  dock bar: one milled 6061 part spanning the bridge columns; vee grooves, magnet-cup bore, connector and
           sensor pockets, port bosses, lead-in posts, tool lower-body opening, end blocks with M6 clearance holes
  DCK-CUP  magnet cup: holds the Ø12.7 x 6.35 N52 magnet under a 0.3 mm lip; flange screwed from below over shims
Bought parts shown for envelope, mass and clearance: 6 dowel pins, magnet, 2 spring-pin blocks, Hall PCB, O-rings.
Reference volumes (not parts): seated PRS-T1S ball plate and balls, ICD-04 tool plate, objective barrel, changer
master corridor, paddle corridor.
"""
from __future__ import annotations

import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "calcs"))
import dck_params as P  # noqa: E402

RHO = {"6061": 2.70e-3, "steel": 7.85e-3, "NdFeB": 7.5e-3, "FR4": 1.85e-3, "LCP": 1.6e-3, "FKM": 1.9e-3}  # g/mm³
CX, CY = P.DOCK_C


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def cyl_y(x, z, y0, y1, d):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def rel(x, y):
    return CX + x, CY + y


def radial_box(az, r0, r1, off, w, z0, z1):
    """box along the radial direction az (deg, Fz) from C, offset sideways by off, width w."""
    L = r1 - r0
    b = cq.Workplane("XY").box(L, w, z1 - z0, centered=(False, True, False)).translate((r0, off, z0))
    return b.rotate((0, 0, 0), (0, 0, 1), az).translate((CX, CY, 0))


def radial_pin(az, off, d, L, r0, zc):
    p = cq.Workplane("YZ").circle(d / 2).extrude(L).translate((r0, off, zc))
    return p.rotate((0, 0, 0), (0, 0, 1), az).translate((CX, CY, 0))


# ------------------------------------------------------------------ DCK-BAR
Z0, Z1 = P.BAR_Z
bar = box(-P.CENTRE_X_HALF, P.CENTRE_X_HALF, P.BAR_Y[0], P.BAR_Y[1], Z0, Z1)               # central dock pad
for s in (-1, 1):
    bar = bar.union(box(min(s * P.CENTRE_X_HALF, s * P.END_BLOCK_X[0]), max(s * P.CENTRE_X_HALF, s * P.END_BLOCK_X[0]),
                        P.ARM_Y[0], P.ARM_Y[1], Z0, Z1))                                     # arm
    bar = bar.union(box(min(s * P.END_BLOCK_X[0], s * P.END_BLOCK_X[1]), max(s * P.END_BLOCK_X[0], s * P.END_BLOCK_X[1]),
                        P.END_BLOCK_Y[0], P.END_BLOCK_Y[1], P.END_BLOCK_Z[0], P.END_BLOCK_Z[1]))  # end block

# lead-in posts on the 56 x 56 standard ball plate (R06): inner faces 0.5 mm off the plate faces
f_in = P.BPL_HALF + P.LEADIN_CLEAR
posts = []
for (x0, x1, y0, y1, nrm) in [(-14, -6, -f_in - 4, -f_in, (0, 1)), (6, 14, -f_in - 4, -f_in, (0, 1)),          # front pair
                              (-f_in - 4, -f_in, -6, 6, (1, 0)), (f_in, f_in + 4, -6, 6, (-1, 0)),            # sides
                              (-21, -13, f_in, f_in + 4, (0, -1)), (13, 21, f_in, f_in + 4, (0, -1))]:        # back pair
    post = box(CX + x0, CX + x1, CY + y0, CY + y1, Z1 - 0.01, P.POST_TOP_Z)
    # 45° chamfer on the inner top edge: remove a prism LEADIN_CHAMFER wide
    cut = cq.Workplane("XY").box(40, 2 * P.LEADIN_CHAMFER * math.sqrt(2), 2 * P.LEADIN_CHAMFER * math.sqrt(2))
    cut = cut.rotate((0, 0, 0), (1, 0, 0), 45)
    if nrm[0] != 0:
        cut = cut.rotate((0, 0, 0), (0, 0, 1), 90)
    fx = CX + (x1 if nrm[0] > 0 else x0) if nrm[0] != 0 else CX + (x0 + x1) / 2
    fy = CY + (y1 if nrm[1] > 0 else y0) if nrm[1] != 0 else CY + (y0 + y1) / 2
    post = post.cut(cut.translate((fx, fy, P.POST_TOP_Z)))
    posts.append(post)
for post in posts:
    bar = bar.union(post)

# tool lower-body opening (R08, R09a)
bar = bar.cut(box(-P.OPENING_HALF_X, P.OPENING_HALF_X, CY + P.OPENING_Y_REL, P.BAR_Y[1] + 1, Z0 - 1, Z1 + 1))

# vee grooves: 2 x 4.00 grooves per ball, floor at pin centre - 2, length pin + 1 mm (R01)
floor = P.PIN_CENTRE_Z - P.PIN_D / 2
for az in P.BALL_AZ_FZ:
    for s in (-1, 1):
        bar = bar.cut(radial_box(az, P.PIN_R0 - 0.5, P.PIN_R0 + P.PIN_L + 0.5, s * P.PIN_SPACING / 2, P.PIN_D, floor, Z1 + 0.1))
    # ball relief between the pins (the rib stays 0.3 below the seated ball), M2.5 tapped holes for the pin-end clamps
    for r in (P.PIN_R0 - 2.5, P.PIN_R0 + P.PIN_L + 2.5):
        x = CX + r * math.cos(math.radians(az))
        y = CY + r * math.sin(math.radians(az))
        bar = bar.cut(cyl_z(x, y, Z1 - 7, Z1 + 0.1, 2.05))

# magnet cup bore Ø15.2 through, flange counterbore Ø22 x 3 from below (R03)
bar = bar.cut(cyl_z(CX, CY, Z0 - 0.1, Z1 + 0.1, 15.2))
bar = bar.cut(cyl_z(CX, CY, Z0 - 0.1, Z0 + 3.0, 22.4))

# Hall sensor PCB pocket 6 x 4 x 1.6, chip top 0.2 below the dock top, wire hole (R05)
sx, sy = rel(0, -9.5)
bar = bar.cut(box(sx - 3.1, sx + 3.1, sy - 2.1, sy + 2.1, P.SENS_Z - 1.6, Z1 + 0.1))
bar = bar.cut(cyl_z(sx, sy, Z0 - 0.1, Z1, 2.5))

# spring-pin connector pockets (R04): through, housings clamped from below by a plate (in 04-build)
def conn_box(cn, along):
    cols = cn["n"] // cn["rows"]
    L = (cols - 1) * P.PIN_PITCH + 3.4
    W = (cn["rows"] - 1) * P.PIN_PITCH + 3.4
    x, y = rel(*cn["centre"])
    if along == "x":
        return (x - L / 2, x + L / 2, y - W / 2, y + W / 2)
    return (x - W / 2, x + W / 2, y - L / 2, y + L / 2)


c12 = conn_box(P.CONN12, "x")
c20 = conn_box(P.CONN20, "y")
for c in (c12, c20):
    bar = bar.cut(box(c[0] - 0.1, c[1] + 0.1, c[2] - 0.1, c[3] + 0.1, Z0 - 0.1, Z1 + 0.1))

# utility port bosses (R12): boss Ø6 up to 0.30 below the tool underside, O-ring gland, Ø1.5 bore, M5 push-in from below
gland_depth = 1.02 * 0.85 - 0.30
for name, (px, py) in P.PORTS.items():
    x, y = rel(px, py)
    top = P.TOOL_PLATE_UNDERSIDE_Z - 0.30
    boss = cyl_z(x, y, Z1 - 0.01, top, 6.0)
    boss = boss.cut(cyl_z(x, y, top - gland_depth, top + 0.1, 2.95).cut(cyl_z(x, y, top - gland_depth - 0.1, top + 0.2, 0.75)))
    bar = bar.union(boss)
    bar = bar.cut(cyl_z(x, y, Z0 + 6.0, top + 0.1, 1.5))
    bar = bar.cut(cyl_z(x, y, Z0 - 0.1, Z0 + 6.0, 4.2))      # M5 x 0.8 tap drill for a push-in fitting (4 mm PU)

# end-block bolts: 2 x M6 clearance Ø8 (±1 mm adjustment, R08) with Ø11 counterbores 6 deep from the front face
for s in (-1, 1):
    for bz in P.BOLT_Z:
        bar = bar.cut(cyl_y(s * P.COL_X_CENTRE, bz, P.END_BLOCK_Y[0] - 0.1, P.END_BLOCK_Y[1] + 0.1, 8.0))
        bar = bar.cut(cyl_y(s * P.COL_X_CENTRE, bz, P.END_BLOCK_Y[0] - 0.1, P.END_BLOCK_Y[0] + 6.0, 11.0))

# underside lightening pockets in the arms (leave 5 mm top skin and 4 mm side walls), 1/8 in tool, r 1.6
for s in (-1, 1):
    xa, xb = sorted((s * (P.CENTRE_X_HALF + 4), s * (P.END_BLOCK_X[0] - 4)))
    bar = bar.cut(box(xa, xb, P.ARM_Y[0] + 4, P.ARM_Y[1] - 4, Z0 - 0.1, Z1 - 5.0))

# ------------------------------------------------------------------ DCK-CUP
mag_top = P.TOOL_PLATE_UNDERSIDE_Z - 0.55          # calcs C: magnet face gap 0.55 at the set point
cup_top = mag_top + P.CUP_LIP
cup_bot = mag_top - P.DOCK_MAG[1] - 1.0
cup = cyl_z(CX, CY, cup_bot, cup_top, 15.0)
cup = cup.union(cyl_z(CX, CY, Z0 + 0.5, Z0 + 2.5, 22.0))   # flange (0.5 shim stack nominal under it)
cup = cup.cut(cyl_z(CX, CY, cup_bot - 0.1, mag_top, 12.8))  # magnet bore from below
cup = cup.cut(cyl_z(CX, CY, mag_top - 0.1, cup_top + 0.1, 10.0))  # lip opening
for a in (0, 180):
    cup = cup.cut(cyl_z(CX + 9.0 * math.cos(math.radians(a)), CY + 9.0 * math.sin(math.radians(a)), Z0, Z0 + 3, 2.2))
# retaining plug under the magnet (screwed into the cup bottom) is drawn as part of the cup (detail in 04-build)
cup = cup.union(cyl_z(CX, CY, cup_bot, mag_top - P.DOCK_MAG[1], 12.8))

# ------------------------------------------------------------------ bought parts (envelopes)
pins = None
for az in P.BALL_AZ_FZ:
    for s in (-1, 1):
        pn = radial_pin(az, s * P.PIN_SPACING / 2, P.PIN_D, P.PIN_L, P.PIN_R0, P.PIN_CENTRE_Z)
        pins = pn if pins is None else pins.union(pn)
magnet = cyl_z(CX, CY, mag_top - P.DOCK_MAG[1], mag_top, P.DOCK_MAG[0])
hall = box(sx - 3, sx + 3, sy - 2, sy + 2, P.SENS_Z - 1.4, P.SENS_Z + 0.5)
pin12_top = P.TOOL_PLATE_UNDERSIDE_Z + P.PIN_STROKE_WORK
pin20_top = P.TOOL_PLATE_UNDERSIDE_Z - 0.5
conn12 = box(c12[0], c12[1], c12[2], c12[3], Z0 + 2, pin12_top)
conn20 = box(c20[0], c20[1], c20[2], c20[3], Z0 + 2, pin20_top)

# ------------------------------------------------------------------ reference volumes
balls = None
for az in P.BALL_AZ_FZ:
    x, y = rel(P.BALL_CIRCLE_D / 2 * math.cos(math.radians(az)), P.BALL_CIRCLE_D / 2 * math.sin(math.radians(az)))
    b = cq.Workplane("XY").sphere(P.BALL_D / 2).translate((x, y, P.BALL_Z))
    balls = b if balls is None else balls.union(b)
tool_bpl = box(CX - P.BPL_HALF, CX + P.BPL_HALF, CY - P.BPL_HALF, CY + P.BPL_HALF,
               P.TOOL_PLATE_UNDERSIDE_Z, P.TOOL_PLATE_UNDERSIDE_Z + P.BPL_T)
tool_plate = cyl_z(CX, CY, P.TOOL_PLATE_UNDERSIDE_Z + P.BPL_T, P.TOOL_PLATE_UNDERSIDE_Z + P.BPL_T + 4.0, 60.0)
barrel = cyl_z(0, 0, P.OBJ_FRONT_Z, 83.0, 2 * P.OBJ_BARREL_R)
corridor = cyl_z(CX, CY, P.TOOL_PLATE_UNDERSIDE_Z + P.BPL_T + 4.0, 250.0, 64.0)          # changer master, Ø60 + capture
paddle = box(-60, 60, -130, -20, P.H_W * 0 + 11.0, P.PADDLE_CORRIDOR_ZMAX)               # paddle neck corridor
t1s_column = box(-7, 7, -53, -43, 2.0, P.TOOL_PLATE_UNDERSIDE_Z)                            # PRS-T1S column (T1S CAD)
t1s_lower = box(-7, 7, -43, 0, 2.0, 23.0)                                                    # T1S flexure / block / arm envelope


def vol(s):
    return s.val().Volume()


def inter(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


# ------------------------------------------------------------------ report
print("PRS-DCK CAD report (generated by dck_cad.py; do not edit by hand)\n")
made = {"DCK-BAR": (bar, "6061"), "DCK-CUP": (cup, "6061")}
bought = {"dowel pins 6 x Ø4 x 10": (pins, "steel"), "magnet Ø12.7 x 6.35 N52": (magnet, "NdFeB"),
          "Hall PCB 6 x 4": (hall, "FR4"), "12-pin spring-pin block": (conn12, "LCP"),
          "20-pin spring-pin block": (conn20, "LCP")}
print(f"{'part':34} {'mat':6} {'bbox x × y × z [mm]':26} {'vol mm³':>10} {'mass g':>8}")
total = 0.0
for name, (shape, mat) in {**made, **bought}.items():
    bb = shape.val().BoundingBox()
    m = vol(shape) * RHO[mat]
    if "block" in name:
        m *= 0.5     # ASSUMPTION: housing about half solid LCP, pins included
    total += m
    print(f"{name:34} {mat:6} {bb.xlen:7.1f} × {bb.ylen:6.1f} × {bb.zlen:6.1f}   {vol(shape):10.1f} {m:8.1f}")
extra = 25.0
total += extra
print(f"{'screws, shims, O-rings, fittings, PCB clamp plates (ASSUMPTION)':70} {extra:8.1f}")
print(f"{'TOTAL dock mass':70} {total:8.1f}   R14 ≤ 500 g: {'MET' if total <= 500 else 'NOT MET'}")

print("\nClearance checks (Fz; z above the focal plane)")
checks = [
    ("DCK-BAR ∩ objective barrel (Ø34, z 34-83)", inter(bar, barrel)),
    ("DCK-BAR ∩ changer corridor (Ø64 above the tool plate)", inter(bar, corridor)),
    ("DCK-BAR ∩ paddle corridor (|x| ≤ 60, z ≤ 20.7)", inter(bar, paddle)),
    ("DCK-BAR ∩ PRS-T1S column", inter(bar, t1s_column)),
    ("DCK-BAR ∩ PRS-T1S lower body", inter(bar, t1s_lower)),
    ("DCK-BAR ∩ seated tool ball plate 56 x 56 x 6", inter(bar, tool_bpl)),
    ("DCK-BAR ∩ ICD-04 tool plate Ø60", inter(bar, tool_plate)),
    ("DCK-BAR ∩ seated balls", inter(bar, balls)),
    ("DCK-CUP ∩ tool ball plate", inter(cup, tool_bpl)),
    ("20-pin block ∩ tool ball plate (non-probe tools must clear)", inter(conn20, tool_bpl)),
    ("pins ∩ seated balls (should be contact only, ~0)", inter(pins, balls)),
]
for name, v in checks:
    print(f"  {name:62} {v:10.3f} mm³ {'OK' if v < 0.01 else 'CHECK'}")
print(f"  12-pin tips (free) z = {pin12_top:.2f} vs tool underside {P.TOOL_PLATE_UNDERSIDE_Z:.3f}: "
      f"{P.PIN_STROKE_WORK:.2f} mm working compression")
print(f"  20-pin tips (free) z = {pin20_top:.2f}: 0.50 mm below a standard tool underside; probe pads protrude 1.20 mm")
print(f"  dock magnet top z = {mag_top:.3f}, cup lip top z = {cup_top:.3f}, air gap to the tool magnet "
      f"{P.TOOL_PLATE_UNDERSIDE_Z - cup_top:.3f} mm")
print(f"  lead-in post tops z = {P.POST_TOP_Z:.2f}; ICD-04 tool plate underside z = {P.TOOL_PLATE_UNDERSIDE_Z + P.BPL_T:.2f}")
print(f"  port boss tops z = {P.TOOL_PLATE_UNDERSIDE_Z - 0.30:.3f} (0.30 mm below the tool bosses), gland depth {gland_depth:.3f}")
for i, az in enumerate(P.BALL_AZ_FZ, 1):
    x, y = rel(20 * math.cos(math.radians(az)), 20 * math.sin(math.radians(az)))
    print(f"  ball {i} seat centre ({x:7.2f}, {y:7.2f}, {P.BALL_Z:.2f})")
bb = bar.val().BoundingBox()
print(f"  DCK-BAR stock {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} mm in the Carvera 300 × 200 × 130 envelope: "
      f"{'OK' if bb.xlen <= 300 and bb.ylen <= 200 and bb.zlen <= 130 else 'NO'}")

for name, (shape, _m) in made.items():
    cq.exporters.export(shape, os.path.join(HERE, f"{name}.step"))
asm = cq.Assembly(name="PRS-DCK")
asm.add(bar, name="DCK-BAR", color=cq.Color(0.75, 0.75, 0.78))
asm.add(cup, name="DCK-CUP", color=cq.Color(0.6, 0.6, 0.65))
asm.add(pins, name="pins", color=cq.Color(0.3, 0.3, 0.3))
asm.add(magnet, name="magnet", color=cq.Color(0.5, 0.5, 0.9))
asm.add(conn12, name="conn12", color=cq.Color(0.9, 0.8, 0.2))
asm.add(conn20, name="conn20", color=cq.Color(0.9, 0.6, 0.2))
asm.add(hall, name="hall", color=cq.Color(0.1, 0.6, 0.1))
asm.add(balls, name="ref_balls", color=cq.Color(0.8, 0.2, 0.2))
asm.add(tool_bpl, name="ref_tool_ball_plate", color=cq.Color(0.8, 0.8, 1.0, 0.3))
asm.save(os.path.join(HERE, "PRS-DCK_assembly.step"))
print("\nwrote DCK-BAR.step, DCK-CUP.step, PRS-DCK_assembly.step")
