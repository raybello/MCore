"""Strict-twin transits around the CTS-SPN hand-off with the SW-ORC transit planner itself (Cell.plan_transit: the
direct joint move, else two legs through the park exit hub, each from the stored / lift-retract-swing candidates or
RRT-Connect, whole path re-checked) on the layout's strict twin (no exclusion). TV-1 order: PRS fiducial scan -> CTS
coat -> park -> CTS pick -> CUR soft bake. In a layout that moves CTS-SPN the CTS staging leg (a PM workaround for
the riser pocket, F11) is not used. Writes out/transits_<name>.json.   python transits.py <name>   (one per process)"""
import json, sys, time
import numpy as np
import candidates as C, lib
from mcore_orc import kinematics as K
from mcore_orc.cell import Cell
from mcore_orc.twin import exclusions as X
from mcore_orc.twin.validator import sample_path

name = sys.argv[1]
tw = C.build(C.LAYOUTS[name])
if name != "today":
    X._LEGS["park"] = [(list(K.PARK_DEG), list(K.PARK_EXIT_DEG))]
    X._LEGS["cts-stage"] = []
cell = Cell.__new__(Cell)
cell.twin, cell.transit_store, cell._motion_cache, cell.transit_store_dirty = tw, {}, {}, False
fork = K.tool_model("fork")

def tcp_len(path):
    pts = [K.tcp(K.rad(q), fork)[0] for q in sample_path(path, "fork", 4.0)]
    return float(sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])) * 1000)

pe = list(K.PARK_EXIT_DEG)
out = {"park_exit_pose": {}}
for w in (False, True):
    c = tw.check_pose(pe, "fork", w)
    out["park_exit_pose"][f"wafer={w}"] = dict(ok=c.ok, viol=[(v.a, v.b.split("|")[0], v.b_part[:24], v.distance_mm, v.rule_mm) for v in c.violations])
cts_pl = lib.eval_station(tw, "CTS-SPN", "place", None)["plan"]
cts_pk = lib.eval_station(tw, "CTS-SPN", "pick", None)["plan"]
prs_pk = lib.eval_station(tw, "PRS-CHK", "pick", None)["plan"]
cur_pl = lib.eval_station(tw, "CUR-HOT", "place", None)["plan"]
locs = dict(lib.TOOLS)
legs = {"PRS-CHK -> CTS-SPN (wafer)": (prs_pk.segments[-1].q[-1], cts_pl.segments[0].q[0], True, ("PRS", "CTS-SPN"), {"CTS-SPN": 1.0}),
        "CTS-SPN -> park (no wafer)": (cts_pl.segments[-1].q[-1], list(K.PARK_DEG), False, ("CTS-SPN",), {"CTS-SPN": 1.0}),
        "park -> CTS-SPN (no wafer)": (list(K.PARK_DEG), cts_pk.segments[0].q[0], False, ("CTS-SPN",), {"CTS-SPN": 1.0}),
        "CTS-SPN -> CUR-HOT (wafer)": (cts_pk.segments[-1].q[-1], cur_pl.segments[0].q[0], True, ("CTS-SPN", "CUR-HOT"), {"CTS-SPN": 1.0, "CUR-HOT": 1.0})}
for k, (a, b, w, own, lids) in legs.items():
    t = time.time()
    path, r = cell.plan_transit(list(a), list(b), "fork", w, locs, own, lids)
    rec = dict(ok=r.ok, status=r.status, n=len(path), tcp_mm=round(tcp_len([list(a)] + path)), s=round(time.time() - t, 1),
               worst=sorted([(v.a, v.b.split("|")[0], v.b_part[:24], v.distance_mm, v.rule_mm) for v in r.violations], key=lambda x: x[3] - x[4])[:4])
    out[k] = rec
    print(name, k, json.dumps(rec), flush=True)
json.dump(out, open(lib.OUT / f"transits_{name}.json", "w"), indent=1)
