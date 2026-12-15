#!/usr/bin/env python3
"""WET-BNC spin-etch processor CAD (CadQuery, shared venv /Users/raybello/.venvs/mcore-cad). Run from anywhere:

    /Users/raybello/.venvs/mcore-cad/bin/python bnc_cad.py
        -> cad/WET-BNC-<id>.step (made parts), cad/export/WET-BNC.step (lid closed, ADR-0018 local frame),
           cad/WET-BNC_lid-open.step, cad/cad_report.json, printed table (cad/bnc_cad_output.txt)

Frame Fw: origin on the spindle axis at the deck top, X/Y parallel to the bench frame, Z up (placement (195, 690, 186.18)).
Numbers come from ../calcs/bnc_params.py. Reused CTS-SPN made parts are imported from their merged STEP files
(stations/coat-station/units/spin-coater/02-design/cad/CTS-SPN-*.step), turned about the spindle axis and raised by
DZ = 25 mm, never redrawn: "R-" prefix + the CTS id. Purchased parts are simplified envelopes named "(COTS, simplified)".
build_scene(t) and build_drain(s) are used by tools/render.py gif for the hand-off and drain-valve motion images.
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import bnc_params as P  # noqa: E402

C, X = P.C, P.X
REPO = HERE.parents[5]
CTS_CAD = REPO / "stations/coat-station/units/spin-coater/02-design/cad"
WEE = REPO / "stations/arm-station/units/wafer-end-effector/02-design/calcs"
sys.path.insert(0, str(WEE))
import wee_params as WP  # noqa: E402

OUT = HERE
EXPORT = HERE / "export"
DENS = {"6061": 2.70, "PP": 0.905, "HDPE": 0.95, "316": 8.0, "5052": 2.68, "PTFE": 2.2, "PEEK": 1.32}
BX0, BY0 = P.STATION_XY            # bench position of Fw


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def tube(od, idd, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(od / 2).circle(idd / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def polar(r, ang):
    return r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))


def rotz(wp, ang):
    return wp.rotate((0, 0, 0), (0, 0, 1), ang)


def cts(pid, rot):
    """Import a merged CTS-SPN part STEP, turn it about the spindle axis and raise it by DZ."""
    shp = cq.importers.importStep(str(CTS_CAD / f"CTS-SPN-{pid}.step"))
    return rotz(shp, rot).translate((0, 0, P.DZ))


parts = {}


def add(name, wp, mat=None):
    parts[name] = (wp, mat)


DR, LR = P.DRIVE_ROT, P.LID_ROT
MX, MY = polar(P.MOTOR_R, P.MOTOR_ANG)
CX, CY = polar(P.CYL_R, P.CYL_ANG)
F0 = P.TRAY_FLOOR + P.BASE_T          # base plate top (the unit stands on the W21 base plate in the tray)

# ================================================================= reused CTS drive (unchanged parts, turned + raised)
add("R-M02 drive plate (CTS-SPN, reused)", cts("M02", DR), "6061")
add("R-M03 bearing housing (CTS-SPN, reused)", cts("M03", DR), "6061")
add("R-M04 vacuum seal block (CTS-SPN, reused)", cts("M04", DR), "6061")
add("R-M09 tach index disc (CTS-SPN, reused)", cts("M09", DR), "6061")
add("R-J01 spindle shaft (CTS-SPN, reused)", cts("J01", DR), "316")
add("R-S02 belt guard (CTS-SPN, reused)", cts("S02", DR), "5052")
dz = P.DZ
add("C01 BLDC motor 42BLR83-24-01 (COTS, simplified)",
    cyl(C.MOTOR["d"], C.DRIVE_PLATE_Z[1] + dz, C.DRIVE_PLATE_Z[1] + C.MOTOR["L"] + dz, MX, MY)
    .union(cyl(8, 22 + dz, C.DRIVE_PLATE_Z[0] + dz, MX, MY)))
r_sp = C.Z_SPINDLE * C.GT2_PITCH / math.pi / 2
r_mo = C.Z_MOTOR * C.GT2_PITCH / math.pi / 2
add("C07 GT2 pulley 20T spindle (COTS, simplified)", cyl(2 * r_sp + 3, 24 + dz, 34 + dz).cut(cyl(10, 0, 200)))
add("C08 GT2 pulley 40T motor (COTS, simplified)", cyl(2 * r_mo + 3, 24 + dz, 34 + dz, MX, MY).cut(cyl(8, 0, 200, MX, MY)))
for i, zb in enumerate(C.BRG_Z):
    add(f"C05 bearing 61800-2Z {i + 1} (COTS, simplified)", tube(C.BRG["D"], C.BRG["d"], zb + dz, zb + dz + C.BRG["B"]))
for tag, (z0, z1) in (("upper", C.SLEEVE_UPPER), ("lower", C.SLEEVE_LOWER)):   # CTS bearing retention (PR #71)
    add(f"C25 spacer sleeve {tag} Ø12/10 x {z1 - z0:.0f} (as CTS-C21, COTS, simplified)", tube(C.SLEEVE_OD, C.SHAFT_D, z0 + dz, z1 + dz))
h0 = C.HOUSING_Z[0] + dz
for i, a in enumerate(C.HOUSING_SCREW_ANG):      # 4 x M3 x 10 housing flange -> W02 (tapped), turned with the drive
    x, y = polar(C.HOUSING_SCREW_PCD / 2, a + DR)
    add(f"C26 housing screw M3x10 {i + 1} (as CTS-C11, COTS, simplified)",
        cyl(5.5, h0 + 5, h0 + 8, x, y).union(cyl(3.0, h0, h0 + 5, x, y)).union(cyl(C.M3_TAP, h0 - 5, h0, x, y)))
add("C14 slotted optical sensor (COTS, simplified)", rotz(box(-6, 6, -31, -18, 14 + dz, 28 + dz), DR))

# ================================================================= W05 chuck (PP-H, CTS M05 outline)
zs = P.Z_S
ch = cyl(C.CHUCK_D, zs - C.CHUCK_T, zs).union(tube(C.CHUCK_SKIRT_OD, C.CHUCK_SKIRT_ID, zs - 24.0, zs - C.CHUCK_T))
ch = ch.cut(cyl(3, zs - C.CHUCK_T - 1, zs + 1))
for r in (12.0, C.VAC_R_OUT):
    ch = ch.cut(tube(2 * r + 1.0, 2 * r - 1.0, zs - 1.0, zs + 0.1))
for a in (0, 90):
    ch = ch.cut(rotz(cq.Workplane("XY").box(2 * C.VAC_R_OUT, 1.0, 1.1).translate((0, 0, zs - 0.45)), a))
ch = ch.cut(cyl(C.SHAFT_FLANGE_D + 0.4, zs - C.CHUCK_T - 1, zs - C.CHUCK_T))
add("W05 vacuum chuck", ch, "PP")

# ================================================================= W06 bowl (PP-H)
f0, f1 = P.BOWL_FLOOR_Z
bowl = tube(P.BOWL_OD, P.BOWL_ID, f0, P.BOWL_RIM_Z)
bowl = bowl.union(tube(P.BOWL_ID + 0.1, C.COLLAR_OD, f0, f1)).union(tube(C.COLLAR_OD, C.COLLAR_ID, f0, P.COLLAR_TOP))
# exhaust hood: -X wall sector raised to HOOD_TOP_Z (outside the paddle footprint)
hood = tube(P.BOWL_OD, P.BOWL_ID, P.BOWL_RIM_Z - 1, P.HOOD_TOP_Z)
wedge = cq.Workplane("XY").polyline([(0, 0), polar(120, 180 - P.HOOD_HALF_ANG), polar(120, 180),
                                    polar(120, 180 + P.HOOD_HALF_ANG)]).close().extrude(200)
bowl = bowl.union(hood.intersect(wedge))
# Ø50 exhaust stub on the -X side, axis at z EXH_PORT_Z, to the plenum face (bench x 110) + 4 mm into the socket
x_pl = P.PLENUM_FACE_X - BX0                     # -85
stub = cq.Workplane("YZ").workplane(offset=x_pl - 4).center(0, P.EXH_PORT_Z).circle(P.EXH_PORT_D / 2).circle(
    P.EXH_PORT_D / 2 - 3).extrude(-x_pl + 4 - P.BOWL_ID / 2)          # ends flush with the bowl inner wall (r 73)
bowl = bowl.union(stub).cut(cq.Workplane("YZ").workplane(offset=-P.BOWL_OD / 2 - 2).center(0, P.EXH_PORT_Z)
                            .circle(P.EXH_PORT_D / 2 - 3).extrude(8))
# W21 base plate (HDPE 6.35) in the tray: tray inner outline - 1 mm, cut-out round the WET-EXH pedestal
t_ = P.TRAY
bx0, bx1 = t_["x0"] + P.TRAY_WALL + 1 - BX0, t_["x1"] - P.TRAY_WALL - 1 - BX0
by0, by1 = t_["y0"] + P.TRAY_WALL + 1 - BY0, t_["y1"] - P.TRAY_WALL - 1 - BY0
pe = P.PEDESTAL
base = box(bx0, bx1, by0, by1, P.TRAY_FLOOR, P.TRAY_FLOOR + P.BASE_T).cut(
    box(pe[0] - 2, pe[1] + 2, by0 - 1, pe[3] + 2, 0, 50))
add("W21 base plate (HDPE)", base, "HDPE")
ty_in = t_["y1"] - P.TRAY_WALL - BY0          # tray back wall inner face (local y)
for i, cxr in enumerate((-30.0, 30.0)):
    # C-clamp over the back tray rim (the only side with room: 4.8 mm to the sub-enclosure back wall): bracket on the
    # base plate, lip over the rim, 2 mm outer leg; a PP thumb screw through the bracket pushes on the wall inner face
    br = box(cxr - 8, cxr + 8, ty_in - 3, ty_in, P.TRAY_FLOOR + P.BASE_T, t_["h"] + 4)
    lip = box(cxr - 8, cxr + 8, ty_in - 3, ty_in + P.TRAY_WALL + 2, t_["h"], t_["h"] + 4)
    leg = box(cxr - 8, cxr + 8, ty_in + P.TRAY_WALL, ty_in + P.TRAY_WALL + 2, t_["h"] - 15, t_["h"])
    add(f"W22 rim clamp {i + 1} (PP C-clamp over the back tray rim, thumb screw inside)", br.union(lip).union(leg), "PP")
# drain boss under the floor low point; 3 leg bosses
dx, dy = P.DRAIN_XY
bowl = bowl.union(tube(18, P.DRAIN_D, f0 - 8, f0, dx, dy)).cut(cyl(P.DRAIN_D, f0 - 9, f1 + 1, dx, dy))
LEGS = [polar(P.LEG_R, a) for a in P.LEG_ANGS]
for (x, y) in LEGS:
    bowl = bowl.union(cyl(14, f0 - 4, f0, x, y))
# Q7 option B: split into the W06 wall ring (with an inner lip under the floor disc) and the W06F floor disc
BS = P.BOWL_SPLIT
r_cut = BS["disc_d"] / 2
disc = bowl.intersect(cyl(BS["disc_d"], 0, 300))
ring = bowl.cut(cyl(BS["disc_d"] + 0.1, 0, 300))
lip = tube(2 * BS["lip_r"][1] + 0.2, 2 * BS["lip_r"][0], BS["lip_z"][0], BS["lip_z"][1])
lip = lip.cut(cyl(26, 0, 300, dx, dy))                                  # notch round the drain boss
add("W06 bowl wall ring (PP-H, from pipe)", ring.union(lip), "PP")
collar = tube(C.COLLAR_OD, C.COLLAR_ID, f1 - 4, P.COLLAR_TOP)          # PP-H pipe piece, seated 4 mm in the floor disc
disc = disc.cut(cyl(C.COLLAR_OD + 0.2, f1 - 4, 300))
add("W06F bowl floor disc (PP-H plate, radial FFKM O-ring)", disc, "PP")
add("W06C bowl collar (PP-H pipe Ø50, FFKM O-ring at the base)", collar, "PP")
add("W06b stub orifice ring (PP)", cq.Workplane("YZ").workplane(offset=-P.BOWL_OD / 2 - 3).center(0, P.EXH_PORT_Z)
    .circle(P.EXH_PORT_D / 2 - 3.2).circle(P.STUB_ORIFICE_D / 2).extrude(-3), "PP")

# ================================================================= drive pod (HDPE), round turret, trimmed drive plate
# footprint: hull of a circle R_CENTRE round the spindle and R_MOTOR round the motor (stadium), walls POD_WALL;
# the round turret rises over the motor to TURRET_TOP. The CTS drive plate is trimmed to the pod inside (W02).
pod_lo, pod_hi = P.POD_Z
pw = P.POD_WALL


def stadium(r1, r2, z0, z1, n=64):
    pts = []
    for (cx0, cy0, r) in ((0.0, 0.0, r1), (MX, MY, r2)):
        pts += [(cx0 + r * math.cos(2 * math.pi * k / n), cy0 + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    pts = sorted(set((round(a, 4), round(b, 4)) for a, b in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0:
            up.pop()
        up.append(q)
    return cq.Workplane("XY").workplane(offset=z0).polyline(lo[:-1] + up[:-1]).close().extrude(z1 - z0)


R1, R2 = P.POD_R_CENTRE, P.POD_R_MOTOR
outer = stadium(R1, R2, pod_lo, pod_hi).union(cyl(2 * R2, pod_lo, P.TURRET_TOP, MX, MY))
inner = stadium(R1 - pw, R2 - pw, pod_lo + pw, pod_hi - pw).union(cyl(2 * (R2 - pw), pod_lo + pw, P.TURRET_TOP - pw, MX, MY))
pod = outer.cut(inner).cut(cyl(C.HOUSING_OD + 2, pod_hi - pw - 1, pod_hi + 1))   # housing passes the cover (O-ring)
add("W20 drive pod (HDPE)", pod, "HDPE")
POD_VOL_L = inner.val().Volume() / 1e6
add("C20 housing O-ring cover seal (COTS, simplified)", tube(C.HOUSING_OD + 6, C.HOUSING_OD, pod_hi, pod_hi + 2))
w02 = parts.pop("R-M02 drive plate (CTS-SPN, reused)")[0].intersect(stadium(R1 - pw - 0.5, R2 - pw - 0.5, 0, 200))
parts = {"W02 drive plate (CTS-SPN M02 outline trimmed to the pod)": (w02, "6061"), **parts}
# bowl standoffs on the tray floor (outside the pod)
for i, (x, y) in enumerate(LEGS):
    add(f"C12 bowl standoff {i + 1} (COTS, simplified)", cyl(10, F0, f0 - 4, x, y))
# conduit: pod -> back-right tray corner -> over the tray rim -> through the arm-side wall at CONDUIT_EXIT
ex_x, ex_y, ex_z = P.CONDUIT_EXIT
cx_w, cy_w = ex_x - BX0, ex_y - BY0               # (90, 105)
cd = P.CONDUIT_ID + 4
cond = cq.Workplane("XY")
pts = [(30.0, 18.0, 40.0), (42.0, 60.0, 40.0), (40.0, 92.0, 72.0), (cx_w + 2, cy_w, ex_z)]
seg = None
for a, b in zip(pts[:-1], pts[1:]):
    v = cq.Vector(*b) - cq.Vector(*a)
    s = cq.Solid.makeCylinder(cd / 2, v.Length, cq.Vector(*a), v)
    seg = s if seg is None else seg.fuse(s)
add("C21 purge and harness conduit PP Ø26 (COTS, simplified)", cq.Workplane("XY").add(seg))
sx0, sx1, sy0, sy1, sz0, sz1 = P.STATION_BOX
add("C22 station connector box, cell side (COTS, simplified)", box(sx0 - BX0, sx1 - BX0, sy0 - BY0, sy1 - BY0, sz0, sz1))

# ================================================================= lid group (CTS outline, new nozzles + valve block)
lu = P.LID_UNDERSIDE_Z


def lid_parts(lift=0.0):
    lid = cyl(C.LID_TOP_D, lu, lu + C.LID_TOP_T).union(
        tube(P.SKIRT_OD, P.SKIRT_OD - 2 * P.SKIRT_WALL, P.SKIRT_BOT_Z, lu))
    noz = None
    for k, (x, y) in P.NOZZLES.items():
        boss = cyl(8 if k not in ("DI", "KNIFE") else 10, P.NOZZLE_TIP_Z, lu, x, y)
        lid = lid.union(boss)
        n = cyl(1.6 if k != "KNIFE" else 2.4, P.NOZZLE_TIP_Z - 0.5, lu + C.LID_TOP_T, x, y)
        noz = n if noz is None else noz.union(n)
    lid = lid.cut(noz)
    vb = P.VALVE_BLOCK
    blk = box(-vb[0] / 2 + 8, vb[0] / 2 + 8, -vb[1] / 2, vb[1] / 2, lu + C.LID_TOP_T, lu + C.LID_TOP_T + vb[2])
    vals = None
    vz0 = lu + C.LID_TOP_T + vb[2]
    for i, (vx, vy) in enumerate(((-18, -18), (-18, 18), (16, -18), (16, 18), (44, 0))):
        v = box(vx - 14, vx + 14, vy - 14, vy + 14, vz0, vz0 + P.VALVE_ENV[2])
        vals = v if vals is None else vals.union(v)
    arm_shape = cts("M08", 0.0).cut(lid).cut(cyl(5.5, 0, 300, *C.CYL_XY))                     # CTS lid arm (+DZ), trimmed where it sits on the lid
    out = [("W07 lid", lid, "PP"), ("W08 lid valve manifold block", blk, "PP"),
           ("C30 air-operated PTFE diaphragm valves x5 (COTS, simplified)", vals, None),
           ("C31 nozzles PFA/PTFE (COTS, simplified)", noz, None),
           ("R-M08 lid arm (CTS-SPN, reused)", arm_shape, "6061")]
    return [(n, rotz(w, LR).translate((0, 0, lift)), m) for n, w, m in out]


for n, w, m in lid_parts(0.0):
    add(n, w, m)

# lid cylinder (CTS C02, unchanged) on a PP riser in the tray, pneumatic lock pin, coded lid switch
riser_top = C.BASE["pad"] + C.BASE["t"] + dz - (P.LID_STROKE - C.LID_STROKE)   # 22: CTS foot + DZ - longer body
cyl_body = rotz(box(C.CYL_XY[0] - 15, C.CYL_XY[0] + 15, C.CYL_XY[1] - 21, C.CYL_XY[1] + 21, riser_top, 112 + dz), LR)
rods = rotz(cyl(C.CYL_ROD, 112 + dz, lu, C.CYL_XY[0], C.CYL_XY[1] - 10)
            .union(cyl(C.CYL_ROD, 112 + dz, lu, C.CYL_XY[0], C.CYL_XY[1] + 10)), LR)
add("C02 guided cylinder 2xØ10 x 65 (CTS-SPN C02 family, COTS, simplified)", cyl_body)
add("C02b cylinder rods (COTS, simplified)", rods)
add("W09 cylinder riser (PP)", rotz(box(C.CYL_XY[0] - 15, C.CYL_XY[0] + 15, C.CYL_XY[1] - 21, C.CYL_XY[1] + 21,
                                        F0, riser_top), LR), "PP")
cx0, cy0 = C.CYL_XY     # lock pin on the cylinder top between the rods, pin up into a Ø5.5 hole in the lid arm plate
add("C03W pneumatic lock pin Ø10, spring-extended, air-retract (COTS, simplified)",
    rotz(cyl(10, 112 + dz, 132 + dz, cx0, cy0).union(cyl(5, 132 + dz, lu + 5, cx0, cy0)), LR))
add("C04 coded lid switch IP67 on the cylinder outboard face (CTS-SPN C04, COTS, simplified)",
    rotz(box(cx0 - 25, cx0 - 15, cy0 - 8, cy0 + 8, lu - 14, lu - 4).union(
        box(cx0 - 17, cx0 - 15, cy0 - 8, cy0 + 8, 100 + dz, lu - 14)), LR))     # outboard face, clear of the tines

# ================================================================= drain manifold, valves, conductivity sump, level sensor
mw, md, mh = P.DRAIN_MANIFOLD
m_z1 = f0 - 8 - 2                       # under the drain boss (PTFE bellows coupling in between)
dm = box(dx - mw / 2, dx + mw / 2, dy - md / 2 + 5, dy + md / 2 - 5, m_z1 - mh, m_z1)
add("W10 drain manifold block (PP)", dm, "PP")
add("C32 PTFE convoluted coupling drain -> manifold (COTS, simplified)", cyl(12, m_z1, f0 - 8, dx, dy))
DRAIN_VALVES = {s: (dx - mw / 2 + 9 + i * (mw - 18) / 3, dy) for i, s in enumerate(P.STREAMS)}


def drain_valves(open_stream=None, z_top=m_z1 - mh):
    """4 NC air-operated valves on the manifold's +y face, horizontal, outlets toward the back at z ~52."""
    out = []
    for s_, (vx, vy) in DRAIN_VALVES.items():
        lift = 4.0 if s_ == open_stream else 0.0
        y0 = dy + md / 2 - 5
        body = box(vx - 7, vx + 7, y0, y0 + 24, m_z1 - mh, m_z1 - mh + 16)
        stem = cyl(4, m_z1 - mh + 16, m_z1 - mh + 22 + lift, vx, y0 + 12)
        out.append((f"C33 drain valve {s_} air-operated PTFE (COTS, simplified)", body.union(stem)))
    return out


for n, w in drain_valves():
    add(n, w)
SX, SY = P.SUMP_XY
add("W11 conductivity sump + cell (PP, 316 electrodes)", cyl(30, F0 + 2, F0 + 34, SX, SY), "PP")
add("C34 bowl high-level sensor IP67 (COTS, simplified)", cyl(10, f0 - 22, f0, -45.0, 30.0))
OUT_Y = dy + md / 2 - 5 + 24 + 4          # valve outlets (back)
Z_OUT = m_z1 - mh + 8                     # outlet axis height
PED_TOP = (P.PEDESTAL[0] + P.PEDESTAL[1]) / 2, (P.PEDESTAL[2] + P.PEDESTAL[3]) / 2, P.PEDESTAL[5] + 3
ROUTE = [(66.0, OUT_Y + 4), (66.0, -58.0), (5.0, -80.0)]            # round the pod's +x side, between bridge and cylinder


def polyline_tube(pts, r):
    sol = None
    for a_, b_ in zip(pts[:-1], pts[1:]):
        va, vb = cq.Vector(*a_), cq.Vector(*b_)
        c = cq.Solid.makeCylinder(r, (vb - va).Length, va, vb - va)
        sol = c if sol is None else sol.fuse(c)
    return sol


lines = None
for i, (s_, (vx, vy)) in enumerate(DRAIN_VALVES.items()):
    r = P.DRAIN_LINE_ID / 2 + 1.0
    if s_ == "AQ":
        pts = [(vx, OUT_Y, Z_OUT), (vx, OUT_Y + 2, Z_OUT - 2), (-72.0, OUT_Y + 2, Z_OUT - 4), (-72.0, SY + 15, F0 + 36),
               (SX, SY, F0 + 34)]
    else:
        off = (i - 1) * 7.0
        n_ = len(ROUTE)
        zs_ = [Z_OUT - (Z_OUT - PED_TOP[2]) * (k + 1) / (n_ + 1) for k in range(n_)]
        pts = [(vx, OUT_Y, Z_OUT)] + [(x + off, y_, z_) for (x, y_), z_ in zip(ROUTE, zs_)] + \
              [(PED_TOP[0] + off * 0.5, PED_TOP[1], PED_TOP[2])]
    l = polyline_tube(pts, r)
    lines = l if lines is None else lines.fuse(l)
add("C35 PFA drain lines 1/4 in, one per stream, falling to the pedestal (COTS, simplified)", cq.Workplane("XY").add(lines))

# ================================================================= reference bodies (not in the export)
WAFER = cyl(100, zs, zs + 0.525).cut(box(-60, 60, -60, -47.29, zs - 1, zs + 1))


def paddle_fp():
    """ARM-WEE paddle outline (wee_params) as a 3 mm plate, Fp frame, pad tops at z 0."""
    tx0, tx1 = WP.TINE_X
    pts = [(-tx1, WP.TINE_TIP_Y), (-tx0, WP.TINE_TIP_Y), (-tx0, WP.ROOT_Y), (tx0, WP.ROOT_Y), (tx0, WP.TINE_TIP_Y),
           (tx1, WP.TINE_TIP_Y)] + list(WP.TAIL)
    pts = [(-tx1, WP.TINE_TIP_Y), (-tx0, WP.TINE_TIP_Y), (-tx0, WP.ROOT_Y), (tx0, WP.ROOT_Y), (tx0, WP.TINE_TIP_Y),
           (tx1, WP.TINE_TIP_Y), (53.0, -132.0), (19.0, -132.0), (19.0, -92.0), (-53.0, -62.0)]
    return cq.Workplane("XY").polyline(pts).close().extrude(WP.PADDLE_T).translate((0, 0, WP.PADDLE_BOT))


def fork_at(p, with_wafer):
    """Paddle (+ wafer) with the Fp origin at p = (x, y, z) in Fw, +Y of Fp along HEADING."""
    w = paddle_fp()
    if with_wafer:
        w = w.union(cyl(100, 0, 0.525).cut(box(-60, 60, 47.29, 60, -1, 1)))      # flat toward +Y in Fp
    return rotz(w, P.HEADING - 90.0).translate(p)


def handoff_path(t):
    """ICD-03 3.4 place sequence, t in [0, 1]: approach in through the opening (40 %), descent to Z_s - 3 (25 %),
    retreat 60 mm (25 %), lift A (10 %). Returns (Fp origin in Fw, wafer on the paddle?)."""
    u = (math.cos(math.radians(P.HEADING)), math.sin(math.radians(P.HEADING)))
    A = P.A_APPROACH
    entry = 143.0                                   # mm of straight entry (wafer front edge at the wall outer face)
    if t < 0.40:
        s = (0.40 - t) / 0.40 * entry
        return (-u[0] * s, -u[1] * s, zs + A), True
    if t < 0.65:
        f = (t - 0.40) / 0.25
        z = zs + A - f * (A + C.RELEASE_DEPTH)
        return (0.0, 0.0, z), z > zs
    if t < 0.90:
        s = (t - 0.65) / 0.25 * P.RETREAT_L
        return (-u[0] * s, -u[1] * s, zs - C.RELEASE_DEPTH), False
    f = (t - 0.90) / 0.10
    return (-u[0] * P.RETREAT_L, -u[1] * P.RETREAT_L, zs - C.RELEASE_DEPTH + f * A), False


def exh_context():
    """WET-EXH arm-side wall (with its opening) and floor tray, in Fw, from exh_params (reference only)."""
    xw0, xw1 = P.WALL_IN_X - BX0, X.X_ARM_OUT - BX0
    wall = box(xw0, xw1, X.Y_FRONT_OUT - BY0, X.Y_BACK_OUT - BY0, 0, X.H_SUB).cut(
        box(xw0 - 1, xw1 + 1, X.OPEN_Y[0] - BY0, X.OPEN_Y[1] - BY0, X.OPEN_Z[0], X.OPEN_Z[1]))
    t = P.TRAY
    tray = box(t["x0"] - BX0, t["x1"] - BX0, t["y0"] - BY0, t["y1"] - BY0, 0, t["h"]).cut(
        box(t["x0"] - BX0 + 3, t["x1"] - BX0 - 3, t["y0"] - BY0 + 3, t["y1"] - BY0 - 3, 3, t["h"] + 1))
    pl = X.PLENUM
    plen = box(pl["x0"] - BX0, pl["x1"] - BX0, pl["y0"] - BY0, pl["y1"] - BY0, pl["z0"], pl["z1"])
    ped = box(*P.PEDESTAL)
    return [("WET-EXH arm-side wall (reference)", wall), ("WET-EXH floor tray (reference)", tray),
            ("WET-EXH bulkhead pedestal Q3 (reference)", ped),
            ("WET-EXH plenum (reference)", plen)]


def unit_shapes(lid_lift=0.0, skip=()):
    out = []
    for n, (w, m) in parts.items():
        if any(n.startswith(s) for s in skip):
            continue
        if n.split()[0] in ("W07", "W08", "C30", "C31", "R-M08", "C02b") and lid_lift:
            w = w.translate((0, 0, lid_lift))
        out.append((n, w))
    return out


def build_scene(t=0.0):
    """Hand-off GIF frame: unit with the lid raised, WET-EXH wall/tray/plenum, paddle (+ wafer) at path(t)."""
    p, ww = handoff_path(t)
    sc = unit_shapes(lid_lift=P.LID_STROKE) + exh_context()
    sc.append(("ARM-WEE paddle (reference)", fork_at(p, False)))
    if ww:
        sc.append(("ref wafer on the paddle", rotz(cyl(100, p[2], p[2] + 0.525).cut(
            box(-60, 60, 47.29, 60, p[2] - 1, p[2] + 1)), P.HEADING - 90).translate((p[0], p[1], 0))))
    else:
        sc.append(("ref wafer on the chuck", WAFER))
    return [(n, w.val() if hasattr(w, "val") else w) for n, w in sc]


def build_drain(s=0.0):
    """Drain-valve GIF frame: s in [0, 4): the open stream is STREAMS[int(s)]; bowl, manifold, valves, lines."""
    st = P.STREAMS[min(int(s), 3)]
    sc = [(n, w) for n, (w, m) in parts.items() if n.split()[0] in ("W06", "W06F", "W10", "C32", "C35", "W11", "C34", "W05", "W21")]
    sc += drain_valves(open_stream=st)
    vx, vy = DRAIN_VALVES[st]
    y0 = dy + md / 2 - 5
    sc.append((f"ref liquid in the {st} valve and line", box(vx - 8, vx + 8, y0 - 1, y0 + 30, m_z1 - mh - 1, m_z1 - mh + 17)))
    return [(n, w.val() if hasattr(w, "val") else w) for n, w in sc]


# ================================================================= outputs
if __name__ == "__main__":
    EXPORT.mkdir(exist_ok=True)
    report = {"parts": {}, "assembly": {}}
    asm = cq.Assembly(name="WET-BNC")
    for name, (wp, mat) in parts.items():
        v = wp.val() if hasattr(wp, "val") else wp
        bb = v.BoundingBox()
        vol = v.Volume()
        m = vol / 1000 * DENS[mat] if mat else None
        report["parts"][name] = dict(material=mat, bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                                     xmin=round(bb.xmin, 2), xmax=round(bb.xmax, 2), ymin=round(bb.ymin, 2),
                                     ymax=round(bb.ymax, 2), zmin=round(bb.zmin, 2), zmax=round(bb.zmax, 2),
                                     volume_mm3=round(vol, 1), mass_g=None if m is None else round(m, 1))
        asm.add(cq.Workplane("XY").add(v), name=name)
        if mat and name.startswith("W"):
            cq.exporters.export(cq.Workplane("XY").add(v), str(OUT / f"WET-BNC-{name.split()[0]}.step"))
    asm.export(str(EXPORT / "WET-BNC.step"))
    asm_open = cq.Assembly(name="WET-BNC-lid-open")
    for n, w in unit_shapes(lid_lift=P.LID_STROKE):
        asm_open.add(cq.Workplane("XY").add(w.val() if hasattr(w, "val") else w), name=n)
    asm_open.add(WAFER, name="ref wafer on the chuck")
    asm_open.export(str(OUT / "WET-BNC_lid-open.step"))

    # ---------------------------------------------------------- checks (bench frame) and interference
    allb = cq.Workplane("XY")
    for n, (w, m) in parts.items():
        allb = allb.add(w.val() if hasattr(w, "val") else w)
    bb = cq.Compound.makeCompound([s.val() if hasattr(s, "val") else s for s, _ in parts.values()]).BoundingBox()
    in_sub = [n for n, (w, m) in parts.items() if not n.startswith(("C22", "C21"))]
    bsub = cq.Compound.makeCompound([parts[n][0].val() if hasattr(parts[n][0], "val") else parts[n][0]
                                     for n in in_sub]).BoundingBox()
    lid_top_open = max((w.val() if hasattr(w, "val") else w).BoundingBox().zmax for n, w in unit_shapes(P.LID_STROKE))
    pairs = []
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sa, sb = parts[a][0], parts[b][0]
            sa = sa.val() if hasattr(sa, "val") else sa
            sb = sb.val() if hasattr(sb, "val") else sb
            ba, bb2 = sa.BoundingBox(), sb.BoundingBox()
            if (ba.xmax < bb2.xmin or bb2.xmax < ba.xmin or ba.ymax < bb2.ymin or bb2.ymax < ba.ymin
                    or ba.zmax < bb2.zmin or bb2.zmax < ba.zmin):
                continue
            try:
                v = sa.intersect(sb).Volume()
            except Exception:
                v = 0.0
            if v > 1.0:
                pairs.append((a, b, round(v, 1)))
    JOINS = (("R-", "R-"), ("R-", "C14"), ("W20", "C21"), ("C33", "C35"), ("W11", "C35"))   # inherited CTS fits / joints
    joined = [q for q in pairs if any(q[0].startswith(a) and q[1].startswith(b) for a, b in JOINS)]
    pairs = [q for q in pairs if q not in joined]
    report["assembly"] = dict(joints_and_inherited_cts_fits=joined, 
        bench_min=[round(bb.xmin + BX0, 2), round(bb.ymin + BY0, 2), round(bb.zmin + P.DECK_TOP_Z, 2)],
        bench_max=[round(bb.xmax + BX0, 2), round(bb.ymax + BY0, 2), round(bb.zmax + P.DECK_TOP_Z, 2)],
        sub_bench_x=[round(bsub.xmin + BX0, 2), round(bsub.xmax + BX0, 2)],
        sub_bench_y=[round(bsub.ymin + BY0, 2), round(bsub.ymax + BY0, 2)],
        top_closed_z=round(bb.zmax, 2), top_lid_open_z=round(lid_top_open, 2), pod_inner_volume_l=round(POD_VOL_L, 3),
        interferences=pairs)
    (OUT / "cad_report.json").write_text(json.dumps(report, indent=1))
    print(f"{'part':66s} {'mat':6s} {'bbox x/y/z (mm)':>22s} {'z range':>14s} {'mass g':>8s}")
    for n, r in report["parts"].items():
        print(f"{n:66s} {str(r['material'] or 'COTS'):6s} {'/'.join(f'{v:.1f}' for v in r['bbox']):>22s} "
              f"{r['zmin']:6.1f}-{r['zmax']:6.1f} {'' if r['mass_g'] is None else round(r['mass_g'], 1)}")
    a = report["assembly"]
    print(f"\nassembly bench min {a['bench_min']} max {a['bench_max']}; parts inside the sub-enclosure x {a['sub_bench_x']}"
          f" y {a['sub_bench_y']}; top closed {a['top_closed_z']} / lid raised {a['top_lid_open_z']} above the deck")
    print(f"drive pod inner volume {a['pod_inner_volume_l']} L")
    print("interferences (> 1 mm3):", pairs if pairs else "none")
    print(f"intended overlaps (tube ends in their ports, CTS-SPN fits inherited from its STEPs): {len(joined)}")
    print("wrote export/WET-BNC.step (lid closed, ADR-0018 local frame), WET-BNC_lid-open.step, W-part STEPs, cad_report.json")
