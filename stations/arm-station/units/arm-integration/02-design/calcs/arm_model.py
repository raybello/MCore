"""reBot B601-DM kinematic model, bench scene and pose solver for ARM-INT (numpy only).

Imported by arm_calcs.py. Units: metres and radians inside, mm and degrees in printed output.
Deck frame D (ICD-01 1.1): origin front-left corner of the deck top, X right, Y back, Z up.

Arm source: Seeed-Projects/reBot-DevArm @ 99255f66f2667e8dd6cf914a09253947290d26e3,
Rebot_Arm_description/DM/urdf/ReBot_Arm_DM.urdf (joint origins, axes, limits copied below verbatim)
and DM/meshes/collision/*.STL (downsampled into data/b601dm_collision_points.csv).
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
D2R = math.pi / 180

# ---------------------------------------------------------------- URDF (verbatim)
# (origin xyz [m], origin rpy [rad], axis, (lower, upper) [rad], effort [N·m], velocity [rad/s])
URDF_JOINTS = [
    ((-8.416e-05, 0, 0.08465), (0, 0, 0), (0, 0, 1), (-2.8, 2.8), 27, 50),
    ((0.020084, 0.031625, 0.05555), (-1.5708, 0, 0), (0, 0, -1), (-3.14, 0.0), 27, 50),
    ((-0.264, 0, 0), (0, 0, 0), (0, 0, 1), (-3.14, 0.0), 27, 50),
    ((0.2426, -0.054, -0.001625), (0, 0, 0), (0, 0, 1), (-1.87, 1.57), 7, 200),
    ((0.078308, -0.0375, -0.03), (-1.5708, 0, 0), (0, 0, 1), (-1.57, 1.57), 7, 200),
    ((0.028008, 0, 0.04), (0, 1.5708, 0), (0, 0, 1), (-3.14, 3.14), 7, 200),
]
# link masses [kg] and CoM in the link frame [m] (URDF <inertial>), base_link .. link6
URDF_MASS = [0.8366, 0.1613, 1.3266, 0.8353, 0.5200, 0.3830, 0.3663]
URDF_COM = [
    (0.000113614552951627, -0.000616319527051323, 0.0236476372671394),
    None, (-0.13225622308888, -0.0030617036386309, -0.0308306967030205),
    (0.121040035791843, -0.0536211076627949, -0.0310137854608077),
    (0.0608200956293136, -0.0511711906613122, -0.030299458623927),
    (-0.00502802058982517, 1.73866206692364e-06, 0.0386233236326755),
    (3.76418727127126e-06, -0.000100908819946677, 0.0253308606425965),
]
LINK_NAMES = ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]
# Flange face on the link6 +Z axis. The link6 collision mesh ends at z = 0.053 m and the stock gripper
# body (gripper_base.stl in end_link) starts at z6 = 0.155 - 0.107 = 0.048 m: the face is taken at 0.053 m.
# UNVERIFIED until measured on the delivered arm (build stage).
FLANGE_Z6 = 0.053

SOFT_MARGIN = 5 * D2R  # soft limits sit 5 deg inside the URDF limits (R02); poses need >= 5 deg more


def _rpy(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


def _axang(axis, q):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(q) * k + (1 - math.cos(q)) * k @ k


def _T(r, p):
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = p
    return m


JOINT_FIXED = [_T(_rpy(*j[1]), np.array(j[0])) for j in URDF_JOINTS]
Q_LO = np.array([j[3][0] for j in URDF_JOINTS])
Q_HI = np.array([j[3][1] for j in URDF_JOINTS])


def load_points():
    pts: dict[str, list] = {n: [] for n in LINK_NAMES}
    with open(HERE / "data" / "b601dm_collision_points.csv") as f:
        rows = (r for r in f if not r.startswith("#"))
        for r in csv.DictReader(rows):
            pts[r["link"]].append((float(r["x"]), float(r["y"]), float(r["z"]), float(r["r_vox"])))
    return {k: np.array(v) for k, v in pts.items()}


LINK_PTS = load_points()


# ---------------------------------------------------------------- arm placement and tools
@dataclass
class Mount:
    x: float = 0.480      # ICD-01 / plan 3.1 arm base centre
    y: float = 0.400
    z: float = 0.00635    # FRM-BAS pedestal (6.35 mm plate on the deck top), riser added on top
    riser: float = 0.0
    yaw: float = 90 * D2R  # base +X (joint-1 zero) points at deck +Y

    def T(self):
        return _T(_axang((0, 0, 1), self.yaw), np.array([self.x, self.y, self.z + self.riser]))


ATC = 0.035  # flange face -> interface T (ARM-ATC adapter + master + 4 mm tool plate); allocation to ARM-ATC
ATC_R = 0.030  # master radius: <= Ø60 in its bottom 40 mm (PRS-DCK design PR #28, Q2)

# Wafer fork (ARM-WEE) geometry, allocation (requirements.md R11, design.md 4.3). The paddle stays level at every
# hand-off; the flange is pitched FORK_PITCH below horizontal and yawed FORK_CRANK from the paddle heading.
# The wafer centre (Fp origin, pad-top plane) lies FORK_LH ahead of the flange centre along the paddle heading
# and FORK_V below it.
FORK_PITCH = 30 * D2R
FORK_CRANK = -30 * D2R
FORK_LH, FORK_V = 0.170, 0.060

NOZZLE_L = 0.100  # docking tools: tool plate on top, changer comes down vertically (ICD-04 4.6, PRS-DCK)


@dataclass
class Tool:
    """Tool seen from the flange frame (z along the flange normal)."""
    name: str
    t_tcp: np.ndarray                  # TCP in the flange frame [m]
    pts: np.ndarray                    # collision points in the flange frame [m]
    rad: float                         # radius around each point [m]


def R_flange_fork(paddle_heading_deg, pitch=None, crank=None):
    """Flange orientation for a level paddle inserted along deck heading paddle_heading_deg."""
    pitch = FORK_PITCH if pitch is None else pitch
    crank = FORK_CRANK if crank is None else crank
    h = paddle_heading_deg * D2R + crank
    z = np.array([math.cos(pitch) * math.cos(h), math.cos(pitch) * math.sin(h), -math.sin(pitch)])
    x = np.array([math.sin(pitch) * math.cos(h), math.sin(pitch) * math.sin(h), math.cos(pitch)])
    return np.column_stack([x, np.cross(z, x), z])


def R_level(heading_deg):
    """Level flange (no pitch, no crank), flange x = deck +Z: used for the park pose."""
    return R_flange_fork(heading_deg, 0.0, 0.0)


def R_down(yaw_deg):
    """Flange pointing down (docking tools), flange x at deck heading yaw_deg."""
    x = np.array([math.cos(yaw_deg * D2R), math.sin(yaw_deg * D2R), 0.0])
    z = np.array([0, 0, -1.0])
    return np.column_stack([x, np.cross(z, x), z])


def make_fork(pitch=None, crank=None, lh=None, v=None):
    lh = FORK_LH if lh is None else lh
    v = FORK_V if v is None else v
    R = R_flange_fork(0.0, pitch, crank)
    u = np.array([1.0, 0, 0])
    t = R.T @ (lh * u - v * np.array([0, 0, 1.0]))
    # collision points: changer cylinder (axis 0..ATC), then the neck from interface T down to the paddle root
    # (44 mm behind the wafer centre, ICD-03 3.2) running level for its last 60 mm under the PRS dock pad
    pts = [np.array([ATC_R * math.cos(a), ATC_R * math.sin(a), zz])
           for zz in (0.0, ATC / 2, ATC) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    T = np.array([0, 0, ATC])
    root = t - R.T @ (0.044 * u)
    knee = root - R.T @ (0.060 * u)
    for s in np.linspace(0, 1, 6):
        pts.append(T + s * (knee - T))
        pts.append(knee + s * (root - knee))
    return Tool("fork", t, np.array(pts), 0.008)


def _cyl_pts(r, z0, z1):
    return np.array([[r * math.cos(a), r * math.sin(a), zz] for zz in np.linspace(z0, z1, 3)
                     for a in np.linspace(0, 2 * math.pi, 9)[:-1]])


TOOLS = {
    "fork": make_fork(),
    "T": Tool("T", np.array([0.0, 0.0, ATC]), _cyl_pts(ATC_R, 0, ATC), 0.002),
    "nozzle": Tool("nozzle", np.array([0.0, 0.0, ATC + NOZZLE_L]),
                   np.vstack([_cyl_pts(ATC_R, 0, ATC), _cyl_pts(0.02, ATC, ATC + NOZZLE_L - 0.01)]), 0.002),
}


def fk_frames(q, mount: Mount):
    m = mount.T()
    fr = [m.copy()]
    for jf, ax, qi in zip(JOINT_FIXED, (j[2] for j in URDF_JOINTS), q):
        m = m @ jf @ _T(_axang(ax, qi), np.zeros(3))
        fr.append(m.copy())
    return fr  # base, link1 .. link6


def flange(q, mount):
    f6 = fk_frames(q, mount)[-1]
    return f6 @ _T(np.eye(3), np.array([0, 0, FLANGE_Z6]))


def tcp(q, mount, tool: Tool):
    f = flange(q, mount)
    return f[:3, :3] @ tool.t_tcp + f[:3, 3], f[:3, :3]


# ---------------------------------------------------------------- targets
def _rot_err(Ra, Rb):
    r = Ra @ Rb.T
    c = max(-1.0, min(1.0, (np.trace(r) - 1) / 2))
    ang = math.acos(c)
    if ang < 1e-9:
        return np.zeros(3)
    w = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) / (2 * math.sin(ang))
    return w * ang


def ik(p_goal, R_goal, mount, tool, q0, iters=300):
    """Damped least squares on [position; orientation]; joints clamped to the soft limits."""
    q = np.clip(np.array(q0, float), Q_LO + SOFT_MARGIN, Q_HI - SOFT_MARGIN)
    lam = 0.02
    for _ in range(iters):
        fr = fk_frames(q, mount)
        f = fr[-1] @ _T(np.eye(3), np.array([0, 0, FLANGE_Z6]))
        R = f[:3, :3]
        p = R @ tool.t_tcp + f[:3, 3]
        e = np.concatenate([p_goal - p, 0.3 * _rot_err(R_goal, R)])
        if np.linalg.norm(e[:3]) < 1e-5 and np.linalg.norm(e[3:]) < 3e-5:
            return q, True
        J = np.zeros((6, 6))
        for i in range(6):  # geometric Jacobian: joint i rotates frame fr[i+1] about its own axis
            ax = fr[i + 1][:3, :3] @ np.array(URDF_JOINTS[i][2], float)
            J[:3, i] = np.cross(ax, p - fr[i + 1][:3, 3])
            J[3:, i] = 0.3 * ax
        dq = J.T @ np.linalg.solve(J @ J.T + lam ** 2 * np.eye(6), e)
        q = np.clip(q + np.clip(dq, -0.2, 0.2), Q_LO + SOFT_MARGIN, Q_HI - SOFT_MARGIN)
    p, R = tcp(q, mount, tool)
    ok = np.linalg.norm(p_goal - p) < 1e-4 and np.linalg.norm(_rot_err(R_goal, R)) < 1e-3
    return q, ok


def jac_pos(q, mount, tool):
    p, _ = tcp(q, mount, tool)
    J = np.zeros((3, 6))
    for i in range(6):
        dq = np.zeros(6)
        dq[i] = 1e-6
        J[:, i] = (tcp(q + dq, mount, tool)[0] - p) / 1e-6
    return J


# ---------------------------------------------------------------- scene
@dataclass
class Box:
    name: str
    lo: tuple
    hi: tuple
    station: str = ""


def world_points(q, mount, tool: Tool, links=range(1, 7)):
    """Arm link points (link1..link6 by default) and tool body corners in the deck frame, with margins."""
    fr = fk_frames(q, mount)
    out = []
    for i in links:
        P = LINK_PTS[LINK_NAMES[i]]
        w = (fr[i][:3, :3] @ P[:, :3].T).T + fr[i][:3, 3]
        out.append((LINK_NAMES[i], w, P[:, 3]))
    f = flange(q, mount)
    w = (f[:3, :3] @ tool.pts.T).T + f[:3, 3]
    out.append((f"{tool.name}-body", w, np.full(len(w), tool.rad)))
    return out


def box_dist(pts, rad, b: Box):
    lo, hi = np.array(b.lo), np.array(b.hi)
    d = np.maximum(np.maximum(lo - pts, 0), pts - hi)
    out = np.linalg.norm(d, axis=1)
    inside = np.all((pts > lo) & (pts < hi), axis=1)
    out = np.where(inside, -np.min(np.minimum(pts - lo, hi - pts), axis=1), out)
    return np.min(out - rad)


def clearances(q, mount, tool, boxes, walls, own_station=""):
    """min distance [m] from arm links to every box, from the tool body to every box of the OTHER stations
    (the tool's clearance to the station it serves belongs to ICD-02/ICD-03), to the enclosure walls/ceiling
    and to the deck. Negative = interference."""
    res = {}
    wp = world_points(q, mount, tool)
    for b in boxes:
        res[b.name] = min(box_dist(w, r, b) for n, w, r in wp
                          if not (b.station and b.station == own_station and "body" in n))
    allp = np.concatenate([w for _, w, _ in wp])
    allr = np.concatenate([r for _, _, r in wp])
    x0, x1, y0, y1, ztop = walls
    res["walls"] = float(np.min(np.minimum.reduce([allp[:, 0] - x0, x1 - allp[:, 0], allp[:, 1] - y0,
                                                   y1 - allp[:, 1], ztop - allp[:, 2]]) - allr))
    res["deck"] = float(np.min(allp[:, 2] - allr))
    return res


def gravity_torques(q, mount, tool_mass, tool_com_flange):
    """Static joint torques [N·m] from link masses (URDF) and a tool mass at a flange-frame point."""
    g = np.array([0, 0, -9.81])
    fr = fk_frames(q, mount)
    loads = []
    for i in range(2, 7):
        com = np.array(URDF_COM[i])
        loads.append((URDF_MASS[i], fr[i][:3, :3] @ com + fr[i][:3, 3]))
    f = flange(q, mount)
    loads.append((tool_mass, f[:3, :3] @ tool_com_flange + f[:3, 3]))
    tau = np.zeros(6)
    for j in range(6):
        fj = fr[j + 1]  # joint j rotates link j+1; its axis in the world
        ax = fj[:3, :3] @ np.array(URDF_JOINTS[j][2], float)
        o = fj[:3, 3]
        for k, (m, p) in enumerate(loads):
            if k + 2 >= j + 1 or k == len(loads) - 1:  # links after joint j, and the tool
                tau[j] += np.dot(np.cross(p - o, m * g), ax)
    return tau


def base_moment(q, mount, tool_mass, tool_com_flange):
    """Overturning moment about the base centre [N·m] from the whole arm (links 1-6) + tool, static."""
    fr = fk_frames(q, mount)
    c = mount.T()[:3, 3]
    M = np.zeros(3)
    for i in range(1, 7):
        com = np.array(URDF_COM[i]) if URDF_COM[i] is not None else np.zeros(3)
        p = fr[i][:3, :3] @ com + fr[i][:3, 3]
        M += np.cross(p - c, URDF_MASS[i] * np.array([0, 0, -9.81]))
    f = flange(q, mount)
    p = f[:3, :3] @ tool_com_flange + f[:3, 3]
    M += np.cross(p - c, tool_mass * np.array([0, 0, -9.81]))
    return float(np.hypot(M[0], M[1]))
