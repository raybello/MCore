"""PhysX 5 TGS high-fidelity contact solver, contact material, and wafer contact specs.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)
ADR: ``00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md``

Pure-Python configuration schemas and Phase 2 validation report validators (zero GPU or
Omniverse runtime dependencies so Linux/macOS CI runs unit tests cleanly).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .kinematics_ref import WAFER_100MM, WEE_PADS_FP_M
from .sources import pad_friction_mu

STANDARD_GRAVITY_M_S2 = 9.80665

# ESD-PEEK pad to Si wafer backside static friction (min, nominal, max) = wee_params.MU_PEEK_SI (UNVERIFIED there:
# coupon test in ARM-WEE 05-verification). Read from the source file, not copied.
_MU = pad_friction_mu()
PEEK_STATIC_FRICTION_SOURCE = _MU.ref
PEEK_STATIC_FRICTION_MIN = float(_MU.value[0])
PEEK_STATIC_FRICTION_NOMINAL = float(_MU.value[1])
PEEK_STATIC_FRICTION_MAX = float(_MU.value[2])
PEEK_STATIC_FRICTION_SWEEP: tuple[float, float, float] = (
    PEEK_STATIC_FRICTION_MIN,
    PEEK_STATIC_FRICTION_NOMINAL,
    PEEK_STATIC_FRICTION_MAX,
)
# mu_d / mu_s: NO SOURCE exists for PEEK/Si sliding friction. PhysX 5 switches a contact patch to mu_d as soon as
# it creeps, so the simulated slip onset tracks mu_d, not mu_s (measured in benchmarks/p2_physics_validation.md
# section 2: ratio 0.85 -> onset at tan(theta) = 0.86-0.89 mu_s; ratio 1.0 -> onset at arctan(mu_s) -0.18..+0.10 deg).
# The model default is therefore mu_d = mu_s, so the onset matches the Coulomb limit the ARM-WEE / ARM-INT calcs use.
# Domain randomisation spans PEEK_DYNAMIC_FRICTION_RATIO_RANGE (lower end = earlier, conservative slip).
PEEK_DYNAMIC_FRICTION_RATIO = 1.0
PEEK_DYNAMIC_FRICTION_RATIO_RANGE: tuple[float, float] = (0.85, 1.0)

# Wafer collision hull (contact dynamics only; the P3 clearance engine must use the true 0.525 mm wafer).
# PhysX convex cooking drops hulls thinner than its plane tolerance (PxCookingParams::planeTolerance 0.0007 x
# tolerance length 1 m = 0.7 mm): measured on 3 separate pads, 0.525 / 0.55 / 0.60 mm fall through, 0.70 mm sinks
# 0.56 mm, 0.80 mm and thicker hold. 1.0 mm keeps 0.2 mm margin; bottom face stays at the real underside (z = 0).
WAFER_COLLISION_THICKNESS_M = 0.0010
WAFER_MIN_COOKABLE_HULL_M = 0.0008

# Phase 2 quantitative acceptance gates (MCORE-264)
TEST_A_MAX_TILT_ERR_DEG = 0.50
TEST_A_SLIP_THRESHOLD_MM = 0.20
TEST_B_ACCEL_LEVELS_M_S2: tuple[float, ...] = (0.5, 1.0, 1.5, 2.0, 2.5)
TEST_B_THRESHOLD_TOL_REL = 0.05
TEST_B_S5_DETECT_MAX_MS = 50.0
TEST_B_S5_NOMINAL_MS = 8.0
TEST_C_MAX_PENETRATION_MM = 0.05
TEST_C_MAX_LATERAL_SHIFT_MM = 0.10
# Wafer hand-off stations in 00-program/layout/placements.yaml `handoffs:` (WIO-CAS, WIO-PAL, CTS-SPN, WET-BNC,
# CUR-HOT, PRS-CHK): every one is tested.
TEST_C_MIN_CHUCKS = 6


@dataclass(frozen=True)
class PhysxSolverSpec:
    """PhysX 5 TGS solver settings for wafer-on-fork and chuck contact fidelity."""

    name: str = "training_default"
    solver_type: str = "TGS"
    physics_dt_s: float = 1.0 / 240.0
    substeps: int = 4
    min_position_iteration_count: int = 16
    min_velocity_iteration_count: int = 4
    enable_ccd: bool = True
    enable_stabilization: bool = True
    enable_gpu_dynamics: bool = True
    broadphase_type: str = "GPU"
    enable_enhanced_determinism: bool = True
    enable_external_forces_every_iteration: bool = True
    bounce_threshold_velocity_m_s: float = 0.20
    friction_correlation_distance_m: float = 0.025
    friction_offset_threshold_m: float = 0.04
    cfm_scale: float = 0.0
    sleep_threshold: float = 0.0
    stabilization_threshold: float = 0.0
    gravity_m_s2: float = STANDARD_GRAVITY_M_S2

    @property
    def control_dt_s(self) -> float:
        """Outer control / env step duration ``physics_dt_s * substeps`` [s]."""
        return self.physics_dt_s * float(self.substeps)

    @property
    def effective_substep_dt_s(self) -> float:
        """Integration substep duration ``physics_dt_s / substeps`` [s]."""
        return self.physics_dt_s / float(self.substeps)

    @property
    def effective_substep_hz(self) -> float:
        """Effective PhysX integration rate [Hz]."""
        return 1.0 / self.effective_substep_dt_s

    def validate(self) -> None:
        """Raise ValueError if any MCORE-264 PhysX 5 TGS requirement is violated."""
        if self.solver_type != "TGS":
            raise ValueError(f"PhysX 5 solver must be 'TGS', got {self.solver_type!r}")
        if not (0.0 < self.physics_dt_s <= (1.0 / 240.0) + 1e-12):
            raise ValueError(f"physics_dt_s must be <= 1/240 s, got {self.physics_dt_s}")
        if self.substeps < 4:
            raise ValueError(f"substeps must be >= 4, got {self.substeps}")
        if self.min_position_iteration_count < 16:
            raise ValueError(
                f"min_position_iteration_count must be >= 16, got {self.min_position_iteration_count}"
            )
        if self.min_velocity_iteration_count < 4:
            raise ValueError(
                f"min_velocity_iteration_count must be >= 4, got {self.min_velocity_iteration_count}"
            )
        if not self.enable_ccd:
            raise ValueError("enable_ccd must be True for thin 0.525 mm wafer contact.")
        if not self.enable_stabilization:
            raise ValueError("enable_stabilization must be True for zero-jitter wafer resting.")
        if self.gravity_m_s2 <= 0.0:
            raise ValueError(f"gravity_m_s2 must be > 0, got {self.gravity_m_s2}")

    def to_physx_scene_dict(self) -> dict[str, Any]:
        """Serialize solver parameters for PhysxSceneAPI / SimulationContext setup."""
        self.validate()
        return {
            "solver_type": self.solver_type,
            "physics_dt_s": self.physics_dt_s,
            "substeps": self.substeps,
            "control_dt_s": self.control_dt_s,
            "effective_substep_dt_s": self.effective_substep_dt_s,
            "effective_substep_hz": self.effective_substep_hz,
            "min_position_iteration_count": self.min_position_iteration_count,
            "min_velocity_iteration_count": self.min_velocity_iteration_count,
            "enable_ccd": self.enable_ccd,
            "enable_stabilization": self.enable_stabilization,
            "enable_gpu_dynamics": self.enable_gpu_dynamics,
            "broadphase_type": self.broadphase_type,
            "enable_enhanced_determinism": self.enable_enhanced_determinism,
            "enable_external_forces_every_iteration": self.enable_external_forces_every_iteration,
            "bounce_threshold_velocity_m_s": self.bounce_threshold_velocity_m_s,
            "friction_correlation_distance_m": self.friction_correlation_distance_m,
            "friction_offset_threshold_m": self.friction_offset_threshold_m,
            "cfm_scale": self.cfm_scale,
            "sleep_threshold": self.sleep_threshold,
            "stabilization_threshold": self.stabilization_threshold,
            "gravity_m_s2": self.gravity_m_s2,
        }


@dataclass(frozen=True)
class ContactMaterialSpec:
    """PhysX 5 rigid contact material configuration for wafer-on-pad / chuck contact."""

    name: str = "si_wafer_on_esd_peek"
    static_friction: float = PEEK_STATIC_FRICTION_NOMINAL
    dynamic_friction: float = PEEK_STATIC_FRICTION_NOMINAL * PEEK_DYNAMIC_FRICTION_RATIO
    restitution: float = 0.0
    friction_combine_mode: str = "min"
    restitution_combine_mode: str = "min"
    friction_type: str = "patch"
    use_gpu_patch_friction: bool = True
    enable_torsional_patch_friction: bool = True
    torsional_patch_radius_m: float = 0.002
    min_torsional_patch_radius_m: float = 0.001
    contact_offset_m: float = 0.0005
    rest_offset_m: float = 0.0
    compliant_contact_stiffness: float = 0.0
    compliant_contact_damping: float = 0.0

    def validate(self) -> None:
        """Raise ValueError if contact material violates MCORE-264 requirements."""
        if self.static_friction <= 0.0:
            raise ValueError(f"static_friction must be > 0, got {self.static_friction}")
        if not (0.0 < self.dynamic_friction <= self.static_friction + 1e-12):
            raise ValueError(
                f"dynamic_friction ({self.dynamic_friction}) must lie in (0, static_friction={self.static_friction}]"
            )
        if abs(self.restitution) > 1e-12:
            raise ValueError(f"restitution must be 0.0 for zero-bounce wafer seating, got {self.restitution}")
        if self.friction_combine_mode != "min":
            raise ValueError(f"friction_combine_mode must be 'min', got {self.friction_combine_mode!r}")
        if self.restitution_combine_mode != "min":
            raise ValueError(f"restitution_combine_mode must be 'min', got {self.restitution_combine_mode!r}")
        if self.friction_type != "patch" or not self.use_gpu_patch_friction:
            raise ValueError("GPU patch friction ('patch', use_gpu_patch_friction=True) is required.")
        if not self.enable_torsional_patch_friction or self.torsional_patch_radius_m <= 0.0:
            raise ValueError("Torsional patch friction with positive torsional_patch_radius_m is required.")
        if not (0.0 <= self.rest_offset_m < self.contact_offset_m):
            raise ValueError(
                f"Expected 0 <= rest_offset_m ({self.rest_offset_m}) < contact_offset_m ({self.contact_offset_m})"
            )

    def to_physx_material_dict(self) -> dict[str, Any]:
        """Serialize material attributes for UsdPhysics.MaterialAPI / PhysxMaterialAPI."""
        self.validate()
        return {
            "name": self.name,
            "static_friction": self.static_friction,
            "dynamic_friction": self.dynamic_friction,
            "restitution": self.restitution,
            "friction_combine_mode": self.friction_combine_mode,
            "restitution_combine_mode": self.restitution_combine_mode,
            "friction_type": self.friction_type,
            "use_gpu_patch_friction": self.use_gpu_patch_friction,
            "enable_torsional_patch_friction": self.enable_torsional_patch_friction,
            "torsional_patch_radius_m": self.torsional_patch_radius_m,
            "min_torsional_patch_radius_m": self.min_torsional_patch_radius_m,
            "contact_offset_m": self.contact_offset_m,
            "rest_offset_m": self.rest_offset_m,
            "compliant_contact_stiffness": self.compliant_contact_stiffness,
            "compliant_contact_damping": self.compliant_contact_damping,
        }


def make_wafer_peek_material(
    mu_s: float = PEEK_STATIC_FRICTION_NOMINAL,
    *,
    dynamic_ratio: float = PEEK_DYNAMIC_FRICTION_RATIO,
    torsional_patch_radius_m: float = 0.002,
    contact_offset_m: float = 0.0005,
    rest_offset_m: float = 0.0,
) -> ContactMaterialSpec:
    """Create a validated ESD-PEEK / Si wafer contact material for a given ``mu_s``."""
    mat = ContactMaterialSpec(
        name=f"si_wafer_esd_peek_mu_{int(round(mu_s * 100)):02d}",
        static_friction=float(mu_s),
        dynamic_friction=float(mu_s * dynamic_ratio),
        restitution=0.0,
        friction_combine_mode="min",
        restitution_combine_mode="min",
        friction_type="patch",
        use_gpu_patch_friction=True,
        enable_torsional_patch_friction=True,
        torsional_patch_radius_m=float(torsional_patch_radius_m),
        min_torsional_patch_radius_m=min(0.001, float(torsional_patch_radius_m)),
        contact_offset_m=float(contact_offset_m),
        rest_offset_m=float(rest_offset_m),
    )
    mat.validate()
    return mat


@dataclass(frozen=True)
class WaferContactSpec:
    """Physical and collision-calibration specification for the 100 mm Si wafer on 3 PEEK pads."""

    diameter_m: float = WAFER_100MM.diameter_m
    visual_thickness_m: float = WAFER_100MM.thickness_m
    collision_thickness_m: float = WAFER_COLLISION_THICKNESS_M
    bottom_contact_z_m: float = 0.0
    mass_kg: float = WAFER_100MM.mass_kg
    inertia_diag_kg_m2: tuple[float, float, float] = WAFER_100MM.inertia_diag_kg_m2
    pad_radius_m: float = 0.0485
    pad_positions_fp_m: tuple[tuple[float, float, float], ...] = tuple(pos for _, pos in WEE_PADS_FP_M)
    mu_static_range: tuple[float, float] = (PEEK_STATIC_FRICTION_MIN, PEEK_STATIC_FRICTION_MAX)
    dynamic_to_static_ratio: float = PEEK_DYNAMIC_FRICTION_RATIO

    @property
    def radius_m(self) -> float:
        return 0.5 * self.diameter_m

    @property
    def com_local_m(self) -> tuple[float, float, float]:
        """Wafer CoM in wafer local frame (bottom plane at ``z = bottom_contact_z_m``)."""
        return (0.0, 0.0, self.bottom_contact_z_m + 0.5 * self.visual_thickness_m)

    @property
    def analytical_thin_disk_inertia_kg_m2(self) -> tuple[float, float, float]:
        """Exact analytical thin-disk moments: ``Ixx = Iyy = 1/4 m R^2``, ``Izz = 1/2 m R^2``."""
        r = self.radius_m
        ixx = 0.25 * self.mass_kg * r * r
        izz = 0.5 * self.mass_kg * r * r
        return (ixx, ixx, izz)

    def validate(self, rel_tol: float = 1e-6) -> None:
        """Verify mass, analytical thin-disk inertia, pad radius, and bottom-plane alignment."""
        if abs(self.mass_kg - WAFER_100MM.mass_kg) > 1e-9:
            raise ValueError(
                f"Wafer mass must equal the ICD-03 / wee_params value {WAFER_100MM.mass_kg} kg, got {self.mass_kg}"
            )
        if abs(self.visual_thickness_m - WAFER_100MM.thickness_m) > 1e-9:
            raise ValueError(
                f"Wafer visual thickness must be {WAFER_100MM.thickness_m} m, got {self.visual_thickness_m}"
            )
        if self.collision_thickness_m < self.visual_thickness_m - 1e-12:
            raise ValueError("collision_thickness_m cannot be thinner than visual_thickness_m")
        if self.collision_thickness_m < WAFER_MIN_COOKABLE_HULL_M - 1e-12:
            raise ValueError(
                f"collision_thickness_m {self.collision_thickness_m} is below the PhysX cookable hull "
                f"{WAFER_MIN_COOKABLE_HULL_M} m (thinner hulls fall through the pads)"
            )
        if abs(self.bottom_contact_z_m) > 1e-12:
            raise ValueError(f"Bottom contact plane must stay at z=0.0 m, got {self.bottom_contact_z_m}")
        expected = self.analytical_thin_disk_inertia_kg_m2
        for axis_name, actual, target in zip(("Ixx", "Iyy", "Izz"), self.inertia_diag_kg_m2, expected):
            if not math.isclose(actual, target, rel_tol=rel_tol, abs_tol=1e-15):
                raise ValueError(f"Wafer {axis_name}={actual:.6e} does not match thin-disk {target:.6e}")
        if len(self.pad_positions_fp_m) != 3:
            raise ValueError(f"Expected 3 ESD-PEEK pads, got {len(self.pad_positions_fp_m)}")
        for idx, (x, y, z) in enumerate(self.pad_positions_fp_m):
            r_pad = math.hypot(x, y)
            if abs(r_pad - self.pad_radius_m) > 1.5e-4:
                raise ValueError(f"Pad {idx} radius {r_pad:.6f} m differs from {self.pad_radius_m:.6f} m")
            if abs(z) > 1e-12:
                raise ValueError(f"Pad {idx} top plane must lie at z=0.0 in Fp, got {z}")


# Canonical Phase 2 solver & material presets
TRAINING_SOLVER_SPEC = PhysxSolverSpec(
    name="training_default_240hz",
    solver_type="TGS",
    physics_dt_s=1.0 / 240.0,
    substeps=4,
    min_position_iteration_count=16,
    min_velocity_iteration_count=4,
    enable_ccd=True,
    enable_stabilization=True,
)

HIGH_PRECISION_SOLVER_SPEC = PhysxSolverSpec(
    name="validation_high_precision_480hz",
    solver_type="TGS",
    physics_dt_s=1.0 / 480.0,
    substeps=4,
    min_position_iteration_count=32,
    min_velocity_iteration_count=4,
    enable_ccd=True,
    enable_stabilization=True,
)

DEFAULT_WAFER_PEEK_MATERIAL = make_wafer_peek_material(PEEK_STATIC_FRICTION_NOMINAL)
DEFAULT_WAFER_CONTACT_SPEC = WaferContactSpec()


# ------------------------------------------------------------------ Phase 2 Report Validator
@dataclass(frozen=True)
class P2PhysicsValidationSummary:
    """Typed summary of ``benchmarks/p2_physics_validation.json``."""

    plane_item: str
    test_a_levels_passed: int
    test_a_levels_total: int
    test_a_max_angle_err_deg: float
    test_b_vac_off_threshold_err_pct: float
    test_b_vac_on_zero_slip: bool
    test_b_s5_detect_ms: float
    test_b_passed: bool
    test_c_chucks_tested: int
    test_c_chucks_passed: int
    test_c_max_penetration_mm: float
    test_c_max_lateral_shift_mm: float
    passed: bool

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> P2PhysicsValidationSummary:
        ta = payload["test_a_tilt_slide"]
        tb = payload["test_b_lateral_impulse"]
        tc = payload["test_c_chuck_seating"]
        return cls(
            plane_item=str(payload["plane_item"]),
            test_a_levels_passed=int(ta["levels_passed"]),
            test_a_levels_total=int(ta["levels_total"]),
            test_a_max_angle_err_deg=float(ta["max_abs_angle_err_deg"]),
            test_b_vac_off_threshold_err_pct=float(tb["vacuum_off"]["threshold_err_pct"]),
            test_b_vac_on_zero_slip=bool(tb["vacuum_on"]["all_zero_slip"]),
            test_b_s5_detect_ms=float(tb["vacuum_failure_fault"]["s5_detect_ms"]),
            test_b_passed=bool(tb["passed"]),
            test_c_chucks_tested=int(tc["chucks_tested"]),
            test_c_chucks_passed=int(tc["chucks_passed"]),
            test_c_max_penetration_mm=float(tc["max_steady_penetration_mm"]),
            test_c_max_lateral_shift_mm=float(tc["max_release_lateral_shift_mm"]),
            passed=bool(payload["passed"]),
        )

    def meets_phase2_criteria(self) -> bool:
        """Check all MCORE-264 Phase 2 quantitative validation pass gates."""
        return (
            self.plane_item == "MCORE-264"
            and self.passed
            and self.test_a_levels_total >= 3
            and self.test_a_levels_passed == self.test_a_levels_total
            and self.test_a_max_angle_err_deg <= TEST_A_MAX_TILT_ERR_DEG
            and self.test_b_passed
            and abs(self.test_b_vac_off_threshold_err_pct) <= TEST_B_THRESHOLD_TOL_REL * 100.0
            and self.test_b_vac_on_zero_slip
            and 0.0 < self.test_b_s5_detect_ms <= TEST_B_S5_DETECT_MAX_MS
            and self.test_c_chucks_tested >= TEST_C_MIN_CHUCKS
            and self.test_c_chucks_passed == self.test_c_chucks_tested
            and self.test_c_max_penetration_mm < TEST_C_MAX_PENETRATION_MM
            and self.test_c_max_lateral_shift_mm < TEST_C_MAX_LATERAL_SHIFT_MM
        )


def default_p2_validation_path() -> Path:
    return Path(__file__).resolve().parent.parent / "benchmarks" / "p2_physics_validation.json"


def load_p2_validation_report(path: Path | None = None) -> dict[str, Any]:
    target = path or default_p2_validation_path()
    return json.loads(target.read_text(encoding="utf-8"))


def validate_p2_validation_report(payload: dict[str, Any]) -> P2PhysicsValidationSummary:
    summary = P2PhysicsValidationSummary.from_dict(payload)
    if not summary.meets_phase2_criteria():
        raise ValueError(f"Phase 2 physics validation report failed criteria: {summary}")
    return summary
