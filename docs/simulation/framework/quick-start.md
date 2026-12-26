---
title: Quick start
description: Run mcore-rl doctor and the end-to-end smoke pipeline from a fresh RBPC clone.
---

# Quick start

Go from a fresh RBPC PowerShell login and a clean checkout of `MCore` to a completed, natively gated `smoke` run using only `mcore-rl`.

## Before you start

* Log into **RBPC** (Windows 11 Pro, RTX 5070 Ti on GPU 0) as `raymo` in **Windows PowerShell 5.1**.
* Confirm the three preset environments exist (`C:\venvs\mcore-isaac`, `C:\venvs\mcore-orc`, WSL `~/venvs/mcore-twin`). Do **not** run `pip install` into these preset environments; scripts import `mcore_isaac_rl` and `mcore_orc` directly from your checkout.
* Confirm the GitHub Actions runner on RBPC is idle before starting a GPU step (`mcore-rl doctor` checks this automatically).

!!! note "Simulation and training only"
    The smoke experiment exercises the full pipeline (data planning, 5 iterations of Gen 0 PPO with 64 envs, GPU rollout, tracking, and WSL `mcore_twin_native` interval proof) in a few minutes. Its checkpoint is for plumbing verification only and is never deployed to hardware.

## Workflow overview

Follow these five steps in order from a clean checkout.

```mermaid
flowchart TD
    Clone[1. Clone repo & enter isaac-rl] --> Fetch[2. Fetch vendor meshes]
    Fetch --> Assets[3. Build USD & twin pack]
    Assets --> Doc[4. Run mcore-rl doctor]
    Doc --> Smoke[5. Run smoke pipeline]
```

## Step 1: Clone and set working directory

Open Windows PowerShell 5.1, clone the repository (or enter your worktree), set the shell to BelowNormal priority (RBPC workstation rule), and route temporary files into `.work\tmp` inside the checkout:

```powershell
git clone https://github.com/raybello/MCore.git
Set-Location MCore
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'
New-Item -ItemType Directory -Force .work\tmp | Out-Null
$env:TMPDIR = "$PWD\.work\tmp"
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"
```

## Step 2: Fetch pinned vendor link meshes

A fresh clone does not contain the ~20 MB full-resolution B601-DM STL meshes used by the near-pair self-collision certificate (`02-design/calcs/.rebot_cache/`). Fetch and SHA-256 verify them once per clone:

```powershell
C:\venvs\mcore-orc\Scripts\python.exe platform\software\units\orchestrator\02-design\calcs\arm_selfcol_cache.py --fetch-only
```

Expected output:

```text
vendor meshes ok: ...\platform\software\units\orchestrator\02-design\calcs\.rebot_cache
```

## Step 3: Build local Isaac USD assets and twin pack

Generated USD files (`outputs/usd/`) and the GPU clearance pack (`outputs/twin_pack/twin_pack.npz`) are git-ignored. Generate both from the checkout's live CAD and `twin.yaml`:

```powershell
Set-Location platform\software\units\orchestrator\04-build\src\isaac-rl

# 1. Export layered OpenUSD cell & arm assets (~20 s, inherits BelowNormal priority)
C:\venvs\mcore-isaac\Scripts\python.exe scripts\export_isaac_usd.py
# Restore the tracked manifest timestamp if you did not modify CAD
git checkout -- benchmarks/p1_usd_manifest.json

# 2. Export GPU twin pack in WSL using the verified native twin (~15 s)
wsl -e bash -lc 'unset PYTHONPATH && export TMPDIR="$(git rev-parse --show-toplevel)/.work/tmp" && nice -n 10 ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py'
```

## Step 4: Verify the host with `mcore-rl doctor`

Run the diagnostic suite before touching the GPU:

```powershell
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli doctor
```

Expected output (all critical checks `[PASS]`):

```text
mcore-rl doctor
============================================================
[PASS] twin_hashes        geometry=fbef6b459b9172db plan_rules=dede1cecd902ca7a
[PASS] lock_hash          requirements-lock.txt sha256=...
[PASS] disk_space         ... GB free
[PASS] vendor_meshes      all 7 pinned B601-DM STL meshes verified
[PASS] generated_assets   Isaac USD assets and twin_pack.npz present and fresh
[PASS] preset_venvs       mcore-isaac=Python 3.11.9, mcore-orc=Python 3.13.0, wsl-mcore-twin=Python 3.12.3
[PASS] gpu                NVIDIA GeForce RTX 5070 Ti (...)
[PASS] wsl_native_twin    stamp verified; imports /home/rayb/venvs/mcore-twin/...
[PASS] checkout_hygiene   no stray mcore_orc / mcore_isaac_rl copies outside checkout
[PASS] github_runner      idle (0 active runner jobs)
============================================================
RESULT: PASS
```

If any check fails, follow the printed `fix:` line or see [Machine setup and doctor](machine-setup.md).

## Step 5: Run the smoke experiment end to end

Execute `experiments/arm_transit/smoke.yaml` through the stage-graph pipeline:

```powershell
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli pipeline run experiments\arm_transit\smoke.yaml --run-id smoke_quickstart
```

The pipeline runs:

1. `doctor` — re-verifies host prerequisites and records `doctor.txt`.
2. `data` — plans 64 Gen 0 straight-line training pairs in WSL (`data/arm_transit/smoke_gen0_train_s266/`) stamped with `(geometry, plan_rules)`.
3. `train` — runs 5 PPO iterations with 64 envs at BelowNormal priority under `.work/rbpc_gpu.lock`, writing checkpoints to `checkpoints/` and per-iteration telemetry to `metrics.jsonl`.
4. `gate` — plans 32 held-out Gen 0 pairs fresh in WSL, runs 16 deterministic GPU episodes, computes tracking error, and grades every trajectory with `mcore_twin_native` and the 0.05 mm interval proof (`gate/native.json` and `gate/gate.json`).

Check the finished run summary at any time:

```powershell
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli status runs\arm_transit\smoke\smoke_quickstart
```

Expected output:

```text
Run: arm_transit/smoke/smoke_quickstart (Gen 0)
Hashes: geometry=fbef6b459b9172db plan_rules=dede1cecd902ca7a
Stages: doctor:done data:done train:done gate:done publish:skipped render:skipped export:skipped
Training: iter 5/5 · GPU 0.0188 h
Last metric: it=4, ...
Last event: [...] pipeline.done
```

Confirm the repository working tree is clean (`.work/`, `outputs/`, `data/`, and `runs/arm_transit/` are git-ignored):

```powershell
git status --short
```

![Phase 1 RTX view of the MCore cell generated from the same USD assets](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_cell_iso_closed.png)

Continue to [Machine setup and doctor](machine-setup.md) or [Experiment config reference](config-reference.md).
