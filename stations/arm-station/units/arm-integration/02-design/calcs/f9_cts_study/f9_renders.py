#!/usr/bin/env python3
"""F9 study renders (tools/render.py): the worst sample of the CTS hand-off for the current fork, for the best fork
variant (at its WET-BNC failure) and for the coater rotated +60 deg (at the PRS-MFR failure). Vendor B601-DM meshes,
the twin's tool bodies; bodies in a failing pair are red. Writes ../../img/f9_*.png."""
import json, math, sys
from pathlib import Path
import numpy as np
import trimesh
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(HERE))
import render as R  # noqa: E402
import fork_study as FS  # noqa: E402
import cts_move_study as MS  # noqa: E402
from mcore_orc import kinematics as K, poses as P  # noqa: E402
from mcore_orc.twin.selfcol import SelfCheck, link_poses_mm, LINKS, DATA  # noqa: E402
from mcore_orc.twin.validator import Twin, sample_path  # noqa: E402
Z = np.load(DATA)
MATS = R.Materials()
RED, AMB, GREY = (0.86, 0.15, 0.15), (0.96, 0.62, 0.10), (0.55, 0.60, 0.68)
OUT = HERE.parents[1] / "img"

def statics(tw):
    out = []
    for b in tw.static:
        if b.unit.startswith(("FRM-ENC", "ELC-")) or b.unit in tw.absent: continue
        m = tw.articulation_matrix(b.articulation, tw.articulation_values[b.articulation], b) if b.articulation else None
        v = b.verts if m is None else b.verts @ m[:3, :3].T + m[:3, 3]
        out.append(R.Mesh(name=b.key, vertices=v, faces=b.faces, look=MATS.resolve(b.unit, b.key)))
    return out

def worst_sample(tw, sc, pl, st):
    tw.sync_tools(FS.FORK)
    for k in tw.articulation_values: tw.set_articulation(k, 1.0 if k in FS.LID.get(st, ()) else 0.0)
    best, prev = None, None
    for seg in pl.segments:
        for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0):
            s = [p for p in sc.check(q, "fork", seg.wafer) if p.rule_mm > 0]
            c = tw.check_pose(q, "fork", seg.wafer, P.twin_station(st), "seat")
            cc = [p for p in c.min_by_pair if p.rule_mm > -1e8 and not FS.KNOWN(p)]
            ms = min(s, key=lambda p: p.distance_mm); mc = min(cc, key=lambda p: p.distance_mm - p.rule_mm)
            key = min(ms.distance_mm - 5, mc.distance_mm - mc.rule_mm)
            if best is None or key < best[0]: best = (key, q, seg.wafer, ms, mc)
        prev = seg.q[-1]
    return best

def arm_meshes(tw, q, wafer, red):
    P_ = link_poses_mm(q); out = []
    for ln in LINKS:
        v = Z[f"{ln}::v"] @ P_[ln][:3, :3].T + P_[ln][:3, 3]
        out.append(R.Mesh(name=ln, vertices=v, faces=Z[f"{ln}::f"], look=R.Look(colour=RED if ln in red else GREY)))
    for body, m in tw.placed_moving(q, "fork", wafer):
        if body.kind == "link": continue
        h = trimesh.convex.convex_hull(body.local_verts)
        out.append(R.Mesh(name=body.name, vertices=np.asarray(h.vertices) @ m[:3, :3].T + m[:3, 3], faces=np.asarray(h.faces),
                          look=R.Look(colour=RED if body.name in red else (0.85, 0.8, 0.3))))
    return out

def frame(tw, sc, pl, st, title):
    k, q, w, ms, mc = worst_sample(tw, sc, pl, st)
    red = {ms.a, ms.b_part} if ms.distance_mm < 5 else set()
    if mc.distance_mm < mc.rule_mm: red.add(mc.a)
    cap = (f"self {ms.distance_mm:.1f} mm ({ms.a}-{ms.b_part}, rule 5); cell {mc.distance_mm:.1f} mm "
           f"({mc.a} -> {mc.b} {mc.b_part[:20]}, rule {mc.rule_mm:.0f}); q {np.round(q, 0).tolist()}")
    M = statics(tw) + arm_meshes(tw, q, w, red)
    lo, hi = np.array([300.0, 300.0, 186.0]), np.array([800.0, 820.0, 760.0])
    ims = [R.render(M, R.Camera.named(v, (lo, hi)), size=(900, 700), title=f"{title} · {v}", caption=cap) for v in ("iso-back", "top")]
    return ims, cap

if __name__ == "__main__":
    tw = Twin(); sc = SelfCheck(tw); sheets = {}
    FS.set_fork(30, -30, 170, 60); tw._build_moving()
    pl = FS.plan_with_seeds("CTS-SPN", "place"); ims, cap = frame(tw, sc, pl, "CTS-SPN", "F9: CTS place, current fork (30, -30, 170, 60)")
    R.sheet(ims, cols=2).save(OUT / "f9_cts_current.png"); print("current:", cap)
    FS.set_fork(60, -75, 90, 140); tw._build_moving()
    pl = FS.plan_with_seeds("WET-BNC", "place"); ims, cap = frame(tw, sc, pl, "WET-BNC", "F9 (b): fork (60, -75, 90, 140) clears CTS; WET-BNC place")
    R.sheet(ims, cols=2).save(OUT / "f9_fork_variant_wet.png"); print("fork variant at WET:", cap)
    FS.set_fork(30, -30, 170, 60)
    h = dict(MS.H0); h["CTS-SPN"] = dict(MS.H0["CTS-SPN"], heading=MS.HD0 + 60); P.handoffs = lambda h=h: h; P.wafer_path.cache_clear()
    tw2 = MS.moved_twin(0, 0, 60, True); sc2 = SelfCheck(tw2)
    pl = FS.plan_with_seeds("CTS-SPN", "place"); ims, cap = frame(tw2, sc2, pl, "CTS-SPN", "F9 (a): coater +60 deg (heading 128), slot-5 cradle removed")
    R.sheet(ims, cols=2).save(OUT / "f9_cts_rot60.png"); print("coater +60:", cap)
