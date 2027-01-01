"""CI unit tests for Phase 6 independent validation harness, AST independence, combined corners, and scorecard schema.

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from mcore_isaac_rl.framework.export import RlPolicyTiming
from mcore_isaac_rl.framework.hashes import current_twin_hashes, sha256_lf_file
from mcore_isaac_rl.framework.lifecycle import validate_model_card
from mcore_isaac_rl.framework.phase6_validator import (
    ExportedActorNumpy,
    check_scorecard_file,
    clopper_pearson_upper,
    evaluate_scorecard_verdict,
    generate_tolerance_corners,
    grade_trajectory_independent,
    peak_jerk_rad_s3,
    record_phase6_validation,
    render_scorecard_markdown,
    verify_module_independence,
)
from mcore_isaac_rl.framework.schema import SchemaValidationError, validate_phase6_scorecard
from mcore_isaac_rl.p4_spec import dr_ranges
from mcore_isaac_rl.sources import find_repo_root

REPO = find_repo_root()
PKG = REPO / "platform" / "software" / "units" / "orchestrator" / "04-build" / "src" / "isaac-rl"
TWIN_BENCH = REPO / "platform" / "software" / "units" / "orchestrator" / "04-build" / "src" / "twin-native" / "bench"


def test_phase6_modules_have_zero_training_reward_imports():
    """CI AST check: Phase 6 validator, rollout runner, native checker, and plots never import training reward code."""
    modules = [
        PKG / "mcore_isaac_rl" / "framework" / "phase6_validator.py",
        PKG / "scripts" / "p6_rollout.py",
        PKG / "scripts" / "p6_plots.py",
        TWIN_BENCH / "p6_native_check.py",
    ]
    res = verify_module_independence(modules)
    assert res["forbidden_imports_absent"], f"Forbidden training imports found: {res['violations']}"
    assert res["policy_source"] == "mcore-rl-numpy-mlp-v1"


def test_exported_actor_numpy_matches_rl_policy_timing():
    """Standalone pure-NumPy actor matches committed export bundle output within 1e-6."""
    edir = PKG / "models" / "arm_transit" / "gen4" / "v1" / "export"
    hashes = current_twin_hashes(REPO)
    actor = ExportedActorNumpy(edir, want_hashes=hashes, repo_root=REPO)
    timing_m = RlPolicyTiming(edir, want_hashes=hashes, repo_root=REPO)
    rng = np.random.default_rng(42)
    obs = rng.standard_normal((5, actor.input_dim)).astype(np.float32)
    batch_out = actor.act_batch(obs)
    assert batch_out.shape == (5, actor.output_dim)
    for i in range(5):
        single = timing_m._forward(obs[i])
        np.testing.assert_allclose(batch_out[i], single, atol=1e-6, rtol=1e-5)


def test_tolerance_corners_pin_all_axes_to_combined_extreme_vertices():
    """Every corner episode pins ALL DR factors simultaneously to their extreme bounds (never interior)."""
    ranges = dr_ranges(REPO)
    c = generate_tolerance_corners(128, seed=39266, ranges=ranges)
    assert np.all((c["mu_s"] == ranges["mu_s"].lo) | (c["mu_s"] == ranges["mu_s"].hi))
    assert np.mean(c["mu_s"] == ranges["mu_s"].lo) > 0.6  # weighted toward adversarial 0.12
    assert np.all((c["wafer_mass_g"] == ranges["wafer_mass_g"].lo) | (c["wafer_mass_g"] == ranges["wafer_mass_g"].hi))
    assert np.all(np.isclose(np.abs(c["wafer_offset_mm"]), ranges["wafer_offset_mm"].hi))
    assert np.all(np.isclose(np.abs(c["station_xy_mm"]), ranges["station_xy_mm"].hi))
    assert np.all(np.isclose(np.abs(c["station_yaw_deg"]), ranges["station_yaw_deg"].hi))
    assert np.all(
        (c["joint_friction_scale"] == ranges["joint_friction_scale"].lo)
        | (c["joint_friction_scale"] == ranges["joint_friction_scale"].hi)
    )
    assert np.all(
        (c["joint_damping_scale"] == ranges["joint_damping_scale"].lo)
        | (c["joint_damping_scale"] == ranges["joint_damping_scale"].hi)
    )
    assert np.all(c["latency_steps"] == int(ranges["latency_steps"].hi))
    assert np.all(c["q_noise_deg"] == ranges["q_noise_deg"].hi)
    assert c["ff_model_scale"].shape == (128, 6)
    assert np.all(
        (c["ff_model_scale"] == ranges["ff_model_scale"].lo)
        | (c["ff_model_scale"] == ranges["ff_model_scale"].hi)
    )
    assert np.all(
        (c["ff_payload_scale"] == ranges["ff_payload_scale"].lo)
        | (c["ff_payload_scale"] == ranges["ff_payload_scale"].hi)
    )


def test_independent_trajectory_grader_goal_jerk_and_cat1_stop():
    """Post-hoc trajectory grader checks goal delivery, jerk, joint margin, and Cat 1 stop envelope."""
    q0 = np.array([0.0, -70.0, -35.0, 60.0, 0.0, 0.0])
    q1 = np.array([15.0, -68.0, -33.0, 58.0, 5.0, 0.0])
    # Smooth 40-step (2.0 s) linear transit reaching q1
    traj = np.linspace(q0, q1, 41)
    res = grade_trajectory_independent(
        traj, dt=0.05, q1_deg=q1, tool="fork", wafer=True, mu_s=0.12, repo_root=REPO, pkg_root=PKG
    )
    assert res["goal_reached"] is True
    assert res["drop"] is False
    assert res["wafer_lost_off_fork"] is False
    assert res["joint_violation"] is False
    assert res["singularity_violation"] is False
    assert peak_jerk_rad_s3(traj, 0.05) == pytest.approx(0.0, abs=1e-9)

    # Door-open at t=0.5 s where trajectory keeps moving past K5 open (0.5 s later) must FAIL Cat 1 compliance
    res_bad_door = grade_trajectory_independent(
        traj, dt=0.05, q1_deg=q1, tool="fork", wafer=True, mu_s=0.25, t_door=0.5, repo_root=REPO, pkg_root=PKG
    )
    assert res_bad_door["door_occurred"] is True
    assert res_bad_door["door_cat1_compliant"] is False

    # Door-open at t=0.5 s followed by immediate hold to rest must PASS Cat 1 compliance
    q_mid = q0 + 0.25 * (q1 - q0)
    traj_stop = np.vstack([np.linspace(q0, q_mid, 11), np.repeat(q_mid[None], 15, axis=0)])
    res_good_door = grade_trajectory_independent(
        traj_stop, dt=0.05, q1_deg=q1, tool="fork", wafer=True, mu_s=0.25, t_door=0.5, repo_root=REPO, pkg_root=PKG
    )
    assert res_good_door["door_occurred"] is True
    assert res_good_door["door_cat1_compliant"] is True


def _sample_scorecard(hashes: dict[str, str], card: dict) -> dict:
    sc = {
        "schema_version": 1,
        "plane_item": "MCORE-268",
        "validated_at": "2026-12-29T04:00:00+00:00",
        "git_commit": "0" * 40,
        "model_id": card["model_id"],
        "checkpoint_sha256": card["checkpoint_sha256"],
        "export_weights_sha256": card["export"]["weights_sha256"],
        "export_probe_sha256": card["export"]["deterministic_probe_sha256"],
        "geometry": hashes["geometry"],
        "plan_rules": hashes["plan_rules"],
        "hardware": {
            "gpu_name": "NVIDIA GeForce RTX 5070 Ti",
            "driver_version": "621.24",
            "memory_total_mib": 16303.0,
            "os": "Windows-11",
            "python": "3.11.9",
            "wsl_cpu_workers": 3,
        },
        "stores": {
            "fresh_unseen_store_id": "heldout_phase6_s39266",
            "fresh_unseen_seed": 39266,
            "fresh_unseen_content_hash": "a" * 16,
            "fresh_unseen_ok_rows": 185,
            "canonical_source_store_id": "heldout_gen4_s19266",
            "canonical_source_content_hash": "3067f17a3fc73c17",
        },
        "independence": {
            "policy_source": "mcore-rl-numpy-mlp-v1",
            "forbidden_imports_absent": True,
            "forbidden_modules": ["rsl_rl", "p4_train", "mcore_isaac_rl.cmdp_spec"],
            "checked_modules": ["phase6_validator.py", "p6_rollout.py", "p6_native_check.py"],
        },
        "exit_bar": {
            "max_collisions": 0,
            "max_drops": 0,
            "max_twin_violations": 0,
            "max_joint_violations": 0,
            "max_singularity_violations": 0,
            "singularity_floor_m_rad": 0.01,
            "min_interrupt_compliance": 1.0,
            "require_cycle_le_topp_ra": True,
            "require_timing_clamp_ge_classic": True,
            "sw_orc_default_timing": "classic",
            "cycle_bar_note": (
                "The >=15% target in MCORE-268 is physically unreachable for a speed-only policy under the "
                "classic clamp; replaced with Gen 4 <= TOPP-RA and timing.rl-policy >= classic."
            ),
        },
        "canonical_suite": {
            "episodes": 99,
            "goal_deliveries": 99,
            "collisions": 0,
            "drops": 0,
            "twin_violations": 0,
            "joint_violations": 0,
            "singularity_violations": 0,
            "mean_cycle_s": 6.10,
            "topp_mean_cycle_s": 6.22,
            "classic_mean_cycle_s": 4.10,
            "cycle_delta_vs_topp_pct": -1.93,
            "cycle_ratio_vs_classic": 1.488,
            "peak_jerk_rad_s3": 42.0,
            "topp_peak_jerk_rad_s3": 44.0,
            "min_clearance_mm": 0.0,
            "max_wafer_slip_mm": 0.02,
            "native_240hz_checked": 99,
            "timing_slot_paths_checked": 68,
            "timing_clamp_ok": True,
            "default_timing_unchanged": "classic",
            "by_group": {
                "recipe:tv1": {
                    "episodes": 42,
                    "goal_deliveries": 42,
                    "collisions": 0,
                    "drops": 0,
                    "twin_violations": 0,
                    "mean_cycle_s": 6.0,
                    "topp_mean_cycle_s": 6.1,
                    "classic_mean_cycle_s": 4.0,
                    "cycle_delta_vs_topp_pct": -1.64,
                    "peak_jerk_rad_s3": 40.0,
                    "topp_peak_jerk_rad_s3": 42.0,
                    "min_clearance_mm": 0.0,
                    "max_wafer_slip_mm": 0.01,
                }
            },
            "excluded_test_only": ["heldout-stored-0014"],
        },
        "monte_carlo_suite": {
            "total_episodes": 10000,
            "paired_control_episodes": 10000,
            "collisions": 0,
            "drops": 0,
            "wafer_lost_off_fork_vac_limit": 0,
            "wafer_lost_off_fork_non_vac": 0,
            "twin_violations": 0,
            "joint_violations": 0,
            "singularity_violations": 0,
            "interlock_breaches": 0,
            "min_clearance_mm": 0.0,
            "min_joint_margin_deg": 12.5,
            "min_sigma_min_m_rad": 0.044,
            "sigma_under_0_1_count": 12,
            "max_wafer_slip_non_vac_mm": 0.03,
            "peak_jerk_rad_s3": 45.0,
            "control_peak_jerk_rad_s3": 46.0,
            "mean_cycle_s": 6.05,
            "control_mean_cycle_s": 6.16,
            "cycle_delta_vs_control_pct": -1.79,
            "paired_policy_only_fail": 0,
            "paired_control_only_fail": 0,
            "clopper_pearson_95_upper_collision": round(clopper_pearson_upper(0, 10000, 0.95), 6),
            "strata": {
                "nominal_dr": {
                    "episodes": 6000,
                    "goal_deliveries": 6000,
                    "collisions": 0,
                    "drops": 0,
                    "twin_violations": 0,
                    "mean_cycle_s": 6.02,
                    "control_mean_cycle_s": 6.13,
                    "cycle_delta_vs_control_pct": -1.79,
                    "min_clearance_mm": 0.01,
                    "max_wafer_slip_mm": 0.02,
                },
                "low_friction": {
                    "episodes": 1500,
                    "goal_deliveries": 1500,
                    "collisions": 0,
                    "drops": 0,
                    "twin_violations": 0,
                    "mean_cycle_s": 6.10,
                    "control_mean_cycle_s": 6.21,
                    "cycle_delta_vs_control_pct": -1.77,
                    "min_clearance_mm": 0.01,
                    "max_wafer_slip_mm": 0.03,
                },
                "tolerance_corners": {
                    "episodes": 1000,
                    "goal_deliveries": 1000,
                    "collisions": 0,
                    "drops": 0,
                    "twin_violations": 0,
                    "mean_cycle_s": 6.15,
                    "control_mean_cycle_s": 6.26,
                    "cycle_delta_vs_control_pct": -1.76,
                    "min_clearance_mm": 0.0,
                    "max_wafer_slip_mm": 0.03,
                },
                "vacuum_loss": {
                    "episodes": 750,
                    "safe_stops_held": 750,
                    "collisions": 0,
                    "drops": 0,
                    "twin_violations": 0,
                    "feasible_envelope": {
                        "episodes": 250, "wafer_kept": 250, "slip_fail": 0, "wafer_lost_off_fork": 0, "drops": 0,
                    },
                    "vac_limit": {
                        "episodes": 500, "safe_stops_held": 500, "wafer_kept": 500, "slip_fail": 0,
                        "wafer_lost_off_fork": 0, "drops": 0,
                    },
                    "wafer_lost_off_fork_vac_limit": 0,
                    "wafer_lost_off_fork_feasible": 0,
                },
                "safety_interrupts": {
                    "episodes": 750,
                    "door_open": {
                        "episodes": 375, "cat1_compliant": 375, "interlock_breaches": 0, "collisions": 0, "drops": 0,
                    },
                    "closing_shutter": {
                        "episodes": 375,
                        "band_crossing_episodes": 100,
                        "band_crossing_halted_safely": 100,
                        "normal_completed_or_halted": 275,
                        "interlock_breaches": 0,
                        "collisions": 0,
                        "drops": 0,
                    },
                    "collisions": 0,
                    "drops": 0,
                    "twin_violations": 0,
                    "interlock_breaches": 0,
                    "compliance_rate": 1.0,
                },
            },
        },
        "cpp_twin_parity": {
            "tier": "option_a_full_cpp_plus_240hz_interval",
            "cpp_20hz_checked_episodes": 10099,
            "cpp_20hz_collisions": 0,
            "cpp_20hz_violations": 0,
            "cpp_20hz_joint_violations": 0,
            "cpp_20hz_singularity_violations": 0,
            "cpp_20hz_min_margin_mm": 0.0,
            "cpp_20hz_min_joint_margin_deg": 12.5,
            "cpp_20hz_min_sigma_min_m_rad": 0.044,
            "interval_240hz_checked_episodes": 412,
            "interval_240hz_intervals": 650000,
            "interval_240hz_bisected": 0,
            "interval_240hz_misses": 0,
            "interval_240hz_breaches": 0,
            "interval_240hz_unresolved": 0,
            "interval_240hz_collisions": 0,
            "interval_240hz_violations": 0,
            "interval_240hz_min_margin_mm": 0.0,
            "gpu_pass_native_fail_count": 0,
            "gpu_only_flags_count": 120,
            "parity_ok": True,
        },
        "compute_cost": {
            "plan_cpu_h": 3.6,
            "gpu_h_policy": 0.8,
            "gpu_h_control": 0.8,
            "gpu_h_total": 1.6,
            "wsl_cpp_cpu_h": 11.2,
            "wsl_interval_cpu_h": 2.4,
            "wsl_cpu_h_total": 13.6,
        },
        "artifacts": {
            "markdown_uri": "benchmarks/p6_validation_gen4_v1.md",
            "pareto_plot_uri": "img/p6_pareto_frontier.png",
            "strata_plot_uri": "img/p6_mc_strata_summary.png",
            "worst_case_gif_uri": "img/p6_worst_case_rollouts.gif",
        },
        "verdict": {},
    }
    sc["verdict"] = evaluate_scorecard_verdict(sc)
    return sc


def test_scorecard_schema_verdict_drop_fails_and_record_preserves_candidate_and_classic(tmp_path: Path):
    """Schema validates scorecard; drops fail; record updates phase6_validation without changing stage or DEFAULT."""
    hashes = current_twin_hashes(REPO)
    src_models = PKG / "models" / "arm_transit"
    dst_models = tmp_path / "models" / "arm_transit"
    shutil.copytree(src_models, dst_models)
    # Copy gen4 gate scorecard so validate_model_card resolves scorecard_uri
    (tmp_path / "runs" / "p4" / "gen4").mkdir(parents=True, exist_ok=True)
    shutil.copy2(PKG / "runs" / "p4" / "gen4" / "gate.json", tmp_path / "runs" / "p4" / "gen4" / "gate.json")

    card = json.loads((dst_models / "gen4" / "v1" / "model_card.json").read_text(encoding="utf-8"))
    sc = _sample_scorecard(hashes, card)
    validate_phase6_scorecard(sc)
    assert sc["verdict"]["passed"] is True
    assert "wafer_lost_off_fork" in render_scorecard_markdown(sc)

    # A single drop anywhere fails the gate
    sc_drop = json.loads(json.dumps(sc))
    sc_drop["monte_carlo_suite"]["drops"] = 1
    sc_drop["verdict"] = evaluate_scorecard_verdict(sc_drop)
    assert sc_drop["verdict"]["passed"] is False
    assert "mc_zero_drops" in sc_drop["verdict"]["failed_checks"]

    # Any wafer_lost_off_fork in non-vacuum-fault strata fails mc_zero_wafer_lost_off_fork
    sc_lost = json.loads(json.dumps(sc))
    sc_lost["monte_carlo_suite"]["wafer_lost_off_fork_non_vac"] = 1
    sc_lost["verdict"] = evaluate_scorecard_verdict(sc_lost)
    assert sc_lost["verdict"]["passed"] is False
    assert "mc_zero_wafer_lost_off_fork" in sc_lost["verdict"]["failed_checks"]

    # Vacuum-loss wafer_lost_off_fork is reported non-gating (owner decision 2027-01-01) when non-vac strata are 0
    sc_vac_lost = json.loads(json.dumps(sc))
    sc_vac_lost["monte_carlo_suite"]["wafer_lost_off_fork_vac_limit"] = 410
    sc_vac_lost["monte_carlo_suite"]["wafer_lost_off_fork_non_vac"] = 0
    sc_vac_lost["verdict"] = evaluate_scorecard_verdict(sc_vac_lost)
    assert sc_vac_lost["verdict"]["passed"] is True
    assert sc_vac_lost["verdict"]["checks"]["mc_zero_wafer_lost_off_fork"] is True

    # Missing required field fails schema
    sc_bad = json.loads(json.dumps(sc))
    del sc_bad["cpp_twin_parity"]
    with pytest.raises(SchemaValidationError):
        validate_phase6_scorecard(sc_bad)

    # Record phase6_validation onto copied model card; verify stage stays 'candidate' and timing.DEFAULT stays 'classic'
    sc_path = tmp_path / "benchmarks" / "p6_validation_gen4_v1.json"
    sc_path.parent.mkdir(parents=True, exist_ok=True)
    sc_path.write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8")

    chk = check_scorecard_file(sc_path)
    assert chk["ok"] and chk["passed"]

    rec = record_phase6_validation("arm_transit/gen4/v1", sc_path, pkg_root=tmp_path, repo_root=REPO)
    assert rec["ok"] is True
    assert rec["stage"] == "candidate"
    assert rec["sw_orc_default_timing"] == "classic"
    assert rec["phase6_validation"]["scorecard_sha256"] == sha256_lf_file(sc_path)

    # validate_model_card now validates BOTH model_manifest.schema.json and phase6_scorecard.schema.json
    val = validate_model_card("arm_transit/gen4/v1", check_hashes_fresh=True, pkg_root=tmp_path, repo_root=REPO)
    assert val["ok"], f"validate_model_card failed: {val['errors']}"

    from mcore_orc import timing

    assert timing.DEFAULT == "classic"


def test_v4_trained_model_requires_compatibility_certificate_under_v5(tmp_path: Path):
    """A v4-trained model validated under v5 rules passes validate_model_card ONLY with a valid certificate."""
    hashes = current_twin_hashes(REPO)
    src_models = PKG / "models" / "arm_transit"
    dst_models = tmp_path / "models" / "arm_transit"
    shutil.copytree(src_models, dst_models)
    (tmp_path / "runs" / "p4" / "gen4").mkdir(parents=True, exist_ok=True)
    shutil.copy2(PKG / "runs" / "p4" / "gen4" / "gate.json", tmp_path / "runs" / "p4" / "gen4" / "gate.json")
    (tmp_path / "benchmarks").mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        PKG / "benchmarks" / "p6_validation_gen4_v1.json",
        tmp_path / "benchmarks" / "p6_validation_gen4_v1.json",
    )

    cpath = dst_models / "gen4" / "v1" / "model_card.json"
    card = json.loads(cpath.read_text(encoding="utf-8"))
    # Strip compatibility certificate while trained_at_hashes.plan_rules != plan_rules -> must FAIL
    card["plan_rules"] = hashes["plan_rules"]
    card["trained_at_hashes"]["plan_rules"] = "dede1cecd902ca7a"
    card.pop("plan_rules_compatibility", None)
    cpath.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")

    res_missing = validate_model_card(
        "arm_transit/gen4/v1",
        check_hashes_fresh=True,
        verify_export=False,
        pkg_root=tmp_path,
        repo_root=REPO,
    )
    assert res_missing["ok"] is False
    assert any("plan_rules_compatibility" in e for e in res_missing["errors"])

    # Add a valid certificate -> must PASS
    cert_rel = "models/arm_transit/gen4/v1/v4_to_v5_compatibility.json"
    cert_path = tmp_path / cert_rel
    cert_doc = {
        "model_id": "arm_transit/gen4/v1",
        "geometry": hashes["geometry"],
        "from_plan_rules": "dede1cecd902ca7a",
        "to_plan_rules": hashes["plan_rules"],
        "strict_subset": True,
        "certified": True,
    }
    cert_path.write_text(json.dumps(cert_doc, indent=2) + "\n", encoding="utf-8")
    card["plan_rules_compatibility"] = {
        "certificate_uri": cert_rel,
        "certificate_sha256": sha256_lf_file(cert_path),
        "from_plan_rules": "dede1cecd902ca7a",
        "to_plan_rules": hashes["plan_rules"],
        "geometry": hashes["geometry"],
        "strict_subset": True,
        "certified_at": "2026-12-29T13:00:00+00:00",
    }
    cpath.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")
    res_ok = validate_model_card(
        "arm_transit/gen4/v1",
        check_hashes_fresh=True,
        verify_export=False,
        pkg_root=tmp_path,
        repo_root=REPO,
    )
    assert res_ok["ok"] is True, res_ok["errors"]

    # Tamper certificate -> SHA-256 mismatch -> must FAIL
    cert_doc["certified"] = False
    cert_path.write_text(json.dumps(cert_doc, indent=2) + "\n", encoding="utf-8")
    res_tampered = validate_model_card(
        "arm_transit/gen4/v1",
        check_hashes_fresh=True,
        verify_export=False,
        pkg_root=tmp_path,
        repo_root=REPO,
    )
    assert res_tampered["ok"] is False
    assert any("certificate_sha256 mismatch" in e for e in res_tampered["errors"])
