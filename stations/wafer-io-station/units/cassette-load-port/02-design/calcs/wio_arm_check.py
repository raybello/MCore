#!/usr/bin/env python3
"""WIO hand-off check (WIO-CAS-R05/R06, WIO-PAL-R05/R06): every cassette-carrier slot and the prealigner, with the
designed ARM-WEE fork and the wafer as collision bodies, on the ARM-INT model, along the whole path (ICD-03 3.4 path
rule: straight-line steps of 3 mm with continuous IK; arm links and tool >= 20 mm from every other station,
>= 30 mm from the enclosure walls, arm links >= 10 mm from the station served, joint margin >= 10 deg, sigma_min >= 0.10).

Model (imported, not copied): the ARM-WEE check head (wee_arm_check.py up to its section H: ARM-INT URDF + 200 mm
riser, FRM-ENC scene with CUR-HOT, CTS-SPN, WET-EXH, rack, real walls/roof and enclosure bodies, ARM-ATC master with
wedge, the designed fork FORK_W / FORK_E). What this unit adds: the ARM-INT placeholder WIO boxes (cassette x 40-175,
prealigner x 190-290) are replaced by bodies sliced from this design's CAD (cas_cad.py, pal_cad.py): per z band, the
xy outline of the real parts tiled into 5 mm strips (axis-aligned boxes that cover the rotated parts; conservative).
WIO-CAS and WIO-PAL are one station (WIO, ICD-01 zone) as in ARM-INT; the tool's clearance to its own station is the
CAD check (cas_cad.py H, pal_cad.py H, BRepExtrema with DR-03 errors).

Sections
  V  every WIO path: carrier slots 1-5 (horizontal slot entry at Z_s + 2 with the wafer, release to Z_s - 3, retreat 90,
     lift 50) and the prealigner (A 30 vertical with the wafer, release, retreat 70, lift 30); small heading scans
  N  neighbours re-checked with the new WIO bodies: CUR hotplate design path, rack slot 5 fork couple/lift (ARM-WEE K)
     and the hanging fork in slot 5 (ARM-WEE K2)

    python3 wio_arm_check.py > wio_arm_check_output.txt      # ~10 min; run from this folder
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
WEEC = REPO / "stations/arm-station/units/wafer-end-effector/02-design/calcs"
CASC = HERE.parent / "cad"
PALC = REPO / "stations/wafer-io-station/units/prealigner/02-design/cad"
for p in (WEEC, HERE, CASC, PALC, REPO / "stations/wafer-io-station/units/prealigner/02-design/calcs"):
    sys.path.insert(0, str(p))

# ARM-WEE check head: definitions only (the file up to its section H)
src = (WEEC / "wee_arm_check.py").read_text().split("# ================================================================= H")[0]
gw = {"__file__": str(WEEC / "wee_arm_check.py"), "__name__": "wee_arm_check_head"}
exec(compile(src, "wee_arm_check_head", "exec"), gw)
AM, study, S, ge = gw["AM"], gw["study"], gw["S"], gw["ge"]
FORK_W, FORK_E, best, TRACES = gw["FORK_W"], gw["FORK_E"], gw["best"], gw["TRACES"]
MM, D2R = 1e-3, AM.D2R

import cas_params as CP  # noqa: E402
import pal_params as PP  # noqa: E402
import cas_cad as CC  # noqa: E402
import pal_cad as PC  # noqa: E402


# ---------------------------------------------------------------- WIO bodies from the CAD
def strips(parts, xy0, bands, w=5.0, station="WIO", tag=""):
    """parts: [(name, shape in its Fu)], xy0: Fu origin in the bench frame. For each z band (deck mm) the vertices of
    the parts that overlap it are tiled into strips of width w along x: one Box per strip, deck frame metres."""
    verts = []
    for n, s, _ in parts:
        sh = s.val() if hasattr(s, "val") else s
        vs, _ = sh.tessellate(0.5)
        a = np.array([(v.x + xy0[0], v.y + xy0[1], v.z) for v in vs])
        verts.append((n, a, a[:, 2].min(), a[:, 2].max()))          # exact vertex z extent (bbox adds tolerance)
    boxes = []
    for (z0, z1) in bands:
        pts = np.vstack([v[:, :2] for n, v, a, b in verts if b > z0 + 1e-6 and a < z1 - 1e-6] or [np.zeros((0, 2))])
        if not len(pts):
            continue
        x = pts[:, 0].min()
        while x < pts[:, 0].max():
            m = (pts[:, 0] >= x - 1e-6) & (pts[:, 0] <= x + w + 1e-6)
            if m.any():
                boxes.append(AM.Box(f"{tag} z{z0:.0f}-{z1:.0f} x{x:.0f}", (x * MM, pts[m, 1].min() * MM, z0 * MM),
                                    (min(x + w, pts[:, 0].max()) * MM, pts[m, 1].max() * MM, z1 * MM), station))
            x += w
    return boxes


CAS_PARTS = [p for p in CC.parts(with_wafers=True)]
PAL_PARTS = PC.parts(with_wafer=False)
WIO_BODIES = (strips(CAS_PARTS, CP.SEAT_XY, [(0, 9), (9, 150), (150, 170), (170, 200), (200, 235), (235, 254)],
                     tag="WIO-CAS")
              + strips(PAL_PARTS, PP.SEAT_XY, [(0, 17), (17, 146), (146, 161), (161, 184.5)], tag="WIO-PAL"))
print(f"WIO bodies: {len(WIO_BODIES)} boxes sliced from cas_cad.py / pal_cad.py (carrier with 5 wafers, bar parked)")


def use_wio(lid_open):
    ge["use"](lid_open, True)
    keep = [b for b in S.other_boxes() if b.station != "WIO"]
    bodies = keep + WIO_BODIES
    S.other_boxes = lambda: bodies
    study.BOXES = S.boxes()


def fmt(e):
    return (f"jm {e['jm'] / D2R:5.1f}, own {e['own'] * 1e3:6.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), "
            f"wall {e['wall'] * 1e3:6.1f}, smin {e['smin']:.3f}")


def line_of(r):
    if r is None:
        return "no continuous IK path"
    return f"{r[0]:6.2f} {'pass' if r[0] >= 0 else 'FAIL':4s}  {r[2]}: {fmt(r[1])}"


def slot_segs(p, d, L, lift):
    """carrier slot (ICD-03 3.4, slot seat): place = horizontal entry at Z_s + HOVER with the wafer, set down,
    release to Z_s - 3, retreat L at Z_s - 3, lift. Walked from the seat outward (reversible, IK seeded at the seat)."""
    u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
    h = p + [0, 0, CP.HOVER * MM]
    rel = p - [0, 0, CP.RELEASE * MM]
    return [("set down (wafer)", FORK_W, p, h, "q0"), ("entry (wafer)", FORK_W, h, h - L * u, "prev"),
            ("release", FORK_E, p, rel, "q0"), ("retreat", FORK_E, rel, rel - L * u, "prev"),
            ("lift", FORK_E, rel - L * u, rel - L * u + [0, 0, lift], "prev")]


def pal_segs(p, d, A, L):
    u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
    rel = p - [0, 0, PP.WP.RELEASE_DEPTH * MM] if hasattr(PP, "WP") else p - [0, 0, 3 * MM]
    return [("approach (wafer)", FORK_W, p, p + [0, 0, A], "q0"), ("release", FORK_E, p, rel, "q0"),
            ("retreat", FORK_E, rel, rel - L * u, "prev"), ("lift", FORK_E, rel - L * u, rel - L * u + [0, 0, A], "prev")]


SUMMARY = {}

# ================================================================= V
print("\nV  WIO paths, designed fork + wafer, 3 mm steps, continuous IK (score >= 0 meets every ARM-INT rule)")
print("  carrier (WIO-CAS) slots, seat (130, 120), heading -110, retreat 90, lift 50:")
for k in range(1, CP.N_SLOTS + 1):
    p = CP.seat_deck(k) * MM
    for hd in (-115.0, -110.0, -105.0):
        use_wio(False)
        r = best(p, AM.R_flange_fork(hd), slot_segs(p, hd, CP.RETREAT_L * MM, CP.LIFT_L * MM), "WIO",
                 tag=f"WIO-CAS slot {k}" if hd == CP.HEADING else None, seed_tool=FORK_W)
        print(f"    slot {k} z {CP.Z_S[k - 1]:.0f} heading {hd:6.1f}: {line_of(r)}", flush=True)
        if hd == CP.HEADING:
            SUMMARY[f"WIO-CAS slot {k}"] = None if r is None else dict(
                score=round(r[0], 3), other_mm=round(r[1]["oth"] * 1e3, 1), own_mm=round(r[1]["own"] * 1e3, 1),
                wall_mm=round(r[1]["wall"] * 1e3, 1), jm_deg=round(r[1]["jm"] / D2R, 1), where=r[2],
                worst=str(r[1]["worst"]))
print(f"  prealigner (WIO-PAL), seat ({PP.SEAT_XY[0]:.0f}, {PP.SEAT_XY[1]:.0f}, z {PP.Z_S:.0f}), A 30, lift 30:")
pp = np.array((PP.SEAT_XY[0] * MM, PP.SEAT_XY[1] * MM, PP.Z_S * MM))
for hd in (-80.0, -75.0, -70.0, -65.0):
    for L in (70.0, 90.0):
        use_wio(False)
        r = best(pp, AM.R_flange_fork(hd), pal_segs(pp, hd, PP.A_APPROACH * MM, L * MM), "WIO",
                 tag="WIO-PAL" if (hd == PP.HEADING and L == PP.RETREAT_L) else None, seed_tool=FORK_W)
        print(f"    heading {hd:6.1f} retreat {L:4.0f}: {line_of(r)}", flush=True)
        if hd == PP.HEADING and L == PP.RETREAT_L:
            SUMMARY["WIO-PAL"] = None if r is None else dict(
                score=round(r[0], 3), other_mm=round(r[1]["oth"] * 1e3, 1), own_mm=round(r[1]["own"] * 1e3, 1),
                wall_mm=round(r[1]["wall"] * 1e3, 1), jm_deg=round(r[1]["jm"] / D2R, 1), where=r[2],
                worst=str(r[1]["worst"]))
# the ARM-WEE proposal (240, 120) for reference
p240 = np.array((.240, .120, PP.Z_S * MM))
use_wio(False)
r = best(p240, AM.R_flange_fork(-75.0), pal_segs(p240, -75.0, .030, .070), "WIO", seed_tool=FORK_W)
print(f"    (reference: ARM-WEE proposal (240, 120), heading -75, retreat 70: {line_of(r)})")

# ================================================================= N
print("\nN  neighbours with the designed WIO bodies in the scene")
CASE = gw["CASE"]
nm = "CUR hotplate (design path, lid open)"
st, p, d, A, L, th, slot, lid = CASE[nm]
use_wio(lid)
r = best(p, AM.R_flange_fork(d), gw["fork_segs"](p, d, A, L, th, slot, FORK_W, FORK_E), st, seed_tool=FORK_W)
print(f"  {nm}: {line_of(r)}")
SUMMARY["CUR"] = None if r is None else dict(score=round(r[0], 3), other_mm=round(r[1]["oth"] * 1e3, 1),
                                             worst=str(r[1]["worst"]))
# rack slot 5 (ARM-WEE K): couple with the empty master, lift with the hanging fork, yaw 90
ga = gw["ga"]
SLOT5 = np.array((.275, .225, .200))
T_ONLY = ga["make_tools"](PP.WP.L_ATC)["T"]
FORK_R = gw["tool"]("fork (rack)", False, tcp=gw["T_TILT"])
use_wio(False)
up = SLOT5 + [0, 0, .060]
r = best(up, ga["R_T"](90), [("approach (empty master)", T_ONLY, up, SLOT5, "q0"),
                             ("lift with the fork", FORK_R, SLOT5, up, "prev")], "RCK", seed_tool=T_ONLY)
print(f"  RCK slot 5 couple + lift (yaw 90): {line_of(r)}")
SUMMARY["RCK slot 5"] = None if r is None else dict(score=round(r[0], 3), other_mm=round(r[1]["oth"] * 1e3, 1),
                                                    worst=str(r[1]["worst"]))
# hanging fork in slot 5 at yaw 90 (static): distance to the WIO bodies
gw["SLOT5"] = SLOT5
Rf = ga["R_T"](90)
flange_o = SLOT5 - Rf @ gw["T_TILT"]
fk = (Rf @ gw["fp_to_flange"](gw["fork_points_fp"](False)).T).T + flange_o
dw = min(AM.box_dist(fk, np.full(len(fk), gw["RAD"]), b) for b in WIO_BODIES) * 1e3
print(f"  hanging fork in rack slot 5 (yaw 90): {dw:.1f} mm to the nearest WIO body (rule >= 20)")
SUMMARY["RCK hang slot 5 to WIO"] = round(dw, 1)

(HERE / "wio_arm_check_traces.json").write_text(json.dumps({"traces": {k: v for k, v in TRACES.items()},
                                                             "summary": SUMMARY}, default=str))
print("\nReading: 'other' = arm links + master + fork (+ wafer) to the nearest other-station / enclosure body (rule >= 20);"
      " 'own' = arm links to the WIO bodies (rule >= 10); the fork and wafer to WIO are checked in the CAD (cas_cad.py H,"
      " pal_cad.py H). Traces in wio_arm_check_traces.json (img/render_wio.py).")
