#!/usr/bin/env python3
"""ARM-INT CAD (CadQuery 2.x, Python 3.12). Source of truth for the made parts; STEP files are outputs.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python arm_int_cad.py > arm_int_cad_output.txt

Frames: deck frame D (ICD-01: origin front-left deck top corner, X right, Y back, Z up), mm.
Parts:
  ARM-INT-C01  riser tube 90 x 90 x 3 6061-T6, 193.65 long between the two 3.175 plates (COTS, cut to length)
  ARM-INT-P01  riser top locating plate (SendCutSend 6061 3.175): centres the arm base on the tube
  ARM-INT-P02  riser bottom locating plate (SendCutSend 6061 3.175): centres the tube on the pedestal pattern
  ARM-INT-P03  cable clip for the changer harness (AD5M PETG), x 8
  ARM-INT-P07  park cradle base plate (Carvera 6061 3/8 in), 3-2-1 on the deck grid, outboard of the coater (MCORE-240)
  ARM-INT-C12  park cradle column, lower and upper: 1 x 1/8 in square 6061-T6 tube (COTS, cut to length)
  ARM-INT-C13  park cradle M6 A2 tie-rod through the stack, tapped into P07, nut on P10 (COTS)
  ARM-INT-P10  park cradle cantilever link3 (Carvera 6061, 25 mm plate, 2 setups): top of the stack, carries P08
  ARM-INT-P11  park cradle cantilever link6 (Carvera 6061, 25 mm plate, 2 setups): between the tubes, carries P09
  ARM-INT-C15  park cradle head spigots: 3/4 in square 6061 bar, 18 long, M5 + 2 x M3 tapped (COTS, cut and drilled)
  ARM-INT-P08  park cradle head, link3 vee, TPU 95A print (AD5M), R2 edges, screwed onto its C15 spigot on P10
  ARM-INT-P09  park cradle head, link6 vee + 120 deg funnel lead-in, TPU 95A print (AD5M), R2 edges, on its C15 spigot on P11
  ARM-INT-P05  teach pin tool: ICD-04 tool plate blank + Ø3 hardened pin, for teaching (R04)
  ARM-INT-P06  DIN-rail carrier for the USB-CAN adapter and the power discharge module (AD5M PETG)
The parameters below come from ../calcs (riser height; park pose and cradle seats in calcs/data/park.json, written
by calcs/park_cradle.py) and ICD-04 (tool plate).
"""
import json
import math
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
OUT = HERE

# ---------------------------------------------------------------- parameters
ARM_XY = (480.0, 400.0)          # ICD-01 / plan 3.1
PEDESTAL_TOP = 6.35              # FRM-BAS pedestal plate on the deck (design R11)
RISER_H = 200.0                  # calcs A5 (scene.RISER)
TUBE = 90.0                      # EN 755 / ASTM B221 square tube 90 x 90 x 3 (UNVERIFIED stock size; 3.5 x 1/8 in fallback)
WALL = 3.0
LOC_T = 3.175                    # locating plates, 1/8 in 6061 (SendCutSend)
ROD_PAT = 64.0                   # B601-DM base: 4 x M4 on a 64 mm square (FRM-BAS C10)
ROD_D = 4.5                      # clearance for M4
ARM_BASE = 92.0                  # B601-DM base link 92 x 92 (FRM-BAS C10)
PARK = json.loads((HERE.parent / "calcs" / "data" / "park.json").read_text())

parts = {}


def riser_tube():
    t = cq.Workplane("XY").rect(TUBE, TUBE).rect(TUBE - 2 * WALL, TUBE - 2 * WALL).extrude(RISER_H - 2 * LOC_T)
    # cable window at the bottom on the -Y face (arm cable to the deck pass-through)
    t = t.cut(cq.Workplane("XZ").center(0, 25).rect(40, 30).extrude(-TUBE / 2 - 1).translate((0, 0, 0)))
    return t


def loc_plate(outer, pocket_for):
    """3.175 mm plate: outer square, 4 rod holes on the 64 mm pattern (the rods locate it), Ø30 centre relief.
    Top plate = the B601-DM base-link outline (92 sq); bottom plate 100 sq on the pedestal."""
    p = cq.Workplane("XY").rect(outer, outer).extrude(LOC_T)
    p = p.faces(">Z").workplane().rect(ROD_PAT, ROD_PAT, forConstruction=True).vertices().hole(ROD_D)
    p = p.faces(">Z").workplane().hole(30.0)          # cable / weight relief in the centre
    return p


def cable_clip():
    """Snap clip for the changer bundle (Ø16: 12-core cable Ø8 + 2 x Ø4 tubes) onto a Ø50-70 arm link, held by
    a hook-and-loop strap through two slots (no adhesive, DR-09)."""
    c = cq.Workplane("XY").rect(30, 18).extrude(4)
    c = c.union(cq.Workplane("YZ").circle(10).circle(8.2).extrude(30).translate((-15, 0, 12)))
    c = c.cut(cq.Workplane("XY").rect(31, 6).extrude(30).translate((0, 0, 18)))    # snap opening
    for sx in (-10, 10):
        c = c.cut(cq.Workplane("XY").rect(3, 20).extrude(4).translate((sx, 0, 0)))  # strap slots
    return c


# ---------------------------------------------------------------- park cradle (MCORE-240, owner decision 2026-12-15)
# Two padded vees carry the parked arm under link6 and link3 (calcs/park_cradle.py: every joint carried with no tool,
# the fork or the docking tool). Each head is one TPU 95A print (PM decision 2026-12-15, review.md item 26: a seating
# link may touch any surface of its own head in a power-off sag, so the whole head is TPU), every outer edge filleted
# R2. Section = the profile in park.json (the calc checks the same prism): surface apex at `apex_deck`, x along the
# link axis over `x_range`, y across, z up. The link6 head carries the 120 deg funnel lead-in (10 mm) on both sides.
# The head socket slips 6 mm over the 3/4 in 6061 column and is held by two M3 x 8 screws into the tube wall, heads
# sunk 3.5 mm below the TPU surface; the column stands on the Carvera base plate on an M6 tie-rod (nut at the tube top,
# tightened before the head goes on).
COL_W, BASE_T, PAD_H = 19.05, 6.35, 1.0
SOCKET = 6.0
FILLET = 2.0
GRID = 25.0                                          # deck grid G(i, j) = (12.5 + 25 i, 12.5 + 25 j) (ICD-01 1.2)
SEATS = PARK.get("seats", [])
HEAD_ID = {"link3": "ARM-INT-P08", "link6": "ARM-INT-P09"}


def _section(pts):
    return cq.Workplane("YZ").polyline([tuple(p) for p in pts]).close()


def cradle_head(seat):
    """TPU head in the seat frame (origin at the surface apex): the profile pieces over the head span, R2 on the
    outer edges, the column socket and the two sunk M3 screw holes."""
    xlo, xhi = seat["x_range"]
    L = xhi - xlo
    body = None
    for pc in seat["profile"]["pieces"]:
        s_ = _section(pc).extrude(L).translate((xlo, 0, 0))
        body = s_ if body is None else body.union(s_)
    body = body.clean()
    for r in (FILLET, 1.5, 1.0):
        try:
            body = body.edges().fillet(r)
            FILLETS[seat["link"]] = r
            break
        except Exception:
            continue
    zb = seat["profile"]["zbot"]
    xc = 0.5 * (xlo + xhi)
    body = body.cut(cq.Workplane("XY").rect(COL_W + 0.4, COL_W + 0.4).extrude(SOCKET).translate((xc, 0, zb)))
    yw = COL_W / 2 + 0.2 + 3.0                        # counterbore floor: 3 mm of TPU over the tube wall
    for sg in (-1, 1):                                # M3 x 8 across the socket wall into the tube wall
        hole = cq.Workplane("XZ").circle(1.7).extrude(-12).translate((xc, 5.0 if sg > 0 else -17.0, zb + SOCKET / 2))
        cb = cq.Workplane("XZ").circle(3.25).extrude(-50).translate((xc, sg * yw if sg > 0 else -yw - 50, zb + SOCKET / 2))
        body = body.cut(hole).cut(cb)
    return body


FILLETS = {}


def seat_frame(seat):
    """4x4 (mm) from the seat frame to the deck frame: x along the link axis, z up, origin at the pad-surface apex"""
    import numpy as np
    a = math.radians(seat["axis_deg"])
    T = np.eye(4)
    T[:3, :3] = [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]
    T[:3, 3] = seat["apex_deck"]
    return T


def placed(shape, T):
    from OCP.gp import gp_Trsf
    tr = gp_Trsf()
    R, p = T[:3, :3], T[:3, 3]
    tr.SetValues(R[0, 0], R[0, 1], R[0, 2], p[0], R[1, 0], R[1, 1], R[1, 2], p[1], R[2, 0], R[2, 1], R[2, 2], p[2])
    return cq.Workplane().add(shape.val().moved(cq.Location(tr)))


# Outboard support (MCORE-240 Step 0, option A', owner decision 2026-12-19; isaac-rl Phase 3 Step 0 / MCORE-265): the
# first cradle stood its link3 column and base plate inside the CTS-SPN zone (ICD-01 1.7, layout E) and its plate on
# the FDR-TRY tray plate. Both heads keep their seats. One column in the free deck corner outboard of the coater and
# the tray carries them on two Carvera cantilever plates. Everything is stacked on one M6 tie-rod and preloaded from
# the top: P07 - lower column - P11 - upper column - P10 - nut. P10 sits P10_DROP below the link3 head, which stands
# on a longer C15 post, so link2 passes over the column on the FDR picks. Each plate is 25 mm thick, milled from both sides
# (<= 12.7 mm per setup, 4 x the 1/8 in tool, fab-routes mill-carvera), with 10 mm square pockets that take the tube
# ends. The heads sit on 3/4 in square 6061 bar spigots (C15) in 12 mm pockets at the cantilever tips; the head's two
# M3 screws tap into the bar.
import sys as _sys  # noqa: E402

_sys.path.insert(0, str(HERE.parent / "calcs"))
from cradle_support import (  # noqa: E402  (one source for the CAD and the clearance calc, park_cradle.py)
    ARM_H, ARM_W, BLOCK, COL_B, COL_T, COL_XY, P07_BOLTS, P07_PIN, P07_POLY, P07_SEAT, P07_T, P10_DROP, POCKET, SPIG_L,
    SPIG_POCKET, spigot_length,
)


def _cantilever(p0, p1, z_top, tip_axis_deg, pocket_top: bool):
    """Plate (ARM_H thick, top at z_top = the head socket floor) from the column axis p0 to the head centre p1:
    beam ARM_W wide, BLOCK x BLOCK round the column with the tube pocket(s) and the Ø6.5 rod hole, and the spigot
    pocket at the tip turned to the head axis. pocket_top: a tube pocket from the top too (P11 carries the upper
    column)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    a = math.degrees(math.atan2(dy, dx))
    z0 = z_top - ARM_H
    beam = cq.Workplane("XY").box(L + ARM_W / 2, ARM_W, ARM_H, centered=(False, True, False)).translate((0, 0, z0))
    beam = beam.edges("|Z").fillet(3.0)
    beam = beam.rotate((0, 0, 0), (0, 0, 1), a).translate((p0[0], p0[1], 0))
    blk = cq.Workplane("XY").rect(BLOCK, BLOCK).extrude(ARM_H).edges("|Z").fillet(3.0).translate((p0[0], p0[1], z0))
    plate = beam.union(blk)
    tube = COL_B + 0.2
    plate = plate.cut(cq.Workplane("XY").rect(tube, tube).extrude(POCKET).translate((p0[0], p0[1], z0)))
    if pocket_top:
        plate = plate.cut(cq.Workplane("XY").rect(tube, tube).extrude(POCKET).translate((p0[0], p0[1], z_top - POCKET)))
    plate = plate.cut(cq.Workplane("XY").circle(3.25).extrude(ARM_H + 2).translate((p0[0], p0[1], z0 - 1)))
    sp = cq.Workplane("XY").rect(COL_W + 0.1, COL_W + 0.1).extrude(SPIG_POCKET).translate((0, 0, z_top - SPIG_POCKET)) \
        .rotate((0, 0, 0), (0, 0, 1), tip_axis_deg).translate((p1[0], p1[1], 0))
    plate = plate.cut(sp)
    plate = plate.cut(cq.Workplane("XY").circle(2.75).extrude(ARM_H + 2).translate((p1[0], p1[1], z0 - 1)))  # M5 up
    return plate, L


def _spigot(p1, z_top, z_head, tip_axis_deg):
    """3/4 in square 6061 bar from the pocket floor (SPIG_POCKET below the plate top z_top) to SOCKET above the head
    socket floor z_head: M5 tapped from below, two M3 tapped across for the head's screws (head design: across the
    socket, SOCKET/2 above its floor). link6: 18 mm spigot (z_head = z_top); link3: the post under the head."""
    z0 = z_top - SPIG_POCKET
    b = cq.Workplane("XY").rect(COL_W, COL_W).extrude(spigot_length(z_head - z_top)).translate((0, 0, z0))
    b = b.cut(cq.Workplane("XY").circle(2.1).extrude(10).translate((0, 0, z0)))
    for sg in (-1, 1):
        b = b.cut(cq.Workplane("XZ").circle(1.25).extrude(8 if sg > 0 else -8).translate((0, 0, z_head + SOCKET / 2)))
    return b.rotate((0, 0, 0), (0, 0, 1), tip_axis_deg).translate((p1[0], p1[1], 0))


def cradle_parts_deck():
    """All cradle parts placed in the deck frame (name, shape, material, route)."""
    import numpy as np
    out = []
    cx, cy = COL_XY
    heads = {}
    for seat in SEATS:
        tag = seat["link"]
        T = seat_frame(seat)
        out.append((f"{HEAD_ID[tag]} park cradle head {tag}", placed(cradle_head(seat), T), "TPU", "print-ad5m"))
        xc = 0.5 * sum(seat["x_range"])
        c = T @ np.array([xc, 0, 0, 1.0])
        heads[tag] = ((float(c[0]), float(c[1])), seat["apex_deck"][2] + seat["profile"]["zbot"], seat["axis_deg"])
    (h3, z3, a3), (h6, z6, a6) = heads["link3"], heads["link6"]
    z10 = z3 - P10_DROP                              # P10 top: under the link3 head by P10_DROP (C15 post between)
    p10, L3 = _cantilever(COL_XY, h3, z10, a3, False)
    p11, L6 = _cantilever(COL_XY, h6, z6, a6, True)
    out.append(("ARM-INT-P10 park cradle cantilever link3", p10, "6061", "mill-carvera"))
    out.append(("ARM-INT-P11 park cradle cantilever link6", p11, "6061", "mill-carvera"))
    out.append(("ARM-INT-C15 park cradle spigot link3 (COTS, 3/4 in square bar, cut, drilled, tapped)",
                _spigot(h3, z10, z3, a3), "6061-T6", "cots"))
    out.append(("ARM-INT-C15 park cradle spigot link6 (COTS, 3/4 in square bar, cut, drilled, tapped)",
                _spigot(h6, z6, z6, a6), "6061-T6", "cots"))
    foot = PAD_H + P07_T - P07_SEAT
    z11_0, z10_0 = z6 - ARM_H, z10 - ARM_H
    tube = lambda z0, z1: cq.Workplane("XY").rect(COL_B, COL_B).rect(COL_B - 2 * COL_T, COL_B - 2 * COL_T) \
        .extrude(z1 - z0).translate((cx, cy, z0))  # noqa: E731
    lower = (foot, z11_0 + POCKET)
    upper = (z6 - POCKET, z10_0 + POCKET)
    out.append(("ARM-INT-C12 park cradle column lower (COTS, 1 x 1/8 in tube)", tube(*lower), "6061-T6", "cots"))
    out.append(("ARM-INT-C12 park cradle column upper (COTS, 1 x 1/8 in tube)", tube(*upper), "6061-T6", "cots"))
    rod_top = z10 + 8.0
    out.append(("ARM-INT-C13 park cradle tie-rod (COTS, simplified)",
                cq.Workplane("XY").circle(3.0).extrude(rod_top - PAD_H).translate((cx, cy, PAD_H)), "A2", "cots"))
    plate = cq.Workplane("XY").workplane(offset=PAD_H).polyline(P07_POLY).close().extrude(P07_T)
    plate = plate.cut(cq.Workplane("XY").circle(4.0).extrude(12).translate((P07_PIN[0], P07_PIN[1], 0)))
    for bx, by in P07_BOLTS:
        plate = plate.cut(cq.Workplane("XY").circle(3.3).extrude(12).translate((bx, by, 0)))
    plate = plate.cut(cq.Workplane("XY").rect(COL_B + 0.2, COL_B + 0.2).extrude(P07_SEAT).translate((cx, cy, foot)))
    plate = plate.cut(cq.Workplane("XY").circle(2.5).extrude(12).translate((cx, cy, 0)))    # M6 tap drill
    out.append(("ARM-INT-P07 park cradle base plate", plate, "6061", "mill-carvera"))
    pads = None
    for x_, y_ in [P07_PIN] + P07_BOLTS:
        r = cq.Workplane("XY").circle(7.0 if (x_, y_) == P07_PIN else 6.0) \
            .circle(4.0 if (x_, y_) == P07_PIN else 3.0).extrude(PAD_H).translate((x_, y_, 0))
        pads = r if pads is None else pads.union(r)
    out.append(("ARM-INT-C14 park cradle shim-ring pads (COTS, simplified)", pads, "A2", "cots"))
    CRADLE_FIX.update(poly=P07_POLY, pin=P07_PIN, bolts=P07_BOLTS, feet=[COL_XY], column=dict(
        xy=COL_XY, b=COL_B, t=COL_T, foot_z=foot, lower=lower, upper=upper, rod_top=rod_top, pocket=POCKET),
        cantilevers={"link3": dict(length=L3, z_top=z10, head_z=z3, head_xy=h3, axis_deg=a3,
                                   spigot_length=spigot_length(z3 - z10)),
                     "link6": dict(length=L6, z_top=z6, head_z=z6, head_xy=h6, axis_deg=a6,
                                   spigot_length=spigot_length(0.0))},
        plate=dict(width=ARM_W, thickness=ARM_H, block=BLOCK), p07_t=P07_T, spigot=dict(b=COL_W, pocket=SPIG_POCKET, length=SPIG_L))
    return out


CRADLE_FIX = {}


def teach_pin_tool():
    """ICD-04 tool plate blank Ø60 x 4 (ARM-ATC interface T) with a Ø3 h6 hardened pin 40 mm below,
    on the tool axis; the pin tip is the TCP for teaching (R04)."""
    plate = cq.Workplane("XY").circle(30).extrude(4)
    body = cq.Workplane("XY").circle(8).extrude(-30)
    pin = cq.Workplane("XY").circle(1.5).extrude(-40)
    return plate.union(body).union(pin)


def din_carrier():
    """Carrier for the Damiao USB-CAN board and the Seeed power discharge module on a 35 mm DIN rail."""
    b = cq.Workplane("XY").rect(110, 60).extrude(3)
    b = b.faces(">Z").workplane().rect(90, 45, forConstruction=True).vertices().hole(2.9)  # heat-set M3 bosses
    clip = cq.Workplane("XZ").polyline([(-20, 0), (20, 0), (20, -8), (17.6, -8), (17.6, -5), (-17.6, -5),
                                        (-17.6, -8), (-20, -8)]).close().extrude(-15).translate((0, 7.5, 0))
    return b.union(clip)


parts["ARM-INT-C01_riser-tube"] = (riser_tube(), "cots", "6061-T6")
parts["ARM-INT-P01_riser-top-plate"] = (loc_plate(ARM_BASE, TUBE), "sendcutsend", "6061")
parts["ARM-INT-P02_riser-bottom-plate"] = (loc_plate(TUBE + 10, TUBE), "sendcutsend", "6061")
parts["ARM-INT-P03_cable-clip"] = (cable_clip(), "print-ad5m", "PETG")
parts["ARM-INT-P05_teach-pin-tool"] = (teach_pin_tool(), "mill-carvera", "6061")
parts["ARM-INT-P06_din-carrier"] = (din_carrier(), "print-ad5m", "PETG")

DENS = {"6061-T6": 2.70, "6061": 2.70, "PETG": 1.27, "TPU": 1.22, "A2": 7.9}
print("| Part | Route | Material | Bounding box x × y × z (mm) | Volume (cm³) | Mass (g) |")
print("|---|---|---|---|---|---|")
report = {}
for name, (shape, route, mat) in parts.items():
    s = shape.val()
    bb = s.BoundingBox()
    vol = s.Volume() / 1000
    mass = vol * DENS[mat]
    report[name] = dict(bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)], vol=vol, mass=mass)
    print(f"| {name} | {route} | {mat} | {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} | {vol:.1f} | {mass:.0f} |")
    cq.exporters.export(shape, str(OUT / f"{name}.step"))

rods = 4 * 3.14159 * 2.0 ** 2 * (PEDESTAL_TOP + RISER_H + 6.35 + 12) / 1000 * 7.9 * 0.86   # M4 stress area ~ 86 %
riser_mass = report["ARM-INT-C01_riser-tube"]["mass"] + report["ARM-INT-P01_riser-top-plate"]["mass"] + \
    report["ARM-INT-P02_riser-bottom-plate"]["mass"] + rods + 8
print(f"\nRiser assembly mass: tube + 2 plates + 4 M4 rods ({rods:.0f} g) + nuts/washers (8 g) = "
      f"{riser_mass:.0f} g (ADR-0017 cap 800 g)")
print(f"Rod length: deck 6.35 + pedestal 6.35 + bottom plate {LOC_T} + tube {RISER_H - 2 * LOC_T:.2f} + top plate "
      f"{LOC_T} + 8 into the arm base = {6.35 + 6.35 + RISER_H + 8:.1f} mm (nut in the Ø9 deck relief)")

# ---------------------------------------------------------------- assembly in the deck frame
asm = cq.Assembly(name="ARM-INT")
x0, y0 = ARM_XY
z = PEDESTAL_TOP
asm.add(parts["ARM-INT-P02_riser-bottom-plate"][0], name="bottom_plate", loc=cq.Location((x0, y0, z)))
asm.add(parts["ARM-INT-C01_riser-tube"][0], name="tube", loc=cq.Location((x0, y0, z + LOC_T)))
asm.add(parts["ARM-INT-P01_riser-top-plate"][0], name="top_plate",
        loc=cq.Location((x0, y0, z + RISER_H - LOC_T)))
CRADLE = cradle_parts_deck()
for nm, shp, mat, route in CRADLE:
    asm.add(shp, name=nm)
asm.export(str(OUT / "ARM-INT_riser-assembly.step"))
print(f"\nArm base plane: deck + {PEDESTAL_TOP + RISER_H:.2f} mm (calcs A5).")
# cradle part STEPs (deck frame) and their report rows
print("\n| Cradle part | Route | Material | Bounding box x × y × z (mm) | Volume (cm³) | Mass (g) |")
print("|---|---|---|---|---|---|")
for nm, shp, mat, route in CRADLE:
    bb = shp.val().BoundingBox()
    vol = shp.val().Volume() / 1000
    mass = vol * DENS[mat]
    report[nm] = dict(bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)], vol=vol, mass=mass, route=route)
    print(f"| {nm} | {route} | {mat} | {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} | {vol:.1f} | {mass:.0f} |")
    if nm.split(" ")[0] == "ARM-INT-P07":
        cq.exporters.export(shp, str(OUT / "ARM-INT-P07_park-cradle-base.step"))
    if nm.split(" ")[0] in ("ARM-INT-P10", "ARM-INT-P11"):   # milled parts, deck frame
        cq.exporters.export(shp, str(OUT / f"{nm.split(' ')[0]}_park-cradle-cantilever-{nm.split()[-1]}.step"))
for seat in SEATS:            # the printed heads in their own (seat) frame
    hid = HEAD_ID[seat["link"]]
    cq.exporters.export(cradle_head(seat), str(OUT / f"{hid}_park-cradle-head-{seat['link']}.step"))
print(f"Head fillets (outer edges): {FILLETS} mm")
report["cradle_fixing"] = {k: (v if not isinstance(v, list) else [list(map(lambda x: round(x, 1), t)) if isinstance(t, tuple) else t for t in v]) for k, v in CRADLE_FIX.items()}
print(f"\nCradle base plate: 3-2-1 on the deck grid: pin {CRADLE_FIX['pin']}, clamp bolts {CRADLE_FIX['bolts']}, column feet "
      f"{[tuple(round(v, 1) for v in f) for f in CRADLE_FIX['feet']]}")
print("STEP files written:", ", ".join(sorted(p.name for p in OUT.glob("*.step"))))
(HERE / "cad_report.json").write_text(json.dumps(report, indent=1))

# ---------------------------------------------------------------- ADR-0018 export (local frame)
# Local frame: origin on the arm axis at the FRM-BAS pedestal top (bench z = 192.53), X/Y parallel to the deck.
# Contents: the riser parts, the park cradle, and the B601-DM drawn as one oriented box per link (bounding box of the
# vendor collision mesh in each link frame) at the park pose of calcs/park_cradle.py, with the ARM-ATC master and the fork
# envelope on the flange. The arm boxes are a visual stand-in, not the vendor CAD.
import sys  # noqa: E402

import numpy as np  # noqa: E402
from OCP.gp import gp_Trsf  # noqa: E402

sys.path.insert(0, str(HERE.parent / "calcs"))
import arm_model as AM  # noqa: E402

EXPORT = OUT / "export"
EXPORT.mkdir(exist_ok=True)


def located(shape, T):
    """Apply a 4x4 transform (metres -> mm) to a CadQuery shape."""
    tr = gp_Trsf()
    R = T[:3, :3]
    p = T[:3, 3] * 1000
    tr.SetValues(R[0, 0], R[0, 1], R[0, 2], p[0], R[1, 0], R[1, 1], R[1, 2], p[1], R[2, 0], R[2, 1], R[2, 2], p[2])
    return shape.val().moved(cq.Location(tr))


ex = cq.Assembly(name="ARM-INT")
ex.add(parts["ARM-INT-P02_riser-bottom-plate"][0], name="ARM-INT-P02 riser bottom plate", loc=cq.Location((0, 0, 0)))
ex.add(parts["ARM-INT-C01_riser-tube"][0], name="ARM-INT-C01 riser tube", loc=cq.Location((0, 0, LOC_T)))
ex.add(parts["ARM-INT-P01_riser-top-plate"][0], name="ARM-INT-P01 riser top plate",
       loc=cq.Location((0, 0, RISER_H - LOC_T)))
for nm, shp, mat, route in CRADLE:     # deck frame -> export frame (arm axis on the pedestal top)
    ex.add(shp.translate((-ARM_XY[0], -ARM_XY[1], -PEDESTAL_TOP)), name=nm)
mount = AM.Mount(x=0.0, y=0.0, z=0.0, riser=RISER_H / 1000)
q = np.array(PARK["q_deg"]) * AM.D2R
frames = AM.fk_frames(q, mount)
for i, name in enumerate(AM.LINK_NAMES):
    P = AM.LINK_PTS[name][:, :3] * 1000
    lo, hi = P.min(0), P.max(0)
    box = cq.Workplane("XY").box(*(hi - lo)).translate(tuple((lo + hi) / 2))
    ex.add(cq.Workplane().add(located(box, frames[i])), name=f"B601-DM {name} (simplified)")
fl = AM.flange(q, mount)
master = cq.Workplane("XY").circle(30).extrude(AM.ATC * 1000)
ex.add(cq.Workplane().add(located(master, fl)), name="ARM-ATC master (ref envelope)")
ex.export(str(EXPORT / "ARM-INT.step"))
print(f"\nADR-0018 export: export/ARM-INT.step (local frame: arm axis at the pedestal top; arm in the park pose "
      f"{PARK['q_deg']} deg, links as boxes; park cradle parts named 'ARM-INT-P07..P11/C12..C14 park cradle ...')")
