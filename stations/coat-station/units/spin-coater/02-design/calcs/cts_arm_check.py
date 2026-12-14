#!/usr/bin/env python3
"""CTS-SPN hand-off check with the ARM-INT pose study (ARM-INT review finding P7: each station re-runs the study
with its own bodies at its design gate; Project Manager review Q1: >= 20 mm along the whole path).

Uses the ARM-INT model unchanged: B601-DM URDF + collision points, 200 mm riser, fork crank/pitch (ARM-INT design
4.3) and the acceptance rules of study.py (joint margin >= 10 deg, arm links >= 10 mm from the own station, >= 20 mm
from other stations, >= 30 mm from the walls, sigma_min >= 0.10). Source: stations/arm-station/units/arm-integration/
02-design/calcs (on main since PR #34, unchanged from d656dca). The CTS entries of the scene are replaced by this
unit's bodies from cts_params.py: lid RAISED during the coater's own hand-off, CLOSED while the arm serves the others.
The paddle-to-bowl clearance (ICD-03) is in cts_calcs.py section D.

  C  the CTS hand-off along its whole path: approach (up from the hand-off), release, retreat RETREAT_L along
     -heading turned RETREAT_TH toward deck +X, lift to Z_s + A; rules checked every 2 mm with continuous IK
     (no joint jump > 15 deg per step). Also ARM-INT's own allocation (510, 775, 120) for reference.
  E  ARM-INT's own method (study.best_pose: end points of hand-off, approach, release, retreat) for EVERY station.
  P  path check of ARM-INT's own sequence for every station (same 4 mm walk).

    python3 cts_arm_check.py [path/to/arm-integration/02-design/calcs]     # needs numpy; ~3 min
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
TOP_RAISED = P.LID_UNDERSIDE_Z + 8 + P.LID_STROKE          # lid arm top, raised (cad_report lid_raised_top_z)


def cts_boxes(ox, oy, lid_raised=True):
    def B(name, x0, x1, y0, y1, z0, z1):
        return Box(name, ((ox + x0) * MM, (oy + y0) * MM, z0 * MM), ((ox + x1) * MM, (oy + y1) * MM, z1 * MM), "CTS")
    r = P.BOWL_OD / 2
    cx, cy = P.CYL_XY
    mx, my = P.MOTOR_XY
    dz = P.LID_STROKE if lid_raised else 0.0
    return [B("CTS bowl", -r, r, -r, r, 0, P.BOWL_RIM_Z),
            B("CTS lid raised" if lid_raised else "CTS lid closed", -P.LID_TOP_D / 2, P.LID_TOP_D / 2,
              -P.LID_TOP_D / 2, P.LID_TOP_D / 2, P.SKIRT_BOT_Z + dz, TOP_RAISED - P.LID_STROKE + dz),
            B("CTS lid cylinder+arm", cx - 40, cx + 40, cy - 21, cy + 31, 0, TOP_RAISED - P.LID_STROKE + dz),
            B("CTS motor", mx - 21, mx + 21, my - 21, my + 21, 0, 126),
            B("CTS chem tray+reservoirs", P.TRAY_X[0], P.TRAY_X[1], -77, 77, 0, P.TRAY_Z0 + 5 + 100)]


ORIG_OTHER = S.other_boxes
import study  # noqa: E402

study.MAP = study.sample_map()
MOUNT = Mount(riser=S.RISER)


def use_scene(mine, lid_raised=True):
    S.other_boxes = ((lambda: [b for b in ORIG_OTHER() if b.station != "CTS"] + cts_boxes(ox, oy, lid_raised))
                     if mine else ORIG_OTHER)
    study.BOXES = S.boxes()


def follow_path(q0, R, tool, segs, station, step=0.004):
    """segs: list of (name, a, b, seed) with seed 'q0' (start from the hand-off solution) or 'prev'. Returns
    (worst score, evaluation, where) or None if the IK path breaks (jump > 15 deg)."""
    worst, qprev = (9.0, None, ""), q0
    for nm, a, b, seed in segs:
        q = q0 if seed == "q0" else qprev
        n = int(np.linalg.norm(b - a) / step) + 2
        for s in np.linspace(0, 1, n):
            qn = study.follow(q, a + (b - a) * s, R, MOUNT, tool)
            if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                return None
            q = qn
            e = study.evaluate(q, MOUNT, tool, station)
            sc = study.score(e)
            if sc < worst[0]:
                worst = (sc, e, f"{nm} {s * np.linalg.norm(b - a) * 1e3:.0f} mm")
        qprev = q
    return worst


def cts_segments(p, A, L, d, th):
    rel = p - [0, 0, .003]
    rb = np.array([math.cos((d + 180 + th) * D2R), math.sin((d + 180 + th) * D2R), 0])
    return [("approach", p, p + [0, 0, A], "q0"), ("release", p, rel, "q0"), ("retreat", rel, rel + L * rb, "prev"),
            ("lift", rel + L * rb, p + [0, 0, A] + L * rb, "prev")]


def cts_path(p, A, L, d, th):
    R = R_flange_fork(d)
    tool = study.TL["fork"]
    best = None
    for q0 in study.solve_pose(p, R, MOUNT, tool, study.MAP, k=8)[:4]:
        w = follow_path(q0, R, tool, cts_segments(p, A, L, d, th), "CTS", step=0.002)
        if w is not None and (best is None or w[0] > best[0]):
            best = w
    return best


def generic_path(t, q0, d, R):
    """ARM-INT's own sequence for target t, walked from the hand-off solution."""
    tool = study.TL[t["kind"]]
    p = np.array(t["p"])
    seq = study.sequence(t, d)
    segs = [("approach", p, seq["approach"], "q0")]
    if "release" in seq:
        segs += [("release", p, seq["release"], "q0"), ("retreat", seq["release"], seq["retreat"], "prev")]
    return follow_path(q0, R, tool, segs, t["station"])


def fmt(e):
    return (f"jm {e['jm'] / D2R:5.1f}, own {e['own'] * 1e3:6.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), "
            f"wall {e['wall'] * 1e3:6.1f}, smin {e['smin']:.3f}")


print("CTS-SPN hand-off check with the ARM-INT pose study (CTS bodies from cts_params.py)")
print(f"  seat (wafer underside) at deck ({ox:.0f}, {oy:.0f}, {P.Z_S:.0f}) mm; heading {P.HEADING:.0f} deg; approach "
      f"A = {P.A_APPROACH:.0f} mm; retreat {P.RETREAT_L:.0f} mm turned {P.RETREAT_TH:.0f} deg toward +X, then lift")
for b in cts_boxes(ox, oy):
    print(f"  body (lid raised) {b.name:26s} x {b.lo[0] * 1e3:6.1f}-{b.hi[0] * 1e3:6.1f}  "
          f"y {b.lo[1] * 1e3:6.1f}-{b.hi[1] * 1e3:6.1f}  z {b.lo[2] * 1e3:5.1f}-{b.hi[2] * 1e3:5.1f}")

seat = np.array((ox * MM, oy * MM, P.Z_S * MM))

# ---------------------------------------------------------------- C: the coater hand-off along its path
print("\nC  CTS hand-off along the whole path (worst point over approach, release, retreat, lift)")
use_scene(True, True)
for hd in (P.HEADING - 1, P.HEADING, P.HEADING + 1):
    for th in (P.RETREAT_TH - 2, P.RETREAT_TH, P.RETREAT_TH + 2):
        r = cts_path(seat, P.A_APPROACH * MM, P.RETREAT_L * MM, hd, th)
        tag = "  <- design" if (hd == P.HEADING and th == P.RETREAT_TH) else ""
        if r is None:
            print(f"  heading {hd:5.1f}, retreat turn {th:4.1f}: no continuous IK path{tag}")
            continue
        sc, e, where = r
        print(f"  heading {hd:5.1f}, retreat turn {th:4.1f}: min score {sc:5.2f} "
              f"({'pass' if sc >= 0 else 'FAIL'}) at {where}: {fmt(e)}{tag}")
DESIGN = cts_path(seat, P.A_APPROACH * MM, P.RETREAT_L * MM, P.HEADING, P.RETREAT_TH)
use_scene(False)
ref = [t for t in S.TARGETS if t["name"] == "CTS coater"][0]
rr = cts_path(np.array(ref["p"]), ref["A"], 0.130, 70.4, 0.0)
print(f"  reference: ARM-INT allocation (510, 775, 120), its scene, A 40, straight 130 mm retreat, heading 70.4: "
      f"min score {rr[0]:5.2f} at {rr[2]}: {fmt(rr[1])}")

# ---------------------------------------------------------------- E + P: every station
print("\nE/P  every ARM-INT hand-off target with the coater in place (lid closed); E = ARM-INT end points, "
      "P = path check of ARM-INT's own sequence")
use_scene(True, False)
print(f"  {'target':22s} {'hd':>6s} {'E score':>8s} {'E':>5s} {'P score':>8s} {'P':>5s}  worst point on the path")
fails_e, fails_p, cts_hits = [], [], []
for t in S.TARGETS:
    if t["station"] == "CTS":
        continue
    b = study.best_pose(t, MOUNT)
    if b is None:
        print(f"  {t['name']:22s} no IK -> FAIL")
        fails_e.append(t["name"])
        continue
    s, q, d, R, e, worst = b
    w = generic_path(t, q, d, R)
    ps = "-" if w is None else f"{w[0]:5.2f}"
    pres = "IKjmp" if w is None else ("pass" if w[0] >= 0 else "FAIL")
    where = "" if w is None else f"{w[2]}: {fmt(w[1])}"
    if s < 0:
        fails_e.append(t["name"])
    if w is not None and w[0] < 0:
        fails_p.append(t["name"])
    if w is not None and str(w[1]["worst"]).startswith("CTS"):
        cts_hits.append(t["name"])
    print(f"  {t['name']:22s} {d:6.1f} {s:8.2f} {'pass' if s >= 0 else 'FAIL':>5s} {ps:>8s} {pres:>5s}  {where}")
print(f"\n  CTS hand-off (this design, path, lid raised): min score {DESIGN[0]:5.2f} at {DESIGN[2]}: {fmt(DESIGN[1])}")
print(f"  end-point (E) failures: {', '.join(fails_e) or 'none'}")
print(f"  path (P) failures: {', '.join(fails_p) or 'none'}")
print(f"  targets whose worst path point is a CTS body: {', '.join(cts_hits) or 'none'}")
print("\nReading: score >= 0 meets every ARM-INT rule; 'other' = arm-link distance to the nearest other station body "
      "(rule >= 20 mm); negative = interference.")
