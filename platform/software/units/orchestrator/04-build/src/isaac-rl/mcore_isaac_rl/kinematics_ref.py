"""Authoritative reBot B601-DM, ARM-WEE fork, 100 mm wafer, and PRS tools kinematic/mass specs.

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)

Copied verbatim from:
- ``stations/arm-station/units/arm-integration/02-design/calcs/arm_model.py`` (URDF @ 99255f66)
- ``platform/software/units/orchestrator/02-design/orc/mcore_orc/kinematics.py``
- ``stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py`` & ``cad_report.json``
- ``stations/precision-station/units/tool-*/02-design/design.md``

All internal units are SI (metres, radians, kilograms, N·m). Frame D is the deck origin frame
(front-left corner of the deck top, X right, Y back, Z up; bench Z = deck Z + 0.18618 m).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .sources import thin_disk_inertia_kg_m2, wafer_mass_kg, wafer_thickness_m

D2R = math.pi / 180.0
R2D = 180.0 / math.pi

# Bench top -> deck top offset (placements.yaml bench.deck_top_z = 186.18 mm)
DECK_TOP_Z_M = 0.18618

# ------------------------------------------------------------------ reBot B601-DM URDF (verbatim)
@dataclass(frozen=True)
class UrdfJointSpec:
    """Single revolute joint definition from ReBot_Arm_DM.urdf."""

    name: str
    parent: str
    child: str
    origin_xyz: tuple[float, float, float]   # metres
    origin_rpy: tuple[float, float, float]   # radians (extrinsic XYZ / intrinsic ZYX)
    axis: tuple[float, float, float]
    lower_rad: float
    upper_rad: float
    effort_nm: float
    velocity_rad_s: float


URDF_JOINTS: tuple[UrdfJointSpec, ...] = (
    UrdfJointSpec(
        "joint1", "base_link", "link1",
        (-8.416e-05, 0.0, 0.08465), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -2.8, 2.8, 27.0, 50.0,
    ),
    UrdfJointSpec(
        "joint2", "link1", "link2",
        (0.020084, 0.031625, 0.05555), (-1.5708, 0.0, 0.0), (0.0, 0.0, -1.0), -3.14, 0.0, 27.0, 50.0,
    ),
    UrdfJointSpec(
        "joint3", "link2", "link3",
        (-0.264, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -3.14, 0.0, 27.0, 50.0,
    ),
    UrdfJointSpec(
        "joint4", "link3", "link4",
        (0.2426, -0.054, -0.001625), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -1.87, 1.57, 7.0, 200.0,
    ),
    UrdfJointSpec(
        "joint5", "link4", "link5",
        (0.078308, -0.0375, -0.03), (-1.5708, 0.0, 0.0), (0.0, 0.0, 1.0), -1.57, 1.57, 7.0, 200.0,
    ),
    UrdfJointSpec(
        "joint6", "link5", "link6",
        (0.028008, 0.0, 0.04), (0.0, 1.5708, 0.0), (0.0, 0.0, 1.0), -3.14, 3.14, 7.0, 200.0,
    ),
)

LINK_NAMES: tuple[str, ...] = ("base_link", "link1", "link2", "link3", "link4", "link5", "link6")

# Link masses [kg] and CoMs in link frame [m] from ReBot_Arm_DM.urdf <inertial> (arm_model.py)
URDF_MASS_KG: tuple[float, ...] = (0.8366, 0.1613, 1.3266, 0.8353, 0.5200, 0.3830, 0.3663)
URDF_COM_M: tuple[tuple[float, float, float], ...] = (
    (0.000113614552951627, -0.000616319527051323, 0.0236476372671394),
    (0.0, 0.0, 0.042),  # link1 CoM is None in URDF excerpt; symmetric collar midpoint along +Z
    (-0.13225622308888, -0.0030617036386309, -0.0308306967030205),
    (0.121040035791843, -0.0536211076627949, -0.0310137854608077),
    (0.0608200956293136, -0.0511711906613122, -0.030299458623927),
    (-0.00502802058982517, 1.73866206692364e-06, 0.0386233236326755),
    (3.76418727127126e-06, -0.000100908819946677, 0.0253308606425965),
)

FLANGE_Z6_M = 0.053
SOFT_MARGIN_RAD = 5.0 * D2R
Q_LO_RAD = np.array([j.lower_rad for j in URDF_JOINTS], dtype=float)
Q_HI_RAD = np.array([j.upper_rad for j in URDF_JOINTS], dtype=float)
Q_SOFT_LO_RAD = Q_LO_RAD + SOFT_MARGIN_RAD
Q_SOFT_HI_RAD = Q_HI_RAD - SOFT_MARGIN_RAD
EFFORT_LIMITS_NM = tuple(j.effort_nm for j in URDF_JOINTS)
VELOCITY_LIMITS_RAD_S = tuple(j.velocity_rad_s for j in URDF_JOINTS)

# Mount in Deck Frame D: bench (480, 400, 186.18 + 6.35 + 200.0 = 392.53 mm) -> deck (0.480, 0.400, 0.20635) m
MOUNT_X_M = 0.480
MOUNT_Y_M = 0.400
MOUNT_PEDESTAL_Z_M = 0.00635
MOUNT_RISER_Z_M = 0.200
MOUNT_DECK_POS_M = (MOUNT_X_M, MOUNT_Y_M, MOUNT_PEDESTAL_Z_M + MOUNT_RISER_Z_M)
MOUNT_YAW_RAD = 90.0 * D2R

PARK_DEG = (-147.5, -80.0, -30.0, -8.0, -8.0, -90.0)
HUB_DEG = (0.0, -70.0, -35.0, 60.0, 0.0, 0.0)

# ------------------------------------------------------------------ ARM-ATC + ARM-WEE fork specs
ATC_LENGTH_M = 0.035          # flange face -> interface T along 5 deg wedged master axis
ATC_WEDGE_DEG = 5.0           # ATC-M01 5 deg wedge tilt
ATC_MASTER_MASS_KG = 0.165    # ARM-ATC-R09 (design.md §79)

FORK_PITCH_DEG = 30.0         # arm_model.FORK_PITCH
FORK_CRANK_DEG = -30.0        # arm_model.FORK_CRANK
FORK_LH_M = 0.170             # wafer centre ahead of flange along paddle heading
FORK_V_M = 0.060              # wafer centre below flange
WEE_TOTAL_MASS_KG = 0.159     # ARM-WEE-R13 (incl. ATC-TP plate, 159 g)
WEE_CG_FM_M = (-0.0101, 0.0105, -0.0366)  # cad_report.json cg_fm [m]

# 3 ESD-PEEK vacuum pads in Fp [m] (wee_params.PADS, r = 48.5 mm, z = 0 pad-top plane)
WEE_PADS_FP_M: tuple[tuple[str, tuple[float, float, float]], ...] = (
    ("WEE-P01", (0.0455, 0.0168, 0.0)),
    ("WEE-P02", (-0.0455, 0.0168, 0.0)),
    ("WEE-P03", (0.0, -0.0485, 0.0)),
)


# ------------------------------------------------------------------ 100 mm Si wafer spec
# Mass and thickness are read from the ARM-WEE source (wee_params.py, ICD-03 3.1 C5), not copied here.
_WAFER_MASS = wafer_mass_kg()
_WAFER_T = wafer_thickness_m()


@dataclass(frozen=True)
class WaferSpec:
    """Physical parameters for the 100 mm oxidized silicon wafer (ICD-03 §3.1, MCORE-263).

    ``mass_kg`` (9.6 g) and ``thickness_m`` (0.525 mm) come from ``wee_params.WAFER_MASS_G`` / ``WAFER_T``
    (see :mod:`mcore_isaac_rl.sources`); the inertia is the thin-disk value for that mass.
    """

    diameter_m: float = 0.100
    thickness_m: float = _WAFER_T.value
    flat_dist_m: float = 0.04729
    mass_kg: float = _WAFER_MASS.value
    # Thin-disk principal moments about CoM: Ixx=Iyy=(1/4)mR^2, Izz=(1/2)mR^2
    inertia_diag_kg_m2: tuple[float, float, float] = thin_disk_inertia_kg_m2(_WAFER_MASS.value, 0.050)

    @property
    def radius_m(self) -> float:
        return 0.5 * self.diameter_m


WAFER_100MM = WaferSpec()


# ------------------------------------------------------------------ PRS tool physical specs
@dataclass(frozen=True)
class PrsToolSpec:
    """Authoritative mass and CG for each PRS exchangeable tool."""

    unit_id: str
    role: str
    mass_kg: float
    cg_local_m: tuple[float, float, float]
    default_slot: str
    source: str


PRS_TOOLS: tuple[PrsToolSpec, ...] = (
    PrsToolSpec(
        unit_id="PRS-T1S",
        role="scribe",
        mass_kg=0.1001,
        cg_local_m=(0.0, 0.0, 0.020),
        default_slot="DOCK",
        source="PRS-T1S-R09 (design.md: 100.1 g incl. plate/balls/screws)",
    ),
    PrsToolSpec(
        unit_id="PRS-T2P",
        role="probe",
        mass_kg=0.15077,
        cg_local_m=(0.00008, 0.03449, -0.01080),
        default_slot="RCK:2",
        source="PRS-T2P-R09 (design.md: 150.77 g, CG in Fm (+0.08, +34.49, -10.80) mm)",
    ),
    PrsToolSpec(
        unit_id="PRS-T3D",
        role="dispense",
        mass_kg=0.16633,
        cg_local_m=(0.00093, 0.03738, -0.00702),
        default_slot="RCK:3",
        source="PRS-T3D-R08 (design.md: 166.33 g, CG in Fm (+0.93, +37.38, -7.02) mm)",
    ),
    PrsToolSpec(
        unit_id="PRS-T4N",
        role="nozzle",
        mass_kg=0.23851,
        cg_local_m=(0.00095, 0.05297, -0.00451),
        default_slot="RCK:4",
        source="PRS-T4N-R05 (design.md: 238.51 g, CG in Fm (+0.95, +52.97, -4.51) mm)",
    ),
)


# ------------------------------------------------------------------ Rigid-body / rotation helpers
def rpy_to_rot(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """URDF fixed-axis XYZ (Rz(yaw) @ Ry(pitch) @ Rx(roll)) rotation matrix."""
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    return np.array(
        [
            [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr],
        ],
        dtype=float,
    )


def axis_angle_to_rot(axis: tuple[float, float, float] | np.ndarray, angle_rad: float) -> np.ndarray:
    """Rodrigues rotation matrix for rotation by angle_rad about axis."""
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    kx, ky, kz = float(a[0]), float(a[1]), float(a[2])
    k = np.array([[0.0, -kz, ky], [kz, 0.0, -kx], [-ky, kx, 0.0]], dtype=float)
    return np.eye(3) + math.sin(angle_rad) * k + (1.0 - math.cos(angle_rad)) * (k @ k)


def make_transform(R: np.ndarray, t: tuple[float, float, float] | np.ndarray) -> np.ndarray:
    """Assemble a 4x4 homogeneous transform matrix from R (3x3) and t (3,)."""
    m = np.eye(4, dtype=float)
    m[:3, :3] = R
    m[:3, 3] = np.asarray(t, dtype=float)
    return m


def rot_to_quat_wxyz(R: np.ndarray) -> tuple[float, float, float, float]:
    """Convert a 3x3 proper rotation matrix to unit quaternion (w, x, y, z) with w >= 0."""
    m = np.asarray(R, dtype=float)
    tr = float(m[0, 0] + m[1, 1] + m[2, 2])
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (m[2, 1] - m[1, 2]) / s
        y = (m[0, 2] - m[2, 0]) / s
        z = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2.0
        w = (m[2, 1] - m[1, 2]) / s
        x = 0.25 * s
        y = (m[0, 1] + m[1, 0]) / s
        z = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2.0
        w = (m[0, 2] - m[2, 0]) / s
        x = (m[0, 1] + m[1, 0]) / s
        y = 0.25 * s
        z = (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2.0
        w = (m[1, 0] - m[0, 1]) / s
        x = (m[0, 2] + m[2, 0]) / s
        y = (m[1, 2] + m[2, 1]) / s
        z = 0.25 * s
    q = np.array([w, x, y, z], dtype=float)
    q /= np.linalg.norm(q)
    if q[0] < 0.0:
        q = -q
    return (float(q[0]), float(q[1]), float(q[2]), float(q[3]))


def quat_wxyz_to_rot(q: tuple[float, float, float, float] | np.ndarray) -> np.ndarray:
    """Convert a unit quaternion (w, x, y, z) to a 3x3 rotation matrix."""
    w, x, y, z = (float(v) for v in q)
    n = math.sqrt(w * w + x * x + y * y + z * z)
    w, x, y, z = w / n, x / n, y / n, z / n
    return np.array(
        [
            [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
            [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
            [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)],
        ],
        dtype=float,
    )


def pose_error_mm_deg(T_ref: np.ndarray, T_test: np.ndarray) -> tuple[float, float]:
    """Return (position_error_mm, orientation_error_deg) between two 4x4 poses (metres)."""
    pos_err_mm = float(np.linalg.norm(T_ref[:3, 3] - T_test[:3, 3]) * 1000.0)
    R_rel = T_ref[:3, :3] @ T_test[:3, :3].T
    qw, qx, qy, qz = rot_to_quat_wxyz(R_rel)
    ang_rad = 2.0 * math.atan2(math.sqrt(qx * qx + qy * qy + qz * qz), abs(qw))
    ori_err_deg = math.degrees(ang_rad)
    return pos_err_mm, ori_err_deg


# ------------------------------------------------------------------ ARM-WEE frame transforms
def wedge_frame(deg: float = ATC_WEDGE_DEG) -> tuple[np.ndarray, np.ndarray]:
    """Master axis a and tool-frame rotation Rft in flange frame (mcore_orc.kinematics.wedge_frame)."""
    t = math.radians(deg)
    a = np.array([math.sin(t), 0.0, math.cos(t)], dtype=float)
    x0 = np.cross(np.array([0.0, 1.0, 0.0]), a)
    x0 = x0 / np.linalg.norm(x0)
    return a, np.column_stack([x0, np.cross(a, x0), a])


def fork_fm_to_flange_m() -> np.ndarray:
    """4x4 transform [m] mapping ARM-WEE export frame Fm into link6 flange frame."""
    a, Rft = wedge_frame(ATC_WEDGE_DEG)
    x0 = Rft[:, 0]
    R = np.column_stack([x0, np.cross(-a, x0), -a])
    return make_transform(R, ATC_LENGTH_M * a)


def fp_from_fm_m() -> np.ndarray:
    """4x4 transform [m] mapping ARM-WEE Fm frame into paddle pad-top frame Fp (wee_params.fp_from_fm)."""
    p = math.radians(FORK_PITCH_DEG)
    h = math.radians(90.0 + FORK_CRANK_DEG)
    zf = np.array([math.cos(p) * math.cos(h), math.cos(p) * math.sin(h), -math.sin(p)], dtype=float)
    xf = np.array([math.sin(p) * math.cos(h), math.sin(p) * math.sin(h), math.cos(p)], dtype=float)
    w = math.radians(ATC_WEDGE_DEG)
    a = math.sin(w) * xf + math.cos(w) * zf
    x0 = math.cos(w) * xf - math.sin(w) * zf
    zm = -a
    ym = np.cross(zm, x0)
    flange_fp = np.array([0.0, -FORK_LH_M, FORK_V_M], dtype=float)
    T_fp = flange_fp + ATC_LENGTH_M * a
    return make_transform(np.column_stack([x0, ym, zm]), T_fp)


def fm_from_fp_m() -> np.ndarray:
    """4x4 transform [m] mapping paddle frame Fp (origin = wafer pad center) into ARM-WEE Fm frame."""
    return np.linalg.inv(fp_from_fm_m())


def flange_to_fp_m() -> np.ndarray:
    """4x4 transform [m] placing paddle pad-center frame Fp in link6 flange frame."""
    return fork_fm_to_flange_m() @ fm_from_fp_m()


# ------------------------------------------------------------------ Reference Forward Kinematics
_MOUNT_T_DECK = make_transform(axis_angle_to_rot((0.0, 0.0, 1.0), MOUNT_YAW_RAD), MOUNT_DECK_POS_M)
_JOINT_FIXED = tuple(make_transform(rpy_to_rot(*j.origin_rpy), j.origin_xyz) for j in URDF_JOINTS)
_FLANGE_T_LINK6 = make_transform(np.eye(3), (0.0, 0.0, FLANGE_Z6_M))
_FLANGE_TO_FP = flange_to_fp_m()


def mount_transform_deck() -> np.ndarray:
    """4x4 transform of base_link in Deck Frame D [m]."""
    return _MOUNT_T_DECK.copy()


def fk_frames_deck(q_rad: np.ndarray | list[float] | tuple[float, ...]) -> dict[str, np.ndarray]:
    """Compute exact 4x4 poses in Deck Frame D [m] for base_link..link6, flange, and wee_pad_center."""
    q = np.asarray(q_rad, dtype=float)
    if q.shape != (6,):
        raise ValueError(f"Expected 6 joint angles, got shape {q.shape}")
    m = _MOUNT_T_DECK.copy()
    frames: dict[str, np.ndarray] = {"base_link": m.copy()}
    for spec, jf, qi in zip(URDF_JOINTS, _JOINT_FIXED, q):
        m = m @ jf @ make_transform(axis_angle_to_rot(spec.axis, float(qi)), (0.0, 0.0, 0.0))
        frames[spec.child] = m.copy()
    flange_T = m @ _FLANGE_T_LINK6
    frames["flange"] = flange_T
    frames["wee_pad_center"] = flange_T @ _FLANGE_TO_FP
    return frames


def sample_valid_joint_configs(n: int = 100, seed: int = 263, use_soft_limits: bool = True) -> np.ndarray:
    """Deterministically sample n valid 6-DOF joint configurations (radians)."""
    rng = np.random.default_rng(seed)
    lo = Q_SOFT_LO_RAD if use_soft_limits else Q_LO_RAD
    hi = Q_SOFT_HI_RAD if use_soft_limits else Q_HI_RAD
    return rng.uniform(lo, hi, size=(n, 6))
