"""F9 study (a): move / rotate CTS-SPN (coater + lid, its hand-off seat and heading rotate with it) and re-check the
CTS hand-off on the vendor-mesh self check (5 mm) and the twin cell rules, swept at 4 mm / 1 deg."""
import json, math, sys, itertools
import numpy as np
from mcore_orc import kinematics as K, poses as P
from mcore_orc.twin.geometry import load_cell
from mcore_orc.twin.selfcol import SelfCheck
from mcore_orc.twin.validator import Twin
sys.path.insert(0, ".")
import fork_study as FS
H0 = P.handoffs()
X0, Y0, HD0 = 535.0, 728.0, 68.0
def moved_twin(dx, dy, rot, no_s5=False):
    geo = load_cell()
    if no_s5:
        geo.parts = [p for p in geo.parts if not (p.unit == 'ARM-RCK' and ' s5' in p.name)]
    a = math.radians(rot); c, s = math.cos(a), math.sin(a)
    for p in geo.parts:
        if p.unit == "CTS-SPN":
            q = p.verts - [X0, Y0, 0]
            p.verts = np.column_stack([c*q[:,0]-s*q[:,1] + X0 + dx, s*q[:,0]+c*q[:,1] + Y0 + dy, q[:,2]])
    return Twin(geo=geo)
if __name__ == "__main__":
    specs = json.loads(sys.argv[1])
    for spec in specs:
        dx, dy, rot = spec[:3]; no_s5 = len(spec) > 3 and spec[3]
        h = dict(H0); h["CTS-SPN"] = dict(H0["CTS-SPN"], xy=[X0 + dx, Y0 + dy], heading=HD0 + rot)
        P.handoffs = lambda h=h: h; P.wafer_path.cache_clear()
        tw = moved_twin(dx, dy, rot, no_s5); sc = SelfCheck(tw)
        res = {}
        for kind in ("place", "pick"):
            pl = FS.plan_with_seeds("CTS-SPN", kind)
            res[kind] = FS.eval_plan(tw, sc, pl, "CTS-SPN") if pl.ok else dict(error="no IK")
        ok = all("self" in r and r["self"] >= 5 and r["cell"] >= 0 and r["jm"] >= 10 for r in res.values())
        print(json.dumps(dict(move=spec, ok=ok, r=res)), flush=True)
