---
title: Gates and exit bars
description: Run GPU, native, and paired split gates, interpret test-only contexts, and verify Gen 0-4 exit bars.
---

# Gates and exit bars

Grade a trained policy on freshly planned held-out legs with deterministic rollouts, paired TOPP-RA baselines, and the authoritative `mcore_twin_native` interval proof.

## Before you start

Verify `mcore-rl doctor` passes (`wsl_native_twin` and `vendor_meshes` must be `[PASS]`). Never reuse a held-out store from an earlier geometry or rules hash.

!!! warning "Exit bars are read from `p4_spec.py` and never lowered"
    `mcore-rl` reads every generation's pass threshold directly from `mcore_isaac_rl.p4_spec.GATES`. If a training run misses its exit bar, stop and escalate to the owner rather than weakening the bar. Only dedicated smoke configs set `gate.allow_smoke_bar: true`.

## Gate modes

Follow how `mcore-rl gate <mode>` selects GPU-only, full native, or paired split evaluation.

```mermaid
flowchart TD
    Held[Fresh held-out store in WSL] --> Eval[Deterministic GPU rollout]
    Eval -->|mode = gpu| GpuRep[GPU metrics + Clopper-Pearson bound]
    Eval -->|mode = native| Track[GPU tracking error]
    Track --> Nat[WSL mcore_twin_native + 0.05 mm proof]
    Nat --> NatRep[gate.json & native.json]
    Eval -->|mode = split| Topp[Paired TOPP-RA control · identical DR]
    Topp --> Sub[Native subset: 2x legs + fails + margin < 1 mm]
    Sub --> SplitRep[split_gate.json · policy vs drive causes]
```

![Curriculum generation exit bars from Gen 0 to Gen 4 generated live from p4_spec.py](img/curriculum-gates.svg)

## Exit bars (`p4_spec.GATES`)

| Generation | Mode | Success | Collision | Drop | Additional exit criteria |
|---|---|---:|---:|---:|---|
| Gen 0 | `native` | >= 95.0 % | 0 | 0 | 0 interval misses / unresolved |
| Gen 1 | `native` | >= 97.0 % | 0 | 0 | 0 interval misses / unresolved |
| Gen 2 | `native` | >= 98.0 % | 0 | 0 | 0 interval misses / unresolved, slip < 0.25 mm |
| Gen 3 | `split` | >= 99.0 % | 0 | 0 | 0 native red, 0 GPU-pass/native-fail, policy no worse than TOPP-RA |
| Gen 4 | `split` | >= 99.5 % | 0 | 0 | Both split gates passed, mean cycle <= TOPP-RA baseline, 0 policy-only failures |

## Split gate: policy vs drive failures and test-only contexts

* **Paired DR comparison:** Both the policy and the TOPP-RA baseline run on identical per-episode DR draws (`PerEpisodeRNG`). An episode where both fail is classified as a **drive failure**; an episode where the control passes and the policy fails is a **policy-only failure**.
* **GPU-pass / native-fail check:** Any episode that passes on GPU with clearance >= 1.0 mm (`GPU_RESOLVED_MM`) but fails under `mcore_twin_native` is an immediate stop-and-report defect.
* **Test-only contexts:** Synthetic contexts such as `heldout-stored-0012` (which intentionally trigger a band interlock stop) are declared explicitly in `gate.exclude_test_only` so they are reported separately and never silently hidden or miscounted as policy failures.
* **Vacuum-loss physics envelope:** Injected vacuum-loss episodes where no post-detection response can prevent wafer slip under Coulomb physics (`p4_vacuum_envelope.json`) are reported apart under `vac_loss.measured_limit`.

![Physics-derived vacuum-loss slip envelope across friction coefficients, paddle tilt, and tilt rate](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p4_vacuum_envelope.png)

## Commands

```powershell
# Full native gate (e.g. Gen 2 reproduction)
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli gate native `
  experiments\arm_transit\gen2_repro.yaml --run-id g2_repro

# Paired Gen 3/4 split gate
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli gate split `
  experiments\arm_transit\gen4_finetune.yaml --run-id g4_run1
```

Continue to [Models and publishing](models-and-publishing.md).
