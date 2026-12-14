#!/usr/bin/env python3
"""MCore EA rev A (MCORE-101): build cad/enable_adapter.step and cad/ea_on_v4.step, and check fit.

    python3 build_ea_on_v4.py       # needs CadQuery (tools/requirements.txt) and kicad-cli on PATH

Frame: KiCad board coordinates of the v4 control board (the adapter PCB was drawn in the same coordinates), STEP
convention x right, y = -KiCad y, z up; z = 0 is the BOTTOM face of the adapter PCB.

* Adapter: KiCad STEP export of kicad/enable_adapter.kicad_pcb without J2/J3 (KiCad's exporter mirrors the model of
  these bottom-mounted headers), plus the KiCad PinHeader_1x20 model placed here: plastic (2.54 mm) under the adapter,
  3 mm tail up through the adapter, 6 mm mating pins down into the v4 A1 holes.
* Pico 2 header pins (A1 model) are cut 1.0 mm below the adapter: the build note says to trim them flush.
* v4: KiCad STEP export of the upstream ControlBoard_v1.kicad_pcb (read-only) without its own A1, top face at
  z = -2.54 (sits on the header plastic). U4 (5 V buck module, no 3D model upstream) is an envelope box
  17.5 x 12.5 x 4.0 mm on its courtyard (height UNVERIFIED, Mini-360-class module).
Prints every adapter-vs-v4 interference volume (must be 0) and the key heights.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
EA = HERE.parent / "kicad" / "enable_adapter.kicad_pcb"
V4 = Path(os.environ.get("V4_PCB", "/Users/raybello/Github/MicroManipulatorStepper/electronics/control_board/"
                         "ControlBoard_v1.kicad_pcb"))
MODELS = Path(os.environ.get("KICAD10_3DMODEL_DIR", "/Users/raybello/Library/Application Support/Backplane/hub/"
                             "kicad/10.99.0-bp.13.5/KiCad.app/Contents/SharedSupport/3dmodels"))
HEADER = MODELS / "Connector_PinHeader_2.54mm.3dshapes" / "PinHeader_1x20_P2.54mm_Vertical.step"
PLASTIC = 2.54            # header insulator height = gap between v4 top and adapter bottom
V4_T = 1.51               # v4 board thickness as exported (STEP z 0..1.51)
PICO_TRIM = -1.0          # Pico header pins cut this far below the adapter


def kicad_step(pcb, out, filt, extra=()):
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--output", str(out), "--force", "--subst-models",
                    "--no-dnp", "--component-filter", filt, *extra, str(pcb)], check=True,
                   stdout=subprocess.DEVNULL)
    return cq.importers.importStep(str(out))


def header(x, y_kicad, pins_toward_plus_kicad_y):
    h = cq.importers.importStep(str(HEADER))
    # model pins run along STEP -y (= KiCad +y); flip upside down so the plastic is below z = 0
    h = h.rotate((0, 0, 0), (0, 1, 0), 180) if pins_toward_plus_kicad_y else h.rotate((0, 0, 0), (1, 0, 0), 180)
    return h.translate((x, -y_kicad, 0))


def main():
    tmp = Path(tempfile.mkdtemp())
    board = kicad_step(EA, tmp / "ea_board.step", "A1,J1,U*,R*,C*,D*")
    # trim the Pico header pins under the adapter
    keep = cq.Workplane("XY").box(400, 400, 100, centered=(True, True, False)).translate((170, -95, PICO_TRIM))
    board_trimmed = board.intersect(keep) if PICO_TRIM is not None else board
    j2 = header(181.36, 121.75, False)   # J2: pin 1 at y 121.75, pin 20 at 73.49 (toward -KiCad y)
    j3 = header(163.58, 73.49, True)     # J3: pin 1 at y 73.49, pin 20 at 121.75
    ea = cq.Assembly(name="enable_adapter")
    ea.add(board_trimmed, name="EA_PCB_and_parts", color=cq.Color(0.1, 0.45, 0.2))
    ea.add(j2, name="J2_header_bottom", color=cq.Color(0.15, 0.15, 0.15))
    ea.add(j3, name="J3_header_bottom", color=cq.Color(0.15, 0.15, 0.15))
    ea.save(str(HERE / "enable_adapter.step"))

    v4 = kicad_step(V4, tmp / "v4.step", "C1,C2,C3,D2,J1,J2,J3,J4,J5,J7,U1,U2,U3",
                    ("-D", f"KICAD9_3DMODEL_DIR={MODELS}"))
    dz = -PLASTIC - V4_T
    v4 = v4.translate((0, 0, dz))
    u4 = (cq.Workplane("XY").box(17.5, 12.5, 4.0, centered=(True, True, False))
          .translate((169.93, -57.48, dz + V4_T)))
    asm = cq.Assembly(name="ea_on_v4")
    asm.add(ea, name="enable_adapter")
    asm.add(v4, name="v4_control_board", color=cq.Color(0.2, 0.3, 0.6))
    asm.add(u4, name="v4_U4_buck_envelope_UNVERIFIED", color=cq.Color(0.6, 0.6, 0.6, 0.6))
    asm.save(str(HERE / "ea_on_v4.step"))

    # fit check: every adapter-side solid (PCB, parts, Pico, J1, header plastic+pins) vs every v4 solid;
    # boolean only where bounding boxes overlap
    ea_solids = list(board_trimmed.val().Solids()) + list(j2.val().Solids()) + list(j3.val().Solids())
    v4_parts = list(v4.val().Solids()) + [u4.val()]
    hits = []
    for a in ea_solids:
        ba = a.BoundingBox()
        for b in v4_parts:
            bb = b.BoundingBox()
            if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin \
                    or ba.zmax < bb.zmin or bb.zmax < ba.zmin:
                continue
            try:
                v = a.intersect(b).Volume()
            except Exception:
                v = -1.0
            if abs(v) > 1e-3:
                hits.append((round(v, 3), [round(c, 2) for c in (bb.xmin, bb.xmax, -bb.ymax, -bb.ymin)]))
    bb_ea = board_trimmed.val().BoundingBox()
    bb_v4 = v4.val().BoundingBox()
    print(f"adapter+Pico top above v4 top: {bb_ea.zmax - dz - V4_T:.2f} mm")
    print(f"adapter bottom above v4 top: {0 - (dz + V4_T):.2f} mm")
    print(f"adapter xy: x {bb_ea.xmin:.2f}..{bb_ea.xmax:.2f}, y {-bb_ea.ymax:.2f}..{-bb_ea.ymin:.2f} (KiCad y)")
    print(f"v4 board xy: x {bb_v4.xmin:.2f}..{bb_v4.xmax:.2f}")
    print(f"interferences (mm3, v4 part box in KiCad x/y): {hits}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
