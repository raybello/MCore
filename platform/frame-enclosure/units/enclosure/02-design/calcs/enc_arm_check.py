#!/usr/bin/env python3
"""FRM-ENC arm check (calc R, FRM-ENC-R10): every ARM-INT hand-off path with the real enclosure parts in the scene.

ARM-INT model unchanged (B601-DM URDF collision points, 200 mm riser, fork/T/nozzle tools, study.py rules: joint margin
>= 10 deg, >= 10 mm own station, >= 20 mm other bodies, >= 30 mm walls/roof, sigma_min >= 0.10). The station scene is
the one of the latest merged station checks: CUR-HOT design bodies (cur_arm_check.py, PR #53, rack keep-out and moved
slots 4/5), CTS-SPN design bodies (PR #51), WET-EXH arm-side wall x 285 + shutter mechanism x 285-304 (PR #50).

FRM-ENC changes to the scene (enc_params.py):
  * walls: S.WALLS = real inner faces x 30 / 970, y 30 / 820 (ARM-INT allocated 40 / 960 / 40 / 810) and the roof
    panel underside z 980 bench = 793.8 above the deck (allocated 794);
  * bodies (station "ENC", rule 20 mm): perimeter top rails (z 960-980, inside the 30 mm wall band but lower than the
    roof), FFU cross rails and filter, CUR plume hood (bottom set here, section H), door guard-lock switches, LED strips,
    PRS tray sensors T1/T2, wet sealing frame (x 30.5-40).

Paths: each station's own designed path where one exists (CUR C, CTS K, WIO retreats 110/90 from CUR-HOT W, WET at
(195, 690)); ARM-INT's sequence (study.sequence) for every other target. 2-4 mm steps, continuous IK.
Baseline = the same path without the FRM-ENC bodies and with ARM-INT's allocated walls; the enclosure passes when
every ENC body is >= 20 mm and walls/roof >= 30 mm away along every path and no path's verdict gets worse.

    python3 enc_arm_check.py > enc_arm_check_output.txt        # numpy; ~6 min; run from this folder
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
WETC = REPO / "stations/wet-station/units/extraction-containment/02-design/calcs"
for p in (ARM, CUR, WETC, HERE):
    sys.path.insert(0, str(p))

import enc_params as E  # noqa: E402

# CUR-HOT scene and path helpers (definitions only: the file up to its first report line)
src = (CUR / "cur_arm_check.py").read_text().split('print("CUR-HOT hand-off check')[0]
g = {"__file__": str(CUR / "cur_arm_check.py"), "__name__": "cur_arm_check_head"}
sys.argv = [sys.argv[0], str(ARM)]
exec(compile(src, "cur_arm_check_head", "exec"), g)
S, study, MOUNT = g["S"], g["study"], g["MOUNT"]
CP = g["P"]
import exh_params as X  # noqa: E402
from arm_model import Box, D2R, R_flange_fork, clearances  # noqa: E402

MM = 1e-3
Z0 = E.DECK_Z
WALLS_ALLOC = S.WALLS
WALLS_REAL = (E.X_IN0 * MM, E.X_IN1 * MM, E.Y_IN0 * MM, E.Y_IN1 * MM, (E.Z_ROOF - Z0) * MM)


def B(name, x0, x1, y0, y1, z0, z1):
    """bench-frame mm -> deck-frame m box of the enclosure (station ENC)."""
    return Box(name, (x0 * MM, y0 * MM, (z0 - Z0) * MM), (x1 * MM, y1 * MM, (z1 - Z0) * MM), "ENC")


def enc_boxes(hood_bottom_deck=E.HOOD_Z_BOTTOM_DECK, fp=None):
    b = []
    zt0, zt1 = E.Z_TOP0, E.Z_ROOF
    b += [B("ENC top rail front", E.C0, 1000 - E.C0, E.C0, E.C1, zt0, zt1),
          B("ENC top rail back", E.C0, 1000 - E.C0, 850 - E.C1, 850 - E.C0, zt0, zt1),
          B("ENC top rail left", E.C0, E.C1, E.C0, 850 - E.C0, zt0, zt1),
          B("ENC top rail right", 1000 - E.C1, 1000 - E.C0, E.C0, 850 - E.C0, zt0, zt1)]
    fx, fy = E.FFU_C
    hw = E.FILTER["w"] / 2
    b += [B("ENC FFU cross rail L", fx - hw - 20, fx - hw, E.C1, 850 - E.C1, zt0, zt1),
          B("ENC FFU cross rail R", fx + hw, fx + hw + 20, E.C1, 850 - E.C1, zt0, zt1),
          B("ENC FFU filter", fx - hw, fx + hw, fy - hw, fy + hw, E.FILTER_Z0, E.FILTER_Z0 + E.FILTER["h"])]
    h = E.HOOD if fp is None else dict(zip(("x0", "x1", "y0", "y1"), fp))
    b.append(B("ENC CUR hood", h["x0"], h["x1"], h["y0"], h["y1"], Z0 + hood_bottom_deck, zt1))
    for s in ("L", "R"):
        x0, x1 = E.SW_X[s]
        b.append(B(f"ENC guard lock {s}", x0, x1, E.Y_IN0, E.Y_IN0 + E.AZM40["d"], *E.SW_Z))
    for n, (x0, x1, y0, y1) in E.LEDS.items():
        b.append(B(f"ENC {n}", x0, x1, y0, y1, *E.LED_Z))
    for n in ("T1_PRS_left", "T2_PRS_right"):
        x, y, z = E.SENSORS[n]
        b.append(B(f"ENC sensor {n}", x - 8, x + 8, y - 12, y + 12, z - 4, z + 4))
    for n, d in E.DETS.items():
        b.append(B(f"ENC (ELC-PWR) SF-13 {n}", d["cx"] - d["d"] / 2, d["cx"] + d["d"] / 2, d["cy"] - d["d"] / 2,
                   d["cy"] + d["d"] / 2, zt1 - d["h"], zt1))
    es = E.ES2
    b.append(B("ENC (ELC-PWR) S2 e-stop box", es["x0"], es["x1"], es["y0"], es["y1"], Z0 + es["z0"], Z0 + es["z1"]))
    b.append(B("ENC wet sealing frame", E.SEAL_FACE_X - E.SEAL_T, E.SEAL_FACE_X, E.WET_Y0 - 20, E.WET_Y1 + 20,
               Z0, Z0 + 420))
    return b


def wet_boxes():
    def W(n, lo, hi):
        return Box(n, tuple(v * MM for v in lo), tuple(v * MM for v in hi), "WET")
    return [W("WET sub-enclosure", (0, 550, 0), (X.X_ARM_OUT, 850, X.H_SUB)),
            W("WET shutter mechanism", (X.X_ARM_OUT, 557, 0), (X.X_MECH_MAX, 786, 312))]


BASE = None


def use(lid_open, with_enc, hood=E.HOOD_Z_BOTTOM_DECK):
    keep = [b for b in g["ORIG_OTHER"]() if b.station not in ("CUR", "CTS", "RCK", "WET")]
    bodies = wet_boxes() + keep + g["cts_boxes"]() + g["rck_boxes"]() + g["cur_boxes"](CP.Z_S, lid_open)
    if with_enc:
        bodies += enc_boxes(hood)
    S.other_boxes = lambda: bodies
    S.WALLS = WALLS_REAL if with_enc else WALLS_ALLOC
    study.BOXES = S.boxes()


def walk(q0, R, tool, segs, station, step=0.003):
    """continuous-IK walk; returns (worst study score, its evaluation, where) and the list of joint vectors."""
    qs, worst, qprev = [], (9.0, None, ""), q0
    for nm, a, b_, seed in segs:
        q = q0 if seed == "q0" else qprev
        n = int(np.linalg.norm(b_ - a) / step) + 2
        for s in np.linspace(0, 1, n):
            qn = study.follow(q, a + (b_ - a) * s, R, MOUNT, tool)
            if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                return None, qs
            q = qn
            qs.append(q)
            e = study.evaluate(q, MOUNT, tool, station)
            sc = study.score(e)
            if sc < worst[0]:
                worst = (sc, e, f"{nm} {s * np.linalg.norm(b_ - a) * 1e3:.0f} mm")
        qprev = q
    return worst, qs


def segs_fork(p, d, A, L, slot=False, th=0.0):
    u = np.array([math.cos((d + th) * D2R), math.sin((d + th) * D2R), 0])
    rel = p - [0, 0, .003]
    if slot:
        return [("approach", p, p + [0, 0, .0015] - L * u, "q0"), ("release", p, rel, "q0"),
                ("retreat", rel, rel - L * u, "prev"), ("lift", rel - L * u, rel - L * u + [0, 0, .05], "prev")]
    return [("approach", p, p + [0, 0, A], "q0"), ("release", p, rel, "q0"),
            ("retreat", rel, rel - L * u, "prev"), ("lift", rel - L * u, rel - L * u + [0, 0, A], "prev")]


def best_walk(p, R, tool, segs, station):
    best = (None, [])
    for q0 in study.solve_pose(p, R, MOUNT, tool, study.MAP, k=8)[:4]:
        w, qs = walk(q0, R, tool, segs, station)
        if w is not None and (best[0] is None or w[0] > best[0][0]):
            best = (w, qs)
    return best


def enc_dist(qs, tool, hood=E.HOOD_Z_BOTTOM_DECK, fp=None):
    """min distance [mm] from arm links + tool to each ENC body and to the real walls/roof along a path."""
    boxes = enc_boxes(hood, fp)
    out = {b.name: 9e3 for b in boxes}
    out["walls/roof"] = 9e3
    for q in qs:
        c = clearances(q, MOUNT, tool, boxes, WALLS_REAL, "none")
        for k, v in c.items():
            if k == "walls":
                out["walls/roof"] = min(out["walls/roof"], v * 1e3)
            elif k in out:
                out[k] = min(out[k], v * 1e3)
    return out


def paths():
    """(name, station, tool kind, point, rotation, segments, lid_open) for every target with its designed path."""
    res = []
    ox, oy = CP.STATION_XY
    p = np.array((ox * MM, oy * MM, CP.Z_S * MM))
    res.append(("CUR hotplate (design path)", "CUR", "fork", p, R_flange_fork(CP.HEADING),
                g["cur_segments"](p, CP.A_APPROACH * MM, CP.RETREAT_L * MM, CP.HEADING), True))
    p = np.array((.535, .728, .125))
    res.append(("CTS coater (design path)", "CTS", "fork", p, R_flange_fork(68.0),
                g["cur_segments"](p, .020, .060, 68.0, 4.0), False))
    p = np.array((X.HANDOFF[0] * MM, X.HANDOFF[1] * MM, X.HANDOFF[2] * MM))
    res.append(("WET spin-etch (195, 690)", "WET", "fork", p, R_flange_fork(X.PADDLE_HEADING_DEG),
                segs_fork(p, X.PADDLE_HEADING_DEG, X.APPROACH_DZ * MM, .130), False))
    for nm, d, L in (("WIO cassette slot 1", -109.5, .110), ("WIO cassette slot 9", -109.5, .110),
                     ("WIO prealigner", -81.9, .090)):
        t = [x for x in S.TARGETS if x["name"] == nm][0]
        p = np.array(t["p"])
        res.append((f"{nm} (retreat {L * 1e3:.0f})", "WIO", "fork", p, R_flange_fork(d),
                    segs_fork(p, d, t["A"], L, t["slot"]), False))
    for t in S.TARGETS:
        if t["station"] in ("CUR", "CTS", "WET", "WIO"):
            continue
        t = dict(t)
        if t["name"] == "RCK slot 5":
            t["p"] = (g["SLOT5_NEW"][0] * MM, g["SLOT5_NEW"][1] * MM, .200)
        if t["name"] == "RCK slot 4":
            t["p"] = (g["SLOT4_NEW"][0] * MM, g["SLOT4_NEW"][1] * MM, .200)
        res.append((t["name"], t["station"], t, None, None, None, False))
    return res


def run(with_enc):
    out = []
    for nm, st, kind, p, R, segs, lid in paths():
        use(lid, with_enc)
        if isinstance(kind, dict):          # ARM-INT target: its best pose and its own sequence
            t = kind
            b = study.best_pose(t, MOUNT)
            if b is None:
                out.append((nm, None, [], t["kind"]))
                continue
            s, q, d, R, e, _ = b
            seq = study.sequence(t, d)
            pt = np.array(t["p"])
            sg = [("approach", pt, seq["approach"], "q0")]
            if "release" in seq:
                sg += [("release", pt, seq["release"], "q0"), ("retreat", seq["release"], seq["retreat"], "prev")]
            w, qs = walk(q, R, study.TL[t["kind"]], sg, st)
            out.append((nm, w, qs, t["kind"]))
        else:
            w, qs = best_walk(p, R, study.TL[kind], segs, st)
            out.append((nm, w, qs, kind))
    return out


def f(e):
    return g["fmt"](e)


print("FRM-ENC calc R: arm clearance to the enclosure (ARM-INT model on main; station scene of PRs #50, #51, #53)")
print(f"  real walls x {E.X_IN0:.0f} / {E.X_IN1:.0f}, y {E.Y_IN0:.0f} / {E.Y_IN1:.0f}, roof {E.Z_ROOF:.0f} bench = "
      f"{E.Z_ROOF - Z0:.1f} above the deck (ARM-INT allocation: 40 / 960 / 40 / 810, {WALLS_ALLOC[4] * 1e3:.0f})")
for b in enc_boxes():
    print(f"  body {b.name:28s} x {b.lo[0] * 1e3:6.1f}-{b.hi[0] * 1e3:6.1f}  y {b.lo[1] * 1e3:6.1f}-{b.hi[1] * 1e3:6.1f}"
          f"  z(deck) {b.lo[2] * 1e3:6.1f}-{b.hi[2] * 1e3:6.1f}")

base = run(False)
enc = run(True)
print("\nR  every hand-off path: baseline (ARM-INT walls, no FRM-ENC bodies) vs with the enclosure")
print(f"  {'path':34s} {'base':>6s} {'+ENC':>6s}  {'nearest ENC body (mm)':38s} {'walls/roof':>10s}  worst point with the enclosure")
TR = {}
fails, worse = [], []
for (nm, wb, _, _), (_, we, qs, kind) in zip(base, enc):
    if we is None:
        print(f"  {nm:34s} no continuous IK path")
        fails.append(nm)
        continue
    d = enc_dist(qs, study.TL[kind])
    wall = d.pop("walls/roof")
    kn = min(d, key=d.get)
    TR[nm] = dict(enc_min=round(d[kn], 1), body=kn, wall=round(wall, 1), score=round(we[0], 3))
    sb = "-" if wb is None else f"{wb[0]:6.2f}"
    ok = d[kn] >= 20 and wall >= 30
    if not ok:
        fails.append(nm)
    if wb is not None and we[0] < 0 <= wb[0]:
        worse.append(nm)
    print(f"  {nm:34s} {sb:>6s} {we[0]:6.2f}  {kn:28s} {d[kn]:8.1f}  {wall:10.1f}  {'ok ' if ok else 'FAIL'} "
          f"{we[2]}: {f(we[1])}")
print(f"\n  enclosure rule (ENC bodies >= 20 mm, walls/roof >= 30 mm) failures: {fails or 'none'}")
print(f"  paths that pass without the enclosure and fail with it: {worse or 'none'}")
print("  (paths with a negative score in both columns fail an ARM-INT rule on a station body; they are the stations' "
      "open items, listed in CUR-HOT / WET-EXH, not enclosure findings)")

print(f"\nH  CUR plume canopy x {E.HOOD['x0']:.0f}-{E.HOOD['x1']:.0f}, y {E.HOOD['y0']:.0f}-{E.HOOD['y1']:.0f}: lowest skirt height that keeps >= 20 mm to every path")
for hb in (420.0, 500.0, 560.0, 600.0, 640.0, 680.0):
    m = 9e3
    who = ""
    for nm, we, qs, kind in enc:
        if we is None:
            continue
        d = enc_dist(qs, study.TL[kind], hb)["ENC CUR hood"]
        if d < m:
            m, who = d, nm
    tag = "  <- design" if hb == E.HOOD_Z_BOTTOM_DECK else ""
    print(f"  hood bottom {hb:5.0f} above the deck (bench {hb + Z0:6.1f}): min {m:6.1f} mm ({who}) "
          f"{'pass' if m >= 20 else 'FAIL'}{tag}")

print("\nP  park pose and highest arm point")
QP = np.array(json.loads((ARM / "data/park.json").read_text())["q_deg"]) * D2R
use(False, True)
from arm_model import world_points  # noqa: E402
zmax = max(float(np.max(w[:, 2] + r)) for _, w, r in world_points(QP, MOUNT, study.TL["fork"]))
zpath = 0.0
for nm, we, qs, kind in enc:
    for q in qs[::3]:
        zpath = max(zpath, max(float(np.max(w[:, 2] + r)) for _, w, r in world_points(q, MOUNT, study.TL[kind])))
c = clearances(QP, MOUNT, study.TL["fork"], enc_boxes(), WALLS_REAL, "none")
print(f"  parked arm top {zmax * 1e3:.0f} mm above the deck; highest point on any path {zpath * 1e3:.0f} mm; roof panel "
      f"{E.Z_ROOF - Z0:.1f}, top rails / FFU filter underside {E.Z_TOP0 - Z0:.1f} -> roof clearance "
      f"{(E.Z_TOP0 - Z0) - zpath * 1e3:.0f} mm (R10 >= 30; ICD-10 >= 686 roof: {E.Z_ROOF - Z0:.0f} >= 686 pass)")
print(f"  park pose: nearest ENC body {min((v, k) for k, v in c.items() if k.startswith('ENC'))[1]} "
      f"{min(v for k, v in c.items() if k.startswith('ENC')) * 1e3:.0f} mm; walls {c['walls'] * 1e3:.0f} mm")
(HERE / "enc_arm_check_traces.json").write_text(json.dumps(TR, indent=1))
print("\n  per-path minima written to enc_arm_check_traces.json")
