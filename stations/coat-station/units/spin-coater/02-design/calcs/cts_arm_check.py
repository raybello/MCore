#!/usr/bin/env python3
"""CTS-SPN hand-off check with the ARM-INT pose study (ARM-INT review finding P7: each station re-runs the study
with its own bodies at its design gate).

Uses the ARM-INT model unchanged: B601-DM URDF + collision points, 200 mm riser, fork crank/pitch (ARM-INT design
4.3) and the acceptance rules of study.py (joint margin >= 10 deg, arm links >= 10 mm from the own station, >= 20 mm
from other stations, >= 30 mm from the walls, sigma_min >= 0.10). Source: stations/arm-station/units/
arm-integration/02-design/calcs at commit d656dca (PR #34, MCORE-32; merged to main unchanged). Only the CTS entries of the scene are replaced
by this unit's bodies from cts_params.py, with the lid RAISED (its state during a hand-off). The paddle-to-bowl
clearance (ICD-03) is in cts_calcs.py section D.

Two checks:
  E  ARM-INT's own method: poses at hand-off, approach, release and retreat end points (study.best_pose), with the
     ARM-INT generic retreat (130 mm) and with this unit's retreat (RETREAT_L, then lift to Z_s + A).
  P  path check: the same rules evaluated every 4 mm along the straight-line (Cartesian) moves, IK followed
     continuously (no configuration jumps > 15 deg per step). Run for this design and for ARM-INT's own
     allocation (510, 775) with ARM-INT's scene, as a reference.

    python3 cts_arm_check.py [path/to/arm-integration/02-design/calcs]     # needs numpy; ~1 min
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
ARM = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "stations/arm-station/units/arm-integration/02-design/calcs"
sys.path.insert(0, str(ARM))
sys.path.insert(0, str(HERE))

import cts_params as P  # noqa: E402
import scene as S  # noqa: E402
from arm_model import Box, D2R, Mount, R_flange_fork  # noqa: E402

MM = 1e-3
ox, oy = P.STATION_XY


def cts_boxes(ox, oy, lid_raised=True):
    def B(name, x0, x1, y0, y1, z0, z1):
        return Box(name, ((ox + x0) * MM, (oy + y0) * MM, z0 * MM), ((ox + x1) * MM, (oy + y1) * MM, z1 * MM), "CTS")
    r = P.BOWL_OD / 2
    top_raised = P.LID_UNDERSIDE_Z + P.LID_TOP_T + 3.2 + P.LID_STROKE
    cx, cy = P.CYL_XY
    mx, my = P.MOTOR_XY
    dz = P.LID_STROKE if lid_raised else 0.0
    return [B("CTS bowl", -r, r, -r, r, 0, P.BOWL_RIM_Z),
            B("CTS lid raised" if lid_raised else "CTS lid closed", -P.LID_TOP_D / 2, P.LID_TOP_D / 2,
              -P.LID_TOP_D / 2, P.LID_TOP_D / 2, P.SKIRT_BOT_Z + dz, top_raised - P.LID_STROKE + dz),
            B("CTS lid cylinder+arm", cx - 40, cx + 40, cy - 21, cy + 31, 0, top_raised - P.LID_STROKE + dz),
            B("CTS motor", mx - 21, mx + 21, my - 21, my + 21, 0, 126),
            B("CTS chem tray+reservoirs", P.TRAY_X[0], P.TRAY_X[1], -77, 77, 0, P.TRAY_Z0 + 5 + 100)]


ORIG_OTHER = S.other_boxes
ORIG_BOXES = S.boxes()
import study  # noqa: E402

study.MAP = study.sample_map()
MOUNT = Mount(riser=S.RISER)
TOOL = study.TL["fork"]


def use_scene(mine, lid_raised=True):
    S.other_boxes = ((lambda: [b for b in ORIG_OTHER() if b.station != "CTS"] + cts_boxes(ox, oy, lid_raised))
                     if mine else ORIG_OTHER)
    study.BOXES = S.boxes()


def path_check(p, A, L, d, step=0.004):
    """Min of study.score over approach (hand-off -> Z_s + A), release, retreat L along -heading, lift."""
    R = R_flange_fork(d)
    u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
    best = None
    for q0 in study.solve_pose(p, R, MOUNT, TOOL, study.MAP, k=8)[:4]:
        rel = p - [0, 0, .003]
        segs = [("approach", p, p + [0, 0, A], "q0"), ("release", p, rel, "q0"), ("retreat", rel, rel - L * u, "prev"),
                ("lift", rel - L * u, p + [0, 0, A] - L * u, "prev")]
        worst, ok, qprev, log = (9.0, None, None), True, q0, []
        for nm, a, b, seed in segs:
            q = q0 if seed == "q0" else qprev
            for s in np.linspace(0, 1, int(np.linalg.norm(b - a) / step) + 2):
                qn = study.follow(q, a + (b - a) * s, R, MOUNT, TOOL)
                if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                    ok = False
                    break
                q = qn
                e = study.evaluate(q, MOUNT, TOOL, "CTS" if seed else "")
                sc = study.score(e)
                if sc < worst[0]:
                    worst = (sc, e, f"{nm} {s * np.linalg.norm(b - a) * 1e3:.0f} mm")
            if not ok:
                break
            if nm in ("release", "retreat"):
                qprev = q
        if ok and (best is None or worst[0] > best[0][0]):
            best = (worst, q0)
    return best


def fmt(e):
    return (f"jm {e['jm'] / D2R:5.1f} deg, own {e['own'] * 1e3:6.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), "
            f"wall {e['wall'] * 1e3:6.1f} mm, smin {e['smin']:.3f}")


print("CTS-SPN hand-off check with the ARM-INT pose study (lid raised; CTS bodies from cts_params.py)")
print(f"  seat (wafer underside) at deck ({ox:.0f}, {oy:.0f}, {P.Z_S:.0f}) mm; approach A = {P.A_APPROACH:.0f} mm; "
      f"retreat {P.RETREAT_L:.0f} mm then lift")
for b in cts_boxes(ox, oy):
    print(f"  body {b.name:26s} x {b.lo[0] * 1e3:6.1f}-{b.hi[0] * 1e3:6.1f}  y {b.lo[1] * 1e3:6.1f}-{b.hi[1] * 1e3:6.1f}"
          f"  z {b.lo[2] * 1e3:5.1f}-{b.hi[2] * 1e3:5.1f}")

# ---------------------------------------------------------------- E: ARM-INT end-point method
print("\nE  ARM-INT end-point method (study.best_pose; score >= 0 = every rule met at every end point)")
use_scene(True)
seat = (ox * MM, oy * MM, P.Z_S * MM)
t_cts = S.T("CTS coater", "CTS", "fork", seat, P.A_APPROACH * MM)
gen_seq = study.sequence


def cts_seq(t, d):
    if t["name"] != "CTS coater":
        return gen_seq(t, d)
    p = np.array(t["p"])
    u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
    return {"approach": p + [0, 0, t["A"]], "release": p - [0, 0, .003],
            "retreat": p - [0, 0, .003] - P.RETREAT_L * MM * u, "lift": p + [0, 0, t["A"]] - P.RETREAT_L * MM * u}


OTHERS = ("WET spin-etch", "CUR hotplate", "PRS chuck", "PRS dock", "RCK slot 1", "WIO prealigner")
for label, seqf, raised in (("generic retreat 130 mm", gen_seq, True),
                            (f"CTS retreat {P.RETREAT_L:.0f} mm + lift", cts_seq, True),
                            ("others, CTS lid closed", gen_seq, False)):
    study.sequence = seqf
    use_scene(True, raised)
    targets = [t for t in S.TARGETS if t["name"] in OTHERS] if not raised else [t_cts]
    for t in targets:
        b = study.best_pose(t, MOUNT)
        if b is None:
            print(f"  {label:30s} {t['name']:16s} no IK solution -> FAIL")
            continue
        s, q, d, R, e, worst = b
        print(f"  {label:30s} {t['name']:16s} hd {d:6.1f} score {s:5.2f} worst at {worst:8s} -> "
              f"{'pass' if s >= 0 else 'FAIL'}  hand-off joints [{', '.join(f'{v / D2R:.0f}' for v in q)}]")
study.sequence = gen_seq

# ---------------------------------------------------------------- P: path check
print("\nP  path check (rules every 4 mm along the straight-line moves; worst point listed)")
use_scene(True, True)
for hd in (P.HEADING - 2, P.HEADING, P.HEADING + 2):
    r = path_check(np.array(seat), P.A_APPROACH * MM, P.RETREAT_L * MM, hd)
    if r is None:
        print(f"  this design, heading {hd:5.1f}: no continuous IK path")
        continue
    (sc, e, where), q0 = r
    print(f"  this design ({ox:.0f}, {oy:.0f}), heading {hd:5.1f}: min score {sc:5.2f} at {where}: {fmt(e)}")
use_scene(False)
ref = [t for t in S.TARGETS if t["name"] == "CTS coater"][0]
r = path_check(np.array(ref["p"]), ref["A"], 0.130, 70.4)
(sc, e, where), q0 = r
print(f"  reference: ARM-INT allocation (510, 775), its scene, A 40, retreat 130, heading 70.4: min score {sc:5.2f} "
      f"at {where}: {fmt(e)}")
print("\nReading: score >= 0 meets every ARM-INT rule; the 'other' term is the arm-link distance to the nearest other"
      " station body (rule >= 20 mm), negative = interference.")
