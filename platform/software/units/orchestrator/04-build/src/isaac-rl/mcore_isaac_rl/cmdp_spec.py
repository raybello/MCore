"""Constrained MDP (CMDP) of the Phase 3 arm-motion environment: spaces, rewards, costs, terminations (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Written once against an array namespace (``numpy`` in CI, ``torch`` in ``gpu/cmdp_core.py``), so the GPU
environment runs exactly the functions the unit tests cover.

* **Observations (asymmetric actor-critic).** The actor sees only what the real cell gives the deployed policy
  (joint state from the B601-DM driver, the goal, tool / wafer / lid / shutter / door states from SW-ORC, its last
  action). The critic also gets privileged simulation state: the evaluator's per-class clearance margins, the
  wafer slip and friction-cone utilisation, and the domain-randomisation parameters.
* **Actions.** Bounded joint increments ``dq`` (at most the SW-ORC joint speed cap x dt per step), low-pass filtered
  joint velocity (first order), then scaled so the TCP never exceeds the speed cap of its class.
* **Reward.** Dense progress (potential-based, TCP distance to the goal), a time penalty (time optimality), minimum
  jerk (third difference of q) and torque rate, log-barrier clearance potentials on every rule-class margin, wafer
  tilt and friction-cone margin penalties.
* **Costs (constraints, Lagrangian CMDP).** Rule violation, TCP speed over the cap, friction-cone utilisation over
  the slip limit, kinetic energy over its cap (cap UNVERIFIED, off by default).
* **Terminations (hard).** Any twin collision (red), wafer slip > 0.5 mm (ICD-03 hand-off test), wafer drop, and any
  interlock breach (door Cat 1 stop envelope, shutter-closed keep-out).

Weights and widths are **design parameters of the training**, not safety numbers; every safety number comes from
``twin_rules`` / ``safety_spec`` with its source. The GPU evaluator and this CMDP are a training aid: the deployed
policy's outputs always pass the authoritative ``mcore_orc.twin`` / ``mcore_twin_native`` shield (ADR-0025).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from .twin_rules import RuleClass

N_JOINTS = 6
# rule classes whose margins feed the barrier and the critic (all but SKIPPED)
BARRIER_CLASSES: tuple[RuleClass, ...] = tuple(c for c in RuleClass if c != RuleClass.SKIPPED)
# per-class barrier weight: 0 for the contact-only self rule of links one link apart (their closest approach is
# structural, selfcol.NEAR_RULE_MM = 0): it costs and terminates on contact, but carries no potential
BARRIER_WEIGHT: tuple[float, ...] = tuple(0.0 if c == RuleClass.SELF_NEAR else 1.0 for c in BARRIER_CLASSES)


@dataclass(frozen=True)
class ObsTerm:
    name: str
    dim: int
    note: str


ACTOR_TERMS: tuple[ObsTerm, ...] = (
    ObsTerm("q", N_JOINTS, "joint angles, normalised to the URDF limits"),
    ObsTerm("dq", N_JOINTS, "joint velocities / SW-ORC joint speed cap"),
    ObsTerm("goal_pos_err", 3, "goal TCP position - TCP position, deck frame [m]"),
    ObsTerm("goal_rot_err", 3, "goal TCP orientation error (axis-angle) [rad]"),
    ObsTerm("tool", 3, "one-hot fork / none / docking"),
    ObsTerm("wafer", 1, "wafer on the fork (SW-ORC cell model)"),
    ObsTerm("lids", 4, "CTS-SPN, WET-BNC, CUR-HOT lids and WET-EXH shutter read-back (0 closed .. 1 open)"),
    ObsTerm("door", 2, "door open, development mode (ELC-IOB inputs)"),
    ObsTerm("last_action", N_JOINTS, "previous filtered action"),
)
PRIVILEGED_TERMS: tuple[ObsTerm, ...] = (
    ObsTerm("class_margin", len(BARRIER_CLASSES), "evaluator min(distance - rule) per rule class, clipped, [m]"),
    ObsTerm("wafer_slip", 3, "wafer slip on the pads (x, y) [m] and friction-cone utilisation"),
    ObsTerm("tilt_margin", 1, "critical tilt - paddle tilt [rad]"),
    ObsTerm("dr_params", 6, "domain randomisation: mu_s, mu_d/mu_s, wafer mass, latency steps, joint friction, gain"),
)


def obs_dim(terms: tuple[ObsTerm, ...]) -> int:
    return sum(t.dim for t in terms)


@dataclass(frozen=True)
class ActionSpec:
    """Bounded delta-joint action with a first-order velocity filter."""

    joint_speed_cap_rad_s: float          # SW-ORC devices/arm.py JOINT_SPEED_DEG_S (sourced by the caller)
    control_dt_s: float                   # env step (Phase 2 PhysX training solver: physics dt x substeps)
    filter_alpha: float = 0.5             # design parameter: v <- a v_cmd + (1 - a) v_prev

    @property
    def dq_max_rad(self) -> float:
        return self.joint_speed_cap_rad_s * self.control_dt_s


@dataclass(frozen=True)
class RewardSpec:
    """Design parameters of the training reward (no safety meaning)."""

    w_progress: float = 10.0       # per metre of TCP progress toward the goal
    w_time: float = 0.01           # per step (time optimality)
    w_jerk: float = 1.0e-6         # per (rad/s^3)^2
    w_torque_rate: float = 1.0e-4  # per (N m/s)^2
    w_barrier: float = 0.05        # per unit barrier potential
    barrier_width_mm: float = 10.0  # the barrier acts within this margin above each rule
    barrier_eps: float = 1.0e-3    # floor of the normalised margin inside the log
    w_tilt: float = 0.5            # per rad below the tilt margin floor
    tilt_floor_rad: float = math.radians(2.0)
    w_friction: float = 1.0        # per unit friction-cone utilisation above eta_safe
    eta_safe: float = 0.5          # utilisation above which the penalty starts (safety factor 2)
    success_bonus: float = 5.0


@dataclass(frozen=True)
class CostSpec:
    """CMDP cost thresholds (expected cost per episode allowed by the Lagrangian)."""

    limits: dict[str, float] = field(default_factory=lambda: {
        "violation": 0.0, "speed": 0.0, "friction": 0.0, "kinetic_energy": 0.0})
    kinetic_energy_cap_j: float | None = None   # UNVERIFIED (safety_spec): the KE cost is off while None


# ------------------------------------------------------------------ action
def filter_action(xp: Any, a: Any, v_prev: Any, spec: ActionSpec) -> tuple[Any, Any]:
    """Policy output ``a`` in [-1, 1]^6 -> (dq this step [rad], filtered joint velocity [rad/s])."""
    a = xp.clip(a, -1.0, 1.0)
    v_cmd = a * spec.joint_speed_cap_rad_s
    v = spec.filter_alpha * v_cmd + (1.0 - spec.filter_alpha) * v_prev
    v = xp.clip(v, -spec.joint_speed_cap_rad_s, spec.joint_speed_cap_rad_s)
    return v * spec.control_dt_s, v


def tcp_speed_scale(xp: Any, v_tcp_m_s: Any, cap_m_s: Any) -> Any:
    """Factor (<= 1) applied to the joint step so the TCP speed stays within its cap."""
    return xp.minimum(1.0 + 0.0 * v_tcp_m_s, cap_m_s / xp.clip(v_tcp_m_s, 1e-12, None))


# ------------------------------------------------------------------ reward terms
def log_barrier(xp: Any, margin_mm: Any, width_mm: float, eps: float) -> Any:
    """``-log(clip(m / w, eps, 1))``: 0 at or beyond ``w`` mm above the rule, growing toward the rule, capped at
    ``-log(eps)`` at and below it (a violation also costs and, if red, terminates)."""
    x = xp.clip(margin_mm / width_mm, eps, 1.0)
    return -xp.log(x)


def barrier_potential(xp: Any, class_margin_mm: Any, spec: RewardSpec, scale: Any = None, weight: Any = None) -> Any:
    """Weighted sum of the log barriers over the rule classes ([E, C] margins in mm; inf = no pair in the scene).
    ``scale`` [C] converts margins in other units (joint margin in degrees, sigma in m/rad) to the mm-like scale of
    the width; ``weight`` [C] (default ``BARRIER_WEIGHT``) switches classes off (contact-only rules)."""
    m = class_margin_mm if scale is None else class_margin_mm * scale
    m = xp.clip(m, None, spec.barrier_width_mm)          # inf (no pair) -> the width -> barrier 0
    b = log_barrier(xp, m, spec.barrier_width_mm, spec.barrier_eps)
    w = BARRIER_WEIGHT if weight is None else weight
    return (b * w).sum(-1)


def jerk_sq(xp: Any, q0: Any, q1: Any, q2: Any, q3: Any, dt: float) -> Any:
    """Squared joint jerk from four consecutive joint vectors (third backward difference) [(rad/s^3)^2]."""
    j = (q0 - 3.0 * q1 + 3.0 * q2 - q3) / dt ** 3
    return (j * j).sum(-1)


def torque_rate_sq(xp: Any, tau: Any, tau_prev: Any, dt: float) -> Any:
    r = (tau - tau_prev) / dt
    return (r * r).sum(-1)


def friction_penalty(xp: Any, eta: Any, spec: RewardSpec) -> Any:
    return xp.maximum(eta - spec.eta_safe, 0.0 * eta)


def tilt_penalty(xp: Any, tilt_margin_rad: Any, spec: RewardSpec) -> Any:
    return xp.maximum(spec.tilt_floor_rad - tilt_margin_rad, 0.0 * tilt_margin_rad)


def reward(xp: Any, spec: RewardSpec, d_goal_prev_m: Any, d_goal_m: Any, barrier_prev: Any, barrier: Any,
           jerk2: Any, torque_rate2: Any, eta: Any, tilt_margin_rad: Any, success: Any) -> dict[str, Any]:
    """Reward terms and their sum. Progress and the barrier enter as potential differences (shaping that keeps the
    optimal policy, Ng et al. 1999)."""
    terms = {
        "progress": spec.w_progress * (d_goal_prev_m - d_goal_m),
        "time": -spec.w_time + 0.0 * d_goal_m,
        "jerk": -spec.w_jerk * jerk2,
        "torque_rate": -spec.w_torque_rate * torque_rate2,
        "barrier": -spec.w_barrier * (barrier - barrier_prev),
        "friction": -spec.w_friction * friction_penalty(xp, eta, spec),
        "tilt": -spec.w_tilt * tilt_penalty(xp, tilt_margin_rad, spec),
        "success": spec.success_bonus * success,
    }
    total = 0.0 * d_goal_m
    for v in terms.values():
        total = total + v
    terms["total"] = total
    return terms


# ------------------------------------------------------------------ costs and terminations
def costs(xp: Any, status: Any, band_breach: Any, v_tcp_m_s: Any, cap_m_s: Any, eta: Any, ke_j: Any,
          spec: CostSpec) -> dict[str, Any]:
    """Per-step CMDP costs in {0, 1}."""
    one = 1.0 + 0.0 * v_tcp_m_s
    out = {
        "violation": xp.where((status > 0) | band_breach, one, 0.0 * one),
        "speed": xp.where(v_tcp_m_s > cap_m_s * (1.0 + 1e-6), one, 0.0 * one),
        "friction": xp.where(eta > 1.0, one, 0.0 * one),
        "kinetic_energy": 0.0 * one if spec.kinetic_energy_cap_j is None else
        xp.where(ke_j > spec.kinetic_energy_cap_j, one, 0.0 * one),
    }
    return out


def interlock_breach(xp: Any, door_open: Any, dev_mode: Any, v_tcp_m_s: Any, v_envelope_m_s: Any,
                     band_breach: Any) -> Any:
    """Door open with the arm outside the Cat 1 stop envelope (AUTO, or DEV without the enabling device), or any part
    in the shutter band with the shutter not open."""
    door = door_open & ~dev_mode & (v_tcp_m_s > v_envelope_m_s)
    return door | band_breach


def terminations(xp: Any, status: Any, slip_m: Any, slip_limit_m: float, dropped: Any, breach: Any) -> dict[str, Any]:
    """Hard terminations: twin contact (red), slip over the ICD-03 limit, drop, interlock breach."""
    out = {"collision": status >= 2, "slip": slip_m > slip_limit_m, "drop": dropped, "interlock": breach}
    any_ = out["collision"] | out["slip"] | out["drop"] | out["interlock"]
    out["any"] = any_
    return out
