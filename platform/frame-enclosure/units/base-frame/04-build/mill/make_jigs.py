"""Kit-1 Carvera parts for the frame and enclosure build (FRM-BAS 04-build; AGENTS.md 3b, route mill-carvera).

  BAS-J01  band-hole drill guide: straddles a 2020 cage rail (20.4 mm channel, 12 deep) and guides the Ø6.6 drill
           square through the rail at each of the 38 band-hole positions transferred from the deck (FRM-ENC step E1).
  BAS-J02  tap guide block: Ø6.1 bore keeps the M6 hand tap square to the 6.35 mm deck (36 hold-downs now, station
           holes later; 03-review D1). A 12 mm shoulder recess clears the tap's square drive.
  ENC-G01  door-frame corner gusset (x8): 1/8 in 6061 L-plate, legs 60 x 19, 2 x Ø4.5 per leg for M4 into rivnuts in
           the 3/4 in tube (FRM-ENC bom C02 "4 corner gussets per door").
All 6061-T6, inside 300 x 200 x 130, internal radii >= 0.8 mm (1/8 in tool), 1 setup each (J01: 2).

Run:  /Users/raybello/.venvs/mcore-cad/bin/python make_jigs.py   -> BAS-J01.step, BAS-J02.step, ENC-G01.step
"""
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent


def j01():
    blk = cq.Workplane("XY").box(60, 40, 30, centered=(True, True, False))
    chan = cq.Workplane("XY").box(60, 20.4, 12, centered=(True, True, False))
    blk = blk.cut(chan)
    return blk.faces(">Z").workplane().hole(6.6)


def j02():
    blk = cq.Workplane("XY").box(40, 40, 25, centered=(True, True, False))
    blk = blk.faces(">Z").workplane().hole(6.1)
    return blk.faces(">Z").workplane().hole(12.0, 5.0)


def g01():
    t, leg, w = 3.175, 60.0, 19.0
    a = cq.Workplane("XY").box(leg, w, t, centered=False)
    b = cq.Workplane("XY").box(w, leg, t, centered=False)
    g = a.union(b)
    pts = [(15, w / 2), (45, w / 2), (w / 2, 30), (w / 2, 50)]
    return g.faces(">Z").workplane(origin=(0, 0, t)).pushPoints(pts).hole(4.5)


if __name__ == "__main__":
    for name, fn in (("BAS-J01", j01), ("BAS-J02", j02), ("ENC-G01", g01)):
        s = fn().val()
        cq.exporters.export(s, str(HERE / f"{name}.step"))
        bb = s.BoundingBox()
        print(f"{name}: {s.Volume() / 1000:.2f} cm3, bbox {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
