#!/usr/bin/env python3
"""WET-BNC in context: WET-EXH cutaway STEP (bench frame, roof/front wall/cabinet top hidden, merged PR #50) + the
WET-BNC export placed at (195, 690, 186.18), lid raised, with the reference wafer and the ARM-WEE paddle at release.
Writes a scratch STEP (not committed, regenerated) for tools/render.py:

    python3 bnc_context.py <out.step>
"""
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bnc_cad as B  # noqa: E402

REPO = HERE.parents[5]
EXH = REPO / "stations/wet-station/units/extraction-containment/02-design/cad/step/WET-EXH_cutaway.step"
asm = cq.Assembly(name="WET-BNC-context")
ex = cq.importers.importStep(str(EXH))
for i, s in enumerate(ex.vals()):
    asm.add(cq.Workplane("XY").add(s), name=f"WET-EXH cutaway {i}")
off = (B.BX0, B.BY0, B.P.DECK_TOP_Z)
for n, w in B.unit_shapes(lid_lift=B.P.LID_STROKE):
    v = w.val() if hasattr(w, "val") else w
    asm.add(cq.Workplane("XY").add(v.translate(cq.Vector(*off))), name=n)
p, _ = B.handoff_path(0.65)
asm.add(B.fork_at(p, False).translate(off), name="ARM-WEE paddle at release (reference)")
asm.add(B.WAFER.translate(off), name="ref wafer on the chuck")
asm.export(sys.argv[1])
print("wrote", sys.argv[1])
