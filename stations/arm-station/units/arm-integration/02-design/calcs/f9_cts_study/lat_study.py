import json, math, sys
import numpy as np
from mcore_orc import kinematics as K, poses as P
import fork_study as FS
from mcore_orc.twin.selfcol import SelfCheck
from mcore_orc.twin.validator import Twin
orig = K._make_fork
def make_with_lat(lat):
    def mk():
        t0 = orig()
        R = K.R_flange_fork(0.0)
        dt = R.T @ np.array([0, lat / 1000.0, 0])
        pts = t0.pts.copy(); pts[24:] += np.linspace(0, 1, len(pts) - 24)[:, None] * dt   # neck bends sideways toward the paddle
        return K.Tool("fork", t0.t_tcp + dt, pts, t0.rad)
    return mk
tw = Twin(); sc = SelfCheck(tw)
for spec in json.loads(sys.argv[1]):
    pitch, crank, lh, v, lat = spec
    FS.set_fork(pitch, crank, lh, v)
    K._make_fork = make_with_lat(lat); K.TOOLS["fork"] = K._make_fork(); K._make_fork = orig
    tw._build_moving(); P.wafer_path.cache_clear()
    res = {}
    for kind in ("place",):
        pl = FS.plan_with_seeds("CTS-SPN", kind)
        res[kind] = FS.eval_plan(tw, sc, pl, "CTS-SPN") if pl.ok else dict(error="no IK")
    print(json.dumps(dict(c=spec, r=res)), flush=True)
