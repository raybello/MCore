#!/usr/bin/env python3
"""Option 1 check (objective Z retract, DCK-BAR unchanged): sweep the merged tool straight up from the seat to the
lift L, then 150 mm along -Y, with the PRS-OPT slide group raised by R; report the smallest R and L with zero
interference outside the dock-internal MCORE-128 overlaps (those are PRS-T1S fixes and are listed separately).

    /Users/raybello/.venvs/mcore-cad/bin/python options_check.py > options_check_output.txt
"""
import numpy as np

import dock_scene as D
from dock_scene import R

static, opt_slide, tool, master = D.build_scene()
moving = tool + master
print("Option 1 (motorised objective retract, dock unchanged): swept tool + master, vertical 0 -> L then -Y 150 at L")
L0, first = D.retreat_min_lift(moving, static, (0, -150, 0))
print(f"  lowest lift L for a clear -Y retreat (tool + master vs dock, stack, frame): {L0} mm")
for m, s, vol, loc in sorted(first or [], key=lambda x: -x[2])[:8]:
    print(f"    at L = {L0 - 0.5}: {m} x {s} {vol:.1f} mm3 near Fz {np.round(loc.mean(0), 1).tolist()}")
L = L0 + 1.0                       # 1 mm over the post tops
for Rz in (L - 6.5 + 1.0, L - 6.5 + 2.0):   # vertical limit at focus is 6.5 mm (dock_scene_output.txt)
    scene = static + [b.moved(R.transform((0, 0, float(Rz)))) for b in opt_slide]
    up = D.swept_hits(moving, scene, np.eye(4), (0, 0, L), step=1.0)
    up = [h for h in up if not h[1].startswith("PRS-DCK")]        # dock overlaps: MCORE-128, listed below
    back = D.swept_hits(moving, scene, R.transform((0, 0, L)), (0, -150, 0), step=1.0)
    moved = [b.moved(R.transform((0, 0, L))) for b in moving]
    mins = [r["clr"] for r in D.check(moved, [b for b in scene if b.unit == "PRS-OPT"])]
    print(f"  L = {L:.1f}, objective raised R = {Rz:.1f} mm above focus: vertical sweep {len(up)} hits, "
          f"-Y retreat {len(back)} hits; min clearance to PRS-OPT at the top of the lift "
          f"{min(mins) if mins else '> 5'} mm")
    for h in up + back:
        print(f"    {h[0]} x {h[1]} {h[2]:.1f} mm3")
print("\nDock-internal overlaps on the vertical sweep 0 -> 45 (PRS-T1S geometry vs DCK, MCORE-128):")
for m, s, vol, loc in D.swept_hits(tool, static, np.eye(4), (0, 0, 45.0)):
    if s.startswith("PRS-DCK"):
        print(f"  {m} x {s}: swept {vol:.1f} mm3 near Fz {np.round(loc.mean(0), 1).tolist()}")
