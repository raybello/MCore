#!/usr/bin/env python3
"""WET-BNC hand-off path check (ICD-03 3.4 path rule, MCORE-150): the designed ARM-WEE fork and wafer on the ARM-INT
model in the FRM-ENC scene, at the WET-BNC seat (195, 690, Z_s 150), with this unit's real bodies.

Imported, not copied (definitions only, as WET-EXH calc M and CTS-SPN do):
  * ARM-WEE wee_arm_check.py head (PR #61): ARM-INT URDF + collision points + study rules, FRM-ENC scene (walls, CUR,
    CTS, WET-EXH wall + shutter mechanism, rack), ARM-ATC master, the designed fork (1,877 points, r 4 mm, with the
    wafer on the loaded segments), walk(), fork_segs(), opening_margin() to the shutter opening edges.
What this unit adds:
  * WET-BNC bodies as own-station boxes (arm links >= 10 mm, study.CLR_OWN): lid raised with its valve block, motor
    turret, lid cylinder group, station connector box and conduit on the cell side of the wall (other bodies of the
    WET station, rule >= 20 mm for arm links because they are outside the sub-enclosure);
  * fork/wafer clearance to the WET-BNC bodies (the tool is not checked against its own station by ARM-INT, ICD-03):
    bowl rim ring, raised lid (top plate, skirt, valve block), motor turret, cylinder group, chuck (only the tines,
    never the wafer underside on the seat). Rule: >= 3 mm fork to any body, >= 10 mm wafer/paddle to the raised lid
    (WET-BNC-R10). Point radius r 4 mm makes the paddle 2.75 mm thicker than it is: conservative.
  * the approach height A = 20 (this design) and A = 40 (ICD-03 proposal, which the reused CTS lid cannot clear).

    /Users/raybello/.venvs/mcore-cad/bin/python bnc_arm_check.py > bnc_arm_check_output.txt   # ~5-10 min
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
WEE = REPO / "stations/arm-station/units/wafer-end-effector/02-design/calcs"
sys.path.insert(0, str(HERE))
import bnc_params as P  # noqa: E402

src = (WEE / "wee_arm_check.py").read_text().split("# ================================================================= H")[0]
g = {"__file__": str(WEE / "wee_arm_check.py"), "__name__": "wee_arm_check_head"}
sys.argv = [sys.argv[0]]
exec(compile(src, "wee_arm_check_head", "exec"), g)
AM, study, ge, X = g["AM"], g["study"], g["ge"], g["X"]
FORK_W, FORK_E, MOUNT, best, fork_segs, RAD = (g[k] for k in (
    "FORK_W", "FORK_E", "MOUNT", "best", "fork_segs", "RAD"))
MM = 1e-3
WALL_X0 = X.X_ARM_OUT - X.T_WALL


def opening_margin(q, tl):
    """ARM-WEE wee_arm_check.py W (same function): fork/wafer points in the arm-side wall slab to the opening edges."""
    f = AM.flange(q, MOUNT)
    w = (f[:3, :3] @ tl.pts.T).T + f[:3, 3]
    m = (w[:, 0] > WALL_X0 * MM - RAD) & (w[:, 0] < X.X_ARM_OUT * MM + RAD)
    if not np.any(m):
        return (99.0, "nothing in the wall")
    ww = w[m] * 1e3
    d = np.minimum.reduce([ww[:, 1] - X.OPEN_Y[0], X.OPEN_Y[1] - ww[:, 1], ww[:, 2] - X.OPEN_Z[0], X.OPEN_Z[1] - ww[:, 2]])
    return (float(np.min(d)) - RAD * 1e3, "fork/wafer to the shutter opening edge")
cad = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())["parts"]
BX, BY = P.STATION_XY
C = P.C


def bench_box(name, lift=0.0, station="WET"):
    r = cad[name]
    return AM.Box(f"WET-BNC {name.split(' (')[0]}", ((r["xmin"] + BX) * MM, (r["ymin"] + BY) * MM, (r["zmin"] + lift) * MM),
                  ((r["xmax"] + BX) * MM, (r["ymax"] + BY) * MM, (r["zmax"] + lift) * MM), station)


LID = ("W07 lid", "W08 lid valve manifold block", "C30 air-operated PTFE diaphragm valves x5 (COTS, simplified)",
       "R-M08 lid arm (CTS-SPN, reused)")
OWN = [bench_box(n, P.LID_STROKE) for n in LID] + [
    bench_box("C02 guided cylinder 2xØ10 x 65 (CTS-SPN C02 family, COTS, simplified)"),
    bench_box("W20 drive pod (HDPE)")]
OUTSIDE = [bench_box("C22 station connector box, cell side (COTS, simplified)", station="WET-cell"),
           bench_box("C21 purge and harness conduit PP Ø26 (COTS, simplified)", station="WET-cell")]


def use_bnc():
    ge["use"](False, True)                       # FRM-ENC scene, CUR lid closed, enclosure bodies on
    study.BOXES = study.BOXES + OWN + OUTSIDE


# ---------------------------------------------------------------- fork/wafer to the WET-BNC bodies (analytic)
zs = P.Z_S
lu_r = P.LID_UNDERSIDE_Z + P.LID_STROKE
RINGS = {   # name: (r_in, r_out, z0, z1) about the spindle axis, Fw (mm)
    "bowl rim (+X side, under the paddle root)": (P.BOWL_ID / 2, P.BOWL_OD / 2, P.BOWL_FLOOR_Z[0], P.BOWL_RIM_Z),
    "raised lid skirt": (P.SKIRT_OD / 2 - P.SKIRT_WALL, P.SKIRT_OD / 2, P.SKIRT_BOT_Z + P.LID_STROKE, lu_r),
    "raised lid top + valve block": (0.0, C.LID_TOP_D / 2, lu_r, lu_r + 80.0),
    "chuck (tines only)": (0.0, C.CHUCK_D / 2, zs - C.CHUCK_T, zs),
}
r_t = cad["W20 drive pod (HDPE)"]
MX, MY = P.MOTOR_R * math.cos(math.radians(P.MOTOR_ANG)), P.MOTOR_R * math.sin(math.radians(P.MOTOR_ANG))
CYLS = {"motor turret": (MX, MY, P.POD_R_MOTOR, 0.0, P.TURRET_TOP)}
cx0, cy0 = C.CYL_XY
lu_c = P.LID_UNDERSIDE_Z
# oriented boxes in the CTS lid frame (turned by LID_ROT in Fw): cylinder body, rods + raised arm plate, lock, switch
BOXES_F = {"lid cylinder + lock + switch": [
    (cx0 - 15, cx0 + 15, cy0 - 21, cy0 + 21, 32.0, 137.0),
    (cx0 - 14, cx0 + 14, cy0 - 18, cy0 + 18, 137.0, lu_r + 8),
    (cx0 - 25, cx0 - 15, cy0 - 8, cy0 + 8, 100.0 + P.DZ, lu_c - 4)]}
CR, SR = math.cos(math.radians(-P.LID_ROT)), math.sin(math.radians(-P.LID_ROT))


def ring_d(p, ri, ro, z0, z1):
    r = np.hypot(p[:, 0], p[:, 1])
    dr = np.maximum(np.maximum(ri - r, r - ro), 0)
    dz = np.maximum(np.maximum(z0 - p[:, 2], p[:, 2] - z1), 0)
    return np.hypot(dr, dz)


def bnc_margin(q, tl):
    f = AM.flange(q, MOUNT)
    w = (f[:3, :3] @ tl.pts.T).T + f[:3, 3]
    p = w * 1e3 - np.array([BX, BY, 0.0])
    tines_only = np.linalg.norm(tl.pts - tl.t_tcp, axis=1) * 1e3 > 41.0    # wafer + pads near the TCP sit on the chuck
    res = {}
    for nm, (ri, ro, z0, z1) in RINGS.items():
        pp = p[tines_only] if nm.startswith("chuck") else p
        if nm.startswith("bowl"):
            pp = pp[pp[:, 0] > 0]                                              # +X half: the paddle side
        res[nm] = float(np.min(ring_d(pp, ri, ro, z0, z1))) - RAD * 1e3 if len(pp) else 99.0
    for nm, (cx, cy, rr, z0, z1) in CYLS.items():
        d = np.hypot(np.maximum(np.hypot(p[:, 0] - cx, p[:, 1] - cy) - rr, 0),
                     np.maximum(np.maximum(z0 - p[:, 2], p[:, 2] - z1), 0))
        res[nm] = float(np.min(d)) - RAD * 1e3
    qx, qy = p[:, 0] * CR - p[:, 1] * SR, p[:, 0] * SR + p[:, 1] * CR       # into the CTS lid frame
    for nm, bxs in BOXES_F.items():
        best_d = 9e9
        for (x0, x1, y0, y1, z0, z1) in bxs:
            dx = np.maximum(np.maximum(x0 - qx, qx - x1), 0)
            dy = np.maximum(np.maximum(y0 - qy, qy - y1), 0)
            dz = np.maximum(np.maximum(z0 - p[:, 2], p[:, 2] - z1), 0)
            best_d = min(best_d, float(np.min(np.sqrt(dx ** 2 + dy ** 2 + dz ** 2))))
        res[nm] = best_d - RAD * 1e3
    om = opening_margin(q, tl)[0]
    res["shutter opening edge"] = om
    k = min(res, key=res.get)
    return res[k], k, res


TRACK = {}


def extra(q, tl):
    m, k, res = bnc_margin(q, tl)
    for nm, v in res.items():
        TRACK[nm] = min(TRACK.get(nm, 99.0), v)
    return (m, k)


WET_P = np.array([BX * MM, BY * MM, zs * MM])
print("WET-BNC hand-off path check: designed ARM-WEE fork + wafer, ARM-INT model, FRM-ENC scene + WET-BNC bodies")
print(f"  seat ({BX:.0f}, {BY:.0f}, Z_s {zs:.0f}), heading {P.HEADING:.0f} deg, release to Z_s - 3, retreat "
      f"{P.RETREAT_L:.0f} mm, lift A; lid raised {P.LID_STROKE:.0f} mm (skirt bottom at Z_s + "
      f"{P.SKIRT_BOT_Z + P.LID_STROKE - zs:.1f}); 3 mm steps, continuous IK")
print(f"  rules: joint margin >= {study.JM_MIN / AM.D2R:.0f} deg, arm to other stations >= {study.CLR_OTHER * 1e3:.0f} mm, "
      f"to own station >= {study.CLR_OWN * 1e3:.0f} mm, walls >= {study.CLR_WALL * 1e3:.0f} mm, sigma_min >= "
      f"{study.SMIN_MIN}; fork/wafer to WET-BNC bodies >= 3 mm (to the raised lid >= 10 mm), opening edge >= 3 mm")
SUM = {}
for A, hd, L in ((P.A_APPROACH, P.HEADING, P.RETREAT_L), (P.A_ICD, P.HEADING, P.RETREAT_L),
                 (P.A_APPROACH, 163.0, P.RETREAT_L), (P.A_APPROACH, P.HEADING, 70.0)):
    use_bnc()
    TRACK.clear()
    R = AM.R_flange_fork(hd)
    r = best(WET_P, R, fork_segs(WET_P, hd, A * MM, L * MM, 0.0, False), "WET", extra=extra, seed_tool=FORK_W)
    TRACK.clear()
    tag = f"A {A:.0f}, heading {hd:.0f}, retreat {L:.0f}"
    if r is None:
        print(f"\n  {tag}: no continuous IK path")
        SUM[tag] = None
        continue
    best(WET_P, R, fork_segs(WET_P, hd, A * MM, L * MM, 0.0, False), "WET", extra=extra, seed_tool=FORK_W)
    sc, e, where, xm = r
    lid_ok = min(TRACK["raised lid skirt"], TRACK["raised lid top + valve block"]) >= 10.0
    other_ok = all(v >= 3.0 for v in TRACK.values())
    ok = sc >= 0 and lid_ok and other_ok
    print(f"\n  {tag}: arm score {sc:5.2f} at {where}: {g['fmt'](e)}")
    for nm, v in sorted(TRACK.items(), key=lambda kv: kv[1]):
        print(f"      fork/wafer to {nm:42s} {v:7.1f} mm")
    print(f"    -> {'PASS' if ok else 'FAIL'}")
    SUM[tag] = dict(score=round(float(sc), 3), jm_deg=round(e["jm"] / AM.D2R, 1), other_mm=round(e["oth"] * 1e3, 1),
                    own_mm=round(e["own"] * 1e3, 1), wall_mm=round(e["wall"] * 1e3, 1), worst=str(e["worst"]),
                    where=where, tool=dict((k, round(float(v), 1)) for k, v in TRACK.items()), passed=bool(ok))

# CTS-SPN path with the WET-BNC bodies on the cell side (conduit exit, connector box): >= 20 mm
use_bnc()
TRACK.clear()
R = AM.R_flange_fork(68.0)
seat = np.array((.535, .728, .125))
r = best(seat, R, fork_segs(seat, 68.0, .020, .060, 4.0, False), "CTS", seed_tool=FORK_W)
print(f"\n  CTS-SPN design path with the WET-BNC cell-side bodies: "
      + ("no IK" if r is None else f"score {r[0]:.2f} at {r[2]}: {g['fmt'](r[1])}"))
SUM["CTS-SPN path"] = None if r is None else dict(score=round(float(r[0]), 3), other_mm=round(float(r[1]["oth"]) * 1e3, 1),
                                                   worst=str(r[1]["worst"]))

# Design path including the horizontal entry through the shutter opening (143 mm at Z_s + A: until the wafer front edge is outside the wall), traced per 3 mm step
# for the full-cycle clearance plot (cad/bnc_cycle_gif.py). A pick is the same path backwards.
ENTRY = 0.143                 # wafer front edge reaches the arm-side wall outer face (x 285): (285 + 50 cos 14 - 195) / cos 14
use_bnc()
TRACK.clear()
R = AM.R_flange_fork(P.HEADING)
u = np.array([math.cos(math.radians(P.HEADING)), math.sin(math.radians(P.HEADING)), 0])
segs = fork_segs(WET_P, P.HEADING, P.A_APPROACH * MM, P.RETREAT_L * MM, 0.0, False)
top = WET_P + [0, 0, P.A_APPROACH * MM]
segs = [segs[0], ("entry (wafer)", FORK_W, top, top - ENTRY * u, "prev")] + segs[1:]
r = best(WET_P, R, segs, "WET", tag="design", extra=extra, seed_tool=FORK_W)
tool_full = dict((k, round(float(v), 1)) for k, v in TRACK.items())
if r is None:
    print("\n  design path with the 143 mm straight entry through the opening: no continuous IK path")
else:
    print(f"\n  design path with the 143 mm straight entry through the opening: score {r[0]:.2f} at {r[2]}: {g['fmt'](r[1])}")
    for nm, v in sorted(tool_full.items(), key=lambda kv: kv[1]):
        print(f"      fork/wafer to {nm:42s} {v:7.1f} mm")
SUM["design path with entry"] = None if r is None else dict(score=round(float(r[0]), 3),
                                                            jm_deg=round(float(r[1]["jm"]) / AM.D2R, 1),
                                                            other_mm=round(float(r[1]["oth"]) * 1e3, 1),
                                                            wall_mm=round(float(r[1]["wall"]) * 1e3, 1),
                                                            where=r[2], tool=tool_full)
tr = g["TRACES"].get("design", [])
(HERE / "bnc_arm_check_traces.json").write_text(json.dumps(
    [dict(seg=a, s_mm=b, other_mm=c, own_mm=d, jm_deg=e, wall_mm=f, worst=w) for a, b, c, d, e, f, w in tr]))
(HERE / "bnc_arm_check_summary.json").write_text(json.dumps(SUM, indent=1))
