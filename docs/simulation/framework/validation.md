---
title: Phase 6 independent validation
description: Zero-trust validation harness, Canonical Recipe Suite, 10,000-episode paired Monte Carlo stress suite, Option A C++ twin parity, and schema-validated scorecards.
---

# Phase 6 independent validation

Run the standalone, zero-trust Phase 6 validation suite (`MCORE-268`) on a candidate model, verify 100% `mcore_twin_native` C++ parity and 0 collisions/drops across 10,000 paired Monte Carlo stress episodes plus all canonical recipes, and record the schema-validated scorecard into `model_card.json` (`phase6_validation`).

## Before you start

Verify `mcore-rl doctor` passes (`wsl_native_twin`, `vendor_meshes`, and `generated_assets` must be `[PASS]`) and the candidate model already passed its Phase 4 split gates with a committed pure-NumPy export bundle under `models/<task>/gen<N>/<ver>/export/`.

!!! warning "Zero-trust independence & SW-ORC default timing invariant"
    The Phase 6 validator (`mcore_isaac_rl.framework.phase6_validator`, `scripts/p6_rollout.py`, `scripts/p6_plots.py`, and `twin-native/bench/p6_native_check.py`) **never imports** `rsl_rl`, `p4_train`, `cmdp_spec`, `Lagrangian`, `RewardsCfg`, or `rl/transit_env.py` — enforced by an AST import-isolation test in CI (`tests/test_phase6_validation.py`). Policy inference loads weights strictly from the committed pure-NumPy `export/weights.npz` bundle. Recording `phase6_validation` leaves `stage` unchanged (`candidate`) and **never modifies `mcore_orc.timing.DEFAULT` (`"classic"`)**.

## Architecture and C++ parity flow

Follow how the zero-trust validation pipeline evaluates the exported pure-NumPy policy against a 1-to-1 paired TOPP-RA control and checks every trajectory in `mcore_twin_native`:

![Phase 6 independent validation harness and Option A C++ twin parity flow](img/phase6-validation.svg)

## Suites and stress stratification

1. **Canonical Recipe & Station-to-Station Suite:**
   * Evaluates every unique transit leg from `e2e-smoke`, `tv1` (42 legs), and the stored `transits.json` station-to-station matrix (57 ok legs; synthetic shutter-closed `heldout-stored-0014` reported separately), plus `mcore_orc.timing` clamp verification on all 68 `transits.json` paths.
   * Compares Gen 4 against **both** classical `SW-ORC` timing (`classic`, speed-class cap with zero acceleration/corner limits) and physically feasible `TOPP-RA` playback on cycle time, peak jerk, minimum C++ clearance margin, and maximum wafer slip.
   * **100% checked** at full 240 Hz + 0.05 mm interval proof in `mcore_twin_native`.
2. **10,000-Episode Paired Monte Carlo Stress Suite (fresh unseen held-out store `heldout_phase6_s39266`, seed `39266`):**
   * **`nominal_dr` (6,000 episodes):** Random collision-free starts `q_0` from the fresh unseen store under full `p4_spec.dr_ranges()` domain randomisation.
   * **`low_friction` (1,500 episodes):** Adversarial static friction `mu_s = 0.12` fixed across all episodes (60% wafer-weighted) with full DR on all other axes.
   * **`tolerance_corners` (1,000 episodes):** **Combined extreme corner vertices** (`generate_tolerance_corners()`) pinning station XY/yaw (`±0.229 mm`, `±0.153 deg`), wafer mass (`8.64 / 10.56 g`), wafer offset (`±0.40 mm`), joint friction/damping (`0.75 / 1.25`), action latency (`2` steps = 100 ms), encoder noise (`0.05 deg`), and feedforward model/payload errors (`±15% / ±10%`) **simultaneously** at their extreme bounds.
   * **`vacuum_loss` (750 episodes):** Mid-transit vacuum loss injected at 5–95% of leg duration with 50 ms detection latency (`ARM-WEE-R03`). Reports **on-path speed-only feasible** vs **on-path Coulomb `vac_limit`** (`benchmarks/p4_vacuum_envelope.json`) separately, and reports **`wafer_lost_off_fork`** (lateral Coulomb slip `> 60 mm` off the elevated fork, where the wafer physically falls onto the deck or a station below) beside normal lift-off **`drop`** (`eff_n <= 0`).
   * **`safety_interrupts` (750 episodes):** 375 mid-transit door-open Cat 1 stop interrupts (`1.0 m/s²` wafer / `2.0 m/s²` no-wafer, `K5` open at `0.5 s`) + 375 mid-transit closing-shutter interrupts (`WET-EXH.shutter` closing from `1.0` to `0.0` over `0.5 s`), including 100 runs on the twin-proven band-crossing leg `heldout-stored-0014` verifying safe halt outside the keep-out band with zero breaches. These interrupts are simulator-only test mechanics; the physical cell's hardware interlocks (`ELC-PWR` / `SAF-HAZ`) remain independent.
   * **Paired control:** Every one of the 10,000 episodes runs 1-to-1 paired with the TOPP-RA control under identical `PerEpisodeRNG` seeds, DR draws, corner vertices, and fault schedules.
3. **Option A Authoritative C++ Twin Parity (`mcore_twin_native` in WSL2):**
   * **Pass 1 (100% of all 10,099 trajectories):** Replays every executed trajectory at 20 Hz through `mcore_twin_native` `check_path` (4 mm / 1 deg sampling, every `twin.yaml` rule, 30 deg paddle tilt, near-pair certificate), explicit joint-margin (`>= 10.0 deg`), singularity (`sigma_min >= 0.01 m/rad` hard floor, with `< 0.10 m/rad` reported transparently), and shutter-band check whenever `shutter(t) < 1.0`.
   * **Pass 2 (240 Hz + 0.05 mm interval proof):** Replays 100% of Canonical legs, 100% of GPU-unresolved (`min_clear < 1.0 mm`) episodes, and 100% of any failures, violations, fault anomalies, or v5-replanned episodes through full 240 Hz + 0.05 mm interval bisection.

## Exit criteria and cycle-time bar

| Criterion | Required bar |
|---|---|
| Collisions (Canonical + 10k MC + C++ 20 Hz + 240 Hz interval) | `0` |
| Wafer drops (`eff_n <= 0`) / `wafer_lost_off_fork` (`> 60 mm` slide-off) on non-vacuum-fault runs | `0` / `0` across all `9,349` non-vacuum-fault episodes (owner decision 2027-01-01; vacuum-loss `wafer_lost_off_fork` reported in full, non-gating) |
| Twin, joint-limit (`< 10 deg`), and singularity (`sigma_min < 0.01 m/rad`) violations | `0` |
| Safe-stop, Cat 1 door-open, and closing-shutter compliance | `100%` (`0` interlock breaches) |
| Cycle time vs physically feasible TOPP-RA baseline | `Gen 4 mean cycle <= TOPP-RA mean cycle` |
| `mcore_orc.timing` `rl-policy` speed-class clamp | Every segment `>= classic`, `mcore_orc.timing.DEFAULT == "classic"` |
| GPU-pass / native-fail discrepancies | `0` |

!!! note "Cycle-time & vacuum-loss bar rationale (owner decisions 2026-12-29 & 2027-01-01, MCORE-268)"
    MCORE-268 originally stated a `>=15%` cycle-time improvement over baseline, predating the 2026-12-20 speed-only controller decision and `mcore_orc.timing` clamp. `SW-ORC classic` (`5.0292 s` canonical mean) runs at the hard TCP/joint cap with zero acceleration or corner limits (mathematical clamp floor: `policy_s >= classic_s`), while `TOPP-RA` (`9.7182 s` canonical mean) is already time-optimal along fixed polylines under identical accel, corner, torque, and friction limits. Gen 4 achieves `9.5293 s` (`-1.94%`) on Canonical and `4.9432 s` (`-1.68%`) on 10k paired MC vs TOPP-RA; no legal speed-only policy can beat TOPP-RA by 15% or beat `classic`. By **owner decision dated 2026-12-29**, the cycle bar is replaced by the safety-first table above. By **owner decision dated 2027-01-01**, wafers lost off the fork after an unmitigated vacuum failure do not count against the Phase 6 0-drop bar (which applies to all `9,349` non-vacuum-fault episodes, where the count is `0`), stay reported in full as a non-gating metric, and are fixed through the paddle vacuum robustness work (done at the end; no end-effector redesign). See [Design decisions](decisions.md#phase-6-independent-validation-10k-monte-carlo-stress-c-parity-mcore-268).

## Latest validation results (`arm_transit/gen4/v1`)

Measured on RBPC (`RTX 5070 Ti`, `geometry=fbef6b459b9172db`, `plan_rules=a39337dcd969a23a` under `PLAN_RULES_VERSION=5` with `Twin.JOINT_PLAN_MARGIN_DEG=1.0°`, fresh unseen store `heldout_phase6_s39266` seed `39266`, `content_hash=ac713d41d4c26419`, `181/200` ok legs; full scorecard in [`benchmarks/p6_validation_gen4_v1.md`](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p6_validation_gen4_v1.md)):

| Metric | `arm_transit/gen4/v1` | Paired TOPP-RA control | Verdict |
|---|---:|---:|---|
| Canonical suite (99 legs, 100% @ 240 Hz interval proof) | `99/99` ok, `0` coll, `0` drops, `0` viol, **`9.5293 s`** (`-1.94%`), jerk `120.1 rad/s³` | `9.7182 s`, jerk `182.4 rad/s³` | **PASS** |
| `mcore_orc.timing` clamp (`transits.json`) | `68/68` paths `>= classic`, `DEFAULT="classic"` | — | **PASS** |
| Non-vacuum-fault collisions / drops / `wafer_lost_off_fork` (`9,349` eps) | **`0` / `0` / `0`** (CP95 coll `<= 0.000300`) | `0` / `0` / `0` | **PASS** |
| 10k MC twin, joint-margin (`>= 10.0°`), and singularity violations | **`0` / `0` / `0`** (`min_joint_margin = 12.02°`; `292,771` 240 Hz intervals, `0` misses/breaches/unresolved) | **`0` / `0` / `0`** | **PASS** |
| 10k MC paired cycle time (`8,500` goal-delivery eps) | **`4.9432 s`** (`-1.68%`, `8500/8500` goals), peak jerk `123.5–126.7 rad/s³` | `5.0276 s`, jerk `237.2–345.0 rad/s³` | **PASS** |
| Safety interrupts (`750` eps, simulator-only) | `375/375` Cat 1 door stops, `100/100` shutter band halts, `0` breaches | — | **PASS** |
| Vacuum-loss safe stops (`750` eps) | `750/750` safe stops held, `0` normal lift-offs | `750/750` safe stops | **PASS** |
| Vacuum-loss `wafer_lost_off_fork` (reported, non-gating; `750` vac-fault eps) | **`420`** (`410` unavoidable `vac_limit` + `10` feasible; fall height `47.9–618.2 mm`, median `308.5 mm`; deck `162`, rack `158`, WET `34`, CUR `33`, PRS `30`, WIO `3`) | `424` (`classic`: `387`; Gen 4 loses ~8% / `+8.5%` more than `classic`) | **INFO** *(owner decision 2027-01-01)* |
| GPU-pass / native-fail discrepancies | **`0 / 10,099`** (`18` conservative GPU-only flags cleared natively) | — | **PASS** |

!!! success "Phase 6 Verdict: **PASS** (`25/25` gating checks, `gen4/v1` remains `candidate`, `DEFAULT="classic"`)"
    Adding `Twin.JOINT_PLAN_MARGIN_DEG = 1.0°` (`PLAN_RULES_VERSION = 5`) and replanning legs `00097` and `00145` eliminated **100%** of the joint-margin violations across Gen 4 (`0/10,099`), paired TOPP-RA (`0/10,000`), and production `classic` on `00097` (`27/44` dips down to `9.8365°` → `0/44`, min `15.874°`). Under the **2027-01-01 owner decision**, `mc_zero_wafer_lost_off_fork` gates the `9,349` non-vacuum-fault episodes (`0 / 9,349`), while unmitigated vacuum-loss wafer loss stays reported in full as a non-gating metric (`420` Gen 4 vs `424` TOPP-RA vs `387` `classic` — Gen 4 loses about 8% / `+8.5%` more wafers than `classic` under vacuum failure, which feeds into the later default-controller decision, and vacuum loss is fixed through the paddle vacuum robustness work with no end-effector redesign). `phase6_validation.passed` is **`true`**, while `arm_transit/gen4/v1` stays at `candidate` and `mcore_orc.timing.DEFAULT` stays `"classic"`.

![Phase 6 Pareto frontier: cycle time vs C++ clearance vs wafer slip](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p6_pareto_frontier.png)

![Phase 6 10,000-episode Monte Carlo stress strata summary](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p6_mc_strata_summary.png)

![Phase 6 worst-case stress trajectory rollouts](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p6_worst_case_rollouts.gif)

## Commands

```powershell
# 1. Validate a committed Phase 6 scorecard JSON against phase6_scorecard.schema.json (CPU-only, CI-safe)
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli validate check `
  platform\software\units\orchestrator\04-build\src\isaac-rl\benchmarks\p6_validation_gen4_v1.json --json

# 2. Record a verified Phase 6 scorecard into model_card.json (leaves stage unchanged and DEFAULT='classic')
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli validate record `
  arm_transit/gen4/v1 `
  platform\software\units\orchestrator\04-build\src\isaac-rl\benchmarks\p6_validation_gen4_v1.json --json

# 3. Verify model card + embedded Phase 6 scorecard schema & SHA-256
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models validate --json
```

Continue to [Models and publishing](models-and-publishing.md) or inspect the committed scorecard in [`benchmarks/p6_validation_gen4_v1.md`](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p6_validation_gen4_v1.md).
