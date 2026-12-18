#!/usr/bin/env python3
"""MCore Phase 0 Isaac Sim / Isaac Lab headless 1,024-env smoke benchmark.

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC)

Runs an official Isaac Lab manipulation environment (default: ``Isaac-Reach-Franka-v0``)
at ``--num_envs 1024 --headless`` on RBPC (NVIDIA GeForce RTX 5070 Ti, GPU 0), measuring:

1. Pure vectorized simulation throughput (raw env-steps/sec, 0 NaNs across obs/rewards).
2. End-to-end RSL-RL PPO training throughput (aggregate env-steps/sec over ``--max_iterations``
   RL iterations, 0 NaNs in policy/value parameters and rollout tensors).
3. Peak VRAM via both PyTorch (allocated & reserved) and ``nvidia-smi`` (total GPU memory used),
   plus GPU temperature, power draw, and utilization.

Writes structured JSON telemetry to ``--output_json`` without leaving checkpoints in git.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata as metadata
import json
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any


def _query_nvidia_smi(gpu_index: int = 0) -> dict[str, Any] | None:
    """Poll GPU 0 telemetry via nvidia-smi."""
    cmd = [
        "nvidia-smi",
        f"--id={gpu_index}",
        "--query-gpu=name,driver_version,memory.used,memory.total,temperature.gpu,power.draw,utilization.gpu",
        "--format=csv,noheader,nounits",
    ]
    try:
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
    except Exception:
        return None
    if not out:
        return None
    parts = [p.strip() for p in out.splitlines()[0].split(",")]
    if len(parts) < 7:
        return None

    def _f(val: str) -> float | None:
        try:
            return float(val)
        except ValueError:
            return None

    return {
        "name": parts[0],
        "driver_version": parts[1],
        "memory_used_mib": _f(parts[2]),
        "memory_total_mib": _f(parts[3]),
        "temperature_c": _f(parts[4]),
        "power_w": _f(parts[5]),
        "utilization_pct": _f(parts[6]),
    }


class GpuTelemetrySampler:
    """Background nvidia-smi sampler for peak VRAM, temperature, power, and utilization."""

    def __init__(self, gpu_index: int = 0, interval_s: float = 0.5) -> None:
        self._gpu_index = gpu_index
        self._interval_s = interval_s
        self._stop = threading.Event()
        self._samples: list[dict[str, Any]] = []
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        self._thread.join(timeout=3.0)
        if not self._samples:
            sample = _query_nvidia_smi(self._gpu_index)
            if sample:
                self._samples.append(sample)
        if not self._samples:
            return {"samples": 0}

        def _vals(key: str) -> list[float]:
            return [float(s[key]) for s in self._samples if s.get(key) is not None]

        mem = _vals("memory_used_mib")
        tot = _vals("memory_total_mib")
        temp = _vals("temperature_c")
        pwr = _vals("power_w")
        util = _vals("utilization_pct")
        return {
            "samples": len(self._samples),
            "gpu_name": self._samples[0].get("name"),
            "driver_version": self._samples[0].get("driver_version"),
            "memory_total_mib": tot[0] if tot else None,
            "peak_memory_used_mib": max(mem) if mem else None,
            "peak_memory_used_gib": round(max(mem) / 1024.0, 3) if mem else None,
            "mean_memory_used_mib": round(sum(mem) / len(mem), 1) if mem else None,
            "peak_temperature_c": max(temp) if temp else None,
            "mean_temperature_c": round(sum(temp) / len(temp), 1) if temp else None,
            "peak_power_w": round(max(pwr), 1) if pwr else None,
            "mean_power_w": round(sum(pwr) / len(pwr), 1) if pwr else None,
            "peak_utilization_pct": max(util) if util else None,
            "mean_utilization_pct": round(sum(util) / len(util), 1) if util else None,
        }

    def _run(self) -> None:
        while not self._stop.is_set():
            sample = _query_nvidia_smi(self._gpu_index)
            if sample:
                self._samples.append(sample)
            self._stop.wait(self._interval_s)


def _count_non_finite(obj: Any) -> int:
    """Recursively count NaN/Inf entries across torch tensors or nested dicts/tuples."""
    import torch

    if isinstance(obj, torch.Tensor):
        return int((~torch.isfinite(obj)).sum().item())
    if isinstance(obj, dict):
        return sum(_count_non_finite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(_count_non_finite(v) for v in obj)
    return 0


def _pkg_version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def main() -> int:
    # Pin GPU 0 (RTX 5070 Ti) before AppLauncher/CUDA initialization if not set.
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

    parser = argparse.ArgumentParser(description="MCore Phase 0 Isaac Lab headless smoke benchmark")
    parser.add_argument("--task", type=str, default="Isaac-Reach-Franka-v0", help="Isaac Lab task ID")
    parser.add_argument("--num_envs", type=int, default=1024, help="Number of vectorized environments")
    parser.add_argument("--raw_steps", type=int, default=100, help="Pure sim stepping iterations before RL")
    parser.add_argument("--max_iterations", type=int, default=60, help="RSL-RL PPO training iterations")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed")
    parser.add_argument(
        "--output_json",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "benchmarks" / "p0_rbpc_baseline.json"),
        help="Path to write JSON benchmark report",
    )

    from isaaclab.app import AppLauncher

    AppLauncher.add_app_launcher_args(parser)
    args = parser.parse_args()
    args.headless = True

    t_boot_start = time.perf_counter()
    app_launcher = AppLauncher(args)
    simulation_app = app_launcher.app
    t_boot_s = time.perf_counter() - t_boot_start

    # Imports below require SimulationApp to be running.
    import gymnasium as gym
    import isaaclab_tasks  # noqa: F401
    import torch
    from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper
    from isaaclab_tasks.utils.parse_cfg import load_cfg_from_registry
    from rsl_rl.runners import OnPolicyRunner

    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True

    assert torch.cuda.is_available(), "CUDA is not available"
    device_name = torch.cuda.get_device_name(0)
    compute_cap = torch.cuda.get_device_capability(0)
    total_vram_bytes = torch.cuda.get_device_properties(0).total_memory

    sampler = GpuTelemetrySampler(gpu_index=0, interval_s=0.5)
    sampler.start()

    nan_count = 0
    raw_steps_wall_s = 0.0
    train_wall_s = 0.0
    env_init_s = 0.0
    mean_reward_final: float | None = None

    try:
        t_env_start = time.perf_counter()
        env_cfg = load_cfg_from_registry(args.task, "env_cfg_entry_point")
        agent_cfg = load_cfg_from_registry(args.task, "rsl_rl_cfg_entry_point")

        env_cfg.scene.num_envs = args.num_envs
        env_cfg.seed = args.seed
        env_cfg.sim.device = "cuda:0"

        agent_cfg.seed = args.seed
        agent_cfg.max_iterations = args.max_iterations
        agent_cfg.save_interval = args.max_iterations + 1  # avoid writing checkpoints during smoke test

        raw_env = gym.make(args.task, cfg=env_cfg)
        env_init_s = time.perf_counter() - t_env_start

        # Phase A: Pure vectorized simulation stepping (no RL gradient overhead)
        torch.cuda.reset_peak_memory_stats(0)
        obs, _ = raw_env.reset()
        nan_count += _count_non_finite(obs)

        action_dim = raw_env.unwrapped.single_action_space.shape[0]
        torch.cuda.synchronize()
        t_raw_start = time.perf_counter()
        for _ in range(args.raw_steps):
            actions = torch.zeros((args.num_envs, action_dim), device="cuda:0")
            obs, rew, terminated, truncated, _ = raw_env.step(actions)
            nan_count += _count_non_finite(obs)
            nan_count += _count_non_finite(rew)
            nan_count += _count_non_finite(terminated)
            nan_count += _count_non_finite(truncated)
        torch.cuda.synchronize()
        raw_steps_wall_s = time.perf_counter() - t_raw_start

        raw_env_steps = args.raw_steps * args.num_envs
        raw_fps = raw_env_steps / raw_steps_wall_s

        # Phase B: End-to-end RSL-RL PPO training
        vec_env = RslRlVecEnvWrapper(raw_env, clip_actions=agent_cfg.clip_actions)
        with tempfile.TemporaryDirectory(prefix="mcore_isaac_p0_") as tmp_log_dir:
            runner = OnPolicyRunner(vec_env, agent_cfg.to_dict(), log_dir=tmp_log_dir, device="cuda:0")
            torch.cuda.synchronize()
            t_train_start = time.perf_counter()
            runner.learn(num_learning_iterations=args.max_iterations, init_at_random_ep_len=True)
            torch.cuda.synchronize()
            train_wall_s = time.perf_counter() - t_train_start

            # Verify all actor-critic network parameters are finite (0 NaNs)
            policy_module = getattr(runner.alg, "policy", getattr(runner.alg, "actor_critic", None))
            if policy_module is not None:
                for param in policy_module.parameters():
                    nan_count += _count_non_finite(param)

            # Evaluate 10 inference steps with the trained policy
            policy_fn = runner.get_inference_policy(device="cuda:0")
            eval_obs = vec_env.get_observations()
            if isinstance(eval_obs, tuple):
                eval_obs = eval_obs[0]
            eval_rewards = []
            with torch.inference_mode():
                for _ in range(10):
                    act = policy_fn(eval_obs)
                    nan_count += _count_non_finite(act)
                    step_out = vec_env.step(act)
                    eval_obs, eval_rew = step_out[0], step_out[1]
                    nan_count += _count_non_finite(eval_obs)
                    nan_count += _count_non_finite(eval_rew)
                    eval_rewards.append(float(eval_rew.mean().item()))
            mean_reward_final = round(sum(eval_rewards) / len(eval_rewards), 4)

        peak_alloc_bytes = torch.cuda.max_memory_allocated(0)
        peak_reserved_bytes = torch.cuda.max_memory_reserved(0)
        num_steps_per_env = int(agent_cfg.num_steps_per_env)
        train_env_steps = args.max_iterations * num_steps_per_env * args.num_envs
        train_fps = train_env_steps / train_wall_s

        vec_env.close()
        gpu_stats = sampler.stop()

        result = {
            "schema_version": "1.0",
            "plane_item": "MCORE-262",
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "host": {
                "hostname": platform.node(),
                "os": f"{platform.system()} {platform.release()} ({platform.version()})",
                "architecture": platform.machine(),
                "python": platform.python_version(),
                "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
                "gpu_name": device_name,
                "gpu_compute_capability": f"sm_{compute_cap[0]}{compute_cap[1]}",
                "gpu_total_vram_gib": round(total_vram_bytes / (1024**3), 3),
            },
            "software": {
                "torch": torch.__version__,
                "torch_cuda": torch.version.cuda,
                "isaacsim": _pkg_version("isaacsim"),
                "isaaclab": _pkg_version("isaaclab"),
                "isaaclab_tasks": _pkg_version("isaaclab_tasks"),
                "rsl_rl_lib": _pkg_version("rsl-rl-lib"),
                "warp_lang": _pkg_version("warp-lang"),
                "numpy": _pkg_version("numpy"),
            },
            "benchmark": {
                "task": args.task,
                "num_envs": args.num_envs,
                "headless": True,
                "seed": args.seed,
                "app_boot_s": round(t_boot_s, 3),
                "env_init_s": round(env_init_s, 3),
                "raw_sim": {
                    "steps": args.raw_steps,
                    "total_env_steps": raw_env_steps,
                    "wall_clock_s": round(raw_steps_wall_s, 3),
                    "env_steps_per_sec": round(raw_fps, 1),
                },
                "rsl_rl_ppo": {
                    "iterations": args.max_iterations,
                    "steps_per_env_per_iter": num_steps_per_env,
                    "total_env_steps": train_env_steps,
                    "wall_clock_s": round(train_wall_s, 3),
                    "env_steps_per_sec": round(train_fps, 1),
                    "post_train_eval_mean_step_reward": mean_reward_final,
                },
                "vram": {
                    "torch_peak_allocated_mib": round(peak_alloc_bytes / (1024**2), 1),
                    "torch_peak_allocated_gib": round(peak_alloc_bytes / (1024**3), 3),
                    "torch_peak_reserved_mib": round(peak_reserved_bytes / (1024**2), 1),
                    "torch_peak_reserved_gib": round(peak_reserved_bytes / (1024**3), 3),
                    "nvidia_smi_peak_used_mib": gpu_stats.get("peak_memory_used_mib"),
                    "nvidia_smi_peak_used_gib": gpu_stats.get("peak_memory_used_gib"),
                    "target_max_gib": 13.0,
                    "within_vram_target": (
                        (gpu_stats.get("peak_memory_used_gib") or 0.0) < 13.0
                        and (peak_reserved_bytes / (1024**3)) < 13.0
                    ),
                },
                "gpu_telemetry": gpu_stats,
                "nan_count": nan_count,
                "crashes": 0,
                "passed": bool(
                    nan_count == 0
                    and train_env_steps >= 10_000
                    and (gpu_stats.get("peak_memory_used_gib") or 0.0) < 13.0
                ),
            },
        }

        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print("\n=== MCORE PHASE 0 SMOKE BENCHMARK SUMMARY ===", flush=True)
        print(json.dumps(result, indent=2), flush=True)
        exit_code = 0 if result["benchmark"]["passed"] else 1
    finally:
        sampler.stop()
        simulation_app.close()

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
