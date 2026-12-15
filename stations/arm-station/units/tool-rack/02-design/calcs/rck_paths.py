"""ARM-RCK pick / place path walker on the ARM-INT model (used by rck_layout.py and rck_arm_check.py).

Path at a slot (ICD-04 4.6, ARM-ATC design 7): approach with the empty master from T + 60 mm down to T (2 mm steps),
then lift 60 mm with the tool coupled; a place is the same path backwards. Continuous IK (no joint jump > 15 deg per
step), the best of 4 IK seeds.

Clearance rules (ARM-RCK-R11):
  * study.evaluate on the FRM-ENC scene without ARM-INT's RCK box: joint margin >= 10 deg, >= 20 mm to other stations,
    >= 30 mm to the walls, sigma_min >= 0.10;
  * arm links (link1..link6) to every rack body (all cradles, all parked tools) >= 10 mm (own station rule);
  * master + carried tool to the OTHER slots' cradles and parked tools >= 10 mm (its own cradle is the intended contact).
"""
import math

import numpy as np
from scipy.spatial import cKDTree

import rck_model as M
import rck_params as P

AM, study, MOUNT, GA = M.AM, M.study, M.MOUNT, M.GA
MM = 1e-3
L = P.ATC.L_ATC
_TOOLS = GA["make_tools"](L)
MASTER = _TOOLS["T"]                       # ARM-ATC master with the 5 deg wedge, TCP = interface T
T_TCP = MASTER.t_tcp
_a, _Rft = GA["wedge_frame"](P.ATC.WEDGE_DEG)


def fm_to_tool_flange(pts_fm):
    """Fm (mm) -> flange frame (m) through the ARM-ATC wedge, as atc_arm_check.make_tools does."""
    pf = np.column_stack([pts_fm[:, 0], -pts_fm[:, 1], L - pts_fm[:, 2]]) * MM
    return (_Rft @ (pf - np.array([0, 0, L * MM])).T).T + (L * MM) * _a


def carried(cls):
    pts = M.parked_tool_fm(cls)
    return AM.Tool(f"master+{cls}", T_TCP, np.vstack([MASTER.pts, fm_to_tool_flange(pts)]), M.RAD * MM)


CARRIED = {"D": carried("D"), "F": carried("F")}


class Rack:
    """KD-trees of the rack bodies for one layout."""

    def __init__(self, clouds):
        self.c = clouds
        self.all = cKDTree(np.vstack([np.vstack([v["tool"], v["cradle"]]) for v in clouds.values()]))
        self.others = {}
        for k in clouds:
            o = [np.vstack([v["tool"], v["cradle"]]) for j, v in clouds.items() if j != k]
            self.others[k] = cKDTree(np.vstack(o)) if o else None

    def arm_to_rack(self, q, tool):
        """(links -> all rack bodies, tool body -> nothing) in mm; links only."""
        wp = AM.world_points(q, MOUNT, tool)
        best = 9e9
        for n, w, r in wp:
            if n.endswith("-body"):
                continue
            d, _ = self.all.query(w / MM, k=1)
            best = min(best, float(np.min(d - r / MM)) - M.RAD)
        return best

    def tool_to_others(self, q, tool, k):
        f = AM.flange(q, MOUNT)
        w = ((f[:3, :3] @ tool.pts.T).T + f[:3, 3]) / MM
        d, _ = self.others[k].query(w, k=1)
        return float(np.min(d)) - tool.rad / MM - M.RAD

    def all_to_rack(self, q, tool):
        """everything (links + tool) to every rack body: the rule for the OTHER stations' paths (>= 20 mm)."""
        wp = AM.world_points(q, MOUNT, tool)
        best = 9e9
        for n, w, r in wp:
            d, _ = self.all.query(w / MM, k=1)
            best = min(best, float(np.min(d - r / MM)) - M.RAD)
        return best


def R_slot(yaw):
    return GA["R_T"](yaw)


def evaluate(q, tool, rack, k, station="RCK"):
    e = study.evaluate(q, MOUNT, tool, station)
    e["rack_arm"] = rack.arm_to_rack(q, tool)
    e["rack_tool"] = rack.tool_to_others(q, tool, k)
    sc = min(study.score(e), e["rack_arm"] / 10.0 - 1, e["rack_tool"] / P.CLR_TOOL_TOOL - 1)
    return sc, e


def line(p0, p1, step=0.002):
    n = max(2, int(np.linalg.norm(p1 - p0) / step) + 2)
    return [p0 + (p1 - p0) * s for s in np.linspace(0, 1, n)]


def slot_path(rack, k, A_mm=60.0, tag_trace=None, seeds=4):
    """walk the pick path at slot k; returns (score, eval, where, trace, q0, [(segment, q)]) or None."""
    v = rack.c[k]
    p = np.array([v["xy"][0] * MM, v["xy"][1] * MM, P.Z_T_CLS[v["cls"]] * MM])
    R = R_slot(v["yaw"])
    up = p + np.array([0, 0, A_mm * MM])
    segs = [("approach (empty master)", MASTER, line(up, p)), ("lift with the tool", CARRIED[v["cls"]], line(p, up))]
    best = None
    for q0 in study.solve_pose(up, R, MOUNT, MASTER, study.MAP, k=8)[:seeds]:
        q, worst, trace, ok, s_acc, qs = q0, (9.0, None, ""), [], True, 0.0, []
        for nm, tool, poses in segs:
            for i, pp in enumerate(poses):
                qn = study.follow(q, pp, R, MOUNT, tool)
                if qn is None or np.max(np.abs(qn - q)) > 15 * AM.D2R:
                    ok = False
                    break
                q = qn
                qs.append((nm, q.tolist()))
                sc, e = evaluate(q, tool, rack, k)
                trace.append((nm, round(s_acc + i * 2.0, 1), round(e["oth"] * 1e3, 1), round(e["rack_arm"], 1),
                              round(e["rack_tool"], 1), round(e["jm"] / AM.D2R, 1), round(e["wall"] * 1e3, 1),
                              str(e["worst"])))
                if sc < worst[0]:
                    worst = (sc, e, f"{nm} {i * 2.0:.0f} mm")
            if not ok:
                break
            s_acc += len(poses) * 2.0
        if ok and (best is None or worst[0] > best[0]):
            best = worst + (trace, q0, qs)
    return best


def fmt(e):
    return (f"jm {e['jm'] / AM.D2R:5.1f}, other {e['oth'] * 1e3:6.1f} ({e['worst']}), arm->rack {e['rack_arm']:6.1f}, "
            f"tool->other slots {e['rack_tool']:6.1f}, wall {e['wall'] * 1e3:6.1f}, smin {e['smin']:.3f}")
