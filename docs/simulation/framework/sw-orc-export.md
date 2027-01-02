---
title: Using a policy in SW-ORC
description: Export a trained speed controller to pure NumPy behind mcore_orc.timing rl-policy with the classic clamp.
---

# Using a policy in SW-ORC

Export a gated speed-only policy to a lightweight pure-NumPy bundle, register it in `mcore_orc.timing` under `POLICY_SLOT = "rl-policy"`, and verify that `classic` remains the default and the speed-class clamp holds on every segment.

## Before you start

The source model must have passed its generation gate at the current checkout `(geometry, plan_rules)` hashes. `mcore_orc` never imports PyTorch or Isaac Sim at runtime.

!!! warning "Classic stays default; speed-class clamp is non-negotiable"
    `mcore_orc.timing.DEFAULT` is always `"classic"` and cannot be overwritten. For every segment, `mcore_orc.timing.segment_durations` returns `max(policy_duration, classic_duration)` so no exported policy can ever exceed the TCP speed-class cap or `JOINT_SPEED_DEG_S`. Every path is still checked whole-path by `mcore_twin_native`.

## Export and runtime registration flow

Follow how an RSL-RL checkpoint becomes a pure-NumPy timing model checked by `mcore_orc.timing`.

```mermaid
flowchart TD
    Ckpt[Gated model_N.pt] --> Ext[mcore-rl export · extract actor MLP + obs norm]
    Ext --> Bundle[policy_export.json + weights.npz · hashes stamped]
    Bundle --> Reg[register_exported_policy -> timing.register]
    Reg --> Clamp["segment_durations: max(d_rl, d_classic)"]
    Clamp --> Twin[mcore_twin_native whole-path check]
```

![ADR-0025 safety boundary showing exported policy, speed-class clamp, native twin, and hardware interlocks](img/safety-boundary.svg)

## Export and verify from the CLI

```powershell
# Export from a registered model ID and verify clamp + registration
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli export `
  --model arm_transit/gen4/v1 `
  --out .work\exports\gen4_v1 `
  --slot rl-policy `
  --verify
```

`--verify` confirms:

1. `policy_export.json` matches the checkout's `geometry` and `plan_rules` hashes (stale exports are refused with `StaleHashError`).
2. `weights.npz` matches its recorded SHA-256.
3. `mcore_orc.timing.DEFAULT` remains `"classic"`.
4. `mcore_orc.timing.segment_durations` returns finite, positive durations >= `classic_durations` for every segment in both free transit (`250 mm/s`) and `slow_zone=True` (`100 mm/s`, `0.12 rad/s` joint cap).
5. Running `scripts/p4_export_verify.py` in WSL with `MCORE_ORC_TWIN_CHECKER=native` checks every stored transit path whole-path through `mcore_orc.twin.validator.Twin.check_path` (committed evidence for `arm_transit/gen4/v1`: `benchmarks/p4_export_verify.json`, 68/68 paths ok, all speed clamps hold).

## Registering in Python (`SW-ORC`)

The pure-NumPy export for `arm_transit/gen4/v1` (`models/arm_transit/gen4/v1/export/weights.npz`, 438 KB, format `mcore-rl-numpy-mlp-v1`) is committed directly in the repository with zero PyTorch or ONNX Runtime dependencies. In production `SW-ORC`, load strictly through `mcore_orc.policy_loader.load_registered_policy` so registry state, SHA-256 weights/manifest/probe digests, twin hashes (or verified v4->v5 compatibility certificate), and stage rules (`candidate` allowed in sim/dry-run only with explicit flag; hardware requires `production`) are enforced before `RuntimeShield` runs:

```python
from mcore_orc import timing
from mcore_orc.policy_loader import load_registered_policy

# Opt-in load for simulation / dry-run only (classic stays default; hardware requires stage='production')
res = load_registered_policy(
    model_id="arm_transit/gen4/v1",
    simulated=True,
    dry_run=True,
    allow_candidate_in_sim=True,
    register=True,
)
assert res.loaded
assert timing.DEFAULT == "classic"
assert "rl-policy" in timing.available_names()
```

Continue to [Runtime safety shield](safety-shield.md) or [Adding a new task](adding-a-task.md).
