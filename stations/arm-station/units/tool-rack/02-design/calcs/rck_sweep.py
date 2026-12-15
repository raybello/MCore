#!/usr/bin/env python3
"""Swept volume of every other station's hand-off path (arm links + tool + wafer), without the rack, as a 4 mm voxel
point set: rck_layout.py keeps every rack candidate >= 20 mm from it (R11: other paths keep >= 20 mm from the rack).

Paths (the same as rck_arm_check.py E): the designed fork paths accepted at the ARM-WEE review (CUR, CTS, WET 166 deg /
60 mm, WIO-PAL (240, 120), WIO-CAS (130, 120) z 180 / 220, PRS chuck) and ARM-INT's own sequence for the PRS dock, the
feeders, the trays and the up-camera.

    python3 rck_sweep.py > rck_sweep_output.txt          # writes rck_sweep.npz (git-ignored); ~5 min
"""
import numpy as np

import rck_model as M

AM, study, MOUNT, W, GE = M.AM, M.study, M.MOUNT, M.W, M.GE
MM = 1e-3
PTS = []
LABELS = []
CUR_LAB = [0]


def grab(q, tl):
    for n, w, r in AM.world_points(q, MOUNT, tl):
        PTS.append(np.column_stack([w / MM, r / MM, np.full(len(w), CUR_LAB[0])]))
    return (9e9, "")


X, CP = W["X"], W["CP"]
fw, fe = W["FORK_W"], W["FORK_E"]
cases = [
    ("CUR hotplate (design path, lid open)", None),
    ("CTS coater (design path)", None),
    ("WET 166/60", ("WET", W["WET_P"], 166.0, X.APPROACH_DZ * MM, .060, 0.0, False, False)),
    ("WIO-PAL (255, 120) -70 (PR #66)", ("WIO", np.array((.255, .120, .160)), -70.0, .030, .070, 0.0, False, False)),
    *[(f"WIO-CAS (130, 120) z {z} -110 (PR #66)", ("WIO", np.array((.130, .120, z / 1e3)), -110.0, 0.0, .090, 0.0, True,
                                                   False)) for z in (180, 190, 200, 210, 220)],
    ("PRS chuck (A 15, retreat 130 along -Y)", None),
]
M.use_scene(False)
for nm, ov in cases:
    LABELS.append(nm)
    CUR_LAB[0] = len(LABELS) - 1
    n0 = len(PTS)
    st, p, d, A, L, th, slot, lid = W["CASE"][nm] if ov is None else ov
    GE["use"](lid, True)
    R = AM.R_flange_fork(d)
    segs = W["fork_segs"](p, d, A, L, th, slot, fw, fe)
    best, bq = None, None
    for q0 in study.solve_pose(p, R, MOUNT, fw, study.MAP, k=8)[:4]:     # the seed run_case would keep
        r = W["walk"](q0, R, segs, st)
        if r is not None and (best is None or r[0] > best[0]):
            best, bq = r, q0
    if bq is not None:
        W["walk"](bq, R, segs, st, extra=grab)                              # only the kept path is swept
    print(f"  {nm:40s} {'ok' if best else 'no path'}: {len(PTS) - n0} link/tool samples")
    M.use_scene(False)
for t in M.S.TARGETS:
    if t["station"] in ("RCK", "CUR", "CTS", "WET", "WIO") or t["kind"] == "fork":
        continue
    b = study.best_pose(t, MOUNT)
    if b is None:
        continue
    s, q, d, R, e, _ = b
    seq = study.sequence(t, d)
    pt = np.array(t["p"])
    w, qs = GE["walk"](q, R, study.TL[t["kind"]], [("approach", pt, seq["approach"], "q0")], t["station"])
    LABELS.append(t["name"])
    CUR_LAB[0] = len(LABELS) - 1
    for qq in qs:
        grab(qq, study.TL[t["kind"]])
    print(f"  {t['name']:40s} {len(qs)} poses")
allp = np.vstack(PTS)
# voxel-reduce at 4 mm keeping the largest radius per voxel
key = np.floor(allp[:, :3] / 4.0).astype(np.int64)
order = np.lexsort((-allp[:, 3], key[:, 2], key[:, 1], key[:, 0]))
k_sorted = key[order]
first = np.ones(len(order), bool)
first[1:] = np.any(k_sorted[1:] != k_sorted[:-1], axis=1)
red = allp[order][first]
red[:, 3] += 2.0 * np.sqrt(3)                 # + half the voxel diagonal: conservative
np.savez_compressed(M.HERE / "rck_sweep.npz", pts=red[:, :4])
np.savez_compressed(M.HERE / "rck_sweep_labelled.npz", pts=allp[::3], labels=np.array(LABELS))
print(f"swept volume: {len(allp)} samples -> {len(red)} voxels (4 mm), x {red[:, 0].min():.0f}..{red[:, 0].max():.0f}, "
      f"y {red[:, 1].min():.0f}..{red[:, 1].max():.0f}, z {red[:, 2].min():.0f}..{red[:, 2].max():.0f}")
