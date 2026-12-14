"""Pose study core: a sampled joint-space map (q1 = 0) seeds a damped-least-squares IK for every target."""
import math

import numpy as np

import math

from arm_model import D2R, Q_HI, Q_LO, SOFT_MARGIN, TOOLS, R_down, R_flange_fork, clearances, ik, jac_pos
import scene as S

JM_MIN = 10 * D2R    # pose acceptance: >= 10 deg from the URDF limit (= 5 deg inside the soft limit)
CLR_OTHER = 0.020    # R02: >= 20 mm from every other station
CLR_OWN = 0.010      # inside the taught corridor of the station served (proposal)
CLR_WALL = 0.030     # R02: >= 30 mm inside the enclosure walls
SMIN_MIN = 0.10      # position-Jacobian smallest singular value [m/rad]: away from singularities
MAP = None           # set by the caller: sample_map()
BOXES = S.boxes()
from reach import fk_batch


def sample_map(n_batches=6, n=400000, seed=0):
    """Random joint vectors inside the soft limits with q1 = 0: flange origin and flange axis in the base frame."""
    rng = np.random.default_rng(seed)
    lo, hi = Q_LO + SOFT_MARGIN, Q_HI - SOFT_MARGIN
    Qs, Os, Zs = [], [], []
    for _ in range(n_batches):
        Q = rng.uniform(lo, hi, (n, 6))
        Q[:, 0] = 0
        o, z = fk_batch(Q)
        Qs.append(Q.astype(np.float32)); Os.append(o.astype(np.float32)); Zs.append(z.astype(np.float32))
    return np.concatenate(Qs), np.concatenate(Os), np.concatenate(Zs)


def seeds_for(f_goal, z_goal, smap, k=10):
    """Map samples whose flange (position, axis) matches the goal after a J1 rotation."""
    Q, o, z = smap
    az_t = math.atan2(f_goal[1], f_goal[0])
    r_t = math.hypot(f_goal[0], f_goal[1])
    az = np.arctan2(o[:, 1], o[:, 0])
    rot = az_t - az                                  # J1 rotation that brings the sample to the goal azimuth
    q1 = (Q[:, 0] + rot + np.pi) % (2 * np.pi) - np.pi
    c, s = np.cos(rot), np.sin(rot)
    zx, zy = c * z[:, 0] - s * z[:, 1], s * z[:, 0] + c * z[:, 1]
    dirc = zx * z_goal[0] + zy * z_goal[1] + z[:, 2] * z_goal[2]
    cost = (np.hypot(o[:, 0], o[:, 1]) - r_t) ** 2 + (o[:, 2] - f_goal[2]) ** 2 + 0.01 * (1 - dirc)
    cost = np.where(np.abs(q1) > Q_HI[0] - SOFT_MARGIN, 1e3, cost)
    idx = np.argpartition(cost, k)[:k]
    out = []
    for i in idx[np.argsort(cost[idx])]:
        q = Q[i].astype(float).copy()
        q[0] = q1[i]
        out.append(q)
    return out


def solve_pose(p, R, mount, tool, smap, k=10):
    Tb = np.linalg.inv(mount.T())
    f_goal = p - R @ tool.t_tcp
    fb = Tb[:3, :3] @ f_goal + Tb[:3, 3]
    zb = Tb[:3, :3] @ R[:, 2]
    sols = []
    for q0 in seeds_for(fb, zb, smap, k):
        q, ok = ik(p, R, mount, tool, q0, iters=200)
        if ok and not any(np.allclose(q, s, atol=0.05) for s in sols):
            sols.append(q)
    return sols


def joint_margin(q):
    return float(np.min(np.minimum(q - Q_LO, Q_HI - q)))


def sigma_min(q, mount, tool):
    return float(np.linalg.svd(jac_pos(q, mount, tool), compute_uv=False)[-1])


TL = {"fork": TOOLS["fork"], "T": TOOLS["T"], "nozzle": TOOLS["nozzle"]}


def orientations(t):
    az = S.heading(S.BASE_XY, t["p"])
    if t["kind"] == "fork":
        cands = [t["dir"]] if t["station"] == "PRS" else [az + d for d in range(-60, 61, 15)]
        return [(d, R_flange_fork(d)) for d in cands]
    return [(y, R_down(y)) for y in range(-180, 180, 30)]


def evaluate(q, mount, tool, station):
    c = clearances(q, mount, tool, BOXES, S.WALLS, station)
    own = min([v for k, v in c.items() if any(b.name == k and b.station == station for b in BOXES)] + [9.0])
    oth = min([v for k, v in c.items() if k not in ("walls", "deck")
               and not any(b.name == k and b.station == station for b in BOXES)] + [9.0])
    return dict(jm=joint_margin(q), own=own, oth=oth, wall=c["walls"], deck=c["deck"],
                smin=sigma_min(q, mount, tool), worst=min(c, key=c.get))


def score(e):
    return min(e["jm"] / JM_MIN, e["oth"] / CLR_OTHER, e["own"] / CLR_OWN, e["wall"] / CLR_WALL,
               e["smin"] / SMIN_MIN) - 1




def sequence(t, d):
    """Cartesian poses around a hand-off: approach, release, retreat (ICD-03 3.4 for wafers, ICD-02/04 for tools)."""
    p = np.array(t["p"])
    poses = {}
    if t["kind"] == "fork":
        u = np.array([math.cos(d * D2R), math.sin(d * D2R), 0])
        poses["approach"] = p + np.array([0, 0, .0015]) - .13 * u if t["slot"] else p + np.array([0, 0, t["A"]])
        poses["release"] = p - np.array([0, 0, .003])
        poses["retreat"] = p - np.array([0, 0, .003]) - .13 * u
    else:
        poses["approach"] = p + np.array([0, 0, t["A"]])
    return poses


def follow(q0, p, R, mount, tool):
    """IK for a neighbouring pose (approach, release, retreat) seeded from the hand-off solution."""
    q, ok = ik(p, R, mount, tool, q0, iters=300)
    return q if ok else None


def best_pose(t, mount, k=6, with_sequence=True, n_seq=4):
    """Best hand-off solution. The n_seq best hand-offs are re-scored on the worst of hand-off, approach, release
    and retreat (with_sequence). Returns (score, q, heading, R, hand-off evaluation, worst pose name)."""
    tool = TL[t["kind"]]
    p = np.array(t["p"])
    cands = []
    for d, R in orientations(t):
        for q in solve_pose(p, R, mount, tool, MAP, k=k)[:3]:
            e = evaluate(q, mount, tool, t["station"])
            cands.append((score(e), q, d, R, e, "hand-off"))
    if not cands:
        return None
    cands.sort(key=lambda c: -c[0])
    if not with_sequence:
        return cands[0]
    best = None
    for s, q, d, R, e, worst in cands[:n_seq]:
        for nm, pp in sequence(t, d).items():
            qq = follow(q, pp, R, mount, tool)
            ss = -9 if qq is None else score(evaluate(qq, mount, tool, t["station"]))
            if ss < s:
                s, worst = ss, nm
        if best is None or s > best[0]:
            best = (s, q, d, R, e, worst)
    return best


