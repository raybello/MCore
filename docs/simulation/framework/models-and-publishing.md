---
title: Models and publishing
description: Register schema-validated model cards, promote or roll back safely, archive artifacts, and reproduce runs.
---

# Models and publishing

Publish compact, reproducible run summaries into `isaac-rl/runs/p4/`, commit Draft 2020-12 schema-validated JSON model cards under `isaac-rl/models/`, promote or roll back with an append-only audit log, archive heavy checkpoints safely, and verify reproducibility in CI.

## Before you start

Finish a gated run so `gate/native.json` (or `gate/split_gate.json`) and `gate/gate.json` exist with matching checkout `(geometry, plan_rules)` hashes. Never commit `.pt`, `.onnx`, or raw `.jsonl` binaries to plain git.

!!! note "Single source of truth for results"
    The MkDocs results page (`docs/software/isaac-sim-rl-training.md`), training plots, and rollout GIFs are generated strictly from committed run summaries in `isaac-rl/runs/p4/` — never edited by hand and never retrained in CI.

!!! warning "Registry promotion never changes SW-ORC default timing"
    Promoting a model to `candidate` or `production` is a **registry state only** (`model_card.json` + `registry_state.json`). It never modifies `mcore_orc.timing.DEFAULT` (`"classic"`) or switches what `SW-ORC` runs. Switching the cell to `rl-policy` remains an explicit owner/coordinator decision.

## Model registry, lifecycle, and provenance

Follow how weights stay outside git while small JSON manifests and cards capture full hash provenance in git, validated against [`model_manifest.schema.json`](model-manifest-reference.md) in CI.

```mermaid
flowchart TD
    Run[Completed gated run] --> Pub[mcore-rl publish]
    Pub --> Sum[runs/p4/genN/ · metrics, eval_summary, rollouts, manifest]
    Pub --> Card[models/<task>/genN/<ver>/model_card.json · stage=staging]
    Card --> Val[mcore-rl models validate · schema + lineage + export probe]
    Val --> Cand[models promote --to candidate · fresh hashes + P4 gate]
    Cand --> Prod[models promote --to production · requires Phase 6 scorecard]
    Prod --> Roll[models rollback · appends audit entry, never rewrites history]
```

![Registries and content-addressed hash provenance across tasks, data stores, and model cards](img/registries-provenance.svg)

![Model registry lifecycle, append-only promotion and rollback, and reproducibility flow](img/model-lifecycle.svg)

## Model cards and schema validation

Each model card under `isaac-rl/models/<task>/gen<N>/<version>/model_card.json` is validated in CI against [`mcore_isaac_rl/framework/model_manifest.schema.json`](model-manifest-reference.md) (Draft 2020-12). Every card records:

* Identity & lifecycle: `schema_version`, `model_id` (e.g. `arm_transit/gen4/v1`), `task`, `generation`, `version`, `stage` (`staging` | `candidate` | `production` | `retired`)
* Lineage & hashes: `geometry`, `plan_rules`, `trained_at_hashes`, `parent_model`, `parent_checkpoint_sha256`, `git_commit`, `checkpoint_name`, `checkpoint_sha256`, `weights_uri`
* Reproducibility inputs: `run_id`, `run_manifest_uri`, `experiment_config`, `config_sha256`, `lock_sha256`, `isaac_versions`, `seeds` (`train`, `gate`), `hardware` (`gpu_name`, `driver_version`, `os`, `python`), `usd_manifest_sha256`, `input_stores`
* Verification & export: `gate_results`, `scorecard_uri`, `scorecard_sha256`, `export` (`format`, `slot`, `uri`, `manifest_sha256`, `weights_uri`, `weights_sha256`, `weights_bytes`, `deterministic_probe_sha256`), and `phase6_validation` (required before `production`)

New cards (`schema_version: 1`, `legacy_pre_schema_v1: false`) must record every provenance field with `not_recorded: {}`. Pre-Phase-5 historical cards set `legacy_pre_schema_v1: true` and leave unrecorded fields `null` with an explicit `"not_recorded: ..."` reason in `not_recorded` (never guessed or reconstructed).

Validate every committed model card, export bundle, and `registry_state.json`:

```powershell
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models validate --json
```

## Promotion and append-only rollback

Lifecycle transitions are audited in `isaac-rl/models/<task>/registry_state.json`. Every `promote`, `rollback`, or `retire` appends a monotonically numbered record (`seq: 1, 2, ...`) and never rewrites or deletes prior history.

| Transition | Enforced guardrails |
|---|---|
| `staging -> candidate` | Valid `model_manifest.schema.json`, fresh checkout `(geometry, plan_rules)` hashes, intact parent lineage, Phase 4 `gate_results.passed == true` (non-smoke), verified pure-NumPy export + `deterministic_probe_sha256` |
| `candidate -> production` | All `candidate` checks plus committed SW-ORC export bundle and verified Phase 6 scorecard (`phase6_validation.passed == true`, validated against `phase6_scorecard.schema.json` with matching `scorecard_sha256` and fresh twin hashes; recorded via `mcore-rl validate record`) |
| `rollback` (`candidate` or `production`) | Restores previous active model after re-verifying its manifest, fresh hashes, and export; appends a `rollback` entry without rewriting history |
| `retire` | Marks superseded or stale-geometry models `retired` (kept for parent lineage; active `production` models must be rolled back first) |

```powershell
# Inspect registered models and stages
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models

# Promote staging -> candidate (registry state only; does not alter SW-ORC default timing)
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models promote arm_transit/gen4/v1 `
  --to candidate --actor operator --reason "Passed both split gates at current hashes"

# Roll back candidate or production (appends audit record; never rewrites history)
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models rollback `
  --task arm_transit --stage production --reason "Revert to prior verified policy"
```

## Reproducibility (`mcore-rl reproduce`)

`mcore-rl reproduce <model_id>` supports two modes:

* **`--verify-only` (default, runs in CI):** CPU-only check of manifest schema, checkout twin hashes, `requirements-lock.txt` hash, USD manifest hash, `experiment_config` schema validity, registered store `content_hash`es, parent lineage, scorecard SHA-256, and pure-NumPy export clamp + `deterministic_probe_sha256`.
* **`--execute` (manual RBPC command, refused in CI):** Rebuilds from the manifest on RBPC and checks hashes. Add `--export-only` to rebuild and verify the pure-NumPy `weights.npz` bundle directly from the archived `.pt` checkpoint in seconds.

Expected RBPC compute cost for full `--execute` reproduction (real measurements from `runs/p4/` and `benchmarks/p4_refs_summary_pr2.json`):

| Stage | Expected RBPC cost | Notes |
|---|---|---|
| Store planning (`data plan` + `data near`) | ~60.1 CPU-h (WSL, 2–3 workers) | Skipped when reusing archived/registered stores |
| Gen 2 / Gen 3 / Gen 4 training | 1.09 / 3.93 / 1.39 GPU-h (RTX 5070 Ti) | Resumable in 50-iteration chunks |
| Paired split gate (`2,048` episodes × 2) | ~0.8 GPU-h + ~2.0 WSL CPU-h | Native interval proof (0.05 mm) |
| `--execute --export-only` | < 5 s CPU (`C:\venvs\mcore-isaac`) | Extracts actor MLP from archived `.pt` and verifies probe SHA-256 |

```powershell
# CI-safe verification (no GPU required)
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli reproduce arm_transit/gen4/v1 --verify-only

# Manual RBPC export-only rebuild from archived .pt checkpoint
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli reproduce arm_transit/gen4/v1 --execute --export-only
```

## Durable artifact archive and retention rule

Raw training checkpoints (`.pt`, ~4 MB each), run manifests/metrics, and reference stores (`.jsonl`) must never live only inside a temporary worktree.

* **Durable RBPC archive root:** `C:\Users\raymo\mcore-artifacts\isaac-rl\` (override on any host via `MCORE_RL_ARTIFACTS_DIR`; default `~/mcore-artifacts/isaac-rl`).
* **Non-destructive archive command (`mcore-rl models archive`):** Copies checkpoints and optional run logs into the archive, verifies SHA-256, and merges entries into `archive_manifest.json`. It **never deletes files** and **stops with an error** (`ArchiveConflictError`) if a destination already exists with a different SHA-256.
* **Archive layout:**
  * `models/<task>/gen<N>/<version>/model_<k>.pt` — full training checkpoints (`weights_uri` in `model_card.json`).
  * `runs/<task>/<experiment>/<run-id>/` — `manifest.json`, `metrics.jsonl`, `state.json`, `config.resolved.yaml`, `events.log`.
  * `data/<task>/<store-id>/` — zoned reference `.jsonl` stores plus `manifest.json` and `summary.json` (`archive_path` in each committed store manifest).
  * `archive_manifest.json` — SHA-256 inventory verified after every copy.
* **Committed exported weights (`< 5 MB`):** pure-NumPy SW-ORC inference bundles (`models/<task>/gen<N>/<version>/export/weights.npz` + `policy_export.json`) under 5 MB are committed directly to git (`!models/**/export/weights.npz` in `isaac-rl/.gitignore`), so `SW-ORC` loads `rl-policy` straight from the checkout with zero worktree or PyTorch dependency.
* **Resolution order:** `resolve_model` and `resolve_store` check the local worktree first, then `weights_uri` / `archive_path`, then `MCORE_RL_ARTIFACTS_DIR` (or `~/mcore-artifacts/isaac-rl`), verifying exact SHA-256 and `(geometry, plan_rules)` hashes before returning.
* **Retention rule:** never remove a worktree that produced a gated checkpoint or data store until its `.pt` weights, run manifest/metrics, and `.jsonl` stores are copied to `C:\Users\raymo\mcore-artifacts\isaac-rl\` with SHA-256 verified, and the committed model card and store manifests point to the durable paths. Keep archived artifacts for every registered model version and its parent chain until superseded and explicitly retired by the owner.

```powershell
# Copy and SHA-256 verify a checkpoint and its run logs into MCORE_RL_ARTIFACTS_DIR
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models archive arm_transit/gen4/v1 `
  --run-dir runs\arm_transit\gen4_finetune\gen4_pr2_it849
```

## Publishing and rendering

```powershell
# Publish run summary and register model card
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli publish `
  experiments\arm_transit\gen3_finetune.yaml --run-id g3_run1

# Regenerate CPU plots, SVG framework diagrams, and MkDocs results page
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli render --cpu

# Regenerate rollout GIFs on RBPC GPU
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli render --gifs
```

On pushes to `main`, `.github/workflows/isaac-rl-visuals.yml` runs `tools/visuals_dedupe.py --apply` before committing so unchanged inputs produce zero diff commits.

![Gen 2 wafer-on-fork policy rollout animation rendered from committed rollout trajectories and native verdicts](../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p4_gen2_rollouts.gif)

Continue to [Using a policy in SW-ORC](sw-orc-export.md).
