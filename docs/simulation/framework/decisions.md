---
title: Design decisions
description: Engineering rationale and historical design record for Phases 0-5 of isaac-rl.
---

# Design decisions

Reference the key engineering decisions from Phases 0–5 of MCore's Isaac Sim / Isaac Lab RL pipeline, consolidated here from the legacy `isaac-rl/README.md` so the package README stays concise.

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

### Phase 5 · Model registry, manifest schema & reproducibility ([MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/))

* **Committed JSON manifests + SHA-256 durable archive over MLflow, DVC, and Git-LFS (coordinator decision 2026-12-28):**
  * **MLflow skipped:** MCore's single-workstation (RBPC) training loop already records declarative experiment YAMLs (`experiments/`), compact committed JSON summaries (`runs/p4/`), `metrics.jsonl`, and CI-rendered MkDocs/SVG reports. Adding an MLflow server/SQLite tracking database and extra dependencies into RBPC's preset venvs adds maintenance overhead with no new capability.
  * **DVC skipped:** Content-addressed `model_card.json` + `data/<task>/<store-id>/manifest.json` + `C:\Users\raymo\mcore-artifacts\isaac-rl\archive_manifest.json` with strict SHA-256 checks already keep heavy `.pt` / `.jsonl` / `.usd` files out of git with zero external dependencies or remote-storage plumbing.
  * **Git-LFS skipped:** Avoids GitHub LFS storage/bandwidth quotas and silent pointer-checkout failures in CI. Committed pure-NumPy inference weights (`models/**/export/weights.npz`, 438 KB < 5 MB) keep CI and `SW-ORC` self-contained without LFS.
* **Pure-NumPy export over ONNX and TorchScript (coordinator decision 2026-12-28):** `SW-ORC` already loads the committed 438 KB pure-NumPy MLP bundle behind `mcore_orc.timing.POLICY_SLOT` (`"rl-policy"`) with zero PyTorch or ONNX-runtime dependencies on the N100 cell PC and full CPU CI verification. ONNX and TorchScript exports are skipped for MLP speed controllers to avoid redundant runtime dependencies; `model_manifest.schema.json` keeps `export.format` extensible if a future vision/CNN policy requires ONNX.
* **Honest legacy provenance backfilling:** Pre-Phase-5 model cards (`arm_transit/gen2/v1`, `gen3/v1`, `gen4/v1`) set `legacy_pre_schema_v1: true` and record `null` with an explicit `"not_recorded: ..."` reason for telemetry not captured at training time (such as `nvidia-smi` hardware output), never reconstructing or guessing values. New `schema_version: 1` cards forbid `null` provenance fields.
* **Registry promotion decoupled from SW-ORC runtime default:** Promoting a model to `candidate` or `production` updates only `model_card.json` and the append-only `models/<task>/registry_state.json` audit log; `mcore_orc.timing.DEFAULT` always remains `"classic"`, and switching the cell to `rl-policy` stays a separate owner/coordinator decision.
* **CI-safe vs manual RBPC reproduction:** `mcore-rl reproduce --verify-only` validates schema, lineage, store hashes, and cross-platform deterministic export probes in CI; `--execute` is strictly refused in CI and runs manually on RBPC.

### Phase 6 · Independent validation, 10k Monte Carlo stress & C++ parity ([MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/))

* **Safety-first exit bar replacing the original ≥15 % cycle-time target (owner decision 2026-12-29, recorded on MCORE-268):** The original ≥15 % cycle-time reduction target in MCORE-268 predated the 2026-12-20 speed-only timing decision and the `mcore_orc.timing` classic speed-class clamp. Measured on `arm_transit/gen4/v1` at `geometry=fbef6b459b9172db` / `plan_rules=a39337dcd969a23a` (`PLAN_RULES_VERSION=5`):
  * **SW-ORC `classic`** (`5.0292 s` mean across the 99 canonical recipe + stored legs) runs at the hard TCP/joint cap with zero acceleration, corner, or friction limits and is the mathematical clamp floor (`policy_s >= classic_s` verified on all `68/68` `transits.json` paths; executed PhysX ratio `1.895×` vs `classic`, `1.000×` clamped inside `mcore_orc.timing`).
  * **Physically feasible TOPP-RA** is already time-optimal on fixed polylines under identical joint-speed, acceleration, corner-jump, torque, and `mu_s = 0.12` friction limits (`9.7182 s` mean on 99 canonical legs; `5.0276 s` mean on 8,500 paired MC goal-delivery legs).
  * **Gen 4 (`arm_transit/gen4/v1`)** achieves **`9.5293 s` (`-1.94 %`)** vs TOPP-RA on the 99 canonical legs and **`4.9432 s` (`-1.68 %`)** on 10k paired MC, while cutting peak jerk by `34–63 %` (`120.1` vs `182.4 rad/s³` canonical; `123.5` vs `239.3 rad/s³` nominal DR; `126.7` vs `345.0 rad/s³` tolerance corners).
  * Because ≥15 % is physically unreachable for any legal speed-only policy under the classic clamp, by **owner decision dated 2026-12-29** the Phase 6 exit bar is: `0` collisions, `0` wafer drops, `0` twin/joint-limit/singularity violations, `100 %` safe-stop / Cat 1 / shutter compliance, Gen 4 mean cycle `<=` TOPP-RA, and every `mcore_orc.timing.rl-policy` segment `>= classic`.
* **SW-ORC planner joint-margin tracking buffer (`Twin.JOINT_PLAN_MARGIN_DEG = 1.0°`, `PLAN_RULES_VERSION = "5"`, PM-approved 2026-12-29):** The initial Phase 6 v4 run on `heldout_phase6_s39266` exposed a planner-vs-servo gap: SW-ORC planned leg `heldout-rnd-39266-00097` at `10.018°` joint margin (`0.018°` above the `10.0°` guarded box), causing dips `< 10.0°` across all three controllers — Gen 4 (`27/44` dips to `9.933°`), paired TOPP-RA (`24/44` dips), and production SW-ORC `classic` (`9.969°` even at zero DR; `27/44` MC dips down to `9.8365°`). Across all `20,198` v4 episodes, worst joint-margin drop was `0.4439°` (p99.9 `0.3092°`) and worst per-joint polyline tracking error was `0.5610°`. Adding `Twin.JOINT_PLAN_MARGIN_DEG = 1.0°` (`2.25×` max margin drop, `1.78×` max tracking error; enforced during planning in both Python `Twin` and C++ `mcore_twin_native` while keeping the runtime `10.0°` rule unchanged) bumps `PLAN_RULES_VERSION` from `"4"` to `"5"` (`plan_rules` hash `dede1cecd902ca7a` → `a39337dcd969a23a`).
* **v4→v5 compatibility certificate (PM-approved 2026-12-29):** `arm_transit/gen4/v1` keeps `trained_at_hashes.plan_rules = "dede1cecd902ca7a"` as training history and is accepted under v5 by `mcore-rl models validate` only with its verified SHA-256 certificate (`models/arm_transit/gen4/v1/v4_to_v5_compatibility.json`), proving that v5 feasible paths are a strict subset of v4 (`68/68` `transits.json` paths, `100/100` canonical legs, and `179/181` `heldout_phase6_s39266` legs are byte-identical under v5; only `00097` and `00145` replanned). Re-running the 2 changed legs eliminated all joint-margin dips for Gen 4 (`0/10,099`, min `12.02°`), paired TOPP-RA (`0/10,000`), and production `classic` on `00097` (`0/44` dips, min `15.874°`).
* **Honest `wafer_lost_off_fork` reporting & on-path vacuum-loss envelope (PM-approved 2026-12-29; owner decision 2027-01-01):** Renamed `wafer_off` to `wafer_lost_off_fork` and updated `p4_vacuum_envelope.py` + `vacuum_limit_independent()` from Gen 2's off-path levelling model to the on-path speed-only stop Gen 4 actually executes (Q17). Across the `750` unmitigated vacuum-loss fault draws, Gen 4 records `420` `wafer_lost_off_fork` (`410` unavoidable on-path `vac_limit` + `10` on-path feasible where braking path curvature carried tilt past `atan(mu_s)`), paired TOPP-RA records `424`, and production `classic` records `387`; in all `420` Gen 4 cases the wafer slides off an elevated tilted fork (`160.4–673.2 mm` above deck) and falls `47.9–618.2 mm` (median `308.5 mm`) onto the deck (`162`), rack (`158`), WET (`34`), CUR (`33`), PRS (`30`), or WIO (`3`) — a drop in plain terms, never at rest on the paddle. Plainly, **the trained Gen 4 controller (`420`) loses about 8 % (`+8.5 %`, `+33` wafers) more wafers than `classic` (`387`) under unmitigated vacuum failure**; this gap feeds directly into the later default-controller decision.
  * **Owner decision (2027-01-01, PR #150 / MCORE-268):** Wafers lost off the fork after an unmitigated vacuum failure do **not** count against the Phase 6 0-drop bar. The 0-drop and 0-wafer-lost bar applies to every run without a vacuum fault, where the count is **`0 / 9,349`** (`0 / 99` Canonical + `0 / 9,250` MC non-vacuum-fault strata). Vacuum-loss wafer loss stays reported in full as a non-gating metric and is fixed through the paddle vacuum robustness work (done at the end; no end-effector redesign). With every gating check passing (`25/25`), `phase6_validation.passed` is `true` while `arm_transit/gen4/v1` stays at `candidate` and `mcore_orc.timing.DEFAULT` stays `"classic"` (promotion and default-controller selection remain separate decisions).
* **Zero-trust harness independence enforced in CI:** All Phase 6 validation modules (`phase6_validator.py`, `p6_rollout.py`, `p6_native_check.py`, `p6_plots.py`) are AST-checked in `tests/test_phase6_validation.py` to forbid imports of `rsl_rl`, `p4_train`, `cmdp_spec`, `Lagrangian`, `RewardsCfg`, `ManagerBasedRLEnv`, or `transit_env`. Inference loads strictly from the committed pure-NumPy export bundle (`models/arm_transit/gen4/v1/export/weights.npz`).
* **Option A authoritative C++ twin parity:** 100 % of Canonical + 10,000 Monte Carlo policy trajectories (`10,099` episodes) are checked in WSL `mcore_twin_native` (`check_path` + shutter band + `joint_margin_deg >= 10°` + `sigma_min >= 0.01 m/rad` + independent Coulomb/Cat 1 physics), plus full `240 Hz` + `0.05 mm` interval proof on 100 % of Canonical legs, all GPU-unresolved (`< 1.0 mm`) episodes, and all fault/violation/replanned episodes (`286` episodes, `292,771` intervals, `0` collisions, `0` violations, `0` misses/breaches/unresolved, `0` GPU-pass/native-fail, **`parity_ok = true`**).
* **Simulator-only safety interrupt fixes (`TransitCore`):** Fixed the path-mode door-open Cat 1 deceleration clamp (1.5·dt lead with ICD-09 9.5 K5 halt enforcement) and added mid-transit `WET-EXH.shutter` closing events with lookahead band keep-out (`heldout-stored-0014` band-crossing leg: `100/100` safe halts, `0` breaches; `375/375` door-open Cat 1 stops, `0` breaches). These are **simulator fixes only**; the cell's hardware interlocks (`ELC-PWR`, `SAF-HAZ`, ICD-09) remain independent.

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
