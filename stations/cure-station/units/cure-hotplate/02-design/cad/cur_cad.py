#!/usr/bin/env python3
"""CUR-HOT hotplate CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 cur_cad.py > cur_cad_output.txt     # writes cad/*.step, cad/export/CUR-HOT.step, cad_report.json

All dimensions come from ../calcs/cur_params.py. Every part is built in the unit frame Fh (origin at the wafer centre
on the deck top, Z up, X/Y = bench axes; ADR-0018 "own local frame"). The paddle frame Fp of ICD-03 is Fh turned by
HEADING - 90 = 45 deg: the tine channels, the root cut and the heaters run diagonally. Purchased parts are simplified
envelopes named "(COTS, simplified)".
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import cur_params as P  # noqa: E402

OUT = HERE
EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)
DENS = {"6061": 2.70, "5052": 2.68, "304": 8.0, "PEEK": 1.32, "PETG": 1.27}   # g/cm3
ROT = P.HEADING - 90.0


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def fp_box(x0, x1, y0, y1, z0, z1):
    """Box given in the paddle frame Fp, returned in Fh."""
    return box(x0, x1, y0, y1, z0, z1).rotate((0, 0, 0), (0, 0, 1), ROT)


def fp_rod(d, xp, y0, y1, zc):
    """Cylinder along y_p at x_p, from y0 to y1 (Fp), axis at height zc."""
    r = cq.Workplane("XZ").workplane(offset=-y0).center(xp, zc).circle(d / 2).extrude(-(y1 - y0))
    return r.rotate((0, 0, 0), (0, 0, 1), ROT)


parts = {}


def add(name, wp, mat=None):
    parts[name] = (wp, mat)


H = P.HOUSING / 2
T = P.SHEET_T
Z_TOP = P.PLATE_TOP_Z                       # 159.9
Z_BOT = Z_TOP - P.PLATE_T                   # 147.9
Z_JET = Z_BOT - P.JET_H                     # jet plate top
Z_PLENUM = Z_JET - 1.0 - P.PLENUM_H         # plenum floor top
Z_BASE = P.PAD_T + P.BASE_T                 # 7.0

# ---------------------------------------------------------------- M01 base plate (6061, ICD-01 type P)
base = box(-H, H, -H, H, P.PAD_T, Z_BASE)
for (x, y) in ((-75, -75), (75, -75), (0, 78)):
    base = base.union(cyl(14, 0, P.PAD_T, x, y))
L1, L2 = (77.5, -70.5), (-72.5, -70.5)      # grid holes bench (937.5, 387.5) and (787.5, 387.5), 150 apart (MCORE-257)
CLAMPS = ((77.5, 79.5), (-72.5, 79.5), (2.5, -70.5))    # grid holes, reachable from above before the walls go on
base = base.cut(cyl(8, 0, 10, *L1)).cut(box(L2[0] - 6, L2[0] + 6, L2[1] - 4, L2[1] + 4, 0, 10))
for c in CLAMPS:
    base = base.cut(cyl(6.6, 0, 10, *c))
base = base.cut(box(40, 100, 55, 80, 0, 10).translate((-50, 0, 0)))          # 60 x 25 harness/tube pass-through (ICD-01 1.6)
for (x, y) in ((-45, -30), (45, -30)):                                         # blower air inlets (grilles), 60 x 40
    base = base.cut(box(x - 30, x + 30, y - 20, y + 20, 0, 10))
add("M01 base plate", base, "6061")

# ---------------------------------------------------------------- S01 outer wall, S02 inner shield (5052, bent sleeves)
outer = box(-H, H, -H, H, Z_BASE, P.RIM_Z).cut(box(-H + T, H - T, -H + T, H - T, Z_BASE - 1, P.RIM_Z + 1))
for (z0, z1) in ((Z_BASE + 4, Z_BASE + 14), (P.RIM_Z - 14, P.RIM_Z - 4)):    # chimney vents, 4 sides, bottom and top
    for k in range(-3, 4):
        outer = outer.cut(box(k * 22 - 8, k * 22 + 8, -H - 1, H + 1, z0, z1)).cut(box(-H - 1, H + 1, k * 22 - 8, k * 22 + 8, z0, z1))
add("S01 outer wall", outer, "5052")
hi = H - T - P.WALL_GAP
shield = box(-hi, hi, -hi, hi, Z_BASE + 20, P.RIM_Z).cut(box(-hi + T, hi - T, -hi + T, hi - T, 0, 200))
add("S02 inner shield", shield, "5052")

# ---------------------------------------------------------------- S03 jet plate (304, 1 mm, 54 x Ø4), S04 plenum floor
jet = box(-hi + T, hi - T, -hi + T, hi - T, Z_JET - 1.0, Z_JET)
pitch = math.sqrt(math.pi * P.JET_D ** 2 / 4 / P.JET_F)
n = int(P.PLATE // pitch)
holes = []
for i in range(n):
    for j in range(n):
        x = (i - (n - 1) / 2) * pitch
        y = (j - (n - 1) / 2) * pitch
        holes.append((x, y))
jet = jet.cut(cq.Workplane("XY").workplane(offset=Z_JET - 2).pushPoints(holes).circle(P.JET_D / 2).extrude(4))
POSTS = ((60.0, 60.0), (-62.0, 40.0), (40.0, -62.0))      # plate supports: mirrored in X for HEADING=45 (MCORE-257)
for (x, y) in POSTS:
    jet = jet.cut(cyl(14, Z_JET - 2, Z_JET + 2, x, y))
add("S03 jet plate", jet, "304")
floor = box(-hi + T, hi - T, -hi + T, hi - T, Z_PLENUM - 1.5, Z_PLENUM)
for (x, y) in ((-45, -30), (45, -30)):
    floor = floor.cut(box(x - 15, x + 15, y - 10, y + 10, Z_PLENUM - 3, Z_PLENUM + 1))
for (x, y) in POSTS:
    floor = floor.cut(cyl(14, Z_PLENUM - 3, Z_PLENUM + 1, x, y))
add("S04 plenum floor", floor, "5052")
add("S04b plenum skirt", box(-hi + T, hi - T, -hi + T, hi - T, Z_PLENUM, Z_JET - 1.0).cut(
    box(-hi + 2 * T, hi - 2 * T, -hi + 2 * T, hi - 2 * T, 0, 200)), "5052")

# ---------------------------------------------------------------- M05 support posts (6061) + M04 PEEK standoffs
for i, (x, y) in enumerate(POSTS):
    add(f"M05 support post {i + 1}", cyl(12, Z_BASE, Z_JET + 2, x, y), "6061")
    add(f"M04 PEEK standoff {i + 1}", cyl(12, Z_JET + 2, Z_BOT, x, y).union(cyl(4, Z_BOT, Z_BOT + 3, x, y)), "PEEK")

# ---------------------------------------------------------------- M02 hotplate (6061, R01)
pl = box(-P.PLATE / 2, P.PLATE / 2, -P.PLATE / 2, P.PLATE / 2, Z_BOT, Z_TOP)
gz = Z_TOP - P.GROOVE_D
for s in (-1, 1):                                                    # tine channels |x_p| 41.0-55.0 (cur_params.GROOVE_X), full length
    pl = pl.cut(fp_box(min(s * P.GROOVE_X[0], s * P.GROOVE_X[1]), max(s * P.GROOVE_X[0], s * P.GROOVE_X[1]), -150, 150, gz, Z_TOP + 1))
pl = pl.cut(fp_box(-P.GROOVE_X[1], P.GROOVE_X[1], -150, P.ROOT_CUT_Y, gz, Z_TOP + 1))     # root / neck cut
for s in (-1, 1):                                                    # heater grooves from below (Ø6.5, 6.5 deep)
    pl = pl.cut(fp_rod(6.5, s * P.HEATER_X, P.HEATER_Y[0] - 1, 80, Z_BOT + 3.25).union(
        fp_box(s * P.HEATER_X - 3.25, s * P.HEATER_X + 3.25, P.HEATER_Y[0] - 1, 80, Z_BOT - 1, Z_BOT + 3.25)))
for (x, y) in POSTS:                                                 # radial slots toward the wafer centre (thermal centre)
    a = math.degrees(math.atan2(y, x))
    sl = box(-4, 4, -2.05, 2.05, Z_BOT - 1, Z_BOT + 3.5).rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 0))
    pl = pl.cut(sl)
pin_xy = [P.fp_to_fh(P.PIN_R * math.cos(math.radians(a)), P.PIN_R * math.sin(math.radians(a))) for a in P.PIN_ANG]
for (x, y) in pin_xy:
    pl = pl.cut(cyl(P.PIN_D, Z_TOP - 6, Z_TOP + 1, x, y))
guide_xy = []
for (xp, yp) in P.GUIDE_FP:
    r = math.hypot(xp, yp)
    gx, gy = P.fp_to_fh(xp * (r + P.GUIDE_D / 2) / r, yp * (r + P.GUIDE_D / 2) / r)   # guide axis outside the contact radius
    guide_xy.append((gx, gy))
    pl = pl.cut(cyl(3, Z_TOP - 6, Z_TOP + 1, gx, gy))
pl = pl.cut(cyl(4, Z_BOT - 1, Z_TOP - 3, *P.fp_to_fh(*P.PT100_FP)))            # PT100 pocket, 3 mm under the top
cx_, cy_ = P.fp_to_fh(*P.CUTOFF_FP)
pl = pl.cut(cyl(4.2, Z_BOT - 1, Z_BOT + 6, cx_ - 9, cy_)).cut(cyl(4.2, Z_BOT - 1, Z_BOT + 6, cx_ + 9, cy_))  # M4 thermostat screws
add("M02 hotplate", pl, "6061")

# ---------------------------------------------------------------- M03 heater clamp strips (6061, under the grooves)
for i, s in enumerate((-1, 1)):
    add(f"M03 heater clamp strip {i + 1}", fp_box(s * P.HEATER_X - 7, s * P.HEATER_X + 7, P.HEATER_Y[0] - 2,
                                                 P.HEATER_Y[1] + 3, Z_BOT - 3, Z_BOT), "6061")
    add(f"C01 cartridge heater 24 V 125 W {i + 1} (COTS, simplified)",
        fp_rod(P.HEATER_D, s * P.HEATER_X, P.HEATER_Y[0], P.HEATER_Y[1] + 8, Z_BOT + 3.25))

# ---------------------------------------------------------------- pins, guides, sensors
for i, (x, y) in enumerate(pin_xy):
    add(f"C07 ZrO2 proximity pin {i + 1} (COTS, simplified)", cyl(P.PIN_D, Z_TOP - 5.9, Z_TOP + P.GAP_PIN, x, y))
for i, (x, y) in enumerate(guide_xy):
    g = cyl(P.GUIDE_D, Z_TOP, Z_TOP + 1.0, x, y).union(
        cq.Workplane("XY").workplane(offset=Z_TOP + 1.0).center(x, y).circle(P.GUIDE_D / 2).workplane(
            offset=P.GUIDE_H - 1.0).circle(1.0).loft()).union(cyl(3, Z_TOP - 5, Z_TOP, x, y))
    add(f"M06 PEEK edge guide {i + 1}", g, "PEEK")
add("C02 PT100 probe Ø4 (COTS, simplified)", cyl(3.8, Z_BOT - 25, Z_TOP - 3, *P.fp_to_fh(*P.PT100_FP)))
add("C03 bimetal cutoff 210 C manual reset (COTS, simplified)", cyl(16, Z_BOT - 12, Z_BOT, cx_, cy_))

# ---------------------------------------------------------------- blowers, ducts (PETG, cold side), SSR, connector
for i, x in enumerate((-45, 45)):
    add(f"C04 radial blower 75 x 30 24 V {i + 1} (COTS, simplified)", box(x - 37.5, x + 37.5, -67.5, 7.5, Z_BASE + 8, Z_BASE + 38))
    add(f"P01 blower duct {i + 1}", box(x - 15, x + 15, -40, -20, Z_BASE + 38, Z_PLENUM - 1.5).cut(
        box(x - 13, x + 13, -38, -22, Z_BASE + 37, Z_PLENUM)), "PETG")
add("C06 DC SSR 60 V 25 A on heat sink (COTS, simplified)", box(10, 60, 25, 70, Z_BASE, Z_BASE + 30))
add("C08 station connector + terminal block (COTS, simplified)", box(-75, -15, 25, 50, Z_BASE, Z_BASE + 22))

# ---------------------------------------------------------------- lid (S05 5052 pan), hinge, actuator
LH = P.LID_HALF
LZ0 = Z_TOP + P.LID_GAP                        # lid underside
LZ1 = LZ0 + P.LID_T                            # lid top (P.LID_TOP_Z)
SKIRT_BOT = P.LID_SKIRT_BOT


def lid_parts(angle=0.0):
    """Lid pan + purge diffuser, rotated about the hinge axis (along Y at x = HINGE_X, z = SKIRT_BOT) by angle deg."""
    pan = box(-LH, LH, -LH, LH, LZ0, LZ1).union(
        box(-LH, LH, -LH, LH, SKIRT_BOT, LZ1).cut(box(-LH + P.LID_T, LH - P.LID_T, -LH + P.LID_T, LH - P.LID_T, 0, LZ1 + 1)))
    diff = box(-40, 40, -6, 6, LZ1, LZ1 + 6).rotate((0, 0, 0), (0, 0, 1), ROT)
    out = [("S05 lid pan", pan, "5052"), ("C09 purge diffuser + fitting (COTS, simplified)", diff, None)]
    if angle:
        out = [(n, w.rotate((P.HINGE_X, 0, SKIRT_BOT), (P.HINGE_X, 1, SKIRT_BOT), angle), m) for n, w, m in out]
    return out


for nm, w, m in lid_parts():
    add(nm, w, m)
for i, y in enumerate((-85.0, 85.0)):                 # outside the lid (+-80): the knuckles sit on the pin between them
    add(f"M07 hinge bracket {i + 1}", box(P.HINGE_X - 2.5, H, y - 5, y + 5, P.RIM_Z - 20, SKIRT_BOT + 4), "6061")
add("C10 hinge pin Ø4 (COTS, simplified)",
    cq.Workplane("XZ").workplane(offset=90).center(P.HINGE_X, SKIRT_BOT).circle(2).extrude(-180))
ax0, ax1, ay0, ay1 = P.ACT_BOX
add("C05 rotary actuator 90 deg, size 15 (COTS, simplified)", box(ax0, ax1, ay0, ay1, P.RIM_Z - 20, P.RIM_Z + 25))

# ---------------------------------------------------------------- reference wafer (not part of the unit)
wafer = cyl(P.WAFER_D, P.Z_S, P.Z_S + P.WAFER_T)
fx, fy = P.fp_to_fh(0, P.FLAT_DIST)
wafer = wafer.cut(box(-60, 60, P.FLAT_DIST, 80, P.Z_S - 1, P.Z_S + 2).rotate((0, 0, 0), (0, 0, 1), ROT))
WAFER = wafer

# ================================================================= outputs
report = {"parts": {}}
exported = set()
asm = cq.Assembly(name="CUR-HOT")
for name, (wp, mat) in parts.items():
    bb = wp.val().BoundingBox()
    vol = wp.val().Volume()
    m = vol / 1000 * DENS[mat] if mat else None
    report["parts"][name] = dict(material=mat, bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                                 zmin=round(bb.zmin, 2), zmax=round(bb.zmax, 2), volume_mm3=round(vol, 1),
                                 mass_g=None if m is None else round(m, 1))
    asm.add(wp, name=name)
    key = name.split()[0]
    if mat and key not in exported:                       # one STEP per made part number (first instance)
        cq.exporters.export(wp, str(OUT / f"CUR-HOT-{key}.step"))
        exported.add(key)
asm.export(str(EXPORT / "CUR-HOT.step"))

asm_open = cq.Assembly(name="CUR-HOT-lid-open")
for name, (wp, mat) in parts.items():
    if name.split()[0] in ("S05", "C09"):
        continue
    asm_open.add(wp, name=name)
for nm, w, m in lid_parts(P.LID_OPEN_DEG):
    asm_open.add(w, name=nm)
asm_open.add(WAFER, name="wafer (reference)")
asm_open.export(str(OUT / "CUR-HOT_lid-open.step"))

whole = asm.toCompound().BoundingBox()
opened = asm_open.toCompound().BoundingBox()
report["assembly"] = dict(bbox_min=[round(whole.xmin, 1), round(whole.ymin, 1), round(whole.zmin, 1)],
                          bbox_max=[round(whole.xmax, 1), round(whole.ymax, 1), round(whole.zmax, 1)],
                          lid_open_bbox_max=[round(opened.xmax, 1), round(opened.ymax, 1), round(opened.zmax, 1)],
                          lid_open_bbox_min=[round(opened.xmin, 1), round(opened.ymin, 1), round(opened.zmin, 1)],
                          bench_min=[round(P.STATION_XY[0] + whole.xmin, 1), round(P.STATION_XY[1] + whole.ymin, 1)],
                          bench_max=[round(P.STATION_XY[0] + whole.xmax, 1), round(P.STATION_XY[1] + whole.ymax, 1)],
                          z_levels=dict(base_top=Z_BASE, plenum_floor=Z_PLENUM, jet_plate_top=Z_JET, plate_bottom=Z_BOT,
                                        plate_top=Z_TOP, seat=P.Z_S, rim=P.RIM_Z, lid_top=LZ1),
                          jets=len(holes), jet_pitch_mm=round(pitch, 2))
made = sum(v["mass_g"] for v in report["parts"].values() if v["mass_g"])
report["made_parts_mass_g"] = round(made, 1)
(HERE / "cad_report.json").write_text(json.dumps(report, indent=1))

print(f"{'part':62s} {'mat':5s} {'bbox x/y/z (mm)':>24s} {'z range':>14s} {'mass g':>8s}")
for n_, v in report["parts"].items():
    print(f"{n_:62s} {str(v['material'] or 'COTS'):5s} {'/'.join(f'{a:.1f}' for a in v['bbox']):>24s} "
          f"{v['zmin']:6.1f}-{v['zmax']:6.1f} " + ("" if v["mass_g"] is None else f"{v['mass_g']:8.1f}"))
print(f"\nassembly bbox Fh (lid closed): {report['assembly']['bbox_min']} .. {report['assembly']['bbox_max']}")
print(f"assembly bbox Fh (lid open 85 deg): {report['assembly']['lid_open_bbox_min']} .. {report['assembly']['lid_open_bbox_max']}")
print(f"bench footprint: x {report['assembly']['bench_min'][0]}-{report['assembly']['bench_max'][0]}, "
      f"y {report['assembly']['bench_min'][1]}-{report['assembly']['bench_max'][1]}")
print(f"z levels above the deck: {report['assembly']['z_levels']}")
print(f"jets: {len(holes)} x Ø{P.JET_D} at {pitch:.2f} mm pitch")
print(f"made parts mass: {made:.0f} g")
print("wrote export/CUR-HOT.step (lid closed, ADR-0018 local frame), CUR-HOT_lid-open.step, part STEPs, cad_report.json")
