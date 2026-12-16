#!/usr/bin/env python3
"""ARM-RCK tool rack CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 rck_cad.py > rck_cad_output.txt   # writes cad/*.step, cad/export/ARM-RCK.step, cad_report.json

All dimensions come from ../calcs/rck_params.py (slots, collar standard, cradle). Export frame (ADR-0018): the deck
frame D of the ARM-INT model: bench x, y, z above the deck top, so the placement is (0, 0, 186.18). Parts are named
"RCK-<part> s<slot>". Bought parts are simplified envelopes named "(COTS, simplified)". Reference copies of the parked
tools (docking-tool envelope, ARM-WEE fork) are written only to ARM-RCK_with_tools.step (renders), never to the export.

Hooks for tools/render.py gif --script: place(dz) (a docking tool with its rack collar coming down into slot 1),
place5(dz) (the ARM-WEE fork coming down into slot 5).
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
# rck_model (stations for the foot-plate check) is imported lazily: it loads the ARM-INT model
import rck_params as P  # noqa: E402

EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)
DENS = {"6061": 2.70, "PEEK": 1.30, "NdFeB": 7.50, "430": 7.70, "PCB": 1.85, "POM": 1.41, "PP": 0.90, "Si": 2.33,
        "steel": 7.85, "COTS": None, "ref": None}
REPO = HERE.parents[5]
WEE_STEP = REPO / "stations/arm-station/units/wafer-end-effector/02-design/cad/export/ARM-WEE.step"


# ---------------------------------------------------------------- primitives (Fm, mm)
def cyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def sector(r0, r1, a0, a1, z0, z1):
    n = max(6, int((a1 - a0) / 3))
    out = [polar(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    inn = [polar(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)]
    return cq.Workplane("XY").workplane(offset=z0).polyline(out + inn).close().extrude(z1 - z0)


def radial_bar(a, r0, r1, w, z0, z1):
    return box(r0, r1, -w / 2, w / 2, z0, z1).rotate((0, 0, 0), (0, 0, 1), a)


def place_fm(wp, xy, yaw, z=P.Z_T):
    return wp.rotate((0, 0, 0), (0, 0, 1), yaw).translate((xy[0], xy[1], z))


# ---------------------------------------------------------------- rack collar RCK-M05 (docking tools; tool side, R05)
def vee_cut(a, z_under, cls="D"):
    """90 deg radial vee in a tab underside along angle a, depth VEE_DEPTH[cls], over the tab length."""
    d = P.VEE_DEPTH[cls]
    prof = (cq.Workplane("YZ").polyline([(-d, 0), (d, 0), (0, d)]).close()
            .extrude(P.TAB_R[1] - P.TAB_R[0] + 2).translate((P.TAB_R[0] - 1, 0, z_under - 0.001)))
    return prof.rotate((0, 0, 0), (0, 0, 1), a)


def collar_d():
    """Docking-tool rack collar: Ø48 disc under the ATC-TP plate (inside the Ø49 keep-out) + 3 tabs below z -7.5
    (under the ARM-ATC lug inserts, which end at z -6.1) with the class D vees, the 270 deg tab to r 56.5 with the
    target pocket; 4 x M3 clearance on the 30 mm square (the tool bracket screws through it into the plate), wire bore
    Ø14 and U1/U2 port bores Ø3 with AS568-001 glands on both faces."""
    z_top, z_bot = P.ATC.TP_BOT, P.COLLAR_Z[1]
    s = cyl(24.0, z_bot, z_top)
    for a in P.VEE_ANG["D"]:
        r1 = P.TAB_R_MAG if a == P.MAG_TAB["D"] else P.TAB_R[1]
        tab = box(20.0, r1 - P.TAB_W / 2, -P.TAB_W / 2, P.TAB_W / 2, z_bot, P.COLLAR_Z[0])
        tab = tab.union(cyl(P.TAB_W / 2, z_bot, P.COLLAR_Z[0], r1 - P.TAB_W / 2, 0))
        c = P.TAB_CHAMFER                                    # lead-in: 45 deg chamfer on both lower side edges
        for sy in (-1, 1):
            y0 = sy * P.TAB_W / 2
            prism = (cq.Workplane("YZ").polyline([(y0, z_bot - 0.01), (y0 - sy * c, z_bot - 0.01), (y0 + sy * 0.01, z_bot + c)])
                     .close().extrude(r1 + 2).translate((10.0, 0, 0)))
            tab = tab.cut(prism)
        tab = tab.rotate((0, 0, 0), (0, 0, 1), a)
        s = s.union(tab).cut(vee_cut(a, z_bot, "D"))
    tx, ty = polar(P.TARGET_R, P.MAG_TAB["D"])
    s = s.cut(cyl(P.TARGET_D / 2 + 0.01, z_bot - 1, z_bot + P.TARGET_T, tx, ty))
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = s.cut(cyl(1.7, z_bot - 1, z_top + 1, sx * P.ATC.TP_SCREW[0], sy * P.ATC.TP_SCREW[1]))
    s = s.cut(cyl(7.0, z_bot - 1, z_top + 1, 0, -9.0))
    for (px, py) in P.ATC.PORTS.values():
        s = s.cut(cyl(1.5, z_bot - 1, z_top + 1, px, py))
    return s


def target_d():
    tx, ty = polar(P.TARGET_R, P.MAG_TAB["D"])
    return cyl(P.TARGET_D / 2, P.COLLAR_Z[1], P.COLLAR_Z[1] + P.TARGET_T, tx, ty)


# ---------------------------------------------------------------- cradle yoke RCK-M01 (class D) / RCK-M02 (class F)
def yoke(cls):
    """RCK-M01 (class D) / RCK-M02 (class F): 1/4 in 6061 laser blank (sector r 31-54 + lobes; class F: bore contoured outside the fork lift shadow, rck_fork_shadow.py; column
    hole), then on the Carvera: reamed Ø2.90 ball holes in the top face, reamed 4 H7 post holes, 1.5 mm reliefs under
    the tabs, magnet pocket (class D), sensor pocket, 3 mm square column socket and the M6 tie-rod thread from below."""
    a = P.VEE_ANG[cls]
    a0, a1 = a[1] - 8, a[0] + 360 + 8
    z1 = P.YOKE_TOP[cls]
    z0 = z1 - P.YOKE_T
    yr = P.YOKE_R[cls]
    s = sector(yr[0], yr[1], a0, a1, z0, z1)
    for ang in a:                                            # rounded ends / lobes under each tab
        s = s.union(cyl((yr[1] - yr[0]) / 2, z0, z1, *polar(sum(yr) / 2, ang)))
    if P.MAG_TAB[cls] is not None:
        s = s.union(cyl(7.0, z0, z1, *polar(P.TARGET_R, P.MAG_TAB[cls])))
    if cls == "D":                                           # trim: stay out of the ICD-02 body envelope (y >= 20)
        s = s.cut(box(-80, 80, P.YOKE_D_YMAX, 80, z0 - 1, z1 + 1))
    if cls == "F":                                           # contoured bore: outside the fork's lift shadow + gap
        bore = [polar(P.yoke_bore("F", d), d) for d in range(360)]
        s = s.cut(cq.Workplane("XY").workplane(offset=z0 - 1).polyline(bore).close().extrude(z1 - z0 + 2))
    for ang in a:
        x, y = polar(P.VEE_R, ang)
        # relief under the tab (both classes since the fork overlap fix), a land of PED_D around the ball
        rel = radial_bar(ang, P.TAB_R[0] - 1, P.TAB_R[1] + 1, P.TAB_W + 2, z1 - P.RELIEF, z1 + 1)
        if ang == P.MAG_TAB[cls]:
            rel = rel.cut(cyl(7.0, z0, z1 + 2, *polar(P.TARGET_R, ang)))
        s = s.cut(rel.cut(cyl(P.PED_D / 2, z0, z1 + 2, x, y)))
        s = s.cut(cyl(P.BALL_HOLE_D[cls] / 2, z1 - 2.5, z1 + 1, x, y))
        for sd in P.POST_SIDES[cls][ang]:
            px, py = polar(P.POST_R, ang)
            px += -math.sin(math.radians(ang)) * sd * P.POST_OFF
            py += math.cos(math.radians(ang)) * sd * P.POST_OFF
            s = s.cut(cyl(P.POST_D / 2, z0 - 1, z1 + 1, px, py))
    if P.MAG_TAB[cls] is not None:                           # magnet pocket from the top (magnet + shims)
        mx, my = polar(P.TARGET_R, P.MAG_TAB[cls])
        s = s.cut(cyl(P.MAG_D / 2 + 0.05, z1 - P.MAG_T - 0.6, z1 + 1, mx, my))
    sa = P.SENSOR_ANG[cls]                                   # sensor pocket under a tab land
    sx, sy = polar(P.SENSOR_R, sa)
    sx += -math.sin(math.radians(sa)) * P.SENSOR_TAN
    sy += math.cos(math.radians(sa)) * P.SENSOR_TAN
    hr, ht = P.SENSOR_POCKET[0] / 2, P.SENSOR_POCKET[1] / 2
    s = s.cut(box(-hr, hr, -ht, ht, z1 - 2.6, z1 + 1).rotate((0, 0, 0), (0, 0, 1), sa).translate((sx, sy, 0)))
    cx, cy = polar(P.COL_R, P.COL_ANG[cls])                  # column socket + M6 tie-rod clearance (nut on top)
    h = P.COL_W / 2 + 0.1
    sock = box(-h, h, -h, h, z0 - 1, z0 + P.COL_SOCKET).rotate((0, 0, 0), (0, 0, 1), P.COL_ANG[cls]).translate((cx, cy, 0))
    return s.cut(sock).cut(cyl(3.2, z0 - 1, z1 + 1, cx, cy))


def posts(cls):
    """RCK-C06: ISO 8734 Ø4 m6 x 12 dowels pressed in the yoke (lead-in posts)."""
    z1 = P.YOKE_TOP[cls]
    s = None
    for ang in P.VEE_ANG[cls]:
        for sd in P.POST_SIDES[cls][ang]:
            px, py = polar(P.POST_R, ang)
            px += -math.sin(math.radians(ang)) * sd * P.POST_OFF
            py += math.cos(math.radians(ang)) * sd * P.POST_OFF
            c = cyl(P.POST_D / 2, P.POST_TOP - 12.0, P.POST_TOP, px, py).faces(">Z").edges().chamfer(0.5)
            s = c if s is None else s.union(c)
    return s


def sensor_pcb(cls):
    sa = P.SENSOR_ANG[cls]
    sx, sy = polar(P.SENSOR_R, sa)
    sx += -math.sin(math.radians(sa)) * P.SENSOR_TAN
    sy += math.cos(math.radians(sa)) * P.SENSOR_TAN
    top = P.COLLAR_Z[1] - P.SENSOR_GAP
    hr, ht, e = P.SENSOR_PCB[0] / 2, P.SENSOR_PCB[1] / 2, P.SENSOR_EMIT
    pcb = box(-hr, hr, -ht, ht, top - 2.3, top - 1.5).union(box(-1.7, 1.7, e - 1.35, e + 1.35, top - 1.5, top))
    return pcb.rotate((0, 0, 0), (0, 0, 1), sa).translate((sx, sy, 0))


def balls(cls):
    s = None
    for ang in P.VEE_ANG[cls]:
        x, y = polar(P.VEE_R, ang)
        b = cq.Workplane("XY").sphere(P.BALL_R[cls]).translate((x, y, P.BALL_Z[cls]))
        s = b if s is None else s.union(b)
    return s


def magnet(cls):
    mx, my = polar(P.TARGET_R, P.MAG_TAB[cls])
    top = P.COLLAR_Z[1] - P.POLE_GAP
    return cyl(P.MAG_D / 2, top - P.MAG_T, top, mx, my)


def column(cls):
    """RCK-C04: 3/4 in square 6061 tube from the base plate into the yoke socket (COTS, saw-cut)."""
    z0, z1 = P.BASE_TOP - P.Z_T_CLS[cls], P.YOKE_TOP[cls] - P.YOKE_T + P.COL_SOCKET
    h, w = P.COL_W / 2, P.COL_W / 2 - P.COL_WALL
    c = box(-h, h, -h, h, z0, z1).cut(box(-w, w, -w, w, z0 - 1, z1 + 1))
    cx, cy = polar(P.COL_R, P.COL_ANG[cls])
    return c.rotate((0, 0, 0), (0, 0, 1), P.COL_ANG[cls]).translate((cx, cy, 0))


def rod(cls):
    """RCK-C05: M6 tie-rod screwed into the tapped base plate, through the tube and the yoke, nut + washer on the yoke
    top (simplified: rod Ø6 + nut Ø10 x 5)."""
    cx, cy = polar(P.COL_R, P.COL_ANG[cls])
    zt = P.YOKE_TOP[cls]
    return cyl(3.0, -P.Z_T_CLS[cls] + P.PAD_H, zt + 6.0, cx, cy).union(cyl(5.0, zt, zt + 5.0, cx, cy))


# ---------------------------------------------------------------- base plates RCK-S01 (deck frame)
def column_feet(pre_e=False):
    """column foot centres (deck xy); pre_e: plate C feet at the position the plate was designed at (rck_params.PRE_E)."""
    pre = getattr(P, "PRE_E", {}) if pre_e else {}
    out = []
    for k, (nm, cls, xy, yaw) in P.SLOTS.items():
        xy = pre.get(k, xy)
        cx, cy = polar(P.COL_R, P.COL_ANG[cls] + yaw)
        out.append((k, xy[0] + cx, xy[1] + cy))
    acc = getattr(P, "ACC", None)
    if acc:
        x, y = pre.get("acc", acc["xy"])
        out.append(("acc", x, y))
    return out


FOOT_IN, FOOT_OUT, FOOT_HALF = 14.0, 62.0, 38.0   # 76 x 76 foot plate, column 14 mm from one edge


_STATIONS = None


def _station_rects():
    """plan rectangles (mm) of every other station body and zone from the FRM-ENC scene (rck_model)."""
    global _STATIONS
    if _STATIONS is None:
        import rck_model as M
        M.use_scene(False)
        _STATIONS = [(20.0, (b.lo[0] * 1e3, b.lo[1] * 1e3, b.hi[0] * 1e3, b.hi[1] * 1e3)) for b in M.station_boxes()
                     if b.station not in ("ENC",)]
        # other stations' zones (ICD-01 1.3): stay out (0 mm); bodies keep 20 mm
        # PRS zone from y 465 (PRS-MFR frame front): the empty front strip x 620-1000, y 300-465 holds the slot 5 fork
        # cradle (ICD-01 1.3/1.5 zone exception, PM round 3, SW-ORC finding F1, MCORE-226); PRS bodies keep 20 mm
        _STATIONS += [(0.0, r) for r in ((330, 650, 620, 850), (620, 465, 1000, 850), (0, 550, 330, 850),
                                         (620, 0, 1000, 300), (0, 0, 330, 150), (0, 150, 200, 185))]  # WIO + PR #66
    return _STATIONS


def _rect_dist(q, r):
    x0, y0, x1, y1 = r
    dx, dy = max(x0 - q[0], 0, q[0] - x1), max(y0 - q[1], 0, q[1] - y1)
    return math.hypot(dx, dy) if (dx or dy) else -min(q[0] - x0, x1 - q[0], q[1] - y0, y1 - q[1])


def _poly_clearance(poly):
    pts = []
    for k in range(len(poly)):
        a, b = np.array(poly[k]), np.array(poly[(k + 1) % len(poly)])
        pts += [tuple(a + (b - a) * t) for t in np.linspace(0, 1, 12)]
    bx, by, br = P.ARM_BASE
    d_st = min(_rect_dist(q, r) - m + 20.0 for q in pts for m, r in _station_rects())
    d_ko = min(_seg_dist((bx, by), poly[k], poly[(k + 1) % len(poly)]) for k in range(len(poly))) - br
    return min(d_st - 20.0, d_ko)


def foot_poly(f):
    """100 x 100 foot plate with the column 16 mm from one edge, turned (15 deg steps) to stay >= 20 mm from every
    station body and zone and outside the r 100 arm-base keep-out (best clearance)."""
    _, x, y = f
    c = np.array([x, y])
    best = None
    for a in range(0, 360, 15):
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        t = np.array([-u[1], u[0]])
        poly = [tuple(c - FOOT_IN * u - FOOT_HALF * t), tuple(c + FOOT_OUT * u - FOOT_HALF * t),
                tuple(c + FOOT_OUT * u + FOOT_HALF * t), tuple(c - FOOT_IN * u + FOOT_HALF * t)]
        m = _poly_clearance(poly)
        if best is None or m > best[0]:
            best = (m, poly)
    return best[1]


def _overlap(p1, p2):
    from matplotlib.path import Path as Poly
    a, b = Poly(p1), Poly(p2)
    return any(b.contains_point(q) for q in p1) or any(a.contains_point(q) for q in p2)


def groups(pre_e=False):
    """feet whose foot plates overlap share one plate (convex hull of their foot plates)."""
    feet = column_feet(pre_e)
    polys = [foot_poly(f) for f in feet]
    lab = list(range(len(feet)))
    for i in range(len(feet)):
        for j in range(i + 1, len(feet)):
            if _overlap(polys[i], polys[j]):
                a_, b_ = lab[i], lab[j]
                lab = [a_ if v == b_ else v for v in lab]
    out = {}
    for f, l in zip(feet, lab):
        out.setdefault(l, []).append(f)
    return list(out.values())


def base_outline(feet, margin=0.0):
    from scipy.spatial import ConvexHull
    pts = np.array([q for f in feet for q in foot_poly(f)])
    pts = np.vstack([pts + margin * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
                     for a in range(0, 360, 45)]) if margin else pts
    h = ConvexHull(pts)
    return [tuple(map(float, pts[i])) for i in h.vertices]


GRID = 25.0


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))


def grid_holes(poly, feet):
    """3-2-1 fixing on the deck grid (G(i, j) = (12.5 + 25 i, 12.5 + 25 j); PM review round 1): one locating pin L1
    (Ø8 g6 in a reamed 8 H7 hole) and 2 M6 clamp bolts, the three spanning the widest triangle, with a shim-ring pad
    under each (Z). The pin sets X/Y; the clamped friction holds the rotation, so a refitted plate needs its slot
    re-taught. All >= 9 mm inside the plate and >= 14 mm from a column foot."""
    from matplotlib.path import Path as Poly
    import itertools
    pp = Poly(poly)
    cand = []
    for i in range(40):
        for j in range(34):
            x, y = 12.5 + GRID * i, 12.5 + GRID * j
            if not pp.contains_point((x, y)):
                continue
            d_edge = min(_seg_dist((x, y), poly[k], poly[(k + 1) % len(poly)]) for k in range(len(poly)))
            if d_edge < 9 or min(math.hypot(x - fx, y - fy) for _, fx, fy in feet) < 14:
                continue
            cand.append((x, y))
    def area(a, b, c):
        return abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
    tri = max(itertools.combinations(cand, 3), key=lambda t: area(*t))
    return tri[0], None, list(tri[1:])


def base_plates():
    """one RCK-S01 plate per group of columns; returns [(shape, outline, (l1, l2, bolts), feet)]."""
    out = []
    for feet in groups(pre_e=True):
        m = 0.0
        while True:                                  # grow a small foot plate until it holds the pin and 2 bolts
            poly = base_outline(feet, m)
            try:
                l1, l2, bolts = grid_holes(poly, feet)
                if len(bolts) == 2:
                    break
            except ValueError:
                pass
            m += 5.0
        assert _poly_clearance(poly) >= -0.5, "base plate within 20 mm of a station or inside the arm-base keep-out"
        if any(f[0] in getattr(P, "PRE_E", {}) for f in feet):   # layout E: plate C re-fixed on the grid (ADR-0023)
            dx, dy = P.PLATE_C_MOVE
            assert dx % GRID == 0 and dy % GRID == 0, "plate C move must be a deck grid multiple"
            poly = [(x + dx, y + dy) for x, y in poly]
            l1, l2, bolts = (l1[0] + dx, l1[1] + dy), l2, [(x + dx, y + dy) for x, y in bolts]
            feet = [(k, x + dx, y + dy) for k, x, y in feet]
            now = {(str(k), round(x, 6), round(y, 6)) for k, x, y in column_feet()}
            assert {(str(k), round(x, 6), round(y, 6)) for k, x, y in feet} <= now, \
                "plate C feet do not land on the slot 3 / accessory columns"
        s = cq.Workplane("XY").workplane(offset=P.PAD_H).polyline(poly).close().extrude(P.BASE_T)
        s = s.cut(cyl(4.0, 0, 10, *l1))                                     # L1 Ø8 H7 (reamed)
        for bx, by in bolts:
            s = s.cut(cyl(3.3, 0, 10, bx, by))
        for _, cx, cy in feet:
            s = s.cut(cyl(2.5, 0, 10, cx, cy))                                # M6 tap drill, tapped by hand
        out.append((s, poly, (l1, l2, bolts), feet))
    return out


def pads(fix):
    """RCK-C08: DIN 988 shim rings 1.0 thick under the plate at the 2 clamp bolts (6 x 12) and the pin (8 x 14) = the
    3 contact pads (Z) of the 3-2-1 fixing."""
    s = None
    for (x, y), (ro, ri) in [(b, (6.0, 3.0)) for b in fix[2]] + [(fix[0], (7.0, 4.0))]:
        c = cyl(ro, 0, P.PAD_H, x, y).cut(cyl(ri, -1, 2, x, y))
        s = c if s is None else s.union(c)
    return s, fix[2]


# ---------------------------------------------------------------- accessories RCK-M04 (R02, R18)
ACC = None   # (x, y, yaw, top z) set from the layout (rck_params.ACC if present)


def accessories():
    """Block with the dispense purge cup (PP vial Ø16 x 20 in a Ø16.2 pocket), the nozzle cleaning brush (Ø12 nylon
    brush, bristles up, in a Ø12 pocket) and the scribe tip target (10 x 10 x 0.5 Si chip on a 12 x 12 land), in a row
    along the block x axis at 24 mm pitch; on its own 12 x 16 column like the cradles."""
    acc = getattr(P, "ACC", None)
    if acc is None:
        return []
    (x, y), yaw, top = acc["xy"], acc["yaw"], acc["top"]
    blk = box(-36, 36, -11, 11, top - 12, top)
    blk = blk.cut(cyl(8.1, top - 10, top + 1, -24, 0)).cut(cyl(6.1, top - 10, top + 1, 0, 0))
    blk = blk.cut(box(18, 30, -6, 6, top - 0.6, top + 1))
    h, w = P.COL_W / 2, P.COL_W / 2 - P.COL_WALL
    col = box(-h, h, -h, h, P.BASE_TOP, top - 12).cut(box(-w, w, -w, w, 0, top))
    cup = cyl(8.0, top - 10, top + 6, -24, 0).cut(cyl(7.0, top - 9, top + 7, -24, 0))
    brush = cyl(6.0, top - 10, top - 2, 0, 0).union(cyl(5.5, top - 2, top + 8, 0, 0))
    chip = box(19, 29, -5, 5, top - 0.6, top - 0.1)

    def T(w):
        return w.rotate((0, 0, 0), (0, 0, 1), yaw).translate((x, y, 0))
    return [("RCK-M04 accessory block", T(blk), "6061"), ("RCK-C04 accessory column tube (COTS, saw-cut)", T(col), "6061"),
            ("RCK-C09 purge cup (COTS, simplified)", T(cup), "COTS"),
            ("RCK-C10 nozzle brush (COTS, simplified)", T(brush), "COTS"),
            ("RCK-C11 scribe tip target Si (COTS, simplified)", T(chip), "COTS")]


# ---------------------------------------------------------------- assembly
def build(with_collars=True):
    parts = []
    for k, (nm, cls, xy, yaw) in P.SLOTS.items():
        tag = f"s{k}"
        parts.append((f"RCK-M0{1 if cls == 'D' else 2} yoke {tag}", place_fm(yoke(cls), xy, yaw, P.Z_T_CLS[cls]), "6061"))
        parts.append((f"RCK-C04 column tube {tag} (COTS, saw-cut)", place_fm(column(cls), xy, yaw, P.Z_T_CLS[cls]), "6061"))
        parts.append((f"RCK-C05 tie-rod {tag} (COTS, simplified)", place_fm(rod(cls), xy, yaw, P.Z_T_CLS[cls]), "steel"))
        parts.append((f"RCK-C01 PEEK balls {tag} (COTS, simplified)", place_fm(balls(cls), xy, yaw, P.Z_T_CLS[cls]), "PEEK"))
        parts.append((f"RCK-C06 lead-in dowels {tag} (COTS, simplified)", place_fm(posts(cls), xy, yaw, P.Z_T_CLS[cls]), "steel"))
        parts.append((f"RCK-J01 sensor PCB {tag} (simplified)", place_fm(sensor_pcb(cls), xy, yaw, P.Z_T_CLS[cls]), "PCB"))
        if P.MAG_TAB[cls] is not None:
            parts.append((f"RCK-C02 magnet {tag} (COTS, simplified)", place_fm(magnet(cls), xy, yaw, P.Z_T_CLS[cls]), "NdFeB"))
            if with_collars:
                parts.append((f"RCK-M05 rack collar {tag}", place_fm(collar_d(), xy, yaw, P.Z_T_CLS[cls]), "6061"))
                parts.append((f"RCK-C03 target {tag} (COTS, simplified)", place_fm(target_d(), xy, yaw, P.Z_T_CLS[cls]), "steel"))
    for gi, (b, poly, fix, feet) in enumerate(base_plates()):
        tag = "+".join(f"s{f[0]}" if f[0] != "acc" else "acc" for f in feet)
        parts.append((f"RCK-S01 base plate {chr(65 + gi)} ({tag})", b, "6061"))
        pd, _ = pads(fix)
        if pd is not None:
            parts.append((f"RCK-C08 shim-ring pads {chr(65 + gi)} (COTS, simplified)", pd, "steel"))
    parts += accessories()
    return parts


def ref_tools():
    """Reference bodies for renders only: docking-tool envelope (ICD-02 80 x 80 at C + working arm) under each class D
    slot, and the ARM-WEE export in slot 5."""
    out = []
    for k, (nm, cls, xy, yaw) in P.SLOTS.items():
        if cls == "D":
            c = P.PLATE_TO_C
            env = box(-P.BODY_HALF, P.BODY_HALF, c - P.BODY_HALF, c + P.BODY_HALF, P.BODY_Z[1], P.BODY_Z[0])
            env = env.union(box(-P.ARM_HALF, P.ARM_HALF, c, P.ARM_Y1, P.ARM_Z[1], P.ARM_Z[0]))
            env = env.union(cyl(P.ATC.TP_R, P.ATC.TP_BOT, 0.0))
            out.append((f"ref docking tool envelope s{k} ({nm})", place_fm(env, xy, yaw, P.Z_T_CLS[cls]), "ref"))
        else:
            w = cq.importers.importStep(str(WEE_STEP))
            out.append((f"ref ARM-WEE fork s{k}", place_fm(w, xy, yaw, P.Z_T_CLS[cls]), "ref"))
    return out


def place(dz=0.0):
    """tools/render.py gif hook: slot 1 cradle, and a docking tool (collar, target, plate, envelope) dz above its seat."""
    nm, cls, xy, yaw = P.SLOTS[1]
    fixed = [("RCK-M01 yoke", place_fm(yoke(cls), xy, yaw, P.Z_T_CLS[cls])), ("RCK-C04 column tube", place_fm(column(cls), xy, yaw, P.Z_T_CLS[cls])),
             ("RCK-C01 PEEK balls", place_fm(balls(cls), xy, yaw, P.Z_T_CLS[cls])), ("RCK-C02 magnet", place_fm(magnet(cls), xy, yaw, P.Z_T_CLS[cls])),
             ("RCK-J01 sensor PCB", place_fm(sensor_pcb(cls), xy, yaw, P.Z_T_CLS[cls]))]
    c = P.PLATE_TO_C
    env = box(-P.BODY_HALF, P.BODY_HALF, c - P.BODY_HALF, c + P.BODY_HALF, P.BODY_Z[1], -14.0)
    moving = [("TOOL RCK-M05 rack collar", collar_d()), ("TOOL RCK-C03 target", target_d()),
              ("TOOL ATC-TP plate", cyl(P.ATC.TP_R, P.ATC.TP_BOT, P.ATC.TP_TOP)),
              ("TOOL docking tool body (envelope below the collar)", env)]
    return fixed + [(n, place_fm(s.translate((0, 0, dz)), xy, yaw, P.Z_T_CLS[cls])) for n, s in moving]


def place5(dz=0.0):
    """tools/render.py gif hook: slot 5 cradle (class F, no magnet) and the designed ARM-WEE fork (export STEP, PR #61
    with the MCORE-203 2.0 mm vees) dz above its seat."""
    nm, cls, xy, yaw = P.SLOTS[5]
    z = P.Z_T_CLS[cls]
    fixed = [("RCK-M02 yoke", place_fm(yoke(cls), xy, yaw, z)), ("RCK-C04 column tube", place_fm(column(cls), xy, yaw, z)),
             ("RCK-C01 PEEK balls", place_fm(balls(cls), xy, yaw, z)), ("RCK-C06 lead-in posts", place_fm(posts(cls), xy, yaw, z)),
             ("RCK-J01 sensor PCB", place_fm(sensor_pcb(cls), xy, yaw, z))]
    w = cq.importers.importStep(str(WEE_STEP))
    return fixed + [("TOOL ARM-WEE fork", place_fm(w.translate((0, 0, dz)), xy, yaw, z))]


def asm_of(parts, name):
    a = cq.Assembly(name=name)
    for n, s, *_ in parts:
        a.add(s, name=n)
    return a


if __name__ == "__main__":
    report = {"parts": {}, "slots": {str(k): v for k, v in P.SLOTS.items()}}
    parts = build()
    exported = set()
    for n, s, m in parts:
        bb = s.val().BoundingBox()
        vol = s.val().Volume()
        g = vol * DENS[m] / 1000 if DENS.get(m) else None
        report["parts"][n] = {"material": m, "volume_mm3": round(vol, 1), "mass_g": None if g is None else round(g, 1),
                              "bbox": [round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]}
        key = n.split(" ")[0]
        if "COTS" not in n and "simplified" not in n and key not in exported:
            # part STEPs in the part's own frame (Fm for slot parts: slot 1 / slot 5 instance re-centred)
            cq.exporters.export(s, str(HERE / f"ARM-RCK-{key[4:]}.step"))
            exported.add(key)
        print(f"{n:52s} {m:6s} vol {vol:10.1f} mm3  mass {('-' if g is None else f'{g:7.1f} g'):>10s}  "
              f"x {bb.xmin:6.1f}..{bb.xmax:6.1f}  y {bb.ymin:6.1f}..{bb.ymax:6.1f}  z {bb.zmin:6.1f}..{bb.zmax:6.1f}")
    # single-part STEPs in Fm for the part renders (yokes, collar, column)
    for nm_, shp in (("M01_yoke_D", yoke("D")), ("M02_yoke_F", yoke("F")), ("M05_rack_collar", collar_d()),
                     ):
        cq.exporters.export(shp, str(HERE / f"ARM-RCK-{nm_}_Fm.step"))
    asm_of([p for p in parts if not p[0].startswith("RCK-M05") and not p[0].startswith("RCK-C03")],
           "ARM-RCK").export(str(EXPORT / "ARM-RCK.step"))
    asm_of(parts + ref_tools(), "ARM-RCK-with-tools").export(str(HERE / "ARM-RCK_with_tools.step"))
    asm_of([(n, s) for n, s in place(0.0)], "ARM-RCK-slot1-seated").export(str(HERE / "ARM-RCK_slot1_seated.step"))
    asm_of([(n, s) for n, s in place5(0.0)], "ARM-RCK-slot5-seated").export(str(HERE / "ARM-RCK_slot5_seated.step"))
    rack = [v for k, v in report["parts"].items() if v["mass_g"] and not k.startswith(("RCK-M05", "RCK-C03"))]
    m_rack = sum(v["mass_g"] for v in rack)
    m_coll = report["parts"].get("RCK-M05 rack collar s1", {}).get("mass_g")
    report["mass_rack_made_g"] = round(m_rack, 1)
    report["mass_collar_g"] = m_coll
    report["base_plates"] = []
    for gi, (b, poly, fix, feet) in enumerate(base_plates()):
        bb = b.val().BoundingBox()
        report["base_plates"].append({"name": chr(65 + gi), "feet": [f[0] for f in feet],
                                      "size": [round(bb.xlen, 1), round(bb.ylen, 1)],
                                      "outline": [[round(x, 1), round(y, 1)] for x, y in poly],
                                      "pin": fix[0],
                                      "bolts": fix[2]})
    report["column_feet"] = column_feet()
    print(f"\nrack (no tools, no collars): {m_rack:.1f} g of modelled parts (made + magnets, balls, PCBs)")
    print(f"rack collar RCK-M05 (on each docking tool): {m_coll} g + target")
    for bp in report["base_plates"]:
        print(f"base plate {bp['name']} (slots {bp['feet']}): {bp['size'][0]} x {bp['size'][1]} mm; 3-2-1 on the deck grid: "
              f"pin {bp['pin']}, clamp bolts {bp['bolts']} (shim-ring pads at all three)")
    (HERE / "cad_report.json").write_text(json.dumps(report, indent=1, default=str))
    print("wrote export/ARM-RCK.step, ARM-RCK_with_tools.step, ARM-RCK_slot1_seated.step, part STEPs, cad_report.json")
