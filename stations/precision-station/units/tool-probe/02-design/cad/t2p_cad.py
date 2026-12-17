#!/usr/bin/env python3
"""PRS-T2P probe tool (16-needle probe card): parametric CadQuery CAD, exports, and BRep collision checks.

Run:
    TMPDIR=$(pwd)/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/precision-station/units/tool-probe/02-design/cad/t2p_cad.py \
        > stations/precision-station/units/tool-probe/02-design/cad/t2p_cad_output.txt

Local export frame Fm (= ARM-ATC tool-plate frame):
  Origin = interface T on the ATC-TP plate axis (top of lapped pads).
  +Z up (toward arm master), +Y toward dock centre C (0, +60) and optical axis OA (0, +120).
  Docked in PRS-HW (Fz): translate Fm by (0, -120.0, +49.5).
  Parked in ARM-RCK slot 2: position [290.0, 310.0, 306.18], rotation [0, 0, -90].
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(HERE.parent / "calcs"))
sys.path.insert(0, str(REPO / "tools"))
import t2p_params as P  # noqa: E402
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
cx, cy = P.DOCK_C_FZ  # (0, -60) in Fz -> (0, +60) in Fm
rb = P.BALL_CIRCLE_D / 2.0
balls_fz = [(cx + rb * math.cos(math.radians(a)), cy + rb * math.sin(math.radians(a)), P.BALL_Z_FZ) for a in P.BALL_AZ_FZ]

p12x, p12y = cx + P.PAD12_REL[0], cy + P.PAD12_REL[1]
p20x, p20y = cx + P.PAD20_REL[0], cy + P.PAD20_REL[1]
col_y0, col_y1 = P.ARM_COL_Y_FZ  # (-38, -32)
col_ym = 0.5 * (col_y0 + col_y1)

# ==================================================================== 2. T2P-BPL (ball plate, 6061-T6, Carvera)
bpl = box_fz(-P.BPL_HALF, P.BPL_HALF, cy - P.BPL_HALF, cy + P.BPL_HALF, P.BPL_Z0_FZ, P.BPL_Z1_FZ)
for (bx, by, bz) in balls_fz:
    bpl = bpl.cut(cyl_z_fz(bx, by, P.BPL_Z0_FZ - 0.05, bz + P.BALL_D / 2.0 + 0.2, 5.98))
# Preload magnet pocket (N52 Ø12 x 2)
bpl = bpl.cut(cyl_z_fz(cx, cy, P.BPL_Z0_FZ - 0.05, P.BPL_Z0_FZ + P.MAG_T + 0.05, P.MAG_D + 0.15))
# 12-pin pad PCB pocket (flush with BPL_Z0)
w12, h12, t12 = P.PAD12_SIZE
bpl = bpl.cut(box_fz(p12x - w12 / 2 - 0.1, p12x + w12 / 2 + 0.1, p12y - h12 / 2 - 0.1, p12y + h12 / 2 + 0.1,
                     P.BPL_Z0_FZ - 0.05, P.BPL_Z0_FZ + t12 + 0.05))
# 20-pin probe pad PCB shallow pocket (0.40 mm deep so 1.60 mm PCB protrudes 1.20 mm below BPL_Z0)
w20, h20, t20 = P.PAD20_SIZE
p20_z0 = P.BPL_Z0_FZ - P.PAD20_PROTRUDE  # 38.264
p20_z1 = p20_z0 + t20                    # 39.864
bpl = bpl.cut(box_fz(p20x - w20 / 2 - 0.1, p20x + w20 / 2 + 0.1, p20y - h20 / 2 - 0.1, p20y + h20 / 2 + 0.1,
                     P.BPL_Z0_FZ - 0.05, p20_z1 + 0.05))
# FFC slot through ball plate above 20-pin PCB top (+Y end of PAD20)
bpl = bpl.cut(box_fz(p20x - 2.0, p20x + 2.0, p20y + h20 / 2 - 8.0, p20y + h20 / 2 + 2.0,
                     P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05))
# 2 x M3 clearance + 2 x Ø2 dowel holes for T2P-ARM column at y = -35
for sx in (-6.5, 6.5):
    bpl = bpl.cut(cyl_z_fz(sx, col_ym, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 3.2))
for sx in (-3.0, 3.0):
    bpl = bpl.cut(cyl_z_fz(sx, col_ym, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 2.0))
# Front tongue slot for T2P-ADB (x [-7.1, 7.1], y [-88, -82], z [41.5, 45.5]) + 2 x M3 clearance
bpl = bpl.cut(box_fz(-7.1, 7.1, cy - P.BPL_HALF - 0.1, cy - P.BPL_HALF + 6.0, 41.45, P.BPL_Z1_FZ + 0.1))
for sx in (-3.5, 3.5):
    bpl = bpl.cut(cyl_z_fz(sx, cy - P.BPL_HALF + 3.0, P.BPL_Z0_FZ - 0.05, P.BPL_Z1_FZ + 0.05, 3.2))
# Top lightening pockets (avoiding balls, magnet, PAD12, PAD20, FFC slot, and bolt webs)
bpl = bpl.cut(box_fz(-12.0, 6.0, cy - 12.0, cy + 16.0, P.BPL_Z1_FZ - 2.5, P.BPL_Z1_FZ + 0.05))

# ==================================================================== 3. T2P-ADB (ICD-04 / RCK-M05 adapter bracket, 6061-T6, Carvera)
# Connects ATC-TP + RCK-M05 (at Fm (0,0)) to T2P-BPL front face (at Fm y = 32, Fz y = -88).
# Lower pad under RCK-M05: Fm z = -14.8..-10.8, x [-19, 19], y [-19, 18.5] (1.5 mm clear of DCK-BAR at Fm y=20,
# and corners chamfered within r = 25.5 < 31.0 yoke bore!).
adb_pad = (
    cq.Workplane("XY")
    .rect(38.0, 37.5)
    .extrude(4.0)
    .edges("|Z")
    .chamfer(4.5)
    .translate((0.0, -0.25, -14.8))
)
# Twin outer riser lugs clear of RCK-M05 Ø48 disc (r = 24 mm): at x = ±(16.5..22.5), y = 18.5..24.8, rising from z=-14.8 to -4.3
# Wait: at x = 19, RCK-M05 circle r=24 has y = sqrt(24^2 - 19^2) = 14.66 mm!
# So at x = ±(18.5..24.5), y = 18.5..25.5 is COMPLETELY outside RCK-M05 (r >= sqrt(18.5^2 + 18.5^2) = 26.16 > 24.0)!
# AND y >= 18.5 is clear of ARM-RCK yoke (YOKE_D_YMAX = 18.5)!
# AND at y = 18.5..25.5, z starts at -10.8 (above DCK-BAR top z = -12.8 by 2.0 mm!) and connects to the lower pad at y = 16.5..18.5!
adb = adb_pad
for sx in (-1, 1):
    # Connector tab from lower pad (y = 14..18.5, z = -14.8..-10.8) out to x = ±24.0
    adb = adb.union(box_fm(min(sx * 14.0, sx * 24.0), max(sx * 14.0, sx * 24.0), 14.0, 18.5, -14.8, -10.8))
    # Vertical riser outside RCK-M05 Ø48 (r >= 24.5 mm!) at x = ±(19.0..24.0), y = 16.5..24.8, z = -10.8..-4.3
    adb = adb.union(box_fm(min(sx * 19.0, sx * 24.0), max(sx * 19.0, sx * 24.0), 16.5, 25.0, -10.8, -4.3))
    # Horizontal bridge from riser (x = ±19..24) inward to central tongue (x = ±7) at y = 24.8..29.8, z = -8.0..-4.3
    # (between RCK-M05 y=24.0 and T2P-BPL y=32.0, completely above DCK-BAR posts at z=-8.0 = Fz 41.5!)
    adb = adb.union(box_fm(min(sx * 7.0, sx * 24.0), max(sx * 7.0, sx * 24.0), 24.8, 29.8, -8.0, -4.3))
# Central tongue into T2P-BPL front slot: x [-7, 7], y [24.8, 38.0], z [-8.0, -4.3] (Fz z = 41.5..45.2)
adb = adb.union(box_fm(-7.0, 7.0, 24.8, 38.0, -8.0, -4.3))
# Holes in T2P-ADB: 4 x M3 clearance on 30 mm square (through RCK-M05 into ATC-TP) + central Ø14 wire bore + 2 x M3 tap at tongue
for sx in (-15.0, 15.0):
    for sy in (-15.0, 15.0):
        adb = adb.cut(cyl_z_fm(sx, sy, -15.0, -10.5, 3.2))
adb = adb.cut(cyl_z_fm(0.0, 0.0, -15.0, -10.5, 14.0))
for sx in (-3.5, 3.5):
    adb = adb.cut(cyl_z_fm(sx, 35.0, -8.2, -4.1, 2.5))

# ==================================================================== 4. T2P-ARM (carrier arm + tilted PCB cradle, 6061-T6, Carvera)
# Column behind DCK-BAR (Fz y = -38..-32, x = -11..11, z = 9.0..39.464)
arm = box_fz(P.ARM_COL_X[0], P.ARM_COL_X[1], col_y0, col_y1, 9.0, P.BPL_Z0_FZ)
# Stiff forward spine (Fz y = -35..-17, x = -8..8, z = 9.0..18.0)
arm = arm.union(box_fz(-P.ARM_SPINE_W / 2.0, P.ARM_SPINE_W / 2.0, -35.0, -17.0, 9.0, 18.0))
# Tilted PCB cradle at CARD_TILT_DEG = 13 deg:
# Probe-card PCB sits on the underside of the cradle (or top of a step) so its top face mates cleanly against the cradle.
# Let's define the tilted PCB coordinate system (u = X, v = along PCB toward -Y/+Z, w = normal to PCB +Z/+Y):
tilt = math.radians(P.CARD_TILT_DEG)
# Anchor point: PCB front-bottom edge at Fz (0, PCB_FRONT_Y_FZ = -6.5, PCB_FRONT_Z_FZ = 2.8)
# Along PCB toward rear (-Y, +Z): dir_v = (0, -cos(tilt), +sin(tilt))
# Normal upward (+Y, +Z): dir_w = (0, +sin(tilt), +cos(tilt))
pcb_origin_fm = fz_to_fm(0.0, P.PCB_FRONT_Y_FZ, P.PCB_FRONT_Z_FZ)
# Create tilted PCB cradle block directly above the rear half of the PCB (v = 11.0..26.0 mm, w = PCB_T..PCB_T+4.5 mm)
cradle_local = box_fm(-P.PCB_W_X / 2.0, P.PCB_W_X / 2.0, -26.0, -11.0, P.PCB_T, P.PCB_T + 4.5)
cradle = cradle_local.rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)
arm = arm.union(cradle)
# Smooth gusset connecting spine (Fz y=-22..-16, z=9..18) to cradle top
arm = arm.union(box_fz(-8.0, 8.0, -24.0, -17.0, 7.5, 11.5))
# Cut away any material below the tilted PCB top plane so PCB seats cleanly
pcb_cut_local = box_fm(-P.PCB_W_X / 2.0 - 1.0, P.PCB_W_X / 2.0 + 1.0, -28.0, 2.0, -5.0, P.PCB_T)
pcb_cut = pcb_cut_local.rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)
arm = arm.cut(pcb_cut)
# Holes in T2P-ARM: 2 x M3 tap + 2 x Ø2 dowel at column top; 2 x M2.5 tap + 2 x Ø2 dowel in tilted cradle
for sx in (-6.5, 6.5):
    arm = arm.cut(cyl_z_fz(sx, col_ym, P.BPL_Z0_FZ - 10.0, P.BPL_Z0_FZ + 0.05, 2.5))
for sx in (-3.0, 3.0):
    arm = arm.cut(cyl_z_fz(sx, col_ym, P.BPL_Z0_FZ - 6.0, P.BPL_Z0_FZ + 0.05, 2.0))
for sx in (-10.0, 10.0):
    h_tap = cyl_z_fm(sx, -18.5, P.PCB_T - 0.2, P.PCB_T + 5.0, 2.05).rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)
    arm = arm.cut(h_tap)
for sx in (-6.0, 6.0):
    h_dwl = cyl_z_fm(sx, -22.5, P.PCB_T - 0.2, P.PCB_T + 4.0, 2.0).rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)
    arm = arm.cut(h_dwl)

# ==================================================================== 5. T2P-PCB (4-layer FR4 ENIG probe card, jlcpcb) & 16 tungsten needles
pcb_local = box_fm(-P.PCB_W_X / 2.0, P.PCB_W_X / 2.0, -P.PCB_L_Y, 0.0, 0.0, P.PCB_T)
# 2 x M2.5 mounting holes + 2 x Ø2 dowel holes
for sx in (-10.0, 10.0):
    pcb_local = pcb_local.cut(cyl_z_fm(sx, -18.5, -0.1, P.PCB_T + 0.1, 2.7))
for sx in (-6.0, 6.0):
    pcb_local = pcb_local.cut(cyl_z_fm(sx, -22.5, -0.1, P.PCB_T + 0.1, 2.0))
t2p_pcb = pcb_local.rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)

# ZIF connector (20-pin 0.5 mm pitch, ~14 x 5 x 2 mm) on underside/rear of PCB
zif_pcb = box_fm(-7.0, 7.0, -24.5, -19.5, -2.0, 0.0).rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)

# Epoxy support ridge along front edge of PCB underside (supports the 16 needles)
epx_local = box_fm(-6.0, 6.0, -3.0, 0.2, -0.8, 0.0)
t2p_epx = epx_local.rotate((0, 0, 0), (1, 0, 0), -P.CARD_TILT_DEG).translate(pcb_origin_fm)

# 16 Tungsten cantilever needles (2 rows x 8 cols, 300 um X/Y pitch, centroid at OA = Fz (0, 0, 0))
# Modeled as realistic tapered cantilevers + vertical tip stubs landing at exact DFT pad coordinates
needle_solids = []
for r_idx in range(P.N_ROWS):
    y_tip_fz = (-0.5 + r_idx) * P.PITCH_Y  # -0.15 mm (Row A), +0.15 mm (Row B)
    z_tier_off = 0.0 if r_idx == 0 else 0.45  # Row B sits 0.45 mm higher at epoxy ring
    for c_idx in range(P.N_COLS):
        x_tip_fz = (-3.5 + c_idx) * P.PITCH_X  # -1.05 .. +1.05 mm
        # Tip stub: vertical from z = 0 to z = NEEDLE_H_TIP
        tip_bot = fz_to_fm(x_tip_fz, y_tip_fz, 0.0)
        tip_bend = fz_to_fm(x_tip_fz, y_tip_fz, P.NEEDLE_H_TIP)
        # Solder end on PCB underside fanning out from 0.30 mm pitch to 1.25 mm pitch
        x_root_fz = (-3.5 + c_idx) * 1.25 + (0.30 if r_idx == 1 else -0.30)
        y_root_fz = P.PCB_FRONT_Y_FZ - (2.5 if r_idx == 0 else 5.5)
        z_root_fz = P.PCB_FRONT_Z_FZ + abs(y_root_fz - P.PCB_FRONT_Y_FZ) * math.tan(tilt) - 0.3 + z_tier_off * 0.2
        root_fm = fz_to_fm(x_root_fz, y_root_fz, z_root_fz)

        # Build vertical stub (cylinder Ø0.08 -> Ø0.02 cone at bottom)
        stub = (
            cq.Workplane("XY")
            .circle(0.015)
            .workplane(offset=P.NEEDLE_H_TIP)
            .circle(0.045)
            .loft()
            .translate(tip_bot)
        )
        # Build cantilever beam from root_fm to tip_bend along vector
        vx, vy, vz = tip_bend[0] - root_fm[0], tip_bend[1] - root_fm[1], tip_bend[2] - root_fm[2]
        L_beam = math.sqrt(vx * vx + vy * vy + vz * vz)
        # Sweep a cylinder/cone along wire using CQ Plane
        p_start = cq.Vector(*root_fm)
        p_dir = cq.Vector(vx / L_beam, vy / L_beam, vz / L_beam)
        beam = (
            cq.Workplane(cq.Plane(origin=p_start, normal=p_dir))
            .circle(P.NEEDLE_D_SHANK / 2.0)
            .workplane(offset=L_beam)
            .circle(P.NEEDLE_D_TIP_END / 2.0)
            .loft()
        )
        needle_solids.append(stub.val())
        needle_solids.append(beam.val())
needles_comp = cq.Compound.makeCompound(needle_solids)

# ==================================================================== 6. Bought / interface parts (ATC-TP, RCK-M05, PCBs, balls, magnet, FFC)
# ATC-TP (simplified from atc_params.py: Ø50 x 4 mm at Fm z = -4.3..-0.3 + 3 lugs + 3 pads to z=0)
atc_tp = cyl_z_fm(0.0, 0.0, -4.3, -0.3, 50.0)
for ang in (30.0, 150.0, 270.0):
    rad = math.radians(ang)
    lug = box_fm(-4.5, 4.5, 24.0, 28.0, -2.8, -0.3).rotate((0, 0, 0), (0, 0, 1), ang - 90.0)
    atc_tp = atc_tp.union(lug)
    atc_tp = atc_tp.union(cyl_z_fm(21.0 * math.cos(rad), 21.0 * math.sin(rad), -0.3, 0.0, 6.0))
for ang in (90.0, 210.0, 330.0):
    slot = box_fm(-2.0, 2.0, 16.0, 26.0, -4.4, 0.1).rotate((0, 0, 0), (0, 0, 1), ang - 90.0)
    atc_tp = atc_tp.cut(slot)

# RCK-M05 rack collar imported directly from ARM-RCK
rck_m05 = cq.importers.importStep(str(REPO / "stations/arm-station/units/tool-rack/02-design/cad/ARM-RCK-M05_rack_collar_Fm.step")).val()
rck_target = cyl_z_fm(0.0, -51.0, -10.8, -8.8, 10.0)

# Contact pad PCBs, preload magnet, balls, FFC ribbon
pad12 = box_fz(p12x - w12 / 2, p12x + w12 / 2, p12y - h12 / 2, p12y + h12 / 2, P.BPL_Z0_FZ, P.BPL_Z0_FZ + t12)
pad20 = box_fz(p20x - w20 / 2, p20x + w20 / 2, p20y - h20 / 2, p20y + h20 / 2, p20_z0, p20_z1)
mag_preload = cyl_z_fz(cx, cy, P.BPL_Z0_FZ, P.BPL_Z0_FZ + P.MAG_T, P.MAG_D)
balls_comp = cq.Compound.makeCompound([sphere_fz(bx, by, bz, P.BALL_D).val() for (bx, by, bz) in balls_fz])
# 20-pin FFC ribbon (stylized flexible jumper along spine from PAD20 slot down to T2P-PCB ZIF)
ffc = (
    box_fz(p20x - 1.5, p20x + 1.5, -56.0, -35.0, P.BPL_Z1_FZ + 0.1, P.BPL_Z1_FZ + 0.4)
    .union(box_fz(p20x - 1.5, p20x + 1.5, -35.0, -34.7, 14.0, P.BPL_Z1_FZ + 0.4))
    .union(box_fz(-5.0, p20x + 1.5, -34.7, -34.4, 14.0, 17.0))
)

# ==================================================================== 7. T2P-CAP (removable PETG needle guard cap, print-ad5m)
cap = (
    box_fz(-10.0, 10.0, -10.0, 4.0, -2.5, 6.5)
    .cut(box_fz(-8.2, 8.2, -10.1, 2.2, -0.7, 5.2))
)

# ==================================================================== 8. Export individual made parts & operational assembly
made_parts = {
    "T2P-BPL": (bpl, "6061"),
    "T2P-ADB": (adb, "6061"),
    "T2P-ARM": (arm, "6061"),
    "T2P-CAP": (cap, "PETG"),
}
for name, (wp, _) in made_parts.items():
    cq.exporters.export(wp.val(), str(HERE / f"{name}.step"))

asm_parts = [
    ("T2P-BPL", bpl.val(), "6061"),
    ("T2P-ADB", adb.val(), "6061"),
    ("T2P-ARM", arm.val(), "6061"),
    ("ATC-TP", atc_tp.val(), "6061"),
    ("RCK-M05", rck_m05, "6061"),
    ("RCK-C03_target", rck_target.val(), "steel"),
    ("T2P-PCB", t2p_pcb.val(), "FR4"),
    ("T2P-ZIF", zif_pcb.val(), "PETG"),
    ("T2P-EPX", t2p_epx.val(), "epoxy"),
    ("T2P-NEEDLES", needles_comp, "tungsten"),
    ("T2P-PAD12", pad12.val(), "FR4"),
    ("T2P-PAD20", pad20.val(), "FR4"),
    ("T2P-FFC", ffc.val(), "PETG"),
    ("T2P-MAG", mag_preload.val(), "NdFeB"),
    ("T2P-BALLS", balls_comp, "steel"),
]

asm = cq.Assembly(name="PRS-T2P")
for name, shp, _ in asm_parts:
    asm.add(shp, name=name)
export_step = EXPORT / "PRS-T2P.step"
asm.export(str(export_step))

# ==================================================================== 9. Mass, CG, Envelope & BRep Collision Report
print("PRS-T2P CAD Report (generated by t2p_cad.py; do not edit by hand)")
print("=" * 78)
print(f"{'Part':<20} {'Mat':<9} {'BBox X x Y x Z [mm]':<26} {'Vol mm3':>10} {'Mass g':>8}")
m_total = 0.0
mx = my = mz = 0.0
for name, shp, mat in asm_parts:
    bb = shp.BoundingBox()
    vol = shp.Volume()
    m = vol * P.RHO[mat]
    com = cq.Shape.centerOfMass(shp)
    m_total += m
    mx += m * com.x
    my += m * com.y
    mz += m * com.z
    print(f"{name:<20} {mat:<9} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}      {vol:10.1f} {m:8.2f}")

# Add fasteners allowance (6 g at CG near Fm (0, 55, -10))
m_fast = 6.0
m_total_all = m_total + m_fast
cg_x = (mx + m_fast * 0.0) / m_total_all
cg_y = (my + m_fast * 55.0) / m_total_all
cg_z = (mz + m_fast * (-10.0)) / m_total_all
cap_bb = cap.val().BoundingBox()
cap_m = cap.val().Volume() * P.RHO["PETG"]

print(f"{'Fasteners/dowels':<20} {'A2 SS':<9} {'(allowance)':<26} {'-':>10} {m_fast:8.2f}")
print("-" * 78)
print(f"TOTAL operational mass (excl. T2P-CAP): {m_total_all:.2f} g  (<= 250 g -> {'MET' if m_total_all <= 250 else 'FAIL'})")
print(f"T2P-CAP mass (removed before docking):  {cap_m:.2f} g  (bbox {cap_bb.xlen:.1f} x {cap_bb.ylen:.1f} x {cap_bb.zlen:.1f} mm)")
print(f"Operational CG in Fm:                   ({cg_x:+.2f}, {cg_y:+.2f}, {cg_z:+.2f}) mm  (y_Fm <= 65 -> {'MET' if cg_y <= 65 else 'FAIL'})")

all_comp = cq.Compound.makeCompound([shp for _, shp, _ in asm_parts])
bb_fm = all_comp.BoundingBox()
print(f"Assembly Fm bbox:  x[{bb_fm.xmin:.2f}, {bb_fm.xmax:.2f}] y[{bb_fm.ymin:.2f}, {bb_fm.ymax:.2f}] z[{bb_fm.zmin:.2f}, {bb_fm.zmax:.2f}]")

# Compute bench-frame envelope when parked in ARM-RCK slot 2: pos (290, 310, 306.18), yaw -90 deg
# Rotation -90 deg about Z: x_b = 290 + y_fm, y_b = 310 - x_fm, z_b = 306.18 + z_fm
b_xmin, b_xmax = 290.0 + bb_fm.ymin, 290.0 + bb_fm.ymax
b_ymin, b_ymax = 310.0 - bb_fm.xmax, 310.0 - bb_fm.xmin
b_zmin, b_zmax = 306.18 + bb_fm.zmin, 306.18 + bb_fm.zmax
print(f"Rack slot 2 bench envelope: min=[{b_xmin:.2f}, {b_ymin:.2f}, {b_zmin:.2f}], max=[{b_xmax:.2f}, {b_ymax:.2f}, {b_zmax:.2f}]")

# ==================================================================== 10. Exact BRep Collision Checks
print("\nBRep Collision Checks (OpenCascade boolean):")
# (a) Docked in PRS-DCK rev B (transform Fm -> Fz: translate (0, -120, +49.5))
dck_parts = R.read_step(REPO / "stations/precision-station/units/tool-dock/04-build/cad/PRS-DCK_revB_assembly.step")
dck_named = [(p.name, cq.Shape.cast(p.shape)) for p in dck_parts]

def check_dock(dx_fz: float, dz_fz: float, label: str) -> None:
    tx, ty, tz = dx_fz, P.ATC_TP_FZ[1], P.ATC_TP_FZ[2] + dz_fz
    bad = []
    pogo_hits = []
    for tname, tshp, _ in asm_parts:
        t_moved = tshp.moved(cq.Location(cq.Vector(tx, ty, tz)))
        for dname, dshp in dck_named:
            # fast bbox filter
            tb, db = t_moved.BoundingBox(), dshp.BoundingBox()
            if tb.xmax < db.xmin or tb.xmin > db.xmax or tb.ymax < db.ymin or tb.ymin > db.ymax or tb.zmax < db.zmin or tb.zmin > db.zmax:
                continue
            v = intersect_vol(t_moved, dshp)
            if v > 0.01:
                if dname in ("conn12", "conn20") and tname in ("T2P-PAD12", "T2P-PAD20"):
                    pogo_hits.append((tname, dname, v))
                else:
                    bad.append((tname, dname, v))
    print(f"  PRS-DCK rev B [{label}]: {len(bad)} unexpected hits" + (f" -> {bad}" if bad else " (PASS)") +
          (f"; intended pogo compression: {[(a, b, round(v, 2)) for a, b, v in pogo_hits]}" if pogo_hits else ""))

check_dock(0.0, 0.0, "seated")
check_dock(0.0, P.SLIDE_LIFT_Z, "lifted +4.5 mm")
check_dock(-17.0, P.SLIDE_LIFT_Z, "slide-in x=-17, z=+4.5")
check_dock(-34.0, P.SLIDE_LIFT_Z, "slide-in x=-34, z=+4.5")

# (b) PRS-OPT objective keep-out (barrel Ø36, z >= 32 in Fz; also check lifted +4.5 mm)
obj_ko = cq.Workplane("XY").circle(P.OBJ_BARREL_R + 1.0).extrude(55.0).translate((0.0, 0.0, P.OBJ_FRONT_Z - P.MIN_GAP_OBJ)).val()
for dz_fz, lab in ((0.0, "docked"), (P.SLIDE_LIFT_Z, "lifted +4.5 mm")):
    hits_obj = []
    for tname, tshp, _ in asm_parts:
        t_moved = tshp.moved(cq.Location(cq.Vector(0.0, P.ATC_TP_FZ[1], P.ATC_TP_FZ[2] + dz_fz)))
        v = intersect_vol(t_moved, obj_ko)
        if v > 1e-4:
            hits_obj.append((tname, round(v, 3)))
    print(f"  PRS-OPT keep-out (Ø36, z>=32) [{lab}]: {len(hits_obj)} hits" + (f" -> {hits_obj}" if hits_obj else " (PASS)"))

# (c) ARM-RCK slot 2 (pos (290, 310, 120) in deck frame D, yaw -90 deg)
rck_parts = R.read_step(REPO / "stations/arm-station/units/tool-rack/02-design/cad/export/ARM-RCK.step")
rck_named = [(p.name, cq.Shape.cast(p.shape)) for p in rck_parts]
for dz_rck, lab in ((0.0, "seated"), (5.0, "lift +5 mm"), (30.0, "lift +30 mm")):
    loc = cq.Location(cq.Vector(290.0, 310.0, 120.0 + dz_rck), cq.Vector(0, 0, 1), -90.0)
    bad_rck = []
    for tname, tshp, _ in asm_parts:
        t_moved = tshp.moved(loc)
        tb = t_moved.BoundingBox()
        for rname, rshp in rck_named:
            rb_ = rshp.BoundingBox()
            if tb.xmax < rb_.xmin or tb.xmin > rb_.xmax or tb.ymax < rb_.ymin or tb.ymin > rb_.ymax or tb.zmax < rb_.zmin or tb.zmin > rb_.zmax:
                continue
            v = intersect_vol(t_moved, rshp)
            if v > 0.05:
                bad_rck.append((tname, rname, round(v, 3)))
    print(f"  ARM-RCK slot 2 [{lab}]: {len(bad_rck)} hits" + (f" -> {bad_rck}" if bad_rck else " (PASS)"))

print(f"\nExported: {export_step.relative_to(REPO)} ({export_step.stat().st_size / 1024:.1f} KB)")
