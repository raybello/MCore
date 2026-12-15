#!/usr/bin/env python3
"""ARM-WEE hand-off check: every wafer hand-off and the rack pick of the fork, with the DESIGNED fork (neck, paddle,
pads, fittings) and the wafer as collision bodies, on the ARM-INT model (ARM-INT review finding P7; Project Manager
rule from the CTS-SPN review Q1 and ICD-03 3.4 path rule: >= 20 mm to other stations along the WHOLE path, 2-4 mm
steps, continuous IK).

Model (imported, not copied):
  * ARM-INT: B601-DM URDF + collision points, 200 mm riser, study.py rules (joint margin >= 10 deg, arm links >= 10 mm
    from the station served, everything >= 20 mm from other stations, >= 30 mm from the walls, sigma_min >= 0.10);
  * scene = FRM-ENC's (enc_arm_check.py, PR #56): CUR-HOT, CTS-SPN, WET-EXH (wall x 285 + shutter mechanism), moved
    rack slots, the real enclosure walls/roof and every enclosure body (rails, FFU, CUR hood, sensors, detectors);
  * changer: ARM-ATC's designed master with the 5 deg wedge (atc_arm_check.py make_tools, PR #58).
What this unit adds: ARM-INT and ARM-ATC modelled the fork as its neck only (a line of r 8 mm points from T to the
paddle root). Here the tool is the designed fork from wee_params.py: paddle outline (tines, root bar, tail), the neck
(flange, rack tabs, strut, base pad), the U1 fittings, and on the loaded segments the 100 mm wafer. Points on a 4 mm
grid with r 4 mm cover every body (the paddle is drawn 2.75 mm thicker than it is: conservative).

Sections
  H  every wafer hand-off with its designed path: approach/descent with the wafer, release, retreat and lift empty
     (CUR-HOT, CTS-SPN, WET-EXH, WIO seat-sized retreats, PRS chuck); ARM-INT fork model vs the designed fork
  W  WET spin-etch: retreat sized to this paddle (ARM-INT's 130 mm straight retreat fails, MCORE-150) and the paddle
     through the WET-EXH shutter opening
  P  PRS: the fork and wafer to the PRS dock bar and columns along the PRS path (tool-to-own-station, ICD-03 3.2)
  K  rack slot 5: couple and lift the hanging fork; the hanging fork's envelope in the rack (yaw scan)

    python3 wee_arm_check.py > wee_arm_check_output.txt      # numpy; ~15 min; run from this folder
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Poly

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
ARM = REPO / "stations/arm-station/units/arm-integration/02-design/calcs"
ATC = REPO / "stations/arm-station/units/tool-changer/02-design/calcs"
ENC = REPO / "platform/frame-enclosure/units/enclosure/02-design/calcs"
for p in (ARM, ATC, ENC, HERE):
    sys.path.insert(0, str(p))
import wee_params as P  # noqa: E402

# FRM-ENC scene and path helpers (definitions only)
src = (ENC / "enc_arm_check.py").read_text().split("def run(with_enc):")[0]
ge = {"__file__": str(ENC / "enc_arm_check.py"), "__name__": "enc_arm_check_head"}
exec(compile(src, "enc_arm_check_head", "exec"), ge)
S, study, MOUNT, CP, X = ge["S"], ge["study"], ge["MOUNT"], ge["CP"], ge["X"]
# ARM-ATC designed master (definitions only)
srca = (ATC / "atc_arm_check.py").read_text().split("# ================================================================= L")[0]
ga = {"__file__": str(ATC / "atc_arm_check.py"), "__name__": "atc_arm_check_head"}
exec(compile(srca, "atc_arm_check_head", "exec"), ga)
import arm_model as AM  # noqa: E402

MM = 1e-3
D2R = AM.D2R
RAD = 0.004
GRID = 4.0


# ---------------------------------------------------------------- fork bodies (Fp, mm) -> flange frame (m)
def paddle_outline():
    xi, xo = P.TINE_X
    tc = P.TINE_TIP_Y - (xo - xi) / 2
    pts = [(xo, tc), (xo, P.TAIL[1][1]), P.TAIL[2], P.TAIL[3], P.TAIL[4], (-xo, tc), (-xi, tc), (-xi, P.ROOT_Y),
           (xi, P.ROOT_Y), (xi, tc)]
    return Poly(pts), tc


def grid_in(poly, x0, x1, y0, y1, z, extra=()):
    out = []
    for x in np.arange(x0, x1 + 1e-6, GRID):
        for y in np.arange(y0, y1 + 1e-6, GRID):
            if poly.contains_point((x, y)) or any(math.hypot(x - cx, y - cy) <= r for cx, cy, r in extra):
                out.append((x, y, z))
    return out


def fork_points_fp(with_wafer):
    poly, tc = paddle_outline()
    xi, xo = P.TINE_X
    zmid = (P.PADDLE_TOP + P.PADDLE_BOT) / 2
    tips = [(s * (xi + xo) / 2, tc, (xo - xi) / 2) for s in (-1, 1)]
    pts = grid_in(poly, -55, 55, -134, 30, zmid, tips)
    for s in (-1, 1):                                    # edges of the outline (the grid can miss thin strips)
        for y in np.arange(P.TAIL[1][1], tc, GRID):
            pts += [(s * xo, y, zmid), (s * xi, y, zmid) if y > P.ROOT_Y else (s * xo, y, zmid)]
        pts.append((s * (xi + xo) / 2, P.TINE_TIP_Y, zmid))
    # base pad, strut, fittings: sample their Fp boxes / lines
    bx, by = P.BASE_FP
    sx, sy, h = P.BASE_SIZE
    for x in np.arange(bx - sx / 2, bx + sx / 2 + 1e-6, GRID):
        for y in np.arange(by - sy / 2, by + sy / 2 + 1e-6, GRID):
            for z in np.arange(P.PADDLE_TOP, P.PADDLE_TOP + h + 1e-6, GRID):
                pts.append((x, y, z))
    fx, fy = bx + P.BASE_FIT[0], by + P.BASE_FIT[1]
    for z in np.arange(P.base_top_z(), P.base_top_z() + P.FIT_L + 1e-6, 3.0):
        pts.append((fx, fy, z))
    # neck in Fm: flange disc + tabs, strut between the root quad and the land quad, U1 fitting
    fm = []
    for r in np.arange(0, P.FLANGE_R + 1e-6, GRID):
        for a in np.linspace(0, 2 * math.pi, max(1, int(2 * math.pi * r / GRID)) + 1)[:-1]:
            for z in (P.FLANGE_Z[0] - 1.0, P.COLLAR_Z[1]):
                fm.append((r * math.cos(a), r * math.sin(a), z))
    for a in P.VEE_ANG:
        for r in np.arange(P.FLANGE_R, P.COLLAR_R + 1e-6, GRID):
            fm.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), (P.COLLAR_Z[0] + P.COLLAR_Z[1]) / 2))
    x0, x1, y0, y1 = P.STRUT_ROOT
    root = [np.array((x, y, P.COLLAR_Z[1])) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    lx0, lx1, ly0, ly1 = P.STRUT_LAND
    land = [P.fp_to_fm((bx + x, by + y, P.base_top_z())) for (x, y) in ((lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1))]
    for t in np.linspace(0, 1, 12):
        q = [r + (l - r) * t for r, l in zip(root, land)]
        for u in np.linspace(0, 1, 5):
            for v in np.linspace(0, 1, 5):
                fm.append(tuple((1 - u) * ((1 - v) * q[0] + v * q[1]) + u * ((1 - v) * q[3] + v * q[2])))
    ux, uy = P.U1_FM
    for z in np.arange(P.COLLAR_Z[1], P.COLLAR_Z[1] - P.FIT_L - 1e-6, -3.0):
        fm.append((ux, uy, z))
    pts += [tuple(P.fm_to_fp(p)) for p in fm]
    if with_wafer:
        wp = Poly([(50 * math.cos(a), 50 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 73)])
        for p in grid_in(wp, -50, 50, -50, P.FLAT_DIST, P.WAFER_T / 2):
            pts.append(p)
        for a in np.linspace(0, 2 * math.pi, 49)[:-1]:
            y = 50 * math.sin(a)
            if y <= P.FLAT_DIST:
                pts.append((50 * math.cos(a), y, P.WAFER_T / 2))
    return np.array(pts, float)


RF, F_FP = P.flange_in_fp()


def fp_to_flange(pts):
    return ((pts - F_FP) @ RF) * MM            # RF columns = flange axes in Fp -> coordinates in the flange frame


TCP = AM.make_fork().t_tcp
MASTER = ga["make_tools"](P.L_ATC)["T"].pts
T_TILT = ga["make_tools"](P.L_ATC)["T"].t_tcp


def tool(name, with_wafer, tcp=TCP):
    return AM.Tool(name, tcp, np.vstack([MASTER, fp_to_flange(fork_points_fp(with_wafer))]), RAD)


FORK_W = tool("fork+wafer", True)
FORK_E = tool("fork", False)
OWN_ALLOC = AM.make_fork()                     # ARM-INT allocation (neck only), with ARM-ATC's master
ALLOC = AM.Tool("alloc fork", TCP, np.vstack([MASTER, OWN_ALLOC.pts]), 0.008)
# consistency: the TCP of the fork model lies where wee_params puts the wafer centre (same transform)
_tcp_fp = RF @ (TCP / MM) + F_FP
assert np.linalg.norm(_tcp_fp) < 1e-6, _tcp_fp
_T_fp = RF @ (T_TILT / MM) + F_FP
assert np.linalg.norm(_T_fp - P.T_PM) < 1e-6, (_T_fp, P.T_PM)


# ---------------------------------------------------------------- path walking with a tool per segment
TRACES = {}


def walk(q0, R, segs, station, step=0.003, tag=None, extra=None):
    """segs: (name, tool, a, b, seed). Returns (worst score, evaluation, where, extra minimum) or None."""
    q, worst, qprev, trace, s_acc, xmin = q0, (9.0, None, ""), q0, [], 0.0, (9e9, "")
    for nm, tl, a, b, seed in segs:
        q = q0 if seed == "q0" else qprev
        n = int(np.linalg.norm(b - a) / step) + 2
        for s in np.linspace(0, 1, n):
            qn = study.follow(q, a + (b - a) * s, R, MOUNT, tl)
            if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                return None
            q = qn
            e = study.evaluate(q, MOUNT, tl, station)
            sc = study.score(e)
            where = f"{nm} {s * np.linalg.norm(b - a) * 1e3:.0f} mm"
            trace.append((nm, round(s_acc + s * np.linalg.norm(b - a) * 1e3, 1), round(e["oth"] * 1e3, 1),
                          round(e["own"] * 1e3, 1), round(e["jm"] / D2R, 1), round(e["wall"] * 1e3, 1), str(e["worst"])))
            if sc < worst[0]:
                worst = (sc, e, where)
            if extra is not None:
                v = extra(q, tl)
                if v[0] < xmin[0]:
                    xmin = (v[0], f"{where} ({v[1]})")
        s_acc += np.linalg.norm(b - a) * 1e3
        qprev = q
    if tag:
        TRACES[tag] = trace
    return worst + (xmin,)


def best(p, R, segs, station, tag=None, extra=None, seed_tool=None):
    out, bq = None, None
    for q0 in study.solve_pose(p, R, MOUNT, seed_tool or segs[0][1], study.MAP, k=8)[:4]:
        w = walk(q0, R, segs, station, extra=extra)
        if w is not None and (out is None or w[0] > out[0]):
            out, bq = w, q0
    if out is not None and tag:
        walk(bq, R, segs, station, tag=tag, extra=extra)
    return out


def fork_segs(p, d, A, L, th=0.0, slot=False, tw=FORK_W, te=FORK_E):
    """ICD-03 3.4 place sequence: (horizontal entry for slots) descent with the wafer to Z_s, release to Z_s - 3,
    retreat L at Z_s - 3 along -heading (turned th), lift A. A pick is the same path backwards."""
    u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
    ub = np.array([math.cos((d + th) * D2R), math.sin((d + th) * D2R), 0])
    rel = p - [0, 0, P.RELEASE_DEPTH * MM]
    if slot:   # walked from the seat outward (the path is reversible; the IK seed is the seat pose)
        first = ("entry (wafer)", tw, p + [0, 0, .0015], p + [0, 0, .0015] - L * u, "q0")
    else:
        first = ("approach (wafer)", tw, p, p + [0, 0, A], "q0")
    return [first, ("release", te, p, rel, "q0"), ("retreat", te, rel, rel - L * ub, "prev"),
            ("lift", te, rel - L * ub, rel - L * ub + [0, 0, A if not slot else .05], "prev")]


def fmt(e):
    return (f"jm {e['jm'] / D2R:5.1f}, own {e['own'] * 1e3:6.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), "
            f"wall {e['wall'] * 1e3:6.1f}, smin {e['smin']:.3f}")


def line_of(r):
    if r is None:
        return "no continuous IK path"
    sc, e, where = r[0], r[1], r[2]
    return f"{sc:6.2f} {'pass' if sc >= 0 else 'FAIL':4s}  {where}: {fmt(e)}"


# ---------------------------------------------------------------- designed hand-off paths
ox, oy = CP.STATION_XY
WET_P = np.array([X.HANDOFF[0] * MM, X.HANDOFF[1] * MM, X.HANDOFF[2] * MM])
PRS_P = np.array([S.PRS_AX[0], S.PRS_AX[1], S.SEAT_PRS])
CASE = {
    "CUR hotplate (design path, lid open)": ("CUR", np.array((ox * MM, oy * MM, CP.Z_S * MM)), CP.HEADING,
                                             CP.A_APPROACH * MM, CP.RETREAT_L * MM, 0.0, False, True),
    "CTS coater (design path)": ("CTS", np.array((.535, .728, .125)), 68.0, .020, .060, 4.0, False, False),
    "WET spin-etch, ARM-INT 130 mm retreat": ("WET", WET_P, X.PADDLE_HEADING_DEG, X.APPROACH_DZ * MM, .130, 0.0, False,
                                              False),
    "WIO cassette slot 1 (retreat 110)": ("WIO", np.array((.105, .080, .160)), -109.5, 0.0, .110, 0.0, True, False),
    "WIO cassette slot 9 (retreat 110)": ("WIO", np.array((.105, .080, .200)), -109.5, 0.0, .110, 0.0, True, False),
    "WIO prealigner (retreat 90)": ("WIO", np.array((.240, .080, .160)), -81.9, .030, .090, 0.0, False, False),
    "WIO cassette slot 1, seat y 100 (retreat 110)": ("WIO", np.array((.105, .100, .160)), -109.5, 0.0, .110, 0.0, True,
                                                      False),
    "WIO prealigner, seat y 100 (retreat 90)": ("WIO", np.array((.240, .100, .160)), -81.9, .030, .090, 0.0, False, False),
    "WIO prealigner, seat y 100 (retreat 70)": ("WIO", np.array((.240, .100, .160)), -81.9, .030, .070, 0.0, False, False),
    "PRS chuck (A 15, retreat 130 along -Y)": ("PRS", PRS_P, 90.0, .015, .130, 0.0, False, False),
}


def run_case(nm, tw, te, tag=None, override=None, extra=None):
    st, p, d, A, L, th, slot, lid = CASE[nm] if override is None else override
    ge["use"](lid, True)
    R = AM.R_flange_fork(d)
    return best(p, R, fork_segs(p, d, A, L, th, slot, tw, te), st, tag=tag, extra=extra, seed_tool=tw)


# ================================================================= H
print("ARM-WEE hand-off check: designed fork + wafer on the ARM-INT model, FRM-ENC scene (PRs #50-#58 on main)")
print(f"  fork model: {len(FORK_W.pts)} points with the wafer, {len(FORK_E.pts)} without (grid {GRID:.0f} mm, r {RAD * 1e3:.0f} mm);"
      f" ARM-INT/ARM-ATC fork model: {len(ALLOC.pts)} points (neck line only)")
print("\nH  every wafer hand-off, designed path (descent with the wafer, release, retreat and lift empty), 3 mm steps")
print(f"  {'path':42s} {'alloc':>6s} {'design':>7s}  worst point (designed fork)")
SUMMARY = {}
for nm in CASE:
    ra = run_case(nm, ALLOC, ALLOC)
    rd = run_case(nm, FORK_W, FORK_E, tag=nm)
    SUMMARY[nm] = None if rd is None else dict(score=round(rd[0], 3), other_mm=round(rd[1]["oth"] * 1e3, 1),
                                                jm_deg=round(rd[1]["jm"] / D2R, 1), where=rd[2], worst=str(rd[1]["worst"]))
    print(f"  {nm:42s} {('-' if ra is None else f'{ra[0]:6.2f}'):>6s} {('-' if rd is None else f'{rd[0]:7.2f}'):>7s}  "
          f"{'no continuous IK path' if rd is None else rd[2] + ': ' + fmt(rd[1])}")

# ================================================================= W
print("\nW  WET spin-etch (195, 690, z 150): retreat sized to this paddle (tines leave the wafer after "
      f"{P.TINE_TIP_Y + math.sqrt(50 ** 2 - P.TINE_X[0] ** 2) + P.DR03:.1f} mm, wee_calcs L) and heading scan")
WALL_X0 = X.X_ARM_OUT - X.T_WALL


def opening_margin(q, tl):
    """min margin [mm] of fork/wafer points that lie in the arm-side wall slab to the 150 x 100 opening edges."""
    f = AM.flange(q, MOUNT)
    w = (f[:3, :3] @ tl.pts.T).T + f[:3, 3]
    m = (w[:, 0] > WALL_X0 * MM - RAD) & (w[:, 0] < X.X_ARM_OUT * MM + RAD)
    if not np.any(m):
        return (99.0, "nothing in the wall")
    ww = w[m] * 1e3
    d = np.minimum.reduce([ww[:, 1] - X.OPEN_Y[0], X.OPEN_Y[1] - ww[:, 1], ww[:, 2] - X.OPEN_Z[0], X.OPEN_Z[1] - ww[:, 2]])
    return (float(np.min(d)) - RAD * 1e3, "fork/wafer to the shutter opening edge")


WET_BEST = None
for L in (60.0, 70.0, 80.0, 100.0, 130.0):
    for hd in (157.0, 160.0, 163.0, 166.0):
        ge["use"](False, True)
        R = AM.R_flange_fork(hd)
        r = best(WET_P, R, fork_segs(WET_P, hd, X.APPROACH_DZ * MM, L * MM, 0.0, False), "WET", extra=opening_margin,
                 seed_tool=FORK_W)
        if r is not None and r[0] >= 0 and r[3][0] >= 3.0 and (WET_BEST is None or r[0] > WET_BEST[0][0]):
            WET_BEST = (r, L, hd)
        print(f"  retreat {L:5.0f} mm, heading {hd:5.1f}: {line_of(r)}"
              + ("" if r is None else f"; opening margin {r[3][0]:5.1f} mm"))
if WET_BEST:
    (r, L, hd) = WET_BEST
    ge["use"](False, True)
    best(WET_P, AM.R_flange_fork(hd), fork_segs(WET_P, hd, X.APPROACH_DZ * MM, L * MM, 0.0, False), "WET",
         tag=f"WET spin-etch, retreat {L:.0f} mm, heading {hd:.0f}", extra=opening_margin, seed_tool=FORK_W)
    SUMMARY["WET spin-etch (proposed)"] = dict(score=round(r[0], 3), other_mm=round(r[1]["oth"] * 1e3, 1),
                                               jm_deg=round(r[1]["jm"] / D2R, 1), where=r[2], retreat_mm=L, heading=hd,
                                               opening_margin_mm=round(r[3][0], 1))
    print(f"  -> proposed WET path: heading {hd:.0f} deg, retreat {L:.0f} mm at Z_s - 3, lift 40: score {r[0]:.2f}, "
          f"other {r[1]['oth'] * 1e3:.1f} mm, joint margin {r[1]['jm'] / D2R:.1f} deg, opening margin {r[3][0]:.1f} mm")
else:
    print("  -> no retreat/heading in the scan passes every rule")

# ================================================================= V
print("\nV  WIO seats (WIO-CAS / WIO-PAL not designed; ARM-INT allocation y 80 puts the wafer edge on the front wall at "
      f"y {S.WALLS[2] * 1e3:.0f}): seat position, heading and retreat scan with the designed fork and the wafer")
WIO_BEST = {}
for nm, xs, ys, hds, Ls, slot, z, A in (
        ("WIO prealigner", (240.0,), (110.0, 120.0), (-90.0, -82.0, -75.0), (70.0, 90.0), False, .160, .030),
        ("WIO cassette slot 1", (105.0, 130.0), (110.0, 120.0), (-110.0, -100.0, -90.0), (90.0, 110.0), True, .160, 0.0),
        ("WIO cassette slot 1, seats raised", (105.0, 130.0, 150.0), (110.0, 120.0), (-120.0, -110.0), (90.0, 110.0), True,
         .180, 0.0),
        ("WIO cassette slot 9, seats raised", (130.0, 150.0), (110.0, 120.0), (-120.0, -110.0), (90.0, 110.0), True,
         .220, 0.0)):
    for x in xs:
        for y in ys:
            for hd in hds:
                for L in Ls:
                    pz = np.array((x * MM, y * MM, z))
                    ge["use"](False, True)
                    r = best(pz, AM.R_flange_fork(hd), fork_segs(pz, hd, A, L * MM, 0.0, slot), "WIO", seed_tool=FORK_W)
                    if r is not None and (nm not in WIO_BEST or r[0] > WIO_BEST[nm][0][0]):
                        WIO_BEST[nm] = (r, x, y, hd, L)
                    print(f"  {nm:20s} ({x:.0f}, {y:.0f}) hd {hd:6.1f} retreat {L:4.0f}: {line_of(r)}")
for nm, (r, x, y, hd, L) in WIO_BEST.items():
    SUMMARY[f"{nm} (proposed)"] = dict(xy=(x, y), heading=hd, retreat_mm=L, score=round(r[0], 3),
                                       other_mm=round(r[1]["oth"] * 1e3, 1), wall_mm=round(r[1]["wall"] * 1e3, 1),
                                       jm_deg=round(r[1]["jm"] / D2R, 1), where=r[2])
    print(f"  -> best {nm}: ({x:.0f}, {y:.0f}), heading {hd:.0f}, retreat {L:.0f}: {line_of(r)}")

# ================================================================= P
print("\nP  PRS chuck: fork + wafer to the PRS bodies along the PRS path (tool-to-own-station; ICD-03 3.2 / PRS-DCK R09:"
      " >= 2 mm under the dock bar)")
DOCK = [AM.Box("PRS dock pad", (S.PRS_AX[0] - .040, S.PRS_AX[1] - .100, S.Z_GRANITE + S.H_W + .0227),
               (S.PRS_AX[0] + .040, S.PRS_AX[1] - .025, S.Z_GRANITE + S.H_W + .0367)),
        AM.Box("PRS dock arms (underside 22.7)", (S.PRS_AX[0] - .106, S.PRS_AX[1] - .085, S.Z_GRANITE + S.H_W + .0227),
               (S.PRS_AX[0] + .106, S.PRS_AX[1] - .051, S.Z_GRANITE + S.H_W + .0367)),
        *[AM.Box(f"PRS dock end block {s}", (S.PRS_AX[0] + (.106 if s == 'R' else -.130), S.PRS_AX[1] - .085,
                                              S.Z_GRANITE + S.H_W + .012),
                 (S.PRS_AX[0] + (.130 if s == 'R' else -.106), S.PRS_AX[1] - .0508, S.Z_GRANITE + S.H_W + .0367))
          for s in ("L", "R")]]
PRS_OWN = DOCK + [b for b in S.prs_boxes() if "column" in b.name or "objective" in b.name or "bridge" in b.name]


def prs_own(q, tl):
    f = AM.flange(q, MOUNT)
    w = (f[:3, :3] @ tl.pts.T).T + f[:3, 3]
    d = [(AM.box_dist(w, np.full(len(w), 0.0), b) * 1e3 - P.PADDLE_T / 2, b.name) for b in PRS_OWN]
    return min(d)


r = run_case("PRS chuck (A 15, retreat 130 along -Y)", FORK_W, FORK_E, extra=prs_own)
print(f"  path score {r[0]:.2f}; nearest PRS body to the fork / wafer surfaces: {r[3][0]:.1f} mm at {r[3][1]}")
print("  (point-to-box distance minus the half-thickness of the paddle; the r 4 mm point margin is not used here)")
SUMMARY["PRS own clearance"] = dict(mm=round(r[3][0], 1), where=r[3][1])

# ================================================================= K
print("\nK  rack slot 5 (275, 225), tool plate at deck z 200: approach 60 mm (empty master) -> couple -> lift 60 mm with "
      "the hanging fork; yaw = master yaw about the vertical")
SLOT5 = np.array((.275, .225, .200))
T_ONLY = ga["make_tools"](P.L_ATC)["T"]
FORK_R = tool("fork (rack)", False, tcp=T_TILT)


def neighbour_boxes():
    out = []
    for nm, (x, y) in (("slot 1", (195, 305)), ("slot 2", (275, 305)), ("slot 3", (355, 305)), ("slot 4", (355, 225)),
                       ("slot 6", (325, 395))):
        out.append(AM.Box(f"RCK {nm} tool 80x80", ((x - 40) * MM, (y - 40) * MM, .110), ((x + 40) * MM, (y + 40) * MM, .204)))
    return out


NB = neighbour_boxes()


def hang(yaw):
    """Hanging fork (cradled, no arm) in the deck frame at slot 5 for master yaw `yaw`: min distance to the neighbour
    tool envelopes, the deck, the RCK zone and the other stations; lowest point."""
    Rf = ga["R_T"](yaw)
    flange_o = SLOT5 - Rf @ T_TILT
    fork_only = (Rf @ fp_to_flange(fork_points_fp(False)).T).T + flange_o
    dn = min(AM.box_dist(fork_only, np.full(len(fork_only), RAD), b) for b in NB) * 1e3
    others = [b for b in S.boxes() if b.station not in ("RCK",)]
    do = min(AM.box_dist(fork_only, np.full(len(fork_only), RAD), b) for b in others) * 1e3
    zmin = (fork_only[:, 2].min() - RAD) * 1e3
    xy = fork_only[:, :2] * 1e3
    inzone = np.all((xy[:, 0] >= 155) & (xy[:, 0] <= 395) & (xy[:, 1] >= 185) & (xy[:, 1] <= 435)
                    & ~((xy[:, 0] < 260) & (xy[:, 1] > 338)))
    return dn, do, zmin, inzone, (xy.min(0).round(0), xy.max(0).round(0))


print(f"  {'yaw':>5s} {'path':>6s} {'':5s} {'to nbr tools':>12s} {'to stations':>11s} {'lowest z':>8s} {'in RCK zone':>11s}  hanging xy extent")
RACK = {}
for yaw in range(-180, 180, 30):
    ge["use"](False, True)
    R = ga["R_T"](yaw)
    up = SLOT5 + [0, 0, .060]
    segs = [("approach (empty master)", T_ONLY, up, SLOT5, "q0"), ("lift with the fork", FORK_R, SLOT5, up, "prev")]
    rr = best(up, R, segs, "RCK", seed_tool=T_ONLY)
    dn, do, zmin, inz, ext = hang(yaw)
    RACK[yaw] = (rr, dn, do, zmin, inz)
    print(f"  {yaw:5d} {('-' if rr is None else f'{rr[0]:6.2f}'):>6s} {('' if rr is None else ('pass' if rr[0] >= 0 else 'FAIL')):5s}"
          f" {dn:12.1f} {do:11.1f} {zmin:8.1f} {str(bool(inz)):>11s}  x {ext[0][0]:.0f}..{ext[1][0]:.0f}, y {ext[0][1]:.0f}..{ext[1][1]:.0f}")
ok = [(y, v) for y, v in RACK.items() if v[0] is not None and v[0][0] >= 0 and v[3] > 5 and v[2] >= 20]
if ok:
    yaw, v = max(ok, key=lambda kv: min(kv[1][1], kv[1][2]))
    ge["use"](False, True)
    up = SLOT5 + [0, 0, .060]
    best(up, ga["R_T"](yaw), [("approach (empty master)", T_ONLY, up, SLOT5, "q0"),
                              ("lift with the fork", FORK_R, SLOT5, up, "prev")], "RCK", tag="RCK slot 5", seed_tool=T_ONLY)
    SUMMARY["RCK slot 5"] = dict(yaw=yaw, score=round(v[0][0], 3), other_mm=round(v[0][1]["oth"] * 1e3, 1),
                                 jm_deg=round(v[0][1]["jm"] / D2R, 1), nbr_tools_mm=round(v[1], 1),
                                 stations_mm=round(v[2], 1), lowest_z=round(v[3], 1), in_zone=bool(v[4]))
    print(f"  -> yaw {yaw}: path {v[0][0]:.2f} ({fmt(v[0][1])}); hanging fork {v[1]:.1f} mm from the neighbour tool "
          f"envelopes, {v[2]:.1f} mm from other stations, lowest point z {v[3]:.1f} above the deck")
else:
    print("  -> no yaw keeps the path and the hanging fork clear")

print("\nK2 hanging fork in each rack slot (static, cradled): best yaw by the smaller of (to the other 5 tool envelopes,"
      " to other stations); the fork is not an 80 x 80 tool below its plate")
SLOTS = {1: (195, 305), 2: (275, 305), 3: (355, 305), 4: (355, 225), 5: (275, 225), 6: (325, 395)}
for k, xy in SLOTS.items():
    NB = [AM.Box(f"RCK slot {j} tool 80x80", ((x - 40) * MM, (y - 40) * MM, .110), ((x + 40) * MM, (y + 40) * MM, .204))
          for j, (x, y) in SLOTS.items() if j != k]
    SLOT5 = np.array((xy[0] * MM, xy[1] * MM, .200))
    res = []
    for yaw in range(-180, 180, 15):
        dn, do, zmin, inz, ext = hang(yaw)
        res.append((min(dn, do), yaw, dn, do, inz, ext))
    m, yaw, dn, do, inz, ext = max(res)
    print(f"  slot {k} {str(xy):11s} best yaw {yaw:5d}: {dn:6.1f} mm to the other tools, {do:6.1f} mm to other stations, "
          f"in RCK zone {bool(inz)}, hanging xy x {ext[0][0]:.0f}..{ext[1][0]:.0f}, y {ext[0][1]:.0f}..{ext[1][1]:.0f}")
    SUMMARY[f"RCK hang slot {k}"] = dict(yaw=yaw, nbr_mm=round(dn, 1), stations_mm=round(do, 1), in_zone=bool(inz))

(HERE / "wee_arm_check_traces.json").write_text(json.dumps({"traces": TRACES, "summary": SUMMARY}, default=str))
print("\nReading: score >= 0 meets every ARM-INT rule ('other' = arm links + master + fork (+ wafer) to the nearest other "
      "station / enclosure body, rule >= 20 mm; 'own' = arm links to the station served, rule >= 10 mm). 'alloc' = the "
      "same path with ARM-INT's neck-only fork model. Traces for img/render_wee.py in wee_arm_check_traces.json.")
