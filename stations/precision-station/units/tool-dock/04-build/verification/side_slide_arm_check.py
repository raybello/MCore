#!/usr/bin/env python3
"""Side slide-in dock (PRS-DCK rev B): the ARM-INT pose study on the new docking and undocking path.

Uses ARM-ATC's hand-off check unchanged (stations/arm-station/units/tool-changer/02-design/calcs/atc_arm_check.py:
B601-DM URDF, 200 mm riser, the designed master with the 5 deg wedge, the carried docking-tool envelope, the ARM-INT
scene and study.py's acceptance rules: joint margin >= 10 deg, arm links >= 10 mm from the station served, >= 20 mm
from other stations, >= 30 mm from the walls, sigma_min >= 0.10). Only the path is new (side_slide_scene.py, Fz):

  dock    approach +Y 100 mm at x -34, lift 40 -> descend at x -34 to lift 4.5 -> slide +X 34 -> drop 4.5 -> T
          -> master up 20 -> master retreat -Y 100                                   (carried tool, then empty)
  undock  master approach +Y 100 at 20 -> down 20 -> couple -> rock 3 deg about the ball 2-3 line -> lift 2 tilted
          -> level while lifting to 4.5 -> slide -X 34 -> lift to 40 at x -34 -> retreat -Y 100
  side    the same path mirrored to the +X side (x +34) is reported for comparison (SIDE = +1)
Every pose is checked at 2 mm steps with continuous IK (no joint jump > 15 deg per step), every yaw of the master
(30 deg steps), both rock senses that lift ball 1.

    /Users/raybello/.venvs/mcore-cad/bin/python side_slide_arm_check.py > side_slide_arm_check_output.txt
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
ATCC = REPO / "stations/arm-station/units/tool-changer/02-design/calcs"
src = (ATCC / "atc_arm_check.py").read_text().split("# ================================================================= L")[0]
g = {"__file__": str(ATCC / "atc_arm_check.py"), "__name__": "atc_arm_check_head"}
sys.argv = [sys.argv[0]]
exec(compile(src, "atc_arm_check_head", "exec"), g)
study, S, AM, A = g["study"], g["S"], g["AM"], g["A"]
walk, line, rot_about, R_T, make_tools, MOUNT, fmt = (g[k] for k in ("walk", "line", "rot_about", "R_T", "make_tools",
                                                                      "MOUNT", "fmt"))
MM = 1e-3
TOOLS = make_tools(A.L_ATC)
study.TL.update({"T": TOOLS["T"], "nozzle": TOOLS["nozzle"], "fork": TOOLS["fork"]})

L, XS, LA, RET = 4.5, -34.0, 40.0, 100.0     # dck_bar_rev_b.py SLIDE_LIFT, SLIDE_SIDE * SLIDE_X; scene LA
ax, ay = S.PRS_AX
zT = S.Z_GRANITE + S.H_W + .0495


def P(x, y, z):
    """Fz offset of the tool plate T from its seat (mm) -> ARM-INT world (m)."""
    return np.array((ax + x * MM, ay - .120 + y * MM, zT + z * MM))


piv = np.array((ax, ay - .060 + .010, S.Z_GRANITE + S.H_W + .040))
axis = np.array((1.0, 0, 0))


def dock_segs(R):
    c, e = TOOLS["T+tool"], TOOLS["T"]
    return [(f"approach +Y at x{XS:+.0f}", c, line(P(XS, -RET, LA), P(XS, 0, LA), R)),
            (f"descend at x{XS:+.0f}", c, line(P(XS, 0, LA), P(XS, 0, L), R)),
            (f"slide {'+X' if XS < 0 else '-X'}", c, line(P(XS, 0, L), P(0, 0, L), R)),
            ("drop", c, line(P(0, 0, L), P(0, 0, 0), R)),
            ("master up 20", e, line(P(0, 0, 0), P(0, 0, 20), R)),
            ("master retreat -Y", e, line(P(0, 0, 20), P(0, -RET, 20), R))]


def undock_segs(R, sgn):
    c, e = TOOLS["T+tool"], TOOLS["T"]
    p0 = P(0, 0, 0)
    segs = [("master approach +Y", e, line(P(0, -RET, 20), P(0, 0, 20), R)),
            ("master down 20", e, line(P(0, 0, 20), p0, R))]
    rock = []
    for a in np.linspace(0, 3 * AM.D2R, 13):
        Rr = rot_about(piv, sgn * axis, a)
        rock.append((piv + Rr @ (p0 - piv), Rr @ R))
    segs.append(("rock 3 deg", c, rock))
    p1, R1 = rock[-1]
    segs.append(("lift tilted 2", c, line(p1, p1 + np.array([0, 0, .002]), R1)))
    lev = []
    for k in range(1, 7):
        a = 3 * AM.D2R * (1 - k / 6)
        Ra = rot_about(piv, sgn * axis, a)
        q = piv + Ra @ (p0 - piv)
        lev.append((q + np.array([0, 0, (2.0 + (L - 2.0) * k / 6) * MM]), Ra @ R))
    segs.append(("level to 4.5", c, lev))
    segs += [(f"slide {'-X' if XS < 0 else '+X'}", c, line(P(0, 0, L), P(XS, 0, L), R)),
             (f"lift at x{XS:+.0f}", c, line(P(XS, 0, L), P(XS, 0, LA), R)),
             ("retreat -Y", c, line(P(XS, 0, LA), P(XS, -RET, LA), R))]
    return segs


def best_walk(segs_fn, start, R, tool):
    best = None
    for q0 in study.solve_pose(start, R, MOUNT, tool, study.MAP, k=8)[:4]:
        w = walk(q0, segs_fn, "PRS")
        if w is not None and (best is None or w[0] > best[0][0]):
            best = (w, q0)
    return best


def jm_trace(segs, q0):
    """Per segment: min joint margin (deg) and the joint, along the walked path."""
    q, out = q0, {}
    for nm, tool, poses in segs:
        for p, R in poses:
            q = study.follow(q, p, R, MOUNT, tool)
            jm = study.joint_margin(q) / AM.D2R
            j = int(np.argmin(np.minimum(q - AM.Q_LO, AM.Q_HI - q))) + 1
            e = study.evaluate(q, MOUNT, tool, "PRS")
            o = out.setdefault(nm, [99, 0, 99, 99])
            if jm < o[0]:
                o[0], o[1] = jm, j
            o[2] = min(o[2], e["own"] * 1e3)
            o[3] = min(o[3], e["oth"] * 1e3)
    return out


print("Side slide-in dock (PRS-DCK rev B): ARM-INT pose study on the new path (side_slide_arm_check.py; generated)")
print(f"slide lift {L} mm, slide from x {XS:.0f} to 0, approach/retreat lift {LA} mm; master L_ATC {A.L_ATC} mm, "
      f"wedge {A.WEDGE_DEG} deg; rules: jm >= 10 deg, own >= 10 mm, other >= 20 mm, wall >= 30 mm, smin >= 0.10")
res = {}
for XS in (-34.0, 34.0):
    side = "DESIGN, -X side" if XS < 0 else "comparison only, mirrored to the +X side"
    print(f"\n==== tool comes down at x {XS:+.0f} ({side})")
    for name in ("dock", "undock"):
        best = None
        for yaw in range(-180, 180, 30):
            R = R_T(yaw)
            for sgn in ((1,) if name == "dock" else (1, -1)):
                if name == "undock":
                    Rr = rot_about(piv, sgn * axis, 3 * AM.D2R)
                    if (piv + Rr @ (P(0, 0, 0) - piv))[2] - P(0, 0, 0)[2] <= 0:
                        continue          # the rock must lift the plate (ball 1 side)
                    segs = undock_segs(R, sgn)
                    start, tool = P(0, -RET, 20), TOOLS["T"]
                else:
                    segs = dock_segs(R)
                    start, tool = P(XS, -RET, LA), TOOLS["T+tool"]
                b = best_walk(segs, start, R, tool)
                if b is not None and (best is None or b[0][0] > best[0][0][0]):
                    best = (b, yaw, sgn, segs)
        key = (XS, name)
        if best is None:
            print(f"\n{name}: NO continuous IK path at any yaw -> FAIL (reach)")
            res[key] = None
            continue
        ((sc, e, where), q0), yaw, sgn, segs = best
        res[key] = sc
        print(f"\n{name}: best yaw {yaw}" + (f", rock sense {sgn:+d}" if name == "undock" else "") +
              f": min score {sc:5.2f} ({'pass' if sc >= 0 else 'FAIL'}) at {where}: {fmt(e)}")
        for nm, (jm, j, own, oth) in jm_trace(segs, q0).items():
            print(f"    {nm:22s} min joint margin {jm:5.1f} deg (J{j}), own {own:6.1f} mm, other {oth:6.1f} mm")
ok = all(v is not None and v >= 0 for (x, n), v in res.items() if x < 0)
print(f"\nVERDICT (arm, design path from the -X side): {'PASS' if ok else 'FAIL'}")
