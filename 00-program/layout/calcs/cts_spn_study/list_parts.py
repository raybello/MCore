"""List the parts of the given units with their bench-frame bounding boxes:  python list_parts.py UNIT,UNIT"""
import sys
from mcore_orc.twin import geometry as G
geo = G.load_cell()
for p in geo.parts:
    if p.unit in sys.argv[1].split(","):
        lo, hi = p.verts.min(0), p.verts.max(0)
        print(f"{p.unit:8s} {p.name[:45]:45s} x {lo[0]:6.0f}-{hi[0]:6.0f}  y {lo[1]:6.0f}-{hi[1]:6.0f}  z {lo[2]:6.0f}-{hi[2]:6.0f}")
