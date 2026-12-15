#!/usr/bin/env python3
"""ARM-RCK PM round 3 (SW-ORC finding F1, MCORE-226): exact BRepExtrema clearances of the relocated slot-5 fork cradle
(RCK-M02 yoke, column, tie-rod, balls, posts, sensor, base plate E + pads, from export/ARM-RCK.step) and the parked
ARM-WEE fork (its export STEP at its placements.yaml pose) to every neighbouring body, from the STEP exports as
placed by 00-program/layout/placements.yaml (the same loader as tools/assemble_cell.py).

PRS units at the extremes of their motion (PM condition 2): PRS-CXY, PRS-FST and PRS-CHK moved rigidly to the 9
corners of the PRS-CXY hard stops (+-26.5 mm in X and Y, PRS-CXY design C9; conservative: the whole CXY assembly
moves, its fixed base too); the PRS-DCK bar and a tool parked in the dock (PRS-T1S rev B, docked) as placed.
Rule: >= 20 mm to other stations (ICD-03 3.4 path rule as applied to parked bodies, ARM-RCK-R12), >= 5 mm to other
rack slots (Q2c).

    python3 rck_f1_brep_check.py > rck_f1_brep_check_output.txt      # ~5 min; shared CAD venv
"""
import fnmatch
import itertools
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402
from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
from OCP.TopoDS import TopoDS_Compound  # noqa: E402

LAY = yaml.safe_load((ROOT / "00-program/layout/placements.yaml").read_text())
UNITS = {u["id"]: u for u in yaml.safe_load((ROOT / "00-program/units.yaml").read_text())["units"]}
FRAMES = LAY.get("frames") or {}
CXY_STOP = 26.5


def frame_m(name, depth=0):
    if not name:
        return np.eye(4)
    f = FRAMES[name]
    return frame_m(f.get("frame"), depth + 1) @ R.transform(f.get("position", [0, 0, 0]), f.get("rotation", [0, 0, 0]))


def unit_parts(uid):
    e = LAY["units"][uid]
    m = frame_m(e.get("frame")) @ R.transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))
    exp = ROOT / UNITS[uid]["path"] / "02-design/cad/export" / f"{uid}.step"
    step = exp if exp.exists() else (ROOT / e["step"] if e.get("step") else None)
    if step is None or not step.exists():
        lo, hi = e["envelope"]["min"], e["envelope"]["max"]
        import cadquery as cq
        b = cq.Workplane("XY").box(*(np.subtract(hi, lo)), centered=False).translate(tuple(lo)).val().wrapped
        return [(f"{uid} envelope", b)]
    skip = e.get("exclude") or []
    out = []
    for p in R.read_step(step):
        if any(fnmatch.fnmatch(p.name.split("/")[-1], s) for s in skip):
            continue
        out.append((p.name, R.move_shape(p.shape, m)))
    return out


def compound(shapes):
    b, c = BRep_Builder(), TopoDS_Compound()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a, b)
    d.Perform()
    return d.Value()


def nearest(group_a, parts_b):
    best = (9e9, "")
    for nb, sb in parts_b:
        v = dist(group_a, sb)
        if v < best[0]:
            best = (v, nb.split("/")[-1])
    return best


rck = unit_parts("ARM-RCK")
s5 = [(n, s) for n, s in rck if " s5" in n or ((" base plate E" in n) or (" pads E" in n))]
others = [(n, s) for n, s in rck if (n, s) not in s5]
fork = unit_parts("ARM-WEE")
CR = compound([s for _, s in s5])
ALL = compound([s for _, s in s5] + [s for _, s in fork])
print("ARM-RCK slot 5 fork cradle (PM round 3, MCORE-226): exact BRepExtrema on the STEP exports as placed")
print(f"  slot 5 parts: {', '.join(n.split('/')[-1] for n, _ in s5)}")
print(f"  parked fork: ARM-WEE export at {LAY['units']['ARM-WEE']['position']}, rot {LAY['units']['ARM-WEE']['rotation']}")
rows = []


def row(label, group, parts, rule):
    v, nb = nearest(group, parts)
    rows.append((label, v, nb, rule))
    print(f"  {label:58s} {v:8.2f} mm  ({nb})  rule >= {rule:.0f}: {'meets' if v >= rule else 'BELOW'}", flush=True)


print("\nStatic bodies (cradle + parked fork)")
for uid in ("PRS-MFR", "PRS-OPT", "PRS-DCK", "PRS-T1S", "FDR-TAP", "FDR-TRY", "FDR-UPC", "CTS-SPN", "ARM-INT"):
    rule = 20.0
    row(f"{uid}{' (tool parked in the dock)' if uid == 'PRS-T1S' else ''}", ALL, unit_parts(uid), rule)
row("other rack slots and the accessory block (ARM-RCK)", ALL, others, 5.0)
print(f"\nPRS-CXY / PRS-FST / PRS-CHK moved to the 9 corners of the PRS-CXY hard stops (+-{CXY_STOP} mm)")
moving = unit_parts("PRS-CXY") + unit_parts("PRS-FST") + unit_parts("PRS-CHK")
worst = (9e9, None, "")
for dx, dy in itertools.product((-CXY_STOP, 0.0, CXY_STOP), repeat=2):
    m = R.transform((dx, dy, 0.0), (0, 0, 0))
    v, nb = nearest(ALL, [(n, R.move_shape(s, m)) for n, s in moving])
    print(f"    corner ({dx:+5.1f}, {dy:+5.1f}): {v:7.2f} mm ({nb})", flush=True)
    if v < worst[0]:
        worst = (v, (dx, dy), nb)
rows.append(("PRS-CXY + FST + CHK at the worst hard-stop corner", worst[0], worst[2], 20.0))
print(f"  worst corner {worst[1]}: {worst[0]:.2f} mm ({worst[2]})  rule >= 20: {'meets' if worst[0] >= 20 else 'BELOW'}")
print(f"\nResult: smallest margin {min(v - r for _, v, _, r in rows):+.2f} mm over the rule; "
      f"{'every body meets its rule' if all(v >= r for _, v, _, r in rows) else 'RULE NOT MET'}")
