"""Deterministic runtime safety shield for RL-proposed trajectories (MCORE-269).

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC Phase 7)

IMPORTANT — Non-Safety-Function Boundary (IEC/UL 61010-1, ADR-0014, ADR-0019, ADR-0025):
    This runtime shield is a **software motion verifier** and is **NOT a safety function** under
    IEC/UL 61010-1. The hardware safety chain (``ELC-PWR``, ``SAF-HAZ``, Pilz PNOZmulti 2,
    K1/K2 MAIN, K3/K4 WET PERMIT, K5A+K5B Cat 1 arm power, and ICD-09 interlocks) remains
    independent, hardware-enforced, and non-overridable. No code path here weakens or bypasses
    any hardware interlock or ``Twin`` refusal.

Verification pipeline before any command reaches ``ARM-INT``:
1. Policy provenance & stage check (candidate forbidden on real hardware; weights and twin hashes
   must match live checkout).
2. Policy query under wall-clock timeout budget + finite/positive/length checks + strict check that
   every proposed segment duration is ``>= classic_duration``.
3. Full trajectory safety verification:
   * ``mcore_twin_native`` (when active) / ``Twin.check_path`` collision and clearance rules in plan
     mode (includes ``Twin.JOINT_PLAN_MARGIN_DEG = 1.0 deg`` v5 planning buffer -> 11.0 deg floor);
   * Jacobian singularity floor (``sigma_min >= 0.01 m/rad``);
   * Velocity caps (TCP speed class and joint speed cap including slow-zone ``0.12 rad/s``),
     acceleration cap, and jerk cap;
   * Wafer paddle tilt bound (``<= 30.0 deg``) and non-inertial Coulomb friction cone
     (``eta_fric <= 1.0``, no liftoff, conservative ``mu_s = 0.12``).
4. Deterministic fallback & Cat 1 safe hold:
   * Any policy rejection falls back deterministically to the verified ``classic`` timing for that
     segment (``status = "fallback"``) and logs the reason code.
   * If the ``classic`` fallback cannot be verified either, the shield triggers a **Cat 1 safe hold**
     (``status = "hold"``, raises ``ShieldHoldError``).
"""
from __future__ import annotations

import collections
import itertools
import logging
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from . import kinematics as K
from . import timing as T
from .devices.arm import JOINT_SPEED_DEG_S, LEAD_IN_S, SLOW_ZONE_CLASSES, SLOW_ZONE_V_RAD_S, SPEED_MM_S
from .policy_loader import NumpyMlpPolicy, live_twin_hashes
from .twin.validator import CheckResult, Twin

log = logging.getLogger("mcore_orc.shield")

SAFETY_DISCLAIMER = (
    "Software motion shield only — NOT a safety function under IEC/UL 61010-1. "
    "ELC-PWR, SAF-HAZ, and ICD-09 hardware interlocks remain independent and non-overridable."
)

# Sourced physics & safety constants (zero magic numbers):
# - Singularity floor: Phase 6 scorecard (benchmarks/p6_validation_gen4_v1.json exit_bar.singularity_floor_m_rad)
SINGULARITY_FLOOR_M_RAD = 0.01
# - Conservative static friction lower bound: p4_spec.py DR union [0.12, 0.35] (MCORE-266)
CONSERVATIVE_MU_S = 0.12
# - Wafer mass: wee_params.py WAFER_MASS_G = 9.6 g (ICD-03 3.1)
WAFER_MASS_KG = 0.0096
# - Nominal vacuum pull-down force: wee_calcs.py (50 kPa * 31.8 mm^2 = 1.59 N, ARM-WEE-R03)
VACUUM_HOLD_FORCE_N = 1.59
STANDARD_GRAVITY_M_S2 = 9.80665
# - Control sampling period: p4_spec.CONTROL_HZ = 20 Hz (dt = 0.05 s)
CONTROL_DT_S = 0.05
# - Discrete 20 Hz kinematic caps matching velocity-bounded polylines:
#   At v_max = 60 deg/s = 1.0472 rad/s, a 1-tick corner reversal has |a| ~ 2*v_max/dt = 41.89 rad/s^2
#   (measured max across all 68 transits.json legs + e2e-smoke + tv1 dock corners: 42.47 rad/s^2).
DEFAULT_MAX_JOINT_ACCEL_RAD_S2 = 50.0
DEFAULT_MAX_JOINT_JERK_RAD_S3 = 1000.0
DEFAULT_SLOW_ZONE_ACCEL_RAD_S2 = 6.0
DEFAULT_SLOW_ZONE_JERK_RAD_S3 = 250.0
DEFAULT_INFERENCE_TIMEOUT_MS = 25.0  # half a 20 Hz control tick (50 ms); single-query p99 < 1 ms

_JOINT_Z_SIGN = np.asarray([float(j[2][2]) for j in K.URDF_JOINTS], dtype=np.float64)


class ShieldReason:
    """Canonical reason codes emitted by ``RuntimeShield``."""

    OK = "OK"
    CLASSIC_PASS = "CLASSIC_PASS"
    LEAD_IN_CLASSIC = "LEAD_IN_CLASSIC"
    COLLISION = "SHIELD_COLLISION"
    CLEARANCE_BREACH = "SHIELD_CLEARANCE_BREACH"
    JOINT_LIMIT = "SHIELD_JOINT_LIMIT"
    SINGULARITY = "SHIELD_SINGULARITY"
    OVER_SPEED = "SHIELD_OVER_SPEED"
    OVER_ACCEL = "SHIELD_OVER_ACCEL"
    OVER_JERK = "SHIELD_OVER_JERK"
    TILT_EXCEEDED = "SHIELD_TILT_EXCEEDED"
    FRICTION_CONE = "SHIELD_FRICTION_CONE"
    SEGMENT_SHORTER_THAN_CLASSIC = "SHIELD_SEGMENT_SHORTER_THAN_CLASSIC"
    NONFINITE_OUTPUT = "SHIELD_NONFINITE_OUTPUT"
    INFERENCE_TIMEOUT = "SHIELD_INFERENCE_TIMEOUT"
    WEIGHTS_HASH_MISMATCH = "SHIELD_WEIGHTS_HASH_MISMATCH"
    TWIN_HASH_MISMATCH = "SHIELD_TWIN_HASH_MISMATCH"
    STAGE_NOT_PRODUCTION = "SHIELD_STAGE_NOT_PRODUCTION"
    CLASSIC_UNVERIFIED = "SHIELD_CLASSIC_UNVERIFIED"


class ShieldHoldError(RuntimeError):
    """Raised when both the policy proposal and the classic fallback fail shield verification (Cat 1 hold)."""

    def __init__(self, decision: ShieldDecision) -> None:
        self.code = "SHIELD_HOLD"
        self.decision = decision
        super().__init__(f"{decision.reason_code}: {decision.detail}")


@dataclass(frozen=True)
class ShieldConfig:
    """Configurable verification bounds for ``RuntimeShield``."""

    joint_margin_rule_deg: float = 10.0
    joint_plan_buffer_deg: float = Twin.JOINT_PLAN_MARGIN_DEG  # 1.0 deg -> 11.0 deg v5 floor
    singularity_floor_m_rad: float = SINGULARITY_FLOOR_M_RAD
    max_joint_accel_rad_s2: float = DEFAULT_MAX_JOINT_ACCEL_RAD_S2
    max_joint_jerk_rad_s3: float = DEFAULT_MAX_JOINT_JERK_RAD_S3
    slow_zone_accel_rad_s2: float = DEFAULT_SLOW_ZONE_ACCEL_RAD_S2
    slow_zone_jerk_rad_s3: float = DEFAULT_SLOW_ZONE_JERK_RAD_S3
    wafer_mu_s: float = CONSERVATIVE_MU_S
    wafer_mass_kg: float = WAFER_MASS_KG
    vacuum_force_n: float = VACUUM_HOLD_FORCE_N
    inference_timeout_ms: float = DEFAULT_INFERENCE_TIMEOUT_MS
    control_dt_s: float = CONTROL_DT_S
    require_production_on_hardware: bool = True

    @property
    def joint_margin_floor_deg(self) -> float:
        return self.joint_margin_rule_deg + self.joint_plan_buffer_deg


@dataclass
class ShieldDecision:
    """Structured audit record for one shielded trajectory verification."""

    status: str  # "pass" | "fallback" | "hold"
    reason_code: str
    detail: str
    timing_requested: str
    timing_executed: str  # "rl-policy" | "classic" | "hold"
    durations_s: list[float]
    policy_id: str | None = None
    policy_stage: str | None = None
    policy_version: str | None = None
    clearance_margin_mm: float | None = None
    slip_margin: float | None = None
    eta_fric_max: float | None = None
    tilt_deg: float | None = None
    joint_margin_deg: float = 180.0
    sigma_min_m_rad: float = 1.0
    max_joint_vel_rad_s: float = 0.0
    max_joint_accel_rad_s2: float = 0.0
    max_joint_jerk_rad_s3: float = 0.0
    inference_ms: float | None = None
    path_name: str = ""
    timestamp_s: float = 0.0
    check_result: CheckResult | None = field(default=None, repr=False)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "timing_requested": self.timing_requested,
            "timing_executed": self.timing_executed,
            "policy_id": self.policy_id,
            "policy_stage": self.policy_stage,
            "policy_version": self.policy_version,
            "clearance_margin_mm": None if self.clearance_margin_mm is None else round(self.clearance_margin_mm, 2),
            "slip_margin": None if self.slip_margin is None else round(self.slip_margin, 4),
            "eta_fric_max": None if self.eta_fric_max is None else round(self.eta_fric_max, 4),
            "tilt_deg": None if self.tilt_deg is None else round(self.tilt_deg, 2),
            "joint_margin_deg": round(self.joint_margin_deg, 2),
            "sigma_min_m_rad": round(self.sigma_min_m_rad, 4),
            "max_joint_vel_rad_s": round(self.max_joint_vel_rad_s, 3),
            "max_joint_accel_rad_s2": round(self.max_joint_accel_rad_s2, 2),
            "max_joint_jerk_rad_s3": round(self.max_joint_jerk_rad_s3, 2),
            "inference_ms": None if self.inference_ms is None else round(self.inference_ms, 4),
            "path_name": self.path_name,
            "timestamp_s": round(self.timestamp_s, 3),
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }


def sigma_min_pose(q_rad: np.ndarray, tool_model: K.Tool) -> float:
    """Minimum singular value of the 3x6 TCP position Jacobian [m/rad]."""
    fr = K.fk_frames(q_rad)
    p_tcp, _ = K.tcp_from_flange(K.flange_from_frames(fr), tool_model)
    cols = [np.cross(fr[i + 1][:3, 2] * _JOINT_Z_SIGN[i], p_tcp - fr[i + 1][:3, 3]) for i in range(6)]
    return float(np.linalg.svd(np.stack(cols, axis=1), compute_uv=False)[-1])


def _extract_clearance_margin_mm(chk: CheckResult) -> float | None:
    """Tightest clearance slack ``distance_mm - rule_mm`` over non-fit pairs."""
    slacks: list[float] = []
    for p in chk.violations:
        if p.rule_mm > -1e8 and p.b not in ("limits", "paddle-tilt"):
            slacks.append(float(p.distance_mm - p.rule_mm))
    for p in chk.min_by_pair:
        if p.rule_mm > -1e8 and p.b not in ("limits", "paddle-tilt") and not (p.b == "SELF" and p.rule_mm == 0.0):
            slacks.append(float(p.distance_mm - p.rule_mm))
    return min(slacks) if slacks else None


def _classify_twin_failure(chk: CheckResult) -> tuple[str, str]:
    """Map a failing ``Twin.check_path`` result into a canonical ``ShieldReason``."""
    if chk.status == "red":
        red_v = [v for v in chk.violations if v.status == "red"]
        if red_v:
            v0 = red_v[0]
            return ShieldReason.COLLISION, f"collision {v0.a} vs {v0.b}/{v0.b_part} ({v0.distance_mm:.2f} mm)"
        return ShieldReason.COLLISION, "; ".join(chk.messages) or "twin collision (red)"
    for v in chk.violations:
        if v.b == "limits":
            return (
                ShieldReason.JOINT_LIMIT,
                f"joint margin {v.distance_mm:.2f} deg < {v.rule_mm:.2f} deg (v5 buffer)",
            )
        if v.b == "paddle-tilt":
            return (
                ShieldReason.TILT_EXCEEDED,
                f"paddle tilt {v.distance_mm:.2f} deg > {v.rule_mm:.2f} deg",
            )
    if chk.violations:
        v0 = chk.violations[0]
        return (
            ShieldReason.CLEARANCE_BREACH,
            f"clearance breach {v0.a} vs {v0.b}/{v0.b_part} ({v0.distance_mm:.2f} < {v0.rule_mm:.2f} mm)",
        )
    return ShieldReason.CLEARANCE_BREACH, "; ".join(chk.messages) or "twin clearance breach"


def _resample_polyline(
    points_rad: Sequence[np.ndarray],
    durations_s: Sequence[float],
    dt_s: float,
) -> tuple[np.ndarray, float]:
    """Resample a timed piecewise-linear joint path uniformly at ``<= dt_s``."""
    pts = np.asarray(points_rad, dtype=np.float64)
    if len(pts) < 2 or not durations_s:
        return pts, dt_s
    t_cum = np.concatenate([[0.0], np.cumsum(np.asarray(durations_s, dtype=np.float64))])
    total = float(t_cum[-1])
    if total <= 1e-9:
        return pts, dt_s
    n = max(2, math.ceil(total / dt_s) + 1)
    ts = np.linspace(0.0, total, n)
    eff_dt = float(ts[1] - ts[0])
    q_arr = np.column_stack([np.interp(ts, t_cum, pts[:, i]) for i in range(6)])
    return q_arr, eff_dt


def evaluate_kinematics_and_wafer(
    points_rad: Sequence[np.ndarray],
    durations_s: Sequence[float],
    *,
    speed_mm_s: float,
    tool_name: str | None,
    wafer: bool,
    slow_zone: bool,
    vacuum_on: bool,
    tilt_bound_deg: float | None,
    cfg: ShieldConfig,
) -> dict[str, Any]:
    """Evaluate joint margin, singularity, velocity/accel/jerk caps, tilt, and wafer friction cone."""
    tm = K.tool_model(None if tool_name in (None, "none") else tool_name)
    jcap_rad_s = SLOW_ZONE_V_RAD_S if slow_zone else math.radians(JOINT_SPEED_DEG_S)
    a_cap = cfg.slow_zone_accel_rad_s2 if slow_zone else cfg.max_joint_accel_rad_s2
    j_cap = cfg.slow_zone_jerk_rad_s3 if slow_zone else cfg.max_joint_jerk_rad_s3

    # Segment-level speed checks (exact TCP & joint speeds on every segment)
    max_v_joint = 0.0
    max_v_tcp_mm_s = 0.0
    for (qa, qb), dur in zip(itertools.pairwise(points_rad), durations_s):
        dq = float(np.max(np.abs(np.asarray(qb, float) - np.asarray(qa, float))))
        la_mm = float(np.linalg.norm(K.tcp(qb, tm)[0] - K.tcp(qa, tm)[0])) * 1000.0
        max_v_joint = max(max_v_joint, dq / dur)
        max_v_tcp_mm_s = max(max_v_tcp_mm_s, la_mm / dur)

    # Resample at control rate for accel, jerk, singularity, joint limits, and wafer friction cone
    q_arr, eff_dt = _resample_polyline(points_rad, durations_s, cfg.control_dt_s)
    v = np.diff(q_arr, axis=0) / max(eff_dt, 1e-9) if len(q_arr) >= 2 else np.zeros((0, 6))
    a = np.diff(v, axis=0) / max(eff_dt, 1e-9) if len(v) >= 2 else np.zeros((0, 6))
    jk = np.diff(a, axis=0) / max(eff_dt, 1e-9) if len(a) >= 2 else np.zeros((0, 6))
    max_a = float(np.max(np.abs(a))) if a.size else 0.0
    max_j = float(np.max(np.abs(jk))) if jk.size else 0.0

    # Also check exact discrete segment-to-segment velocity jumps when durations are very short
    # (catches injected impulse spikes even if shorter than control_dt_s)
    if len(durations_s) >= 2:
        seg_vs = [
            (np.asarray(qb, float) - np.asarray(qa, float)) / dur
            for (qa, qb), dur in zip(itertools.pairwise(points_rad), durations_s)
        ]
        for idx in range(len(seg_vs) - 1):
            dt_mid = max(0.5 * (durations_s[idx] + durations_s[idx + 1]), cfg.control_dt_s)
            a_seg = float(np.max(np.abs(seg_vs[idx + 1] - seg_vs[idx]))) / dt_mid
            max_a = max(max_a, a_seg)

    min_jm = min(float(K.joint_margin_deg(q)) for q in q_arr)
    min_smin = min(sigma_min_pose(q, tm) for q in q_arr)

    has_wafer = bool(wafer and tool_name == "fork")
    max_tilt_deg: float | None = None
    max_eta: float | None = None
    slip_margin: float | None = None
    liftoff = False

    if has_wafer:
        tm_fork = K.tool_model("fork")
        pad_pos = np.empty((len(q_arr), 3), dtype=np.float64)
        pad_R = np.empty((len(q_arr), 3, 3), dtype=np.float64)
        tilts: list[float] = []
        for idx, qr in enumerate(q_arr):
            fr = K.fk_frames(qr)
            fl = K.flange_from_frames(fr)
            p_w, _ = K.tcp_from_flange(fl, tm_fork)
            R_p = fl[:3, :3] @ K.R_FLANGE_PADDLE
            pad_pos[idx] = p_w
            pad_R[idx] = R_p
            tilts.append(math.degrees(math.acos(max(-1.0, min(1.0, float(R_p[2, 2]))))))
        max_tilt_deg = max(tilts) if tilts else 0.0

        # Non-inertial wafer acceleration in deck frame
        acc_w = np.zeros_like(pad_pos)
        if len(pad_pos) >= 3:
            vel_w = np.diff(pad_pos, axis=0) / max(eff_dt, 1e-9)
            acc_w[1:-1] = np.diff(vel_w, axis=0) / max(eff_dt, 1e-9)
        g_vec = np.array([0.0, 0.0, -STANDARD_GRAVITY_M_S2], dtype=np.float64)
        f_vac = cfg.vacuum_force_n if vacuum_on else 0.0
        eta_worst = 0.0
        for idx in range(len(pad_pos)):
            n_hat = pad_R[idx][:, 2]
            a_eff = acc_w[idx] - g_vec
            a_perp = float(np.dot(a_eff, n_hat))
            a_par = float(np.linalg.norm(a_eff - a_perp * n_hat))
            eff_n = a_perp + (f_vac / cfg.wafer_mass_kg)
            if eff_n <= 0.0:
                liftoff = True
                eta_worst = math.inf
                break
            eta = a_par / (cfg.wafer_mu_s * eff_n)
            eta_worst = max(eta_worst, eta)
        max_eta = eta_worst
        slip_margin = -math.inf if liftoff else (1.0 - eta_worst)

    # Evaluate failure reason in strict safety priority order
    reason_code = ShieldReason.OK
    detail = "all shield checks passed"
    if min_jm < cfg.joint_margin_floor_deg - 1e-6:
        reason_code = ShieldReason.JOINT_LIMIT
        detail = f"joint margin {min_jm:.2f} deg < v5 floor {cfg.joint_margin_floor_deg:.2f} deg"
    elif min_smin < cfg.singularity_floor_m_rad - 1e-9:
        reason_code = ShieldReason.SINGULARITY
        detail = f"singularity sigma_min {min_smin:.4f} < {cfg.singularity_floor_m_rad:.4f} m/rad"
    elif max_v_tcp_mm_s > speed_mm_s * (1.0 + 1e-4) + 1e-6 or max_v_joint > jcap_rad_s * (1.0 + 1e-4) + 1e-6:
        reason_code = ShieldReason.OVER_SPEED
        detail = (
            f"speed cap exceeded (tcp={max_v_tcp_mm_s:.1f}/{speed_mm_s:.1f} mm/s, "
            f"joint={max_v_joint:.3f}/{jcap_rad_s:.3f} rad/s)"
        )
    elif max_a > a_cap * (1.0 + 1e-4):
        reason_code = ShieldReason.OVER_ACCEL
        detail = f"joint accel {max_a:.2f} > cap {a_cap:.2f} rad/s^2"
    elif max_j > j_cap * (1.0 + 1e-4):
        reason_code = ShieldReason.OVER_JERK
        detail = f"joint jerk {max_j:.1f} > cap {j_cap:.1f} rad/s^3"
    elif has_wafer and tilt_bound_deg is not None and max_tilt_deg is not None and max_tilt_deg > tilt_bound_deg + 1e-6:
        reason_code = ShieldReason.TILT_EXCEEDED
        detail = f"wafer paddle tilt {max_tilt_deg:.2f} deg > {tilt_bound_deg:.2f} deg"
    elif has_wafer and (liftoff or (max_eta is not None and max_eta > 1.0 + 1e-6)):
        reason_code = ShieldReason.FRICTION_CONE
        detail = (
            "wafer liftoff (effective normal <= 0)"
            if liftoff
            else f"wafer friction cone exceeded (eta_fric={max_eta:.3f} > 1.0, mu_s={cfg.wafer_mu_s})"
        )

    return {
        "ok": reason_code == ShieldReason.OK,
        "reason_code": reason_code,
        "detail": detail,
        "joint_margin_deg": min_jm,
        "sigma_min_m_rad": min_smin,
        "max_joint_vel_rad_s": max_v_joint,
        "max_tcp_speed_mm_s": max_v_tcp_mm_s,
        "max_joint_accel_rad_s2": max_a,
        "max_joint_jerk_rad_s3": max_j,
        "tilt_deg": max_tilt_deg,
        "eta_fric_max": max_eta if (max_eta is None or math.isfinite(max_eta)) else 999.0,
        "slip_margin": slip_margin if (slip_margin is None or math.isfinite(slip_margin)) else -1.0,
    }


class RuntimeShield:
    """Deterministic runtime safety shield sitting between policy timing and ``ARM-INT``.

    Maintains a ring buffer of logged decisions and live telemetry counters (``pass``,
    ``fallback``, ``hold``) exposed through SW-ORC's API and WebSocket state stream.
    """

    def __init__(
        self,
        twin: Twin,
        *,
        config: ShieldConfig | None = None,
        simulated: bool = False,
        history_size: int = 500,
    ) -> None:
        self.twin = twin
        self.cfg = config or ShieldConfig()
        self.simulated = simulated
        self.history: collections.deque[ShieldDecision] = collections.deque(maxlen=history_size)
        self.decisions_count: int = 0
        self.fallback_count: int = 0
        self.hold_count: int = 0
        self.last: ShieldDecision | None = None

    def _record(self, dec: ShieldDecision) -> ShieldDecision:
        self.decisions_count += 1
        if dec.status == "fallback":
            self.fallback_count += 1
        elif dec.status == "hold":
            self.hold_count += 1
        self.last = dec
        self.history.append(dec)
        lvl = logging.INFO if dec.status == "pass" else (logging.WARNING if dec.status == "fallback" else logging.ERROR)
        log.log(
            lvl,
            "shield %s [%s] path=%s req=%s exec=%s clr=%smm slip=%s: %s",
            dec.status.upper(),
            dec.reason_code,
            dec.path_name or "-",
            dec.timing_requested,
            dec.timing_executed,
            "-" if dec.clearance_margin_mm is None else f"{dec.clearance_margin_mm:.2f}",
            "-" if dec.slip_margin is None else f"{dec.slip_margin:.3f}",
            dec.detail,
        )
        return dec

    def _twin_check(
        self,
        path_deg: Sequence[Sequence[float]],
        *,
        tool: str | None,
        wafer: bool,
        own_station: Any = None,
        contact_ok: Any = False,
        existing_check: CheckResult | None = None,
    ) -> CheckResult:
        if existing_check is not None:
            return existing_check
        # Enforce v5 joint planning buffer (10.0 + 1.0 = 11.0 deg) in plan mode on the twin
        self.twin._tilt_plan += 1
        try:
            return self.twin.check_path(
                [list(q) for q in path_deg],
                tool=tool,
                wafer=wafer,
                own_station=own_station,
                contact_ok=contact_ok,
            )
        finally:
            self.twin._tilt_plan -= 1

    def verify_and_select(
        self,
        path_deg: Sequence[Sequence[float]],
        *,
        speed_class: str = "free",
        tool: str | None = "fork",
        wafer: bool = False,
        vacuum_on: bool = False,
        own_station: Any = None,
        contact_ok: Any = False,
        timing_model: T.TimingModel | None = None,
        dry_run: bool = False,
        path_name: str = "",
        timestamp_s: float = 0.0,
        existing_check: CheckResult | None = None,
        proposed_durations_override: Sequence[float] | None = None,
        live_hashes: dict[str, str] | None = None,
        check_disk_weights: bool = True,
        raise_on_hold: bool = True,
    ) -> ShieldDecision:
        """Verify a trajectory and timing proposal; return pass, classic fallback, or trigger Cat 1 hold."""
        pts_deg = [list(map(float, q)) for q in path_deg]
        pts_rad = [K.rad(q) for q in pts_deg]
        speed_mm_s = float(SPEED_MM_S.get(speed_class, SPEED_MM_S["free"]))
        slow_zone = speed_class in SLOW_ZONE_CLASSES
        tm = K.tool_model(None if tool in (None, "none") else tool)
        model = timing_model or T.get(T.DEFAULT)
        req_name = model.name
        is_policy = req_name != T.DEFAULT

        prov = getattr(model, "provenance", None)
        pol_id = prov.model_id if prov is not None else (getattr(model, "model_id", None) if is_policy else None)
        pol_stage = prov.stage if prov is not None else (getattr(model, "stage", None) if is_policy else None)
        pol_ver = prov.version if prov is not None else (getattr(model, "version", None) if is_policy else None)

        if speed_class == "lead-in":
            # Lead-in is a stationary 1.0 s settle rest: never timed by any RL policy.
            # Force classic duration [LEAD_IN_S] and log a shield decision so nothing reaches ARM-INT unverified.
            lead_durs = [float(LEAD_IN_S)] * max(1, len(pts_deg) - 1)
            clr_lead = _extract_clearance_margin_mm(existing_check) if existing_check is not None else None
            return self._record(
                ShieldDecision(
                    status="pass",
                    reason_code=ShieldReason.LEAD_IN_CLASSIC,
                    detail="lead-in settle forced to classic timing (1.0 s); policy never invoked",
                    timing_requested=req_name,
                    timing_executed=T.DEFAULT,
                    durations_s=lead_durs,
                    policy_id=pol_id,
                    policy_stage=pol_stage,
                    policy_version=pol_ver,
                    clearance_margin_mm=clr_lead,
                    path_name=path_name,
                    timestamp_s=timestamp_s,
                    check_result=existing_check,
                )
            )

        classic_durs = T.classic_durations(pts_rad, speed_mm_s, tm, slow_zone=slow_zone)
        tilt_bound = self.twin.tilt_bound_deg()

        # Run authoritative twin collision + clearance check once for this geometric path
        chk = self._twin_check(
            pts_deg,
            tool=None if tool in (None, "none") else tool,
            wafer=wafer,
            own_station=own_station,
            contact_ok=contact_ok,
            existing_check=existing_check,
        )
        clr_mm = _extract_clearance_margin_mm(chk)

        # Helper to verify classic fallback (used both for classic-only calls and policy fallbacks)
        def _verify_classic(
            *,
            fallback_reason: str | None,
            fallback_detail: str | None,
            inference_ms: float | None,
        ) -> ShieldDecision:
            kin_cls = evaluate_kinematics_and_wafer(
                pts_rad,
                classic_durs,
                speed_mm_s=speed_mm_s,
                tool_name=tool,
                wafer=wafer,
                slow_zone=slow_zone,
                vacuum_on=vacuum_on,
                tilt_bound_deg=tilt_bound,
                cfg=self.cfg,
            )
            twin_ok = chk.ok
            if twin_ok and kin_cls["ok"]:
                if fallback_reason is None:
                    return self._record(
                        ShieldDecision(
                            status="pass",
                            reason_code=ShieldReason.CLASSIC_PASS,
                            detail="classic timing verified by shield",
                            timing_requested=req_name,
                            timing_executed=T.DEFAULT,
                            durations_s=classic_durs,
                            policy_id=pol_id,
                            policy_stage=pol_stage,
                            policy_version=pol_ver,
                            clearance_margin_mm=clr_mm,
                            slip_margin=kin_cls["slip_margin"],
                            eta_fric_max=kin_cls["eta_fric_max"],
                            tilt_deg=kin_cls["tilt_deg"],
                            joint_margin_deg=min(chk.joint_margin_deg, kin_cls["joint_margin_deg"]),
                            sigma_min_m_rad=kin_cls["sigma_min_m_rad"],
                            max_joint_vel_rad_s=kin_cls["max_joint_vel_rad_s"],
                            max_joint_accel_rad_s2=kin_cls["max_joint_accel_rad_s2"],
                            max_joint_jerk_rad_s3=kin_cls["max_joint_jerk_rad_s3"],
                            inference_ms=inference_ms,
                            path_name=path_name,
                            timestamp_s=timestamp_s,
                            check_result=chk,
                        )
                    )
                return self._record(
                    ShieldDecision(
                        status="fallback",
                        reason_code=fallback_reason,
                        detail=f"fallback to verified classic: {fallback_detail}",
                        timing_requested=req_name,
                        timing_executed=T.DEFAULT,
                        durations_s=classic_durs,
                        policy_id=pol_id,
                        policy_stage=pol_stage,
                        policy_version=pol_ver,
                        clearance_margin_mm=clr_mm,
                        slip_margin=kin_cls["slip_margin"],
                        eta_fric_max=kin_cls["eta_fric_max"],
                        tilt_deg=kin_cls["tilt_deg"],
                        joint_margin_deg=min(chk.joint_margin_deg, kin_cls["joint_margin_deg"]),
                        sigma_min_m_rad=kin_cls["sigma_min_m_rad"],
                        max_joint_vel_rad_s=kin_cls["max_joint_vel_rad_s"],
                        max_joint_accel_rad_s2=kin_cls["max_joint_accel_rad_s2"],
                        max_joint_jerk_rad_s3=kin_cls["max_joint_jerk_rad_s3"],
                        inference_ms=inference_ms,
                        path_name=path_name,
                        timestamp_s=timestamp_s,
                        check_result=chk,
                    )
                )

            # Classic ALSO cannot be verified -> trigger Cat 1 safe hold!
            if not twin_ok:
                cls_code, cls_detail = _classify_twin_failure(chk)
            else:
                cls_code, cls_detail = kin_cls["reason_code"], kin_cls["detail"]
            hold_detail = (
                f"Cat 1 safe hold — classic fallback unverified ({cls_code}: {cls_detail})"
                + (f"; policy rejected ({fallback_reason}: {fallback_detail})" if fallback_reason else "")
            )
            dec = self._record(
                ShieldDecision(
                    status="hold",
                    reason_code=ShieldReason.CLASSIC_UNVERIFIED,
                    detail=hold_detail,
                    timing_requested=req_name,
                    timing_executed="hold",
                    durations_s=[],
                    policy_id=pol_id,
                    policy_stage=pol_stage,
                    policy_version=pol_ver,
                    clearance_margin_mm=clr_mm,
                    slip_margin=kin_cls["slip_margin"],
                    eta_fric_max=kin_cls["eta_fric_max"],
                    tilt_deg=kin_cls["tilt_deg"],
                    joint_margin_deg=min(chk.joint_margin_deg, kin_cls["joint_margin_deg"]),
                    sigma_min_m_rad=kin_cls["sigma_min_m_rad"],
                    max_joint_vel_rad_s=kin_cls["max_joint_vel_rad_s"],
                    max_joint_accel_rad_s2=kin_cls["max_joint_accel_rad_s2"],
                    max_joint_jerk_rad_s3=kin_cls["max_joint_jerk_rad_s3"],
                    inference_ms=inference_ms,
                    path_name=path_name,
                    timestamp_s=timestamp_s,
                    check_result=chk,
                )
            )
            if raise_on_hold:
                raise ShieldHoldError(dec)
            return dec

        if not is_policy:
            return _verify_classic(fallback_reason=None, fallback_detail=None, inference_ms=None)

        # ---- Step 1: Policy stage & provenance integrity checks
        if self.cfg.require_production_on_hardware and not self.simulated and not dry_run and pol_stage != "production":
            return _verify_classic(
                fallback_reason=ShieldReason.STAGE_NOT_PRODUCTION,
                fallback_detail=f"policy stage is {pol_stage!r}; real hardware requires 'production'",
                inference_ms=None,
            )

        if isinstance(model, NumpyMlpPolicy):
            lh = live_hashes or live_twin_hashes()
            ok_int, int_code, int_msg = model.verify_runtime_integrity(
                live_geometry=lh["geometry"],
                live_plan_rules=lh["plan_rules"],
                check_disk_weights=check_disk_weights,
            )
            if not ok_int:
                return _verify_classic(
                    fallback_reason=int_code,
                    fallback_detail=int_msg,
                    inference_ms=None,
                )

        # ---- Step 2: Query policy under wall-clock timeout budget
        inf_ms: float | None = None
        if proposed_durations_override is not None:
            raw_durs = list(proposed_durations_override)
            inf_ms = 0.0
        else:
            t0 = time.perf_counter()
            try:
                if hasattr(model, "propose_durations"):
                    raw_durs, inf_ms = model.propose_durations(
                        pts_rad, speed_mm_s, tm, slow_zone=slow_zone, classic_floor=classic_durs
                    )
                else:
                    raw_durs = list(model.durations(pts_rad, speed_mm_s, tm))
                    inf_ms = (time.perf_counter() - t0) * 1000.0
            except Exception as exc:  # noqa: BLE001
                inf_ms = (time.perf_counter() - t0) * 1000.0
                return _verify_classic(
                    fallback_reason=ShieldReason.NONFINITE_OUTPUT,
                    fallback_detail=f"policy raised exception during inference: {exc}",
                    inference_ms=inf_ms,
                )

        # Per-query timeout check (scales at 1.0 ms/segment for whole-path dry-runs, matching < 1 ms p99 spec)
        n_segs = max(1, len(classic_durs))
        budget_ms = max(self.cfg.inference_timeout_ms, float(n_segs) * 1.0)
        if inf_ms is not None and inf_ms > budget_ms:
            return _verify_classic(
                fallback_reason=ShieldReason.INFERENCE_TIMEOUT,
                fallback_detail=f"policy inference took {inf_ms:.2f} ms > timeout {budget_ms:.2f} ms",
                inference_ms=inf_ms,
            )

        if len(raw_durs) != len(classic_durs):
            return _verify_classic(
                fallback_reason=ShieldReason.NONFINITE_OUTPUT,
                fallback_detail=f"policy returned {len(raw_durs)} durations for {len(classic_durs)} segments",
                inference_ms=inf_ms,
            )
        if any(not isinstance(x, (int, float, np.floating)) or not math.isfinite(float(x)) or float(x) <= 0.0 for x in raw_durs):
            return _verify_classic(
                fallback_reason=ShieldReason.NONFINITE_OUTPUT,
                fallback_detail="policy returned NaN, Inf, or non-positive segment duration",
                inference_ms=inf_ms,
            )
        prop_durs = [float(x) for x in raw_durs]

        # Strict segment-shorter-than-classic check BEFORE any clamping
        for seg_i, (d_pol, d_cls) in enumerate(zip(prop_durs, classic_durs)):
            if d_pol < d_cls - 1e-9:
                return _verify_classic(
                    fallback_reason=ShieldReason.SEGMENT_SHORTER_THAN_CLASSIC,
                    fallback_detail=(
                        f"segment {seg_i} duration {d_pol:.4f} s < classic floor {d_cls:.4f} s"
                    ),
                    inference_ms=inf_ms,
                )

        # ---- Step 3: Verify proposed trajectory (twin collision/clearance + kinematics + wafer friction cone)
        if not chk.ok:
            tw_code, tw_detail = _classify_twin_failure(chk)
            return _verify_classic(
                fallback_reason=tw_code,
                fallback_detail=tw_detail,
                inference_ms=inf_ms,
            )

        kin_pol = evaluate_kinematics_and_wafer(
            pts_rad,
            prop_durs,
            speed_mm_s=speed_mm_s,
            tool_name=tool,
            wafer=wafer,
            slow_zone=slow_zone,
            vacuum_on=vacuum_on,
            tilt_bound_deg=tilt_bound,
            cfg=self.cfg,
        )
        if not kin_pol["ok"]:
            return _verify_classic(
                fallback_reason=kin_pol["reason_code"],
                fallback_detail=kin_pol["detail"],
                inference_ms=inf_ms,
            )

        # ---- Step 4: PASS
        return self._record(
            ShieldDecision(
                status="pass",
                reason_code=ShieldReason.OK,
                detail="policy trajectory verified by runtime shield",
                timing_requested=req_name,
                timing_executed=req_name,
                durations_s=prop_durs,
                policy_id=pol_id,
                policy_stage=pol_stage,
                policy_version=pol_ver,
                clearance_margin_mm=clr_mm,
                slip_margin=kin_pol["slip_margin"],
                eta_fric_max=kin_pol["eta_fric_max"],
                tilt_deg=kin_pol["tilt_deg"],
                joint_margin_deg=min(chk.joint_margin_deg, kin_pol["joint_margin_deg"]),
                sigma_min_m_rad=kin_pol["sigma_min_m_rad"],
                max_joint_vel_rad_s=kin_pol["max_joint_vel_rad_s"],
                max_joint_accel_rad_s2=kin_pol["max_joint_accel_rad_s2"],
                max_joint_jerk_rad_s3=kin_pol["max_joint_jerk_rad_s3"],
                inference_ms=inf_ms,
                path_name=path_name,
                timestamp_s=timestamp_s,
                check_result=chk,
            )
        )

    def telemetry(self, *, active_timing: str = T.DEFAULT) -> dict[str, Any]:
        """Compact live shield & policy telemetry dict for ``Cell.snapshot()`` and ``GET /status``."""
        last = self.last
        model = T.get(active_timing) if active_timing in T.available_names() else T.get(T.DEFAULT)
        prov = getattr(model, "provenance", None)
        pol_id = prov.model_id if prov is not None else (last.policy_id if last else None)
        pol_stage = prov.stage if prov is not None else (last.policy_stage if last else None)
        pol_ver = prov.version if prov is not None else (last.policy_version if last else None)
        return {
            "status": last.status if last is not None else "idle",
            "reason_code": last.reason_code if last is not None else "IDLE",
            "detail": last.detail if last is not None else "no shielded motion evaluated yet",
            "timing": active_timing,
            "policy_id": pol_id,
            "policy_stage": pol_stage,
            "policy_version": pol_ver,
            "clearance_margin_mm": None if (last is None or last.clearance_margin_mm is None) else round(last.clearance_margin_mm, 2),
            "slip_margin": None if (last is None or last.slip_margin is None) else round(last.slip_margin, 4),
            "eta_fric_max": None if (last is None or last.eta_fric_max is None) else round(last.eta_fric_max, 4),
            "tilt_deg": None if (last is None or last.tilt_deg is None) else round(last.tilt_deg, 2),
            "joint_margin_deg": None if last is None else round(last.joint_margin_deg, 2),
            "sigma_min_m_rad": None if last is None else round(last.sigma_min_m_rad, 4),
            "inference_ms": None if (last is None or last.inference_ms is None) else round(last.inference_ms, 4),
            "decisions": self.decisions_count,
            "fallbacks": self.fallback_count,
            "holds": self.hold_count,
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }


def summarize_shield_decisions(decisions: Sequence[ShieldDecision], *, timing_name: str) -> dict[str, Any]:
    """Aggregate shield decisions over a dry run or recipe into one preview summary."""
    model = T.get(timing_name) if timing_name in T.available_names() else T.get(T.DEFAULT)
    prov = getattr(model, "provenance", None)
    if not decisions:
        return {
            "status": "pass",
            "reason_code": ShieldReason.CLASSIC_PASS if timing_name == T.DEFAULT else ShieldReason.OK,
            "detail": "no arm motions in plan",
            "timing": timing_name,
            "policy_id": prov.model_id if prov is not None else None,
            "policy_stage": prov.stage if prov is not None else None,
            "policy_version": prov.version if prov is not None else None,
            "clearance_margin_mm": None,
            "slip_margin": None,
            "eta_fric_max": None,
            "decisions": 0,
            "fallbacks": 0,
            "holds": 0,
            "rejection_rate": 0.0,
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }
    rank = {"pass": 0, "fallback": 1, "hold": 2}
    worst = max(decisions, key=lambda d: rank.get(d.status, 0))
    clrs = [d.clearance_margin_mm for d in decisions if d.clearance_margin_mm is not None]
    slips = [d.slip_margin for d in decisions if d.slip_margin is not None]
    etas = [d.eta_fric_max for d in decisions if d.eta_fric_max is not None]
    fallbacks = sum(1 for d in decisions if d.status == "fallback")
    holds = sum(1 for d in decisions if d.status == "hold")
    n = len(decisions)
    return {
        "status": worst.status,
        "reason_code": worst.reason_code,
        "detail": worst.detail,
        "timing": timing_name,
        "policy_id": prov.model_id if prov is not None else worst.policy_id,
        "policy_stage": prov.stage if prov is not None else worst.policy_stage,
        "policy_version": prov.version if prov is not None else worst.policy_version,
        "clearance_margin_mm": round(min(clrs), 2) if clrs else None,
        "slip_margin": round(min(slips), 4) if slips else None,
        "eta_fric_max": round(max(etas), 4) if etas else None,
        "decisions": n,
        "fallbacks": fallbacks,
        "holds": holds,
        "rejection_rate": round((fallbacks + holds) / n, 6),
        "safety_disclaimer": SAFETY_DISCLAIMER,
    }
