"""CI-safe (GPU-free) unit tests for Phase 2 PhysX 5 specs, wafer retention physics, and B601-DM actuators.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from mcore_isaac_rl import (
    DEFAULT_ACTUATOR_SPEC,
    DEFAULT_VACUUM_SPEC,
    DEFAULT_WAFER_CONTACT_SPEC,
    DEFAULT_WAFER_PEEK_MATERIAL,
    EFFORT_LIMITS_NM,
    HIGH_PRECISION_SOLVER_SPEC,
    HUB_DEG,
    PARK_DEG,
    PEEK_DYNAMIC_FRICTION_RATIO,
    PEEK_STATIC_FRICTION_SWEEP,
    Q_HI_RAD,
    Q_LO_RAD,
    Q_SOFT_HI_RAD,
    Q_SOFT_LO_RAD,
    STANDARD_GRAVITY_M_S2,
    TCP_SPEED_CAP_WAFER_M_S,
    TRAINING_SOLVER_SPEC,
    VACUUM_HOLD_FORCE_N,
    B601DmActuatorModel,
    B601DmActuatorSpec,
    ContactMaterialSpec,
    ControlLatencyBuffer,
    P2PhysicsValidationSummary,
    PhysxSolverSpec,
    VacuumRetentionModel,
    VacuumSpec,
    WaferContactSpec,
    check_singularity,
    critical_lateral_accel_m_s2,
    critical_tilt_deg,
    evaluate_friction_cone,
    fk_frames_deck,
    load_p2_validation_report,
    make_wafer_peek_material,
    pad_normal_reactions_n,
    position_jacobian_deck,
    validate_p2_validation_report,
)


# ------------------------------------------------------------------ 1. PhysX 5 Solver & Contact Material
def test_solver_presets_and_validation() -> None:
    TRAINING_SOLVER_SPEC.validate()
    HIGH_PRECISION_SOLVER_SPEC.validate()
    assert TRAINING_SOLVER_SPEC.solver_type == "TGS"
    assert math.isclose(TRAINING_SOLVER_SPEC.physics_dt_s, 1.0 / 240.0, rel_tol=1e-9)
    assert math.isclose(HIGH_PRECISION_SOLVER_SPEC.physics_dt_s, 1.0 / 480.0, rel_tol=1e-9)
    assert TRAINING_SOLVER_SPEC.substeps >= 4
    assert HIGH_PRECISION_SOLVER_SPEC.effective_substep_hz == pytest.approx(1920.0)
    scene_dict = HIGH_PRECISION_SOLVER_SPEC.to_physx_scene_dict()
    assert scene_dict["enable_ccd"] is True
    assert scene_dict["enable_stabilization"] is True
    assert scene_dict["min_position_iteration_count"] >= 16
    assert scene_dict["min_velocity_iteration_count"] >= 4

    with pytest.raises(ValueError, match="TGS"):
        PhysxSolverSpec(solver_type="PGS").validate()
    with pytest.raises(ValueError, match="physics_dt_s"):
        PhysxSolverSpec(physics_dt_s=1.0 / 60.0).validate()
    with pytest.raises(ValueError, match="substeps"):
        PhysxSolverSpec(substeps=2).validate()
    with pytest.raises(ValueError, match="min_position_iteration_count"):
        PhysxSolverSpec(min_position_iteration_count=8).validate()
    with pytest.raises(ValueError, match="min_velocity_iteration_count"):
        PhysxSolverSpec(min_velocity_iteration_count=2).validate()
    with pytest.raises(ValueError, match="enable_ccd"):
        PhysxSolverSpec(enable_ccd=False).validate()
    with pytest.raises(ValueError, match="enable_stabilization"):
        PhysxSolverSpec(enable_stabilization=False).validate()
    with pytest.raises(ValueError, match="gravity_m_s2"):
        PhysxSolverSpec(gravity_m_s2=0.0).validate()


def test_contact_material_and_wafer_spec() -> None:
    DEFAULT_WAFER_PEEK_MATERIAL.validate()
    mdict = DEFAULT_WAFER_PEEK_MATERIAL.to_physx_material_dict()
    assert mdict["friction_combine_mode"] == "min"
    assert mdict["restitution_combine_mode"] == "min"
    assert mdict["restitution"] == 0.0
    assert mdict["use_gpu_patch_friction"] is True
    assert mdict["enable_torsional_patch_friction"] is True
    assert mdict["torsional_patch_radius_m"] == pytest.approx(0.002)
    assert mdict["contact_offset_m"] == pytest.approx(0.0005)
    assert mdict["rest_offset_m"] == pytest.approx(0.0)

    for mu_s in PEEK_STATIC_FRICTION_SWEEP:
        mat = make_wafer_peek_material(mu_s)
        assert mat.static_friction == pytest.approx(mu_s)
        assert mat.dynamic_friction == pytest.approx(mu_s * PEEK_DYNAMIC_FRICTION_RATIO)

    with pytest.raises(ValueError, match="static_friction"):
        ContactMaterialSpec(static_friction=0.0).validate()
    with pytest.raises(ValueError, match="dynamic_friction"):
        ContactMaterialSpec(static_friction=0.20, dynamic_friction=0.25).validate()
    with pytest.raises(ValueError, match="restitution"):
        ContactMaterialSpec(restitution=0.1).validate()
    with pytest.raises(ValueError, match="friction_combine_mode"):
        ContactMaterialSpec(friction_combine_mode="average").validate()
    with pytest.raises(ValueError, match="restitution_combine_mode"):
        ContactMaterialSpec(restitution_combine_mode="max").validate()
    with pytest.raises(ValueError, match="GPU patch friction"):
        ContactMaterialSpec(use_gpu_patch_friction=False).validate()
    with pytest.raises(ValueError, match="Torsional patch"):
        ContactMaterialSpec(enable_torsional_patch_friction=False).validate()
    with pytest.raises(ValueError, match="rest_offset_m"):
        ContactMaterialSpec(contact_offset_m=0.0005, rest_offset_m=0.0006).validate()

    DEFAULT_WAFER_CONTACT_SPEC.validate()
    assert DEFAULT_WAFER_CONTACT_SPEC.radius_m == pytest.approx(0.050)
    assert DEFAULT_WAFER_CONTACT_SPEC.com_local_m == pytest.approx((0.0, 0.0, 0.0002625))
    assert DEFAULT_WAFER_CONTACT_SPEC.analytical_thin_disk_inertia_kg_m2 == pytest.approx(
        (6.0e-6, 6.0e-6, 1.2e-5), rel=1e-9
    )

    with pytest.raises(ValueError, match="mass"):
        WaferContactSpec(mass_kg=0.012).validate()
    with pytest.raises(ValueError, match="visual thickness"):
        WaferContactSpec(visual_thickness_m=0.001).validate()
    with pytest.raises(ValueError, match="collision_thickness_m"):
        WaferContactSpec(collision_thickness_m=0.0002).validate()
    with pytest.raises(ValueError, match="cookable"):
        WaferContactSpec(collision_thickness_m=0.0006).validate()
    assert DEFAULT_WAFER_CONTACT_SPEC.collision_thickness_m == pytest.approx(0.0010)
    assert DEFAULT_WAFER_CONTACT_SPEC.mass_kg == pytest.approx(0.0096)
    with pytest.raises(ValueError, match="Bottom contact plane"):
        WaferContactSpec(bottom_contact_z_m=0.001).validate()
    with pytest.raises(ValueError, match="Ixx"):
        WaferContactSpec(inertia_diag_kg_m2=(1e-5, 6.0e-6, 1.2e-5)).validate()


# ------------------------------------------------------------------ 2. Non-Inertial Friction Cone & Vacuum Model
def test_friction_cone_static_tilt_and_lateral_accel() -> None:
    # Regime 1 (F_vac = 0): critical tilt matches arctan(mu_s) in [8.53, 14.04] deg
    assert critical_tilt_deg(0.15) == pytest.approx(8.5307656, abs=1e-4)
    assert critical_tilt_deg(0.20) == pytest.approx(11.3099325, abs=1e-4)
    assert critical_tilt_deg(0.25) == pytest.approx(14.0362435, abs=1e-4)

    # At exact critical tilt, eta_fric == 1.0
    for mu_s in PEEK_STATIC_FRICTION_SWEEP:
        th = math.radians(critical_tilt_deg(mu_s))
        n_hat = (math.sin(th), 0.0, math.cos(th))
        res = evaluate_friction_cone((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), n_hat, mu_s=mu_s, f_vac_n=0.0)
        assert res.eta_fric == pytest.approx(1.0, rel=1e-9)
        assert res.liftoff is False

    # Level fork lateral acceleration at mu_s = 0.20: a_crit = 1.96133 m/s^2
    a_crit = critical_lateral_accel_m_s2(0.20, f_vac_n=0.0)
    assert a_crit == pytest.approx(0.20 * STANDARD_GRAVITY_M_S2, rel=1e-9)
    res_stick = evaluate_friction_cone((1.5, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 1), mu_s=0.20, f_vac_n=0.0)
    res_slip = evaluate_friction_cone((2.0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 1), mu_s=0.20, f_vac_n=0.0)
    assert res_stick.will_slip is False and res_stick.eta_fric < 1.0
    assert res_slip.will_slip is True and res_slip.eta_fric > 1.0

    # Regime 2 (F_vac = 1.59 N): holds easily at 2.5 m/s^2 and even inverted
    assert VACUUM_HOLD_FORCE_N == pytest.approx(1.59, abs=0.005)
    assert critical_tilt_deg(0.20, f_vac_n=VACUUM_HOLD_FORCE_N) == pytest.approx(180.0)
    assert critical_lateral_accel_m_s2(0.20, f_vac_n=VACUUM_HOLD_FORCE_N) > 30.0
    res_vac = evaluate_friction_cone(
        (2.5, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 1), mu_s=0.20, f_vac_n=VACUUM_HOLD_FORCE_N
    )
    assert res_vac.will_slip is False
    assert res_vac.eta_fric < 0.08
    assert res_vac.safety_factor > 12.0

    # Non-inertial Euler + centripetal acceleration on offset wafer CoM
    res_rot = evaluate_friction_cone(
        a_ee=(0.0, 0.0, 0.0),
        omega=(0.0, 0.0, 5.0),
        alpha=(0.0, 0.0, 10.0),
        r_w=(0.1, 0.0, 0.0),
        n_hat=(0.0, 0.0, 1.0),
        mu_s=0.20,
    )
    # a_euler = (0, 1.0, 0), a_centripetal = (-2.5, 0, 0) -> ||a_par|| = hypot(-2.5, 1.0)
    assert res_rot.a_par_mag_m_s2 == pytest.approx(math.hypot(-2.5, 1.0), rel=1e-9)
    assert res_rot.will_slip is True

    # Downward free-fall > 1g causes liftoff when F_vac = 0
    res_lift = evaluate_friction_cone((0, 0, -12.0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 1), mu_s=0.20)
    assert res_lift.liftoff is True
    assert res_lift.will_slip is True
    assert math.isinf(res_lift.eta_fric)

    # 3-pad static equilibrium sums to total normal force with all positive reactions
    n1, n2, n3 = pad_normal_reactions_n(VACUUM_HOLD_FORCE_N + 0.0096 * STANDARD_GRAVITY_M_S2)
    assert n1 > 0.0 and n2 > 0.0 and n3 > 0.0
    assert n1 == pytest.approx(n2, rel=1e-9)
    assert (n1 + n2 + n3) == pytest.approx(VACUUM_HOLD_FORCE_N + 0.0096 * STANDARD_GRAVITY_M_S2, rel=1e-9)

    with pytest.raises(ValueError, match="mu_s"):
        evaluate_friction_cone((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 1), mu_s=0.0)
    with pytest.raises(ValueError, match="n_hat"):
        evaluate_friction_cone((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), mu_s=0.2)


def test_dual_regime_vacuum_release_and_fault_detection() -> None:
    DEFAULT_VACUUM_SPEC.validate()
    assert DEFAULT_VACUUM_SPEC.max_hold_force_n == pytest.approx(VACUUM_HOLD_FORCE_N, abs=1e-12)
    assert DEFAULT_VACUUM_SPEC.per_pad_force_n == pytest.approx(VACUUM_HOLD_FORCE_N / 3.0, abs=1e-12)

    # Test 1: V6 30 ms linear release ramp (no false S5 fault on commanded vent)
    model = VacuumRetentionModel(DEFAULT_VACUUM_SPEC)
    st = model.reset(vacuum_on=True, sealed=True)
    assert st.f_vac_total_n == pytest.approx(VACUUM_HOLD_FORCE_N)
    model.command_vacuum(False)
    for _ in range(15):
        st = model.step(0.001, (0.0, 0.0, 0.0))
    assert st.f_vac_total_n == pytest.approx(VACUUM_HOLD_FORCE_N * 0.5, rel=1e-3)
    assert st.s5_fault_detected is False
    for _ in range(15):
        st = model.step(0.001, (0.0, 0.0, 0.0))
    assert st.f_vac_total_n == pytest.approx(0.0, abs=1e-9)
    assert st.s5_fault_detected is False

    # Test 2: V6 exponential release profile
    exp_model = VacuumRetentionModel(VacuumSpec(release_profile="exponential"))
    exp_model.reset(vacuum_on=True, sealed=True)
    exp_model.command_vacuum(False)
    st_mid = exp_model.step(0.010, (0.0, 0.0, 0.0))
    assert st_mid.f_vac_total_n == pytest.approx(VACUUM_HOLD_FORCE_N * math.exp(-1.0), rel=1e-3)
    st_end = exp_model.step(0.020, (0.0, 0.0, 0.0))
    assert st_end.f_vac_total_n == pytest.approx(0.0, abs=1e-9)

    # Test 3: Single-pad seal loss -> 10 ms pressure collapse + 8 ms S5 fault detection (<= 50 ms)
    model.reset(vacuum_on=True, sealed=True)
    detect_ms = None
    for step_i in range(1, 16):
        # Pad 0 lifts to 0.20 mm >= 0.15 mm seal threshold
        st = model.step(0.001, (0.00020, 0.0, 0.0))
        if st.s5_fault_detected and detect_ms is None:
            detect_ms = step_i
        if step_i == 5:
            assert st.f_vac_total_n == pytest.approx(VACUUM_HOLD_FORCE_N * 0.5, rel=1e-3)
        if step_i == 10:
            assert st.f_vac_total_n == pytest.approx(0.0, abs=1e-9)
    assert detect_ms == 8
    assert st.fault_detection_latency_s == pytest.approx(0.008, abs=1e-9)

    # Test 4: Explicit injected fault & clear
    model.reset(vacuum_on=True, sealed=True)
    model.inject_seal_fault(pad_index=2)
    for _ in range(8):
        st = model.step(0.001, (0.0, 0.0, 0.0))
    assert st.s5_fault_detected is True
    model.clear_seal_fault()
    st = model.step(0.001, (0.0, 0.0, 0.0))
    assert st.all_pads_sealed is True and st.f_vac_total_n == pytest.approx(VACUUM_HOLD_FORCE_N)

    with pytest.raises(ValueError, match="pad_index"):
        model.inject_seal_fault(pad_index=3)
    with pytest.raises(ValueError, match="s5_fault_detection_s"):
        VacuumSpec(s5_fault_detection_s=0.060).validate()


# ------------------------------------------------------------------ 3. reBot B601-DM Actuator Dynamics
def test_actuator_spec_and_validation() -> None:
    DEFAULT_ACTUATOR_SPEC.validate()
    assert DEFAULT_ACTUATOR_SPEC.effort_limits_nm == (27.0, 27.0, 27.0, 7.0, 7.0, 7.0)
    assert DEFAULT_ACTUATOR_SPEC.effort_limits_nm == EFFORT_LIMITS_NM
    assert DEFAULT_ACTUATOR_SPEC.tcp_speed_cap_wafer_m_s <= 0.250
    assert DEFAULT_ACTUATOR_SPEC.control_latency_steps == 1
    assert len(DEFAULT_ACTUATOR_SPEC.to_physx_joint_dicts()) == 6
    assert DEFAULT_ACTUATOR_SPEC.tcp_speed_cap_for_class("corridor") == pytest.approx(0.020)
    assert DEFAULT_ACTUATOR_SPEC.tcp_speed_cap_for_class("final") == pytest.approx(0.005)

    with pytest.raises(ValueError, match="effort_limits_nm"):
        B601DmActuatorSpec(effort_limits_nm=(30.0, 27.0, 27.0, 7.0, 7.0, 7.0)).validate()
    with pytest.raises(ValueError, match="clamp unclamped URDF"):
        B601DmActuatorSpec(operational_velocity_limits_rad_s=(60.0, 1.5, 1.8, 2.5, 2.5, 3.0)).validate()
    with pytest.raises(ValueError, match="tcp_speed_cap_wafer_m_s"):
        B601DmActuatorSpec(tcp_speed_cap_wafer_m_s=0.350).validate()
    with pytest.raises(ValueError, match="control_latency_steps"):
        B601DmActuatorSpec(control_latency_steps=0).validate()
    with pytest.raises(ValueError, match="min_singularity_sigma_m_rad"):
        B601DmActuatorSpec(min_singularity_sigma_m_rad=0.05).validate()


def test_position_jacobian_matches_finite_differences_and_singularity() -> None:
    q = np.radians(HUB_DEG)
    J = position_jacobian_deck(q, frame="wee_pad_center")
    assert J.shape == (3, 6)

    # Verify analytical geometric Jacobian against central finite differences (< 1e-7 m/rad)
    eps = 1e-6
    J_fd = np.zeros((3, 6), dtype=float)
    for i in range(6):
        qp = q.copy()
        qm = q.copy()
        qp[i] += eps
        qm[i] -= eps
        pp = fk_frames_deck(qp)["wee_pad_center"][:3, 3]
        pm = fk_frames_deck(qm)["wee_pad_center"][:3, 3]
        J_fd[:, i] = (pp - pm) / (2.0 * eps)
    np.testing.assert_allclose(J, J_fd, atol=1e-7, rtol=1e-6)

    hub_s = check_singularity(q)
    park_s = check_singularity(np.radians(PARK_DEG))
    assert hub_s.sigma_min_m_rad >= 0.10 and hub_s.near_singularity is False
    assert park_s.sigma_min_m_rad > 0.0 and park_s.condition_number >= 1.0


def test_actuator_latency_soft_limits_tcp_cap_and_torque_saturation() -> None:
    buf = ControlLatencyBuffer(latency_steps=1)
    q0 = np.radians(HUB_DEG)
    q1 = q0 + np.array([0.2, 0.0, 0.0, 0.0, 0.0, 0.0])
    buf.reset(q0)
    # First push returns q0 (1-step latency), second returns q1
    np.testing.assert_allclose(buf.push_and_pop(q1), q0)
    np.testing.assert_allclose(buf.push_and_pop(q1), q1)

    model = B601DmActuatorModel(DEFAULT_ACTUATOR_SPEC)
    model.reset(q0)

    # First step after step-target stays at q0 due to 1-step latency
    target_out_of_bounds = Q_HI_RAD + 0.5
    fc0 = model.filter_command(target_out_of_bounds, dt=0.01, wafer_carry=True)
    np.testing.assert_allclose(fc0.q_cmd_rad, q0, atol=1e-12)

    # Subsequent steps move toward clamped target while respecting soft limits & <= 250 mm/s TCP cap
    seen_soft_clamp = False
    for _ in range(60):
        fc = model.filter_command(target_out_of_bounds, dt=0.01, wafer_carry=True)
        seen_soft_clamp = seen_soft_clamp or fc.soft_limit_clamped
        assert np.all(fc.q_cmd_rad >= Q_SOFT_LO_RAD - 1e-9)
        assert np.all(fc.q_cmd_rad <= Q_SOFT_HI_RAD + 1e-9)
        assert fc.tcp_speed_m_s <= TCP_SPEED_CAP_WAFER_M_S + 1e-6
    assert seen_soft_clamp is True

    # Torque law saturates strictly within URDF effort limits [27, 27, 27, 7, 7, 7] Nm
    tau = model.compute_torque(q_rad=Q_LO_RAD, qd_rad_s=np.zeros(6), q_des_rad=Q_HI_RAD)
    np.testing.assert_allclose(tau, np.array(EFFORT_LIMITS_NM), atol=1e-9)

    # Viscous + Coulomb friction opposes motion when holding zero position error
    tau_drag = model.compute_torque(q_rad=q0, qd_rad_s=np.ones(6), q_des_rad=q0, qd_des_rad_s=np.ones(6))
    assert np.all(tau_drag < 0.0)


# ------------------------------------------------------------------ 4. Phase 2 Validation Report Integrity
def test_p2_physics_validation_report_passes_all_gates() -> None:
    report = load_p2_validation_report()
    summary = validate_p2_validation_report(report)
    assert isinstance(summary, P2PhysicsValidationSummary)
    assert summary.plane_item == "MCORE-264"
    assert summary.passed is True
    assert summary.test_a_levels_passed == summary.test_a_levels_total >= 3
    assert summary.test_a_max_angle_err_deg <= 0.50
    assert abs(summary.test_b_vac_off_threshold_err_pct) <= 5.0
    assert summary.test_b_vac_on_zero_slip is True
    assert 0.0 < summary.test_b_s5_detect_ms <= 50.0
    assert summary.test_c_chucks_tested >= 6
    assert summary.test_c_chucks_passed == summary.test_c_chucks_tested
    assert summary.test_c_max_penetration_mm < 0.05
    assert summary.test_c_max_lateral_shift_mm < 0.10

    bad = dict(report)
    bad["passed"] = False
    with pytest.raises(ValueError, match="failed criteria"):
        validate_p2_validation_report(bad)
