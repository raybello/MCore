---
title: Runtime safety shield
description: Deterministic runtime motion shield, opt-in pure-NumPy loading, stage enforcement, fallback/hold semantics, and fault audit.
---

# Runtime safety shield

Run any exported pure-NumPy RL timing policy (`mcore-rl-numpy-mlp-v1`) through `SW-ORC`'s deterministic runtime safety shield (`mcore_orc.shield.RuntimeShield` + `mcore_orc.policy_loader`), enforcing cryptographic provenance, stage gating, twin/kinematic/wafer bounds, and deterministic fallback to `classic` (or Cat 1 safe hold) before any command reaches `ARM-INT`.

## Before you start

Read [Using a policy in SW-ORC](sw-orc-export.md) and [Phase 6 validation](validation.md). Verify `mcore-rl models validate --json` passes for `arm_transit/gen4/v1` at the current checkout `(geometry, plan_rules)` hashes.

!!! warning "Non-safety-function boundary (IEC/UL 61010-1)"
    `RuntimeShield` is a **software motion verifier** and is **NOT a safety function** under IEC/UL 61010-1. The hardware safety chain (`ELC-PWR`, `SAF-HAZ`, Pilz PNOZmulti 2, K1/K2 MAIN, K3/K4 WET PERMIT, K5A+K5B Cat 1 arm power, and ICD-09 interlocks) remains completely independent, hardware-enforced, and non-overridable. No software path in `SW-ORC`, `SW-UI`, or `isaac-rl` bypasses or weakens any hardware interlock.

## Decision flow

Follow how every policy-proposed trajectory is authenticated, timed, verified, and either executed, deterministically fallen back to `classic`, or halted via Cat 1 safe hold:

![Deterministic runtime safety shield decision flow](img/runtime-safety-shield.svg)

## Opt-in loading and stage enforcement

`mcore_orc.timing.DEFAULT` always remains `"classic"`. No policy is loaded or registered unless explicitly opted in via CLI flags (`--enable-rl-policy`), environment variables (`MCORE_ORC_ENABLE_RL_POLICY=1`), or `mcore_orc.policy_loader.load_registered_policy(...)`:

1. **Registry-only loading:** Weights load strictly through `models/<task>/registry_state.json` and `models/<task>/gen<N>/<ver>/model_card.json` (format `mcore-rl-numpy-mlp-v1`, zero ONNX Runtime or PyTorch dependencies).
2. **Cryptographic & hash verification:** Verifies `policy_export.json` SHA-256, `weights.npz` SHA-256, cross-platform `deterministic_probe_sha256`, live `geometry` hash against `transits.json` and `Twin`, and `plan_rules` hash (v5 directly, or v4 with a SHA-256 verified `v4_to_v5_compatibility.json` strict-subset certificate). Any mismatch refuses to load and stays on `classic`.
3. **Stage enforcement:**
   * **`candidate` models (`arm_transit/gen4/v1`):** Permitted **only** in dry-run and simulation behind an explicit opt-in flag (`allow_candidate_in_sim=True` / `--allow-candidate-policy`).
   * **Real hardware (`simulated=False, dry_run=False`):** Strictly requires `stage == "production"` and an active `production` pointer in `registry_state.json`. Currently no model is `production` (`active.production: null`); attempting to command real hardware with a candidate model is refused at load time, in `POST /api/v1/runs` (HTTP 403), and inside `RuntimeShield`.

## Deterministic verification checks

Before any policy-proposed trajectory reaches `ARM-INT`, `RuntimeShield.verify_and_select` checks:

| Check | Bound / Source | Rejection Reason Code |
|---|---|---|
| Hardware stage gate | Real hardware requires `stage == "production"` | `SHIELD_STAGE_NOT_PRODUCTION` |
| Runtime provenance | `weights.npz` SHA-256 and live `(geometry, plan_rules)` | `SHIELD_WEIGHTS_HASH_MISMATCH` / `SHIELD_TWIN_HASH_MISMATCH` |
| Inference latency budget | Wall-clock timeout (`p99 < 1.0 ms` on CPU) | `SHIELD_INFERENCE_TIMEOUT` |
| Output hygiene | Finite, positive, exact segment count | `SHIELD_NONFINITE_OUTPUT` |
| Classic speed floor | Every segment `d_policy >= d_classic` (checked pre-clamp) | `SHIELD_SEGMENT_SHORTER_THAN_CLASSIC` |
| Collision & clearance | `mcore_twin_native` / `Twin.check_path` (all `twin.yaml` rules) | `SHIELD_COLLISION` / `SHIELD_CLEARANCE_BREACH` |
| Joint limits + v5 buffer | `joint_margin >= 10.0° + 1.0° = 11.0°` (`Twin.JOINT_PLAN_MARGIN_DEG`) | `SHIELD_JOINT_LIMIT` |
| Singularity floor | Position Jacobian `sigma_min >= 0.01 m/rad` | `SHIELD_SINGULARITY` |
| Velocity / accel / jerk | TCP speed class, joint speed (`0.12 rad/s` slow zone), accel & jerk caps | `SHIELD_OVER_SPEED` / `SHIELD_OVER_ACCEL` / `SHIELD_OVER_JERK` |
| Wafer tilt & friction cone | Paddle tilt `<= 30.0°`; Coulomb `eta_fric <= 1.0` (`mu_s = 0.12`), no liftoff | `SHIELD_TILT_EXCEEDED` / `SHIELD_FRICTION_CONE` |

* **Fallback (`status = "fallback"`):** Any rejection falls back deterministically to the verified `classic` timing for that segment and logs the reason code.
* **Cat 1 safe hold (`status = "hold"`):** If the `classic` fallback also fails verification, `RuntimeShield` raises `ShieldHoldError` (`SHIELD_CLASSIC_UNVERIFIED`), stops the arm (`arm.stop()`), emits alarm `SHIELD_HOLD`, and transitions PackML to `Held`.

## Fail-safe defaults

`Cell.get_shield()` and `Cell._shielded_move()` enforce three fail-safe defaults so missing metadata or sensor signals can never weaken runtime checks:

* **Unknown clock treated as real hardware (`simulated=False`):** When `cell.clock` is `None` or lacks a `.simulated` attribute (and as the default of `RuntimeShield(..., simulated=False)`), the shield treats the cell as real hardware and enforces the `stage == "production"` requirement (`SHIELD_STAGE_NOT_PRODUCTION`).
* **Measured paddle vacuum only (friction-only fallback when missing):** For wafer-carrying moves, `_shielded_move()` reads the measured `S5` paddle vacuum pressure (`sensors.paddle_kpa() <= -50.0 kPa`, `ICD-03 §3.2`) rather than trusting the `V6` valve command (`paddle_valve`). If the sensor is missing, unreadable, or above `-50.0 kPa`, the shield evaluates `vacuum_on=False` (gravity + Coulomb friction only, `mu_s = 0.12`), keeping the friction-cone check conservative and falling back to `classic` (or holding if `classic` also breaches the cone).
* **No unverified `lead-in` bypass (`LEAD_IN_CLASSIC`):** `speed_class == "lead-in"` never skips the shield. Whenever any timing (including an active RL policy) is selected, `RuntimeShield.verify_and_select()` forces classic `LEAD_IN_S` (`1.0 s`) duration without invoking the policy and logs a `LEAD_IN_CLASSIC` pass-through decision before `ARM-INT` executes the settle rest.

## Verification evidence

Live benchmark results and fault-injection audit are committed in [`benchmarks/p7_shield_validation.md`](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p7_shield_validation.md):

* **CPU inference latency (`arm_transit/gen4/v1`, 1,000 queries):** **p50 = `0.0637 ms`**, **p99 = `0.0984 ms`** (`< 1.0 ms` target — PASS, zero ONNX Runtime).
* **Injected unsafe-action audit:** **`15/15` (`100.0%`)** intercepted with deterministic `classic` fallback or Cat 1 safe hold.
* **Shielded dry-run rejection rate (valid `gen4/v1`):** **`0 / 216` (`0.00%`)** across `68` canonical `transits.json` legs (`+0.04 mm` min clearance slack, `53.2%` min slip margin), `e2e-smoke` (`30` motions), and `tv1` (`118` motions).

![Phase 7 CPU inference latency distribution and 100% fault-injection interception audit](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_shield_latency_and_faults.png)

![Phase 7 shielded dry-run clearance, wafer slip, and joint margins across 68 canonical legs](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_shield_margins.png)

![Phase 7 shielded dry-run wafer transit animation with live clearance and slip margin](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_shielded_dryrun.gif)

## Running with opt-in `rl-policy` in simulation

```bash
# Serve simulated SW-ORC with opt-in candidate rl-policy (classic remains default)
mcore-orc serve --sim --enable-rl-policy --allow-candidate-policy --ui-dir platform/software/units/operator-ui/02-design/app/out

# Run a shielded dry-run preview of e2e-smoke or tv1 via CLI
mcore-orc plan --recipe e2e-smoke --slots 1 --enable-rl-policy --allow-candidate-policy --timing rl-policy
```

Continue to [Sim-to-real commissioning](../../software/sim-to-real-commissioning.md) or [Design decisions](decisions.md).
