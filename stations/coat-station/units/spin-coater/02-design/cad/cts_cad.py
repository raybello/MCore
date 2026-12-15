#!/usr/bin/env python3
"""CTS-SPN spin coater CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 cts_cad.py            # writes cad/*.step, cad/export/CTS-SPN.step, cad_report.json, prints sizes and masses

All dimensions come from ../calcs/cts_params.py. Every part is built in the station frame Fc (origin on the spindle
axis at the deck top, Z up; ADR-0018 "own local frame"), so the part STEPs, the assembly and the export share one
frame. Purchased parts are modelled as simplified envelopes and named "(COTS, simplified)".
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import cts_params as P  # noqa: E402

OUT = HERE
EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)

DENS = {"6061": 2.70, "PP": 0.905, "PEEK": 1.32, "316": 8.0, "HDPE": 0.95, "5052": 2.68, "PTFE": 2.2}  # g/cm3


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def tube(od, idd, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(od / 2).circle(idd / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def hull2d(pts):
    pts = sorted(set(pts))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def stadium(c1, r1, c2, r2, z0, z1, n=48):
    pts = [(round(c[0] + r * math.cos(2 * math.pi * k / n), 4), round(c[1] + r * math.sin(2 * math.pi * k / n), 4))
           for c, r in ((c1, r1), (c2, r2)) for k in range(n)]
    h = hull2d(pts)
    return cq.Workplane("XY").workplane(offset=z0).polyline(h).close().extrude(z1 - z0)


parts = {}      # name -> (workplane, material key or None for COTS, made: bool)


def add(name, wp, mat=None):
    parts[name] = (wp, mat)


# ---------------------------------------------------------------- M01 base plate (6061, 3 contact pads, ICD-01 type P)
B = P.BASE
base = box(B["x0"], B["x1"], B["y0"], B["y1"], B["pad"], B["pad"] + B["t"])
for (x, y) in ((-160, -60), (-160, 60), (75, 0)):
    base = base.union(cyl(14, 0, B["pad"], x, y))
# L1 Ø8 H7 hole, L2 slot toward L1 (grid holes, design.md 6), 3 x M6 clamp holes, exhaust and harness openings
L1, L2 = P.L1, P.L2
CLAMPS = P.CLAMPS
base = base.cut(cyl(8, 0, 10, *L1)).cut(box(L2[0] - 6, L2[0] + 6, L2[1] - 4, L2[1] + 4, 0, 10))
for c in CLAMPS:
    base = base.cut(cyl(6.6, 0, 10, *c))
base = base.cut(cyl(P.EXHAUST_D + 1, 0, 10, *(-20.0, 50.0)))
add("M01 base plate", base, "6061")
EXH_XY = (-20.0, 50.0)          # exhaust port (moved from cts_params EXHAUST_XY to clear the drive plate)

# ---------------------------------------------------------------- M02 drive plate (6061)
dp = box(-125, -75, -65, -15, *P.DRIVE_PLATE_Z).union(box(-75, 32, -35, 32, *P.DRIVE_PLATE_Z))
dp = dp.cut(cyl(P.DRIVE_PLATE_BORE, 30, 50)).cut(box(-104, -96, -44, -36, 30, 50).union(cyl(22, 30, 50, -100, -40)))
STANDOFFS = [(60 * math.cos(math.radians(a)), 60 * math.sin(math.radians(a))) for a in (75, 165, 285)]
dp = dp.cut(cyl(11, 30, 50, *STANDOFFS[1]))
HSCREWS = [(P.HOUSING_SCREW_PCD / 2 * math.cos(math.radians(a)), P.HOUSING_SCREW_PCD / 2 * math.sin(math.radians(a)))
           for a in P.HOUSING_SCREW_ANG]
for (x, y) in HSCREWS:                  # 4 x M3 tapped through (Ø2.5 tap drill) for the housing flange (PR #71)
    dp = dp.cut(cyl(P.M3_TAP, 30, 50, x, y))
add("M02 drive plate", dp, "6061")
for i, (x, y) in enumerate([(-120, -60), (-120, -20), (25, -30), (25, 27)]):
    add(f"C11 drive plate standoff {i + 1} (COTS, simplified)", cyl(8, B["pad"] + B["t"], P.DRIVE_PLATE_Z[0], x, y))

# ---------------------------------------------------------------- M03 bearing housing (6061)
h0, h1 = P.HOUSING_Z
hs = cyl(P.HOUSING_OD, h0 + 5, h1).union(cyl(60, h0, h0 + 5))
hs = hs.cut(cyl(12.5, h0 - 1, h1 + 1))
# Ø19 H7 seats open to both ends (were closed pockets 1 mm inside each end: not machinable, bearings could not be
# fitted), shoulders at z h0 + SEAT_DEPTH and h1 - SEAT_DEPTH, 0.5 x 45 entry chamfers; 4 x Ø3.4 flange holes (PR #71)
c = P.SEAT_CHAMFER
hs = hs.cut(cyl(P.BRG["D"], h0 - 0.01, h0 + P.SEAT_DEPTH)).cut(cyl(P.BRG["D"], h1 - P.SEAT_DEPTH, h1 + 0.01))
for z, sgn in ((h0, 1), (h1, -1)):
    cone = cq.Solid.makeCone(P.BRG["D"] / 2 + c + 0.01, P.BRG["D"] / 2 - 0.01, c + 0.02,
                             cq.Vector(0, 0, z - sgn * 0.01), cq.Vector(0, 0, sgn))
    hs = hs.cut(cq.Workplane().add(cone))
for (x, y) in HSCREWS:
    hs = hs.cut(cyl(P.HOUSING_SCREW_CLR, h0 - 1, h0 + 6, x, y))
add("M03 bearing housing", hs, "6061")
for i, zb in enumerate(P.BRG_Z):
    add(f"C05 bearing 61800-2Z {i + 1} (COTS, simplified)", tube(P.BRG["D"], P.BRG["d"], zb, zb + P.BRG["B"]))
for tag, (z0, z1) in (("upper", P.SLEEVE_UPPER), ("lower", P.SLEEVE_LOWER)):
    add(f"C21 spacer sleeve {tag} Ø12/10 x {z1 - z0:.0f} (COTS, simplified)", tube(P.SLEEVE_OD, P.SHAFT_D, z0, z1))
for i, (x, y) in enumerate(HSCREWS):     # ISO 4762 M3 x 10: head Ø5.5 x 3, shank in the flange, core Ø2.5 in M02
    scr = cyl(5.5, h0 + 5, h0 + 8, x, y).union(cyl(3.0, h0, h0 + 5, x, y)).union(cyl(P.M3_TAP, h0 - 5, h0, x, y))
    add(f"C11 housing screw M3x10 {i + 1} (COTS, simplified)", scr)

# ---------------------------------------------------------------- J01 spindle shaft (316, turned) and M05 chuck (PEEK)
sh = cyl(P.SHAFT_D, P.SHAFT_Z0, P.SHAFT_Z1 - P.SHAFT_FLANGE_T).union(
    cyl(P.SHAFT_FLANGE_D, P.SHAFT_Z1 - P.SHAFT_FLANGE_T, P.SHAFT_Z1))
sh = sh.cut(cyl(P.SHAFT_BORE, P.SHAFT_Z0 - 1, P.SHAFT_Z1 + 1))
add("J01 spindle shaft", sh, "316")

ch = cyl(P.CHUCK_D, P.Z_S - P.CHUCK_T, P.Z_S).union(
    tube(P.CHUCK_SKIRT_OD, P.CHUCK_SKIRT_ID, P.CHUCK_SKIRT_BOT, P.Z_S - P.CHUCK_T))
ch = ch.cut(cyl(3, P.Z_S - P.CHUCK_T - 1, P.Z_S + 1))
for r in (12.0, P.VAC_R_OUT):
    ch = ch.cut(tube(2 * r + 1.0, 2 * r - 1.0, P.Z_S - 1.0, P.Z_S + 0.1))
for a in (0, 90):
    ch = ch.cut(cq.Workplane("XY").box(2 * P.VAC_R_OUT, 1.0, 1.1).translate((0, 0, P.Z_S - 0.45)).rotate(
        (0, 0, 0), (0, 0, 1), a))
ch = ch.cut(cyl(P.SHAFT_FLANGE_D + 0.4, P.Z_S - P.CHUCK_T - 1, P.Z_S - P.CHUCK_T + 0.0))
add("M05 vacuum chuck", ch, "PEEK")

# ---------------------------------------------------------------- M04 vacuum seal block (6061) + C06 PTFE lip seal
s0, s1 = P.SEAL_BLOCK_Z
sb = box(-16, 16, -16, 16, s0, s1).cut(cyl(22, s0 + P.SEAL_FLOOR_T, s1 + 1)).cut(cyl(4, s0 - 1, s1))
sb = sb.cut(cq.Workplane("YZ").workplane(offset=0).center(0, s0 + 1.5).circle(2.2).extrude(17))
add("M04 vacuum seal block", sb, "6061")
add("C06 PTFE lip seal 10x22x7 (COTS, simplified)", tube(22, 10, s1 - 7, s1))

# ---------------------------------------------------------------- M09 tach / index disc (6061 sheet), C14 slot sensor
td = cyl(P.TACH_DISC_D, P.TACH_DISC_Z, P.TACH_DISC_Z + 1.5).cut(cyl(10.2, P.TACH_DISC_Z - 1, P.TACH_DISC_Z + 3))
for k in range(P.TACH_SLOTS - 1):          # slot 36 left solid = index
    a = 2 * math.pi * k / P.TACH_SLOTS
    td = td.cut(cq.Workplane("XY").box(2.0, 6.0, 3).translate((0, 21.5, P.TACH_DISC_Z + 0.75)).rotate(
        (0, 0, 0), (0, 0, 1), math.degrees(a)))
add("M09 tach index disc", td, "6061")
add("C14 slotted optical sensor (COTS, simplified)", box(-6, 6, -31, -18, 14, 28))

# ---------------------------------------------------------------- drive: pulleys, belt, motor
r_sp = P.Z_SPINDLE * P.GT2_PITCH / math.pi / 2
r_mo = P.Z_MOTOR * P.GT2_PITCH / math.pi / 2
mx, my = P.MOTOR_XY
add("C07 GT2 pulley 20T spindle (COTS, simplified)", cyl(2 * r_sp - 0.5, 25, 33).union(cyl(2 * r_sp + 3, 24, 25))
    .union(cyl(2 * r_sp + 3, 33, 34)).cut(cyl(10, 20, 40)))
add("C08 GT2 pulley 40T motor (COTS, simplified)", cyl(2 * r_mo - 0.5, 25, 33).union(cyl(2 * r_mo + 3, 24, 25))
    .union(cyl(2 * r_mo + 3, 33, 34), ).cut(cyl(8, 20, 40, 0, 0)).translate((mx, my, 0)))
belt = stadium((0, 0), r_sp + 0.8, (mx, my), r_mo + 0.8, 26, 32).cut(
    stadium((0, 0), r_sp - 0.6, (mx, my), r_mo - 0.6, 25, 33))
add("C09 GT2 belt 6 mm closed loop (COTS, simplified)", belt)
motor = cyl(P.MOTOR["d"], P.DRIVE_PLATE_Z[1], P.DRIVE_PLATE_Z[1] + P.MOTOR["L"], mx, my).union(
    cyl(8, 22, P.DRIVE_PLATE_Z[0], mx, my))
add("C01 BLDC motor 42BLR83-24-01 (COTS, simplified)", motor)
guard = stadium((0, 0), r_sp + 9, (mx, my), r_mo + 9, 16, 36).cut(stadium((0, 0), r_sp + 8, (mx, my), r_mo + 8, 15, 37))
guard = guard.cut(cyl(34, 10, 40)).cut(cyl(34, 10, 40, mx, my))
add("S02 belt guard", guard, "5052")

# ---------------------------------------------------------------- M06 bowl (PP)
f0, f1 = P.BOWL_FLOOR_Z
bowl = tube(P.BOWL_OD, P.BOWL_ID, f0, P.BOWL_RIM_Z).union(tube(P.BOWL_ID + 0.1, P.COLLAR_OD, f0, f1)).union(
    tube(P.COLLAR_OD, P.COLLAR_ID, f0, P.COLLAR_TOP))
bowl = bowl.union(tube(P.EXHAUST_D + 6, P.EXHAUST_D, f0 - 10, f0, *EXH_XY)).cut(cyl(P.EXHAUST_D, f0 - 11, f1 + 1, *EXH_XY))
bowl = bowl.union(tube(16, 8, f0 - 6, f0, *P.DRAIN_XY)).cut(cyl(8, f0 - 7, f1 + 1, *P.DRAIN_XY))
# 3 legs bosses (M5) under the floor
for (x, y) in STANDOFFS:
    bowl = bowl.union(cyl(14, f0 - 4, f0, x, y))
add("M06 bowl", bowl, "PP")
for i, (x, y) in enumerate(STANDOFFS):
    add(f"C12 bowl standoff {i + 1} (COTS, simplified)", cyl(10, B["pad"] + B["t"], f0 - 4, x, y))
add("C13 exhaust stub PP Ø32 (COTS, simplified)", tube(P.EXHAUST_D, P.EXHAUST_D - 3, B["pad"], f0 - 10, *EXH_XY))

# ---------------------------------------------------------------- M07 lid (PP) + nozzles, M08 lid arm (6061)
lu = P.LID_UNDERSIDE_Z


def lid_parts(dz=0.0):
    lid = cyl(P.LID_TOP_D, lu, lu + P.LID_TOP_T).union(
        tube(P.SKIRT_OD, P.SKIRT_OD - 2 * P.SKIRT_WALL, P.SKIRT_BOT_Z, lu))
    lid = lid.union(cyl(16, P.NOZZLE_TIP_Z + 2, lu, 0, 0))
    ex, ey = -P.EBR_R * math.cos(math.radians(30)), -P.EBR_R * math.sin(math.radians(30))
    lid = lid.union(cyl(10, P.NOZZLE_TIP_Z, lu, ex, ey))
    lid = lid.cut(cyl(3.3, P.NOZZLE_TIP_Z, lu + P.LID_TOP_T + 1, 0, 0)).cut(cyl(3.3, P.NOZZLE_TIP_Z - 2, lu + 10, ex, ey))
    lid = lid.cut(box(-1.7, 1.7, 0, 80, lu + P.LID_TOP_T - 2, lu + P.LID_TOP_T + 1))      # tube groove
    noz = cyl(3.2, P.NOZZLE_TIP_Z, lu + P.LID_TOP_T, 0, 0).union(cyl(3.2, P.NOZZLE_TIP_Z - 2, lu + P.LID_TOP_T, ex, ey))
    noz = noz.union(box(-1.6, 1.6, 0, 70, lu + P.LID_TOP_T - 2, lu + P.LID_TOP_T + P.TUBE_PROUD))  # tubes in the groove
    cx, cy = P.CYL_XY
    arm = box(cx - 14, cx + 14, cy - 18, cy + 18, lu, lu + 8).union(
        cq.Workplane("XY").workplane(offset=lu).center(-58, 30).rect(70, 14).extrude(8)
        .rotate((-58, 30, 0), (-58, 30, 1), -24))
    arm = arm.cut(cyl(P.LID_TOP_D, lu - 1, lu + 10))      # trimmed to the lid edge
    arm = arm.union(box(-75, -60, 20, 40, lu, lu + 4))      # tab over the lid edge (2 x M4 into the lid)
    return [(n, w.translate((0, 0, dz)), m) for n, w, m in (
        ("M07 lid", lid, "PP"), ("C15 PFA nozzle tubes 1/8 in (COTS, simplified)", noz, None),
        ("M08 lid arm", arm, "6061"))]


for n, w, m in lid_parts(0.0):
    add(n, w, m)

# ---------------------------------------------------------------- C02 guided twin-rod cylinder, lock, lid switch
cx, cy = P.CYL_XY
cyl_body = box(cx - 15, cx + 15, cy - 21, cy + 21, B["pad"] + B["t"], 112)
rods = cyl(P.CYL_ROD, 112, lu, cx, cy - 10).union(cyl(P.CYL_ROD, 112, lu, cx, cy + 10))
add("C02 guided cylinder 2xØ10 x 55 (COTS, simplified)", cyl_body)
add("C02b cylinder rods (COTS, simplified)", rods)
add("C03 solenoid lock 24 V fail-locked (COTS, simplified)", box(cx - 36, cx - 16, cy - 8, cy + 8, lu - 14, lu + 2))
add("S03 lock and switch bracket", box(cx - 40, cx - 15, cy - 12, cy + 12, lu - 20, lu - 14).union(
    box(cx - 40, cx - 37, cy - 12, cy + 12, B["pad"] + B["t"], lu - 14)), "5052")
add("C04 coded lid switch (COTS, simplified)", box(cx - 8, cx + 8, cy + 22, cy + 31, lu - 14, lu - 4))

# ---------------------------------------------------------------- -X end: chemistry tray and reservoirs
# (the BLDC driver C10 sits under the deck next to the CTS pass-through, in the ELC enclosure: design.md 5.4)
tx0, tx1 = P.TRAY_X
tray = box(tx0, tx1, B["y0"], B["y1"], P.TRAY_Z0, P.TRAY_Z0 + P.TRAY_H).cut(
    box(tx0 + 3, tx1 - 3, B["y0"] + 3, B["y1"] - 3, P.TRAY_Z0 + 5, P.TRAY_Z0 + P.TRAY_H + 1))
add("M10 chemistry tray", tray, "HDPE")
rz = P.TRAY_Z0 + 5
add("C16 resist reservoir 30 cc amber barrel (COTS, simplified)", cyl(24, rz, rz + 100, -151, -40))
add("C17 EBR bottle 50 ml (COTS, simplified)", cyl(40, rz, rz + 62, -151, 30))
add("S04 reservoir holder (HDPE sheet)", box(tx0 + 3, tx1 - 3, B["y0"] + 3, B["y1"] - 3, rz + 50, rz + 53).cut(
    cyl(25, rz + 49, rz + 54, -151, -40)).cut(cyl(41, rz + 49, rz + 54, -151, 30)).union(
    box(tx0 + 3, tx0 + 6, B["y0"] + 3, B["y1"] - 3, rz, rz + 50)), "HDPE")

# ---------------------------------------------------------------- waste cup (PP, milled) + bottle
wx, wy = P.DRAIN_XY
add("M11 waste containment cup", cyl(P.WASTE_CUP_D, B["pad"] + B["t"], B["pad"] + B["t"] + P.WASTE_CUP_H, wx, wy)
    .cut(cyl(P.WASTE_CUP_D - 6, B["pad"] + B["t"] + 3, 60, wx, wy)), "PP")
add("C18 waste bottle 60 ml PP (COTS, simplified)", cyl(42, B["pad"] + B["t"] + 3, 55, wx, wy))

# ---------------------------------------------------------------- reference wafer (not a part of the unit)
wafer = cyl(P.WAFER_D, P.Z_S, P.Z_S + P.WAFER_T).cut(box(-60, 60, -60, -P.FLAT_DIST, P.Z_S - 1, P.Z_S + 1))
WAFER = wafer

# ================================================================= outputs
report = {"parts": {}}
asm = cq.Assembly(name="CTS-SPN")
for name, (wp, mat) in parts.items():
    bb = wp.val().BoundingBox()
    vol = wp.val().Volume()
    m = vol / 1000 * DENS[mat] if mat else None
    report["parts"][name] = dict(material=mat, bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                                 zmin=round(bb.zmin, 2), zmax=round(bb.zmax, 2), volume_mm3=round(vol, 1),
                                 mass_g=None if m is None else round(m, 1))
    asm.add(wp, name=name)
    if mat:
        cq.exporters.export(wp, str(OUT / f"CTS-SPN-{name.split()[0]}.step"))

asm.export(str(EXPORT / "CTS-SPN.step"))

# lid open (raised by the stroke) with a wafer on the chuck: for the lid-travel renders and the hand-off figure
asm_open = cq.Assembly(name="CTS-SPN-lid-open")
for name, (wp, mat) in parts.items():
    if name.split()[0] in ("M07", "C15", "M08", "C02b"):
        continue
    asm_open.add(wp, name=name)
for n, w, m in lid_parts(P.LID_STROKE):
    asm_open.add(w, name=n)
asm_open.add(cyl(P.CYL_ROD, 112, lu + P.LID_STROKE, cx, cy - 10).union(
    cyl(P.CYL_ROD, 112, lu + P.LID_STROKE, cx, cy + 10)), name="C02b cylinder rods (COTS, simplified)")
asm_open.add(WAFER, name="wafer (reference)")
asm_open.export(str(OUT / "CTS-SPN_lid-open.step"))

whole = asm.toCompound().BoundingBox()
lid_raised_top = max(lu + P.LID_TOP_T + P.TUBE_PROUD, lu + 8) + P.LID_STROKE
report["assembly"] = dict(bbox_min=[round(whole.xmin, 1), round(whole.ymin, 1), round(whole.zmin, 1)],
                          bbox_max=[round(whole.xmax, 1), round(whole.ymax, 1), round(whole.zmax, 1)],
                          lid_raised_top_z=round(lid_raised_top, 1),
                          bench_min=[round(P.STATION_XY[0] + whole.xmin, 1), round(P.STATION_XY[1] + whole.ymin, 1)],
                          bench_max=[round(P.STATION_XY[0] + whole.xmax, 1), round(P.STATION_XY[1] + whole.ymax, 1)])
made = sum(v["mass_g"] for v in report["parts"].values() if v["mass_g"])
report["made_parts_mass_g"] = round(made, 1)
(HERE / "cad_report.json").write_text(json.dumps(report, indent=1))

print(f"{'part':58s} {'mat':5s} {'bbox x/y/z (mm)':>24s} {'z range':>14s} {'mass g':>8s}")
for n, v in report["parts"].items():
    print(f"{n:58s} {str(v['material'] or 'COTS'):5s} {'/'.join(f'{a:.1f}' for a in v['bbox']):>24s} "
          f"{v['zmin']:6.1f}-{v['zmax']:6.1f} " + ("" if v["mass_g"] is None else f"{v['mass_g']:8.1f}"))
print(f"\nassembly bbox Fc: {report['assembly']['bbox_min']} .. {report['assembly']['bbox_max']}")
print(f"bench footprint: x {report['assembly']['bench_min'][0]}-{report['assembly']['bench_max'][0]}, "
      f"y {report['assembly']['bench_min'][1]}-{report['assembly']['bench_max'][1]}")
print(f"lid raised: top (lid arm) at z {lid_raised_top:.1f} above the deck (ICD-01 cap {P.HEIGHT_CAP})")
print(f"made parts mass: {made:.0f} g")
print("wrote export/CTS-SPN.step (lid closed, ADR-0018 local frame), CTS-SPN_lid-open.step, part STEPs, cad_report.json")
