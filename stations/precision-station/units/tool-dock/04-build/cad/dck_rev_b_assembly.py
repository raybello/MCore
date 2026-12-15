#!/usr/bin/env python3
"""PRS-DCK rev B assembly for the cell (placements.yaml) and the renders: 02-design/cad/PRS-DCK_assembly.step
without its DCK-BAR and ref_* parts, plus the rev B order STEP ../jlcpcb/DCK-BAR.step (ORD-018).

    /Users/raybello/.venvs/mcore-cad/bin/python dck_rev_b_assembly.py      # -> PRS-DCK_revB_assembly.step
"""
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(REPO / "tools"))
import render as R  # noqa: E402

asm = cq.Assembly(name="PRS-DCK-revB")
for p in R.read_step(HERE.parents[1] / "02-design/cad/PRS-DCK_assembly.step"):
    if p.name.startswith(("ref_", "DCK-BAR")):
        continue
    asm.add(cq.Shape.cast(p.shape), name=p.name)
asm.add(cq.importers.importStep(str(HERE.parent / "jlcpcb/DCK-BAR.step")).val(), name="DCK-BAR")
out = HERE / "PRS-DCK_revB_assembly.step"
asm.save(str(out))
bb = asm.toCompound().BoundingBox()
print(f"wrote {out.name}: bbox x {bb.xmin:.1f}..{bb.xmax:.1f}, y {bb.ymin:.1f}..{bb.ymax:.1f}, z {bb.zmin:.2f}..{bb.zmax:.2f}")
