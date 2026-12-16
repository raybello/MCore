"""Swept volume of the arm, fork and wafer on the CTS hand-off (best plan) for a seat / heading: points inside a
region of interest, grown by the rule, to size a keep-out (candidate B: the WET-EXH front-right corner)."""
import json, sys
import numpy as np
import lib
from mcore_orc.twin.validator import sample_path
args = json.loads(sys.argv[1])
tw = lib.make_twin()
res = {}
for x, y, h in args["cases"]:
    lib.place_unit(tw, "CTS-SPN", lib.cts_move(x, y, h)); lib.set_handoffs({"CTS-SPN": {"xy": [x, y], "heading": h}})
    allp = []
    for kind in ("place", "pick"):
        r = lib.eval_station(tw, "CTS-SPN", kind, None, coarse=True)
        pl = r["plan"]; prev = None
        for seg in pl.segments:
            for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0):
                for body, m in tw.placed_moving(q, "fork", seg.wafer):
                    w = body.local_verts @ m[:3, :3].T + m[:3, 3]
                    allp.append(np.column_stack([w, np.full(len(w), hash(body.name) % 1000)]))
            prev = seg.q[-1]
    P = np.vstack(allp)
    np.save(lib.OUT / f"swept_{x}_{y}_{h}.npy", P[:, :3].astype(np.float32))
    lo = np.array(args["roi_lo"]); hi = np.array(args["roi_hi"])
    inn = P[np.all((P[:, :3] >= lo) & (P[:, :3] <= hi), axis=1)]
    print(json.dumps(dict(case=[x, y, h], n=len(inn), s=lib.summary(r),
          xmin=float(P[:, 0].min()), ymin_in_roi=float(inn[:, 1].min()) if len(inn) else None,
          bbox_roi=[inn[:, :3].min(0).round(0).tolist(), inn[:, :3].max(0).round(0).tolist()] if len(inn) else None)), flush=True)
