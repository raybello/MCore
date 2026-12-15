#!/usr/bin/env python3
"""WIO-PAL prealigner CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 pal_cad.py > pal_cad_output.txt     # writes cad/*.step, cad/export/WIO-PAL.step, cad_report.json

All dimensions come from ../calcs/pal_params.py. Unit frame Fu (ADR-0018): origin on the spindle axis at the deck top,
bench axes, Z up. The edge sensor (TSL1401 block) and the IR light post sit on the tip side of the paddle (Fp angle
SENSOR_ANG_FP), outside the paddle footprint, so the paddle keeps the plain ICD-03 vertical approach (A = 30).
The unit bolts to the WIO station base plate of WIO-CAS (WIO-CAS-M06) through its sub-plate. Purchased parts are
simplified envelopes named "(COTS, simplified)".

Section H: the designed ARM-WEE fork (ARM-WEE_handoff.step) along the place and pick sequences with the DR-03 errors;
exact distances (BRepExtrema) to every prealigner part. `place(s)` is the render.py `gif --script` hook.
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import pal_params as P  # noqa: E402

REPO = HERE.parents[5]
sys.path.insert(0, str(REPO / "tools"))
EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)
DENS = {"6061": 2.70, "303": 8.0, "steel": 7.8, "motor": 3.6, "PETG": 1.27 * 0.45, "FR4": 1.85}
WEE_STEP = REPO / "stations/arm-station/units/wafer-end-effector/02-design/cad/ARM-WEE_handoff.step"
ZS = P.Z_S
Z_SUB = 9.0                                  # WIO base plate top (WIO-CAS-M06 on 1 mm pads, 8 mm)


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def fp_to_fu(w):
    return w.rotate((0, 0, 0), (0, 0, 1), P.ROT).translate((0, 0, ZS))


def vol_cm3(w):
    return (w.val() if isinstance(w, cq.Workplane) else w).Volume() / 1000.0


def bbox(w):
    b = (w.val() if isinstance(w, cq.Workplane) else w).BoundingBox()
    return [round(v, 2) for v in (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)]


# ---------------------------------------------------------------- stack heights (Fu z)
Z_CHUCK = (ZS - P.CHUCK_T, ZS)
Z_HOUSING = (112.0, P.HOUSING_TOP)           # 6061 spindle housing, 2 bearings
Z_HPLATE = (106.0, 112.0)                    # housing plate of the tower
Z_MPLATE = (84.0, 90.0)                      # motor plate (motor hangs below, face up)
Z_MOTOR = (Z_MPLATE[0] - P.MOTOR["length"], Z_MPLATE[0])
Z_ENC = (Z_MOTOR[0] - 8.0, Z_MOTOR[0] - 1.0)
Z_SUBPLATE = (Z_SUB, Z_SUB + P.SUB["t"])


def chuck():
    """WIO-PAL-M01 Ø60 vacuum chuck: 2 concentric grooves + 4 radial, Ø3 centre port, M3 x 3 to the shaft flange."""
    z0, z1 = Z_CHUCK
    s = cyl(P.CHUCK_D, z0, z1).faces(">Z").edges().chamfer(0.5)
    for r in P.CHUCK_GROOVES:
        s = s.cut(cyl(2 * r + 1.0, z1 - 0.5, z1 + 1).cut(cyl(2 * r - 1.0, z1 - 0.5, z1 + 1)))
    for a in (0, 45, 90, 135):
        s = s.cut(box(-P.CHUCK_GROOVES[1], P.CHUCK_GROOVES[1], -0.5, 0.5, z1 - 0.5, z1 + 1)
                  .rotate((0, 0, 0), (0, 0, 1), a))
    s = s.cut(cyl(P.SHAFT_BORE, z0 - 1, z1 + 1)).cut(cyl(P.SHAFT_D + 0.02, z0 - 1, z0 + 6))
    return s


def shaft():
    return cyl(P.SHAFT_D, Z_HPLATE[0] - 6.0, Z_CHUCK[0] + 6.0).cut(cyl(P.SHAFT_BORE, Z_HPLATE[0] - 7, Z_CHUCK[0] + 7))


def housing():
    """WIO-PAL-M02: bearing bores at both ends, gland bore with 2 O-ring grooves between, M5 side port."""
    z0, z1 = Z_HOUSING
    s = cyl(P.HOUSING_D, z0, z1)
    d, D, B = P.BEARING
    s = s.cut(cyl(D, z1 - B, z1 + 1)).cut(cyl(D, z0 - 1, z0 + B)).cut(cyl(d + 0.2, z0 - 1, z1 + 1))
    zp = (z0 + z1) / 2
    port = cq.Workplane("YZ").circle(2.5).extrude(P.HOUSING_D).translate((0, 0, zp))
    return s.cut(port.rotate((0, 0, 0), (0, 0, 1), P.HEADING + 180 - 0.0))


def tower():
    """WIO-PAL-M03 motor tower: 2 side walls, motor plate and housing plate (one 6061 part per plate, bolted)."""
    w = 25.0
    walls = box(-w, -w + 6, -w, w, Z_SUBPLATE[1], Z_HPLATE[1]).union(box(w - 6, w, -w, w, Z_SUBPLATE[1], Z_HPLATE[1]))
    foot = box(-w - 8, w + 8, -w, w, Z_SUBPLATE[1], Z_SUBPLATE[1] + 6)
    mplate = box(-w, w, -w, w, *Z_MPLATE).cut(cyl(22.2, Z_MPLATE[0] - 1, Z_MPLATE[1] + 1))
    hplate = box(-w, w, -w, w, *Z_HPLATE).cut(cyl(12.0, Z_HPLATE[0] - 1, Z_HPLATE[1] + 1))
    s = walls.union(foot).union(mplate).union(hplate)
    return s.cut(box(-w + 6, w - 6, -w - 1, w + 1, Z_SUBPLATE[1] + 6, Z_MPLATE[0]))   # open front/back for wiring


def motor():
    f = P.MOTOR["frame"]
    m = box(-f / 2, f / 2, -f / 2, f / 2, *Z_MOTOR).edges("|Z").chamfer(4.0)
    m = m.union(cyl(22.0, Z_MOTOR[1], Z_MOTOR[1] + 2)).union(cyl(5.0, Z_MOTOR[1], Z_MOTOR[1] + 20))
    return m.union(cyl(5.0, Z_MOTOR[0] - 6, Z_MOTOR[0]))


def coupling():
    return cyl(20.0, Z_MPLATE[1] + 1.0, Z_HPLATE[0] - 1.0)


def encoder_pcb():
    return box(-15, 15, -15, 15, Z_ENC[0], Z_ENC[0] + 1.6).union(cyl(6.0, Z_ENC[0] + 1.6, Z_ENC[0] + 4.0))


def sub_plate():
    """WIO-PAL-M05 sub-plate, bench coordinates (placed in Fu)."""
    (x0, x1), (y0, y1) = P.SUB["x"], P.SUB["y"]
    s = box(x0, x1, y0, y1, *Z_SUBPLATE).edges("|Z").fillet(3.0)
    s = s.translate((-P.SEAT_XY[0], -P.SEAT_XY[1], 0))
    s = s.cut(cyl(30.0, Z_SUBPLATE[0] - 1, Z_SUBPLATE[1] + 1))            # wiring/tube hole under the tower
    return s


def sensor_parts():
    """WIO-PAL-M04 CCD block, M06 stem, M07 LED post + head, TSL1401 (COTS). Built in Fp, placed in Fu."""
    a = P.SENSOR_ANG_FP
    blk = P.CCD_BLOCK
    rmid = (blk["r0"] + blk["r1"]) / 2
    block = box(blk["r0"], blk["r1"], -blk["half_w"], blk["half_w"], blk["z_top"] - 14.0, blk["z_top"])
    chip = box(P.CCD_R[0] - 0.5, P.CCD_R[1] + 0.5, -2.0, 2.0, blk["z_top"] - 1.0, blk["z_top"] + 0.0)
    block = block.cut(box(P.CCD_R[0] - 1.0, P.CCD_R[1] + 1.0, -3.0, 3.0, blk["z_top"] - 1.5, blk["z_top"] + 1))
    stem = box(blk["r1"] - 12.0, blk["r1"], -6, 6, Z_SUBPLATE[1] - ZS, blk["z_top"] - 14.0)
    led = P.LED
    post = cyl(P.POST_D, Z_SUBPLATE[1] - ZS, led["z"] + 6.0, led["r"], 0)
    head = box(led["r"] - 7, led["r"] + 5, -7, 7, led["z"] - 6, led["z"] + 6)
    rot = lambda w: w.rotate((0, 0, 0), (0, 0, 1), a)
    return [("WIO-PAL-M04 CCD block", fp_to_fu(rot(block)), "6061"),
            ("WIO-PAL-C05 TSL1401CL line sensor + IR-pass filter (COTS, simplified)", fp_to_fu(rot(chip)), "FR4"),
            ("WIO-PAL-M06 CCD stem", fp_to_fu(rot(stem)), "6061"),
            ("WIO-PAL-M07 LED post", fp_to_fu(rot(post)), "6061"),
            ("WIO-PAL-P01 LED head, 850 nm LED + Ø0.5 pinhole", fp_to_fu(rot(head)), "PETG")]
    del rmid


def wafer_fp(flat_ang=90.0, r=None, dy=0.0):
    r = P.WAFER_R if r is None else r
    fd = math.sqrt(r * r - P.FLAT_HALF_CHORD ** 2)
    w = cyl(2 * r, 0, P.WAFER_T)
    w = w.cut(box(-60, 60, fd, 60, -1, 2))
    return w.rotate((0, 0, 0), (0, 0, 1), flat_ang - 90.0).translate((0, dy, 0))


def parts(with_wafer=True):
    out = [("WIO-PAL-M01 chuck", chuck(), "6061"), ("WIO-PAL-C01 spindle shaft Ø10, 303, Ø3 bore", shaft(), "303"),
           ("WIO-PAL-M02 spindle housing", housing(), "6061"), ("WIO-PAL-M03 motor tower", tower(), "6061"),
           ("WIO-PAL-C02 NEMA 17 40 mm stepper, double shaft (COTS, simplified)", motor(), "motor"),
           ("WIO-PAL-C03 bellows coupling 5-10 (COTS, simplified)", coupling(), "steel"),
           ("WIO-PAL-C04 MT6835 encoder PCB (ELC-MCB v4) (COTS, simplified)", encoder_pcb(), "FR4"),
           ("WIO-PAL-M05 sub-plate", sub_plate(), "6061")]
    out += sensor_parts()
    if with_wafer:
        out.append(("ref wafer on the chuck, flat to the paddle +Y", fp_to_fu(wafer_fp()), None))
    return out


def asm_of(lst, name):
    a = cq.Assembly(name=name)
    for n, s, _ in lst:
        a.add(s, name=n)
    return a


# ---------------------------------------------------------------- fork and hand-off check
def fork_parts(full=False):
    """ARM-WEE fork in Fp; full=False: paddle, pads and film (section H; the neck stays behind y -103, away from every
    prealigner part, which all lie inside r 70 of the axis)."""
    import render as R
    keep = ("WEE-M02", "WEE-P0", "WEE-C04")
    return [(p.name, cq.Shape.cast(p.shape)) for p in R.read_step(WEE_STEP)
            if not p.name.startswith("ref wafer") and (full or p.name.startswith(keep))]


def to_fu_shape(sh, x, y, z, yaw):
    """a shape in Fp (paddle) displaced by (x, y, z) and yaw in Fp, returned in Fu."""
    return sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), yaw).translate(cq.Vector(x, y, z)) \
        .rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), P.ROT).translate(cq.Vector(0, 0, ZS))


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value()


def handoff_check(fork, step=3.0, fork_only=False, dia=None):
    """Place (A 30 descent with the wafer, set down, release, retreat 70 at Z_s - 3, lift 30) and pick (entry at
    Z_s - 3, rise, hover, lift 30), with the DR-03 errors; fixed bodies: every prealigner part, the wafer on the
    chuck (when not carried) and the WIO-CAS carrier with its 5 wafers (same station). Screening by surface samples +
    KD-tree (WIO-CAS cad/wio_clearance.py), exact BRepExtrema value at each sequence's worst frame."""
    import numpy as np
    sys.path.insert(0, str(REPO / "stations/wafer-io-station/units/cassette-load-port/02-design/cad"))
    import cas_cad as CC
    import wio_clearance as WC
    own = [(n, s.val() if isinstance(s, cq.Workplane) else s) for n, s, m in parts(with_wafer=False)]
    dx, dy = CC.P.SEAT_XY[0] - P.SEAT_XY[0], CC.P.SEAT_XY[1] - P.SEAT_XY[1]
    r = P.WAFER_R if dia is None else dia / 2
    sh = CC.seat_shift(r)          # the wafer comes from the carrier with this offset on the paddle (SEMI M1 size)
    cas_w = [(f"WIO-CAS wafer slot {j}", CC.fc_to_fu(CC.wafer(j, dy=sh, r=r)).val().translate(cq.Vector(dx, dy, 0)))
             for j in range(1, 6)]
    cas = cas_w + [("WIO-CAS " + n, (s.val() if isinstance(s, cq.Workplane) else s).translate(cq.Vector(dx, dy, 0)))
           for n, s, m in CC.parts(with_wafers=False) if "base plate" not in n and "parking" not in n
           and "parked" not in n]
    seat_w = ("wafer on the chuck", fp_to_fu(wafer_fp(r=r, dy=sh)).val())
    f_own, f_cas, f_seat = WC.Fixed(own), WC.Fixed(cas), WC.Fixed([seat_w])
    movers = list(fork) + [("carried wafer", wafer_fp(r=r, dy=sh).val())]
    mpts, midx = WC.sample_parts(movers)
    is_w = midx == len(movers) - 1
    errs = [("nominal", 0.0, 0.0, 0.0)] + [(f"dx {sx:+.1f} dy {sy:+.1f} yaw {sa:+.0f}", sx, sy, sa)
                                          for sx in (-P.DR03, P.DR03) for sy in (-P.DR03, P.DR03)
                                          for sa in (-P.DR03_DEG, P.DR03_DEG) if (sx > 0) == (sa > 0)]
    # 4 corner cases: x error with the yaw of the same sign (tine tips pushed furthest sideways), both y errors
    A, L = P.A_APPROACH, P.RETREAT_L
    seqs = {
        "place": [("descent", 0.0, A - step * i, True) for i in range(int(A / step))] +
                 [("hover", 0.0, 2.0, True), ("set down", 0.0, 1.0, True), ("release", 0.0, -3.0, False)] +
                 [("retreat", -step * i, -3.0, False) for i in range(1, int(L / step) + 1)] +
                 [("lift", -L, -3.0 + step * i, False) for i in range(1, int((A + 3) / step) + 1)],
        "pick": [("entry", -L + step * i, -3.0, False) for i in range(int(L / step))] +
                [("under", 0.0, -3.0, False), ("rise", 0.0, -2.0, False), ("hover", 0.0, 2.0, True)] +
                [("lift", 0.0, 2.0 + step * i, True) for i in range(1, int(A / step) + 1)],
    }
    c, s_ = math.cos(math.radians(P.ROT)), math.sin(math.radians(P.ROT))
    Rfu = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1.0]])
    rows, overall = [], (9e9, None)
    for seq, frames in seqs.items():
        for en, ex, ey, ea in errs:
            Ry = WC.rz(ea)
            worst, wcas = (9e9, None, -1, "", None), (9e9, "", "")
            for nm, y, z, with_w in frames:
                t = Rfu @ np.array((ex, y + ey, z)) + np.array((0, 0, ZS))
                seat_there = not with_w        # the wafer is on the chuck whenever the paddle does not carry it
                sel = slice(None) if (with_w and not fork_only) else ~is_w
                Q = (mpts[sel] @ Ry.T) @ Rfu.T + t
                for fx in (f_own, f_cas) + ((f_seat,) if seat_there else ()):
                    d, j, m = fx.query(Q)
                    if fx is f_cas and d < wcas[0]:
                        wcas = (d, fx.names[j], f"{nm} y {y:+.1f} z {z:+.1f}")
                    if d < worst[0]:
                        worst = (d, (fx, j), int(midx[sel][m]), f"{nm} y {y:+.1f} z {z:+.1f}", (ex, y + ey, z, ea))
            d0, (fx, j), mi, where, pose = worst
            rows.append(dict(seq=seq, err=en, min_mm=round(d0, 2), body=fx.names[j], mover=movers[mi][0], where=where,
                             to_cas_mm=round(wcas[0], 2), to_cas_body=wcas[1], to_cas_where=wcas[2]))
            print(f"  {seq:5s} {en:28s} min {d0:6.2f} mm ({movers[mi][0]} to {fx.names[j]}) at {where}; WIO-CAS "
                  f"{wcas[0]:5.1f} mm ({wcas[1]}) at {wcas[2]}", flush=True)
            if d0 < overall[0]:
                overall = (d0, (mi, fx.shapes[j], fx.names[j], pose, rows[-1]))
    d0, (mi, fs, fname, (x, y, z, a), row) = overall
    dex = WC.exact(to_fu_shape(movers[mi][1], x, y, z, a), fs)
    print(f"  exact (BRepExtrema) at the overall worst frame ({row['seq']} {row['err']}, {row['where']}): {dex:.3f} mm "
          f"({movers[mi][0]} to {fname}); sampled {d0:.3f}")
    rows.append(dict(exact_worst_mm=round(dex, 3), **row))
    return rows


def place(s=0.0):
    """GIF hook: place on the chuck (0-0.45: descent from A with the wafer, set down, release), retreat 70 and lift
    (0.45-1), then the chuck turns the flat to +Y (shown by the wafer's flat at the end)."""
    fork = fork_parts(full=True)
    A, L = P.A_APPROACH, P.RETREAT_L
    if s < 0.35:
        y, z, w = 0.0, A - (A - 0.0) * s / 0.35, True
    elif s < 0.45:
        y, z, w = 0.0, -3.0 * (s - 0.35) / 0.10, False
    elif s < 0.8:
        y, z, w = -L * (s - 0.45) / 0.35, -3.0, False
    else:
        y, z, w = -L, -3.0 + (A + 3.0) * (s - 0.8) / 0.2, False
    out = [(n, sh.val() if isinstance(sh, cq.Workplane) else sh) for n, sh, _ in parts(with_wafer=False)]
    ang = 90.0 + (0.0 if s < 0.8 else -150.0 * (1 - (s - 0.8) / 0.2))
    if w:
        out.append(("ref wafer (carried)", to_fu_shape(wafer_fp(30.0).val(), 0, y, z, 0)))
    else:
        out.append(("ref wafer on the chuck", fp_to_fu(wafer_fp(ang if s >= 0.8 else 30.0)).val()))
    for n, sh in fork:
        out.append((f"ref ARM-WEE {n}", to_fu_shape(sh, 0.0, y, z, 0.0)))
    return out


def main():
    lst = parts(with_wafer=False)
    rep = {"parts": {}, "frame": "Fu: origin on the spindle axis at the deck top, bench axes"}
    tot = 0.0
    for n, s, m in lst:
        v = vol_cm3(s)
        g = v * DENS[m]
        tot += g
        rep["parts"][n] = dict(material=m, volume_cm3=round(v, 2), mass_g=round(g, 1), bbox_fu=bbox(s))
    rep["mass_total_g"] = round(tot, 1)
    print("WIO-PAL CAD: parts (Fu), material, volume, mass")
    for n, d in rep["parts"].items():
        print(f"  {n:66s} {d['material']:5s} {d['volume_cm3']:8.2f} cm3 {d['mass_g']:7.1f} g  bbox {d['bbox_fu']}")
    print(f"  total {tot:.0f} g (cap {P.PAL_MASS_CAP_KG * 1000:.0f} g, share of the WIO 5 kg zone budget)")
    for pid, s in (("WIO-PAL-M01", chuck()), ("WIO-PAL-M02", housing()), ("WIO-PAL-M03", tower()),
                   ("WIO-PAL-M05", sub_plate())):
        cq.exporters.export(s, str(HERE / f"{pid}.step"))
    for n, s, m in sensor_parts():
        if n.startswith(("WIO-PAL-M04", "WIO-PAL-M06", "WIO-PAL-M07")):
            cq.exporters.export(s, str(HERE / f"{n.split(' ')[0]}.step"))
    asm_of(lst, "WIO-PAL").save(str(EXPORT / "WIO-PAL.step"))
    asm_of(parts(with_wafer=True), "WIO-PAL-loaded").save(str(HERE / "WIO-PAL_loaded.step"))

    print("\nC  placement checks (bench frame)")
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    ext = {}
    for n, s, m in lst:
        bb = Bnd_Box()
        BRepBndLib.AddOptimal_s((s.val() if isinstance(s, cq.Workplane) else s).wrapped, bb, False, False)
        x0, y0, z0, x1, y1, z1 = bb.Get()
        ext[n] = (x0 + P.SEAT_XY[0], y0 + P.SEAT_XY[1], x1 + P.SEAT_XY[0], y1 + P.SEAT_XY[1], z1)
    xmin, ymin = min(v[0] for v in ext.values()), min(v[1] for v in ext.values())
    xmax, ymax = max(v[2] for v in ext.values()), max(v[3] for v in ext.values())
    zmax = max(v[4] for v in ext.values())
    ny = min(ext, key=lambda k: ext[k][1])
    nx = max(ext, key=lambda k: ext[k][2])
    print(f"  unit spans bench x {xmin:.1f}..{xmax:.1f}, y {ymin:.1f}..{ymax:.1f}, top {zmax:.1f} above the deck")
    print(f"  to the front inner face (y 30): {ymin - 30:.1f} mm ({ny}); rule >= 30 (ICD-01 1.5)")
    print(f"  right extent x {xmax:.1f} ({nx}): WIO zone x <= 330 (ICD-01 1.3)")
    rep["placement"] = dict(x=(round(xmin, 1), round(xmax, 1)), y=(round(ymin, 1), round(ymax, 1)),
                            top=round(zmax, 1), wall_front=round(ymin - 30, 1))

    print("\nI  ICD-03 3.3: structure inside the paddle footprint (tines |x| 41.5-54.5 for y <= 31.4; root |x| <= 54.5,"
          " y <= -42.5), Fp")
    fpz = [box(41.5, 54.5, -300, 31.4, -200, 60), box(-54.5, -41.5, -300, 31.4, -200, 60),
           box(-54.5, 54.5, -300, -42.5, -200, 60)]
    top = -999.0
    who = ""
    for n, s, m in lst:
        sh = s.val() if isinstance(s, cq.Workplane) else s
        sh_fp = sh.translate(cq.Vector(0, 0, -ZS)).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -P.ROT)
        for f in fpz:
            it = cq.Workplane().add(sh_fp).intersect(f)
            if it.vals() and it.val().Volume() > 1e-6 and it.val().BoundingBox().zmax > top:
                top, who = it.val().BoundingBox().zmax, n
    print(f"  highest structure in the footprint: z {top:.2f} (Fp) = {-top:.2f} mm under the seat ({who}); rule >= 8")
    rep["icd03_proud_mm"] = round(-top, 2)

    print("\nH  hand-off check: ARM-WEE fork along the place and pick sequences (A 30, retreat 70), DR-03 errors")
    import os
    if os.environ.get("SKIP_H"):
        return
    rows = handoff_check(fork_parts())
    rep["handoff"] = rows
    wn = min(r["min_mm"] for r in rows if r["err"] == "nominal" and "exact_worst_mm" not in r)
    we = min(r["min_mm"] for r in rows if "exact_worst_mm" not in r)
    print(f"  -> nominal minimum {wn:.2f} mm, with DR-03 errors {we:.2f} mm (WIO-PAL-R07: > 0 with errors, >= 1.0 nominal)")
    rep["handoff_min_nominal_mm"], rep["handoff_min_with_errors_mm"] = wn, we
    wc = min(r["to_cas_mm"] for r in rows if "exact_worst_mm" not in r)
    print(f"  -> nearest WIO-CAS part (carrier or its wafers) on any path: {wc:.2f} mm")
    rep["handoff_min_to_cas_mm"] = wc
    (HERE / "cad_report.json").write_text(json.dumps(rep, indent=1, default=str))
    print("\nwrote cad/WIO-PAL-*.step, cad/WIO-PAL_loaded.step, export/WIO-PAL.step, cad_report.json")


if __name__ == "__main__":
    if "--dia" in sys.argv:          # SEMI M1 size check: python3 pal_cad.py --dia 100.5 > pal_cad_output_d100.5.txt
        d = float(sys.argv[sys.argv.index("--dia") + 1])
        print(f"H  hand-off check with a {d:.1f} mm wafer (SEMI M1 100 +- 0.5), on the paddle and the chuck with the "
              f"carrier seat offset; WIO-CAS wafers of the same size; DR-03 errors")
        rows = handoff_check(fork_parts(), dia=d)
        body = [r for r in rows if "exact_worst_mm" not in r]
        print(f"  -> nominal minimum {min(r['min_mm'] for r in body if r['err'] == 'nominal'):.2f} mm, with DR-03 errors "
              f"{min(r['min_mm'] for r in body):.2f} mm; nearest WIO-CAS part {min(r['to_cas_mm'] for r in body):.2f} mm")
        (HERE / f"cad_report_d{d:.1f}.json").write_text(json.dumps(rows, indent=1, default=str))
    elif "--fork-only" in sys.argv:          # H2: the fork alone (the carried wafer left out), python3 pal_cad.py --fork-only
        print("H2 the fork alone (paddle, pads, film) along the same sequences: its own clearance to the CCD block, the LED"
              " post, the chuck, the wafer on the chuck and WIO-CAS (the carried wafer's set-down frames do not mask it)")
        rows = handoff_check(fork_parts(), fork_only=True)
        print(f"  -> fork minimum {min(r['min_mm'] for r in rows if 'exact_worst_mm' not in r):.2f} mm with the DR-03 errors")
    else:
        main()
