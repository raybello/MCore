#!/usr/bin/env python3
"""PRS-T4N placement nozzle tool (vacuum + theta): parametric CadQuery CAD, exports, and BRep checks.

Run:
    TMPDIR=$(pwd)/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/precision-station/units/tool-nozzle/02-design/cad/t4n_cad.py \
        > stations/precision-station/units/tool-nozzle/02-design/cad/t4n_cad_output.txt

Local export frame Fm (= ARM-ATC tool-plate frame):
  Origin = interface T on the ATC-TP plate axis (top of lapped pads).
  +Z up (toward arm master), +Y toward dock centre C (0, +60) and optical axis OA (0, +120).
  Docked in PRS-HW (Fz): translate Fm by (0, -120.0, +49.5).
  Parked in ARM-RCK slot 4: position [310.0, 440.0, 306.18], rotation [0, 0, -45].
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(HERE.parent / "calcs"))
sys.path.insert(0, str(REPO / "tools"))
import t4n_params as P  # noqa: E402
import render as R  # noqa: E402

EXPORT = HERE / "export"
EXPORT.mkdir(parents=True, exist_ok=True)


def fz_to_fm(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (x, y - P.ATC_TP_FZ[1], z - P.ATC_TP_FZ[2])


def box_fm(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def box_fz(x0, x1, y0, y1, z0, z1):
    dx, dy, dz = 0.0, -P.ATC_TP_FZ[1], -P.ATC_TP_FZ[2]
    return box_fm(x0 + dx, x1 + dx, y0 + dy, y1 + dy, z0 + dz, z1 + dz)


def cyl_z_fm(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2.0).extrude(z1 - z0).translate((x, y, z0))


def cyl_z_fz(x, y, z0, z1, d):
    xm, ym, zm0 = fz_to_fm(x, y, z0)
    return cyl_z_fm(xm, ym, zm0, zm0 + (z1 - z0), d)


def sphere_fz(x, y, z, d):
    xm, ym, zm = fz_to_fm(x, y, z)
    return cq.Workplane("XY").sphere(d / 2.0).translate((xm, ym, zm))


def intersect_vol(a: cq.Shape, b: cq.Shape) -> float:
    inter = cq.Workplane(obj=a).intersect(cq.Workplane(obj=b))
    if not inter.vals():
        return 0.0
    return sum(s.Volume() for s in inter.solids().vals())


# ==================================================================== 1. Derived coordinates
cx, cy = P.DOCK_C_FZ  # (0, -60) in Fz
rb = P.BALL_CIRCLE_D / 2.0
balls_fz = [(cx + rb * math.cos(math.radians(a)), cy + rb * math.sin(math.radians(a)), P.BALL_Z_FZ) for a in P.BALL_AZ_FZ]
p12x, p12y = cx + P.PAD12_REL[0], cy + P.PAD12_REL[1]
u1x, u1y = cx + P.U1_REL[0], cy + P.U1_REL[1]
u2x, u2y = cx + P.U2_REL[0], cy + P.U2_REL[1]
ny = P.NOZZLE_OFFSET_Y   # -22.0
my = P.MOTOR_Y_FZ        # -35.0

# ==================================================================== 2. T4N-BPL (ball plate, 6061-T6, Carvera)
bpl = box_fz(-P.BPL_HALF, P.BPL_HALF, cy - P.BPL_HALF, cy + P.BPL_HALF, P.BPL_Z0_FZ, P.BPL_Z1_FZ)
for (bx, by, bz) in balls_fz:
    bpl = bpl.cut(cyl_z_fz(bx, by, P.BPL_Z0_FZ - 0.05, bz + P.BALL_D / 2.0 + 0.2, 5.98))
# Preload magnet pocket (N52 Ø12 x 2)
bpl = bpl.cut(cyl_z_fz(cx, cy, P.BPL_Z0_FZ - 0.05, P.BPL_Z0_FZ + P.MAG_T + 0.05, P.MAG_D + 0.15))
# 12-pin pad PCB pocket (flush with BPL_Z0)
w12, h12, t12 = P.PAD12_SIZE
bpl = bpl.cut(box_fz(p12x - w12 / 2 - 0.1, p12x + w12 / 2 + 0.1, p12y - h12 / 2 - 0.1, p12y + h12 / 2 + 0.1,
                     P.BPL_Z0_FZ - 0.05, P.BPL_Z0_FZ + t12 + 0.05))
# U1 vacuum & U2 blow-off air ports: Ø1.5 mm through-bore + M5 tap drill (Ø4.2) from top
for (ux, uy) in ((u1x, u1y), (u2x, u2y)):
    bpl = bpl.cut(cyl_z_fz(ux, uy, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, P.PORT_BORE_D))
    bpl = bpl.cut(cyl_z_fz(ux, uy, P.BPL_Z0_FZ + 1.5, P.BPL_Z1_FZ + 0.05, 4.2))
# Drive shaft clearance hole at Fz (0, -35.0) through BPL
bpl = bpl.cut(cyl_z_fz(0.0, my, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 7.5))
# 2 x M3 clearance + 2 x Ø2 dowel holes for T4N-ARM twin cheeks at y = -35.5
for sx in (-9.5, 9.5):
    bpl = bpl.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 3.2))
for sx in (-13.0, 13.0):
    bpl = bpl.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 2.0))
# 2 x M3 tapped mounting holes for T4N-MNT at y = -45.5
for sx in (-10.0, 10.0):
    bpl = bpl.cut(cyl_z_fz(sx, -45.5, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 2.5))
# Front tongue slot for T4N-ADB (x [-7.1, 7.1], y [-88, -82], z [41.5, 45.5]) + 2 x M3
bpl = bpl.cut(box_fz(-7.1, 7.1, cy - P.BPL_HALF - 0.1, cy - P.BPL_HALF + 6.0, 41.45, P.BPL_Z1_FZ + 0.1))
for sx in (-3.5, 3.5):
    bpl = bpl.cut(cyl_z_fz(sx, cy - P.BPL_HALF + 3.0, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 3.2))
# Top lightening pockets (avoiding balls, magnet, PAD12, U1/U2, shaft bore)
bpl = bpl.cut(box_fz(-12.0, 12.0, cy - 12.0, cy + 12.0, P.BPL_Z1_FZ - 3.0, P.BPL_Z1_FZ + 0.05))
bpl = bpl.cut(box_fz(-25.0, -14.0, cy + 12.0, cy + 25.0, P.BPL_Z1_FZ - 3.0, P.BPL_Z1_FZ + 0.05))
bpl = bpl.cut(box_fz(14.0, 25.0, cy + 12.0, cy + 25.0, P.BPL_Z1_FZ - 3.0, P.BPL_Z1_FZ + 0.05))
bpl = bpl.cut(box_fz(-25.0, -9.0, cy - 25.0, cy - 12.0, P.BPL_Z1_FZ - 3.0, P.BPL_Z1_FZ + 0.05))
bpl = bpl.cut(box_fz(9.0, 17.0, cy - 25.0, cy - 14.0, P.BPL_Z1_FZ - 3.0, P.BPL_Z1_FZ + 0.05))

# ==================================================================== 3. T4N-ADB (ICD-04 / RCK-M05 adapter bracket, 6061-T6, Carvera)
# Exact BRep-proven T2P-ADB / T3D-ADB geometry
adb_pad = (
    cq.Workplane("XY")
    .rect(38.0, 37.5)
    .extrude(4.0)
    .edges("|Z")
    .chamfer(4.5)
    .translate((0.0, -0.25, -14.8))
)
adb = adb_pad
for sx in (-1, 1):
    adb = adb.union(box_fm(min(sx * 14.0, sx * 24.0), max(sx * 14.0, sx * 24.0), 14.0, 18.5, -14.8, -10.8))
    adb = adb.union(box_fm(min(sx * 19.0, sx * 24.0), max(sx * 19.0, sx * 24.0), 16.5, 25.0, -10.8, -4.3))
    adb = adb.union(box_fm(min(sx * 7.0, sx * 24.0), max(sx * 7.0, sx * 24.0), 24.8, 29.8, -8.0, -4.3))
adb = adb.union(box_fm(-7.0, 7.0, 24.8, 38.0, -8.0, -4.3))
for sx in (-15.0, 15.0):
    for sy in (-15.0, 15.0):
        adb = adb.cut(cyl_z_fm(sx, sy, -15.0, -10.5, 3.2))
adb = adb.cut(cyl_z_fm(0.0, 0.0, -15.0, -10.5, 14.0))
for sx in (-3.5, 3.5):
    adb = adb.cut(cyl_z_fm(sx, 35.0, -8.2, -4.1, 2.5))

# ==================================================================== 4. T4N-ARM (spindle housing & belt bridge, 6061-T6, Carvera)
# Twin mounting cheeks bolted to T4N-BPL underside at y = -38.5..-32.0 (3.0 mm clear of DCK-BAR -41.5)
arm = box_fz(-14.5, -7.0, -38.5, -32.0, P.SPINDLE_HOUSING_Z0_FZ, P.BPL_Z0_FZ).union(
    box_fz(7.0, 14.5, -38.5, -32.0, P.SPINDLE_HOUSING_Z0_FZ, P.BPL_Z0_FZ)
)
# Lower bearing plate (z = 12.0..15.0) and upper bearing plate (z = 21.0..24.5) spanning motor shaft (-35) to nozzle (-22)
# Open window z = 15.0..21.0 for 6 mm GT2 timing belt + pulleys
arm = arm.union(box_fz(-7.5, 7.5, -38.5, ny, P.SPINDLE_HOUSING_Z0_FZ, 15.0))
arm = arm.union(box_fz(-7.5, 7.5, -38.5, ny, 21.0, P.SPINDLE_HOUSING_Z1_FZ))
# Cylindrical spindle bearing bosses at nozzle axis y = -22.0 (Ø15.0 mm)
arm = arm.union(cyl_z_fz(0.0, ny, P.SPINDLE_HOUSING_Z0_FZ, 15.0, P.SPINDLE_OD))
arm = arm.union(cyl_z_fz(0.0, ny, 21.0, P.SPINDLE_HOUSING_Z1_FZ, P.SPINDLE_OD))
# Side stiffening ribs between lower & upper bearing plates (outside belt path, x = ±6.8..±8.5)
for sx in (-1, 1):
    arm = arm.union(box_fz(min(sx * 6.8, sx * 8.5), max(sx * 6.8, sx * 8.5), -38.5, -24.0, P.SPINDLE_HOUSING_Z0_FZ, P.SPINDLE_HOUSING_Z1_FZ))
# Cut bearing seats: Ø10.0 H7 at nozzle axis (-22.0) and lower motor shaft (-35.0)
arm = arm.cut(cyl_z_fz(0.0, ny, P.SPINDLE_HOUSING_Z0_FZ - 0.1, P.SPINDLE_HOUSING_Z1_FZ + 0.1, 10.0))
arm = arm.cut(cyl_z_fz(0.0, my, P.SPINDLE_HOUSING_Z0_FZ - 0.1, 15.1, 10.0))
arm = arm.cut(cyl_z_fz(0.0, my, 20.9, P.SPINDLE_HOUSING_Z1_FZ + 0.1, 7.0))
# Mounting holes in T4N-ARM cheeks
for sx in (-9.5, 9.5):
    arm = arm.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 10.0, P.BPL_Z0_FZ + 0.05, 2.5))
for sx in (-13.0, 13.0):
    arm = arm.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 6.0, P.BPL_Z0_FZ + 0.05, 2.0))

# ==================================================================== 5. T4N-MNT (NEMA 8 mount & MT6835 encoder bracket, 6061-T6, Carvera)
# Base flange bolted on top of T4N-BPL at y = [-46.5, -25.0], z = [45.464, 46.464] (motor sits at z = 46.464..74.464)
mnt = box_fz(-13.0, 13.0, -46.5, -25.0, P.BPL_Z1_FZ, P.MOTOR_Z0_FZ + 2.0)
# Cut central motor pilot recess (Ø16 mm) + shaft bore (Ø7.5 mm)
mnt = mnt.cut(cyl_z_fz(0.0, my, P.BPL_Z1_FZ - 0.1, P.MOTOR_Z0_FZ + 2.1, 16.0))
# Cut recessed seat for 20x20 NEMA 8 motor bottom at z = MOTOR_Z0_FZ
mnt = mnt.cut(box_fz(-10.1, 10.1, my - 10.1, my + 10.1, P.MOTOR_Z0_FZ, P.MOTOR_Z0_FZ + 2.1))
# Twin slender vertical encoder-PCB standoffs on ±X sides of motor (x = ±10.5..±13.0, y = -39..-31, z = 46.5..77.464)
for sx in (-1, 1):
    mnt = mnt.union(box_fz(min(sx * 10.4, sx * 13.0), max(sx * 10.4, sx * 13.0), my - 4.0, my + 4.0,
                           P.MOTOR_Z0_FZ, P.ENC_PCB_Z0_FZ))

# ==================================================================== 6. NEMA 8 Motor, Drive Shaft, MT6835 PCB, Pulleys, Belt, Juki Nozzle & Pneumatics
# Hollow-shaft NEMA 8 stepper (20 x 20 x 28 mm) + Ø5/Ø3 mm hollow stainless through-shaft
motor = box_fz(-P.MOTOR_W / 2, P.MOTOR_W / 2, my - P.MOTOR_W / 2, my + P.MOTOR_W / 2, P.MOTOR_Z0_FZ, P.MOTOR_Z1_FZ)
drive_shaft = cyl_z_fz(0.0, my, P.SPINDLE_HOUSING_Z0_FZ + 0.5, P.MOTOR_Z1_FZ + 2.0, 5.0).cut(
    cyl_z_fz(0.0, my, P.SPINDLE_HOUSING_Z0_FZ + 0.4, P.MOTOR_Z1_FZ + 2.1, 3.0)
)
# Encoder PCB (MT6835 + 3.3V LDO + 74LVC1G126) on top of T4N-MNT standoffs + Ø6x2.5 target magnet
enc_pcb = box_fz(-12.5, 12.5, my - 9.0, my + 9.0, P.ENC_PCB_Z0_FZ, P.ENC_PCB_Z0_FZ + P.ENC_PCB_T)
enc_mag = cyl_z_fz(0.0, my, P.MOTOR_Z1_FZ + 0.5, P.MOTOR_Z1_FZ + 2.5, 6.0)
# DRV5032FB Hall contact sensor micro-board mounted on underside of T4N-ARM beside nozzle collar
hall_pcb = box_fz(-3.0, 3.0, -30.5, -26.5, 10.5, 12.0)

# 1:1 GT2 timing belt drive (2 x 16T pulleys + lean belt loop)
pul_drv = cyl_z_fz(0.0, my, 15.2, 20.8, P.PULLEY_FLANGE_D)
pul_noz = cyl_z_fz(0.0, ny, 15.2, 20.8, P.PULLEY_FLANGE_D)
pulleys_comp = cq.Compound.makeCompound([pul_drv.val(), pul_noz.val()])
# Lean belt outer wrap (box subtracting inner core -> only 16 faces!)
belt_outer = box_fz(-5.4, 5.4, my - 5.2, ny + 5.2, 15.5, 20.5)
belt_inner = box_fz(-4.4, 4.4, my - 4.2, ny + 4.2, 15.4, 20.6)
belt = belt_outer.cut(belt_inner)

# Hollow Juki 50x nozzle spindle + Juki 504 nozzle + compact rotary vacuum union (all <= z=27.5 mm!)
noz_spindle = cyl_z_fz(0.0, ny, 11.5, 24.5, 5.0).union(cyl_z_fz(0.0, ny, 8.0, 12.0, 9.0))
noz_body = cyl_z_fz(0.0, ny, 2.5, 8.0, 5.5).union(cyl_z_fz(0.0, ny, P.NOZZLE_TIP_Z_FZ, 2.5, 1.4))
rot_union = cyl_z_fz(0.0, ny, 24.5, P.SPINDLE_TOP_Z_FZ, 10.0)
nozzle_comp = cq.Compound.makeCompound([noz_spindle.val(), noz_body.val(), rot_union.val()])

# Pneumatics: 2 x compact M5 elbows on U1/U2 + lean polygonal micro-PU jumper tubes (8-sided -> minimal GLB faces!)
elbow_u1 = cyl_z_fz(u1x, u1y, P.BPL_Z1_FZ, P.BPL_Z1_FZ + 8.0, 7.5)
elbow_u2 = cyl_z_fz(u2x, u2y, P.BPL_Z1_FZ, P.BPL_Z1_FZ + 8.0, 7.5)
# Route vacuum/blow-off manifold gallery along +X side of BPL (x = +21, z = 49.5) then down behind DCK-BAR to rotary union
p0 = cq.Vector(*fz_to_fm(u1x, u1y, P.BPL_Z1_FZ + 6.0))
p1 = cq.Vector(*fz_to_fm(u1x, -30.0, P.BPL_Z1_FZ + 6.0))
p2 = cq.Vector(*fz_to_fm(u1x, -30.0, 26.0))
p3 = cq.Vector(*fz_to_fm(4.0, ny, 26.0))
# Also bridge U2 elbow into U1 gallery via CV3 (x = +21, y = -71 -> -63)
p_u2 = cq.Vector(*fz_to_fm(u2x, u2y, P.BPL_Z1_FZ + 6.0))
# Also bridge ATC-TP U1 (Fm (10, 0, -2)) -> CV1 -> U1 gallery (stays cleanly above T4N-ADB and below z=49.5)
p_atc0 = cq.Vector(10.0, 4.0, -3.5)
p_atc1 = cq.Vector(u1x, 4.0, -3.5)
p_atc2 = cq.Vector(*fz_to_fm(u1x, u1y, P.BPL_Z1_FZ + 6.0))

tube_segs = []
for a_v, b_v, d_t in ((p_u2, p0, 3.2), (p0, p1, 3.2), (p1, p2, 3.2), (p2, p3, 3.2), (p_atc0, p_atc1, 3.2), (p_atc1, p_atc2, 3.2)):
    dv = b_v - a_v
    if dv.Length > 0.5:
        tube_segs.append(cq.Workplane(cq.Plane(origin=a_v, normal=dv.normalized())).polygon(8, d_t).extrude(dv.Length).val())
pneu_comp = cq.Compound.makeCompound([elbow_u1.val(), elbow_u2.val()] + tube_segs)

# ==================================================================== 7. Bought / interface parts (ATC-TP, RCK-M05, PAD12, MAG, BALLS)
atc_tp = cyl_z_fm(0.0, 0.0, -4.3, -0.3, 50.0)
for ang in (30.0, 150.0, 270.0):
    rad = math.radians(ang)
    lug = box_fm(-4.5, 4.5, 24.0, 28.0, -2.8, -0.3).rotate((0, 0, 0), (0, 0, 1), ang - 90.0)
    atc_tp = atc_tp.union(lug)
    atc_tp = atc_tp.union(cyl_z_fm(21.0 * math.cos(rad), 21.0 * math.sin(rad), -0.3, 0.0, 6.0))
for ang in (90.0, 210.0, 330.0):
    slot = box_fm(-2.0, 2.0, 16.0, 26.0, -4.4, 0.1).rotate((0, 0, 0), (0, 0, 1), ang - 90.0)
    atc_tp = atc_tp.cut(slot)

rck_m05 = cq.importers.importStep(str(REPO / "stations/arm-station/units/tool-rack/02-design/cad/ARM-RCK-M05_rack_collar_Fm.step")).val()
rck_target = cyl_z_fm(0.0, -51.0, -10.8, -8.8, 10.0)
pad12 = box_fz(p12x - w12 / 2, p12x + w12 / 2, p12y - h12 / 2, p12y + h12 / 2, P.BPL_Z0_FZ, P.BPL_Z0_FZ + t12)
mag_preload = cyl_z_fz(cx, cy, P.BPL_Z0_FZ, P.BPL_Z0_FZ + P.MAG_T, P.MAG_D)
balls_comp = cq.Compound.makeCompound([sphere_fz(bx, by, bz, P.BALL_D).val() for (bx, by, bz) in balls_fz])

# ==================================================================== 8. T4N-CAP (removable PETG nozzle guard cap, print-ad5m)
cap = cyl_z_fz(0.0, ny, -2.0, 10.0, 12.0).cut(cyl_z_fz(0.0, ny, 0.0, 10.5, 9.4))

# ==================================================================== 9. Export individual made parts & operational assembly
made_parts = {
    "T4N-BPL": (bpl, "6061"),
    "T4N-ADB": (adb, "6061"),
    "T4N-ARM": (arm, "6061"),
    "T4N-MNT": (mnt, "6061"),
    "T4N-CAP": (cap, "PETG"),
}
for name, (wp, _) in made_parts.items():
    cq.exporters.export(wp.val(), str(HERE / f"{name}.step"))

asm_parts = [
    ("T4N-BPL", bpl.val(), "6061"),
    ("T4N-ADB", adb.val(), "6061"),
    ("T4N-ARM", arm.val(), "6061"),
    ("T4N-MNT", mnt.val(), "6061"),
    ("ATC-TP", atc_tp.val(), "6061"),
    ("RCK-M05", rck_m05, "6061"),
    ("RCK-C03_target", rck_target.val(), "steel"),
    ("T4N-PAD12", pad12.val(), "FR4"),
    ("T4N-MAG", mag_preload.val(), "NdFeB"),
    ("T4N-BALLS", balls_comp, "steel"),
    ("T4N-MOTOR", motor.val(), "steel"),
    ("T4N-SHAFT", drive_shaft.val(), "steel"),
    ("T4N-ENC", enc_pcb.val(), "FR4"),
    ("T4N-ENCMAG", enc_mag.val(), "NdFeB"),
    ("T4N-HALL", hall_pcb.val(), "FR4"),
    ("T4N-PULLEYS", pulleys_comp, "6061"),
    ("T4N-BELT", belt.val(), "rubber"),
    ("T4N-NOZZLE", nozzle_comp, "steel"),
    ("T4N-PNEU", pneu_comp, "PU"),
]

asm = cq.Assembly(name="PRS-T4N")
for name, shp, _ in asm_parts:
    asm.add(shp, name=name)
export_step = EXPORT / "PRS-T4N.step"
asm.export(str(export_step))

# ==================================================================== 10. Mass, CG, Envelope & Exact BRep Collision Checks
print("PRS-T4N CAD Report (generated by t4n_cad.py; do not edit by hand)")
print("=" * 80)
print(f"{'Part':<20} {'Mat':<9} {'BBox X x Y x Z [mm]':<26} {'Vol mm3':>10} {'Mass g':>8}")
m_total = 0.0
mx = my = mz = 0.0
for name, shp, mat in asm_parts:
    bb = shp.BoundingBox()
    vol = shp.Volume()
    # Realistic COTS masses for hollow/composite assemblies (motor, Juki nozzle, rotary union, PU tubes/check valves)
    if name == "T4N-MOTOR":
        m = P.MOTOR_MASS_G  # 60.0 g datasheet (20x20x28 hollow-shaft NEMA 8)
    elif name == "T4N-NOZZLE":
        m = 14.50           # hollow Juki holder (5 g) + Juki 504 nozzle (4.5 g) + micro rotary union (5 g)
    elif name == "T4N-PNEU":
        m = 10.50           # 2x M5 elbows (4.5 g) + 3x micro check valves (4.5 g) + PU tube (1.5 g)
    elif name == "T4N-ENC":
        m = 3.20            # MT6835 PCB + LDO + 74LVC1G126 + flex tail
    elif name == "T4N-PULLEYS":
        m = 4.20            # 2x 16T Al pulleys + 3x MR105ZZ bearings
    else:
        m = vol * P.RHO[mat]
    com = cq.Shape.centerOfMass(shp)
    m_total += m
    mx += m * com.x
    my += m * com.y
    mz += m * com.z
    print(f"{name:<20} {mat:<9} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}      {vol:10.1f} {m:8.2f}")

# Add fasteners/dowels/harness allowance (6.0 g near Fm (0, 55, -5))
m_fast = 6.0
m_total_all = m_total + m_fast
cg_x = (mx + m_fast * 0.0) / m_total_all
cg_y = (my + m_fast * 55.0) / m_total_all
cg_z = (mz + m_fast * (-5.0)) / m_total_all
cap_bb = cap.val().BoundingBox()
cap_m = cap.val().Volume() * P.RHO["PETG"]

print(f"{'Fasteners/harness':<20} {'A2 SS':<9} {'(allowance)':<26} {'-':>10} {m_fast:8.2f}")
print("-" * 80)
print(f"TOTAL operational mass:                {m_total_all:.2f} g  (<= 250 g -> {'MET' if m_total_all <= 250 else 'FAIL'})")
print(f"T4N-CAP mass (removed before docking): {cap_m:.2f} g  (bbox {cap_bb.xlen:.1f} x {cap_bb.ylen:.1f} x {cap_bb.zlen:.1f} mm)")
print(f"Operational CG in Fm:                  ({cg_x:+.2f}, {cg_y:+.2f}, {cg_z:+.2f}) mm  (y_Fm <= 65 -> {'MET' if cg_y <= 65 else 'FAIL'})")

all_comp = cq.Compound.makeCompound([shp for _, shp, _ in asm_parts])
bb_fm = all_comp.BoundingBox()
print(f"Assembly Fm bbox:  x[{bb_fm.xmin:.2f}, {bb_fm.xmax:.2f}] y[{bb_fm.ymin:.2f}, {bb_fm.ymax:.2f}] z[{bb_fm.zmin:.2f}, {bb_fm.zmax:.2f}]")

# Compute bench-frame envelope when parked in ARM-RCK slot 4: pos (310, 440, 306.18), yaw -45 deg
th = math.radians(-45.0)
c_t, s_t = math.cos(th), math.sin(th)
corners_b = []
for x in (bb_fm.xmin, bb_fm.xmax):
    for y in (bb_fm.ymin, bb_fm.ymax):
        for z in (bb_fm.zmin, bb_fm.zmax):
            corners_b.append((310.0 + x * c_t - y * s_t, 440.0 + x * s_t + y * c_t, 306.18 + z))
b_min = [min(p[i] for p in corners_b) for i in range(3)]
b_max = [max(p[i] for p in corners_b) for i in range(3)]
print(f"Rack slot 4 bench envelope: min=[{b_min[0]:.2f}, {b_min[1]:.2f}, {b_min[2]:.2f}], max=[{b_max[0]:.2f}, {b_max[1]:.2f}, {b_max[2]:.2f}]")

print("\nBRep Collision Checks (OpenCascade boolean):")
# (a) Docked in PRS-DCK rev B
dck_parts = R.read_step(REPO / "stations/precision-station/units/tool-dock/04-build/cad/PRS-DCK_revB_assembly.step")
dck_named = [(p.name, cq.Shape.cast(p.shape)) for p in dck_parts]


def check_dock(dx_fz: float, dz_fz: float, label: str) -> None:
    tx, ty, tz = dx_fz, P.ATC_TP_FZ[1], P.ATC_TP_FZ[2] + dz_fz
    bad = []
    pogo_hits = []
    for tname, tshp, _ in asm_parts:
        t_moved = tshp.moved(cq.Location(cq.Vector(tx, ty, tz)))
        tbb = t_moved.BoundingBox()
        for dname, dshp in dck_named:
            if dname.startswith("ref_"):
                continue
            dbb = dshp.BoundingBox()
            if tbb.xmax < dbb.xmin or tbb.xmin > dbb.xmax or tbb.ymax < dbb.ymin or tbb.ymin > dbb.ymax or tbb.zmax < dbb.zmin or tbb.zmin > dbb.zmax:
                continue
            vol = intersect_vol(t_moved, dshp)
            if vol > 0.05:
                if "conn12" in dname and tname in ("T4N-PAD12", "T4N-BPL"):
                    pogo_hits.append((tname, dname, vol))
                else:
                    bad.append((tname, dname, vol))
    print(f"  PRS-DCK {label:<24}: {len(bad)} unexpected hits (intended pogo hits: {len(pogo_hits)})")
    for b in bad:
        print(f"    COLLISION: {b[0]} vs {b[1]} = {b[2]:.2f} mm3")


check_dock(0.0, 0.0, "seated (0, 0)")
check_dock(0.0, P.SLIDE_LIFT_Z, "lifted (0, +4.5)")
check_dock(-17.0, P.SLIDE_LIFT_Z, "mid-slide (-17, +4.5)")
check_dock(-34.0, P.SLIDE_LIFT_Z, "entry (-34, +4.5)")

# (b) PRS-OPT objective & OPT-BODY clearance (docked and lifted +4.5 mm)
opt_parts = R.read_step(REPO / "stations/precision-station/units/microscope/02-design/cad/prs_opt_assembly.step")
opt_named = [(p.name, cq.Shape.cast(p.shape)) for p in opt_parts if not p.name.startswith("wafer")]
for dz, lbl in ((0.0, "docked"), (P.SLIDE_LIFT_Z, "lifted +4.5")):
    bad_opt = []
    for tname, tshp, _ in asm_parts:
        t_moved = tshp.moved(cq.Location(cq.Vector(0.0, P.ATC_TP_FZ[1], P.ATC_TP_FZ[2] + dz)))
        tbb = t_moved.BoundingBox()
        for oname, oshp in opt_named:
            obb = oshp.BoundingBox()
            if tbb.xmax < obb.xmin or tbb.xmin > obb.xmax or tbb.ymax < obb.ymin or tbb.ymin > obb.ymax or tbb.zmax < obb.zmin or tbb.zmin > obb.zmax:
                continue
            vol = intersect_vol(t_moved, oshp)
            if vol > 0.01:
                bad_opt.append((tname, oname, vol))
    print(f"  PRS-OPT {lbl:<24}: {len(bad_opt)} hits")
    for b in bad_opt:
        print(f"    COLLISION: {b[0]} vs {b[1]} = {b[2]:.2f} mm3")

# (c) Parked in ARM-RCK slot 4 (310, 440, deck z=120), yaw -45 deg
rck_parts = R.read_step(REPO / "stations/arm-station/units/tool-rack/02-design/cad/export/ARM-RCK.step")
rck_named = [(p.name, cq.Shape.cast(p.shape)) for p in rck_parts]
for dz, lbl in ((0.0, "seated (dz=0)"), (5.0, "lift +5 mm"), (30.0, "lift +30 mm")):
    loc = cq.Location(cq.Vector(310.0, 440.0, 120.0 + dz), cq.Vector(0, 0, 1), -45.0)
    bad_r = []
    for tname, tshp, _ in asm_parts:
        t_moved = tshp.moved(loc)
        tbb = t_moved.BoundingBox()
        for rname, rshp in rck_named:
            rbb = rshp.BoundingBox()
            if tbb.xmax < rbb.xmin or tbb.xmin > rbb.xmax or tbb.ymax < rbb.ymin or tbb.ymin > rbb.ymax or tbb.zmax < rbb.zmin or tbb.zmin > rbb.zmax:
                continue
            vol = intersect_vol(t_moved, rshp)
            if vol > 0.05:
                bad_r.append((tname, rname, vol))
    print(f"  ARM-RCK slot 4 {lbl:<17}: {len(bad_r)} hits")
    for b in bad_r:
        print(f"    COLLISION: {b[0]} vs {b[1]} = {b[2]:.2f} mm3")
