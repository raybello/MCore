---
title: Design decisions
description: Engineering rationale and historical design record for Phases 0-4 of isaac-rl.
---

# Design decisions

Reference the key engineering decisions from Phases 0–4 of MCore's Isaac Sim / Isaac Lab RL pipeline, consolidated here from the legacy `isaac-rl/README.md` so the package README stays concise.

## Before you start

Read [ADR-0025](../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md) for the formal architecture decision record and [RL training framework](index.md) for how to run the current `mcore-rl` CLI.

!!! note "Live numbers stay in generated reports"
    Quantitative benchmarks and generation gate tables are generated from committed run summaries in [Isaac Sim RL training](../../software/isaac-sim-rl-training.md) and `isaac-rl/benchmarks/`.

## Summary of Phase 0–4 decisions

### Phase 0 · Native Windows 11 RBPC provisioning ([MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/))

* **Native Windows 11 over WSL2 for Isaac Sim:** Full Vulkan/D3D12 RTX simulation is unsupported in WSL2. Isaac Sim 5.1.0 + Isaac Lab v2.3.2 live in short paths outside git worktrees (`C:\venvs\mcore-isaac`, `C:\isaac-lab`), pinning `CUDA_VISIBLE_DEVICES=0` to the RTX 5070 Ti (`16303 MiB`, `sm_120`) with `< 13.0 GiB` VRAM headroom.
* **CI decoupling:** Core CI (`code-units.yml`, `gate-check.yml`, `docs-site.yml`) stays 100 % GPU-free and Isaac-free.

### Phase 1 · Deterministic CAD-to-USD pipeline ([MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/))

* Exports 5 layered OpenUSD assets (`mcore_cell.usd`, `arm_b601dm.usd`, `arm_wee_fork.usd`, `wafer_100mm.usd`, `prs_tools.usd`) in Deck Frame D (`metersPerUnit = 1.0`, `upAxis = "Z"`) into git-ignored `outputs/usd/`.
* Verified across 100 FK poses and all 4 articulated station mechanisms (`CTS-SPN.lid`, `WET-BNC.lid`, `CUR-HOT.lid`, `WET-EXH.shutter`).

### Phase 2 & 2b · Wafer-on-fork PhysX 5 contact & RTX cameras ([MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/), [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/))

* **Three separate ESD-PEEK pad colliders (`WEE-P01..P03`):** Never merged into one hull so single-pad tipping and seal-loss physics stay faithful.
* **1.0 mm contact hull for wafer contact only:** PhysX convex cooking flattens hulls thinner than 0.7 mm, so the contact hull grows upward from the true underside to 1.0 mm while visual mesh, mass, inertia, and the Phase 3 GPU clearance evaluator use the true 0.525 / 0.550 mm wafer.
* **`mu_d = mu_s` in PhysX:** Prevents premature creep-induced slip below `arctan(mu_s)`; training randomises `mu_s` over `[0.12, 0.35]` (union of Plane and `wee_params.MU_PEEK_SI`).
* **Deterministic RTX camera settles:** `verify_p2b_cameras.py` warms up and settles camera frames (`IsaacCamera.warm_up`, `IsaacCamera.settle`) before measuring registration, autofocus, or stills.

### Phase 3 · GPU twin-rule evaluator & CMDP ([MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/))

* **Zero false negatives parity gate:** Every GPU clearance model is checked against `mcore_twin_native` (`verify_p3_clearance.py`) with 0 false negatives required.
* **True paddle frame & hull containment (Step 0b):** Unifies the paddle transform and tool-change containment across SW-ORC, `mcore_twin_native`, and the GPU evaluator.

### Phase 4 · Curriculum, drive mode (c), and `mcore-rl` ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/))

* **Planner-guided residual -> speed-only timing (owner decision 2026-12-20):** After the Gen 0 free-space stall, Gen 0–2 follow proven SW-ORC references with a margin-gated residual; from Gen 3 onward the policy outputs only the **1D speed** along the twin-proven reference so path geometry never leaves the proven polyline.
* **Drive mode (c) & speed floor (coordinator decision 2026-12-21):** Leaking drive integral (`0.5 / s`) on at every speed plus online per-joint gravity feedforward correction reduces executed-vs-reference tracking displacement under ±15 % feedforward DR from 10.8 mm to 2.4 mm; speed floor `0.05` (3 deg/s) prevents creeping stalls.
* **Leaky PI Lagrangian multiplier:** Updates on per-iteration episode cost rate `c` rather than unbounded cumulative cost so `lambda` relaxes smoothly to `0.5` as violations vanish.
* **Framework (`mcore-rl`, owner decision 2026-12-25):** Replaces untracked `.work/` shell drivers and flat `p4_*.py` flags with schema-validated experiment YAMLs, task/store/model registries, single-twin WSL verification, and strict `(geometry, plan_rules)` hash refusal.

## Superseded Isaac experiments

Earlier exploratory and failed runs remain committed under `isaac-rl/runs/p4/` as historical evidence of the decisions above, and are superseded by the current curriculum runs:

| Superseded run | Scenario | Why superseded | Evidence |
|---|---|---|---|
| `gen0_stall` | Gen 0 scalar-margin P-term | Stalled at 56 % success; replaced by planner-guided residual (decision C+A) | [runs/p4/gen0_stall/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen0_stall/) |
| `gen1_v1_failed` | Gen 1 un-gated residual | Failed native gate (88.1 %, 2.5 % red); led to margin-bound gate | [runs/p4/gen1_v1_failed/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen1_v1_failed/) |
| `gen1_heuristic_gate` | Gen 1 10 mm heuristic gate | 99.64 % with 1 amber at park cradle exit; replaced by provable margin-bound gate | [runs/p4/gen1_heuristic_gate/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen1_heuristic_gate/) |
| `gen1_nominal` | Gen 1 zero-offset playback | Baseline control confirming failure came from un-gated offsets, not references | [runs/p4/gen1_nominal/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen1_nominal/) |
| `gen1_gap16` | Gen 1 hull-bound gap (16.4 mm) | Conservative hull-bound gap replaced by exact model distance gap (MCORE-274, 0.1 mm) | [runs/p4/gen1_gap16/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen1_gap16/) |
| `gen2_first116` | Gen 2 early 116-iter checkpoint | Superseded by final 298-iter `runs/p4/gen2/` (`model_297.pt`) | [runs/p4/gen2_first116/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen2_first116/) |
| `gen2_regate` | Gen 2 vacuum-regime study | Diagnostic re-grade on vacuum-loss and gravity-only regimes; kept for vacuum envelope plots | [runs/p4/gen2_regate/](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/runs/p4/gen2_regate/) |

Return to [RL training framework](index.md).
