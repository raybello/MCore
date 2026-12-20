"""reBot B601-DM kinematics for the arm driver, its simulator and the twin (SW-ORC-R01, R27).

A port of ARM-INT `02-design/calcs/arm_model.py` (Plane: MCORE-32): URDF joints, limits and the flange offset copied
verbatim from Seeed-Projects/reBot-DevArm @ 99255f66 (ReBot_Arm_DM.urdf), the mount (base at bench (480, 400) on the
200 mm riser, yaw 90°), the ARM-INT tool models (fork, changer, docking tool) and the damped-least-squares IK.
Units here: millimetres and degrees at the API, metres and radians inside (as ARM-INT). Collision points of the links
are read from the ARM-INT data file, so there is one source. Bench frame = deck frame + deck_top_z (186.18).
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .paths import arm_points

D2R = math.pi / 180
URDF_JOINTS = [
    ((-8.416e-05, 0, 0.08465), (0, 0, 0), (0, 0, 1), (-2.8, 2.8)),
    ((0.020084, 0.031625, 0.05555), (-1.5708, 0, 0), (0, 0, -1), (-3.14, 0.0)),
    ((-0.264, 0, 0), (0, 0, 0), (0, 0, 1), (-3.14, 0.0)),
    ((0.2426, -0.054, -0.001625), (0, 0, 0), (0, 0, 1), (-1.87, 1.57)),
    ((0.078308, -0.0375, -0.03), (-1.5708, 0, 0), (0, 0, 1), (-1.57, 1.57)),
    ((0.028008, 0, 0.04), (0, 1.5708, 0), (0, 0, 1), (-3.14, 3.14)),
]
LINK_NAMES = ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]
FLANGE_Z6 = 0.053
SOFT_MARGIN = 5 * D2R
Q_LO = np.array([j[3][0] for j in URDF_JOINTS])
Q_HI = np.array([j[3][1] for j in URDF_JOINTS])
DECK_TOP_Z = 0.18618  # bench z of the deck top (placements.yaml bench.deck_top_z)
PARK_DEG = (-147.5, -80.0, -30.0, -8.0, -8.0, -90.0)  # ARM-INT-R06: seated on the park cradle (ARM-INT design 6.2, MCORE-240)
# Fixed park exit / entry leg (PM decisions 2026-12-15/16): the cradle's fixed final leg, a straight joint move
# park <-> PARK_EXIT_DEG (both seats lifted 15 mm, ARM-INT calcs/data/park.json preseat_deg), run at <= 20 mm/s; every
# transit is planned to and from PARK_EXIT_DEG, never into the cradle (SW-ORC-R37 cradle approach zone, 5 mm).
PARK_EXIT_DELTA = (0.0, 3.828, -1.241, 3.659, 0.0, 0.0)
PARK_EXIT_DEG = tuple(a + b for a, b in zip(PARK_DEG, PARK_EXIT_DELTA))
# Transit hub (ARM-INT MCORE-240): the planner's mid-point between stations and the hold pose with a wafer. It was the
# park exit before the cradle; the cradle pre-seat is at the front right of the deck, a poor hub. Clear in every tool
# state on the strict twin (joint margin 30 deg).
HUB_DEG = (0.0, -70.0, -35.0, 60.0, 0.0, 0.0)
# Wafer transit hub (MCORE-266 Step 0b, owner paddle tilt bound 2026-12-19): the paddle is tilted 65 deg at HUB_DEG, so
# with a wafer on the fork transits pass and hold here instead: paddle level (tilt 0.0 deg); smallest clearance
# margin 27.96 mm (strict twin, exact meshes: link6 to the fork neck 32.96 mm, self rule 5 mm; every pair the twin
# reports as a lower bound lies above it; wafer_hub.json exact_margin; the GPU evaluator's 8.76 mm there is its lower
# bound, link4 to the fork neck, not refined); joint margin 30.5 deg, sigma_min 0.128 m/rad
# (twin-native/bench/wafer_hub.py, wafer_hub.json: the hub's TCP + (-50, +100, +100) mm, paddle heading 180 deg).
# ARM-INT reviews the pose (PM review in the Step 0b PR).
HUB_WAFER_DEG = (-23.921, -91.366, -41.676, 29.918, -59.447, -77.978)


def hub(wafer: bool) -> list[float]:
    """The planner's mid-point between stations: the wafer hub (paddle level) while a wafer is on the fork."""
    return list(HUB_WAFER_DEG if wafer else HUB_DEG)


def park_hold(wafer: bool) -> list[float]:
    """Where an exit "to park" ends: park, or the wafer hub while a wafer is on the fork (the arm does not seat
    in the cradle with a wafer on the fork; kept from PM decision 2026-12-15; level paddle since MCORE-266)."""
    return list(HUB_WAFER_DEG if wafer else PARK_DEG)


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


@dataclass
class Mount:
    x: float = 0.480
    y: float = 0.400
    z: float = 0.00635
    riser: float = 0.200
    yaw: float = 90 * D2R

    def T(self):  # in the deck frame (ARM-INT); add DECK_TOP_Z for the bench frame
        return _T(_axang((0, 0, 1), self.yaw), np.array([self.x, self.y, self.z + self.riser]))


MOUNT = Mount()
_MOUNT_T = MOUNT.T()
_JOINT_Z_SIGN = tuple(int(j[2][2]) for j in URDF_JOINTS)  # every URDF joint axis is (0, 0, +1) or (0, 0, -1)
_FLANGE_T = _T(np.eye(3), np.array([0.0, 0.0, FLANGE_Z6]))
ATC, ATC_R = 0.035, 0.030
FORK_PITCH, FORK_CRANK, FORK_LH, FORK_V = 30 * D2R, -30 * D2R, 0.170, 0.060
NOZZLE_L = 0.100


@dataclass
class Tool:
    name: str
    t_tcp: np.ndarray
    pts: np.ndarray
    rad: np.ndarray | float
    R: np.ndarray | None = None  # flange -> tool frame (the 5° ATC wedge); None = identity


def R_flange_fork(heading_deg, pitch=FORK_PITCH, crank=FORK_CRANK):
    h = heading_deg * D2R + crank
    z = np.array([math.cos(pitch) * math.cos(h), math.cos(pitch) * math.sin(h), -math.sin(pitch)])
    x = np.array([math.sin(pitch) * math.cos(h), math.sin(pitch) * math.sin(h), math.cos(pitch)])
    return np.column_stack([x, np.cross(z, x), z])


# ARM-WEE paddle frame Fp (pad top: x across the tines, y along them toward the root, z up off the pads) at the
# hand-off flange orientation R_flange_fork(0), where the paddle is level at heading 0 (tests/test_fork_geometry.py).
# The paddle is rigid on the flange, so Fp = R_flange @ R_FLANGE_PADDLE in every pose (MCORE-266 Step 0b: before, the
# twin placed the wafer and the tine boxes level at the TCP, which is Fp only in the hand-off orientation).
PADDLE_RP0 = np.column_stack([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])


def R_down(yaw_deg):
    x = np.array([math.cos(yaw_deg * D2R), math.sin(yaw_deg * D2R), 0.0])
    z = np.array([0, 0, -1.0])
    return np.column_stack([x, np.cross(z, x), z])


R_FLANGE_PADDLE = R_flange_fork(0.0).T @ PADDLE_RP0


def _cyl_pts(r, z0, z1):
    return np.array([[r * math.cos(a), r * math.sin(a), zz] for zz in np.linspace(z0, z1, 3)
                     for a in np.linspace(0, 2 * math.pi, 9)[:-1]])


def _make_fork() -> Tool:
    R = R_flange_fork(0.0)
    u = np.array([1.0, 0, 0])
    t = R.T @ (FORK_LH * u - FORK_V * np.array([0, 0, 1.0]))
    pts = [np.array([ATC_R * math.cos(a), ATC_R * math.sin(a), zz])
           for zz in (0.0, ATC / 2, ATC) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    rad = [0.008] * len(pts)
    T = np.array([0, 0, ATC])
    root = t - R.T @ (0.044 * u)
    knee = root - R.T @ (0.060 * u)
    for s in np.linspace(0, 1, 6):
        pts.append(T + s * (knee - T))
        pts.append(knee + s * (root - knee))
        rad += [0.004, 0.004]  # neck and root: point radius 4 mm, as the WET-BNC path check (2.75 mm over the paddle)
    return Tool("fork", t, np.array(pts), np.array(rad))


WEDGE_DEG = 5.0  # ARM-ATC atc_params.WEDGE_DEG (PM review Q7, MCORE-181): master axis 5° from the flange normal


def wedge_frame(deg: float = WEDGE_DEG):
    """ARM-ATC calcs/atc_arm_check.py wedge_frame(): master axis a and the tool frame in flange coordinates."""
    t = math.radians(deg)
    a = np.array([math.sin(t), 0.0, math.cos(t)])
    x0 = np.cross([0, 1.0, 0], a)
    x0 /= np.linalg.norm(x0)
    return a, np.column_stack([x0, np.cross(a, x0), a])


def fork_fm_to_flange() -> np.ndarray:
    """4x4 (mm) from the ARM-WEE fork frame Fm (ARM-ATC interface T: origin on the master axis in the tool-plate pad
    plane, +Z toward the flange, +X = tool x of the 5 deg wedge frame; ARM-WEE wee_params.py) to the flange frame.
    T sits ATC (35 mm) along the master axis a from the flange-face centre (ARM-ATC atc_params L_ATC). Composed with
    the ARM-WEE paddle frame this is wee_params.fp_from_fm(); tests/test_fork_geometry.py checks it against that file."""
    a, Rft = wedge_frame()
    x0 = Rft[:, 0]
    m = np.eye(4)
    m[:3, :3] = np.column_stack([x0, np.cross(-a, x0), -a])
    m[:3, 3] = ATC * 1000.0 * a
    return m


def _wedged(name: str, tcp_len: float, pts: np.ndarray, rad: float) -> Tool:
    a, Rft = wedge_frame()
    tilted = (Rft @ (pts - np.array([0, 0, ATC])).T).T + ATC * a
    return Tool(name, tcp_len * a, tilted, rad, Rft)


TOOLS = {
    "fork": _make_fork(),
    "none": _wedged("none", ATC, _cyl_pts(ATC_R, 0, ATC), 0.004),
    "docking": _wedged("docking", ATC + NOZZLE_L,
                       np.vstack([_cyl_pts(ATC_R, 0, ATC), _cyl_pts(0.02, ATC, ATC + NOZZLE_L - 0.01)]), 0.004),
}


def tool_model(name: str | None) -> Tool:
    if name == "fork":
        return TOOLS["fork"]
    if name in (None, "none"):
        return TOOLS["none"]
    return TOOLS["docking"]


def fk_frames(q, mount: Mount = MOUNT) -> list[np.ndarray]:
    m = _MOUNT_T if mount is MOUNT else mount.T()
    fr = [m.copy()]
    for jf, sgn, qi in zip(JOINT_FIXED, _JOINT_Z_SIGN, q):
        c = math.cos(qi)
        s = sgn * math.sin(qi)
        # m = m @ jf @ Rz(sgn * qi): rotate columns 0 and 1 of (m @ jf) in-place
        mf = m @ jf
        c0 = mf[:3, 0].copy()
        c1 = mf[:3, 1].copy()
        mf[:3, 0] = c0 * c + c1 * s
        mf[:3, 1] = -c0 * s + c1 * c
        m = mf
        fr.append(m)
    return fr


def flange_from_frames(fr: list[np.ndarray]) -> np.ndarray:
    f = fr[-1].copy()
    f[:3, 3] = f[:3, 3] + f[:3, 2] * FLANGE_Z6
    return f


def tcp_from_flange(f: np.ndarray, tool: Tool):
    R = f[:3, :3]
    return R @ tool.t_tcp + f[:3, 3], R


def flange(q, mount: Mount = MOUNT) -> np.ndarray:
    return flange_from_frames(fk_frames(q, mount))


def tcp(q, tool: Tool, mount: Mount = MOUNT):
    """TCP position and the FLANGE rotation (the tool frame is flange R @ tool.R)."""
    return tcp_from_flange(flange(q, mount), tool)


def tool_R(tool: Tool) -> np.ndarray:
    return np.eye(3) if tool.R is None else tool.R


def _rot_err(Ra, Rb):
    r = Ra @ Rb.T
    c = max(-1.0, min(1.0, (np.trace(r) - 1) / 2))
    ang = math.acos(c)
    if ang < 1e-9:
        return np.zeros(3)
    w = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) / (2 * math.sin(ang))
    return w * ang


def ik(p_goal, R_goal, tool: Tool, q0, mount: Mount = MOUNT, iters: int = 300):
    """ARM-INT damped least squares; joints clamped to the soft limits (5° inside the URDF limits)."""
    q = np.clip(np.array(q0, float), Q_LO + SOFT_MARGIN, Q_HI - SOFT_MARGIN)
    lam = 0.02
    for _ in range(iters):
        fr = fk_frames(q, mount)
        f = fr[-1] @ _T(np.eye(3), np.array([0, 0, FLANGE_Z6]))
        R = f[:3, :3]
        p = R @ tool.t_tcp + f[:3, 3]
        e = np.concatenate([p_goal - p, 0.3 * _rot_err(R_goal, R @ tool_R(tool))])
        if np.linalg.norm(e[:3]) < 1e-5 and np.linalg.norm(e[3:]) < 3e-5:
            return q, True
        J = np.zeros((6, 6))
        for i in range(6):
            ax = fr[i + 1][:3, :3] @ np.array(URDF_JOINTS[i][2], float)
            J[:3, i] = np.cross(ax, p - fr[i + 1][:3, 3])
            J[3:, i] = 0.3 * ax
        dq = J.T @ np.linalg.solve(J @ J.T + lam ** 2 * np.eye(6), e)
        q = np.clip(q + np.clip(dq, -0.2, 0.2), Q_LO + SOFT_MARGIN, Q_HI - SOFT_MARGIN)
    p, R = tcp(q, tool, mount)
    return q, bool(np.linalg.norm(p_goal - p) < 1e-4 and np.linalg.norm(_rot_err(R_goal, R @ tool_R(tool))) < 1e-3)


def joint_margin_deg(q) -> float:
    """Smallest distance of any joint to its URDF limit, degrees (rule ≥ 10°, ICD-03 path rule)."""
    q = np.asarray(q)
    return float(np.min(np.minimum(q - Q_LO, Q_HI - q)) / D2R)


@lru_cache(maxsize=1)
def link_points() -> dict[str, np.ndarray]:
    pts: dict[str, list] = {n: [] for n in LINK_NAMES}
    with open(arm_points()) as f:
        rows = (r for r in f if not r.startswith("#"))
        for r in csv.DictReader(rows):
            pts[r["link"]].append((float(r["x"]), float(r["y"]), float(r["z"]), float(r["r_vox"])))
    return {k: np.array(v) for k, v in pts.items()}


def deg(q) -> list[float]:
    return [round(float(v) / D2R, 3) for v in q]


def rad(qdeg) -> np.ndarray:
    return np.array(qdeg, float) * D2R


def to_bench(p_deck_m) -> np.ndarray:
    """Deck-frame metres (ARM-INT) to bench-frame millimetres (placements.yaml)."""
    p = np.asarray(p_deck_m, float) * 1000.0
    return p + np.array([0.0, 0.0, DECK_TOP_Z * 1000.0])
