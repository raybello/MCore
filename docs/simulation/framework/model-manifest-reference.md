---
title: Model manifest reference
description: Immutable Draft 2020-12 JSON Schema for registered model cards (model_manifest.schema.json).
---

# Model manifest reference

<!-- Generated from mcore_isaac_rl/framework/model_manifest.schema.json via `mcore-rl docs generate`. -->

Every registered model card under `isaac-rl/models/<task>/gen<N>/<version>/model_card.json` is validated in
CI against `mcore_isaac_rl/framework/model_manifest.schema.json` (JSON Schema Draft 2020-12).

## Before you start

New cards (`schema_version: 1`, `legacy_pre_schema_v1: false`) must record complete provenance with zero
`null` provenance fields and an empty `not_recorded` map. Pre-Phase-5 historical cards set
`legacy_pre_schema_v1: true` and must document every unrecorded provenance field in `not_recorded` with a
`not_recorded:` reason rather than reconstructing or guessing values.

!!! warning "Registry stage does not change SW-ORC default timing"
    Promoting a model to `candidate` or `production` updates only registry metadata (`model_card.json` and
    the append-only `registry_state.json`). It never modifies `mcore_orc.timing.DEFAULT` (`"classic"`) or
    switches what the cell runs.

## Schema keys

| Key | Type | Default / Req | Description |
|---|---|---|---|
| `schema_version` | const `1` | **required** | Model manifest schema version (must be 1). |
| `model_id` | string | **required** | Canonical registry identifier (<task>/gen<N>/<version>). (regex `^[a-z][a-z0-9_]*/gen[0-9]+/v[0-9]+[a-z0-9._-]*$`) |
| `task` | string | **required** | Registered task name (e.g. arm_transit). (regex `^[a-z][a-z0-9_]*$`) |
| `generation` | integer | **required** | Curriculum generation index (0..4). (>= 0, <= 4) |
| `version` | string | **required** | Monotonic version label within a generation (e.g. v1, v2). (regex `^v[0-9]+[a-z0-9._-]*$`) |
| `stage` | string (`'staging'`, `'candidate'`, `'production'`, `'retired'`) | **required** | Registry lifecycle state. Production is a registry state only and never alters mcore_orc.timing.DEFAULT ('classic'). |
| `legacy_pre_schema_v1` | boolean | `False` | True only for pre-Phase-5 cards backfilled from historical runs where some provenance fields were not recorded at training time. |
| `geometry` | string | **required** | 16-hex SW-ORC cell geometry hash (mcore_orc.cell.geometry_hash) at which the model was gated. (regex `^[0-9a-f]{16}$`) |
| `plan_rules` | string | **required** | 16-hex SW-ORC twin plan_rules hash (mcore_orc.twin.validator.plan_rules_hash) at which the model was gated. (regex `^[0-9a-f]{16}$`) |
| `trained_at_hashes` | object | **required** | Twin hashes at which the checkpoint weights were trained (may differ from gated hashes only when explicitly re-gated). |
| `trained_at_hashes.geometry` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `trained_at_hashes.plan_rules` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `checkpoint_name` | string | **required** | Training checkpoint filename (e.g. model_848.pt). |
| `checkpoint_sha256` | string | **required** | Full SHA-256 hex digest of the raw training checkpoint bytes. (regex `^[0-9a-f]{64}$`) |
| `weights_uri` | string | **required** | Durable host archive path or artifact URI for the training checkpoint (never a temporary worktree path). |
| `parent_model` | string | null | **required** | Optional parent model registry ID used to initialize this generation's weights. (regex `^[a-z][a-z0-9_]*/gen[0-9]+/v[0-9]+[a-z0-9._-]*$`) |
| `parent_checkpoint_sha256` | string | null | **required** | Full SHA-256 hex digest of the parent model checkpoint (required when parent_model is set). (regex `^[0-9a-f]{64}$`) |
| `git_commit` | string | **required** | 40-hex MCore git commit SHA recorded when the model run was created or published. (regex `^[0-9a-f]{40}$`) |
| `run_id` | string | null | **required** | Framework run ID under runs/<task>/<experiment>/<run-id>/. |
| `run_manifest_uri` | string | null | **required** | Package-relative path to the committed run summary manifest (e.g. runs/p4/gen4/manifest.json). |
| `experiment_config` | string | null | **required** | Package-relative path to the declarative experiment YAML (e.g. experiments/arm_transit/gen4_finetune.yaml). |
| `config_sha256` | string | null | **required** | LF-normalized SHA-256 hex digest of the run's config.resolved.yaml (or experiment YAML when no resolved copy exists). (regex `^[0-9a-f]{64}$`) |
| `lock_sha256` | string | null | **required** | LF-normalized SHA-256 hex digest of isaac-rl/requirements-lock.txt at training time. (regex `^[0-9a-f]{64}$`) |
| `isaac_versions` | object | null | **required** | Pinned Isaac Sim, Isaac Lab, RSL-RL, PyTorch, and optional Warp versions from requirements-lock.txt / runtime. |
| `isaac_versions.isaac_sim` | string | **required** |  |
| `isaac_versions.isaac_lab` | string | **required** |  |
| `isaac_versions.rsl_rl` | string | **required** |  |
| `isaac_versions.torch` | string | **required** |  |
| `isaac_versions.warp` | string | null | optional |  |
| `isaac_versions.source` | string | null | optional |  |
| `seeds` | object | null | **required** | Deterministic training and gate evaluation RNG seeds. |
| `seeds.train` | integer | **required** | (>= 0) |
| `seeds.gate` | integer | **required** | (>= 0) |
| `hardware` | object | null | **required** | Training host hardware and driver telemetry captured at run time (null with not_recorded reason only on legacy pre-schema-v1 cards). |
| `hardware.gpu_name` | string | **required** |  |
| `hardware.driver_version` | string | **required** |  |
| `hardware.memory_total_mib` | number | null | optional | (>= 0) |
| `hardware.os` | string | **required** |  |
| `hardware.python` | string | **required** |  |
| `usd_manifest_sha256` | string | null | **required** | LF-normalized SHA-256 hex digest of benchmarks/p1_usd_manifest.json at training time. (regex `^[0-9a-f]{64}$`) |
| `input_stores` | object | null | **required** | Map of store ID to content-addressed store metadata used for training and held-out gating. |
| `gate_results` | object | **required** | Authoritative generation gate verdict (must pass native interval proof with 0 collisions and 0 drops for candidate promotion). |
| `gate_results.passed` | boolean | **required** |  |
| `gate_results.mode` | string (`'gpu'`, `'native'`, `'split'`) | optional |  |
| `gate_results.allow_smoke_bar` | boolean | optional |  |
| `scorecard_uri` | string | null | **required** | Package-relative path to the committed gate scorecard JSON (e.g. runs/p4/gen4/gate.json). |
| `scorecard_sha256` | string | null | **required** | LF-normalized SHA-256 hex digest of scorecard_uri. (regex `^[0-9a-f]{64}$`) |
| `training_gpu_hours` | number | **required** | Cumulative GPU-hours spent training this checkpoint. (>= 0.0) |
| `iterations` | integer | **required** | Total PPO training iterations completed for this checkpoint. (>= 0) |
| `created_at` | string | **required** | ISO-8601 UTC timestamp when the model card was created. (regex `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z\|[+-][0-9]{2}:[0-9]{2})$`) |
| `notes` | string | **required** | Human-readable provenance and release notes. |
| `export_uri` | string | null | **required** | Package-relative path to the exported policy manifest (e.g. models/arm_transit/gen4/v1/export/policy_export.json). |
| `export` | object | null | **required** | Exported SW-ORC inference bundle metadata. Uses pure-NumPy format by default; format is extensible for future architectures. |
| `export.format` | string | **required** | Export bundle format identifier (e.g. mcore-rl-numpy-mlp-v1; extensible). (regex `^[a-z0-9][a-z0-9._-]*$`) |
| `export.slot` | string | **required** | Target mcore_orc.timing slot (never 'classic'). (regex `^(?!classic$)[a-z0-9][a-z0-9._-]*$`) |
| `export.uri` | string | **required** |  |
| `export.manifest_sha256` | string | **required** | (regex `^[0-9a-f]{64}$`) |
| `export.weights_uri` | string | **required** |  |
| `export.weights_sha256` | string | **required** | (regex `^[0-9a-f]{64}$`) |
| `export.weights_bytes` | integer | **required** | (>= 1, <= 5242880) |
| `export.deterministic_probe_sha256` | string | **required** | (regex `^[0-9a-f]{64}$`) |
| `phase6_validation` | object | null | **required** | Phase 6 (MCORE-268) independent validation scorecard record; required (passed: true at fresh hashes) before promotion to production. |
| `phase6_validation.passed` | boolean | **required** |  |
| `phase6_validation.scorecard_uri` | string | **required** |  |
| `phase6_validation.scorecard_sha256` | string | **required** | (regex `^[0-9a-f]{64}$`) |
| `phase6_validation.validated_at` | string | **required** | (regex `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z\|[+-][0-9]{2}:[0-9]{2})$`) |
| `phase6_validation.geometry` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `phase6_validation.plan_rules` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `plan_rules_compatibility` | object | null | optional | Signed compatibility certificate required whenever plan_rules differs from trained_at_hashes.plan_rules (e.g. a v4-trained speed-only policy validated under stricter v5 planner rules). |
| `plan_rules_compatibility.certificate_uri` | string | **required** |  |
| `plan_rules_compatibility.certificate_sha256` | string | **required** | (regex `^[0-9a-f]{64}$`) |
| `plan_rules_compatibility.from_plan_rules` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `plan_rules_compatibility.to_plan_rules` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `plan_rules_compatibility.geometry` | string | **required** | (regex `^[0-9a-f]{16}$`) |
| `plan_rules_compatibility.strict_subset` | boolean | **required** |  |
| `plan_rules_compatibility.certified_at` | string | **required** | (regex `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z\|[+-][0-9]{2}:[0-9]{2})$`) |
| `not_recorded` | object | **required** | Map of field name -> 'not_recorded: <reason>' for fields unavailable on legacy_pre_schema_v1 cards. Must be empty on schema_version 1 cards. |

Continue to [Models and publishing](models-and-publishing.md).
