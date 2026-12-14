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
  ARM-INT-P04  park rest (AD5M PETG with a TPU pad), on the riser at the park-pose contact point
  ARM-INT-P05  teach pin tool: ICD-04 tool plate blank + Ø3 hardened pin, for teaching (R04)
  ARM-INT-P06  DIN-rail carrier for the USB-CAN adapter and the power discharge module (AD5M PETG)
The parameters below come from ../calcs (riser height, park contact point) and ICD-04 (tool plate).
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


def park_rest():
    """Post clamped to the riser tube side with 2 x M4 into rivet nuts, carrying a vee cradle that the forearm
    (link3) rests in at the park pose; TPU pad 3 mm in the vee (separate print)."""
    cz = PARK["contact_z"] - PEDESTAL_TOP - 2.0     # 2 mm below the contact (calcs F2)
    reach = PARK["contact_r"] - TUBE / 2             # horizontal distance from the tube face to the contact
    arm = (cq.Workplane("XY").rect(reach + 10, 30).extrude(12).translate(((reach + 10) / 2, 0, cz - 12)))
    vee = (cq.Workplane("YZ").polyline([(-25, 0), (25, 0), (25, 18), (0, 4), (-25, 18)]).close().extrude(30)
           .translate((reach - 15, 0, cz - 4)))
    back = cq.Workplane("XY").rect(6, 30).extrude(60).translate((3, 0, cz - 60))
    back = back.cut(cq.Workplane("YZ").pushPoints([(0, cz - 45), (0, cz - 20)]).circle(2.25).extrude(10))
    return arm.union(vee).union(back)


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
parts["ARM-INT-P04_park-rest"] = (park_rest(), "print-ad5m", "PETG")
parts["ARM-INT-P05_teach-pin-tool"] = (teach_pin_tool(), "mill-carvera", "6061")
parts["ARM-INT-P06_din-carrier"] = (din_carrier(), "print-ad5m", "PETG")

DENS = {"6061-T6": 2.70, "6061": 2.70, "PETG": 1.27}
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
az = math.radians(PARK["contact_az_deg"])
asm.add(parts["ARM-INT-P04_park-rest"][0], name="park_rest",
        loc=cq.Location((x0 + TUBE / 2 * math.cos(az), y0 + TUBE / 2 * math.sin(az), z), (0, 0, 1),
                        PARK["contact_az_deg"]))
asm.export(str(OUT / "ARM-INT_riser-assembly.step"))
print(f"\nArm base plane: deck + {PEDESTAL_TOP + RISER_H:.2f} mm (calcs A5).")
print("STEP files written:", ", ".join(sorted(p.name for p in OUT.glob("*.step"))))
(HERE / "cad_report.json").write_text(json.dumps(report, indent=1))

# ---------------------------------------------------------------- ADR-0018 export (local frame)
# Local frame: origin on the arm axis at the FRM-BAS pedestal top (bench z = 192.53), X/Y parallel to the deck.
# Contents: the riser parts, the park rest, and the B601-DM drawn as one oriented box per link (bounding box of the
# vendor collision mesh in each link frame) at the park pose of calcs F2, with the ARM-ATC master and the fork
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
az = math.radians(PARK["contact_az_deg"])
ex.add(parts["ARM-INT-P04_park-rest"][0], name="ARM-INT-P04 park rest",
       loc=cq.Location((TUBE / 2 * math.cos(az), TUBE / 2 * math.sin(az), 0), (0, 0, 1), PARK["contact_az_deg"]))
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
      f"{PARK['q_deg']} deg, links as boxes)")
