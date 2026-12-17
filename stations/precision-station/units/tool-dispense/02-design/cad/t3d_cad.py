#!/usr/bin/env python3
"""PRS-T3D dispense tool (time-pressure conductive epoxy): parametric CadQuery CAD, exports, and BRep checks.

Run:
    TMPDIR=$(pwd)/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/precision-station/units/tool-dispense/02-design/cad/t3d_cad.py \
        > stations/precision-station/units/tool-dispense/02-design/cad/t3d_cad_output.txt

Local export frame Fm (= ARM-ATC tool-plate frame):
  Origin = interface T on the ATC-TP plate axis (top of lapped pads).
  +Z up (toward arm master), +Y toward dock centre C (0, +60) and optical axis OA (0, +120).
  Docked in PRS-HW (Fz): translate Fm by (0, -120.0, +49.5).
  Parked in ARM-RCK slot 3: position [485.0, 675.0, 306.18], rotation [0, 0, -120] (Layout E, ADR-0023).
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
import t3d_params as P  # noqa: E402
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


# Helper: place a local solid in syringe-axis frame (origin at SYR_NOSE_FZ, +Z along barrel toward -Y/+Z)
# Local +Z rotated +SYR_TILT_DEG around +X maps (0,0,1) -> (0, -sin, +cos), (0,1,0) -> (0, +cos, +sin)
syr_origin_fm = fz_to_fm(*P.SYR_NOSE_FZ)


def to_syr_fm(wp: cq.Workplane) -> cq.Workplane:
    return wp.rotate((0, 0, 0), (1, 0, 0), P.SYR_TILT_DEG).translate(syr_origin_fm)


def syr_pt_fz(s: float, off_y_local: float = 0.0) -> tuple[float, float, float]:
    t = math.radians(P.SYR_TILT_DEG)
    y = P.SYR_NOSE_FZ[1] - s * math.sin(t) + off_y_local * math.cos(t)
    z = P.SYR_NOSE_FZ[2] + s * math.cos(t) + off_y_local * math.sin(t)
    return (0.0, y, z)


# ==================================================================== 1. Derived coordinates
cx, cy = P.DOCK_C_FZ  # (0, -60) in Fz
rb = P.BALL_CIRCLE_D / 2.0
balls_fz = [(cx + rb * math.cos(math.radians(a)), cy + rb * math.sin(math.radians(a)), P.BALL_Z_FZ) for a in P.BALL_AZ_FZ]
p12x, p12y = cx + P.PAD12_REL[0], cy + P.PAD12_REL[1]
u2x, u2y = cx + P.U2_REL[0], cy + P.U2_REL[1]

# ==================================================================== 2. T3D-BPL (ball plate, 6061-T6, Carvera)
bpl = box_fz(-P.BPL_HALF, P.BPL_HALF, cy - P.BPL_HALF, cy + P.BPL_HALF, P.BPL_Z0_FZ, P.BPL_Z1_FZ)
for (bx, by, bz) in balls_fz:
    bpl = bpl.cut(cyl_z_fz(bx, by, P.BPL_Z0_FZ - 0.05, bz + P.BALL_D / 2.0 + 0.2, 5.98))
# Preload magnet pocket (N52 Ø12 x 2)
bpl = bpl.cut(cyl_z_fz(cx, cy, P.BPL_Z0_FZ - 0.05, P.BPL_Z0_FZ + P.MAG_T + 0.05, P.MAG_D + 0.15))
# 12-pin pad PCB pocket (flush with BPL_Z0)
w12, h12, t12 = P.PAD12_SIZE
bpl = bpl.cut(box_fz(p12x - w12 / 2 - 0.1, p12x + w12 / 2 + 0.1, p12y - h12 / 2 - 0.1, p12y + h12 / 2 + 0.1,
                     P.BPL_Z0_FZ - 0.05, P.BPL_Z0_FZ + t12 + 0.05))
# U2 air port: Ø1.5 mm through-bore at underside + M5 tap drill (Ø4.2) from top face
bpl = bpl.cut(cyl_z_fz(u2x, u2y, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, P.U2_BORE_D))
bpl = bpl.cut(cyl_z_fz(u2x, u2y, P.BPL_Z0_FZ + 1.5, P.BPL_Z1_FZ + 0.05, 4.2))
# Rear syringe clearance U-notch (x [-6.5, 6.5], y [-40.5, -31.9], through Z)
bpl = bpl.cut(box_fz(-6.5, 6.5, -40.5, -31.9, P.BPL_Z0_FZ - 0.1, P.BPL_Z1_FZ + 0.1))
# 2 x M3 clearance + 2 x Ø2 dowel holes for T3D-ARM twin cheeks at y = -35.5
for sx in (-9.5, 9.5):
    bpl = bpl.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 3.2))
for sx in (-13.0, 13.0):
    bpl = bpl.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 2.0))
# Front tongue slot for T3D-ADB (x [-7.1, 7.1], y [-88, -82], z [41.5, 45.5]) + 2 x M3 clearance
bpl = bpl.cut(box_fz(-7.1, 7.1, cy - P.BPL_HALF - 0.1, cy - P.BPL_HALF + 6.0, 41.45, P.BPL_Z1_FZ + 0.1))
for sx in (-3.5, 3.5):
    bpl = bpl.cut(cyl_z_fz(sx, cy - P.BPL_HALF + 3.0, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 3.2))
# Top lightening pocket (avoiding balls, magnet, PAD12, U1/U2, rear notch)
bpl = bpl.cut(box_fz(-12.0, 10.0, cy - 12.0, cy + 14.0, P.BPL_Z1_FZ - 2.5, P.BPL_Z1_FZ + 0.05))

# ==================================================================== 3. T3D-ADB (ICD-04 / RCK-M05 adapter bracket, 6061-T6, Carvera)
# Identical BRep-proven geometry to T2P-ADB (clears RCK-M05, ARM-RCK yoke, and PRS-DCK rev B)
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

# ==================================================================== 4. T3D-ARM (syringe V-cradle + twin cheeks + needle support finger, 6061-T6, Carvera)
# Twin mounting cheeks bolted to T3D-BPL underside at y = -38.5..-32.0 (3.0 mm clear of DCK-BAR -41.5)
arm = box_fz(-14.5, -6.5, -38.5, -32.0, 22.0, P.BPL_Z0_FZ).union(
    box_fz(6.5, 14.5, -38.5, -32.0, 22.0, P.BPL_Z0_FZ)
)
# Tilted V-cradle block along syringe axis (s = -2..32 mm, x = [-12.5, +12.5], y_local = [-8.5, 0.0])
# Open on +Y side (y_local > 0) so the 3 cc syringe drops straight in from front!
cradle_blk = to_syr_fm(box_fm(-12.5, 12.5, -8.2, 0.5, 0.0, 32.0))
# Lower Luer-shoulder stop lip at s = -2.5..0.0 mm (supports syringe Luer shoulder axially)
stop_lip = to_syr_fm(box_fm(-8.0, 8.0, -8.2, 5.5, -2.5, 0.0))
arm = arm.union(cradle_blk).union(stop_lip)
# Bridge cheeks cleanly into cradle
arm = arm.union(box_fz(-12.5, -6.5, -35.0, -24.0, 22.0, 34.0)).union(
    box_fz(6.5, 12.5, -35.0, -24.0, 22.0, 34.0)
)
# Cut syringe barrel bore (Ø11.25 mm) and Luer neck slot (Ø8.2 mm U-slot open toward +Y)
syr_bore_cut = to_syr_fm(cyl_z_fm(0.0, 0.0, -0.1, 40.0, P.SYR_OD + 0.15))
luer_slot_cut = to_syr_fm(cyl_z_fm(0.0, 0.0, -4.0, 0.5, 8.2)).union(
    to_syr_fm(box_fm(-4.1, 4.1, 0.0, 8.0, -4.0, 0.5))
)
arm = arm.cut(syr_bore_cut).cut(luer_slot_cut)
# Trim anything encroaching on DCK-BAR (y < -39.5 below z = 41.5)
arm = arm.cut(box_fz(-20.0, 20.0, -50.0, -39.2, 10.0, 42.0))
# Slender needle-support finger from lower cradle underside forward to y = -6.0, z = 7.2 (registers bent 32G cannula)
finger_root = box_fz(-2.5, 2.5, -26.0, -20.0, 7.0, 20.0)
finger_bar = box_fz(-2.0, 2.0, -24.0, -6.0, 6.8, 9.6)
# Small V-notch at tip of finger for the needle cannula
arm = arm.union(finger_root).union(finger_bar)
# Keep Luer hub clear of finger_root
hub_clear_cut = to_syr_fm(cyl_z_fm(0.0, 0.0, -P.LUER_HUB_LEN - 0.5, 0.0, P.LUER_HUB_OD + 1.2))
arm = arm.cut(hub_clear_cut)
# Mounting holes in T3D-ARM cheeks (2 x M3 tap + 2 x Ø2 dowel)
for sx in (-9.5, 9.5):
    arm = arm.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 10.0, P.BPL_Z0_FZ + 0.05, 2.5))
for sx in (-13.0, 13.0):
    arm = arm.cut(cyl_z_fz(sx, -35.5, P.BPL_Z0_FZ - 6.0, P.BPL_Z0_FZ + 0.05, 2.0))

# ==================================================================== 5. T3D-CLM (quick-release C-clamp bridge, 6061-T6, Carvera)
# Clamps syringe barrel at s = 12..22 mm from +Y side with 1 x M3 thumbscrew (+X) and 1 x Ø2 pin (-X)
clm = to_syr_fm(box_fm(-12.5, 12.5, 0.5, 8.0, 12.0, 22.0)).cut(syr_bore_cut)
# Thumbscrew boss on +X side of clamp (stylized M3 knurled head)
thumbscrew = to_syr_fm(
    cq.Workplane("YZ").circle(4.0).extrude(6.0).translate((12.5, 4.2, 17.0))
)

# ==================================================================== 6. 3 cc Syringe, Air Cap, Luer Hub, Bent 32G Needle, Pneumatic Jumper
# Syringe barrel (Ø11.1 x 73 mm) + finger flange (Ø22 x 1.6 mm)
syr_barrel = to_syr_fm(cyl_z_fm(0.0, 0.0, 0.0, P.SYR_LEN, P.SYR_OD)).union(
    to_syr_fm(cyl_z_fm(0.0, 0.0, P.SYR_LEN - P.SYR_FLANGE_T, P.SYR_LEN, P.SYR_FLANGE_D))
)
# Air adapter cap (twist-lock on top of syringe flange, s = 73..85 mm)
air_cap = to_syr_fm(cyl_z_fm(0.0, 0.0, P.SYR_LEN, P.SYR_LEN + P.CAP_LEN, P.CAP_OD))
# Luer-lock PP needle hub (s = -14..0 mm)
luer_hub = to_syr_fm(cyl_z_fm(0.0, 0.0, -P.LUER_HUB_LEN, 0.0, P.LUER_HUB_OD))

# Bent 32G stainless blunt cannula: 2 clean 4-sided planar prisms (24 faces total -> ultra-lean GLB!)
tilt = math.radians(P.SYR_TILT_DEG)
hub_exit_fz = (0.0, P.SYR_NOSE_FZ[1] + P.LUER_HUB_LEN * math.sin(tilt), P.SYR_NOSE_FZ[2] - P.LUER_HUB_LEN * math.cos(tilt))
bend_fz = (0.0, 0.0, P.NEEDLE_VERT_LEN)
tip_fz = (0.0, 0.0, 0.0)
p_hub = cq.Vector(*fz_to_fm(*hub_exit_fz))
p_bend = cq.Vector(*fz_to_fm(*bend_fz))
p_tip = cq.Vector(*fz_to_fm(*tip_fz))
v_ang = p_bend - p_hub
L_ang = v_ang.Length
od_n = P.NEEDLE_GAUGES[P.NEEDLE_NOM_GAUGE][1]  # 0.235 mm (drawn 0.35 mm visual width for visibility in renders)
n_vis = 0.35
leg_ang = cq.Workplane(cq.Plane(origin=p_hub, normal=v_ang.normalized())).rect(n_vis, n_vis).extrude(L_ang)
leg_vert = box_fz(-n_vis / 2, n_vis / 2, -n_vis / 2, n_vis / 2, 0.0, P.NEEDLE_VERT_LEN)
needle_comp = cq.Compound.makeCompound([leg_ang.val(), leg_vert.val()])

# M5 push-in 90 deg elbow at U2 (top of T3D-BPL) + lean segmented 4 mm OD PU air jumper to air_cap
elbow = cyl_z_fz(u2x, u2y, P.BPL_Z1_FZ, P.BPL_Z1_FZ + 10.0, 8.0).union(
    box_fz(u2x - 4.0, u2x + 4.0, u2y - 4.0, u2y + 8.0, P.BPL_Z1_FZ + 4.0, P.BPL_Z1_FZ + 10.0)
)
cap_top_fz = syr_pt_fz(P.SYR_LEN + P.CAP_LEN)
# Clean 2-segment polygonal 4 mm PU tube (8-sided prisms -> low triangle count, zero NURBS bloat!)
p_t0 = cq.Vector(*fz_to_fm(u2x, u2y + 6.0, P.BPL_Z1_FZ + 7.0))
p_t1 = cq.Vector(*fz_to_fm(u2x, cap_top_fz[1], cap_top_fz[2] - 2.0))
p_t2 = cq.Vector(*fz_to_fm(0.0, cap_top_fz[1], cap_top_fz[2] - 2.0))
v1 = p_t1 - p_t0
v2 = p_t2 - p_t1
tube_s1 = cq.Workplane(cq.Plane(origin=p_t0, normal=v1.normalized())).polygon(8, 4.0).extrude(v1.Length)
tube_s2 = cq.Workplane(cq.Plane(origin=p_t1, normal=v2.normalized())).polygon(8, 4.0).extrude(v2.Length)
pu_tube = cq.Compound.makeCompound([tube_s1.val(), tube_s2.val()])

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

# ==================================================================== 8. T3D-CAP (removable PETG needle guard cap, print-ad5m)
cap = box_fz(-5.0, 5.0, -16.0, 3.0, -2.0, 9.5).cut(box_fz(-3.2, 3.2, -16.1, 1.2, -0.2, 8.0))

# ==================================================================== 9. Export individual made parts & operational assembly
made_parts = {
    "T3D-BPL": (bpl, "6061"),
    "T3D-ADB": (adb, "6061"),
    "T3D-ARM": (arm, "6061"),
    "T3D-CLM": (clm, "6061"),
    "T3D-CAP": (cap, "PETG"),
}
for name, (wp, _) in made_parts.items():
    cq.exporters.export(wp.val(), str(HERE / f"{name}.step"))

asm_parts = [
    ("T3D-BPL", bpl.val(), "6061"),
    ("T3D-ADB", adb.val(), "6061"),
    ("T3D-ARM", arm.val(), "6061"),
    ("T3D-CLM", clm.val(), "6061"),
    ("T3D-THUMBSCREW", thumbscrew.val(), "steel"),
    ("ATC-TP", atc_tp.val(), "6061"),
    ("RCK-M05", rck_m05, "6061"),
    ("RCK-C03_target", rck_target.val(), "steel"),
    ("T3D-PAD12", pad12.val(), "FR4"),
    ("T3D-MAG", mag_preload.val(), "NdFeB"),
    ("T3D-BALLS", balls_comp, "steel"),
    ("T3D-SYR", syr_barrel.val(), "PP"),
    ("T3D-AIRCAP", air_cap.val(), "PP"),
    ("T3D-HUB", luer_hub.val(), "PP"),
    ("T3D-NEEDLE", needle_comp, "steel"),
    ("T3D-ELBOW", elbow.val(), "brass"),
    ("T3D-TUBE", pu_tube, "PU"),
]

asm = cq.Assembly(name="PRS-T3D")
for name, shp, _ in asm_parts:
    asm.add(shp, name=name)
export_step = EXPORT / "PRS-T3D.step"
asm.export(str(export_step))

# ==================================================================== 10. Mass, CG, Envelope & Exact BRep Collision Checks
print("PRS-T3D CAD Report (generated by t3d_cad.py; do not edit by hand)")
print("=" * 78)
print(f"{'Part':<20} {'Mat':<9} {'BBox X x Y x Z [mm]':<26} {'Vol mm3':>10} {'Mass g':>8}")
m_total = 0.0
mx = my = mz = 0.0
for name, shp, mat in asm_parts:
    bb = shp.BoundingBox()
    vol = shp.Volume()
    # Hollow syringe barrel + 1.5 cc H20E epoxy paste: actual filled 3 cc syringe mass = 2.8 g PP + 3.9 g H20E = 6.7 g
    if name == "T3D-SYR":
        m = 6.70
    elif name == "T3D-AIRCAP":
        m = 3.20
    elif name == "T3D-HUB":
        m = 0.60
    elif name == "T3D-ELBOW":
        m = 4.50
    elif name == "T3D-TUBE":
        m = 1.10
    else:
        m = vol * P.RHO[mat]
    com = cq.Shape.centerOfMass(shp)
    m_total += m
    mx += m * com.x
    my += m * com.y
    mz += m * com.z
    print(f"{name:<20} {mat:<9} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}      {vol:10.1f} {m:8.2f}")

# Add fasteners/dowels allowance (5.0 g near Fm (0, 50, -10))
m_fast = 5.0
m_total_all = m_total + m_fast
cg_x = (mx + m_fast * 0.0) / m_total_all
cg_y = (my + m_fast * 50.0) / m_total_all
cg_z = (mz + m_fast * (-10.0)) / m_total_all
cap_bb = cap.val().BoundingBox()
cap_m = cap.val().Volume() * P.RHO["PETG"]

print(f"{'Fasteners/dowels':<20} {'A2 SS':<9} {'(allowance)':<26} {'-':>10} {m_fast:8.2f}")
print("-" * 78)
print(f"TOTAL operational mass (incl. 1.5 cc H20E): {m_total_all:.2f} g  (<= 250 g -> {'MET' if m_total_all <= 250 else 'FAIL'})")
print(f"T3D-CAP mass (removed before docking):      {cap_m:.2f} g  (bbox {cap_bb.xlen:.1f} x {cap_bb.ylen:.1f} x {cap_bb.zlen:.1f} mm)")
print(f"Operational CG in Fm:                       ({cg_x:+.2f}, {cg_y:+.2f}, {cg_z:+.2f}) mm  (y_Fm <= 65 -> {'MET' if cg_y <= 65 else 'FAIL'})")

all_comp = cq.Compound.makeCompound([shp for _, shp, _ in asm_parts])
bb_fm = all_comp.BoundingBox()
print(f"Assembly Fm bbox:  x[{bb_fm.xmin:.2f}, {bb_fm.xmax:.2f}] y[{bb_fm.ymin:.2f}, {bb_fm.ymax:.2f}] z[{bb_fm.zmin:.2f}, {bb_fm.zmax:.2f}]")

# Compute bench-frame envelope when parked in ARM-RCK slot 3: pos (485, 675, 306.18), yaw -120 deg
# Rotation -120 deg about Z: x_b = 485 + x*cos(-120) - y*sin(-120), y_b = 675 + x*sin(-120) + y*cos(-120)
th = math.radians(-120.0)
c_t, s_t = math.cos(th), math.sin(th)
corners_b = []
for x in (bb_fm.xmin, bb_fm.xmax):
    for y in (bb_fm.ymin, bb_fm.ymax):
        for z in (bb_fm.zmin, bb_fm.zmax):
            corners_b.append((485.0 + x * c_t - y * s_t, 675.0 + x * s_t + y * c_t, 306.18 + z))
b_min = [min(p[i] for p in corners_b) for i in range(3)]
b_max = [max(p[i] for p in corners_b) for i in range(3)]
print(f"Rack slot 3 bench envelope: min=[{b_min[0]:.2f}, {b_min[1]:.2f}, {b_min[2]:.2f}], max=[{b_max[0]:.2f}, {b_max[1]:.2f}, {b_max[2]:.2f}]")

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
                if "conn12" in dname and tname in ("T3D-PAD12", "T3D-BPL"):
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

# (c) Parked in ARM-RCK slot 3 (485, 675, deck z=120), yaw -120 deg
rck_parts = R.read_step(REPO / "stations/arm-station/units/tool-rack/02-design/cad/export/ARM-RCK.step")
rck_named = [(p.name, cq.Shape.cast(p.shape)) for p in rck_parts]
for dz, lbl in ((0.0, "seated (dz=0)"), (5.0, "lift +5 mm"), (30.0, "lift +30 mm")):
    loc = cq.Location(cq.Vector(485.0, 675.0, 120.0 + dz), cq.Vector(0, 0, 1), -120.0)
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
    print(f"  ARM-RCK slot 3 {lbl:<17}: {len(bad_r)} hits")
    for b in bad_r:
        print(f"    COLLISION: {b[0]} vs {b[1]} = {b[2]:.2f} mm3")
