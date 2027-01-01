# MCore `SW-ORC` · Isaac Sim & Isaac Lab RL Arm Motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (Phase 0),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (Phase 1),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (Phase 2),
[MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (Phase 2b),
[MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (Phase 3),
[MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (Phase 4),
[MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) (Phase 5),
[MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (Phase 6),
[MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (Phase 7) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../../../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This package hosts MCore's NVIDIA Isaac Sim 5.1.0 + Isaac Lab `v2.3.2` simulation stack and the config-driven **`mcore-rl`** training framework: deterministic CAD-to-USD export, PhysX 5 wafer-on-fork physics, RTX cameras (`cam-scope`, `cam-up`, `cam-spare`), GPU twin-rule clearance evaluator, resumable CMDP training, native-twin interval-proof gating, registries, and SW-ORC timing export.

## Hard Safety Invariant (ADR-0025)

No RL policy ever bypasses `SW-ORC`'s authoritative collision/clearance twin (`mcore_orc.twin` / `mcore_twin_native`, `SIM_EXCLUSIONS = ()`) or the independent `ELC-PWR` / `SAF-HAZ` hardware safety chain. Exported timing policies register behind `mcore_orc.timing.POLICY_SLOT` (`"rl-policy"`), keep `"classic"` as the default, and are speed-class clamped (`duration >= classic_duration`).

## Documentation (start here)

All guides, generated references, and historical design decisions live in MkDocs:

* **[RL training framework overview](../../../../../../docs/simulation/framework/index.md)** — pipeline, safety model, registries, and architecture
* **[Quick start](../../../../../../docs/simulation/framework/quick-start.md)** — fresh RBPC login & clone to a gated smoke run
* **[Machine setup and `mcore-rl doctor`](../../../../../../docs/simulation/framework/machine-setup.md)** — preset venvs, WSL native twin stamp, vendor meshes, assets
* **[Experiment config reference](../../../../../../docs/simulation/framework/config-reference.md)** — auto-generated from `experiment.schema.json`
* **[Model manifest reference](../../../../../../docs/simulation/framework/model-manifest-reference.md)** — auto-generated from `model_manifest.schema.json`
* **[CLI reference (`mcore-rl`)](../../../../../../docs/simulation/framework/cli-reference.md)** — auto-generated from the live parser
* **[Data stores](../../../../../../docs/simulation/framework/data-stores.md)** · **[Training](../../../../../../docs/simulation/framework/training.md)** · **[Gates and exit bars](../../../../../../docs/simulation/framework/gates.md)** · **[Phase 6 validation](../../../../../../docs/simulation/framework/validation.md)** · **[Models & publishing](../../../../../../docs/simulation/framework/models-and-publishing.md)** · **[SW-ORC export](../../../../../../docs/simulation/framework/sw-orc-export.md)** · **[Runtime safety shield](../../../../../../docs/simulation/framework/safety-shield.md)** · **[Sim-to-real commissioning](../../../../../../docs/software/sim-to-real-commissioning.md)** · **[Adding a task](../../../../../../docs/simulation/framework/adding-a-task.md)** · **[Troubleshooting](../../../../../../docs/simulation/framework/troubleshooting.md)**
* **[Design decisions (Phases 0–7 history)](../../../../../../docs/simulation/framework/decisions.md)** — rationale moved out of this README
* **[Live Phase 4 results page](../../../../../../docs/software/isaac-sim-rl-training.md)** — generated from `runs/p4/` (never hand-edited)

## Quick command summary (RBPC)

```powershell
Set-Location platform\software\units\orchestrator\04-build\src\isaac-rl

# 1. Verify preset venvs, GPU, WSL native twin stamp, hashes, vendor meshes, and assets
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli doctor

# 2. Run the end-to-end smoke pipeline (data -> train -> native gate)
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli pipeline run experiments\arm_transit\smoke.yaml

# 3. Validate committed model cards, registry_state.json, and reproduce hashes (CPU-only, CI-safe)
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models validate --json
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli reproduce arm_transit/gen4/v1 --verify-only

# 4. Run CPU unit tests (no GPU / Isaac required)
C:\venvs\mcore-orc\Scripts\python.exe -m pytest --cov
```

## Package layout

* `mcore_isaac_rl/framework/` — `mcore-rl` framework (`hashes`, `schema`, `model_manifest.schema.json`, `phase6_scorecard.schema.json`, `phase6_validator`, `commissioning`, `registries`, `lifecycle`, `runtime`, `doctor`, `data_ops`, `pipeline`, `export`, `study`, `doc_diagrams`) and `mcore_isaac_rl/cli.py`.
* `experiments/<task>/*.yaml` — declarative experiment and sweep configs validated against `experiment.schema.json`.
* `data/<task>/<store-id>/` — content-addressed reference store manifests (raw `.jsonl` git-ignored; durable copies archived outside worktrees at `C:\Users\raymo\mcore-artifacts\isaac-rl\data\`, override via `MCORE_RL_ARTIFACTS_DIR`).
* `models/<task>/gen<N>/<version>/` — committed Draft 2020-12 schema-validated JSON model cards (`model_card.json`), append-only lifecycle audit log (`models/<task>/registry_state.json`), and `< 5 MB` pure-NumPy exported SW-ORC inference bundles (`export/policy_export.json` + `export/weights.npz`); full `.pt` checkpoints live in the durable RBPC archive (`C:\Users\raymo\mcore-artifacts\isaac-rl\models\`) and are retained for every registered model version and its parent chain. Never delete a training worktree before archiving (`mcore-rl models archive`) and SHA-256 verifying its checkpoints, run logs, and stores.
* `runs/p4/` — committed compact run summaries rendered by CI (`cell-render.yml`, `isaac-rl-visuals.yml`).
* `scripts/` — Phase 1–3 generators, CI visual entry points (`p4_render_all.py`), thin legacy shims (`p4_train.py`, `p4_gate.py`, `p4_gate_split.py`, `p4_publish_run.py`), and `scripts/studies/` for standalone studies.

## Short history

* **Phase 0 (`MCORE-262`):** Native Windows 11 RBPC provisioning (RTX 5070 Ti, Isaac Sim 5.1.0 + Isaac Lab v2.3.2, 1,024-env smoke baseline) and ADR-0025.
* **Phase 1 (`MCORE-263`):** Deterministic 5-layer OpenUSD cell export (`outputs/usd/`) and 100-pose FK + 4-mechanism parity.
* **Phase 2 / 2b (`MCORE-264`, `MCORE-270`):** 3-pad PhysX 5 wafer contact, vacuum retention, B601-DM dynamics, and deterministic RTX cameras (`cam-scope`, `cam-up`, `cam-spare`).
* **Phase 3 (`MCORE-265`):** GPU clearance engine with 0 false negatives against `mcore_twin_native` and CMDP core.
* **Phase 4 (`MCORE-266`):** Gen 0–4 curriculum under drive mode (c) with speed floor, slow zones (`ref_zones.py` + `0.12 rad/s` + conditional `1.0 s` `s = 0` settle), the `mcore-rl` config-driven framework, registered Gen 3 (`arm_transit/gen3/v1`) and Gen 4 (`arm_transit/gen4/v1`) controllers passing all fresh paired split gates at `100.0 %` goal deliveries (`0` red, `0` drop, faster than TOPP-RA), and pure-NumPy SW-ORC export behind `mcore_orc.timing.POLICY_SLOT` (`"rl-policy"`).
* **Phase 5 (`MCORE-267`):** Immutable Draft 2020-12 `model_manifest.schema.json` validated in CI, real-source provenance backfilled on `gen2/v1` (`retired`), `gen3/v1` (`staging`), and `gen4/v1` (`candidate`), append-only promotion/rollback CLI (`models validate | promote | rollback | archive` backed by `models/<task>/registry_state.json`, never altering `mcore_orc.timing.DEFAULT == "classic"`), and `mcore-rl reproduce` (`--verify-only` in CI, `--execute` manual RBPC).
* **Phase 6 (`MCORE-268`):** Standalone zero-trust validation harness decoupled from training reward code (`phase6_validator.py`, `scripts/p6_rollout.py`, `twin-native/bench/p6_native_check.py`, AST-verified in CI), SW-ORC planner v5 joint-margin tracking buffer (`Twin.JOINT_PLAN_MARGIN_DEG = 1.0°`, `PLAN_RULES_VERSION = "5"`, verified v4→v5 compatibility certificate), Canonical Recipe Suite (`99/99` pass @ 240 Hz interval proof, `-1.94%` vs TOPP-RA), 10,000-episode paired Monte Carlo stress suite on fresh unseen store `heldout_phase6_s39266` (**PASS `25/25`**: `0` collisions, `0` normal lift-off drops, `0/9,349` non-vacuum-fault `wafer_lost_off_fork`, `0` twin/joint/singularity violations with `min_joint_margin = 12.02°`, `0` interlock breaches, `0` GPU-pass/native-fail, `-1.68%` vs TOPP-RA; unmitigated vacuum-loss wafer loss — Gen 4 `420`, TOPP-RA `424`, `classic` `387` — reported in full as a non-gating metric per owner decision dated `2027-01-01`), and Draft 2020-12 `phase6_scorecard.schema.json` recorded in `benchmarks/p6_validation_gen4_v1.json` and `arm_transit/gen4/v1` `model_card.json` (`phase6_validation.passed = true`; stage left `candidate`, `mcore_orc.timing.DEFAULT == "classic"` unchanged).
* **Phase 7 (`MCORE-269`):** Deterministic `SW-ORC` runtime safety shield (`mcore_orc/policy_loader.py`, `mcore_orc/shield.py`) consuming the committed pure-NumPy `mcore-rl-numpy-mlp-v1` export (`p99 < 1 ms` on CPU, zero ONNX Runtime dependency), strict hash/certificate/stage gating (`DEFAULT == "classic"` unchanged, `candidate` opt-in in sim/dry-run only, real hardware requires `production`), `100%` fault-injection interception with deterministic `classic` fallback or Cat 1 safe hold (`SHIELD_HOLD`), `0%` false rejections across canonical `transits.json` legs + `e2e-smoke` + `tv1`, `SW-UI` live shield telemetry and dry-run preview panels (`ShieldPanel.tsx`), and the `mcore-rl commission` (`scripts/p7_commissioning.py`) sim-to-real hardware commissioning protocol and DR calibration analyzer. Software shield only — NOT an IEC/UL 61010-1 safety function (`ELC-PWR`, `SAF-HAZ`, ICD-09 hardware interlocks remain independent and non-overridable).
