#!/usr/bin/env python3
"""PRS-T1S scribe tool, rev B for the side slide-in dock (build stage; supersedes 02-design/cad/t1s_cad.py geometry).

    /Users/raybello/.venvs/mcore-cad/bin/python t1s_cad_rev_b.py > t1s_cad_rev_b_output.txt

Owner decision 2026-12-14 (PR #65 option 2, side slide-in dock, objective fixed). Rev B = 02-design/cad/t1s_cad.py
with these changes only (everything else, incl. the moving block, cartridge, stylus, magnet and sensor, unchanged):
  1. column moved behind the dock pad: y -38...-30 (was -53...-43); its +Y face is the fixed blade clamp edge
     (dock pad back edge at y -41, DCK-BAR rev B: 3.0 mm seated)
  2. blades 0.05 x 6 mm 301 full hard, free length 15 mm (was 0.10 x 28): k 85.8 N/m (was 105.5), see
     t1s_rev_b_calcs.py; fixed clamp seat 5 mm (was 6)
  3. upper stop arm 2.5 mm thick, top z 27.0 (was 3.0, top 27.5): 2.5 mm under the objective at the 4.5 mm slide lift
  4. pad PCB T1S-PAD at rel (-18, -3) over the dock's 12-pin connector (MCORE-115), 18 x 8 mm
  5. ICD-04 tool plate at C removed (ICD-02 2.10: ATC-TP at Fz (0, -120)); new adapter T1S-ADB from the ball plate
     front face to the ATC-TP (hub Ø20 under the plate, strap 10 x 3.7 at z 41.5...45.2)
  6. preload target: N52 Ø12 x 2 (dck_params TOOL_MAG), same pocket

Frame: tool frame Tt of ../calcs/t1s_params.py (origin = stylus tip on the focal plane, +Z up, +Y from the
dock toward the optical axis). All parameters come from t1s_params.py; this script adds only detail sizes.

Parts (made)
  T1S-BPL  ball plate: 3 x Ø6 balls on Ø40 (ICD-02), steel preload target, pad PCB pocket, ICD-04 plate bolts
  T1S-FRM  fixed frame: C-profile (column + upper stop arm + lower stop arm), fixed blade clamp seats
  T1S-MOV  moving block: L-profile, moving blade clamp seats, magnet pocket, cartridge vees + preload magnet
  T1S-CLP  blade clamp bars (4)
  T1S-CRT  stylus cartridge: seat plate + arm + stylus boss, 3 x Ø2 balls, steel target (swap unit)
  T1S-SBK  sensor bracket (holds T1S-SNS beside the magnet)
  T1S-CAP  tip guard cap (printed, fitted in the rack; hazard S-01)
Bought / PCB parts shown for envelope and mass: blades, stylus, magnet, PCBs, ICD-04 tool plate (ARM-ATC).
"""
from __future__ import annotations

import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "02-design", "calcs"))
import t1s_params as P  # noqa: E402

# ---- rev B overrides (see the docstring); t1s_rev_b_calcs.py uses the same numbers
P.BLADE_T = 0.05
P.BLADE_L = 15.0
P.BLADE_Y0 = -30.0          # fixed clamp edge = column +Y face
SEAT_FIX = 5.0              # fixed clamp seat length
STOP_ARM_T = 2.5            # upper stop arm thickness (top z = 23 + 1.5 + 2.5 = 27.0)
PAD_REL = (-18.0, -3.0)     # pad PCB centre relative to C (MCORE-115, dck_params CONN12 centre)
PAD_W, PAD_H = 18.0, 8.0
ATC_TP = (0.0, -120.0, 49.5)   # ICD-02 2.10: ATC-TP centre and top in Tt (= Fz docked)

RHO = {"6061": 2.70e-3, "301SS": 7.9e-3, "steel": 7.85e-3, "NdFeB": 7.5e-3, "FR4": 1.85e-3, "PETG": 1.27e-3}  # g/mm³


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def cyl_x(x0, x1, y, z, d):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))


def sphere(x, y, z, d):
    return cq.Workplane("XY").sphere(d / 2).translate((x, y, z))


# ------------------------------------------------------------------ derived geometry
cy = P.DOCK_CENTRE_Y
rb = P.BALL_CIRCLE_D / 2
balls = [(rb * math.cos(math.radians(a)), cy + rb * math.sin(math.radians(a)), P.DOCK_BALL_Z) for a in P.BALL_AZ]
PIN_TOP = P.DOCK_BALL_Z - 3.54 + 2.0           # ICD-02 2.1: ball centre 3.54 above Ø4 pin centres
BPL_Z0 = PIN_TOP + 1.0                          # 1 mm clearance over the dock pins
BPL_Z1 = BPL_Z0 + 6.0
COL_X = (-7.0, 7.0)
COL_Y = (P.BLADE_Y0 - 8.0, P.BLADE_Y0)          # column y -38...-30 behind the dock pad (back edge -41)
MY0, MY1 = P.MOV_Y
UPRIGHT_Y1 = MY0 + 4.0                          # upright part of the L-shaped moving block
LEDGE_FRONT = -6.0

# ------------------------------------------------------------------ T1S-BPL ball plate
bpl = box(-28, 28, cy - 28, cy + 28, BPL_Z0, BPL_Z1)
for (x, y, z) in balls:
    bpl = bpl.cut(cyl_z(x, y, BPL_Z0 - 0.01, z + P.BALL_D / 2 + 0.2, 5.98))      # press fit, reamed
bpl = bpl.cut(cyl_z(0, cy, BPL_Z0 - 0.01, BPL_Z0 + 2.0, 12.2))                  # steel target Ø12 x 2
PX, PY = PAD_REL[0], cy + PAD_REL[1]
bpl = bpl.cut(box(PX - PAD_W / 2, PX + PAD_W / 2, PY - PAD_H / 2, PY + PAD_H / 2, BPL_Z0 - 0.01, BPL_Z0 + 1.6))  # pad PCB (MCORE-115)
for sx in (-4.5, 4.5):                                                           # 2 x M3 to the frame column
    bpl = bpl.cut(cyl_z(sx, sum(COL_Y) / 2, BPL_Z0 - 0.01, BPL_Z1 + 0.01, 3.2))
bpl = bpl.cut(cyl_z(PX + 4, PY, BPL_Z0 + 1.5, BPL_Z1 + 0.01, 4.0))             # wire hole pad PCB -> top
pocket = box(-19, 19, cy - 13, cy + 19, BPL_Z1 - 3.5, BPL_Z1 + 0.01)              # lightening pocket
pocket = pocket.cut(box(-30, PX + PAD_W / 2 + 2, PY - PAD_H / 2 - 2, PY + PAD_H / 2 + 2, BPL_Z1 - 3.6, BPL_Z1 + 0.1))  # web over the pad
pocket = pocket.cut(box(-12, 12, COL_Y[0] - 2, cy + 30, BPL_Z1 - 3.6, BPL_Z1 + 0.1))  # column bolts
bpl = bpl.cut(pocket)  # 1/8 in tool: corner radius 1.6 mm in CAM (DR-08)

# ------------------------------------------------------------------ T1S-FRM fixed frame (C profile, milled from the side)
frm = box(COL_X[0], COL_X[1], COL_Y[0], COL_Y[1], 2.0, BPL_Z0)                   # column
frm = frm.union(box(-6, 6, COL_Y[0], -9.0, P.MOV_Z[1] + P.STOP_UP, P.MOV_Z[1] + P.STOP_UP + STOP_ARM_T))  # upper stop arm
frm = frm.union(box(-6, 6, COL_Y[0], MY0 + 2.0, 2.0, P.MOV_Z[0] - P.STOP_DOWN))   # lower stop arm (z >= 2)
for zb in P.BLADE_Z:                                                             # fixed blade seats (step + clamp)
    frm = frm.cut(box(-P.BLADE_B / 2 - 0.1, P.BLADE_B / 2 + 0.1, COL_Y[1] - SEAT_FIX, COL_Y[1] + 0.01, zb - 0.05, zb + 3.0))
    for sx in (-1, 1):
        frm = frm.cut(cyl_z(sx * 4.6, COL_Y[1] - SEAT_FIX / 2, zb - 5.0, zb + 3.0, 1.6))   # M2 tap drill
frm = frm.cut(cyl_z(0, -11.5, P.MOV_Z[1] + P.STOP_UP - 0.01, P.MOV_Z[1] + P.STOP_UP + STOP_ARM_T + 0.01, 1.6))  # M2 stop screw
for sx in (-4.5, 4.5):
    frm = frm.cut(cyl_z(sx, sum(COL_Y) / 2, BPL_Z0 - 10.0, BPL_Z0 + 0.01, 2.5))  # M3 tap to the ball plate
frm = frm.cut(cyl_x(COL_X[1] - 6.0, COL_X[1] + 0.01, COL_Y[0] + 4.0, 15.0, 1.6))  # M2 for the sensor bracket

# ------------------------------------------------------------------ blades (COTS shim, shown at rest)
blades = None
for zb in P.BLADE_Z:
    b = box(-P.BLADE_B / 2, P.BLADE_B / 2, COL_Y[1] - SEAT_FIX, MY0 + 3.0, zb, zb + P.BLADE_T)
    blades = b if blades is None else blades.union(b)

# ------------------------------------------------------------------ T1S-MOV moving block (L profile)
mov = box(P.MOV_X[0], P.MOV_X[1], MY0, UPRIGHT_Y1, P.MOV_Z[0], P.MOV_Z[1])
mov = mov.union(box(P.MOV_X[0], P.MOV_X[1], MY0, LEDGE_FRONT, P.MOV_Z[0], P.LEDGE_Z))
for zb in P.BLADE_Z:
    mov = mov.cut(box(-P.BLADE_B / 2 - 0.1, P.BLADE_B / 2 + 0.1, MY0 - 0.01, MY0 + 3.0, zb - 0.05, zb + 2.0))
    mov = mov.cut(cyl_z(0, MY0 + 1.5, zb - 2.5, zb + 2.0, 1.6))                  # M2
mag_x, mag_y, mag_z = P.MAG_CENTRE
mov = mov.cut(cyl_x(P.MOV_X[1] - P.MAG_L, P.MOV_X[1] + 0.01, mag_y, mag_z, P.MAG_D + 0.05))  # magnet pocket
mov = mov.cut(cyl_z(0, P.CART_MAG_Y, P.LEDGE_Z - 2.0, P.LEDGE_Z + 0.01, 3.05))  # cartridge preload magnet Ø3 x 2
cart_balls = [(-2.0, P.CART_PIVOT_Y), (2.0, P.CART_PIVOT_Y), (0.0, -7.0)]
for (bx, by) in cart_balls:                                                      # 90° vees as 1.2 mm wide slots
    ang = math.degrees(math.atan2(by - (-11.0), bx))
    v = box(-0.6, 0.6, -1.5, 1.5, P.LEDGE_Z - 0.7, P.LEDGE_Z + 0.01).rotate((0, 0, 0), (0, 0, 1), ang - 90)
    mov = mov.cut(v.translate((bx, by, 0)))
mov = mov.cut(cyl_z(0, MY0 + 2.0, P.MOV_Z[1] - 3.0, P.MOV_Z[1] + 0.01, 1.6))   # stop pad screw

# ------------------------------------------------------------------ T1S-CLP clamp bars (2 fixed + 2 moving), 1.5 mm thick
clp_fix = clp_mov = None
for zb in P.BLADE_Z:
    c = box(-P.BLADE_B / 2, P.BLADE_B / 2, COL_Y[1] - SEAT_FIX, COL_Y[1], zb + P.BLADE_T, zb + P.BLADE_T + 1.5)
    clp_fix = c if clp_fix is None else clp_fix.union(c)
    c = box(-P.BLADE_B / 2, P.BLADE_B / 2, MY0, MY0 + 3.0, zb + P.BLADE_T, zb + P.BLADE_T + 1.5)
    clp_mov = c if clp_mov is None else clp_mov.union(c)
clp = clp_fix.union(clp_mov)

# ------------------------------------------------------------------ T1S-CRT cartridge
z0c, z1c = P.LEDGE_Z, P.LEDGE_Z + P.CART_ARM_H
crt = box(-3, 3, -14.5, LEDGE_FRONT, z0c, z1c)
crt = crt.union(box(-P.CART_ARM_W / 2, P.CART_ARM_W / 2, LEDGE_FRONT - 0.5, 0.0, z0c, z1c))
crt = crt.union(cyl_z(0, 0, z0c, z1c, P.CART_BOSS_D))
crt = crt.cut(cyl_z(0, 0, z0c - 0.01, z1c + 0.01, P.STYLUS_SHANK_D + 0.02))   # stylus bore (bonded, factory fit)
crt = crt.cut(cyl_z(0, P.CART_MAG_Y, z0c - 0.01, z0c + 1.0, 3.05))            # steel target Ø3 x 1
for (bx, by) in cart_balls:
    crt = crt.cut(cyl_z(bx, by, z0c - 0.01, z0c + 1.2, 1.98))                 # Ø2 ball press fit
cart_ball_solids = [sphere(bx, by, z0c, P.CART_SEAT_BALL_D) for (bx, by) in cart_balls]

# ------------------------------------------------------------------ stylus (bought, RFQ spec)
cone_h = P.STYLUS_SHANK_D / 2 / math.tan(math.radians(P.STYLUS_CONE_HALF))
sty = cq.Workplane("XY").circle(0.001).workplane(offset=cone_h).circle(P.STYLUS_SHANK_D / 2).loft()
sty = sty.union(cyl_z(0, 0, cone_h, z1c + 1.0, P.STYLUS_SHANK_D))

# ------------------------------------------------------------------ magnet, sensor bracket, PCBs
magnet = cyl_x(P.MOV_X[1] - P.MAG_L, P.MOV_X[1], mag_y, mag_z, P.MAG_D)
hall_x = mag_x + P.SENSOR_GAP_D
SNS = (hall_x - 1.0, hall_x + 7.0, mag_y - 4.0, mag_y + 4.0, mag_z - 0.55 - 0.8, mag_z - 0.55)  # 8 x 8 x 0.8 PCB, die 0.55 above
sns = box(*SNS)
sns = sns.union(box(hall_x - 0.8, hall_x + 0.8, mag_y - 1.45, mag_y + 1.45, SNS[5], SNS[5] + 1.1))  # SOT-23-6 body
sbk = box(SNS[0] - 0.2, COL_X[1] + 2.0 if SNS[1] < COL_X[1] else SNS[1], COL_Y[0] + 1.0, mag_y + 3.0, SNS[4] - 2.0, SNS[4])
sbk = sbk.union(box(COL_X[1], COL_X[1] + 2.0, COL_Y[0] + 1.0, COL_Y[1] - 1.0, SNS[4] - 2.0, 18.0))
sbk = sbk.cut(cyl_x(COL_X[1] - 0.01, COL_X[1] + 2.01, COL_Y[0] + 4.0, 15.0, 2.2))
pad = box(PX - PAD_W / 2, PX + PAD_W / 2, PY - PAD_H / 2, PY + PAD_H / 2, BPL_Z0, BPL_Z0 + 1.6)
# T1S-ADB adapter: hub Ø20 under the ATC-TP (its keep-out Ø49 to 7 mm below T is respected: hub top at the TP
# underside), strap 10 wide from the hub into a 10 x 4 slot in the plate front face (3 mm from the dock's front
# posts), 2 x M2 down through the plate top into the strap end; the hub takes the ATC-TP screws (ARM-ATC drawing)
tpx, tpy, tpz = ATC_TP
ADB_Z = (41.5, tpz - 4.3)
adb = cyl_z(tpx, tpy, ADB_Z[0], ADB_Z[1], 20.0).union(box(-5, 5, tpy, cy - 28, ADB_Z[0], ADB_Z[1]))
adb = adb.union(box(-5, 5, cy - 28, cy - 24, ADB_Z[0], ADB_Z[1]))
for sx in (-2.5, 2.5):
    adb = adb.cut(cyl_z(sx, cy - 26, ADB_Z[0] - 0.1, ADB_Z[1] + 0.1, 1.6))       # M2 tap
    bpl = bpl.cut(cyl_z(sx, cy - 26, BPL_Z0 - 0.01, BPL_Z1 + 0.01, 2.2))      # M2 clearance
bpl = bpl.cut(box(-5.1, 5.1, cy - 28.01, cy - 23.9, ADB_Z[0] - 0.05, ADB_Z[1] + 0.05))
steel_t = cyl_z(0, cy, BPL_Z0, BPL_Z0 + 2.0, 12.0)
ball_solids = [sphere(x, y, z, P.BALL_D) for (x, y, z) in balls]

# ------------------------------------------------------------------ T1S-CAP tip guard (printed PETG), slides over the lower stop arm
cap = box(-8, 8, -18, 3, -3, 12).cut(box(-6.2, 6.2, -18.1, 2, -1, 10.5)).cut(box(-6.1, 6.1, -18.2, -14, 1.8, 3.8))
cap = cap.translate((0, 0, 0))  # stored state; never fitted when docked

# ------------------------------------------------------------------ report
parts = {
    "T1S-BPL": (bpl, "6061"), "T1S-FRM": (frm, "6061"), "T1S-MOV": (mov, "6061"), "T1S-CLP": (clp, "6061"),
    "T1S-CRT": (crt, "6061"), "T1S-SBK": (sbk, "6061"), "T1S-ADB": (adb, "6061"), "T1S-CAP": (cap, "PETG"),
}
bought = {
    "blades 2x": (blades, "301SS"), "stylus": (sty, "steel"), "magnet": (magnet, "NdFeB"),
    "sensor PCB": (sns, "FR4"), "pad PCB": (pad, "FR4"),
    "preload target": (steel_t, "NdFeB"),
}
print("PRS-T1S rev B CAD report (generated by t1s_cad_rev_b.py; do not edit by hand)")
print("\npart          material  bbox x × y × z [mm]          volume mm³   mass g")
total = 0.0
for name, (wp, mat) in list(parts.items()) + list(bought.items()):
    s = wp.val()
    bb = s.BoundingBox()
    m = s.Volume() * RHO[mat]
    if name != "T1S-CAP":
        total += m
    print(f"{name:<38} {mat:<6} {bb.xlen:6.1f} × {bb.ylen:6.1f} × {bb.zlen:6.1f}  {s.Volume():10.1f}  {m:7.2f}")
m_balls = 3 * math.pi / 6 * P.BALL_D ** 3 * RHO["steel"] + 3 * math.pi / 6 * P.CART_SEAT_BALL_D ** 3 * RHO["steel"]
m_misc = 4.0   # ASSUMPTION: screws (≈ 16 x M2/M3), LDO, wiring, cartridge magnet
total += m_balls + m_misc
print(f"{'balls (3 x Ø6 + 3 x Ø2)':<45} {m_balls:7.2f}")
print(f"{'screws, wiring, small parts (ASSUMPTION)':<45} {m_misc:7.2f}")
print(f"{'TOTAL tool mass (excl. cap)':<45} {total:7.2f}   R09 ≤ 120 g: {'MET' if total <= 120 else 'NOT MET'}")
mov_mass = (mov.val().Volume() + clp_mov.val().Volume()) * RHO["6061"] + crt.val().Volume() * RHO["6061"] \
    + magnet.val().Volume() * RHO["NdFeB"] + sty.val().Volume() * RHO["steel"] + blades.val().Volume() * RHO["301SS"] / 2 \
    + 3 * math.pi / 6 * P.CART_SEAT_BALL_D ** 3 * RHO["steel"] + math.pi * 1.5 ** 2 * 1.0 * RHO["steel"]
print(f"{'moving mass (block, 2 clamp bars, cartridge, magnet, stylus, ½ blades)':<45} {mov_mass:7.2f}   calcs C uses 2.80 g")

print("\nClearance checks (ICD-02 2.3, ICD-08 8.2)")
fixed = {"T1S-BPL": bpl, "T1S-FRM": frm, "T1S-SBK": sbk, "sensor PCB": sns, "pad PCB": pad, "T1S-ADB": adb,
         "T1S-CLP fixed": clp_fix}
moving = {"T1S-MOV": mov, "T1S-CRT": crt, "T1S-CLP moving": clp_mov, "blades": blades}
zmin_fixed = min(w.val().BoundingBox().zmin for w in fixed.values())
zmin_moving = min(w.val().BoundingBox().zmin for w in moving.values())
print(f"  lowest fixed part z = {zmin_fixed:.2f} mm (≥ {P.MIN_Z_FIXED} wafer + 1.0): {'OK' if zmin_fixed >= P.MIN_Z_FIXED else 'FAIL'}")
print(f"  lowest moving part z (excl. stylus) = {zmin_moving:.2f} mm: {'OK' if zmin_moving >= P.MIN_Z_FIXED else 'FAIL'}")
# objective: barrel Ø34 from z = 34 up; nothing within r 17 + 1 mm above z = 34 - 2
obj = cyl_z(0, 0, P.OBJ_FRONT_Z - P.MIN_GAP_OBJ, 83.0, 2 * (P.OBJ_BARREL_R + 1.0))
for name, w in {**fixed, **moving, "stylus": sty}.items():
    v = w.intersect(obj).val().Volume() if w.intersect(obj).vals() else 0.0
    print(f"  {name:<12} ∩ objective keep-out (barrel Ø36, z ≥ 32): {v:8.3f} mm³ {'OK' if v < 1e-6 else 'FAIL'}")
zmax_under = max(w.val().BoundingBox().zmax for k, w in {**moving, 'T1S-SBK': sbk, 'sensor PCB': sns}.items())
print(f"  highest part under the objective z = {zmax_under:.1f} (≤ {P.OBJ_FRONT_Z - P.MIN_GAP_OBJ}): {'OK' if zmax_under <= P.OBJ_FRONT_Z - P.MIN_GAP_OBJ else 'FAIL'}")
gap_mag_pcb = SNS[0] - P.MOV_X[1]
print(f"  magnet face to sensor PCB edge gap (X) = {gap_mag_pcb:.2f} mm, block travel is along Z only")
# moving vs fixed interference at both stops
for dz in (-P.STOP_DOWN + 0.01, 0.0, P.STOP_UP - 0.01):
    hits = 0.0
    for mn, mw in moving.items():
        if mn == "blades":
            continue
        for fn_, fw in fixed.items():
            i = mw.translate((0, 0, dz)).intersect(fw)
            v = i.val().Volume() if i.vals() else 0.0
            if v > 1e-6:
                print(f"    {mn} hits {fn_}: {v:.3f} mm³")
            hits += v
    print(f"  moving vs fixed interference at δ = {dz:+.2f} mm: {hits:.4f} mm³ {'OK' if hits < 1e-6 else 'FAIL'}")
for dz, lab in ((P.STOP_UP + 0.05, "upper"), (-P.STOP_DOWN - 0.05, "lower")):
    i = mov.translate((0, 0, dz)).intersect(frm)
    v = i.val().Volume() if i.vals() else 0.0
    print(f"  {lab} stop engages just past its gap (δ = {dz:+.2f} mm): contact {'YES' if v > 1e-6 else 'NO'}")
print(f"  stylus vertical length below the cartridge = {P.LEDGE_Z:.1f} mm (R04 ≥ 5): {'OK' if P.LEDGE_Z >= 5 else 'FAIL'}")
print(f"  tip offset from the axis (design) = 0.00 mm (R04 ≤ 0.3, set at docking by the dock shims)")
for k, (x, y, z) in enumerate(balls, 1):
    print(f"  ball {k}: ({x:6.2f}, {y:6.2f}, {z:5.2f})  dist to axis {math.hypot(x, y):5.1f} mm")
print(f"  ball plate underside z = {BPL_Z0:.2f}, dock pin tops z = {PIN_TOP:.2f}")

# ------------------------------------------------------------------ export
for name, (wp, _) in parts.items():
    cq.exporters.export(wp, os.path.join(HERE, f"{name}.step"))
asm = cq.Assembly(name="PRS-T1S-revB")
for name, (wp, _) in parts.items():
    if name != "T1S-CAP":
        asm.add(wp, name=name)
for name, (wp, _) in bought.items():
    asm.add(wp, name=name.split(" (")[0].replace(" ", "_"))
asm.add(sty, name="stylus_tip")
for k, b in enumerate(ball_solids + cart_ball_solids):
    asm.add(b, name=f"ball{k}")
asm.save(os.path.join(HERE, "PRS-T1S_revB_assembly.step"))
print("\nwrote", ", ".join(f"{n}.step" for n in parts), "PRS-T1S_revB_assembly.step")
