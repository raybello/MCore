#!/usr/bin/env python3
"""CUR-HOT hand-off check with the ARM-INT pose study (ARM-INT review finding P7: each station re-runs the study with
its own bodies at its design gate; Project Manager rule from the CTS-SPN review Q1: >= 20 mm to other stations along
the WHOLE path, not only at the end points).

Uses the ARM-INT model unchanged (B601-DM URDF + collision points, 200 mm riser, fork crank/pitch, acceptance rules of
study.py: joint margin >= 10 deg, arm links >= 10 mm from the own station, >= 20 mm from other stations, >= 30 mm
from the walls, sigma_min >= 0.10). Source: stations/arm-station/units/arm-integration/02-design/calcs (main, PR #34),
same approach as stations/coat-station/units/spin-coater/02-design/calcs/cts_arm_check.py (PR #51).

Scene changes made here (everything else is ARM-INT's scene on main):
  * the CUR bodies are this unit's (cur_params.py): housing, plate, lid (open while the arm serves CUR, closed
    otherwise), lid actuator;
  * the CTS bodies are CTS-SPN's design (PR #51): coater at (535, 728), lid closed (cts_arm_check.py);
  * the RCK box loses the corner x < 260, y > 338 (proposed CUR keep-out: housing + 30 mm DR-06, Q1); rack slot 5
    moves from (245, 385) to SLOT5_NEW and slot 4 from (325, 225) to SLOT4_NEW so the 6 cradles keep >= 80 mm pitch
    (Q1; (245, 225) and (195, 225) fail on the WIO cassette, see S);
  * WET sub-enclosure as on main (arm-side wall x <= 300) and, as a check, at x <= 285.

  C  the CUR hand-off along its whole path: approach (down from Z_s + A), release, retreat RETREAT_L along +X,
     lift; every 2 mm with continuous IK (no joint jump > 15 deg per step). Scan over Z_s and heading.
  S  candidate positions for the moved rack slots (ARM-INT method + path).
  K  the CTS-SPN hand-off with its own design path (PR #51: seat (535, 728, 125), heading 68, A 20, 60 mm retreat
     turned 4 deg toward +X) in this scene.
  E  ARM-INT's own method (study.best_pose) for EVERY other target with this scene; P = path check of ARM-INT's own
     sequence.

    python3 cur_arm_check.py [path/to/arm-integration/02-design/calcs] > cur_arm_check_output.txt   # numpy; ~5 min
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

import cur_params as P  # noqa: E402
import scene as S  # noqa: E402
from arm_model import Box, D2R, Mount, R_flange_fork  # noqa: E402

MM = 1e-3
ox, oy = P.STATION_XY
H = P.HOUSING / 2
SLOT5_OLD = (245.0, 385.0)
SLOT5_NEW = (275.0, 225.0)          # proposal (Q1): >= 80 mm from every other cradle, outside the CUR keep-out
SLOT4_OLD = (325.0, 225.0)
SLOT4_NEW = (355.0, 225.0)          # proposal (Q1): makes room for slot 5 at 80 mm pitch
KEEP_X, KEEP_Y = 260.0, 338.0       # proposed CUR keep-out in the RCK zone: x < 260 and y > 338 (housing + 30 mm, DR-06)


def cur_boxes(z_s, lid_open):
    """CUR-HOT bodies in the bench frame for a seat height z_s (above the deck)."""
    rim = z_s - 12.0
    top = z_s - P.GAP_PIN
    lid_top = top + P.LID_GAP + P.LID_T

    def B(name, x0, x1, y0, y1, z0, z1):
        return Box(name, ((ox + x0) * MM, (oy + y0) * MM, z0 * MM), ((ox + x1) * MM, (oy + y1) * MM, z1 * MM), "CUR")
    b = [B("CUR housing", -H, H, -H, H, 0, rim),
         B("CUR plate+guides", -75, 75, -75, 75, rim, top + P.GUIDE_H),
         B("CUR actuator", P.ACT_BOX[0], P.ACT_BOX[1], P.ACT_BOX[2], P.ACT_BOX[3], rim - 20, rim + 25)]
    if lid_open:
        L = P.LID_L
        a = P.LID_OPEN_DEG * D2R
        dz = lid_top - P.LID_SKIRT_BOT                      # pan depth above the hinge axis
        x0 = P.HINGE_X - dz * math.sin(a) - 2
        x1 = P.HINGE_X + L * math.cos(a) + 2
        b.append(B("CUR lid open", x0, x1, -P.LID_HALF, P.LID_HALF, rim, P.LID_SKIRT_BOT + L * math.sin(a) + dz * math.cos(a)))
    else:
        b.append(B("CUR lid closed", -P.LID_HALF, P.LID_HALF, -P.LID_HALF, P.LID_HALF, rim, lid_top))
    return b


def rck_boxes():
    z = 0.120
    return [Box("RCK rack", (.155, .185, 0), (.395, KEEP_Y * MM, z), "RCK"),
            Box("RCK rack (behind CUR)", (KEEP_X * MM, KEEP_Y * MM, 0), (.395, .435, z), "RCK")]


def cts_boxes():
    """CTS-SPN design (PR #51): bowl, closed lid, cylinder column, motor, chem tray (cts_arm_check.py, lid closed)."""
    cx, cy = 535.0, 728.0

    def B(name, x0, x1, y0, y1, z0, z1):
        return Box(name, ((cx + x0) * MM, (cy + y0) * MM, z0 * MM), ((cx + x1) * MM, (cy + y1) * MM, z1 * MM), "CTS")
    return [B("CTS bowl", -77, 77, -77, 77, 0, 111), B("CTS lid closed", -76, 76, -76, 76, 102.5, 145),
            B("CTS lid cylinder+arm", -140, -60, 24, 76, 0, 145), B("CTS motor", -121, -79, -61, -19, 0, 126),
            B("CTS chem tray+reservoirs", -178, -124, -77, 77, 0, 112)]


ORIG_OTHER = S.other_boxes
WET_X = 0.300
import study  # noqa: E402

study.MAP = study.sample_map()
MOUNT = Mount(riser=S.RISER)


def scene_boxes(z_s, lid_open):
    keep = [b for b in ORIG_OTHER() if b.station not in ("CUR", "CTS", "RCK", "WET")]
    wet = Box("WET sub-enclosure", (0, .550, 0), (WET_X, .850, .400), "WET")
    return [wet] + keep + cts_boxes() + rck_boxes() + cur_boxes(z_s, lid_open)


def use_scene(z_s, lid_open):
    S.other_boxes = lambda: scene_boxes(z_s, lid_open)
    study.BOXES = S.boxes()


RECORD = None          # list to collect (path mm, other mm, own mm, jm deg, worst body) along a path, or None


def follow_path(q0, R, tool, segs, station, step=0.002):
    worst, qprev = (9.0, None, ""), q0
    trace, s_acc = [], 0.0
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
            trace.append((nm, round(s_acc + s * np.linalg.norm(b - a) * 1e3, 1), round(e["oth"] * 1e3, 1),
                          round(e["own"] * 1e3, 1), round(e["jm"] / D2R, 1), round(e["wall"] * 1e3, 1), str(e["worst"])))
            if sc < worst[0]:
                worst = (sc, e, f"{nm} {s * np.linalg.norm(b - a) * 1e3:.0f} mm")
        s_acc += np.linalg.norm(b - a) * 1e3
        qprev = q
    if RECORD is not None:
        RECORD.append(trace)
    return worst


def cur_segments(p, A, L, d, th=0.0):
    rel = p - [0, 0, .003]
    rb = np.array([math.cos((d + 180 + th) * D2R), math.sin((d + 180 + th) * D2R), 0])
    return [("approach", p, p + [0, 0, A], "q0"), ("release", p, rel, "q0"), ("retreat", rel, rel + L * rb, "prev"),
            ("lift", rel + L * rb, p + [0, 0, A] + L * rb, "prev")]


def cur_path(p, A, L, d, th=0.0, station="CUR"):
    R = R_flange_fork(d)
    tool = study.TL["fork"]
    best = None
    for q0 in study.solve_pose(p, R, MOUNT, tool, study.MAP, k=8)[:4]:
        w = follow_path(q0, R, tool, cur_segments(p, A, L, d, th), station)
        if w is not None and (best is None or w[0] > best[0]):
            best = w
    return best


def generic_path(t, q0, d, R):
    tool = study.TL[t["kind"]]
    p = np.array(t["p"])
    seq = study.sequence(t, d)
    segs = [("approach", p, seq["approach"], "q0")]
    if "release" in seq:
        segs += [("release", p, seq["release"], "q0"), ("retreat", seq["release"], seq["retreat"], "prev")]
    return follow_path(q0, R, tool, segs, t["station"], step=0.004)


def fmt(e):
    return (f"jm {e['jm'] / D2R:5.1f}, own {e['own'] * 1e3:6.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), "
            f"wall {e['wall'] * 1e3:6.1f}, smin {e['smin']:.3f}")


print("CUR-HOT hand-off check with the ARM-INT pose study (CUR bodies from cur_params.py)")
print(f"  wafer centre at bench ({ox:.0f}, {oy:.0f}); housing x {ox - H:.0f}-{ox + H:.0f}, y {oy - H:.0f}-{oy + H:.0f}; "
      f"approach A = {P.A_APPROACH:.0f} mm; retreat {P.RETREAT_L:.0f} mm along +X at Z_s - 3, then lift")
print(f"  RCK box without the corner x < {KEEP_X:.0f}, y > {KEEP_Y:.0f}; rack slot 5 moved {SLOT5_OLD} -> {SLOT5_NEW}, "
      f"slot 4 {SLOT4_OLD} -> {SLOT4_NEW}")
for b in scene_boxes(P.Z_S, True):
    if b.station in ("CUR", "RCK"):
        print(f"  body ({'lid open' if 'open' in b.name else 'design'}) {b.name:24s} x {b.lo[0] * 1e3:6.1f}-{b.hi[0] * 1e3:6.1f}"
              f"  y {b.lo[1] * 1e3:6.1f}-{b.hi[1] * 1e3:6.1f}  z {b.lo[2] * 1e3:5.1f}-{b.hi[2] * 1e3:5.1f}")

# ---------------------------------------------------------------- C: scan of seat height and heading
print("\nC  CUR hand-off along the whole path (worst point over approach, release, retreat, lift), lid open")
print(f"  {'Z_s':>5s} {'hd':>6s} {'score':>6s} {'':5s} worst point")
results = {}
for zs in (105.0, 130.0, 150.0, 155.0, 160.0, 165.0):
    use_scene(zs, True)
    for hd in (125.0, 130.0, 135.0, 140.0, 145.0, 180.0):
        r = cur_path(np.array((ox * MM, oy * MM, zs * MM)), P.A_APPROACH * MM, P.RETREAT_L * MM, hd)
        results[(zs, hd)] = r
        tag = "  <- design" if (zs == P.Z_S and hd == P.HEADING) else ""
        if r is None:
            print(f"  {zs:5.0f} {hd:6.1f}      -  no continuous IK path{tag}")
            continue
        sc, e, where = r
        print(f"  {zs:5.0f} {hd:6.1f} {sc:6.2f} {'pass' if sc >= 0 else 'FAIL':5s} {where}: {fmt(e)}{tag}")

DESIGN = results[(P.Z_S, P.HEADING)]
TRACES = {}
use_scene(P.Z_S, True)
RECORD = []
cur_path(np.array((ox * MM, oy * MM, P.Z_S * MM)), P.A_APPROACH * MM, P.RETREAT_L * MM, P.HEADING)
TRACES["CUR hand-off (design)"] = max(RECORD, key=lambda tr: min(r[2] for r in tr)) if RECORD else []
RECORD = None

# ---------------------------------------------------------------- S: moved rack slots
print("\nS  candidate rack slot positions (ARM-INT method: best interface-T pose + its own approach path), lid closed")
use_scene(P.Z_S, False)
for xy in [(245.0, 225.0), (195.0, 225.0), (200.0, 240.0), SLOT5_NEW, SLOT4_NEW]:
    t = dict(name="slot", station="RCK", kind="T", p=(xy[0] * MM, xy[1] * MM, .200), A=.060, dir=0, slot=False)
    b = study.best_pose(t, MOUNT)
    if b is None:
        print(f"  {str(xy):16s} no IK")
        continue
    s, q, d, R, e, worst = b
    w = generic_path(t, q, d, R)
    tag = "  <- slot 5 proposal" if xy == SLOT5_NEW else ("  <- slot 4 proposal" if xy == SLOT4_NEW else "")
    print(f"  {str(xy):16s} yaw {d:6.1f}  E {s:5.2f}  P {('-' if w is None else f'{w[0]:5.2f}')}  {fmt(e)}{tag}")
pitch = [(195, 305), (275, 305), (355, 305), SLOT4_NEW, SLOT5_NEW, (325, 395)]
mind = min(math.dist(a, b) for i, a in enumerate(pitch) for b in pitch[i + 1:])
print(f"  proposed 6 cradles {pitch}: minimum pitch {mind:.1f} mm (ARM-RCK >= 80)")

# ---------------------------------------------------------------- K: CTS-SPN path in this scene
print("\nK  CTS-SPN hand-off with its own design path (PR #51) in this scene (CUR lid closed)")
for wx in (0.300, 0.285):
    WET_X = wx
    use_scene(P.Z_S, False)
    r = cur_path(np.array((.535, .728, .125)), .020, .060, 68.0, 4.0, station="CTS")
    print(f"  WET wall x <= {wx * 1e3:.0f}: min score {r[0]:5.2f} at {r[2]}: {fmt(r[1])}")
WET_X = 0.300

# ---------------------------------------------------------------- W: WIO paths with seat-sized retreats
def wio_path(t, d, L):
    tool = study.TL[t["kind"]]
    p = np.array(t["p"])
    R = R_flange_fork(d)
    u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
    rel = p - [0, 0, .003]
    if t["slot"]:
        segs = [("approach", p, p + [0, 0, .0015] - L * u, "q0"), ("release", p, rel, "q0"),
                ("retreat", rel, rel - L * u, "prev"), ("lift", rel - L * u, rel - L * u + [0, 0, .05], "prev")]
    else:
        segs = [("approach", p, p + [0, 0, t["A"]], "q0"), ("release", p, rel, "q0"),
                ("retreat", rel, rel - L * u, "prev"), ("lift", rel - L * u, rel - L * u + [0, 0, t["A"]], "prev")]
    best = None
    for q0 in study.solve_pose(p, R, MOUNT, tool, study.MAP, k=8)[:4]:
        w = follow_path(q0, R, tool, segs, t["station"], step=0.004)
        if w is not None and (best is None or w[0] > best[0]):
            best = w
    return best


print("\nW  WIO hand-offs past the CUR front edge (lid closed): ARM-INT's generic 130 mm horizontal retreat vs a retreat "
      "sized to the seat\n   (cassette pick: the wafer leaves a 4-in slot, 110 mm, Q3; prealigner: the tine tips pass the "
      "wafer edge, 80 + 10 mm)")
use_scene(P.Z_S, False)
for nm, d, lengths in (("WIO cassette slot 1", -109.5, (0.130, 0.110, 0.100)),
                       ("WIO cassette slot 9", -109.5, (0.130, 0.110)),
                       ("WIO prealigner", -81.9, (0.130, 0.100, 0.090))):
    t = [x for x in S.TARGETS if x["name"] == nm][0]
    for L in lengths:
        RECORD = []
        w = wio_path(t, d, L)
        if RECORD:
            TRACES[f"{nm}, retreat {L * 1e3:.0f} mm"] = max(RECORD, key=lambda tr: min(r[2] for r in tr))
        RECORD = None
        res = "no continuous IK" if w is None else f"min score {w[0]:5.2f} ({'pass' if w[0] >= 0 else 'FAIL'}) at {w[2]}: {fmt(w[1])}"
        print(f"  {nm:20s} heading {d:6.1f}, retreat {L * 1e3:3.0f} mm: {res}")
    if "slot 1" in nm:
        t2 = dict(t, p=(t["p"][0], t["p"][1], t["p"][2] + .020))
        w = wio_path(t2, d, 0.130)
        print(f"  {nm:20s} alternative: cassette seats 20 mm higher, 130 mm retreat: min score {w[0]:5.2f} at {w[2]}: {fmt(w[1])}")

# ---------------------------------------------------------------- E + P: every station, design scene
for wet_x in (0.300, 0.285):
    WET_X = wet_x
    print(f"\nE/P  every ARM-INT target with CUR-HOT in place (lid closed), WET arm-side wall x <= {wet_x * 1e3:.0f}; "
          "rack slot 5 at the proposed position")
    use_scene(P.Z_S, False)
    targets = []
    for t in S.TARGETS:
        if t["name"] in ("CTS hotplate",):
            continue                                        # dropped (ADR-0021)
        t = dict(t)
        if t["name"] == "CUR hotplate":
            continue                                        # checked in C with this unit's path
        if t["name"] == "CTS coater":
            continue                                        # checked in K with CTS-SPN's own path
        if t["name"] == "RCK slot 5":
            t.update(p=(SLOT5_NEW[0] * MM, SLOT5_NEW[1] * MM, .200))
        if t["name"] == "RCK slot 4":
            t.update(p=(SLOT4_NEW[0] * MM, SLOT4_NEW[1] * MM, .200))
        targets.append(t)
    print(f"  {'target':22s} {'hd':>6s} {'E score':>8s} {'E':>5s} {'P score':>8s} {'P':>5s}  worst point on the path")
    fails_e, fails_p, cur_hits = [], [], []
    for t in targets:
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
        if w is not None and str(w[1]["worst"]).startswith("CUR"):
            cur_hits.append(f"{t['name']} ({w[1]['oth'] * 1e3:.1f} mm)")
        print(f"  {t['name']:22s} {d:6.1f} {s:8.2f} {'pass' if s >= 0 else 'FAIL':>5s} {ps:>8s} {pres:>5s}  {where}")
    print(f"  end-point (E) failures: {', '.join(fails_e) or 'none'}")
    print(f"  path (P) failures: {', '.join(fails_p) or 'none'}")
    print(f"  targets whose worst path point is a CUR body: {', '.join(cur_hits) or 'none'}")

if DESIGN is not None:
    print(f"\n  CUR hand-off (design Z_s {P.Z_S:.0f}, heading {P.HEADING:.0f}, path, lid open): min score {DESIGN[0]:5.2f} at "
          f"{DESIGN[2]}: {fmt(DESIGN[1])}")
import json  # noqa: E402
(HERE / "cur_arm_check_traces.json").write_text(json.dumps(TRACES))
print("\n  path traces (other/own/jm/wall every 2-4 mm) written to cur_arm_check_traces.json for img/render_handoff.py")
print("\nReading: score >= 0 meets every ARM-INT rule; 'other' = arm-link distance to the nearest other station body "
      "(rule >= 20 mm); 'own' = arm links to CUR bodies (rule >= 10 mm); the paddle's own clearance to the plate is "
      "ICD-03's (cur_calcs.py D).")
