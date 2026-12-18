"""GPU-free CI unit tests for mcore_isaac_rl config, manifest, lockfile, and Phase 0 telemetry.

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)
"""

from __future__ import annotations

from pathlib import Path

import pytest

from mcore_isaac_rl import (
    DEFAULT_RBPC_CONFIG,
    EPIC_PLANE_ID,
    HARD_SAFETY_INVARIANT,
    PHASE_ROADMAP,
    BenchmarkSummary,
    RbpcRuntimeConfig,
    SafetyShieldInvariant,
    load_baseline_report,
    plane_browse_url,
    validate_baseline_report,
)

PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def test_hard_safety_invariant_defaults_and_guards() -> None:
    HARD_SAFETY_INVARIANT.validate()
    assert HARD_SAFETY_INVARIANT.require_twin_shield is True
    assert HARD_SAFETY_INVARIANT.allow_sim_exclusions is False
    assert HARD_SAFETY_INVARIANT.allow_bypass_hardware_interlocks is False

    with pytest.raises(ValueError, match="safety shield"):
        SafetyShieldInvariant(require_twin_shield=False).validate()
    with pytest.raises(ValueError, match="SIM_EXCLUSIONS"):
        SafetyShieldInvariant(allow_sim_exclusions=True).validate()
    with pytest.raises(ValueError, match="hardware safety interlocks"):
        SafetyShieldInvariant(allow_bypass_hardware_interlocks=True).validate()
    with pytest.raises(ValueError, match="mcore_twin_native"):
        SafetyShieldInvariant(authoritative_checkers=("mcore_orc.twin",)).validate()


def test_rbpc_runtime_config_validation() -> None:
    DEFAULT_RBPC_CONFIG.validate()
    assert DEFAULT_RBPC_CONFIG.cuda_visible_devices == "0"
    assert DEFAULT_RBPC_CONFIG.expected_compute_capability == "sm_120"

    with pytest.raises(ValueError, match="WSL2"):
        RbpcRuntimeConfig(native_windows_only=False).validate()
    with pytest.raises(ValueError, match="CUDA_VISIBLE_DEVICES"):
        RbpcRuntimeConfig(cuda_visible_devices="1").validate()
    with pytest.raises(ValueError, match="vram_target_max_gib"):
        RbpcRuntimeConfig(vram_target_max_gib=18.0).validate()
    with pytest.raises(ValueError, match="outside git worktrees"):
        RbpcRuntimeConfig(venv_path=r"C:\Users\raymo\orca\workspaces\MCore\venv").validate()


def test_phase_roadmap_covers_mcore_261_to_270() -> None:
    assert EPIC_PLANE_ID == "MCORE-261"
    assert plane_browse_url(EPIC_PLANE_ID) == "https://plane.raybello.com/voltpak/browse/MCORE-261/"
    assert [p.phase for p in PHASE_ROADMAP] == ["P0", "P1", "P2", "P2b", "P3", "P4", "P5", "P6", "P7"]
    assert [p.plane_id for p in PHASE_ROADMAP] == [
        "MCORE-262",
        "MCORE-263",
        "MCORE-264",
        "MCORE-270",
        "MCORE-265",
        "MCORE-266",
        "MCORE-267",
        "MCORE-268",
        "MCORE-269",
    ]
    for spec in PHASE_ROADMAP:
        assert spec.plane_url == f"https://plane.raybello.com/voltpak/browse/{spec.plane_id}/"

    with pytest.raises(ValueError, match="Invalid Plane work item ID"):
        plane_browse_url("BAD-123")


def test_committed_phase0_baseline_report_passes_all_gates() -> None:
    payload = load_baseline_report()
    summary = validate_baseline_report(payload)
    assert summary.plane_item == "MCORE-262"
    assert summary.num_envs == 1024
    assert summary.rl_iterations >= 50
    assert summary.rl_env_steps >= 10_000
    assert summary.nvidia_smi_peak_used_gib < 13.0
    assert summary.nan_count == 0
    assert summary.crashes == 0
    assert payload["host"]["gpu_name"] == DEFAULT_RBPC_CONFIG.expected_gpu_name
    assert payload["host"]["gpu_compute_capability"] == "sm_120"
    assert payload["software"]["torch"] == "2.7.0+cu128"


def test_validate_baseline_report_rejects_nan_or_vram_breach() -> None:
    payload = load_baseline_report()
    bad_nan = {
        **payload,
        "benchmark": {**payload["benchmark"], "nan_count": 1},
    }
    with pytest.raises(ValueError, match="failed criteria"):
        validate_baseline_report(bad_nan)

    bad_vram = {
        **payload,
        "benchmark": {
            **payload["benchmark"],
            "vram": {**payload["benchmark"]["vram"], "nvidia_smi_peak_used_gib": 14.2},
        },
    }
    assert BenchmarkSummary.from_dict(bad_vram).meets_phase0_criteria() is False


def test_lockfile_and_setup_script_hygiene() -> None:
    lock_path = PACKAGE_ROOT / "requirements-lock.txt"
    lock_text = lock_path.read_text(encoding="utf-8")
    for expected_pin in (
        "isaacsim==5.1.0.0",
        "torch==2.7.0+cu128",
        "torchvision==0.22.0+cu128",
        "rsl-rl-lib==3.1.2",
        "tensordict==0.8.3",
        "packaging==23.0",
    ):
        assert expected_pin in lock_text, f"Missing expected pin in requirements-lock.txt: {expected_pin}"

    setup_ps1 = (PACKAGE_ROOT / "scripts" / "setup_rbpc.ps1").read_text(encoding="utf-8")
    assert 'CUDA_VISIBLE_DEVICES = "0"' in setup_ps1
    assert "isaacsim.exp.compatibility_check" in setup_ps1
    assert "WSL_DISTRO_NAME" in setup_ps1

    gitignore = (PACKAGE_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in ("*.pt", "*.onnx", "*.usd", "logs/", "outputs/"):
        assert pattern in gitignore
