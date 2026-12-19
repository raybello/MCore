"""Dual-regime wafer retention and non-inertial fork-frame friction-cone physics model.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)
Sources:
- ``stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_calcs.py`` (ARM-WEE-R03 / R15)
- ``stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py`` (3 ESD-PEEK pads)

Implements:
1. Analytical non-inertial fork-frame friction-cone evaluator (``evaluate_friction_cone``)
   computing normal ``a_perp``, tangential ``a_par``, and utilization
   ``eta_fric = ||a_par|| / (mu_s * (a_perp + F_vac / m_w))``.
2. Regime 1 (Gravity / Friction-Only, ``F_vac = 0``): static critical tilt
   ``theta_crit = arctan(mu_s)`` in ``[8.53 deg, 14.04 deg]`` for ``mu_s in [0.15, 0.25]``.
3. Regime 2 (Vacuum-Assisted, ``ARM-WEE-R03`` / ``R15``): ``F_vac = delta_P * A_eff``
   (``50 kPa * 31.8 mm^2 = 1.59 N`` total across 3 sealed pads, ``gap < 0.15 mm``),
   ``V6`` 3/2 valve ``30 ms`` release ramp, single-pad seal-loss ``10 ms`` pressure collapse,
   and ``8 ms`` ``S5`` vacuum-sensor fault detection (``<= 50 ms`` requirement).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .kinematics_ref import WAFER_100MM, WEE_PADS_FP_M
from .physics_spec import STANDARD_GRAVITY_M_S2
from .sources import wee_pad_vacuum_areas_m2

WAFER_MASS_KG = WAFER_100MM.mass_kg  # 9.6 g, wee_params.WAFER_MASS_G (ICD-03 3.1)

_PAD_AREAS = wee_pad_vacuum_areas_m2()
N_PADS = 3
# ARM-WEE-R03 (01-requirements/requirements.md:20): vacuum >= 50 kPa. Design point of wee_calcs.py:109.
VACUUM_DELTA_P_PA = 50_000.0
# wee_calcs.py:102 second design case (65 kPa); upper end of the domain-randomisation range.
VACUUM_DELTA_P_HIGH_PA = 65_000.0
# 3 pads x (slot + half land) = 3 x 10.61 mm^2 = 31.8 mm^2 (wee_calcs.py:96, output line 34), from wee_params sizes.
VACUUM_EFFECTIVE_AREA_M2 = N_PADS * _PAD_AREAS["effective_m2"]
# 3 pads x slot only = 3 x 4.663 mm^2 = 14.0 mm^2 (lower bound, wee_calcs_output.txt:38).
VACUUM_SLOT_ONLY_AREA_M2 = N_PADS * _PAD_AREAS["slot_m2"]
VACUUM_HOLD_FORCE_N = VACUUM_DELTA_P_PA * VACUUM_EFFECTIVE_AREA_M2  # 1.59 N (wee_calcs_output.txt:36)
# Domain-randomisation range of the clamp force: slot-only at 50 kPa (0.70 N, wee_calcs_output.txt:38) to
# effective area at 65 kPa (2.07 N, wee_calcs_output.txt:40).
VACUUM_HOLD_FORCE_RANGE_N: tuple[float, float] = (
    VACUUM_DELTA_P_PA * VACUUM_SLOT_ONLY_AREA_M2,
    VACUUM_DELTA_P_HIGH_PA * VACUUM_EFFECTIVE_AREA_M2,
)
# UNSOURCED model parameter: gap above which a pad counts as unsealed. No ARM-WEE number exists; 0.15 mm equals
# the slot depth (wee_params.SLOT_D) and is used only as a placeholder until the P6 bench test measures it.
PAD_SEAL_GAP_THRESHOLD_M = 0.00015
# V6 vent: pads above -5 kPa(g) 29.74 ms after V6 vents, tee at 0.35 m (wee_calcs_output.txt:60; R15 <= 300 ms).
V6_RELEASE_RAMP_S = 0.030
# UNSOURCED model parameter: pad-manifold pressure collapse time after one pad opens. wee_calcs does not compute it;
# 10 ms is a placeholder (it only has to be shorter than the S5 detection time below).
SEAL_LOSS_COLLAPSE_S = 0.010
# S5 detection is a MODEL PARAMETER set from the wee_calcs result (one pad open, S5 0.35 m from U1: 7.96 ms,
# wee_calcs_output.txt:57), not a simulated result. The sim reports it quantised to the physics step.
S5_FAULT_DETECTION_S = 0.008
S5_FAULT_REQ_MAX_S = 0.050          # ARM-WEE-R03 <= 50 ms (01-requirements/requirements.md:20)


@dataclass(frozen=True)
class FrictionConeResult:
    """Non-inertial fork-frame wafer retention and friction-cone evaluation."""

    a_wafer_m_s2: tuple[float, float, float]
    a_perp_m_s2: float
    a_par_m_s2: tuple[float, float, float]
    a_par_mag_m_s2: float
    normal_force_n: float
    max_friction_force_n: float
    required_tangential_force_n: float
    eta_fric: float
    liftoff: bool
    will_slip: bool
    safety_factor: float


def evaluate_friction_cone(
    a_ee: tuple[float, float, float] | np.ndarray,
    omega: tuple[float, float, float] | np.ndarray,
    alpha: tuple[float, float, float] | np.ndarray,
    r_w: tuple[float, float, float] | np.ndarray,
    n_hat: tuple[float, float, float] | np.ndarray,
    mu_s: float,
    f_vac_n: float = 0.0,
    wafer_mass_kg: float = WAFER_MASS_KG,
    gravity_vec: tuple[float, float, float] | np.ndarray = (0.0, 0.0, -STANDARD_GRAVITY_M_S2),
) -> FrictionConeResult:
    """Evaluate non-inertial wafer retention and friction-cone utilization on the fork pads.

    All 3-vectors (``a_ee``, ``omega``, ``alpha``, ``r_w``, ``n_hat``, ``gravity_vec``) must be
    expressed in the same Cartesian basis (either Deck/World frame or Fork frame).

    Physics:
        a_w     = a_ee + alpha x r_w + omega x (omega x r_w)
        a_eff   = a_w - g
        a_perp  = a_eff . n_hat
        a_par   = a_eff - a_perp * n_hat
        eta_fric = ||a_par|| / (mu_s * (a_perp + F_vac / m_w))
    """
    if mu_s <= 0.0:
        raise ValueError(f"mu_s must be > 0, got {mu_s}")
    if wafer_mass_kg <= 0.0:
        raise ValueError(f"wafer_mass_kg must be > 0, got {wafer_mass_kg}")
    if f_vac_n < 0.0:
        raise ValueError(f"f_vac_n must be >= 0, got {f_vac_n}")

    a_ee_v = np.asarray(a_ee, dtype=float).reshape(3)
    omega_v = np.asarray(omega, dtype=float).reshape(3)
    alpha_v = np.asarray(alpha, dtype=float).reshape(3)
    r_w_v = np.asarray(r_w, dtype=float).reshape(3)
    g_v = np.asarray(gravity_vec, dtype=float).reshape(3)
    n_v = np.asarray(n_hat, dtype=float).reshape(3)
    n_norm = float(np.linalg.norm(n_v))
    if n_norm < 1e-12:
        raise ValueError("Pad normal n_hat must be non-zero.")
    n_u = n_v / n_norm

    # Non-inertial transport acceleration of the wafer CoM rigidly riding on the fork
    a_euler = np.cross(alpha_v, r_w_v)
    a_centripetal = np.cross(omega_v, np.cross(omega_v, r_w_v))
    a_w = a_ee_v + a_euler + a_centripetal

    # Effective specific contact reaction required to hold wafer fixed on pads
    a_eff = a_w - g_v
    a_perp = float(np.dot(a_eff, n_u))
    a_par = a_eff - a_perp * n_u
    a_par_mag = float(np.linalg.norm(a_par))

    eff_normal_accel = a_perp + (f_vac_n / wafer_mass_kg)
    liftoff = eff_normal_accel <= 0.0
    normal_force_n = 0.0 if liftoff else wafer_mass_kg * eff_normal_accel
    max_fric_n = mu_s * normal_force_n
    req_tang_n = wafer_mass_kg * a_par_mag

    if liftoff:
        eta_fric = math.inf
        will_slip = True
        safety_factor = 0.0
    else:
        eta_fric = a_par_mag / (mu_s * eff_normal_accel)
        will_slip = eta_fric > 1.0
        safety_factor = math.inf if eta_fric <= 1e-15 else (1.0 / eta_fric)

    return FrictionConeResult(
        a_wafer_m_s2=(float(a_w[0]), float(a_w[1]), float(a_w[2])),
        a_perp_m_s2=a_perp,
        a_par_m_s2=(float(a_par[0]), float(a_par[1]), float(a_par[2])),
        a_par_mag_m_s2=a_par_mag,
        normal_force_n=normal_force_n,
        max_friction_force_n=max_fric_n,
        required_tangential_force_n=req_tang_n,
        eta_fric=eta_fric,
        liftoff=liftoff,
        will_slip=will_slip,
        safety_factor=safety_factor,
    )


def critical_tilt_deg(
    mu_s: float,
    f_vac_n: float = 0.0,
    wafer_mass_kg: float = WAFER_MASS_KG,
    gravity_m_s2: float = STANDARD_GRAVITY_M_S2,
) -> float:
    """Analytical static critical tilt angle [deg] at slip onset.

    For Regime 1 (``f_vac_n = 0``), returns exact ``arctan(mu_s)`` in degrees.
    For Regime 2 (``f_vac_n > 0``), solves ``sin(theta) = mu_s * (cos(theta) + F_vac / (m_w g))``.
    If vacuum holds even when fully inverted, returns ``180.0`` deg.
    """
    if mu_s <= 0.0:
        raise ValueError(f"mu_s must be > 0, got {mu_s}")
    if f_vac_n < 0.0:
        raise ValueError(f"f_vac_n must be >= 0, got {f_vac_n}")
    if f_vac_n == 0.0:
        return math.degrees(math.atan(mu_s))

    # sin(theta) - mu_s * cos(theta) = mu_s * c, where c = F_vac / (m_w * g)
    # R * sin(theta - phi) = mu_s * c, R = sqrt(1 + mu_s^2), phi = atan(mu_s)
    c = f_vac_n / (wafer_mass_kg * gravity_m_s2)
    rhs = (mu_s * c) / math.hypot(1.0, mu_s)
    if rhs >= 1.0:
        return 180.0
    theta_rad = math.atan(mu_s) + math.asin(rhs)
    return min(180.0, math.degrees(theta_rad))


def critical_lateral_accel_m_s2(
    mu_s: float,
    f_vac_n: float = 0.0,
    wafer_mass_kg: float = WAFER_MASS_KG,
    gravity_m_s2: float = STANDARD_GRAVITY_M_S2,
) -> float:
    """Analytical lateral acceleration threshold [m/s^2] for slip on a level fork."""
    if mu_s <= 0.0:
        raise ValueError(f"mu_s must be > 0, got {mu_s}")
    if f_vac_n < 0.0:
        raise ValueError(f"f_vac_n must be >= 0, got {f_vac_n}")
    return mu_s * (gravity_m_s2 + f_vac_n / wafer_mass_kg)


def pad_normal_reactions_n(
    total_normal_force_n: float,
    wafer_offset_fp_xy_m: tuple[float, float] = (0.0, 0.0),
) -> tuple[float, float, float]:
    """Solve static vertical equilibrium across the 3 ESD-PEEK pads (WEE-P01, P02, P03)."""
    pts = np.array([pos[:2] for _, pos in WEE_PADS_FP_M], dtype=float)
    cx, cy = (float(wafer_offset_fp_xy_m[0]), float(wafer_offset_fp_xy_m[1]))
    # [1, 1, 1; x1, x2, x3; y1, y2, y3] @ [N1, N2, N3]^T = [N_tot, N_tot*cx, N_tot*cy]^T
    A = np.array(
        [
            [1.0, 1.0, 1.0],
            [pts[0, 0], pts[1, 0], pts[2, 0]],
            [pts[0, 1], pts[1, 1], pts[2, 1]],
        ],
        dtype=float,
    )
    b = np.array([total_normal_force_n, total_normal_force_n * cx, total_normal_force_n * cy], dtype=float)
    n_vec = np.linalg.solve(A, b)
    return (float(n_vec[0]), float(n_vec[1]), float(n_vec[2]))


@dataclass(frozen=True)
class VacuumSpec:
    """Vacuum retention & fault-detection parameters (ARM-WEE-R03 / R15, ICD-07 V6/S5)."""

    delta_p_pa: float = VACUUM_DELTA_P_PA
    a_eff_total_m2: float = VACUUM_EFFECTIVE_AREA_M2
    seal_gap_threshold_m: float = PAD_SEAL_GAP_THRESHOLD_M
    v6_release_ramp_s: float = V6_RELEASE_RAMP_S
    release_profile: str = "linear"  # "linear" | "exponential"
    seal_loss_collapse_s: float = SEAL_LOSS_COLLAPSE_S
    s5_fault_detection_s: float = S5_FAULT_DETECTION_S
    s5_fault_req_max_s: float = S5_FAULT_REQ_MAX_S

    @property
    def max_hold_force_n(self) -> float:
        """Nominal total vacuum pull-down force ``delta_p * A_eff`` (1.59 N)."""
        return self.delta_p_pa * self.a_eff_total_m2

    @property
    def per_pad_force_n(self) -> float:
        """Equal share of vacuum pull-down force per ESD-PEEK pad (0.53 N)."""
        return self.max_hold_force_n / 3.0

    def validate(self) -> None:
        if self.delta_p_pa <= 0.0:
            raise ValueError(f"delta_p_pa must be > 0, got {self.delta_p_pa}")
        if self.a_eff_total_m2 <= 0.0:
            raise ValueError(f"a_eff_total_m2 must be > 0, got {self.a_eff_total_m2}")
        if self.seal_gap_threshold_m <= 0.0:
            raise ValueError(f"seal_gap_threshold_m must be > 0, got {self.seal_gap_threshold_m}")
        if self.release_profile not in ("linear", "exponential"):
            raise ValueError(f"Unsupported release_profile: {self.release_profile!r}")
        if self.v6_release_ramp_s <= 0.0:
            raise ValueError(f"v6_release_ramp_s must be > 0, got {self.v6_release_ramp_s}")
        if self.seal_loss_collapse_s <= 0.0:
            raise ValueError(f"seal_loss_collapse_s must be > 0, got {self.seal_loss_collapse_s}")
        if not (0.0 < self.s5_fault_detection_s <= self.s5_fault_req_max_s):
            raise ValueError(
                f"s5_fault_detection_s ({self.s5_fault_detection_s}) must satisfy "
                f"0 < t <= {self.s5_fault_req_max_s} s (ARM-WEE-R03)"
            )


@dataclass(frozen=True)
class VacuumState:
    """Instantaneous telemetry of the ARM-WEE V6/S5 dual-regime vacuum circuit."""

    time_s: float
    commanded_on: bool
    all_pads_sealed: bool
    seal_fault_active: bool
    delta_p_pa: float
    f_vac_total_n: float
    per_pad_force_n: tuple[float, float, float]
    s5_pressure_pa: float
    s5_fault_detected: bool
    fault_detection_latency_s: float | None


class VacuumRetentionModel:
    """Stateful dual-regime vacuum retention, V6 30 ms vent, and S5 8 ms fault detector.

    Modes:
      - Regime 1 (``commanded_on=False``): zero pull-down after 30 ms ``V6`` release ramp.
      - Regime 2 (``commanded_on=True``): applies ``F_vac = delta_P * A_eff = 1.59 N`` when
        all 3 ESD-PEEK pads are within ``gap < 0.15 mm`` and no seal fault is active.
      - Single-pad seal loss (any pad ``gap >= 0.15 mm`` or ``inject_seal_fault()`` while
        ``commanded_on=True``): ``10 ms`` pressure collapse to 0 Pa and ``8 ms`` ``S5``
        sensor fault assertion (meeting ``ARM-WEE-R03 <= 50 ms``).
    """

    def __init__(self, spec: VacuumSpec | None = None) -> None:
        self.spec = spec or VacuumSpec()
        self.spec.validate()
        self._time_s: float = 0.0
        self._commanded_on: bool = False
        self._delta_p_pa: float = 0.0
        self._s5_pressure_pa: float = 0.0
        self._injected_fault_pad: int | None = None
        self._release_active: bool = False
        self._release_elapsed_s: float = 0.0
        self._release_start_p_pa: float = 0.0
        self._fault_active: bool = False
        self._fault_elapsed_s: float = 0.0
        self._fault_start_p_pa: float = 0.0
        self._s5_fault_detected: bool = False
        self._fault_detection_latency_s: float | None = None

    def reset(self, *, vacuum_on: bool = False, sealed: bool = True) -> VacuumState:
        """Reset model to clean steady state (vacuum ON+sealed or OFF)."""
        self._time_s = 0.0
        self._commanded_on = bool(vacuum_on)
        self._injected_fault_pad = None
        self._release_active = False
        self._release_elapsed_s = 0.0
        self._release_start_p_pa = 0.0
        self._fault_active = False
        self._fault_elapsed_s = 0.0
        self._fault_start_p_pa = 0.0
        self._s5_fault_detected = False
        self._fault_detection_latency_s = None
        if vacuum_on and sealed:
            self._delta_p_pa = self.spec.delta_p_pa
            self._s5_pressure_pa = self.spec.delta_p_pa
        else:
            self._delta_p_pa = 0.0
            self._s5_pressure_pa = 0.0
        return self.state(all_pads_sealed=bool(sealed))

    def command_vacuum(self, on: bool) -> None:
        """Energize or de-energize the V6 3/2 solenoid valve."""
        on_b = bool(on)
        if self._commanded_on and not on_b:
            # Start 30 ms V6 release vent ramp; clear any active retention fault
            self._release_active = True
            self._release_elapsed_s = 0.0
            self._release_start_p_pa = self._delta_p_pa
            self._fault_active = False
            self._s5_fault_detected = False
        elif not self._commanded_on and on_b:
            self._release_active = False
            self._release_elapsed_s = 0.0
            self._fault_active = False
            self._fault_elapsed_s = 0.0
            self._s5_fault_detected = False
            self._fault_detection_latency_s = None
        self._commanded_on = on_b

    def inject_seal_fault(self, pad_index: int = 0) -> None:
        """Inject a single-pad seal loss fault on pad ``pad_index`` (0, 1, or 2)."""
        if pad_index not in (0, 1, 2):
            raise ValueError(f"pad_index must be 0, 1, or 2, got {pad_index}")
        self._injected_fault_pad = pad_index

    def clear_seal_fault(self) -> None:
        """Clear an injected single-pad seal loss fault."""
        self._injected_fault_pad = None
        self._fault_active = False
        self._fault_elapsed_s = 0.0
        self._s5_fault_detected = False
        self._fault_detection_latency_s = None

    def state(self, *, all_pads_sealed: bool) -> VacuumState:
        """Build an immutable VacuumState snapshot."""
        f_tot = self._delta_p_pa * self.spec.a_eff_total_m2
        f_pad = f_tot / 3.0
        return VacuumState(
            time_s=self._time_s,
            commanded_on=self._commanded_on,
            all_pads_sealed=all_pads_sealed,
            seal_fault_active=self._fault_active,
            delta_p_pa=self._delta_p_pa,
            f_vac_total_n=f_tot,
            per_pad_force_n=(f_pad, f_pad, f_pad),
            s5_pressure_pa=self._s5_pressure_pa,
            s5_fault_detected=self._s5_fault_detected,
            fault_detection_latency_s=self._fault_detection_latency_s,
        )

    def step(
        self,
        dt: float,
        pad_gaps_m: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> VacuumState:
        """Advance the vacuum circuit by ``dt`` seconds given the 3 pad-to-wafer gaps [m]."""
        if dt <= 0.0:
            raise ValueError(f"dt must be > 0, got {dt}")
        if len(pad_gaps_m) != 3:
            raise ValueError(f"Expected 3 pad gaps, got {len(pad_gaps_m)}")

        self._time_s += dt
        gaps_ok = all(g < self.spec.seal_gap_threshold_m for g in pad_gaps_m)
        all_sealed = gaps_ok and (self._injected_fault_pad is None)

        if self._commanded_on:
            if all_sealed:
                self._fault_active = False
                self._fault_elapsed_s = 0.0
                self._s5_fault_detected = False
                self._delta_p_pa = self.spec.delta_p_pa
                self._s5_pressure_pa = self.spec.delta_p_pa
            else:
                if not self._fault_active:
                    self._fault_active = True
                    self._fault_elapsed_s = 0.0
                    self._fault_start_p_pa = self._delta_p_pa
                    self._s5_fault_detected = False
                    self._fault_detection_latency_s = None
                self._fault_elapsed_s += dt
                # 10 ms single-pad seal loss pressure collapse at pad manifold
                frac_collapse = min(1.0, self._fault_elapsed_s / self.spec.seal_loss_collapse_s)
                self._delta_p_pa = max(0.0, self._fault_start_p_pa * (1.0 - frac_collapse))
                # S5 sensor at 0.35 m wrist line lags slightly and asserts fault at 8.0 ms
                frac_s5 = min(1.0, self._fault_elapsed_s / self.spec.s5_fault_detection_s)
                self._s5_pressure_pa = max(0.0, self._fault_start_p_pa * (1.0 - frac_s5))
                if (
                    not self._s5_fault_detected
                    and self._fault_elapsed_s + 1e-12 >= self.spec.s5_fault_detection_s
                ):
                    self._s5_fault_detected = True
                    self._fault_detection_latency_s = self._fault_elapsed_s
        else:
            if self._release_active:
                self._release_elapsed_s += dt
                if self.spec.release_profile == "linear":
                    frac = min(1.0, self._release_elapsed_s / self.spec.v6_release_ramp_s)
                    self._delta_p_pa = max(0.0, self._release_start_p_pa * (1.0 - frac))
                else:
                    # Exponential decay with tau = T_release / 3 (~95% decayed at 30 ms, clamped to 0 after)
                    if self._release_elapsed_s >= self.spec.v6_release_ramp_s:
                        self._delta_p_pa = 0.0
                    else:
                        tau = self.spec.v6_release_ramp_s / 3.0
                        self._delta_p_pa = self._release_start_p_pa * math.exp(-self._release_elapsed_s / tau)
                self._s5_pressure_pa = self._delta_p_pa
                if self._release_elapsed_s + 1e-12 >= self.spec.v6_release_ramp_s:
                    self._delta_p_pa = 0.0
                    self._s5_pressure_pa = 0.0
                    self._release_active = False
            else:
                self._delta_p_pa = 0.0
                self._s5_pressure_pa = 0.0

        return self.state(all_pads_sealed=all_sealed)


DEFAULT_VACUUM_SPEC = VacuumSpec()
