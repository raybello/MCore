#!/usr/bin/env python3
"""WIO-CAS cassette load port CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 cas_cad.py > cas_cad_output.txt     # writes cad/*.step, cad/export/WIO-CAS.step, cad_report.json

All dimensions come from ../calcs/cas_params.py. Carrier parts are built in the carrier frame Fc (= the ICD-03 paddle
frame of slot 1) and placed in the unit frame Fu (ADR-0018 "own local frame": origin at the slot-1 wafer centre on the
deck top, X/Y = bench axes). The WIO station base plate is built in Fu, square to the bench. Purchased parts are
simplified envelopes named "(COTS, simplified)".

Section H (hand-off check, ICD-03 3.3/3.4, WIO-CAS-R08): the designed ARM-WEE fork (ARM-WEE_handoff.step, PR #61) is
moved along the pick and place sequences of slots 1, 3 and 5 with the DR-03 capture error (+-1.5 mm in x and y,
+-2 deg yaw) and its exact distance to every carrier part and to the other wafers is computed with OpenCascade
(BRepExtrema). `place(s)` is the tools/render.py `gif --script` hook for the hand-off GIF.
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import cas_params as P  # noqa: E402

REPO = HERE.parents[5]
sys.path.insert(0, str(REPO / "tools"))
EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)
DENS = {"6061": 2.70, "PEEK": 1.32, "PETG": 1.27 * 0.45, "steel": 7.80, "303": 8.0}   # g/cm3; PETG: 45 % fill
WEE_STEP = REPO / "stations/arm-station/units/wafer-end-effector/02-design/cad/ARM-WEE_handoff.step"


# ---------------------------------------------------------------- helpers
def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def polar(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def fc_to_fu(w):
    """Workplane/shape in Fc -> Fu."""
    return w.rotate((0, 0, 0), (0, 0, 1), P.ROT).translate((0, 0, P.Z_S[0]))


def bench_to_fu_wp(w):
    return w.translate((-P.SEAT_XY[0], -P.SEAT_XY[1], 0))


def vol_cm3(w):
    s = w.val() if isinstance(w, cq.Workplane) else w
    return s.Volume() / 1000.0


def bbox(w):
    s = w.val() if isinstance(w, cq.Workplane) else w
    b = s.BoundingBox()
    return [round(v, 2) for v in (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)]


# ---------------------------------------------------------------- carrier parts (Fc)
def shelf(k):
    """WIO-CAS-M01 shelf of slot k (1..5): 2.0 mm 6061 between the tines, ears to the 2 posts behind the tine tips."""
    z0 = P.PITCH * (k - 1) + P.SHELF_BOT
    hw = P.SHELF_HALF_W
    y0, (e0, e1) = P.SHELF_FRONT_Y, P.EAR_Y
    s = box(-hw, hw, y0, e1, z0, z0 + P.SHELF_T)
    for (x, y) in P.POST_XY:
        s = s.union(box(min(0, x), max(0, x), e0, e1, z0, z0 + P.SHELF_T)).union(
            cyl(2 * P.EAR_BOSS_R, z0, z0 + P.SHELF_T, x, y))
    s = s.edges("|Z").fillet(0.9)                                     # DR-08: every corner R >= 0.8
    for (x, y) in P.POST_XY:
        s = s.cut(cyl(P.ROD_HOLE, z0 - 1, z0 + P.SHELF_T + 1, x, y))          # Ø5 H7, reamed
    for a in P.BUTTON_ANG:
        x, y = polar(P.BUTTON_R, a)
        s = s.cut(cyl(P.BUTTON_D, z0 - 1, z0 + P.SHELF_T + 1, x, y))
    for a in P.STOP_ANG:
        x, y = polar(P.STOP_R, a)
        s = s.cut(cyl(P.STOP_D, z0 - 1, z0 + P.SHELF_T + 1, x, y))
    return s


def buttons(k):
    zs = P.PITCH * (k - 1)
    out = None
    for a in P.BUTTON_ANG:
        x, y = polar(P.BUTTON_R, a)
        b = cyl(P.BUTTON_D, zs + P.SHELF_BOT, zs, x, y).faces(">Z").edges().fillet(0.4)
        out = b if out is None else out.union(b)
    return out


def stops(k):
    zs = P.PITCH * (k - 1)
    out = None
    for a in P.STOP_ANG:
        x, y = polar(P.STOP_R, a)
        b = cyl(P.STOP_D, zs + P.SHELF_BOT, zs + P.STOP_TOP, x, y).faces(">Z").edges().chamfer(0.3)
        out = b if out is None else out.union(b)
    return out


def plate_outline(z0, z1):
    s = cyl(2 * 54.0, z0, z1)
    for (x, y) in P.POST_XY:
        s = s.union(cyl(14.0, z0, z1, x, y))
        s = s.union(box(min(0, x), max(0, x), y - 7, y + 7, z0, z1))
    bx, by = P.BAR_XY
    s = s.union(cyl(14.0, z0, z1, bx, by))
    return s


def bottom_plate():
    """WIO-CAS-M03: tie-rod counterbores and ball pockets from below, blind bar hole from above."""
    z0, z1 = P.BOT_TOP - P.BOT_T, P.BOT_TOP
    s = plate_outline(z0, z1)
    for (x, y) in P.POST_XY:
        s = s.cut(cyl(P.ROD_HOLE, z0 + 2.0, z1 + 1, x, y)).cut(cyl(3.4, z0 - 1, z1 + 1, x, y)) \
            .cut(cyl(6.0, z0 - 1, z0 + 3.2, x, y))                              # rod in Ø5 H7, M3 from below
    for a in P.BALL_ANG:
        x, y = polar(P.BALL_R_CIRC, a)
        s = s.cut(cyl(P.BALL_D - 0.02, z0 - 1, z0 + P.BALL_D / 2, x, y))       # press pocket, half the ball sunk
    s = s.cut(cyl(P.BAR_D + 0.1, z1 - 4.0, z1 + 1, *P.BAR_XY))
    s = s.cut(cyl(36.0, z0 - 1, z1 + 1, 0, -8))                                  # lightening / cleaning hole
    return s


def top_plate():
    z0 = P.TOP_BOT
    s = plate_outline(z0, z0 + P.TOP_T)
    for (x, y) in P.POST_XY:
        s = s.cut(cyl(P.ROD_HOLE, z0 - 1, z0 + 4.0, x, y)).cut(cyl(3.4, z0 - 1, z0 + P.TOP_T + 1, x, y)) \
            .cut(cyl(6.0, z0 + P.TOP_T - 3.2, z0 + P.TOP_T + 1, x, y))          # rod in Ø5 H7, M3 from above
    s = s.cut(cyl(P.BAR_D + 0.2, z0 - 1, z0 + P.TOP_T + 1, *P.BAR_XY))
    s = s.cut(cyl(36.0, z0 - 1, z0 + P.TOP_T + 1, 0, -8))
    return s


def spacers():
    out = []
    for i, (x, y) in enumerate(P.POST_XY):
        zs = [(P.BOT_TOP, P.SHELF_BOT)] + [(P.PITCH * k + P.SHELF_TOP, P.PITCH * (k + 1) + P.SHELF_BOT)
                                           for k in range(P.N_SLOTS)]
        for j, (z0, z1) in enumerate(zs):
            s = cyl(10.0, z0, z1, x, y).cut(cyl(P.ROD_D + 0.2, z0 - 1, z1 + 1, x, y))
            out.append((f"WIO-CAS-M02 spacer {'R' if x > 0 else 'L'}{j}", s, "6061"))
    return out


def tie_rods():
    return [(f"WIO-CAS-C01 post rod Ø5 h6 x 73, M3 ends {'R' if x > 0 else 'L'} (COTS, simplified)",
             cyl(P.ROD_D, P.BOT_TOP - P.BOT_T + 2.0, P.TOP_BOT + 4.0, x, y), "steel") for (x, y) in P.POST_XY]


def balls():
    out = []
    for a in P.BALL_ANG:
        x, y = polar(P.BALL_R_CIRC, a)
        out.append((f"WIO-CAS-C02 ball Ø{P.BALL_D:.2f} at {a:.0f} (COTS, simplified)",
                    cq.Workplane("XY").sphere(P.BALL_D / 2).translate((x, y, P.BOT_TOP - P.BOT_T)), "steel"))
    return out


def handle():
    z0 = P.TOP_BOT + P.TOP_T
    s = box(-35, -25, -7, 7, z0, z0 + P.HANDLE_H).union(box(25, 35, -7, 7, z0, z0 + P.HANDLE_H)) \
        .union(box(-35, 35, -7, 7, z0 + P.HANDLE_H - 7, z0 + P.HANDLE_H))
    return s.edges("|Y").fillet(2.0)


def retaining_bar():
    z0 = P.BOT_TOP - 4.0
    rod = cyl(P.BAR_D, z0, P.TOP_BOT + P.TOP_T + 2.0, *P.BAR_XY)
    knob = cyl(16.0, P.TOP_BOT + P.TOP_T + 2.0, P.TOP_BOT + P.TOP_T + 14.0, *P.BAR_XY)
    return rod, knob


def flat_dist(r):
    """flat 32.5 mm long (ICD-03 3.1) on a wafer of radius r: distance of the flat from the centre."""
    return math.sqrt(r * r - P.FLAT_HALF_CHORD ** 2)


def seat_shift(r):
    """y of the centre of a wafer of radius r pushed against the 2 stops (nominal r 50 -> 0): cas_calcs F."""
    sx, sy = polar(P.STOP_R, P.STOP_ANG[0])
    return sy - math.sqrt((r + P.STOP_D / 2) ** 2 - sx ** 2)


def wafer(k, dy=0.0, dz=0.0, r=None):
    r = P.WAFER_R if r is None else r
    zs = P.PITCH * (k - 1) + dz
    w = cyl(2 * r, zs, zs + P.WAFER_T, 0, dy)
    return w.cut(box(-60, 60, flat_dist(r) + dy, 60 + dy, zs - 1, zs + 2))


# ---------------------------------------------------------------- nest and base
def nest():
    """WIO-CAS-P01 printed PETG pedestal (Fc square 90 x 90) from the base plate top to the vee plane, a head with 3
    lead-in posts (inner face r 57, chamfered, behind and beside the carrier only) and the 3 vee grooves (Ø4 pin pairs). Built in Fc, placed in Fu."""
    top = P.NEST_TOP
    base_fc = P.BASE_T + P.BASE_PAD_H - P.Z_S[0]          # base plate top in Fc z
    s = box(-P.NEST_HALF, P.NEST_HALF, -P.NEST_HALF, P.NEST_HALF, base_fc, top - 8)
    head = cyl(2 * 50.0, top - 8, top)
    for a in P.GUIDE_ANG:
        x, y = polar(61.0, a)
        arm = cq.Workplane("XY").workplane(offset=top - 8).center(*polar(30.5, a)).rect(61.0, 12.0) \
            .extrude(8).rotate((*polar(30.5, a), 0), (*polar(30.5, a), 1), a)
        post = cyl(8.0, top - 8, P.BOT_TOP - P.BOT_T + 4.0, x, y).faces(">Z").edges().chamfer(2.5)
        head = head.union(arm).union(post)
    s = s.union(head)
    for a in P.BALL_ANG:                                   # pin grooves: 2 radial Ø4 pins per vee, half sunk
        for sgn in (-1, 1):
            cx, cy = polar(P.BALL_R_CIRC, a)
            ox, oy = polar(P.VEE_PIN_A, a + 90)
            s = s.cut(pin_wp(cx + sgn * ox, cy + sgn * oy, a, top))
        s = s.cut(cyl(P.BALL_D + 2, top - 1.5, top + 1, *polar(P.BALL_R_CIRC, a)))
    s = s.cut(box(-6, 6, 14, 30, top - 4, top + 1))        # seated-switch pocket
    s = s.cut(box(-P.NEST_HALF + 4, P.NEST_HALF - 4, -P.NEST_HALF + 4, P.NEST_HALF - 4, base_fc + 4, top - 12))  # hollow
    return s


def pin_wp(x, y, a, zc):
    return cq.Workplane("YZ").circle(P.VEE_PIN_D / 2).extrude(P.VEE_PIN_L).translate((-P.VEE_PIN_L / 2, 0, 0)) \
        .rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, zc))


def vee_pins():
    out = []
    for a in P.BALL_ANG:
        for sgn in (-1, 1):
            cx, cy = polar(P.BALL_R_CIRC, a)
            ox, oy = polar(P.VEE_PIN_A, a + 90)
            out.append((f"WIO-CAS-C03 dowel Ø4 m6 x 14 vee {a:.0f}{'+' if sgn > 0 else '-'} (COTS, simplified)",
                        pin_wp(cx + sgn * ox, cy + sgn * oy, a, P.NEST_TOP), "steel"))
    return out


def seated_switch():
    t = P.NEST_TOP
    return box(-5, 5, 15, 29, t - 4, t - 0.2).union(box(-1, 1, 20, 24, t - 0.2, P.BOT_TOP - P.BOT_T + 0.0))


def base_plate():
    """WIO-CAS-M06 WIO station base plate (bench coordinates, placed in Fu): ICD-01 type P."""
    (x0, x1), (y0, y1) = P.BASE_X, P.BASE_Y
    z0 = P.BASE_PAD_H
    s = box(x0, x1, y0, y1, z0, z0 + P.BASE_T).edges("|Z").fillet(3.0)
    s = s.cut(cyl(8.0, z0 - 1, z0 + P.BASE_T + 1, *P.L1))
    s = s.cut(box(P.L2[0] - 4, P.L2[0] + 4, P.L2[1] - 4, P.L2[1] + 4, z0 - 1, z0 + P.BASE_T + 1)
              .edges("|Z").fillet(3.99)).cut(cyl(8.0, z0 - 1, z0 + P.BASE_T + 1, P.L2[0] - 4, P.L2[1])) \
        .cut(cyl(8.0, z0 - 1, z0 + P.BASE_T + 1, P.L2[0] + 4, P.L2[1]))
    for (x, y) in P.CLAMPS:
        s = s.cut(cyl(6.6, z0 - 1, z0 + P.BASE_T + 1, x, y)).cut(cyl(11.0, z0 + P.BASE_T - 6.5, z0 + P.BASE_T + 1, x, y))
    cx, cy, w, h = P.PASS_THROUGH
    s = s.cut(box(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, z0 - 1, z0 + P.BASE_T + 1).edges("|Z").fillet(3.0))
    for (x, y) in P.PADS:
        s = s.union(cyl(14.0, 0.0, z0 + 0.5, x, y))
    s = s.cut(cyl(6.2, z0 + 2, z0 + P.BASE_T + 1, 72.0, 72.0))     # bar parking hole (reed below)
    return bench_to_fu_wp(s)


def parking_boss():
    s = cyl(16.0, P.BASE_PAD_H + P.BASE_T, P.BASE_PAD_H + P.BASE_T + 20, 72.0, 72.0) \
        .cut(cyl(6.3, P.BASE_PAD_H + P.BASE_T - 1, P.BASE_PAD_H + P.BASE_T + 21, 72.0, 72.0))
    return bench_to_fu_wp(s)


def parked_bar():
    z = P.BASE_PAD_H + P.BASE_T - 6
    rod = cyl(P.BAR_D, z, z + (P.TOP_BOT + P.TOP_T + 2 - (P.BOT_TOP - 4)), 72.0, 72.0)
    return bench_to_fu_wp(rod)


# ---------------------------------------------------------------- assembly
def parts(with_wafers=True, bar_in=False):
    """[(name, shape in Fu, material key)]"""
    out = []
    for k in range(1, P.N_SLOTS + 1):
        out.append((f"WIO-CAS-M01 shelf {k}", fc_to_fu(shelf(k)), "6061"))
        out.append((f"WIO-CAS-B01 PEEK buttons slot {k}", fc_to_fu(buttons(k)), "PEEK"))
        out.append((f"WIO-CAS-B02 PEEK stop pins slot {k}", fc_to_fu(stops(k)), "PEEK"))
    out += [(n, fc_to_fu(s), m) for n, s, m in spacers()]
    out.append(("WIO-CAS-M03 bottom plate", fc_to_fu(bottom_plate()), "6061"))
    out.append(("WIO-CAS-M04 top plate", fc_to_fu(top_plate()), "6061"))
    out.append(("WIO-CAS-P02 handle", fc_to_fu(handle()), "PETG"))
    out += [(n, fc_to_fu(s), m) for n, s, m in tie_rods() + balls()]
    rod, knob = retaining_bar()
    if bar_in:
        out.append(("WIO-CAS-C04 retaining bar Ø6 x 80, 303 (COTS, simplified)", fc_to_fu(rod), "303"))
        out.append(("WIO-CAS-P03 bar knob", fc_to_fu(knob), "PETG"))
    else:
        out.append(("WIO-CAS-C04 retaining bar Ø6 x 80, 303, parked (COTS, simplified)", parked_bar(), "303"))
    out.append(("WIO-CAS-P01 nest", fc_to_fu(nest()), "PETG"))
    out += [(n, fc_to_fu(s), m) for n, s, m in vee_pins()]
    out.append(("WIO-CAS-C05 seated switch (COTS, simplified)", fc_to_fu(seated_switch()), "PETG"))
    out.append(("WIO-CAS-M06 WIO base plate", base_plate(), "6061"))
    out.append(("WIO-CAS-P04 bar parking boss + reed", parking_boss(), "PETG"))
    if with_wafers:
        for k in range(1, P.N_SLOTS + 1):
            out.append((f"ref wafer slot {k} (not part of the unit)", fc_to_fu(wafer(k)), None))
    return out


def asm_of(lst, name):
    a = cq.Assembly(name=name)
    for n, s, _ in lst:
        a.add(s, name=n)
    return a


# ---------------------------------------------------------------- fork (ARM-WEE, Fp) for section H and the GIF
def fork_parts(full=False):
    """ARM-WEE fork in Fp. full=False: the parts that enter the stack (paddle, 3 pads, channel film) for section H; the
    neck and fittings stay >= 40 mm in front of the carrier (base pad at y <= -103, carrier front y >= -62)."""
    import render as R
    ps = R.read_step(WEE_STEP)
    keep = ("WEE-M02", "WEE-P0", "WEE-C04")
    return [(p.name, cq.Shape.cast(p.shape)) for p in ps
            if not p.name.startswith("ref wafer") and (full or p.name.startswith(keep))]


def place_fork(fork, k, x, y, z, yaw=0.0):
    """fork shapes (Fp of the paddle) placed in Fc with the paddle origin at (x, y, PITCH*(k-1) + z), yaw about Z."""
    out = []
    for n, s in fork:
        out.append((n, s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), yaw)
                    .translate(cq.Vector(x, y, P.PITCH * (k - 1) + z))))
    return out


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value()


def handoff_check(fork, slots=(1, 3, 5), step=6.0, dia=None):
    """Section H. Sequences (ICD-03 3.4; pick = empty paddle, place = paddle + wafer), every slot, 6 mm steps (2 mm at the seat):
    pick : entry at pad top Z_s - 3 from y = -RETREAT_L to 0, rise to Z_s - 2 (the pads touch the wafer at Z_s),
           hover at Z_s + HOVER with the wafer, exit at hover to y = -RETREAT_L;
    place: entry at hover with the wafer to y = -PLACE_BACKOFF, set down to Z_s + 1, release to Z_s - 3, exit empty.
    Screening by surface samples + KD-tree (wio_clearance.py), exact BRepExtrema value at each sequence's worst frame."""
    import numpy as np
    import wio_clearance as WC
    car_parts = ([(f"shelf {k}", shelf(k).val()) for k in range(1, 6)]
                 + [(f"buttons {k}", buttons(k).val()) for k in range(1, 6)]
                 + [(f"stops {k}", stops(k).val()) for k in range(1, 6)]
                 + [(n.replace("WIO-CAS-M02 ", ""), s.val()) for n, s, _ in spacers()]
                 + [("bottom plate", bottom_plate().val()), ("top plate", top_plate().val())])
    # wafer size (SEMI M1 100 +- 0.5): every seated wafer sits against the stops at seat_shift(r); a picked wafer rides
    # on the paddle with that offset; a placed wafer comes from the prealigner centred on the paddle
    r = P.WAFER_R if dia is None else dia / 2
    sh = seat_shift(r)
    wafers = [(f"wafer slot {j}", wafer(j, dy=sh, r=r).val()) for j in range(1, 6)]
    fixed_by_slot = {k: (WC.Fixed(car_parts + [w for w in wafers if w[0] != f"wafer slot {k}"]),
                         WC.Fixed([wafers[k - 1]]),
                         WC.Fixed([(f"wafer slot {k} (placed)", wafer(k, dy=-P.PLACE_BACKOFF, r=r).val())]))
                     for k in slots}
    movers = list(fork) + [("carried wafer (picked)", wafer_fp(r, sh)), ("carried wafer (to place)", wafer_fp(r))]
    mpts, midx = WC.sample_parts(movers)
    i_pick, i_place = len(movers) - 2, len(movers) - 1
    is_w = midx >= i_pick
    rows = []
    errs = [("nominal", 0.0, 0.0, 0.0)] + [(f"dx {sx:+.1f} dy {sy:+.1f} yaw {sa:+.0f}", sx, sy, sa)
                                          for sx in (-P.DR03, P.DR03) for sy in (-P.DR03, P.DR03)
                                          for sa in (-P.DR03_DEG, P.DR03_DEG) if (sx > 0) == (sa > 0)]
    # 4 corner cases: x error with the yaw of the same sign (tine tips pushed furthest sideways), both y errors
    n_in = int(P.RETREAT_L / step)
    overall = (9e9, None)
    for k in slots:
        fixed, target, placed = fixed_by_slot[k]
        for seq in ("pick", "place"):
            if seq == "pick":
                frames = [("entry", -P.RETREAT_L + step * i, -P.RELEASE, False) for i in range(n_in)] + \
                         [("entry", 0.0, -P.RELEASE, False), ("rise", 0.0, -2.0, False), ("hover", 0.0, P.HOVER, True)] + \
                         [("exit", -step * i, P.HOVER, True) for i in range(1, n_in + 1)]
            else:
                yb = -P.PLACE_BACKOFF
                frames = [("entry", -P.RETREAT_L + step * i, P.HOVER, True) for i in range(n_in)] + \
                         [("entry", yb, P.HOVER, True), ("set down", yb, 1.0, True), ("release", yb, -P.RELEASE, False)] + \
                         [("exit", yb - step * i, -P.RELEASE, False) for i in range(1, n_in + 1)]
            for en, ex, ey, ea in errs:
                R = WC.rz(ea)
                worst = (9e9, -1, -1, "")
                for nm, y, z, with_w in frames:
                    t = np.array((ex, y + ey, P.PITCH * (k - 1) + z))
                    # the slot's own wafer: on its seat (pick, before the lift), carried, or placed (place, after release)
                    own_w = () if with_w else ((target,) if seq == "pick" else (placed,))
                    sel = (~is_w) | (midx == (i_pick if seq == "pick" else i_place)) if with_w else ~is_w
                    Q = mpts[sel] @ R.T + t
                    for fx in (fixed,) + own_w:
                        d, j, m = fx.query(Q)
                        if d < worst[0]:
                            worst = (d, (fx, j), int(midx[sel][m]), f"{nm} y {y:+.1f} z {z:+.1f}",
                                     (ex, y + ey, P.PITCH * (k - 1) + z, ea))
                d0, (fx, j), mi, where, pose = worst
                rows.append(dict(slot=k, seq=seq, err=en, min_mm=round(d0, 2), body=fx.names[j],
                                 mover=movers[mi][0], where=where))
                print(f"  slot {k} {seq:5s} {en:28s} min {d0:6.2f} mm ({movers[mi][0]} to {fx.names[j]}) at {where}",
                      flush=True)
                if d0 < overall[0]:
                    overall = (d0, (mi, fx.shapes[j], fx.names[j], pose, rows[-1]))
    d0, (mi, fs, fname, (x, y, z, a), row) = overall
    mv = movers[mi][1].rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a).translate(cq.Vector(x, y, z))
    dex = WC.exact(mv, fs)
    print(f"  exact (BRepExtrema) at the overall worst frame (slot {row['slot']} {row['seq']} {row['err']}, "
          f"{row['where']}): {dex:.3f} mm ({movers[mi][0]} to {fname}); sampled {d0:.3f}")
    rows.append(dict(exact_worst_mm=round(dex, 3), **row))
    return rows


def wafer_fp(r=None, dy=0.0):
    r = P.WAFER_R if r is None else r
    w = cyl(2 * r, 0, P.WAFER_T, 0, dy)
    return w.cut(box(-60, 60, flat_dist(r) + dy, 60 + dy, -1, 2)).val()


# ---------------------------------------------------------------- GIF hook (tools/render.py gif --script)
def place(s=0.0):
    """Hand-off of slot 3 as one parameter s in 0..1: entry at hover with the wafer (0-0.4), set down and release
    (0.4-0.55), retreat empty (0.55-1). Returns [(name, shape)] in Fu with the carrier, wafers and fork."""
    fork = fork_parts(full=True)
    k = 3
    if s < 0.4:
        y, z, w = -P.RETREAT_L * (1 - s / 0.4), P.HOVER, True
    elif s < 0.55:
        y, z, w = -P.PLACE_BACKOFF, P.HOVER - (P.HOVER + P.RELEASE) * (s - 0.4) / 0.15, (s - 0.4) / 0.15 < 0.4
    else:
        y, z, w = -P.PLACE_BACKOFF - P.RETREAT_L * (s - 0.55) / 0.45, -P.RELEASE, False
    out = [(n, sh.val() if isinstance(sh, cq.Workplane) else sh) for n, sh, _ in parts(with_wafers=False)]
    out += [(f"ref wafer slot {j}", fc_to_fu(wafer(j)).val()) for j in (1, 2, 4, 5)]
    fz = z if w else max(z, 0.0)
    if w or z >= 0:
        out.append(("ref wafer slot 3 (carried)", fc_to_fu(cq.Workplane().add(wafer_fp())
                                                           .translate((0, y, P.PITCH * 2 + max(z, 0.0)))).val()))
    else:
        out.append(("ref wafer slot 3", fc_to_fu(wafer(3, dy=-P.PLACE_BACKOFF)).val()))
    for n, sh in place_fork(fork, k, 0.0, y, z):
        out.append((f"ref ARM-WEE {n}", sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), P.ROT)
                    .translate(cq.Vector(0, 0, P.Z_S[0]))))
    del fz
    return out


# ---------------------------------------------------------------- main
def main():
    lst = parts(with_wafers=False)
    report = {"parts": {}, "frames": "Fu: origin = slot-1 wafer centre on the deck top, bench axes; Fc = Fp of slot 1"}
    tot = 0.0
    for n, s, m in lst:
        if m is None:
            continue
        v = vol_cm3(s)
        g = v * DENS[m]
        tot += g
        report["parts"][n] = dict(material=m, volume_cm3=round(v, 2), mass_g=round(g, 1), bbox_fu=bbox(s))
    report["mass_total_g"] = round(tot, 1)
    carrier = [n for n in report["parts"] if n.startswith(("WIO-CAS-M01", "WIO-CAS-B0", "WIO-CAS-M02", "WIO-CAS-M03",
                                                            "WIO-CAS-M04", "WIO-CAS-P02", "WIO-CAS-C01", "WIO-CAS-C02"))]
    report["carrier_mass_g"] = round(sum(report["parts"][n]["mass_g"] for n in carrier), 1)
    print("WIO-CAS CAD: parts (Fu), material, volume, mass")
    for n, d in report["parts"].items():
        print(f"  {n:62s} {d['material']:5s} {d['volume_cm3']:8.2f} cm3 {d['mass_g']:8.1f} g  bbox {d['bbox_fu']}")
    print(f"  total {tot:.0f} g (PETG at 45 % fill); carrier (lifted by the operator, without wafers) "
          f"{report['carrier_mass_g']:.0f} g")

    # single-part STEPs for the BOM (one of each made part)
    for pid, s in (("WIO-CAS-M01", shelf(1)), ("WIO-CAS-M03", bottom_plate()), ("WIO-CAS-M04", top_plate()),
                   ("WIO-CAS-M02", spacers()[1][1]), ("WIO-CAS-P01", nest()), ("WIO-CAS-P02", handle()),
                   ("WIO-CAS-B01", buttons(1)), ("WIO-CAS-M06", base_plate())):
        cq.exporters.export(s, str(HERE / f"{pid}.step"))
    asm_of(parts(with_wafers=False), "WIO-CAS").save(str(EXPORT / "WIO-CAS.step"))
    asm_of(parts(with_wafers=True, bar_in=True), "WIO-CAS-loaded").save(str(HERE / "WIO-CAS_loaded.step"))

    # checks in the bench frame
    print("\nC  placement checks (bench frame)")
    allpts = []
    for n, s, m in lst:
        b = (s.val() if isinstance(s, cq.Workplane) else s).BoundingBox()
        allpts.append((n, b))
    # exact distance of the unit to the enclosure inner faces (y 30 front, x 30 left) via rotated extents
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    worst = {}
    for n, s, m in lst:
        if "base plate" in n:
            continue
        sh = s.val() if isinstance(s, cq.Workplane) else s
        bb = Bnd_Box()
        BRepBndLib.AddOptimal_s(sh.wrapped, bb, False, False)
        x0, y0, z0, x1, y1, z1 = bb.Get()
        worst[n] = (x0 + P.SEAT_XY[0], y0 + P.SEAT_XY[1], x1 + P.SEAT_XY[0], y1 + P.SEAT_XY[1], z1)
    xmin = min(v[0] for v in worst.values())
    ymin = min(v[1] for v in worst.values())
    ymax = max(v[3] for v in worst.values())
    xmax = max(v[2] for v in worst.values())
    zmax = max(v[4] for v in worst.values())
    nx = min(worst, key=lambda k: worst[k][0])
    ny = min(worst, key=lambda k: worst[k][1])
    nyy = max(worst, key=lambda k: worst[k][3])
    print(f"  unit above the base plate spans bench x {xmin:.1f}..{xmax:.1f}, y {ymin:.1f}..{ymax:.1f}, "
          f"top {zmax:.1f} above the deck")
    print(f"  to the left inner face (x 30): {xmin - 30:.1f} mm ({nx}); to the front inner face (y 30): "
          f"{ymin - 30:.1f} mm ({ny}); rule >= 30 (ICD-01 1.5)")
    print(f"  back extent y {ymax:.1f} ({nyy}): WIO zone y <= 150 (ICD-01 1.3) -> zone change Q2")
    report["placement"] = dict(x=(round(xmin, 1), round(xmax, 1)), y=(round(ymin, 1), round(ymax, 1)),
                               top_above_deck=round(zmax, 1), wall_left=round(xmin - 30, 1),
                               wall_front=round(ymin - 30, 1))

    # ICD-03 3.3: structure inside the paddle footprint under each slot
    print("\nI  ICD-03 3.3: highest carrier structure inside the paddle footprint (tines |x| 41.5-54.5 for y <= 31.4,"
          " root |x| <= 54.5 for y <= -42.5), below each slot seat")
    fp = [box(41.5, 54.5, -200, 31.4, -60, 120), box(-54.5, -41.5, -200, 31.4, -60, 120),
          box(-54.5, 54.5, -200, -42.5, -60, 120)]
    struct = [shelf(k) for k in range(1, 6)] + [buttons(k) for k in range(1, 6)] + [stops(k) for k in range(1, 6)] \
        + [bottom_plate(), top_plate()] + [s for _, s, _ in spacers()]
    icd = {}
    for k in range(1, 6):
        zs = P.PITCH * (k - 1)
        top = -999.0
        for st in struct + [wafer(j) for j in range(1, 6) if j < k]:
            for f in fp:
                inter = st.intersect(f)
                if inter.vals() and inter.val().Volume() > 1e-6:
                    zt = inter.val().BoundingBox().zmax
                    if zt <= zs + 1e-6:
                        top = max(top, zt)
        icd[k] = round(zs - top, 2)
        print(f"  slot {k}: seat z {zs:5.1f} (Fc), highest structure under it in the footprint z {top:6.2f} -> "
              f"{zs - top:5.2f} mm proud (rule >= 8)")
    report["icd03_proud_mm"] = icd

    print("\nH  hand-off check: ARM-WEE fork (ARM-WEE_handoff.step) along the pick and place sequences, DR-03 errors")
    import os
    if os.environ.get("SKIP_H"):
        return
    rows = handoff_check(fork_parts())
    report["handoff"] = rows
    worst_nom = min(r["min_mm"] for r in rows if r["err"] == "nominal" and "exact_worst_mm" not in r)
    worst_err = min(r["min_mm"] for r in rows if "exact_worst_mm" not in r)
    print(f"  -> nominal minimum {worst_nom:.2f} mm; with the DR-03 errors minimum {worst_err:.2f} mm (rule > 0, "
          f"WIO-CAS-R08: > 0 with errors, >= 1.0 nominal)")
    report["handoff_min_nominal_mm"] = worst_nom
    report["handoff_min_with_errors_mm"] = worst_err
    (HERE / "cad_report.json").write_text(json.dumps(report, indent=1, default=str))
    print("\nwrote cad/WIO-CAS-*.step (made parts), cad/WIO-CAS_loaded.step (wafers, bar in), export/WIO-CAS.step, "
          "cad_report.json")


if __name__ == "__main__":
    if "--dia" in sys.argv:        # SEMI M1 size check: python3 cas_cad.py --dia 99.5 > cas_cad_output_d99.5.txt
        d = float(sys.argv[sys.argv.index("--dia") + 1])
        print(f"H  hand-off check with a {d:.1f} mm wafer (SEMI M1 100 +- 0.5): seated wafers against the stops at "
              f"y {seat_shift(d / 2):+.3f} mm (Fc), picked wafers ride on the paddle with that offset, placed wafers come "
              f"centred from the prealigner; slots 1 and 5, DR-03 errors")
        rows = handoff_check(fork_parts(), slots=(1, 5), dia=d)
        body = [r for r in rows if "exact_worst_mm" not in r]
        print(f"  -> nominal minimum {min(r['min_mm'] for r in body if r['err'] == 'nominal'):.2f} mm; with the DR-03 "
              f"errors {min(r['min_mm'] for r in body):.2f} mm (WIO-CAS-R08: > 0 with errors, >= 1.0 nominal)")
        (HERE / f"cad_report_d{d:.1f}.json").write_text(json.dumps(rows, indent=1, default=str))
    else:
        main()
