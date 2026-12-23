#!/usr/bin/env python3
"""ELC-PWR arm clearance check (calc N, R21): the ARM-INT pose study (model on main) walked along every hand-off,
approach, release and retreat path in 2 mm steps, with ELC-PWR's bodies inside the cell added to the scene:

  * SF-13 detectors under the cell roof: B13 smoke (pwr_params.DET) and B18 heat (DET2, PM decision Q3);
    mounting allocated to FRM-ENC
  * wet-side e-stop box in the right cage band (pwr_params.ES2, MCORE-257; mounting allocated to FRM-ENC)

Everything else of ELC-PWR is under the deck (power enclosure, operator panel) or outside the cell; the arm cannot
reach below the deck top. Rule (ARM-INT study.py): arm links and tool >= 20 mm from other units' bodies; the park
pose keeps >= 79 mm to everything (ARM-INT-R06). The free-jog check (development mode, ADR-0019) uses ARM-INT's
joint-space sample map: can any reachable arm configuration put the flange near the detector?

Run from the repo root (numpy; ~3-6 min):
    python3 platform/electronics/units/power-safety/02-design/calcs/pwr_arm_check.py
Writes pwr_arm_check_output.txt and ../img/arm_clearance.png (if matplotlib is installed).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
ARM = REPO / "stations/arm-station/units/arm-integration/02-design/calcs"
sys.path.insert(0, str(ARM))
sys.path.insert(0, str(HERE))
import pwr_params as P  # noqa: E402
import scene as S  # noqa: E402
from arm_model import Box, D2R, Mount, box_dist, world_points, TOOLS  # noqa: E402

import study  # noqa: E402

OUT = []


def say(s=""):
    print(s)
    OUT.append(s)


MM = 1e-3
deck = P.DECK_TOP
def det_box(name, d):
    return Box(name, ((d["cx"] - d["d"] / 2) * MM, (d["cy"] - d["d"] / 2) * MM, (P.CEIL_ABOVE_DECK - d["h"]) * MM),
               ((d["cx"] + d["d"] / 2) * MM, (d["cy"] + d["d"] / 2) * MM, P.CEIL_ABOVE_DECK * MM), "ELC")


DET_BOX = det_box("ELC-PWR SF-13 B13 smoke", P.DET)
DET2_BOX = det_box("ELC-PWR SF-13 B18 heat", P.DET2)
ES2_BOX = Box("ELC-PWR wet-side e-stop", (P.ES2["x0"] * MM, (P.ES2["y0"] - 34.0) * MM, (P.ES2["z0"] - deck) * MM),
              (P.ES2["x1"] * MM, P.ES2["y1"] * MM, (P.ES2["z1"] - deck) * MM), "ELC")
ELC = [DET_BOX, DET2_BOX, ES2_BOX]

study.MAP = study.sample_map()
MOUNT = Mount(riser=S.RISER)
study.BOXES = S.boxes() + ELC


def elc_dist(q, tool):
    wp = world_points(q, MOUNT, tool)
    return {b.name: min(box_dist(w, r, b) for _, w, r in wp) for b in ELC}


def walk(t, q0, d, R):
    """ARM-INT's sequence for target t from the hand-off solution, 2 mm steps; returns per-body minima and the
    worst ARM-INT score along the path (or None on an IK jump)."""
    tool = study.TL[t["kind"]]
    p = np.array(t["p"])
    seq = study.sequence(t, d)
    segs = [("approach", p, seq["approach"], "q0")]
    if "release" in seq:
        segs += [("release", p, seq["release"], "q0"), ("retreat", seq["release"], seq["retreat"], "prev")]
    best = {b.name: (9.0, "") for b in ELC}
    pts = []
    q = q0
    for nm, a, b_, sd in segs:
        q = q0 if sd == "q0" else q
        n = int(np.linalg.norm(b_ - a) / .002) + 2
        for s in np.linspace(0, 1, n):
            qn = study.follow(q, a + (b_ - a) * s, R, MOUNT, tool)
            if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                return None, None, pts
            q = qn
            for k, v in elc_dist(q, tool).items():
                if v < best[k][0]:
                    best[k] = (v, f"{nm} {s * np.linalg.norm(b_ - a) * 1e3:.0f} mm")
            if s in (0.0, 1.0) or int(s * n) % 5 == 0:
                pts.append(np.concatenate([w for _, w, _ in world_points(q, MOUNT, tool)]))
    return best, q, pts


say("ELC-PWR calc N: arm clearance to ELC-PWR bodies inside the cell (ARM-INT pose study, model on main)")
for b in ELC:
    say(f"  body {b.name:28s} x {b.lo[0] / MM:6.1f}-{b.hi[0] / MM:6.1f}  y {b.lo[1] / MM:6.1f}-{b.hi[1] / MM:6.1f}  "
        f"z {b.lo[2] / MM:6.1f}-{b.hi[2] / MM:6.1f} above the deck")
say(f"  rule: >= {study.CLR_OTHER * 1e3:.0f} mm on every path (ARM-INT-R02 study rule), park >= 79 mm (ARM-INT-R06)")
say("")
say(f"  {'target':26s} {'heading':>7s}  {'smoke':>9s}  {'heat':>9s}  {'e-stop':>9s}  worst point")
allpts = []
glob = {b.name: (9.0, "") for b in ELC}
zmax = 0.0
n_ok = 0
for t in S.TARGETS:
    if t["name"] == "CTS hotplate":          # deleted by ADR-0021 (one hotplate)
        continue
    r = study.best_pose(t, MOUNT)
    if r is None:
        say(f"  {t['name']:26s} no IK solution (ARM-INT study result applies)")
        continue
    s, q, d, R, e, worst = r
    best, _, pts = walk(t, q, d, R)
    allpts += pts
    if best is None:
        say(f"  {t['name']:26s} {d:7.1f}  path has an IK jump in ARM-INT's straight sequence (ARM-INT's item); hand-off "
            f"pose only:")
        best = {k: (v, "hand-off") for k, v in elc_dist(q, study.TL[t['kind']]).items()}
    n_ok += 1
    for k, v in best.items():
        if v[0] < glob[k][0]:
            glob[k] = (v[0], f"{t['name']} {v[1]}")
    if pts:
        zmax = max(zmax, max(float(np.max(p[:, 2])) for p in pts))
    say(f"  {t['name']:26s} {d:7.1f}  {best[DET_BOX.name][0] * 1e3:7.1f} mm  {best[DET2_BOX.name][0] * 1e3:7.1f} mm  "
        f"{best[ES2_BOX.name][0] * 1e3:7.1f} mm  "
        f"{min(best.values())[1]}")

say("")
for k, (v, w) in glob.items():
    say(f"  minimum to {k}: {v * 1e3:.1f} mm at {w} -> {'PASS' if v >= study.CLR_OTHER else 'FAIL'} (rule 20 mm)")
say(f"  highest arm/tool point on any taught path: {zmax * 1e3:.0f} mm above the deck; detector underside at "
    f"{DET_BOX.lo[2] / MM:.0f} mm")

qp = np.array(json.loads((ARM / "data/park.json").read_text())["q_deg"]) * D2R   # ARM-INT seated park (MCORE-240)
dp = elc_dist(qp, TOOLS["fork"])
say(f"  park pose {np.round(qp / D2R, 1).tolist()} (ARM-INT calcs/data/park.json): smoke {dp[DET_BOX.name] * 1e3:.0f} mm, heat "
    f"{dp[DET2_BOX.name] * 1e3:.0f} mm, e-stop "
    f"{dp[ES2_BOX.name] * 1e3:.0f} mm -> {'PASS' if min(dp.values()) >= 0.079 else 'FAIL'} (>= 79 mm)")

# ---------------------------------------------------------------- free jog (development mode)
say("")
say("  Free jog (development mode, 250 mm/s, hold-to-run): can any configuration inside the soft limits reach them?")
Q, o, z = study.MAP
base_z = MOUNT.T()[2, 3]
bx, by = MOUNT.T()[0, 3], MOUNT.T()[1, 3]
r_flange = np.hypot(o[:, 0], o[:, 1])
z_flange = o[:, 2] + base_z
for b in ELC:
    cx, cy = (b.lo[0] + b.hi[0]) / 2, (b.lo[1] + b.hi[1]) / 2
    rc = math.hypot(cx - bx, cy - by)
    half = max(b.hi[0] - b.lo[0], b.hi[1] - b.lo[1]) / 2 + 0.060      # body half-size + wrist/tool radius allowance
    sel = (np.abs(r_flange - rc) <= half)
    zr = float(np.max(z_flange[sel])) if np.any(sel) else float("nan")
    zr_all = float(np.max(z_flange))
    reach_xy = rc - half <= float(np.max(r_flange))
    reachable = reach_xy and zr + 0.06 >= b.lo[2]
    x0w, x1w = S.WALLS[0], S.WALLS[1]        # left and right wall planes (MCORE-257 moved the e-stop to the right)
    behind_wall = b.hi[0] <= x0w or b.lo[0] >= x1w
    verdict = (f"outside the enclosure wall plane (x <= {x0w / MM:.0f} or x >= {x1w / MM:.0f}): the wall keep-out "
               "(30 mm, ARM-INT-R02) already stops a jog"
               if behind_wall else "REACHABLE in free jog -> needs a driver keep-out box" if reachable else "not reachable")
    say(f"  {b.name:28s} radius {rc * 1e3:5.0f} mm from the base axis; flange z range at that radius up to "
        f"{zr * 1e3:5.0f} mm (max anywhere {zr_all * 1e3:.0f}); body z {b.lo[2] / MM:.0f}-{b.hi[2] / MM:.0f}: {verdict}")
say("  -> recommendation: ARM-INT adds both detector boxes + 30 mm as keep-out boxes in safety.py (same mechanism as the "
    "enclosure walls), so a jog in development mode refuses the move (ARM_E05) before contact (intake to ARM-INT)")

# ---------------------------------------------------------------- Cat 1 stop distances along the paths
say("")
say("  Cat 1 stop vs clearance (R11): free speed 250 mm/s -> 28.1 mm stop (2 m/s²), 43.8 mm with a wafer (1 m/s²);"
    " corridor 20 mm/s -> 1.1 mm. Every ELC-PWR body minimum above is > 43.8 mm, so an e-stop anywhere on a taught "
    "path ends before an ELC-PWR body" if min(v for v, _ in glob.values()) > 0.0438 else
    "  Cat 1 stop: a body is within the 43.8 mm stop distance: see the table")

(HERE / "pwr_arm_check_output.txt").write_text("\n".join(OUT) + "\n")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    pts = np.concatenate(allpts) if allpts else np.zeros((0, 3))
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.6), dpi=130)
    for a, (i, j, lab) in zip(ax, ((0, 1, "top view (deck frame)"), (0, 2, "front view (X-Z, deck frame)"))):
        a.scatter(pts[:, i] * 1e3, pts[:, j] * 1e3, s=0.2, c="#7a8aa6", alpha=0.25, label="arm + tool points, all taught paths")
        for b, c in ((DET_BOX, "#d62728"), (DET2_BOX, "#9467bd"), (ES2_BOX, "#ff7f0e")):
            a.add_patch(Rectangle((b.lo[i] / MM, b.lo[j] / MM), (b.hi[i] - b.lo[i]) / MM, (b.hi[j] - b.lo[j]) / MM,
                                  fc=c, ec="k", alpha=0.8, label=b.name))
        for b in S.boxes():
            a.add_patch(Rectangle((b.lo[i] / MM, b.lo[j] / MM), (b.hi[i] - b.lo[i]) / MM, (b.hi[j] - b.lo[j]) / MM,
                                  fc="none", ec="#999", lw=0.6))
        a.set_title(lab)
        a.set_xlim(-20, 1020)
        a.set_ylim(-20, 870 if j == 1 else 850)
        a.set_aspect("equal")
        a.set_xlabel("x [mm]")
        a.set_ylabel(("y" if j == 1 else "z above deck") + " [mm]")
    ax[0].legend(loc="upper right", fontsize=7, markerscale=20)
    fig.suptitle(f"ELC-PWR calc N: arm on every ARM-INT path vs ELC-PWR bodies. Min: smoke "
                 f"{glob[DET_BOX.name][0] * 1e3:.0f} mm, heat {glob[DET2_BOX.name][0] * 1e3:.0f} mm, wet-side e-stop {glob[ES2_BOX.name][0] * 1e3:.0f} mm (rule 20 mm)",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE.parent / "img" / "arm_clearance.png")
except ImportError:
    pass
