import json, math, sys, itertools
import numpy as np
from mcore_orc import kinematics as K, poses as P
import fork_study as FS
from mcore_orc.twin.selfcol import SelfCheck
from mcore_orc.twin.validator import Twin
tw = Twin(); sc = SelfCheck(tw)
for yaw in [float(v) for v in sys.argv[1].split(",")]:
    K.MOUNT.yaw = math.radians(yaw)
    best = None
    for s in itertools.product((-120, -60, 0, 60, 120), (-140, -100, -60), (-100, -40), (-40, 40), (-60, 0, 60), (0,)):
        P.SEEDS["CTS-SPN"] = list(s); P.wafer_path.cache_clear()
        pl = P.wafer_path("CTS-SPN", "place")
        if not pl.ok: continue
        r = FS.eval_plan(tw, sc, pl, "CTS-SPN")
        key = min(r["self"] - 5, r["cell"])
        if best is None or key > best[0]: best = (key, list(s), [round(v) for v in pl.segments[1].q[0]], r)
    print(json.dumps(dict(yaw=yaw, best=best)), flush=True)
