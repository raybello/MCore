---
title: Training
description: Run resumable chunked PPO + Lagrangian training with GPU locks, budgets, and live telemetry.
---

# Training

Train or fine-tune a policy generation in resumable chunks on RBPC, inspect live progress with `mcore-rl status`, and read the curriculum training curves.

## Before you start

Ensure `mcore-rl doctor` passes and all training stores referenced in `data.train_stores` exist at the current checkout hashes.

!!! warning "RBPC GPU rules"
    Only one GPU training or evaluation job runs at a time. `mcore-rl` acquires `.work/rbpc_gpu.lock`, checks that the GitHub Actions runner is idle before every chunk, launches Isaac Lab at `BelowNormal` priority, and pins `CUDA_VISIBLE_DEVICES=0`.

## Resumable chunked loop

Follow how `mcore-rl train` (and the `train` stage of `pipeline run`) replaces the old untracked `.work/train_chunks.py` script with a crash-safe loop bounded by `training.max_gpu_hours`.

```mermaid
flowchart TD
    Start[Load resolved config & manifest] --> CheckIter{iter < target & gpu_h < cap?}
    CheckIter -->|No| Done[Mark train stage done]
    CheckIter -->|Yes| Lock[Wait runner idle & acquire rbpc_gpu.lock]
    Lock --> Chunk[Run chunk_size iters at BelowNormal]
    Chunk --> Save[Save checkpoints/model_N.pt & state.json]
    Save --> Heartbeat[Append heartbeat to events.log]
    Heartbeat --> CheckIter
```

## Run directory layout

Every run lives under `isaac-rl/runs/<task>/<experiment>/<run-id>/` (git-ignored for binaries; only compact summaries go to `runs/p4/` during `publish`):

* `config.resolved.yaml` — exact config after applying `p4_spec` defaults and `--set` overrides.
* `manifest.json` — git SHA, `(geometry, plan_rules)`, lock hash, seeds, input store hashes, parent model hashes.
* `stages.json` — per-stage status (`pending`, `running`, `done`, `skipped`, `failed`) and wall times.
* `events.log` — JSONL heartbeat emitted on every stage and chunk boundary.
* `metrics.jsonl` — per-iteration reward, cost rate, Lagrangian `lambda`, success, collision, drop, slip, tilt, and cycle time.
* `checkpoints/` — `model_<N>.pt` checkpoints and TensorBoard logs.
* `state.json` — exact iteration counter, cumulative GPU seconds, and Lagrangian PI state.

## Commands

```powershell
# Start or resume a training run
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli train `
  experiments\arm_transit\gen3_finetune.yaml --run-id g3_run1

# Override a hyperparameter for an ablation (recorded in config.resolved.yaml)
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli train `
  experiments\arm_transit\smoke.yaml --run-id smoke_lr --set training.ppo.learning_rate=0.0001

# Monitor live progress, ETA, and last metrics
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli status runs\arm_transit\gen3_finetune\g3_run1
```

## Slow-zone settle rule and episode step limit

Every reference annotated by `ref_zones.py` carries arc intervals `zones = [[z0, z1], ...]` for the park-cradle and rack-slot slow zones (matching `mcore_orc.cell.Cell.move_transit` and `SLOW_ZONE_V_RAD_S = 0.12 rad/s` from [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)):

* **Conditional 1.0 s settle at `s = 0` (`TransitCore.set_zones` & `p4_baseline.insert_zone_lead_in`):** Every slow zone — including legs starting at rest at `s = 0` inside a slow zone (park or rack departure) — holds `ZONE_LEAD_IN_S = 1.0 s` before moving so drive mode (c) learns gravity feedforward error before lifting off the cradle. Non-slow-zone legs add `0 s`. The policy, the TOPP-RA control, and the SW-ORC export all share the same rule.
* **Derived slow-zone step limit (`TransitCore.slow_zone_extra_s`):** Because `ref_s` reflects unzoned cell timing, each slow zone `[z0, z1]` adds its exact lead-in plus arc traversal budget:
  $$t_{\text{zone}} = \sum_{k} \left( t_{\text{lead}} + \frac{\max(0, z_{1,k} - z_{0,k})}{v_{\text{zone}}} \right), \quad t_{\text{lead}} = 1.0\text{ s},\ v_{\text{zone}} = 0.12\text{ rad/s}$$
  The per-episode limit becomes `step_limit = min(ceil((base_t_lim + t_zone) / dt), episode_steps + ceil(t_zone / dt))`, and `MCoreArmTransitEnv` raises its global `episode_length_s` cap only by `ceil(max(t_zone))` over the loaded store. Non-zoned legs keep their exact base `step_limit`, and timeouts still count as failures.

## Reading the training curves

The Lagrangian multiplier uses a leaky PI controller on the per-iteration episode cost rate `c` (`lambda = clip(floor + kp * c + ki * I, 0, lam_max)`): it rises quickly when twin or slip violations occur and relaxes smoothly back toward `floor = 0.5` once the cost rate reaches zero.

![Phase 4 Gen 0 to Gen 2 training curves showing reward, Lagrangian lambda, success, clearance, and cycle time](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p4_training_curves.png)

Continue to [Gates and exit bars](gates.md).
