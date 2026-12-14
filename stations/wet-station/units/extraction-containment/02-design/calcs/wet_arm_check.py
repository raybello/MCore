#!/usr/bin/env python3
"""WET-EXH arm clearance check (calc M): the merged CTS-SPN hand-off path study (PR #51, cts_arm_check.py) and
ARM-INT's WET hand-off, re-run with this unit's real arm-side bodies instead of ARM-INT's allocation box.

Bodies (bench frame, from exh_params.py): sub-enclosure x 0..X_ARM_OUT, y 550..850, z deck..deck+400; shutter
mechanism (guides, shutter, bracket, cylinder) as one box x X_ARM_OUT..X_MECH_MAX, y 557..786, z deck..deck+312.
Rule (ARM-INT study.py): arm links >= 20 mm from other stations' bodies along the whole path (2 mm steps,
continuous IK). Run from the repo root with the ARM-INT and CTS-SPN calcs on main (needs numpy, ~5 min):

    python3 stations/wet-station/units/extraction-containment/02-design/calcs/wet_arm_check.py > .../wet_arm_check_output.txt
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
CTS = REPO / "stations/coat-station/units/spin-coater/02-design/calcs"
ARM = REPO / "stations/arm-station/units/arm-integration/02-design/calcs"
sys.path.insert(0, str(ARM))
sys.path.insert(0, str(CTS))
sys.path.insert(0, str(HERE))
import exh_params as X  # noqa: E402
import scene as S  # noqa: E402
from arm_model import Box, R_flange_fork  # noqa: E402

ORIG = S.other_boxes
src = (CTS / "cts_arm_check.py").read_text().split('print("CTS-SPN hand-off check')[0]   # functions only
g = {"__file__": str(CTS / "cts_arm_check.py"), "__name__": "cts_arm_check_head"}
sys.argv = [sys.argv[0], str(ARM)]
exec(compile(src, "cts_arm_check_head", "exec"), g)
P, study, fmt, MOUNT = g["P"], g["study"], g["fmt"], g["MOUNT"]
ox, oy = P.STATION_XY
seat = np.array((ox * 1e-3, oy * 1e-3, P.Z_S * 1e-3))


def B(n, lo, hi):
    return Box(n, tuple(v / 1e3 for v in lo), tuple(v / 1e3 for v in hi), "WET")


def wet_bodies(x_wall, x_mech):
    return [B("WET sub-enclosure", (0, 550, 0), (x_wall, 850, X.H_SUB)),
            B("WET shutter mechanism", (x_wall, 557, 0), (x_mech, 786, 312))]


def dist(boxes, q, tool, station):
    saved = study.BOXES
    study.BOXES = boxes
    d = study.evaluate(q, MOUNT, tool, station)["oth"]
    study.BOXES = saved
    return d


def cts_walk(wetb):
    base = [b for b in ORIG() if not b.name.startswith("WET") and b.station != "CTS"]
    S.other_boxes = lambda: base + wetb + g["cts_boxes"](ox, oy, True)
    study.BOXES = S.boxes()
    R, tool = R_flange_fork(P.HEADING), study.TL["fork"]
    segs = g["cts_segments"](seat, P.A_APPROACH * 1e-3, P.RETREAT_L * 1e-3, P.HEADING, P.RETREAT_TH)
    best = None
    for q0 in study.solve_pose(seat, R, MOUNT, tool, study.MAP, k=8)[:4]:
        q, res, ok, worst = q0, {b.name: (9.0, "") for b in wetb}, True, 9.0
        for nm, a, b_, sd in segs:
            q = q0 if sd == "q0" else q
            n = int(np.linalg.norm(b_ - a) / .002) + 2
            for s in np.linspace(0, 1, n):
                qn = study.follow(q, a + (b_ - a) * s, R, MOUNT, tool)
                if qn is None or np.max(np.abs(qn - q)) > 15 * np.pi / 180:
                    ok = False
                    break
                q = qn
                worst = min(worst, study.score(study.evaluate(q, MOUNT, tool, "CTS")))
                for bx in wetb:
                    d = dist([bx], q, tool, "CTS")
                    if d < res[bx.name][0]:
                        res[bx.name] = (d, f"{nm} {s * np.linalg.norm(b_ - a) * 1e3:.0f} mm")
            if not ok:
                break
        if ok and (best is None or min(v[0] for v in res.values()) > best[0]):
            best = (min(v[0] for v in res.values()), res, worst)
    return best


print("WET-EXH calc M: arm clearance to the WET arm-side bodies (CTS-SPN path study, ARM-INT model on main)")
print(f"  CTS hand-off: seat ({ox:.0f}, {oy:.0f}, {P.Z_S:.0f}), heading {P.HEADING:.0f}, retreat {P.RETREAT_L:.0f} mm "
      f"turned {P.RETREAT_TH:.0f} deg (PR #51)")
cases = [("before: wall 300 + mechanism 300-319 (PR #50 first version)", 300.0, 319.0),
         (f"after: wall {X.X_ARM_OUT:.0f} + mechanism {X.X_ARM_OUT:.0f}-{X.X_MECH_MAX:.0f} (PM decision option (a))",
          X.X_ARM_OUT, X.X_MECH_MAX)]
for lab, xw, xm in cases:
    m, res, worst = cts_walk(wet_bodies(xw, xm))
    det = "; ".join(f"{n} {d * 1e3:.1f} mm at {w}" for n, (d, w) in res.items())
    print(f"  {lab}: min {m * 1e3:.1f} mm -> {'PASS' if m >= 0.020 else 'FAIL'} (rule 20 mm) | {det} | "
          f"path score {worst:.2f}")

print("\n  ARM-INT WET spin-etch hand-off with the WET-EXH bodies and the CTS-SPN bodies (lid closed)")
base = [b for b in ORIG() if not b.name.startswith("WET") and b.station != "CTS"]
for hx in (0.210, X.HANDOFF[0] / 1e3):
    S.other_boxes = lambda: base + wet_bodies(X.X_ARM_OUT, X.X_MECH_MAX) + g["cts_boxes"](ox, oy, False)
    study.BOXES = S.boxes()
    t = dict([t for t in S.TARGETS if t["name"] == "WET spin-etch"][0])
    t["p"] = (hx, X.HANDOFF[1] / 1e3, X.HANDOFF[2] / 1e3)
    s, q, d, R, e, _ = study.best_pose(t, MOUNT)
    w = g["generic_path"](t, q, d, R)
    print(f"  hand-off ({hx * 1e3:.0f}, {X.HANDOFF[1]:.0f}): heading {d:.1f}, end points {'pass' if s >= 0 else 'FAIL'} "
          f"({s:.2f}: {fmt(e)}); ARM-INT straight 130 mm retreat: "
          f"{'IK jump' if w is None else f'{w[0]:.2f} at {w[2]}: ' + fmt(w[1])}")
print("  -> the straight retreat is ARM-INT's; re-teaching it for >= 20 mm to the CTS lid and >= 10 deg joint margin "
      "is an ARM-INT build-stage item (intake), not a WET-EXH body clearance")
