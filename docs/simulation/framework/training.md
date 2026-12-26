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

## Reading the training curves

The Lagrangian multiplier uses a leaky PI controller on the per-iteration episode cost rate `c` (`lambda = clip(floor + kp * c + ki * I, 0, lam_max)`): it rises quickly when twin or slip violations occur and relaxes smoothly back toward `floor = 0.5` once the cost rate reaches zero.

![Phase 4 Gen 0 to Gen 2 training curves showing reward, Lagrangian lambda, success, clearance, and cycle time](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p4_training_curves.png)

Continue to [Gates and exit bars](gates.md).
