---
title: Machine setup and doctor
description: RBPC workstation layout, preset environments, and every check performed by mcore-rl doctor.
---

# Machine setup and doctor

Prepare an RBPC workstation for Isaac Sim + WSL native-twin RL training and understand every diagnostic check run by `mcore-rl doctor`.

## Before you start

Read [RBPC Actions runner](../../operations/rbpc-actions-runner.md) if the self-hosted GitHub Actions runner is active on the workstation. Never install or upgrade packages inside the preset virtual environments without owner approval.

!!! warning "Preset environment policy"
    RBPC maintains three shared environments outside all git worktrees: `C:\venvs\mcore-isaac`, `C:\venvs\mcore-orc`, and WSL `~/venvs/mcore-twin`. Neither CI nor `mcore-rl` ever runs `pip install` into them. Both `mcore_orc` and `mcore_isaac_rl` are imported directly from the active git checkout.

## Dual-environment architecture

Training and GPU simulation run natively on Windows 11 (Isaac Sim 5.1 + Isaac Lab v2.3.2 on the RTX 5070 Ti), while authoritative reference planning and native-twin interval grading run in WSL2 Ubuntu (`mcore_twin_native`). `mcore-rl` bridges both sides automatically.

```mermaid
flowchart TD
    CLI[mcore-rl CLI on Windows] --> WinGPU[C:\venvs\mcore-isaac · RTX 5070 Ti]
    CLI --> WinCPU[C:\venvs\mcore-orc · CPU reports & checks]
    CLI --> WSL[WSL2 ~/venvs/mcore-twin · nice -n 10]
    WSL --> Stamp[rbpc_twin_check.py native]
    Stamp --> Native[mcore_twin_native + interval proof]
```

## Framework prerequisites matrix

Choose the right workflow for your host and goal before launching a job:

| Workflow | Host | Runtime | Expected artifacts | Typical wall time | First successful run / evidence |
|---|---|---|---|---|---|
| **CPU tests & doc checks** | Any Linux / macOS / Windows | `C:\venvs\mcore-orc` or CI Python 3.12 (`pip install -e ".[dev]"`) | `pytest --cov` report, `build/mkdocs/`, `build/site/` | ~15 s | [`tests/test_framework.py`](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/tests/test_framework.py) |
| **Smoke pipeline (`smoke.yaml`)** | RBPC (Windows 11 + WSL2) | `C:\venvs\mcore-isaac` + WSL `~/venvs/mcore-twin` | `runs/arm_transit/smoke/<id>/` (`manifest.json`, `checkpoints/model_4.pt`, `gate/native.json`, `gate/gate.json`) | ~10 min | [`benchmarks/p4_framework_acceptance.json`](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p4_framework_acceptance.json) (`smoke_quickstart`: 16/16 native episodes, 0 collisions, 0 misses) |
| **Physics & camera validation (P1–P3)** | RBPC (Windows 11 + WSL2) | `C:\venvs\mcore-isaac` + WSL `~/venvs/mcore-twin` | `outputs/usd/*.usd`, `outputs/twin_pack/twin_pack.npz`, `benchmarks/p1..p3*.json`, `img/p1..p3*` | ~15–25 min | [Isaac Sim & Isaac Lab](../../software/isaac-sim-rl.md) |
| **Reference store planning (`data plan`/`near`)** | RBPC WSL2 (CPU) | WSL `~/venvs/mcore-twin` (`nice -n 10`, <= 3 workers) | `data/arm_transit/<store-id>/manifest.json` + stamped `.jsonl` | 5 min (Gen 0) to 4–8 h (1,200 pairs) | [Data stores](data-stores.md) |
| **Gen 0–4 training (`pipeline run`)** | RBPC (Windows 11 + RTX 5070 Ti) | `C:\venvs\mcore-isaac` (BelowNormal, `.work/rbpc_gpu.lock`) | `checkpoints/model_*.pt`, `metrics.jsonl`, `state.json`, `events.log` | 1–6 GPU-h per generation | [Isaac Sim RL training](../../software/isaac-sim-rl-training.md) (`runs/p4/gen0`–`gen2`) |
| **Native & split gating (`gate`)** | RBPC (Windows 11 + WSL2) | `C:\venvs\mcore-isaac` + WSL `~/venvs/mcore-twin` | `gate/episodes.json`, `gate/tracking.json`, `gate/native.json`, `gate/split_gate.json`, `gate/gate.json` | 15 min – 4 h (fresh held-out) | [`benchmarks/p4_framework_acceptance.json`](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p4_framework_acceptance.json) (`gen2_repro_pr1`: 135/135 native, agrees with `runs/p4/gen2/eval_summary.json`) |
| **SW-ORC timing export (`export`)** | RBPC or any Python 3.11+ | `C:\venvs\mcore-isaac` (export), `mcore_orc` (NumPy runtime) | `policy_export.json` + `weights.npz`, clamp verification report | < 10 s | [Using a policy in SW-ORC](sw-orc-export.md) |

## Every `mcore-rl doctor` check

Run `python -m mcore_isaac_rl.cli doctor` (add `--json` for scripts or `--cpu-only` on Linux/macOS CI).

| Check | What it verifies | Failure meaning and exact fix |
|---|---|---|
| `twin_hashes` | Computes checkout `geometry` and `plan_rules` hashes directly from `placements.yaml`, `twin.yaml`, `plan_clearance.yaml`, and mesh caches. | Checkout is corrupt or missing `02-design/orc/mcore_orc/` files; restore via `git status`. |
| `lock_hash` | Computes LF-normalized SHA-256 of `isaac-rl/requirements-lock.txt`. | Lockfile missing; restore `requirements-lock.txt`. |
| `disk_space` | Checks free space on the workspace drive (`warn < 15 GB`, `fail < 5 GB`). | Low disk space risks half-written checkpoints or USD caches; prune `.work/` scratch folders. |
| `vendor_meshes` | Verifies SHA-256 pins for all 7 B601-DM STL meshes in `02-design/calcs/.rebot_cache`. | Without these meshes the near-pair self-collision certificate fails every planned path. Run `C:\venvs\mcore-orc\Scripts\python.exe platform\software\units\orchestrator\02-design\calcs\arm_selfcol_cache.py --fetch-only`. |
| `generated_assets` | Checks `outputs/usd/arm_b601dm.usd` and `outputs/twin_pack/twin_pack.npz` exist and pass `check_pack`. | Fresh clone or stale geometry/twin rules. Re-run `scripts/export_isaac_usd.py` and `wsl nice -n 10 ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py`. |
| `preset_venvs` | Verifies `C:\venvs\mcore-isaac`, `C:\venvs\mcore-orc`, and WSL `~/venvs/mcore-twin` exist and execute. | Missing venv on a fresh machine; provision per `scripts/setup_rbpc.ps1` and [RBPC Actions runner](../../operations/rbpc-actions-runner.md). |
| `gpu` | Calls `nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used,utilization.gpu` (never bare `nvidia-smi`). | Driver error or wrong GPU selected; confirm `CUDA_VISIBLE_DEVICES=0` points to the RTX 5070 Ti. |
| `wsl_native_twin` | Clears `PYTHONPATH`, runs `tools/rbpc_twin_check.py native`, and asserts `mcore_twin_native.__file__` is not under `~/build/p4/site`. | `twin-native` source changed since last rebuild. Follow "Rebuild the native twin" in [RBPC Actions runner](../../operations/rbpc-actions-runner.md). |
| `checkout_hygiene` | Runs `tools/rbpc_twin_check.py orc` across all three preset venvs. | A stray copy of `mcore_orc` or `mcore_isaac_rl` is installed outside the checkout; ask the owner before uninstalling it. |
| `github_runner` | Checks whether `Runner.Worker.exe` is active on RBPC (logs count only, never process names). | A CI visuals job is currently using the GPU; wait until it finishes before starting a GPU run. |

## Single native twin rule

Legacy `p4_gate.py` previously prepended `$HOME/build/p4/site` to WSL `PYTHONPATH`, which could silently import an older `mcore_twin_native` build even while `rbpc_twin_check.py native` passed for `~/venvs/mcore-twin`. Both `mcore-rl` and the `p4_gate.py` shim now unset `PYTHONPATH` on every WSL invocation and assert at runtime that the imported `mcore_twin_native` module does not come from `build/p4/site`.

Continue to [Data stores](data-stores.md) or [Troubleshooting](troubleshooting.md).
