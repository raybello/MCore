---
title: RL training framework
description: Config-driven, resumable training, native-twin gating, and SW-ORC export with mcore-rl.
---

# RL training framework

Use `mcore-rl` to plan twin-proven reference stores, train curriculum policies in resumable chunks on RBPC, grade every executed trajectory with `mcore_twin_native` and the interval proof, register versioned model cards, and export timing controllers behind SW-ORC's `rl-policy` slot.

## Before you start

Read [ADR-0025](../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md) for the hard safety boundary and check [Isaac Sim RL training](../../software/isaac-sim-rl-training.md) for the live CI-generated Gen 0–4 benchmark results.

!!! warning "Safety invariant (ADR-0025)"
    An RL policy is a **training and timing aid only**. Every arm motion is still checked by SW-ORC's deterministic twin (`mcore_orc.twin` / `mcore_twin_native`, `SIM_EXCLUSIONS = ()`) and protected by the independent `ELC-PWR` / `SAF-HAZ` hardware safety chain. Exporting a policy into `mcore_orc.timing` keeps `classic` as the default and clamps every segment duration to at least its classic duration.

## Pipeline architecture

Follow a single experiment YAML from environment checks through data planning, chunked training, native-twin gating, publishing, visual rendering, and SW-ORC export. Each stage records its status in `stages.json` so interrupted runs resume cleanly without repeating finished work.

```mermaid
flowchart TD
    Exp[Experiment YAML] --> Doc[1. doctor]
    Doc --> Data[2. data stores]
    Data --> Train[3. chunked train]
    Train --> Gate[4. GPU & native gate]
    Gate --> Pub[5. publish & model card]
    Pub --> Ren[6. render visuals]
    Ren --> ExpSlot[7. SW-ORC rl-policy export]
```

![mcore-rl seven-stage resumable pipeline and run directory layout](img/pipeline-stages.svg)

## Core concepts

* **One CLI (`mcore-rl`):** Invoke as `mcore-rl <command>` (console script) or `python -m mcore_isaac_rl.cli <command>` inside RBPC's preset venvs without modifying them.
* **One experiment YAML:** Lives under `isaac-rl/experiments/<task>/<name>.yaml`, validated against a Draft 2020-12 JSON Schema. Generation physics, DR ranges, PPO defaults, and exit bars are read from `mcore_isaac_rl.p4_spec` rather than copied.
* **One native twin:** Every WSL planning and grading step clears `PYTHONPATH`, runs `tools/rbpc_twin_check.py native`, and verifies that `mcore_twin_native` is imported from `~/venvs/mcore-twin` (never from stale folders such as `~/build/p4/site`).
* **Strict hash refusal:** Every store row, model card, run manifest, and exported policy carries `(geometry, plan_rules)`. Any artifact from an older hash is refused with the command to regenerate it.
* **Registries instead of ad-hoc paths:** Experiments name a registered task (`arm_transit`), content-addressed data store IDs (`data/<task>/<store-id>/`), and parent model IDs (`models/<task>/gen<N>/<version>/`).

![ADR-0025 safety boundary showing exported policy, speed-class clamp, native twin, and hardware interlocks](img/safety-boundary.svg)

## Section guide

| Guide | What you can do |
|---|---|
| [Quick start](quick-start.md) | Go from a fresh RBPC login and clean clone to a finished, natively gated smoke run. |
| [Machine setup and doctor](machine-setup.md) | Verify RBPC preset venvs, GPU, WSL native twin stamp, vendor meshes, and assets. |
| [Experiment config reference](config-reference.md) | Look up every schema-validated YAML key and `--set` override (auto-generated). |
| [Model manifest reference](model-manifest-reference.md) | Look up every Draft 2020-12 `model_card.json` key, legacy backfill rule, and Phase 6 hook (auto-generated). |
| [CLI reference](cli-reference.md) | Inspect every `mcore-rl` subcommand and flag (auto-generated). |
| [Data stores](data-stores.md) | Plan, near-sample, band-filter, reprove, and hash-verify reference stores in WSL. |
| [Training](training.md) | Run chunked resumable PPO + Lagrangian training with GPU-hour budgets and curves. |
| [Gates and exit bars](gates.md) | Run GPU, native, and paired split gates, and interpret test-only contexts and failures. |
| [Phase 6 validation](validation.md) | Run the zero-trust independent validation harness, 10k paired Monte Carlo stress suite, and Option A C++ twin parity check. |
| [Runtime safety shield](safety-shield.md) | Run opt-in pure-NumPy policies behind `mcore_orc.shield.RuntimeShield` with deterministic fallback, Cat 1 hold, and SW-UI telemetry. |
| [Models and publishing](models-and-publishing.md) | Register model cards, validate schemas, promote/roll back, archive safely, and run `mcore-rl reproduce`. |
| [Using a policy in SW-ORC](sw-orc-export.md) | Export to pure NumPy, load opt-in via registry, and verify the shield and speed-class clamp. |
| [Sim-to-real commissioning](../../software/sim-to-real-commissioning.md) | Hardware bring-up checklist and DR feedback script (`mcore-rl commission`) for B601-DM + ARM-WEE. |
| [Adding a new task](adding-a-task.md) | Register a new RL task (worked paddle-vacuum robustness example). |
| [Troubleshooting](troubleshooting.md) | Diagnose and resolve stale hashes, twin mismatches, missing meshes, and runner locks. |
| [Design decisions](decisions.md) | Review the Phase 0–7 Isaac Sim / Isaac Lab engineering rationale moved from the package README. |

Continue to [Quick start](quick-start.md) or view the live results in [Isaac Sim RL training](../../software/isaac-sim-rl-training.md).
