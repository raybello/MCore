"""Runtime configuration, safety-shield invariants, and benchmark telemetry schemas.

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SafetyShieldInvariant:
    """Hard ADR-0025 safety invariant enforced across all RL phases (Gen 0–4).

    RL policies may never bypass SW-ORC's deterministic collision/clearance checker
    (``mcore_orc.twin`` / ``mcore_twin_native``) or hardware safety interlocks
    (``ELC-PWR`` / ``SAF-HAZ``, ADR-0014, ADR-0019).
    """

    require_twin_shield: bool = True
    authoritative_checkers: tuple[str, ...] = ("mcore_orc.twin", "mcore_twin_native")
    allow_sim_exclusions: bool = False
    allow_bypass_hardware_interlocks: bool = False
    fallback_planner: str = "rrt_connect_and_taught_legs"
    hardware_interlock_units: tuple[str, ...] = ("ELC-PWR", "SAF-HAZ")

    def validate(self) -> None:
        """Raise ValueError if any hard ADR-0025 safety invariant is weakened."""
        if not self.require_twin_shield:
            raise ValueError("ADR-0025 forbids disabling the SW-ORC twin safety shield.")
        if self.allow_sim_exclusions:
            raise ValueError("ADR-0025 / ADR-0024 require SIM_EXCLUSIONS = () on strict twin.")
        if self.allow_bypass_hardware_interlocks:
            raise ValueError("ADR-0014 / ADR-0025 forbid bypassing hardware safety interlocks.")
        if "mcore_twin_native" not in self.authoritative_checkers:
            raise ValueError("mcore_twin_native must be included in authoritative_checkers.")


@dataclass(frozen=True)
class RbpcRuntimeConfig:
    """Canonical RBPC native Windows 11 runtime configuration for Isaac Sim 5.1 + Isaac Lab."""

    hostname: str = "RBPC"
    native_windows_only: bool = True
    cuda_visible_devices: str = "0"
    expected_gpu_name: str = "NVIDIA GeForce RTX 5070 Ti"
    expected_compute_capability: str = "sm_120"
    vram_total_mib: int = 16303
    vram_target_max_gib: float = 13.0
    python_version: str = "3.11"
    torch_version: str = "2.7.0+cu128"
    isaacsim_version: str = "5.1.0"
    isaaclab_tag: str = "v2.3.2"
    venv_path: str = r"C:\venvs\mcore-isaac"
    isaaclab_path: str = r"C:\isaac-lab"

    def validate(self) -> None:
        """Validate RBPC environment constraints (GPU 0 pinning, short paths, VRAM ceiling)."""
        if not self.native_windows_only:
            raise ValueError("WSL2 is unsupported for full RTX Isaac Sim; native_windows_only must be True.")
        if self.cuda_visible_devices != "0":
            raise ValueError("RBPC must pin CUDA_VISIBLE_DEVICES='0' (RTX 5070 Ti).")
        if not (0.0 < self.vram_target_max_gib < (self.vram_total_mib / 1024.0)):
            raise ValueError("vram_target_max_gib must be strictly below total GPU VRAM.")
        for path in (self.venv_path, self.isaaclab_path):
            if "workspaces" in path.lower() or "mcore" in path.lower().replace("mcore-isaac", ""):
                raise ValueError(f"Isaac environment path must live outside git worktrees: {path}")


@dataclass(frozen=True)
class BenchmarkSummary:
    """Parsed summary of a Phase 0 RBPC smoke benchmark JSON artifact."""

    plane_item: str
    task: str
    num_envs: int
    raw_env_steps: int
    raw_env_steps_per_sec: float
    rl_iterations: int
    rl_env_steps: int
    rl_env_steps_per_sec: float
    torch_peak_allocated_gib: float
    torch_peak_reserved_gib: float
    nvidia_smi_peak_used_gib: float
    vram_target_max_gib: float
    nan_count: int
    crashes: int
    passed: bool

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> BenchmarkSummary:
        """Construct a typed BenchmarkSummary from a loaded JSON dictionary."""
        bench = payload["benchmark"]
        raw = bench["raw_sim"]
        rl = bench["rsl_rl_ppo"]
        vram = bench["vram"]
        return cls(
            plane_item=str(payload["plane_item"]),
            task=str(bench["task"]),
            num_envs=int(bench["num_envs"]),
            raw_env_steps=int(raw["total_env_steps"]),
            raw_env_steps_per_sec=float(raw["env_steps_per_sec"]),
            rl_iterations=int(rl["iterations"]),
            rl_env_steps=int(rl["total_env_steps"]),
            rl_env_steps_per_sec=float(rl["env_steps_per_sec"]),
            torch_peak_allocated_gib=float(vram["torch_peak_allocated_gib"]),
            torch_peak_reserved_gib=float(vram["torch_peak_reserved_gib"]),
            nvidia_smi_peak_used_gib=float(vram["nvidia_smi_peak_used_gib"]),
            vram_target_max_gib=float(vram["target_max_gib"]),
            nan_count=int(bench["nan_count"]),
            crashes=int(bench["crashes"]),
            passed=bool(bench["passed"]),
        )

    def meets_phase0_criteria(self) -> bool:
        """Check all MCORE-262 Phase 0 pass gates."""
        return (
            self.passed
            and self.num_envs >= 1024
            and self.rl_iterations >= 50
            and self.rl_env_steps >= 10_000
            and self.raw_env_steps_per_sec > 0.0
            and self.rl_env_steps_per_sec > 0.0
            and self.nvidia_smi_peak_used_gib < self.vram_target_max_gib
            and self.torch_peak_reserved_gib < self.vram_target_max_gib
            and self.nan_count == 0
            and self.crashes == 0
        )


HARD_SAFETY_INVARIANT = SafetyShieldInvariant()
DEFAULT_RBPC_CONFIG = RbpcRuntimeConfig()
