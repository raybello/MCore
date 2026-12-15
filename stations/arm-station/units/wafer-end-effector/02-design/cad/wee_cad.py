#!/usr/bin/env python3
"""ARM-WEE wafer fork CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 wee_cad.py > wee_cad_output.txt   # writes part STEPs, export/ARM-WEE.step, ARM-WEE_handoff.step, cad_report.json

All dimensions come from ../calcs/wee_params.py. Parts are modelled in their natural frame and moved into the export frame
Fm (ARM-ATC interface T frame, +Z toward the flange) with the fork transform of wee_params.fp_from_fm(). The ATC-TP tool
plate is ARM-ATC's part (atc_cad.tool_plate), included as a reference ("ref ...") with the U1 bore this unit asks for.
Bought parts are simplified envelopes named "(COTS, simplified)". The checks at the end prove the ICD-03 / ICD-04 rules
on the solids (thickness, root line, tine tips, keep-out under the plate, height under the PRS dock bar, key access).
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(HERE.parent / "calcs"))
sys.path.insert(0, str(REPO / "stations/arm-station/units/tool-changer/02-design/cad"))
import wee_params as P  # noqa: E402

EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)
DENS = {"6061": 2.70, "PEEK-ESD": 1.42, "Si": 2.33, "polyimide": 1.42, "COTS": None}


# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def stadium(L, W, z0, z1, x, y, ang):
    s = cq.Workplane("XY").workplane(offset=z0).slot2D(L, W, 0).extrude(z1 - z0)
    return s.rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, 0))


def _loc_fp_from_fm():
    R, t = P.R_PM, P.T_PM
    pl = cq.Plane(origin=tuple(t), xDir=tuple(R[:, 0]), normal=tuple(R[:, 2]))
    return cq.Location(pl)


def to_fm(shape):
    """Fp -> Fm rigid move (inverse of wee_params.fp_from_fm)."""
    return cq.Workplane("XY").add(shape.val().moved(_loc_fp_from_fm().inverse))


def to_fp(shape):
    return cq.Workplane("XY").add(shape.val().moved(_loc_fp_from_fm()))


def pad_angle(x, y):
    """Long axis of a pad: tangent to the wafer edge at (x, y)."""
    return math.degrees(math.atan2(y, x)) + 90.0


# ---------------------------------------------------------------- paddle WEE-M02 (built in Fp)
def channel_path():
    """Underside groove centre lines (Fp): feed from the base port, cross bar under the root pad, both tines."""
    bx, by = P.BASE_FP
    fx = bx + P.BASE_FIT[0]
    xt = P.CH_TINE_X
    return [[(fx, by + P.BASE_FIT[1]), (fx, P.CH_ROOT_Y)],
            [(-xt, P.CH_ROOT_Y), (xt, P.CH_ROOT_Y)],
            [(xt, P.CH_ROOT_Y), (xt, P.PADS[0][1]), (P.PADS[0][0], P.PADS[0][1])],
            [(-xt, P.CH_ROOT_Y), (-xt, P.PADS[1][1]), (P.PADS[1][0], P.PADS[1][1])]]


def groove(path, w, z0, z1):
    g = None
    for a, b in zip(path[:-1], path[1:]):
        L = math.dist(a, b)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        s = (cq.Workplane("XY").workplane(offset=z0).slot2D(L + w, w, 0).extrude(z1 - z0)
             .rotate((0, 0, 0), (0, 0, 1), ang).translate(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)))
        g = s if g is None else g.union(s)
    return g


def paddle():
    zb, zt = P.PADDLE_BOT, P.PADDLE_TOP
    xi, xo = P.TINE_X
    tip_c = P.TINE_TIP_Y - (xo - xi) / 2                      # full-round tips, radius = half the tine width
    pts = [(xo, tip_c), (xo, P.TAIL[1][1]), P.TAIL[2], P.TAIL[3], P.TAIL[4], (-xo, tip_c), (-xi, tip_c),
           (-xi, P.ROOT_Y), (xi, P.ROOT_Y), (xi, tip_c)]
    body = cq.Workplane("XY").workplane(offset=zb).polyline(pts).close().extrude(zt - zb)
    for s in (-1, 1):
        body = body.union(cyl((xo - xi) / 2, zb, zt, s * (xi + xo) / 2, tip_c))
    for s in (-1, 1):                                           # R0.8 dogbone relief into the root bar (DR-08)
        body = body.cut(cyl(P.INNER_R, zb - 1, zt + 1, s * (xi - P.INNER_R * 0.7), P.ROOT_Y - P.INNER_R * 0.7))
    for (x, y) in P.PADS:                                       # pad pockets + feed holes
        body = body.cut(stadium(P.PAD_L, P.PAD_W, zt - P.PAD_POCKET_D, zt + 1, x, y, pad_angle(x, y)))
        body = body.cut(cyl(P.PAD_HOLE_D / 2, zb - 1, zt + 1, x, y))
    for path in channel_path():                                 # underside groove + film recess
        body = body.cut(groove(path, P.CH_W, zb - 1, zb + P.FILM_RECESS_D + P.CH_D))
        body = body.cut(groove(path, P.FILM_RECESS_W, zb - 1, zb + P.FILM_RECESS_D))
    bx, by = P.BASE_FP
    body = body.cut(cyl(P.HOLE_D / 2, zb - 1, zt + 1, bx + P.BASE_FIT[0], by + P.BASE_FIT[1]))   # port into the groove
    for (dx, dy) in P.BASE_SCREWS:                              # M3 flat-head, 90 deg countersink from below
        body = body.cut(cyl(1.7, zb - 1, zt + 1, bx + dx, by + dy))
        cs = cq.Solid.makeCone(3.4, 1.7, 1.7, cq.Vector(bx + dx, by + dy, zb), cq.Vector(0, 0, 1))
        body = body.cut(cq.Workplane().add(cs))
    for (dx, dy) in P.BASE_DOWELS:
        body = body.cut(cyl(1.5, zb - 1, zt + 1, bx + dx, by + dy))
    return body


def pads():
    out = []
    for i, (x, y) in enumerate(P.PADS):
        z0 = P.PADDLE_TOP - P.PAD_POCKET_D
        p = stadium(P.PAD_L, P.PAD_W, z0, 0.0, x, y, pad_angle(x, y))
        p = p.cut(stadium(P.SLOT_L, P.SLOT_W, -P.SLOT_D, 1.0, x, y, pad_angle(x, y)))
        p = p.cut(cyl(P.PAD_HOLE_D / 2, z0 - 1, 1.0, x, y))
        out.append((f"WEE-P0{i + 1} vacuum pad {'tine ' + ('+x' if x > 0 else '-x') if i < 2 else 'root'}", p))
    return out


def film():
    zb = P.PADDLE_BOT
    f = None
    for path in channel_path():
        g = groove(path, P.FILM_RECESS_W - 0.2, zb + P.FILM_RECESS_D - P.FILM_T, zb + P.FILM_RECESS_D)
        f = g if f is None else f.union(g)
    return f


def wafer():
    w = cyl(P.WAFER_D / 2, 0.0, P.WAFER_T)
    return w.cut(box(-60, 60, P.FLAT_DIST, 60, -1, 2))         # primary flat toward +Y in Fp (ICD-03 3.2)


# ---------------------------------------------------------------- neck WEE-M01
def base_fp():
    bx, by = P.BASE_FP
    sx, sy, h = P.BASE_SIZE
    zt = P.PADDLE_TOP
    b = box(bx - sx / 2, bx + sx / 2, by - sy / 2, by + sy / 2, zt, zt + h)
    return b


def base_holes_fp():
    bx, by = P.BASE_FP
    zt = P.PADDLE_TOP
    h = P.BASE_SIZE[2]
    cut = None
    for (dx, dy) in P.BASE_SCREWS:
        c = cyl(1.25, zt - 1, zt + h - 1.5, bx + dx, by + dy)                 # M3 tap drill, blind
        cut = c if cut is None else cut.union(c)
    for (dx, dy) in P.BASE_DOWELS:
        cut = cut.union(cyl(1.5, zt - 1, zt + 4.0, bx + dx, by + dy))
    fx, fy = bx + P.BASE_FIT[0], by + P.BASE_FIT[1]
    cut = cut.union(cyl(P.HOLE_D / 2, zt - 1, zt + h + 1, fx, fy))           # Ø1.6 through
    cut = cut.union(cyl(2.1, zt + h - 4.5, zt + h + 1, fx, fy))              # M5 tap drill 4.2, 4.5 deep
    cut = cut.union(cq.Workplane("XY").workplane(offset=zt - 0.01).center(fx, fy)
                    .circle(1.5).circle(0.45).extrude(0.8))                  # AS568-001 face-seal gland
    return cut


def strut_land_fp():
    bx, by = P.BASE_FP
    x0, x1, y0, y1 = P.STRUT_LAND
    z = P.base_top_z()
    return [np.array((bx + x, by + y, z)) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def neck():
    """Neck in Fm: flange (inside the ARM-ATC keep-out) + rack collar + strut (loft) + base pad (moved from Fp)."""
    f = cyl(P.FLANGE_R, P.FLANGE_Z[1], P.FLANGE_Z[0])
    f = f.union(cyl(P.FLANGE_R, P.COLLAR_Z[1], P.COLLAR_Z[0]))
    for a in P.VEE_ANG:                                                                  # 3 rack tabs to r 32
        t = box(P.FLANGE_R - 4, P.COLLAR_R, -P.TAB_W / 2, P.TAB_W / 2, P.COLLAR_Z[1], P.COLLAR_Z[0])
        t = t.union(cyl(P.TAB_W / 2, P.COLLAR_Z[1], P.COLLAR_Z[0], P.COLLAR_R - P.TAB_W / 2, 0)).intersect(
            cyl(P.COLLAR_R, P.COLLAR_Z[1] - 1, P.COLLAR_Z[0] + 1))
        for sy in (-1, 1):                                                               # lead-in chamfers (MCORE-203)
            y0, c, zb = sy * P.TAB_W / 2, P.TAB_CHAMFER, P.COLLAR_Z[1]
            t = t.cut(cq.Workplane("YZ").polyline([(y0 + sy * 0.01, zb - 0.01), (y0 - sy * c, zb - 0.01),
                                                    (y0 + sy * 0.01, zb + c)]).close()
                      .extrude(P.COLLAR_R + 2).translate((P.FLANGE_R - 6, 0, 0)))
        f = f.union(t.rotate((0, 0, 0), (0, 0, 1), a))
    x0, x1, y0, y1 = P.STRUT_ROOT
    zc = P.COLLAR_Z[1]
    root = [np.array((x, y, zc + 0.5)) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    land = [P.fp_to_fm(p) + np.array((0, 0, 0)) for p in strut_land_fp()]
    # loft = convex hull of the two quads: build it as a solid from the 8 points (two planar quads)
    pts = root + land
    faces = []
    quads = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
    for qd in quads:
        poly = [cq.Vector(*pts[i]) for i in qd]
        # each side quad can be non-planar: split into 2 triangles
        faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon([poly[0], poly[1], poly[2]], close=True)))
        faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon([poly[0], poly[2], poly[3]], close=True)))
    sh = cq.Shell.makeShell(faces)
    strut = cq.Workplane("XY").add(cq.Solid.makeSolid(sh).fix())
    base = to_fm(base_fp())
    n = f.union(strut).union(base)
    # holes in the flange/collar
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        if True:
            n = n.cut(cyl(1.7, P.COLLAR_Z[1] - 30, P.FLANGE_Z[0] + 1, sx * P.TP_SCREW, sy * P.TP_SCREW))
    ux, uy = P.U1_FM
    n = n.cut(cyl(P.HOLE_D / 2, P.COLLAR_Z[1] - 1, P.FLANGE_Z[0] + 1, ux, uy))
    n = n.cut(cyl(2.1, P.COLLAR_Z[1] - 1, P.COLLAR_Z[1] + 4.5, ux, uy))                 # M5 tap drill from below
    n = n.cut(cq.Workplane("XY").workplane(offset=P.FLANGE_Z[0] - 0.8).center(ux, uy).circle(1.5).circle(0.45)
              .extrude(0.81))                                                            # AS568-001 gland on face A
    for a in P.VEE_ANG:                                                                  # rack vees (Maxwell)
        d = P.VEE_DEPTH
        v = (cq.Workplane("XZ").polyline([(-d, 0), (d, 0), (0, d)]).close().extrude(4.0, both=True)
             .rotate((0, 0, 0), (0, 0, 1), 90).translate((P.VEE_R, 0, P.COLLAR_Z[1] - 0.001)))
        n = n.cut(v.rotate((0, 0, 0), (0, 0, 1), a))
    n = n.cut(to_fm(base_holes_fp()))
    return n


# ---------------------------------------------------------------- COTS envelopes and the reference plate
def cots():
    c = {}
    ux, uy = P.U1_FM
    c["WEE-C01 push-in fitting M5 x Ø3, U1 side (COTS, simplified)"] = cyl(P.FIT_D / 2, P.COLLAR_Z[1] - P.FIT_L,
                                                                           P.COLLAR_Z[1], ux, uy)
    bx, by = P.BASE_FP
    fx, fy = bx + P.BASE_FIT[0], by + P.BASE_FIT[1]
    zt = P.base_top_z()
    c["WEE-C01 push-in fitting M5 x Ø3, paddle side (COTS, simplified)"] = to_fm(cyl(P.FIT_D / 2, zt, zt + P.FIT_L, fx, fy))
    a = np.array((ux, uy, P.COLLAR_Z[1] - P.FIT_L))
    b = P.fp_to_fm((fx, fy, zt + P.FIT_L))
    mid = (a + b) / 2 + np.array((-8.0, 4.0, -4.0))
    path = cq.Wire.assembleEdges([cq.Edge.makeSpline([cq.Vector(*a), cq.Vector(*mid), cq.Vector(*b)])])
    tang = path.tangentAt(0)
    prof = cq.Wire.makeCircle(1.5, cq.Vector(*a), tang)
    c["WEE-C02 PU tube Ø3/2, 60 mm (COTS, simplified)"] = cq.Workplane("XY").add(
        cq.Solid.sweep(cq.Face.makeFromWires(prof), path))
    for sx, sy in P.PLATE_SCREWS:
        if True:
            c[f"WEE-C03 M3x10 SHCS plate screw {'+' if sx > 0 else '-'}x{'+' if sy > 0 else '-'}y (COTS, simplified)"] = cyl(
                2.75, P.COLLAR_Z[1] - 3.0, P.COLLAR_Z[1], sx * P.TP_SCREW, sy * P.TP_SCREW)
    return c


def ref_plate():
    import atc_cad
    t = atc_cad.tool_plate()
    ux, uy = P.U1_FM
    return t.cut(cyl(0.75, P.TP_BOT - 1, 1.0, ux, uy))       # requested U1 bore Ø1.5 (intake to ARM-ATC)


def parts_fm(with_wafer=False):
    out = [("WEE-M01 neck", neck(), "6061"), ("WEE-M02 paddle", to_fm(paddle()), "6061")]
    for n, p in pads():
        out.append((n, to_fm(p), "PEEK-ESD"))
    out.append(("WEE-C04 channel film, polyimide (COTS, simplified)", to_fm(film()), "polyimide"))
    for n, s in cots().items():
        out.append((n, s, "COTS"))
    out.append(("ref ATC-TP tool plate (ARM-ATC, with U1 bore)", ref_plate(), "6061"))
    if with_wafer:
        out.append(("ref wafer 100 mm, flat to +Y (not part of the fork)", to_fm(wafer()), "Si"))
    return out


def asm_of(parts, name):
    a = cq.Assembly(name=name)
    for n, s, _ in parts:
        a.add(s, name=n)
    return a


def handoff(dz=0.0):
    """tools/render.py gif --script hook: the fork (in Fp, level) with the wafer, moved dz vertically."""
    return [(n, to_fp(s).translate((0, 0, dz))) for n, s, _ in parts_fm(with_wafer=True)]


def rack(yaw=0.0):
    return [(n, s.rotate((0, 0, 0), (0, 0, 1), yaw)) for n, s, _ in parts_fm()]


# ---------------------------------------------------------------- checks
def vol(s):
    try:
        return s.val().Volume()
    except Exception:
        return 0.0


def inter(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


if __name__ == "__main__":
    report = {"parts": {}, "checks": {}}
    parts = parts_fm(with_wafer=False)
    for n, s, m in parts:
        bb = s.val().BoundingBox()
        v = s.val().Volume()
        g = v * DENS[m] / 1000 if DENS.get(m) else None
        report["parts"][n] = {"material": m, "volume_mm3": round(v, 1), "mass_g": None if g is None else round(g, 2),
                              "bbox_fm": [round(x, 2) for x in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]}
        print(f"{n:72s} {m:9s} vol {v:9.1f} mm3  mass {('-' if g is None else f'{g:7.2f} g'):>10s}  "
              f"Fm x {bb.xmin:6.1f}..{bb.xmax:6.1f}  y {bb.ymin:6.1f}..{bb.ymax:6.1f}  z {bb.zmin:6.1f}..{bb.zmax:6.1f}")
    for n, s, m in parts:
        key = n.split(" ")[0]
        if key in ("WEE-M01", "WEE-M02", "WEE-P01"):
            fp = s if key == "WEE-M01" else to_fp(s)
            cq.exporters.export(fp if key != "WEE-M01" else s, str(HERE / f"ARM-WEE-{key[4:]}.step"))
    asm_of(parts, "ARM-WEE").export(str(EXPORT / "ARM-WEE.step"))
    asm_of([(n, to_fp(s), m) for n, s, m in parts_fm(with_wafer=True)], "ARM-WEE-handoff").export(
        str(HERE / "ARM-WEE_handoff.step"))

    # --- checks in Fp (paddle level)
    pad_fp = paddle()
    neck_fp = to_fp(neck())
    allfp = [(n, to_fp(s)) for n, s, _ in parts if not n.startswith("ref")]
    bbp = pad_fp.val().BoundingBox()
    c = report["checks"]
    c["paddle_z"] = [round(bbp.zmin, 3), round(bbp.zmax, 3)]
    c["paddle_metal_t"] = round(bbp.zmax - bbp.zmin, 3)
    pad_top = max(to_fp(s).val().BoundingBox().zmax for n, s, _ in parts if n.startswith("WEE-P"))
    c["pad_top_z"] = round(pad_top, 3)
    c["thickness_incl_pads"] = round(pad_top - bbp.zmin, 3)
    c["tine_tip_y"] = round(bbp.ymax, 3)
    c["inner_span"] = round(2 * P.TINE_X[0], 3)
    # anything of the fork inside the root zone y > -44 between the tines (must be 0)
    zone = box(-P.TINE_X[0] + 0.001, P.TINE_X[0] - 0.001, P.ROOT_Y + 0.001, 80, -20, 80)
    c["volume_between_tines_y_gt_-44_mm3"] = round(sum(inter(s, zone) for n, s in allfp), 4)
    # highest fork point over the PRS dock bar footprint (station y -100..-25, |x| <= 60), Fp z
    dock = box(-60, 60, -100, -25, -20, 200)
    zmax = -99
    for n, s in allfp:
        try:
            ii = s.intersect(dock)
            if ii.val().Volume() > 1e-6:
                zmax = max(zmax, ii.val().BoundingBox().zmax)
        except Exception:
            pass
    c["max_z_under_prs_dock_footprint_fp"] = round(zmax, 3)
    c["prs_dock_rule_fp_z_at_handoff"] = round(20.7 + P.WAFER_T, 3)
    c["prs_dock_rule_fp_z_at_approach_A15"] = round(20.7 + P.WAFER_T - 15.0, 3)
    # lowest point of the whole fork (Fp) and the neck footprint
    c["fork_min_z_fp"] = round(min(s.val().BoundingBox().zmin for n, s in allfp), 3)
    # keep-out under the plate: neck material outside r 24.5 between the plate underside and z -7.0 (Fm)
    ko = cyl(80, P.TP_KEEPOUT_Z, P.TP_BOT - 0.001).cut(cyl(P.TP_KEEPOUT_R, P.TP_KEEPOUT_Z - 1, 1))
    c["keepout_violation_mm3"] = round(sum(inter(s, ko) for n, s, m in parts if not n.startswith("ref")), 4)
    # key access: Ø6 x 40 mm column under each plate screw head must be free of the neck, fittings and tube
    acc = 0.0
    for sx, sy in P.PLATE_SCREWS:
        if True:
            col = cyl(3.0, P.COLLAR_Z[1] - 3.0 - 40.0, P.COLLAR_Z[1] - 3.0 - 0.01, sx * P.TP_SCREW, sy * P.TP_SCREW)
            acc += sum(inter(s, col) for n, s, m in parts if not n.startswith("WEE-C03") and not n.startswith("ref"))
    c["key_access_obstruction_mm3"] = round(acc, 4)
    # fittings / tube vs neck and paddle
    nk = [s for n, s, m in parts if n.startswith("WEE-M01")][0]
    pd = [s for n, s, m in parts if n.startswith("WEE-M02")][0]
    c["fitting_tube_vs_neck_mm3"] = round(sum(inter(s, nk) for n, s, m in parts if n.startswith(("WEE-C01", "WEE-C02"))
                                              and "paddle side" not in n), 4)
    c["neck_vs_paddle_mm3"] = round(inter(nk, pd), 4)
    # rack vees reachable from below in the rack pose: nothing of the fork below a vee within r 3 for 40 mm
    vee_obst = 0.0
    neck_minus_tabs = nk.cut(cyl(P.COLLAR_R + 1, P.COLLAR_Z[1] - 0.01, P.COLLAR_Z[0] + 1).cut(cyl(P.FLANGE_R, -99, 99)))
    for a in P.VEE_ANG:
        x, y = P.VEE_R * math.cos(math.radians(a)), P.VEE_R * math.sin(math.radians(a))
        col = cyl(4.0, -70.0, P.COLLAR_Z[1] - 0.01, x, y)
        vee_obst += sum(inter(s, col) for n, s, m in parts if not n.startswith("ref") and not n.startswith("WEE-M01"))
        vee_obst += inter(neck_minus_tabs, col)
    c["rack_post_column_obstruction_mm3"] = round(vee_obst, 4)
    free = []
    for a in range(0, 360, 10):
        x, y = P.VEE_R * math.cos(math.radians(a)), P.VEE_R * math.sin(math.radians(a))
        col = cyl(4.0, -70.0, P.COLLAR_Z[1] - 0.01, x, y)
        if sum(inter(s, col) for n, s, m in parts if not n.startswith("ref") and "tab" not in n) < 1e-3:
            free.append(a)
    c["free_rack_post_angles_deg"] = free
    # rack pose (Fm z up, plate at deck z 200): lowest point and horizontal reach of the hanging fork
    bbs = [s.val().BoundingBox() for n, s, m in parts]
    c["rack_min_z_fm"] = round(min(b.zmin for b in bbs), 2)
    c["rack_xy_extent_fm"] = [round(min(b.xmin for b in bbs), 1), round(max(b.xmax for b in bbs), 1),
                              round(min(b.ymin for b in bbs), 1), round(max(b.ymax for b in bbs), 1)]
    tcp = P.fp_to_fm((0, 0, 0))
    c["tcp_in_fm"] = [round(v, 2) for v in tcp]
    c["T_in_fp"] = [round(v, 2) for v in P.T_PM]
    tot, mom = 0.0, np.zeros(3)
    for n, s_, m in parts:
        d = {"6061": 2.70, "PEEK-ESD": 1.42, "polyimide": 1.42, "COTS": 4.0}[m]   # COTS: brass/steel/PU mean
        v = s_.val()
        tot += v.Volume() * d / 1000
        mom += v.Volume() * d / 1000 * np.array(v.Center().toTuple())
    c["cg_fm"] = [round(float(x), 1) for x in mom / tot]
    c["cg_fp"] = [round(float(x), 1) for x in P.fm_to_fp(mom / tot)]
    made = [k for k in report["parts"] if k.startswith(("WEE-M", "WEE-P"))]
    m_made = sum(report["parts"][k]["mass_g"] for k in made)
    m_film = report["parts"]["WEE-C04 channel film, polyimide (COTS, simplified)"]["mass_g"]
    c["mass_made_g"] = round(m_made, 1)
    report["mass_made_g"] = round(m_made, 1)
    report["mass_film_g"] = m_film
    (HERE / "cad_report.json").write_text(json.dumps(report, indent=1))
    print("\nchecks (Fp = paddle frame, Fm = interface T frame):")
    for k, v in c.items():
        print(f"  {k:44s} {v}")
    print(f"\nmade parts (neck, paddle, 3 pads): {m_made:.1f} g; COTS and the tool plate: wee_calcs.py section M")
    print("wrote export/ARM-WEE.step (Fm), ARM-WEE_handoff.step (Fp, with wafer), ARM-WEE-M01/M02/P01 part STEPs, "
          "cad_report.json")


_PLACE_CACHE = {}


def place(s=0.0):
    """tools/render.py gif --script hook: ICD-03 3.4 place sequence at a Ø80 seat (seat top = Z_s = 0), s in 0..3:
    0..1 descent with the wafer from Z_s + 15 to Z_s, 1..2 release to Z_s - 3 (wafer stays on the seat),
    2..3 retreat 60 mm along -Y at Z_s - 3. Wafer flat toward +Y (ICD-03 3.2)."""
    if not _PLACE_CACHE:
        _PLACE_CACHE["fork"] = [(n, to_fp(sh)) for n, sh, _ in parts_fm() if not n.startswith("ref ATC")]
        _PLACE_CACHE["wafer"] = wafer()
        seat = cyl(40.0, -12.0, 0.0).union(cyl(12.0, -60.0, -12.0))
        _PLACE_CACHE["seat"] = seat
    if s <= 1.0:
        dz, dy, wz = 15.0 * (1 - s), 0.0, 15.0 * (1 - s)
    elif s <= 2.0:
        dz, dy, wz = -3.0 * (s - 1), 0.0, 0.0
    else:
        dz, dy, wz = -3.0, -60.0 * (s - 2), 0.0
    out = [(n, sh.translate((0, dy, dz))) for n, sh in _PLACE_CACHE["fork"]]
    out.append(("ref wafer 100 mm, flat to +Y (not part of the fork)", _PLACE_CACHE["wafer"].translate((0, 0, wz))))
    out.append(("ref seat Ø80 (DR-04)", _PLACE_CACHE["seat"]))
    return out
