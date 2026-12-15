#!/usr/bin/env python3
"""ARM-RCK clearance to the WIO-CAS carrier of PR #66 (coordinator request, 2026-12-14): the parked rack and tools,
and the arm + master + tool along every rack pick path (joint angles from rck_arm_check_traces.json).

    python3 rck_wio_clearance.py > rck_wio_clearance_output.txt      # after rck_arm_check.py
"""
import json

import numpy as np

import rck_model as M
import rck_params as P
import rck_paths as RP

M.use_scene(False)
cas = [b for b in M.WIO_BOXES if b.name.startswith("WIO-CAS")]
pal = [b for b in M.WIO_BOXES if b.name.startswith("WIO-PAL")]
print(f"WIO bodies: {M.WIO_JSON['source']}")
cl = M.slot_clouds()
allp = np.vstack([np.vstack([v["tool"], v["cradle"]]) for v in cl.values()])
for nm, bx in (("WIO-CAS carrier", cas), ("WIO-PAL prealigner", pal)):
    print(f"  parked rack + tools to the {nm}: {min(M.box_dist_mm(allp, b) for b in bx):.1f} mm (rule >= 20)")
tr = json.loads((M.HERE / "rck_arm_check_traces.json").read_text())
for k, (nm, cls, xy, yaw) in P.SLOTS.items():
    d = {"cas": 9e9, "pal": 9e9}
    for seg, q in tr["q"][f"slot {k}"]:
        tool = RP.MASTER if seg.startswith("approach") else RP.CARRIED[cls]
        for n, w, r in M.AM.world_points(np.array(q), M.MOUNT, tool):
            d["cas"] = min(d["cas"], min(M.AM.box_dist(w, r, b) for b in cas) * 1e3)
            d["pal"] = min(d["pal"], min(M.AM.box_dist(w, r, b) for b in pal) * 1e3)
    print(f"  slot {k} {nm:9s} pick path (arm + master + tool): carrier {d['cas']:6.1f} mm, prealigner {d['pal']:6.1f} mm")
