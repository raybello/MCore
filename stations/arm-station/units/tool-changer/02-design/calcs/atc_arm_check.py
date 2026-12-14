#!/usr/bin/env python3
"""ARM-ATC hand-off check with the ARM-INT pose study (ARM-INT review finding P7: each unit re-runs the study with its
own bodies at its design gate; Project Manager rule from the CTS-SPN review Q1: >= 20 mm to other stations along the
WHOLE path, 2 mm steps, continuous IK).

The ARM-INT model is used unchanged (B601-DM URDF + collision points, 200 mm riser, acceptance rules of study.py:
joint margin >= 10 deg, arm links >= 10 mm from the station served, >= 20 mm from other stations, >= 30 mm from the
walls, sigma_min >= 0.10). Scene = the latest merged one: CUR-HOT design with the RCK corner released and rack slots
4/5 moved (cur_arm_check.py, PR #53; its functions are imported, not copied), CTS-SPN design (PR #51), WET-EXH arm-side
wall at x <= 285 (PR #50), PRS-MFR rev. B + PRS-DCK (ARM-INT scene).

What this unit changes in the model: the changer itself. ARM-INT modelled it as a Ø60 x 35 cylinder (arm_model.ATC,
ATC_R). Here the master is the designed one (atc_params.py): Ø60 x 35 below the flange face PLUS the two M5 push-in
fittings and the cable gland that stand up to 10 mm above the flange face beside the flange (r <= 28.5), and, on
the lift with a tool, the carried tool envelope (docking tool: ICD-02 80 x 80 body around C, 60 mm from the plate
centre, 90 mm deep; fork: ARM-INT's fork model).

  L  changer length: the PRS dock and the rack slots with L = 35 / 38 / 42 mm (why 35 is the ceiling)
  R  rack: couple and decouple at the 6 cradles: approach 60 mm -> T (empty master), lift 60 mm with the tool
  D  PRS dock: approach 20 mm -> T, couple, 3 deg rock about the ball 2-3 line, lift 60 mm with the tool; master
     against the PRS bodies and the Ø64 corridor (ICD-02 2.10)
  E  every other ARM-INT target with the designed master on the fork / nozzle / T tools (end points + ARM-INT's own
     approach / release / retreat path, 4 mm steps)

    python3 atc_arm_check.py > atc_arm_check_output.txt      # numpy; ~8 min
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
ARM = REPO / "stations/arm-station/units/arm-integration/02-design/calcs"
CUR = REPO / "stations/cure-station/units/cure-hotplate/02-design/calcs"
sys.path.insert(0, str(ARM))
sys.path.insert(0, str(CUR))
sys.path.insert(0, str(HERE))
import atc_params as A  # noqa: E402

src = (CUR / "cur_arm_check.py").read_text().split('print("CUR-HOT hand-off check')[0]   # functions only
g = {"__file__": str(CUR / "cur_arm_check.py"), "__name__": "cur_arm_check_head"}
sys.argv = [sys.argv[0], str(ARM)]
exec(compile(src, "cur_arm_check_head", "exec"), g)
study, S, CP, MOUNT = g["study"], g["S"], g["P"], g["MOUNT"]
import arm_model as AM  # noqa: E402

MM = 1e-3
g["WET_X"] = 0.285                         # WET-EXH design (PR #50): arm-side wall at x <= 285
g["use_scene"](CP.Z_S, False)              # CUR lid closed

SLOTS = {"RCK slot 1": ((195, 305), "scribe"), "RCK slot 2": ((275, 305), "probe"), "RCK slot 3": ((355, 305), "dispense"),
         "RCK slot 4": ((355, 225), "nozzle"), "RCK slot 5": ((275, 225), "fork"), "RCK slot 6": ((325, 395), "spare")}
Z_PLATE = 0.200                            # ICD-01 1.3 / ARM-RCK-R04: tool-plate tops at deck z 200 (= interface T)


def fm_to_flange(x, y, z, L):
    """Fm (origin at T, +Z toward the flange) -> flange frame (origin at the flange face, +z toward the tool)."""
    return np.array([x, -y, L - z]) * MM


def master_pts(L):
    """Designed master as points in the flange frame: Ø60 x L cylinder + fittings/gland above the flange face."""
    pts = [fm_to_flange(A.R_MAX * math.cos(a), A.R_MAX * math.sin(a), z, L)
           for z in np.linspace(-6.0, L, 6) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    for (r, a, h) in ((24.5, 135.0, 10.0), (24.5, 165.0, 10.0), (24.0, 215.0, 8.0)):
        for z in np.linspace(L, L + h, 3):
            pts.append(fm_to_flange(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z, L))
    return np.array(pts)


def carried_tool_pts(L, kind):
    """Docking tool hanging from the plate: plate Ø56 at T, bracket toward C (pin-1 side, +Y_m), 80 x 80 body at C
    from T - 5 to T - 90 (ICD-02 2.3 plan envelope; depth = plate top H_w + 49.5 down to the wafer + 1 mm)."""
    pts = []
    for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
        pts.append(fm_to_flange(28 * math.cos(a), 28 * math.sin(a), -2.0, L))
    for s in np.linspace(0, 1, 5):
        pts.append(fm_to_flange(0, 60 * s, -6.0, L))
    for z in (-5.0, -30.0, -60.0, -90.0):
        for x in (-40, 0, 40):
            for y in (20, 60, 100):
                pts.append(fm_to_flange(x, y, z, L))
    return np.array(pts)


def wedge_frame(deg):
    """Master axis a (flange frame) tilted deg from the flange normal (wedge in ATC-M01, atc_params.WEDGE_DEG) and the
    tool frame Rft (columns = tool x, y, z in flange coordinates; tool z = a points from the flange to the tool)."""
    t = math.radians(deg)
    a = np.array([math.sin(t), 0.0, math.cos(t)])
    x0 = np.cross([0, 1.0, 0], a)
    x0 /= np.linalg.norm(x0)
    return a, np.column_stack([x0, np.cross(a, x0), a])


def make_tools(L, wedge=A.WEDGE_DEG):
    """Tools in the flange frame. The master, the nozzle and a carried docking tool follow the wedge-tilted master
    axis; the fork keeps ARM-INT's flange-relative paddle allocation (ARM-WEE builds its body to the 5 deg plate)."""
    m = master_pts(L)
    fork = AM.make_fork()
    a, Rft = wedge_frame(wedge)

    def tilt(pts, tcp_len):
        return (Rft @ (pts - np.array([0, 0, L * MM])).T).T + (L * MM) * a, tcp_len * MM * a
    mt, t0 = tilt(m, L)
    noz, tn = tilt(np.vstack([m, AM._cyl_pts(0.02, L * MM, (L + 90) * MM)]), L + 100)
    tt, _ = tilt(np.vstack([m, carried_tool_pts(L, "dock")]), L)
    return {
        "T": AM.Tool("T", t0, mt, 0.004),
        "nozzle": AM.Tool("nozzle", tn, noz, 0.004),
        "fork": AM.Tool("fork", fork.t_tcp, np.vstack([m, fork.pts]), 0.008),
        "T+tool": AM.Tool("T+tool", t0, tt, 0.006),
        "T+fork": AM.Tool("T+fork", np.array([0, 0, L * MM]), np.vstack([m, fork.pts]), 0.008),
    }


RFT = wedge_frame(A.WEDGE_DEG)[1]


def R_T(yaw, rft=None):
    """Flange orientation that puts the master axis vertical (tool plate level) at tool yaw `yaw`."""
    return AM.R_down(yaw) @ (RFT if rft is None else rft).T


ORIENT_ALLOC = study.orientations


def orient_design(t):
    if t["kind"] == "fork":
        return ORIENT_ALLOC(t)
    return [(y, R_T(y)) for y in range(-180, 180, 30)]


study.orientations = orient_design


def fmt(e):
    return (f"jm {e['jm'] / AM.D2R:5.1f}, own {e['own'] * 1e3:6.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), "
            f"wall {e['wall'] * 1e3:6.1f}, smin {e['smin']:.3f}")


TRACES = {}


def walk(q0, segs, station, tag=None, step=0.002):
    """segs: list of (name, tool, poses) with poses = list of (p, R). Continuous IK (no joint jump > 15 deg/step).
    Returns (min score, evaluation at the worst point, where) or None if the IK breaks."""
    q, worst, trace, s_acc = q0, (9.0, None, ""), [], 0.0
    for nm, tool, poses in segs:
        for i, (p, R) in enumerate(poses):
            qn = study.follow(q, p, R, MOUNT, tool)
            if qn is None or np.max(np.abs(qn - q)) > 15 * AM.D2R:
                return None
            q = qn
            e = study.evaluate(q, MOUNT, tool, station)
            sc = study.score(e)
            trace.append((nm, round(s_acc + i * step * 1e3, 1), round(e["oth"] * 1e3, 1), round(e["own"] * 1e3, 1),
                          round(e["jm"] / AM.D2R, 1), round(e["wall"] * 1e3, 1), str(e["worst"])))
            if sc < worst[0]:
                worst = (sc, e, f"{nm} {i * step * 1e3:.0f} mm")
        s_acc += len(poses) * step * 1e3
    if tag:
        TRACES[tag] = trace
    return worst


def line(p0, p1, R, step=0.002):
    n = max(2, int(np.linalg.norm(p1 - p0) / step) + 2)
    return [(p0 + (p1 - p0) * s, R) for s in np.linspace(0, 1, n)]


def rot_about(axis_pt, axis_dir, ang):
    k = axis_dir / np.linalg.norm(axis_dir)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    Rr = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
    return Rr


LIFT_DOCK = 30.0      # mm: ICD-02 2.3 checks the last 30 mm of the docking descent as vertical (dock clearance
                      # rule); the decouple/couple path at the dock is vertical over that height


def tool_change_path(p, R, A_mm, tools, carried, station, rock=None, tag=None, lift_mm=None):
    """Approach (empty master) from A above down to T, then lift A with the tool (rock first at the dock)."""
    up = p + np.array([0, 0, A_mm * MM])
    segs = [("approach", tools["T"], line(up, p, R))]
    lift_start, Rl = p, R
    if rock is not None:
        piv, ax = rock
        poses = []
        for a in np.linspace(0, 3 * AM.D2R, 8):
            Rr = rot_about(piv, ax, a)
            poses.append((piv + Rr @ (p - piv), Rr @ R))
        segs.append(("rock 3 deg", tools[carried], poses))
        p1, R1 = poses[-1]
        p2 = p1 + np.array([0, 0, .005])
        segs.append(("lift tilted", tools[carried], line(p1, p2, R1)))
        unrock = []
        for k, a in enumerate(np.linspace(3 * AM.D2R, 0, 6)):
            Ra = rot_about(piv, ax, a)
            unrock.append((p2 + np.array([0, 0, .001 * k]) + (Ra @ (p - piv) + piv - p1) * 0, Ra @ R))
        segs.append(("level", tools[carried], unrock))
        lift_start, Rl = unrock[-1]
    L_up = (lift_mm if lift_mm else A_mm) * MM - (lift_start[2] - p[2])
    segs.append(("lift", tools[carried], line(lift_start, lift_start + np.array([0, 0, L_up]), Rl)))
    best = None
    for q0 in study.solve_pose(up, R, MOUNT, tools["T"], study.MAP, k=8)[:4]:
        w = walk(q0, segs, station)
        if w is not None and (best is None or w[0] > best[0]):
            best, bq = w, q0
    if best is not None and tag:
        walk(bq, segs, station, tag=tag)
    return best


# ================================================================= L
print("ARM-ATC hand-off check with the ARM-INT pose study (designed master, CUR-HOT/CTS-SPN/WET-EXH scene on main)")
print("\nL  changer length (flange face -> interface T): best end-point score at the dock and rack slots")
for L in (35.0, 38.0, 42.0):
    tl = make_tools(L)
    study.TL.update({"T": tl["T"]})
    res = []
    for nm, p in (("PRS dock", (S.PRS_AX[0], S.PRS_AX[1] - .120, S.Z_GRANITE + S.H_W + .0495)),
                  ("RCK slot 6", (.325, .395, Z_PLATE)), ("RCK slot 5", (.275, .225, Z_PLATE))):
        t = dict(name=nm, station="PRS" if "dock" in nm else "RCK", kind="T", p=p, A=.020 if "dock" in nm else .060,
                 dir=0, slot=False)
        b = study.best_pose(t, MOUNT)
        res.append(f"{nm} {'-' if b is None else f'{b[0]:5.2f}'}")
    print(f"  L = {L:4.1f} mm: " + "; ".join(res) + ("   <- design" if L == A.L_ATC else ""))

TOOLS = make_tools(A.L_ATC)
study.TL.update({"T": TOOLS["T"], "nozzle": TOOLS["nozzle"], "fork": TOOLS["fork"]})

# ================================================================= R
print("\nR  rack cradles: approach 60 mm -> couple at T (z 200) -> lift 60 mm with the tool, every 2 mm")
print(f"  {'slot':11s} {'(x, y)':12s} {'tool':9s} {'yaw':>5s} {'score':>6s} {'':5s} worst point")
summary = {}
for nm, (xy, tool) in SLOTS.items():
    p = np.array((xy[0] * MM, xy[1] * MM, Z_PLATE))
    t = dict(name=nm, station="RCK", kind="T", p=tuple(p), A=.060, dir=0, slot=False)
    best = None
    for yaw in range(-180, 180, 30):
        R = R_T(yaw)
        w = tool_change_path(p, R, 60.0, TOOLS, "T+fork" if tool == "fork" else "T+tool", "RCK")
        if w is not None and (best is None or w[0] > best[0][0]):
            best = (w, yaw)
    if best is None:
        print(f"  {nm:11s} {str(xy):12s} {tool:9s}  no continuous path -> FAIL")
        summary[nm] = None
        continue
    (sc, e, where), yaw = best
    tool_change_path(p, R_T(yaw), 60.0, TOOLS, "T+fork" if tool == "fork" else "T+tool", "RCK", tag=nm)
    summary[nm] = (sc, e["oth"] * 1e3, e["jm"] / AM.D2R)
    print(f"  {nm:11s} {str(xy):12s} {tool:9s} {yaw:5d} {sc:6.2f} {'pass' if sc >= 0 else 'FAIL':5s} {where}: {fmt(e)}")

# ================================================================= D
print("\nD  PRS dock: approach 20 mm -> couple at T (plate top H_w + 49.5, Fz (0, -120)) -> rock 3 deg about the ball 2-3 "
      f"line -> lift 5 mm tilted -> level -> lift to {LIFT_DOCK:.0f} mm (tool lower body out of the dock opening)")
ax, ay = S.PRS_AX
zT = S.Z_GRANITE + S.H_W + .0495
pD = np.array((ax, ay - .120, zT))
piv = np.array((ax, ay - .060 + .010, S.Z_GRANITE + S.H_W + .040))     # ball 2-3 line: rel y +10, ball plane
axis = np.array((1.0, 0, 0))
best = None
for yaw in range(-180, 180, 30):
    R = R_T(yaw)
    for sgn in (1, -1):
        w = tool_change_path(pD, R, 20.0, TOOLS, "T+tool", "PRS", rock=(piv, sgn * axis), lift_mm=LIFT_DOCK)
        if w is not None:
            # the rock must lift the plate side (ball 1 first): plate goes up
            Rr = rot_about(piv, sgn * axis, 3 * AM.D2R)
            dz = (piv + Rr @ (pD - piv))[2] - pD[2]
            if dz > 0 and (best is None or w[0] > best[0][0]):
                best = (w, yaw, sgn, dz)
if best is None:
    print("  no continuous path -> FAIL")
else:
    (sc, e, where), yaw, sgn, dz = best
    tool_change_path(pD, R_T(yaw), 20.0, TOOLS, "T+tool", "PRS", rock=(piv, sgn * axis), tag="PRS dock",
                     lift_mm=LIFT_DOCK)
    summary["PRS dock"] = (sc, e["oth"] * 1e3, e["jm"] / AM.D2R)
    print(f"  yaw {yaw}, rock lifts the plate {dz * 1e3:.1f} mm: min score {sc:5.2f} ({'pass' if sc >= 0 else 'FAIL'}) "
          f"at {where}: {fmt(e)}")
    # master vs PRS bodies and the Ø64 corridor during the rock
    tr = TRACES["PRS dock"]
    own_min = min(r[3] for r in tr)
    print(f"  arm links + master to the PRS bodies (own station, rule >= 10 mm) along the whole path: min {own_min:.1f} mm")
    Rr = rot_about(piv, sgn * axis, 3 * AM.D2R)
    R0 = AM.R_down(yaw)
    ex = 0.0
    for a in np.linspace(0, 3 * AM.D2R, 8):
        Ra = rot_about(piv, sgn * axis, a)
        for pt in master_pts(A.L_ATC):
            w = piv + Ra @ (pD + R0 @ (pt - np.array([0, 0, A.L_ATC * MM])) - piv)
            if w[2] <= zT + 0.040:
                ex = max(ex, math.hypot(w[0] - pD[0], w[1] - pD[1]))
    print(f"  master radial excursion from the corridor axis in its bottom 40 mm during the rock: {ex * 1e3:.1f} mm "
          f"(corridor Ø64: r 32.0, margin {32.0 - ex * 1e3:.1f} mm). The corridor is a reservation; the real distance "
          f"to the PRS bodies along the path is the 'own' minimum above")

print("  vertical travel at the dock with the flange pointing down (no rock), best yaw: J4 margin to its URDF limit vs height")
best_tr = None
for yaw in range(-180, 180, 30):
    R = R_T(yaw)
    for q0 in study.solve_pose(pD, R, MOUNT, TOOLS["T+tool"], study.MAP, k=8)[:4]:
        q, tr = q0, []
        for z in np.arange(0, 0.0601, 0.002):
            qn = study.follow(q, pD + [0, 0, z], R, MOUNT, TOOLS["T+tool"])
            if qn is None or np.max(np.abs(qn - q)) > 15 * AM.D2R:
                break
            q = qn
            tr.append((z * 1e3, study.joint_margin(q) / AM.D2R, int(np.argmin(np.minimum(q - AM.Q_LO, AM.Q_HI - q))) + 1))
        if tr and (best_tr is None or tr[min(len(tr), 16) - 1][1] > best_tr[min(len(best_tr), 16) - 1][1]):
            best_tr = tr
for z, jm, j in best_tr[::5]:
    print(f"    lift {z:4.0f} mm: joint margin {jm:5.1f} deg (J{j})")
for thr in (10.0, 8.0, 5.0):
    hmax = max([z for z, jm, j in best_tr if jm >= thr] + [0])
    print(f"    highest lift with joint margin >= {thr:4.1f} deg: {hmax:4.0f} mm")

# ================================================================= W
print("\nW  PRS dock J4 margin (PM review Q7: J4 >= 10 deg along the whole path, no waiver): options on the full dock path "
      "(approach 20, couple, 3 deg rock, lift 5 tilted, level, lift to 30)")


def dock_option(wedge, yplate, dz):
    tl = make_tools(A.L_ATC, wedge)
    rft = wedge_frame(wedge)[1]
    p = np.array((ax, ay + yplate, zT + dz))
    best = None
    for yaw in range(-180, 180, 30):
        for sgn in (1, -1):
            Rr = rot_about(piv, sgn * axis, 3 * AM.D2R)
            if (piv + Rr @ (p - piv))[2] - p[2] <= 0:
                continue
            w = tool_change_path(p, R_T(yaw, rft), 20.0, tl, "T+tool", "PRS", rock=(piv, sgn * axis), lift_mm=LIFT_DOCK)
            if w is not None and (best is None or w[0] > best[0][0]):
                best = (w, yaw)
    return best


for nm, wd, yp, dz in (("no wedge, plate Fz (0, -120) (submitted design)", 0.0, -.120, 0.0),
                       ("B: no wedge, plate Fz (0, -140), 10 mm lower", 0.0, -.140, -.010),
                       ("B: no wedge, plate Fz (0, -140), 5 mm lower", 0.0, -.140, -.005),
                       ("C: wedge 5 deg, plate Fz (0, -120)  <- design", 5.0, -.120, 0.0),
                       ("C: wedge 7.5 deg, plate Fz (0, -120)", 7.5, -.120, 0.0),
                       ("C: wedge 10 deg, plate Fz (0, -120)", 10.0, -.120, 0.0)):
    b = dock_option(wd, yp, dz)
    if b is None:
        print(f"  {nm:48s} no continuous path")
        continue
    (sc, e, where), yaw = b
    print(f"  {nm:48s} score {sc:5.2f} ({'pass' if sc >= 0 else 'FAIL'}), min joint margin {e['jm'] / AM.D2R:4.1f} deg at "
          f"{where}; own {e['own'] * 1e3:5.1f} mm, other {e['oth'] * 1e3:5.1f} mm")
study.TL.update({"T": TOOLS["T"], "nozzle": TOOLS["nozzle"], "fork": TOOLS["fork"]})

# ================================================================= E
print("\nE  every fork / nozzle hand-off with the designed master vs ARM-INT's changer allocation (Ø60 x 35 cylinder), "
      "same path for both:\n   CUR-HOT and CTS-SPN on their own design paths (PR #53, #51), WIO with the seat-sized retreats "
      "of CUR-HOT Q3, the rest ARM-INT's own sequence (4 mm steps). A change is caused by the changer only where "
      "'alloc' passes and 'design' fails.")
ALLOC = {"T": AM.TOOLS["T"], "nozzle": AM.TOOLS["nozzle"], "fork": AM.TOOLS["fork"]}
DESIGN = {"T": TOOLS["T"], "nozzle": TOOLS["nozzle"], "fork": TOOLS["fork"]}


def wio_segs(t, d, L):
    p = np.array(t["p"])
    u = np.array([math.cos(d * AM.D2R), math.sin(d * AM.D2R), 0])
    rel = p - [0, 0, .003]
    if t["slot"]:
        return [("approach", p, p + [0, 0, .0015] - L * u, "q0"), ("release", p, rel, "q0"),
                ("retreat", rel, rel - L * u, "prev"), ("lift", rel - L * u, rel - L * u + [0, 0, .05], "prev")]
    return [("approach", p, p + [0, 0, t["A"]], "q0"), ("release", p, rel, "q0"),
            ("retreat", rel, rel - L * u, "prev"), ("lift", rel - L * u, rel - L * u + [0, 0, t["A"]], "prev")]


def run_with(tools, t):
    study.TL.update(tools)
    study.orientations = orient_design if tools is DESIGN else ORIENT_ALLOC
    nm = t["name"]
    if nm == "CUR hotplate":
        r = g["cur_path"](np.array((CP.STATION_XY[0] * MM, CP.STATION_XY[1] * MM, CP.Z_S * MM)), CP.A_APPROACH * MM,
                          CP.RETREAT_L * MM, CP.HEADING)
        return r, CP.HEADING
    if nm == "CTS coater":
        return g["cur_path"](np.array((.535, .728, .125)), .020, .060, 68.0, 4.0, station="CTS"), 68.0
    if nm.startswith("WIO"):
        d = -109.5 if "cassette" in nm else -81.9
        L = .110 if "slot 1" in nm else (.130 if "slot 9" in nm else .090)
        R = AM.R_flange_fork(d)
        best = None
        for q0 in study.solve_pose(np.array(t["p"]), R, MOUNT, study.TL["fork"], study.MAP, k=8)[:4]:
            w = g["follow_path"](q0, R, study.TL["fork"], wio_segs(t, d, L), t["station"], step=0.004)
            if w is not None and (best is None or w[0] > best[0]):
                best = w
        return best, d
    b = study.best_pose(t, MOUNT)
    if b is None:
        return None, 0.0
    s_, q, d, R, e, worst = b
    w = g["generic_path"](t, q, d, R)
    if w is None:
        return None, d
    return (min(s_, w[0]), w[1], w[2]), d


print(f"  {'target':22s} {'hd':>6s} {'alloc':>6s} {'design':>7s}  worst point (design)")
fails, caused = [], []
for t in S.TARGETS:
    if t["name"] in ("CTS hotplate",) or t["station"] == "RCK" or t["name"] == "PRS dock":
        continue                                               # dropped (ADR-0021) / checked in R and D
    t = dict(t)
    ra, _ = run_with(ALLOC, t)
    rd, d = run_with(DESIGN, t)
    sa = "-" if ra is None else f"{ra[0]:6.2f}"
    sd = "-" if rd is None else f"{rd[0]:6.2f}"
    if rd is None or rd[0] < 0:
        fails.append(t["name"])
        if ra is not None and ra[0] >= 0:
            caused.append(t["name"])
    if rd is not None:
        summary[t["name"]] = (rd[0], rd[1]["oth"] * 1e3, rd[1]["jm"] / AM.D2R)
    print(f"  {t['name']:22s} {d:6.1f} {sa:>6s} {sd:>7s}  {'' if rd is None else rd[2] + ': ' + fmt(rd[1])}")
study.orientations = orient_design
print(f"  failures with the designed master: {', '.join(fails) or 'none'}")
print(f"  failures caused by the changer design (alloc passes, design fails): {', '.join(caused) or 'none'}")
study.TL.update(DESIGN)

(HERE / "atc_arm_check_traces.json").write_text(json.dumps({"traces": TRACES, "summary": summary}))
print("\nReading: score >= 0 meets every ARM-INT rule; 'other' = arm links + changer + carried tool to the nearest other "
      "station body (rule >= 20 mm); 'own' = to the station served (rule >= 10 mm; the carried tool's own clearance to "
      "its cradle / dock is ICD-02's). Traces for img/render_atc.py in atc_arm_check_traces.json.")
