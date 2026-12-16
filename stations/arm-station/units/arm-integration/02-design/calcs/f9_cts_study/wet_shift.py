import json, sys
import numpy as np
from mcore_orc import poses as P
from mcore_orc.twin.geometry import load_cell
from mcore_orc.twin.selfcol import SelfCheck
from mcore_orc.twin.validator import Twin
import fork_study as FS
H0 = P.handoffs()
for spec in json.loads(sys.argv[1]):
    hd, dx, dy = spec
    geo = load_cell()
    for p in geo.parts:
        if p.unit in ("WET-EXH", "WET-BNC"): p.verts = p.verts + [dx, dy, 0]
    tw = Twin(geo=geo); sc = SelfCheck(tw)
    h = dict(H0); h["CTS-SPN"] = dict(H0["CTS-SPN"], heading=hd); P.handoffs = lambda h=h: h; P.wafer_path.cache_clear()
    res = {k: (FS.eval_plan(tw, sc, pl, "CTS-SPN") if (pl := FS.plan_with_seeds("CTS-SPN", k)).ok else {"error": "no IK"}) for k in ("place", "pick")}
    print(json.dumps(dict(spec=spec, r=res)), flush=True)
