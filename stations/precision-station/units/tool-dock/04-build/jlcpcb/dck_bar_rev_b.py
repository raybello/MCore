"""DCK-BAR rev B: side slide-in dock. Called by 00-program/bom/calcs/jlc_cnc_package.py (dck_mods), which writes
DCK-BAR.step / .pdf / _renders.png beside this file for ORD-018.

Rev B (owner decision 2026-12-14, PR #65 option 2, objective fixed).

Applied after the rev A order modifications (00-program/bom/calcs/jlc_cnc_package.py dck_mods: posts rebuilt per
design.md 2, 2 x M2 cup holes). Frame Fz (dck_params.py). Rev B changes, all material removal except the filled
column opening:
  1. pad back edge y -25 -> -41.5 (REV_B_BACK_Y): the scribe column now hangs behind the pad (PRS-T1S rev B)
  2. the tool lower-body opening (|x| <= 9 from y -55) is filled: no tool part passes through the pad any more;
     the Ø15.2 cup bore and the Ø22.4 x 3 counterbore are re-cut
  3. lead-in posts: the back pair (on the removed strip) and the -X side post (on the slide path) are removed; the
     front pair moves out to |x| 8...16 (the T1S-ADB strap passes between them with 3 mm); the front pair and the +X
     side post (end stop of the +X slide) are cut to z 41.5 (straight to 40.5, 45 deg x 1.0 inner chamfer): the plate underside passes over
     them with 2.5 mm at the 4.5 mm slide lift and they still guide the last 2 mm of the drop
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "02-design/calcs"))
import dck_params as P  # noqa: E402

REV_B_BACK_Y = -41.5          # pad back edge (3.5 mm to the T1S rev B column seated, >= 2.5 in the 3 deg rock)
REV_B_POST_TOP = 41.5         # post top
REV_B_POST_STRAIGHT = 40.5    # straight inner face up to here, 45 deg chamfer above
SLIDE_LIFT = 4.5              # ICD-02 2.3 rev B: X slide height of the ball plate above its seat
SLIDE_X = 34.0                # slide length: the tool comes down at x -34 and slides +X onto the seat
SLIDE_SIDE = -1               # the tool approaches from -X (ARM-INT J4 margin 13.2 deg there vs 9.3 deg from +X)

OLD_POSTS = [(-14, -6, -32.5, -28.5), (6, 14, -32.5, -28.5), (-32.5, -28.5, -6, 6), (28.5, 32.5, -6, 6),
             (-21, -13, 28.5, 32.5), (13, 21, 28.5, 32.5)]          # rel C, rev A (dck_cad.py / dck_mods)
# rev B posts rel C: (x0, x1, y0, y1, inner-face normal)
NEW_POSTS = [(-16, -8, -32.5, -28.5, (0, 1)), (8, 16, -32.5, -28.5, (0, 1)), (28.5, 32.5, -6, 6, (-1, 0))]


def _post(cx, cy, x0, x1, y0, y1, nrm, z1):
    post = cq.Solid.makeBox(x1 - x0, y1 - y0, REV_B_POST_TOP - z1 + 0.01, cq.Vector(cx + x0, cy + y0, z1 - 0.01))
    c = REV_B_POST_TOP - REV_B_POST_STRAIGHT
    zt = REV_B_POST_TOP
    if nrm[1] != 0:
        yf = cy + (y1 if nrm[1] > 0 else y0)
        sg = -1 if nrm[1] > 0 else 1
        w = cq.Workplane("YZ").polyline([(yf, zt - c), (yf, zt + 0.1), (yf + sg * (c + 0.1), zt + 0.1)]).close() \
            .extrude(x1 - x0 + 2).translate((cx + x0 - 1, 0, 0))
    else:
        xf = cx + (x1 if nrm[0] > 0 else x0)
        sg = -1 if nrm[0] > 0 else 1
        w = cq.Workplane("XZ").polyline([(xf, zt - c), (xf, zt + 0.1), (xf + sg * (c + 0.1), zt + 0.1)]).close() \
            .extrude(-(y1 - y0 + 2)).translate((0, cy + y0 - 1, 0))
    return post.cut(w.val())


def rev_b(s):
    """s: the rev A DCK-BAR solid (order STEP of 2026-12-14). Returns the rev B solid."""
    cx, cy = P.DOCK_C
    z0, z1 = P.BAR_Z
    for x0, x1, y0, y1 in OLD_POSTS:
        s = s.cut(cq.Solid.makeBox(x1 - x0 + 0.04, y1 - y0 + 0.04, 20, cq.Vector(cx + x0 - 0.02, cy + y0 - 0.02, z1 + 0.001)))
    s = s.cut(cq.Solid.makeBox(2 * P.CENTRE_X_HALF + 2, 30, 40, cq.Vector(-P.CENTRE_X_HALF - 1, REV_B_BACK_Y, z0 - 5)))
    s = s.fuse(cq.Solid.makeBox(2 * P.OPENING_HALF_X + 0.2, REV_B_BACK_Y - (cy + P.OPENING_Y_REL) + 0.1, z1 - z0,
                                cq.Vector(-P.OPENING_HALF_X - 0.1, cy + P.OPENING_Y_REL - 0.1, z0)))
    s = s.cut(cq.Solid.makeCylinder(7.6, z1 - z0 + 0.2, cq.Vector(cx, cy, z0 - 0.1)))
    s = s.cut(cq.Solid.makeCylinder(11.2, 3.1, cq.Vector(cx, cy, z0 - 0.1)))
    for x0, x1, y0, y1, nrm in NEW_POSTS:
        s = s.fuse(_post(cx, cy, x0, x1, y0, y1, nrm, z1))
    return s.clean()

