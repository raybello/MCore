---
title: Troubleshooting
description: Diagnose and fix common RBPC, WSL native-twin, hash refusal, and Isaac Lab issues.
---

# Troubleshooting

Use this runbook to diagnose and recover from failures reported by `mcore-rl doctor`, `mcore-rl data`, `mcore-rl train`, or `mcore-rl gate`.

## Before you start

Run `python -m mcore_isaac_rl.cli doctor` first and capture the exact failing check name. Check `<run-dir>/events.log`, `<run-dir>/gate/gate.log`, or `<run-dir>/chunk_<N>.log` for the failing step.

!!! note "Log privacy on RBPC"
    Never paste raw `nvidia-smi` process tables or desktop application lists into issues or PRs. Use `nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used,utilization.gpu --format=csv` only.

## Triage flow

Follow this decision tree when any pipeline stage fails.

```mermaid
flowchart TD
    Fail[Stage fails] --> Hash{StaleHashError?}
    Hash -->|Yes| Replan[Re-plan store or start new run-id]
    Hash -->|No| Twin{WSL twin stamp error?}
    Twin -->|Yes| Rebuild[Rebuild ~/venvs/mcore-twin & --stamp]
    Twin -->|No| Mesh{near_pairs vendor mesh missing?}
    Mesh -->|Yes| Fetch[arm_selfcol_cache.py --fetch-only]
    Mesh -->|No| Resume[Fix cause & resume with same --run-id]
```

## Common errors and fixes

| Symptom / error | Cause | Exact fix |
|---|---|---|
| `StaleHashError: refused — recorded hashes are geometry=...` | Geometry (`placements.yaml`, `twin.yaml`, mesh caches) or plan rules (`plan_clearance.yaml`, `PLAN_RULES_VERSION`) changed since the store, model, or run was created. | Re-plan the store with `mcore-rl data plan` / `near`, or start a fresh `--run-id`. For explicit warm-start/re-gating of an older parent checkpoint, set `allow_prior_parent_hash: true` in the experiment YAML. |
| `near_pairs: vendor mesh base_link.STL missing or not the certified one` | Fresh clone is missing the git-ignored `.rebot_cache` STL files (~20 MB). | Run `C:\venvs\mcore-orc\Scripts\python.exe platform\software\units\orchestrator\02-design\calcs\arm_selfcol_cache.py --fetch-only`. |
| `native twin: the installed mcore_twin_native is not built from this checkout` | `twin-native` C++ or Python source changed since the WSL venv was last built. | Follow "Rebuild the native twin" in [RBPC Actions runner](../../operations/rbpc-actions-runner.md), including `--stamp`. |
| `Refused stale twin path: .../build/p4/site/...` | A shell or legacy script set `PYTHONPATH` to the old `~/build/p4/site` folder. | Unset `PYTHONPATH` (`unset PYTHONPATH`) and run through `mcore-rl`, which clears `PYTHONPATH` automatically. |
| `StalePackError: twin pack is stale` or missing `arm_b601dm.usd` | Generated `outputs/usd/` or `outputs/twin_pack/twin_pack.npz` is absent or predates a geometry edit. | Run `scripts/export_isaac_usd.py` (Windows `mcore-isaac`) and `wsl -e bash -lc "unset PYTHONPATH && nice -n 10 ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py"`. |
| `GitHub Actions runner is currently executing a job` | The self-hosted `RBPC` runner holds the GPU for `isaac-rl-visuals.yml`. | Wait for the Actions job to finish (`mcore-rl` waits automatically inside `gpu_lock`). |
| `Timed out waiting for GPU lock .work/rbpc_gpu.lock` | Another local `mcore-rl` run holds the GPU lock (or an unclean crash left a lock for a reused PID). | Verify no training process is running; if stale, remove `.work/rbpc_gpu.lock` and resume with the same `--run-id`. |
| Training chunk interrupted mid-run | Power loss, budget cap, or transient CUDA error. | Re-run the exact same `mcore-rl pipeline run <exp.yaml> --run-id <same-id>` command. Completed stages in `stages.json` are skipped and training resumes from `checkpoints/model_<N>.pt`. |

![Phase 3 GPU clearance parity verification against mcore_twin_native (0 false negatives)](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_parity.png)

Continue to [Design decisions](decisions.md) or return to [RL training framework](index.md).
