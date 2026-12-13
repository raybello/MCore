#!/usr/bin/env python3
"""Generate PRS-OPT made parts and an envelope assembly as STEP (CadQuery >= 2.4).

    pip install cadquery
    python3 build_cad.py            # writes *.step and cad_report.md next to this file

Parts:
  OPT-BODY  optics body, 6061, Carvera (objective clamp, beam cavity, BS cross-bore, tube clamp, tongue)
  OPT-BP    back plate, 6061, Carvera (bridge interface, focus groove, jack-screw lip)
  OPT-BSI   beamsplitter insert, PETG, AD5M (outside the sensitivity path, calcs §5)
  prs_opt_assembly.step  made parts + COTS envelopes (objective, tube train, camera, LED) at nominal focus
All dimensions come from prs_opt_params.py. Coordinates: see that file.
"""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq

import prs_opt_params as P

HERE = Path(__file__).resolve().parent
AL_DENSITY = 2.70e-3   # g/mm³ 6061
PETG_DENSITY = 1.27e-3


def zcyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def xcyl(d, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(d / 2).extrude(x1 - x0)


def ycyl(d, y0, y1, x=0.0, z=0.0):
    # XZ workplane normal is -Y; build along +Y by negative extrude
    return cq.Workplane("XZ").workplane(offset=-y0).center(x, z).circle(d / 2).extrude(-(y1 - y0))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def slot_y(x, zc, length, width, y0, y1):
    """Vertical (Z) slot through Y."""
    s = cq.Workplane("XZ").workplane(offset=-y0).center(x, zc).slot2D(length, width, angle=90).extrude(-(y1 - y0))
    return s


def body() -> cq.Workplane:
    z0, z1 = P.BODY_Z0, P.BODY_Z0 + P.BODY_H
    hw, hd = P.BODY_W / 2, P.BODY_D / 2
    b = box(-hw, hw, -hd, hd, z0, z1)
    b = b.edges("|Z and <Y").chamfer(P.CORE_CHAMFER)
    b = b.union(box(-P.FLANGE_W / 2, P.FLANGE_W / 2, hd, hd + P.FLANGE_T, z0, z1))
    b = b.union(box(-P.TONGUE_W / 2, P.TONGUE_W / 2, hd + P.FLANGE_T, hd + P.FLANGE_T + P.TONGUE_H, z0, z1))
    # axial bores
    shoulder = P.OBJ_PARFOCAL
    b = b.cut(zcyl(P.OBJ_BARREL_D + 0.02, z0 - 1, shoulder))                       # barrel clamp bore (H7 at finish)
    b = b.cut(zcyl(P.STUB_CLEAR_D, shoulder - 0.01, shoulder + P.OBJ_STUB_L + 1))   # thread stub clearance
    b = b.cut(zcyl(P.CAVITY_D, shoulder, z1 - P.TOP_BORE_DEPTH + 0.01))             # beam cavity
    b = b.cut(zcyl(P.SM1_BORE, z1 - P.TOP_BORE_DEPTH, z1 + 1))                       # tube-lens tube clamp
    # illumination / BS insert cross-bore along X
    b = b.cut(xcyl(P.SM1_BORE, -hw - 1, hw + 1, 0.0, P.PORT_Z))
    # split-clamp slits from the front face (-Y) and pinch-screw holes (M4: Ø3.3 tap / Ø4.5 clearance)
    b = b.cut(box(-P.SLIT_W / 2, P.SLIT_W / 2, -hd - 1, 0, z1 - P.TOP_BORE_DEPTH, z1 + 1))
    b = b.cut(box(-P.SLIT_W / 2, P.SLIT_W / 2, -hd - 1, 0, z0 - 1, shoulder))
    for zc in (z1 - P.TOP_BORE_DEPTH / 2, z0 + (shoulder - z0) / 2):
        b = b.cut(xcyl(3.3, -hw - 1, hw + 1, -hd + 3.5, zc))
    # set screws (M4 nylon tip) from the top into the cross-bore for the LED tube (+X)
    b = b.cut(zcyl(3.3, P.PORT_Z, z1 + 1, x=19.0))
    # M3 holes on the -X face to fix the BS insert flange
    for yy in (-18.5, 18.5):
        b = b.cut(xcyl(2.5, -hw - 1, -hw + 8, yy, P.PORT_Z))
    # focus clamp slots in the flange ears (M5), travel = SLOT_L - SLOT_W
    zc = z0 + P.BODY_H / 2
    ear_x = (P.BODY_W / 2 + P.FLANGE_W / 2) / 2
    for xx in (-ear_x, ear_x):
        b = b.cut(slot_y(xx, zc, P.SLOT_L, P.SLOT_W, hd - 1, hd + P.FLANGE_T + 1))
    return b


def backplate() -> cq.Workplane:
    y0 = P.BODY_D / 2 + P.FLANGE_T            # front face (towards optics)
    y1 = y0 + P.BP_T                           # back face = bridge front face
    z0, z1 = P.BP_Z0, P.BP_Z0 + P.BP_H
    hw = P.BP_W / 2
    p = box(-hw, hw, y0, y1, z0, z1)
    p = p.union(box(-hw, hw, y0 - P.LIP_D, y0, z0, z0 + P.LIP_H))          # jack-screw lip
    p = p.cut(box(-(P.TONGUE_W + 0.05) / 2, (P.TONGUE_W + 0.05) / 2, y0 - 1, y0 + P.TONGUE_H, z0 - 1, z1 + 1))  # focus groove
    ear_x = (P.BODY_W / 2 + P.FLANGE_W / 2) / 2
    zc = P.BODY_Z0 + P.BODY_H / 2
    for xx in (-ear_x, ear_x):
        p = p.cut(ycyl(4.2, y0 - 1, y1 + 1, xx, zc))                         # M5 tapped clamp holes
        p = p.cut(zcyl(4.2, z0 - 1, z0 + P.LIP_H + 1, x=xx, y=y0 - P.LIP_D / 2))  # M5 jack screws in lip
    for xx in (-P.M6_PITCH_X / 2, P.M6_PITCH_X / 2):
        for zz in P.M6_Z:
            p = p.cut(ycyl(6.6, y0 - 1, y1 + 1, xx, zz))                     # M6 clearance
            p = p.cut(ycyl(11.0, y0 - 1, y0 + 6.5, xx, zz))                  # counterbore from the front
    pw, ph, pd = P.BP_POCKET
    p = p.cut(box(-pw / 2, pw / 2, y1 - pd, y1 + 1, 120.0 - ph / 2, 120.0 + ph / 2))  # rear lightening pocket
    for zz in P.DOWEL_Z:
        p = p.cut(ycyl(4.0, y0 + P.TONGUE_H - 0.01, y1 + 1, 0.0, zz))        # Ø4 H7 dowels (ream)
    return p


def bs_insert() -> cq.Workplane:
    hw = P.BODY_W / 2
    d = P.SM1_BORE - 0.15                       # printed 0.15 mm under the bore (DR-07 spirit)
    ins = xcyl(d, -hw, 16.0, 0.0, P.PORT_Z)
    ins = ins.union(xcyl(46.0, -hw - 3.0, -hw, 0.0, P.PORT_Z))              # flange on the -X face
    # 45° seat plane x = (z - PORT_Z) - BS_T*sqrt2/2 ; keep material on the -X side of it
    off = P.BS_T * math.sqrt(2) / 2
    cutter = (cq.Workplane("XY").box(200, 200, 200)
              .translate((100, 0, 0))
              .rotate((0, 0, 0), (0, 1, 0), -45)
              .translate((-off, 0, P.PORT_Z)))
    ins = ins.cut(cutter)
    ins = ins.cut(zcyl(18.0, P.PORT_Z - 30, P.PORT_Z + 30))                 # imaging path clear aperture
    ins = ins.cut(xcyl(18.0, -hw + 4.0, 5.0, 0.0, P.PORT_Z))                # beam dump (blind, print in black)
    for yy in (-18.5, 18.5):
        ins = ins.cut(xcyl(3.4, -hw - 4, -hw + 1, yy, P.PORT_Z))            # M3 clearance
    return ins


def envelopes() -> dict[str, cq.Workplane]:
    d = P.derived()
    obj = zcyl(P.OBJ_BARREL_D, P.OBJ_WD, P.OBJ_PARFOCAL).union(
        zcyl(P.OBJ_STUB_D, P.OBJ_PARFOCAL, P.OBJ_PARFOCAL + P.OBJ_STUB_L))
    tube = zcyl(P.SM1_TUBE_OD, P.BODY_Z0 + P.BODY_H - P.TOP_BORE_DEPTH, d["camera_flange"])
    cam = box(-P.CAM_BODY / 2, P.CAM_BODY / 2, -P.CAM_BODY / 2, P.CAM_BODY / 2, d["camera_flange"], d["camera_top"])
    led = xcyl(P.SM1_TUBE_OD, P.BODY_W / 2 - 15, P.BODY_W / 2 + 45, 0.0, P.PORT_Z).union(
        xcyl(40.0, P.BODY_W / 2 + 45, P.BODY_W / 2 + 75, 0.0, P.PORT_Z))   # M590L4 heat sink envelope (UNVERIFIED)
    wafer = zcyl(100.0, -0.525, 0.0)
    return {"COTS objective": obj, "COTS tube train": tube, "COTS camera": cam, "COTS LED+collector": led,
            "wafer (ref)": wafer}


def bbox(w):
    bb = w.val().BoundingBox()
    return bb.xlen, bb.ylen, bb.zlen, bb


def main() -> None:
    parts = {
        "OPT-BODY": (body(), "opt_body.step", AL_DENSITY),
        "OPT-BP": (backplate(), "opt_backplate.step", AL_DENSITY),
        "OPT-BSI": (bs_insert(), "opt_bs_insert.step", PETG_DENSITY),
    }
    lines = ["# PRS-OPT CAD report (generated by build_cad.py)", "",
             "| Part | File | Size X × Y × Z (mm) | Volume (cm³) | Mass (g) |", "|---|---|---|---|---|"]
    asm = cq.Assembly(name="prs_opt")
    for name, (wp, fname, rho) in parts.items():
        cq.exporters.export(wp, str(HERE / fname))
        x, y, z, _ = bbox(wp)
        vol = wp.val().Volume()
        lines.append(f"| {name} | {fname} | {x:.1f} × {y:.1f} × {z:.1f} | {vol/1e3:.1f} | {vol*rho:.0f} |")
        asm.add(wp, name=name)
    for name, wp in envelopes().items():
        asm.add(wp, name=name, color=cq.Color(0.3, 0.3, 0.3, 0.6))
    asm.save(str(HERE / "prs_opt_assembly.step"))
    full = cq.Workplane().add([v[0].val() for v in parts.values()] + [w.val() for w in envelopes().values()][:-1])
    bb = cq.Compound.makeCompound([o for o in full.vals()]).BoundingBox()
    lines += ["", f"Assembly envelope excl. wafer: X {bb.xmin:.1f}…{bb.xmax:.1f}, Y {bb.ymin:.1f}…{bb.ymax:.1f}, "
              f"Z {bb.zmin:.1f}…{bb.zmax:.1f} mm (Z above the focal plane; +Y = bridge).", "",
              "Heights above the focal plane:", ""]
    lines += [f"* {k.replace('_', ' ')}: {v:.1f} mm" for k, v in P.derived().items()]
    (HERE / "cad_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
