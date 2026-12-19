"""reBot B601-DM actuator dynamics, operational safety caps, latency buffer, and singularity monitor.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)
Sources:
- ``stations/arm-station/units/arm-integration/02-design/calcs/arm_model.py`` (URDF @ 99255f66)
- ``stations/arm-station/units/arm-integration/02-design/design.md`` (ARM-INT-R02, R03, R08)
- ``platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py`` (SW-ORC joint and TCP caps)
- ``00-program/decisions/ADR-0019`` (<= 250 mm/s safe operational / dev-mode TCP speed cap)

Provides:
1. Verbatim URDF effort limits ``[27, 27, 27, 7, 7, 7] N·m`` (arm_model.py:25-30, ReBot_Arm_DM.urdf).
2. Joint velocity cap shared with SW-ORC (``arm.JOINT_SPEED_DEG_S`` = 60 deg/s, read from the file, UNVERIFIED there
   for the real arm), which clamps the vendor's unclamped URDF velocity tags (``[50, 50, 50, 200, 200, 200] rad/s``);
   TCP speed classes from SW-ORC ``arm.SPEED_MM_S`` (250 / 20 / 5 mm/s, ICD-03 3.4); TCP accel / jerk with a wafer
   from ARM-INT design.md (R03 row: <= 1.0 m/s^2, <= 10 m/s^3). Joint accel / jerk caps are UNVERIFIED placeholders.
3. Rotor armature, viscous damping, Coulomb friction, PD gains (all UNVERIFIED placeholders with domain-randomisation
   ranges; P7 sim-to-real calibrates them), 1-step control latency buffer,
   soft joint limits (``5 deg`` inside URDF), and position-Jacobian singularity monitor
   (``sigma_min >= 0.10 m/rad``).
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Any

import numpy as np

from .kinematics_ref import (
    EFFORT_LIMITS_NM,
    Q_HI_RAD,
    Q_LO_RAD,
    Q_SOFT_HI_RAD,
    Q_SOFT_LO_RAD,
    SOFT_MARGIN_RAD,
    URDF_JOINTS,
    VELOCITY_LIMITS_RAD_S,
    fk_frames_deck,
)
from .sources import repo_constant, sw_orc_joint_speed_rad_s, sw_orc_tcp_speeds_m_s

NUM_JOINTS = 6

# Joint velocity cap: one value shared with SW-ORC (devices/arm.py JOINT_SPEED_DEG_S = 60 deg/s, UNVERIFIED there for
# the real arm), so the RL env never allows faster joints than the orchestrator.
_SW_ORC_JOINT_SPEED = sw_orc_joint_speed_rad_s()
SW_ORC_JOINT_SPEED_SOURCE = _SW_ORC_JOINT_SPEED.ref
OPERATIONAL_VELOCITY_LIMITS_RAD_S: tuple[float, ...] = (float(_SW_ORC_JOINT_SPEED.value),) * 6
# UNVERIFIED placeholders (no ARM-INT or vendor source): joint acceleration / jerk caps. The binding limits are the
# TCP caps below; P7 sim-to-real replaces these with measured values.
OPERATIONAL_ACCEL_LIMITS_RAD_S2: tuple[float, ...] = (4.0, 4.0, 5.0, 8.0, 8.0, 10.0)
OPERATIONAL_JERK_LIMITS_RAD_S3: tuple[float, ...] = (30.0, 30.0, 40.0, 60.0, 60.0, 80.0)

# TCP speed classes from SW-ORC devices/arm.py SPEED_MM_S (ICD-03 3.4, ARM-INT-R03): free 250, corridor 20, final 5.
_SW_ORC_TCP = sw_orc_tcp_speeds_m_s()
SW_ORC_TCP_SPEED_SOURCE = _SW_ORC_TCP.ref
TCP_SPEED_CAP_WAFER_M_S = float(_SW_ORC_TCP.value["free"])          # 250 mm/s
TCP_SPEED_CAP_CORRIDOR_M_S = float(_SW_ORC_TCP.value["corridor"])   # 20 mm/s
TCP_SPEED_CAP_FINAL_M_S = float(_SW_ORC_TCP.value["final"])         # 5 mm/s
# ARM-INT design.md R03 row ("With a wafer: <= 1.0 m/s^2, <= 10 m/s^3"); ARM-INT-R03 itself only says "acceleration
# limits set so a wafer never slips". Also wee_params.A_TRANSFER = 1.0.
TCP_ACCEL_CAP_WAFER_M_S2 = 1.0
TCP_JERK_CAP_WAFER_M_S3 = 10.0
TCP_ACCEL_JERK_SOURCE = "stations/arm-station/units/arm-integration/02-design/design.md:70"

# UNVERIFIED placeholders (no measured or vendor data in the repo): reflected rotor inertia (armature), viscous
# damping, Coulomb friction and PD gains, picked for the Damiao J4340 (J1-J3, 27 Nm) / J4310 (J4-J6, 7 Nm) class.
# RL training randomises each by the multiplicative range in ACTUATOR_DR_SCALE_RANGES; P7 sim-to-real calibrates them.
DEFAULT_ARMATURE_KG_M2: tuple[float, ...] = (0.020, 0.025, 0.018, 0.006, 0.005, 0.004)
DEFAULT_JOINT_DAMPING_NM_S_RAD: tuple[float, ...] = (1.20, 1.20, 1.00, 0.35, 0.30, 0.25)
DEFAULT_COULOMB_FRICTION_NM: tuple[float, ...] = (0.35, 0.35, 0.30, 0.12, 0.10, 0.08)
DEFAULT_KP_NM_RAD: tuple[float, ...] = (180.0, 180.0, 140.0, 60.0, 50.0, 40.0)
DEFAULT_KD_NM_S_RAD: tuple[float, ...] = (18.0, 18.0, 14.0, 6.0, 5.0, 4.0)
ACTUATOR_DR_SCALE_RANGES: dict[str, tuple[float, float]] = {
    "armature_kg_m2": (0.5, 2.0),
    "joint_damping_nm_s_rad": (0.5, 2.0),
    "coulomb_friction_nm": (0.5, 2.0),
    "kp_nm_rad": (0.7, 1.3),
    "kd_nm_s_rad": (0.7, 1.3),
}
UNVERIFIED_ACTUATOR_PARAMS: tuple[str, ...] = (
    "operational_accel_limits_rad_s2",
    "operational_jerk_limits_rad_s3",
    "armature_kg_m2",
    "joint_damping_nm_s_rad",
    "coulomb_friction_nm",
    "kp_nm_rad",
    "kd_nm_s_rad",
)

DEFAULT_CONTROL_LATENCY_STEPS = 1
# ARM-INT pose acceptance (calcs/study.py SMIN_MIN, design section 3 / B1), read from the file (MCORE-265)
_SMIN = repo_constant("stations/arm-station/units/arm-integration/02-design/calcs/study.py", "SMIN_MIN")
MIN_SINGULARITY_SIGMA_M_RAD = float(_SMIN.value)
MIN_SINGULARITY_SIGMA_SOURCE = _SMIN.ref


@dataclass(frozen=True)
class B601DmActuatorSpec:
    """Complete dynamic & safety specification for the 6-DOF reBot B601-DM arm."""

    effort_limits_nm: tuple[float, ...] = EFFORT_LIMITS_NM
    urdf_velocity_limits_rad_s: tuple[float, ...] = VELOCITY_LIMITS_RAD_S
    operational_velocity_limits_rad_s: tuple[float, ...] = OPERATIONAL_VELOCITY_LIMITS_RAD_S
    operational_accel_limits_rad_s2: tuple[float, ...] = OPERATIONAL_ACCEL_LIMITS_RAD_S2
    operational_jerk_limits_rad_s3: tuple[float, ...] = OPERATIONAL_JERK_LIMITS_RAD_S3
    tcp_speed_cap_wafer_m_s: float = TCP_SPEED_CAP_WAFER_M_S
    tcp_speed_cap_corridor_m_s: float = TCP_SPEED_CAP_CORRIDOR_M_S
    tcp_speed_cap_final_m_s: float = TCP_SPEED_CAP_FINAL_M_S
    tcp_accel_cap_wafer_m_s2: float = TCP_ACCEL_CAP_WAFER_M_S2
    tcp_jerk_cap_wafer_m_s3: float = TCP_JERK_CAP_WAFER_M_S3
    armature_kg_m2: tuple[float, ...] = DEFAULT_ARMATURE_KG_M2
    joint_damping_nm_s_rad: tuple[float, ...] = DEFAULT_JOINT_DAMPING_NM_S_RAD
    coulomb_friction_nm: tuple[float, ...] = DEFAULT_COULOMB_FRICTION_NM
    kp_nm_rad: tuple[float, ...] = DEFAULT_KP_NM_RAD
    kd_nm_s_rad: tuple[float, ...] = DEFAULT_KD_NM_S_RAD
    coulomb_vel_eps_rad_s: float = 0.02
    control_latency_steps: int = DEFAULT_CONTROL_LATENCY_STEPS
    soft_limit_margin_rad: float = SOFT_MARGIN_RAD
    min_singularity_sigma_m_rad: float = MIN_SINGULARITY_SIGMA_M_RAD

    @property
    def soft_lower_rad(self) -> np.ndarray:
        return Q_LO_RAD + self.soft_limit_margin_rad

    @property
    def soft_upper_rad(self) -> np.ndarray:
        return Q_HI_RAD - self.soft_limit_margin_rad

    def tcp_speed_cap_for_class(self, speed_class: str = "free") -> float:
        """Return TCP speed cap [m/s] for ``'free'``, ``'corridor'``, or ``'final'``."""
        mapping = {
            "free": self.tcp_speed_cap_wafer_m_s,
            "wafer": self.tcp_speed_cap_wafer_m_s,
            "corridor": self.tcp_speed_cap_corridor_m_s,
            "final": self.tcp_speed_cap_final_m_s,
        }
        if speed_class not in mapping:
            raise ValueError(f"Unknown speed_class {speed_class!r}; expected one of {tuple(mapping)}")
        return mapping[speed_class]

    def validate(self) -> None:
        """Verify all URDF verbatim effort limits, operational caps, and safety margins."""
        if self.effort_limits_nm != EFFORT_LIMITS_NM:
            raise ValueError(
                f"effort_limits_nm {self.effort_limits_nm} must match URDF verbatim {EFFORT_LIMITS_NM}"
            )
        for field_name in (
            "operational_velocity_limits_rad_s",
            "operational_accel_limits_rad_s2",
            "operational_jerk_limits_rad_s3",
            "armature_kg_m2",
            "joint_damping_nm_s_rad",
            "coulomb_friction_nm",
            "kp_nm_rad",
            "kd_nm_s_rad",
        ):
            vals = getattr(self, field_name)
            if len(vals) != NUM_JOINTS:
                raise ValueError(f"{field_name} must have {NUM_JOINTS} elements, got {len(vals)}")
            if any(v <= 0.0 for v in vals):
                raise ValueError(f"All entries in {field_name} must be > 0, got {vals}")
        for idx, (v_op, v_urdf) in enumerate(
            zip(self.operational_velocity_limits_rad_s, self.urdf_velocity_limits_rad_s)
        ):
            if v_op >= v_urdf:
                raise ValueError(
                    f"Joint {idx + 1} operational velocity ({v_op}) must clamp unclamped URDF tag ({v_urdf})"
                )
        if not (0.0 < self.tcp_speed_cap_wafer_m_s <= 0.250 + 1e-12):
            raise ValueError(
                f"tcp_speed_cap_wafer_m_s must be in (0, 0.250] m/s, got {self.tcp_speed_cap_wafer_m_s}"
            )
        if self.control_latency_steps < 1:
            raise ValueError(f"control_latency_steps must be >= 1, got {self.control_latency_steps}")
        if self.soft_limit_margin_rad < SOFT_MARGIN_RAD - 1e-12:
            raise ValueError(
                f"soft_limit_margin_rad must be >= 5 deg ({SOFT_MARGIN_RAD:.6f} rad), got {self.soft_limit_margin_rad}"
            )
        if np.any(self.soft_lower_rad >= self.soft_upper_rad):
            raise ValueError("Soft joint limits collapsed (lower >= upper).")
        if self.min_singularity_sigma_m_rad < MIN_SINGULARITY_SIGMA_M_RAD - 1e-12:
            raise ValueError(
                f"min_singularity_sigma_m_rad must be >= {MIN_SINGULARITY_SIGMA_M_RAD} m/rad "
                f"({MIN_SINGULARITY_SIGMA_SOURCE}), got {self.min_singularity_sigma_m_rad}"
            )

    def to_physx_joint_dicts(self) -> list[dict[str, Any]]:
        """Return per-joint PhysX 5 articulation drive / armature / friction settings."""
        self.validate()
        rows: list[dict[str, Any]] = []
        for idx, j in enumerate(URDF_JOINTS):
            rows.append(
                {
                    "name": j.name,
                    "effort_limit_nm": self.effort_limits_nm[idx],
                    "max_joint_velocity_rad_s": self.operational_velocity_limits_rad_s[idx],
                    "max_joint_velocity_deg_s": math.degrees(self.operational_velocity_limits_rad_s[idx]),
                    "armature_kg_m2": self.armature_kg_m2[idx],
                    "joint_friction_nm": self.coulomb_friction_nm[idx],
                    "joint_damping_nm_s_rad": self.joint_damping_nm_s_rad[idx],
                    "drive_stiffness_nm_rad": self.kp_nm_rad[idx],
                    "drive_damping_nm_s_rad": self.kd_nm_s_rad[idx],
                    "soft_lower_rad": float(self.soft_lower_rad[idx]),
                    "soft_upper_rad": float(self.soft_upper_rad[idx]),
                }
            )
        return rows


# ------------------------------------------------------------------ Position-Jacobian Singularity Monitor
@dataclass(frozen=True)
class SingularityStatus:
    """Position-Jacobian singular-value diagnostics for the B601-DM arm."""

    frame: str
    singular_values_m_rad: tuple[float, float, float]
    sigma_min_m_rad: float
    sigma_max_m_rad: float
    condition_number: float
    manipulability: float
    threshold_m_rad: float
    near_singularity: bool


def position_jacobian_deck(
    q_rad: np.ndarray | list[float] | tuple[float, ...],
    frame: str = "wee_pad_center",
) -> np.ndarray:
    """Compute exact 3x6 geometric position Jacobian ``J_p = dp/dq`` in Deck Frame D [m/rad].

    For each revolute joint ``i = 1..6`` with origin ``p_i`` and unit rotation axis ``z_i``
    in Deck Frame D, column ``i`` is ``z_i x (p_tcp - p_i)``.
    """
    q = np.asarray(q_rad, dtype=float)
    if q.shape != (NUM_JOINTS,):
        raise ValueError(f"Expected 6 joint angles, got shape {q.shape}")
    frames = fk_frames_deck(q)
    if frame not in frames:
        raise KeyError(f"Unknown frame {frame!r}; expected one of {tuple(frames)}")
    p_tcp = frames[frame][:3, 3]
    J = np.zeros((3, NUM_JOINTS), dtype=float)
    for idx, jspec in enumerate(URDF_JOINTS):
        T_child = frames[jspec.child]
        p_j = T_child[:3, 3]
        # The joint rotation is applied about jspec.axis in the child frame after joint_fixed
        z_axis = T_child[:3, :3] @ np.asarray(jspec.axis, dtype=float)
        z_axis = z_axis / np.linalg.norm(z_axis)
        J[:, idx] = np.cross(z_axis, p_tcp - p_j)
    return J


def check_singularity(
    q_rad: np.ndarray | list[float] | tuple[float, ...],
    frame: str = "wee_pad_center",
    threshold_m_rad: float = MIN_SINGULARITY_SIGMA_M_RAD,
) -> SingularityStatus:
    """Evaluate position-Jacobian smallest singular value ``sigma_min`` against ``threshold_m_rad``."""
    if threshold_m_rad <= 0.0:
        raise ValueError(f"threshold_m_rad must be > 0, got {threshold_m_rad}")
    J = position_jacobian_deck(q_rad, frame=frame)
    s = np.linalg.svd(J, compute_uv=False)
    s_max = float(s[0])
    s_min = float(s[-1])
    cond = math.inf if s_min <= 1e-12 else (s_max / s_min)
    manip = float(np.prod(s))
    return SingularityStatus(
        frame=frame,
        singular_values_m_rad=(float(s[0]), float(s[1]), float(s[2])),
        sigma_min_m_rad=s_min,
        sigma_max_m_rad=s_max,
        condition_number=cond,
        manipulability=manip,
        threshold_m_rad=float(threshold_m_rad),
        near_singularity=bool(s_min < threshold_m_rad),
    )


# ------------------------------------------------------------------ 1-Step Latency Buffer & Actuator Controller
class ControlLatencyBuffer:
    """Fixed-depth FIFO buffer modeling actuator / CAN-bus control latency."""

    def __init__(self, latency_steps: int = DEFAULT_CONTROL_LATENCY_STEPS) -> None:
        if latency_steps < 1:
            raise ValueError(f"latency_steps must be >= 1, got {latency_steps}")
        self.latency_steps = int(latency_steps)
        self._queue: deque[np.ndarray] = deque()

    def reset(self, initial_cmd: np.ndarray | list[float] | tuple[float, ...]) -> None:
        arr = np.asarray(initial_cmd, dtype=float).copy()
        self._queue.clear()
        for _ in range(self.latency_steps):
            self._queue.append(arr.copy())

    def push_and_pop(self, cmd: np.ndarray | list[float] | tuple[float, ...]) -> np.ndarray:
        """Enqueue ``cmd`` and return the delayed command from ``latency_steps`` steps earlier."""
        arr = np.asarray(cmd, dtype=float).copy()
        if not self._queue:
            self.reset(arr)
        self._queue.append(arr)
        return self._queue.popleft()


@dataclass(frozen=True)
class FilteredCommand:
    """Output of one B601DmActuatorModel command-filtering and torque step."""

    q_cmd_rad: np.ndarray
    qd_cmd_rad_s: np.ndarray
    qdd_cmd_rad_s2: np.ndarray
    tcp_speed_m_s: float
    tcp_scaled: bool
    soft_limit_clamped: bool
    singularity: SingularityStatus


class B601DmActuatorModel:
    """Actuator dynamics model with 1-step latency, soft limits, vel/acc/jerk caps, and PD+friction torque."""

    def __init__(self, spec: B601DmActuatorSpec | None = None) -> None:
        self.spec = spec or B601DmActuatorSpec()
        self.spec.validate()
        self._latency = ControlLatencyBuffer(self.spec.control_latency_steps)
        self._q_prev = np.zeros(NUM_JOINTS, dtype=float)
        self._qd_prev = np.zeros(NUM_JOINTS, dtype=float)
        self._qdd_prev = np.zeros(NUM_JOINTS, dtype=float)
        self._initialized = False

    def reset(self, q_init_rad: np.ndarray | list[float] | tuple[float, ...]) -> None:
        """Initialize filter state and latency queue at ``q_init_rad`` with zero velocity/accel."""
        q0 = self.clamp_soft_limits(q_init_rad)
        self._q_prev = q0.copy()
        self._qd_prev = np.zeros(NUM_JOINTS, dtype=float)
        self._qdd_prev = np.zeros(NUM_JOINTS, dtype=float)
        self._latency.reset(q0)
        self._initialized = True

    def clamp_soft_limits(self, q_rad: np.ndarray | list[float] | tuple[float, ...]) -> np.ndarray:
        """Clamp joint angles to ``5 deg`` inside URDF hard limits."""
        q = np.asarray(q_rad, dtype=float).reshape(NUM_JOINTS)
        return np.clip(q, self.spec.soft_lower_rad, self.spec.soft_upper_rad)

    def filter_command(
        self,
        q_target_rad: np.ndarray | list[float] | tuple[float, ...],
        dt: float,
        *,
        wafer_carry: bool = True,
        speed_class: str = "free",
        tcp_frame: str = "wee_pad_center",
    ) -> FilteredCommand:
        """Apply 1-step latency, soft limits, joint vel/acc/jerk caps, and TCP speed cap."""
        if dt <= 0.0:
            raise ValueError(f"dt must be > 0, got {dt}")
        raw = np.asarray(q_target_rad, dtype=float).reshape(NUM_JOINTS)
        if not self._initialized:
            self.reset(raw)

        # 1. Control latency (1-step FIFO delay)
        delayed = self._latency.push_and_pop(raw)

        # 2. Soft joint limits (5 deg inside URDF)
        clamped = self.clamp_soft_limits(delayed)
        soft_clamped = bool(np.any(np.abs(clamped - delayed) > 1e-12))

        # 3. Joint velocity, acceleration, and jerk caps
        v_lim = np.asarray(self.spec.operational_velocity_limits_rad_s, dtype=float)
        a_lim = np.asarray(self.spec.operational_accel_limits_rad_s2, dtype=float)
        j_lim = np.asarray(self.spec.operational_jerk_limits_rad_s3, dtype=float)

        qd_req = (clamped - self._q_prev) / dt
        qd_req = np.clip(qd_req, -v_lim, v_lim)

        qdd_req = (qd_req - self._qd_prev) / dt
        qdd_req = np.clip(qdd_req, -a_lim, a_lim)

        jerk_req = (qdd_req - self._qdd_prev) / dt
        jerk_clamped = np.clip(jerk_req, -j_lim, j_lim)

        qdd_next = np.clip(self._qdd_prev + jerk_clamped * dt, -a_lim, a_lim)
        qd_next = np.clip(self._qd_prev + qdd_next * dt, -v_lim, v_lim)

        # 4. Enforce TCP speed cap (<= 250 mm/s in wafer-carry mode)
        J_p = position_jacobian_deck(self._q_prev, frame=tcp_frame)
        v_tcp = float(np.linalg.norm(J_p @ qd_next))
        tcp_cap = self.spec.tcp_speed_cap_for_class(speed_class if wafer_carry else "free")
        tcp_scaled = False
        if wafer_carry and v_tcp > tcp_cap and v_tcp > 1e-12:
            scale = tcp_cap / v_tcp
            qd_next = qd_next * scale
            qdd_next = (qd_next - self._qd_prev) / dt
            v_tcp = float(np.linalg.norm(J_p @ qd_next))
            tcp_scaled = True

        q_next = self.clamp_soft_limits(self._q_prev + qd_next * dt)
        qd_next = (q_next - self._q_prev) / dt
        qdd_next = (qd_next - self._qd_prev) / dt
        v_tcp = float(np.linalg.norm(J_p @ qd_next))

        self._q_prev = q_next.copy()
        self._qd_prev = qd_next.copy()
        self._qdd_prev = qdd_next.copy()

        sing = check_singularity(
            q_next,
            frame=tcp_frame,
            threshold_m_rad=self.spec.min_singularity_sigma_m_rad,
        )
        return FilteredCommand(
            q_cmd_rad=q_next,
            qd_cmd_rad_s=qd_next,
            qdd_cmd_rad_s2=qdd_next,
            tcp_speed_m_s=v_tcp,
            tcp_scaled=tcp_scaled,
            soft_limit_clamped=soft_clamped,
            singularity=sing,
        )

    def compute_torque(
        self,
        q_rad: np.ndarray | list[float] | tuple[float, ...],
        qd_rad_s: np.ndarray | list[float] | tuple[float, ...],
        q_des_rad: np.ndarray | list[float] | tuple[float, ...],
        qd_des_rad_s: np.ndarray | list[float] | tuple[float, ...] | None = None,
    ) -> np.ndarray:
        """Compute saturated joint torques [N·m] including PD drive, viscous damping & Coulomb friction."""
        q = np.asarray(q_rad, dtype=float).reshape(NUM_JOINTS)
        qd = np.asarray(qd_rad_s, dtype=float).reshape(NUM_JOINTS)
        q_des = self.clamp_soft_limits(q_des_rad)
        qd_des = np.zeros(NUM_JOINTS, dtype=float) if qd_des_rad_s is None else np.asarray(qd_des_rad_s, dtype=float)

        kp = np.asarray(self.spec.kp_nm_rad, dtype=float)
        kd = np.asarray(self.spec.kd_nm_s_rad, dtype=float)
        b_visc = np.asarray(self.spec.joint_damping_nm_s_rad, dtype=float)
        tau_c = np.asarray(self.spec.coulomb_friction_nm, dtype=float)
        tau_max = np.asarray(self.spec.effort_limits_nm, dtype=float)

        tau_drive = kp * (q_des - q) + kd * (qd_des - qd)
        tau_friction = b_visc * qd + tau_c * np.tanh(qd / self.spec.coulomb_vel_eps_rad_s)
        tau_net = tau_drive - tau_friction
        return np.clip(tau_net, -tau_max, tau_max)


DEFAULT_ACTUATOR_SPEC = B601DmActuatorSpec()

__all__ = [
    "B601DmActuatorModel",
    "B601DmActuatorSpec",
    "ControlLatencyBuffer",
    "DEFAULT_ACTUATOR_SPEC",
    "DEFAULT_ARMATURE_KG_M2",
    "DEFAULT_CONTROL_LATENCY_STEPS",
    "DEFAULT_COULOMB_FRICTION_NM",
    "DEFAULT_JOINT_DAMPING_NM_S_RAD",
    "DEFAULT_KD_NM_S_RAD",
    "DEFAULT_KP_NM_RAD",
    "EFFORT_LIMITS_NM",
    "FilteredCommand",
    "MIN_SINGULARITY_SIGMA_M_RAD",
    "NUM_JOINTS",
    "OPERATIONAL_ACCEL_LIMITS_RAD_S2",
    "OPERATIONAL_JERK_LIMITS_RAD_S3",
    "OPERATIONAL_VELOCITY_LIMITS_RAD_S",
    "Q_SOFT_HI_RAD",
    "Q_SOFT_LO_RAD",
    "SingularityStatus",
    "TCP_ACCEL_CAP_WAFER_M_S2",
    "TCP_JERK_CAP_WAFER_M_S3",
    "TCP_SPEED_CAP_CORRIDOR_M_S",
    "TCP_SPEED_CAP_FINAL_M_S",
    "TCP_SPEED_CAP_WAFER_M_S",
    "check_singularity",
    "position_jacobian_deck",
]
