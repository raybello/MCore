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

* **Paired DR comparison:** Both the policy and the TOPP-RA baseline run on identical per-episode DR draws (`PerEpisodeRNG`) and the exact same zoned store (`ref_zones.py`, including the conditional 1.0 s `s = 0` settle dwell on slow-zone departures). An episode where both fail is classified as a **drive failure**; an episode where the control passes and the policy fails is a **policy-only failure**.
* **Separate delivery vs safe-stop counts:** Every gate summary reports **goal deliveries** (normal legs reaching `q1` within `p4_spec` tolerances: `0.5 deg` per joint and `2.0 mm` TCP) and **correct vacuum-loss safe stops** separately beside the combined success rate.
* **Fresh unseen held-out seed:** Whenever a held-out store seed (for example, `9266`) is inspected for failure diagnosis during training, the final Gen 3 and Gen 4 gates must also be evaluated on a **fresh held-out seed never used for debugging** (planned with `mcore-rl data plan`), and both the debugging-seed and fresh-seed results are reported side by side.
* **GPU-pass / native-fail check:** Any episode that passes on GPU with clearance >= 1.0 mm (`GPU_RESOLVED_MM`) but fails under `mcore_twin_native` is an immediate stop-and-report defect.
* **Test-only contexts:** Synthetic shutter-closed contexts such as `heldout-stored-0014` (re-indexed from `0012` after #129; already marked `band` by `--band`) are declared explicitly in `gate.exclude_test_only` so they are reported separately and never silently hidden or miscounted as policy failures.
* **Vacuum-loss physics envelope:** Injected vacuum-loss episodes where no post-detection response can prevent wafer slip under Coulomb physics (`p4_vacuum_envelope.json`) are reported apart under `vac_loss.measured_limit`.

## GPU cause codes and native gate treatment

Every episode recorded by `p4_eval.py` carries a GPU termination `outcome.cause` from `TransitCore` (`mcore_isaac_rl/gpu/transit_core.py`). The native gate (`twin-native/bench/policy_eval.py`) combines the GPU cause with an independent native kinematics goal check (`mcore_orc.kinematics`, `<= 0.5 deg` per joint and `<= 2.0 mm` TCP from `q1`) and the authoritative `mcore_twin_native` + 0.05 mm interval proof:

| GPU `cause` | Meaning in `TransitCore` | Native gate treatment (`policy_eval.py`) |
|---|---|---|
| `0` | Timeout or still running (did not reach goal or safe stop within step limit) | **Fail** (`success = false`). |
| `1` | Clean GPU success (`success & clean`): reached `q1` within tolerance (normal leg) or held safe stop cleanly (vacuum-loss leg), with 0 GPU twin violations, 0 red, 0 drop, and slip < 0.25 mm | **Pass** iff native proof is clean (0 amber/red, 0 misses/breaches/unresolved, near-pair certified), wafer held, and (for non-vacuum-loss legs) `traj[-1]` natively reaches `q1` within 0.5 deg and 2.0 mm TCP. |
| `2` | Terminated on wafer slip (`> 0.5 mm` ICD-03 hard limit) | **Fail** (`success = false`, `slip_fail = true`). |
| `3` | Terminated on wafer drop | **Fail** (`success = false`, `drop = true`). |
| `4` | Terminated on safety interlock breach (door Cat 1 stop envelope or shutter-closed keep-out band) | **Fail** (`success = false`). |
| `5` | `success & ~clean`: **either** (a) normal leg reached `q1` after an earlier conservative GPU-only twin flag, **or** (b) vacuum-loss leg held a safe stop short of `q1` while `~clean` | **Safe stops never count as successes.** Succeeds **only** if not a safe stop / vacuum loss, `traj[-1]` natively satisfies `<= 0.5 deg` and `<= 2.0 mm` TCP from `q1`, wafer is held (`drop = 0`, `slip_fail = 0`, `wafer_off = 0`), and `mcore_twin_native` + 0.05 mm interval proof report 0 violations. Every such episode is reported explicitly in `summary.gpu_only_flags` (count, rate, episode list) so GPU-vs-native parity stays visible. |
| `10 + i` | Terminated on a GPU twin violation; `i` is the index of the lowest-margin rule class in `cmdp_spec.BARRIER_CLASSES` (`twin_rules.RuleClass`: `0` arm-other, `1` arm-own, `2` tool-other, `3` tool-own, `4` tool-lid, `5` pair-rule, `6` struct-arm, `7` struct-enc, `8` struct-deck, `9` struct-elc, `10` cradle-fit, `11` cradle-zone, `12` walls, `13` deck, `14` self, `15` self-near, `16` joint-margin, `19` paddle-tilt; `17` shutter-band and `18` sigma-min are excluded from violation causes) | **Fail** (`success = false`); native proof still grades the trajectory for collision/amber diagnostics. |

## Reading `min_margin_mm`

`min_margin_mm` in `native.json`, `eval_summary.json`, and `benchmarks/p4_framework_acceptance.json` is computed as `min(distance_mm - rule_mm)` over every active twin rule pair (`rule_mm > -1e8`, excluding contact-only `SELF_NEAR` pairs where `rule_mm == 0`).

* It measures **clearance beyond the applicable twin rule**, **not** physical surface-to-surface gap.
* **`0.0 mm`** means the closest active pair reached its required clearance rule boundary (for example, 5.0 mm physical gap against a 5.0 mm rule, or 10.0 mm against a 10.0 mm rule) — **not touching**. Both the committed Gen 2 baseline (`runs/p4/gen2/eval_summary.json`) and the framework Gen 2 reproduction (`gen2_repro_pr1`) report `min_margin_mm = 0.0 mm` with `0` violations and `0` collisions.
* **`< 0.0 mm`** is a twin rule breach (`amber` violation); **`distance_mm <= 0.0 mm`** is physical contact (`red` collision).
* In the Gen 0 `smoke` acceptance run (`smoke_quickstart`, 5 iterations, 64 envs, stations absent), `min_margin_mm = 0.44 mm` is a **smoke-test plumbing measurement only**, not a deployed cell policy.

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
