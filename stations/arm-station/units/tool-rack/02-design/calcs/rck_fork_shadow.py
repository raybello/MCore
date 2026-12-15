"""ARM-RCK: plan-view shadow of the parked ARM-WEE fork below the class F yoke top -> the RCK-M02 bore contour.

The rack pick is a straight vertical lift (rck_paths.py, 60 mm with the tool coupled), so every part of the fork that
sits below the yoke top face passes through the yoke's plan area on the way up. The yoke must therefore stay outside
the fork's plan-view shadow below its top face, not just clear of the seated fork (PM review 2026-12-15, slot 5: the
r 33 bore was clear seated, but the blade root behind the neck, r 33.2 ... 41.7 at 140 ... 222 deg, came up through it).

Method: the ARM-WEE export STEP (Fm = its own frame, PR #61 with the MCORE-203 2.0 mm vees) is clipped below
YOKE_TOP["F"], tessellated (0.05 mm), its triangles projected on XY and rasterised on a 0.25 mm grid (+0.15 mm pick
radius, conservative). For every 1 deg the outermost shadow radius inside r < 60 is taken, the max over +-1 deg (so the
polyline chord never cuts into the shadow), plus the stated radial gap YOKE_F_GAP. The bore is r 33 where the
shadow is lower. The result is checked exactly afterwards (BRep sweep of the lift, rck_cad.py check_slot5).

Run in the CAD venv (/Users/raybello/.venvs/mcore-cad): python3 rck_fork_shadow.py -> rck_fork_shadow.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(HERE))
import rck_params as P  # noqa: E402

WEE_STEP = REPO / "stations/arm-station/units/wafer-end-effector/02-design/cad/export/ARM-WEE.step"
GRID, PICK, R_MAX, SMOOTH = 0.25, 0.15, 60.0, 1


def shadow_points():
    import cadquery as cq
    from matplotlib.path import Path as MPath

    zt = P.YOKE_TOP["F"]
    clip = cq.Workplane("XY").box(400, 400, 300, centered=(True, True, False)).translate((0, 0, zt - 300)).val()
    xs = np.arange(-R_MAX - 2, R_MAX + 2, GRID) + GRID / 2
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    pts = np.column_stack([X.ravel(), Y.ravel()])
    occ = np.zeros(len(pts), bool)
    for so in cq.importers.importStep(str(WEE_STEP)).solids().vals():
        part = so.intersect(clip)
        if part.Volume() < 1e-6:
            continue
        vs, tris = part.tessellate(0.05, 0.2)
        V = np.array([(v.x, v.y) for v in vs])
        for t in tris:
            tri = V[list(t)]
            lo, hi = tri.min(0) - 2 * PICK, tri.max(0) + 2 * PICK
            m = (pts[:, 0] >= lo[0]) & (pts[:, 0] <= hi[0]) & (pts[:, 1] >= lo[1]) & (pts[:, 1] <= hi[1]) & ~occ
            if m.any():
                occ[np.where(m)[0][MPath(tri).contains_points(pts[m], radius=PICK)]] = True
    return pts[occ]


def rmax_per_deg(pts):
    r = np.hypot(pts[:, 0], pts[:, 1])
    a = np.floor(np.degrees(np.arctan2(pts[:, 1], pts[:, 0])) % 360).astype(int)
    out = np.zeros(360)
    m = r < R_MAX
    np.maximum.at(out, a[m], r[m] + GRID * math.sqrt(2) / 2)
    return out


def bore_contour(sh):
    """shadow r per deg, and the bore: the shadow dilated by YOKE_F_GAP in the plane (disc, 48 directions: also the
    tangential gap at steep edges), outermost r per deg, max over +-SMOOTH deg, never below the base bore."""
    u = np.array([(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    dil = np.vstack([sh] + [sh + P.YOKE_F_GAP * v for v in u])
    rmax, rdil = rmax_per_deg(sh), rmax_per_deg(dil)
    rs = np.array([max(rdil[(b + k) % 360] for k in range(-SMOOTH, SMOOTH + 1)) for b in range(360)])
    return rmax, np.maximum(P.YOKE_R["F"][0], rs)


if __name__ == "__main__":
    sh = shadow_points()
    rmax, bore = bore_contour(sh)
    out = {"source": "ARM-WEE export STEP (PR #61 + MCORE-203), clipped below YOKE_TOP[F] = %.2f" % P.YOKE_TOP["F"],
           "gap_mm": P.YOKE_F_GAP, "base_bore_mm": P.YOKE_R["F"][0],
           "shadow_rmax_mm": [round(float(v), 2) for v in rmax], "bore_r_mm": [round(float(v), 2) for v in bore]}
    (HERE / "rck_fork_shadow.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"fork shadow below the class F yoke top (z {P.YOKE_TOP['F']:.2f}), gap {P.YOKE_F_GAP} mm, base bore "
          f"r {P.YOKE_R['F'][0]}")
    print("deg  shadow r  bore r")
    for b in range(0, 360, 4):
        if bore[b] > P.YOKE_R["F"][0] or rmax[b] > 0:
            print(f"{b:4d}  {rmax[b]:7.2f}  {bore[b]:6.2f}")
    span = [b for b in range(360) if bore[b] > P.YOKE_R["F"][0]]
    print(f"bore above r {P.YOKE_R['F'][0]} over {len(span)} deg; max bore r {bore.max():.2f} at {int(bore.argmax())} deg")
    print("wrote rck_fork_shadow.json")
