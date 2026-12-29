---
title: Models and publishing
description: Register committed model cards, publish compact run summaries, and regenerate CI visuals cleanly.
---

# Models and publishing

Publish compact, reproducible run summaries into `isaac-rl/runs/p4/`, commit small JSON model cards under `isaac-rl/models/`, and keep CI visual regeneration deterministic and noise-free.

## Before you start

Finish a gated run so `gate/native.json` (or `gate/split_gate.json`) and `gate/gate.json` exist with matching checkout `(geometry, plan_rules)` hashes. Never commit `.pt`, `.onnx`, or raw `.jsonl` binaries to plain git.

!!! note "Single source of truth for results"
    The MkDocs results page (`docs/software/isaac-sim-rl-training.md`), training plots, and rollout GIFs are generated strictly from committed run summaries in `isaac-rl/runs/p4/` — never edited by hand and never retrained in CI.

## Model registry and provenance

Follow how weights stay outside git while small JSON manifests and cards capture full hash provenance in git.

```mermaid
flowchart TD
    Run[Completed gated run] --> Pub[mcore-rl publish]
    Pub --> Sum[runs/p4/genN/ · metrics, eval_summary, rollouts, manifest]
    Pub --> Card[models/<task>/genN/<ver>/model_card.json]
    Sum --> CPU[CI cell-render · p4_render_all --cpu]
    Sum --> GPU[CI isaac-rl-visuals · p4_render_all --gifs]
    GPU --> Dedupe[tools/visuals_dedupe.py --apply]
```

![Registries and content-addressed hash provenance across tasks, data stores, and model cards](img/registries-provenance.svg)

## Model cards

Each model card under `isaac-rl/models/<task>/gen<N>/<version>/model_card.json` records:

* `model_id` (e.g. `arm_transit/gen2/v1`, `arm_transit/gen3/v1`, `arm_transit/gen4/v1`), `parent_model`, `generation`, `version`
* `geometry` and `plan_rules` hashes (plus `trained_at_hashes` when re-gated at a newer geometry)
* `checkpoint_name`, `checkpoint_sha256`, `weights_uri` (durable host archive or release asset)
* `export_uri` (when exported: committed pure-NumPy `models/<task>/gen<N>/<version>/export/policy_export.json` + `weights.npz`)
* `gate_results`, `training_gpu_hours`, `iterations`, `git_commit`, `created_at`

## Durable artifact archive and retention rule

Raw training checkpoints (`.pt`, ~4 MB each), run manifests/metrics, and reference stores (`.jsonl`) must never live only inside a temporary worktree.

* **Durable RBPC archive root:** `C:\Users\raymo\mcore-artifacts\isaac-rl\` (override on any host via `MCORE_RL_ARTIFACTS_DIR`; default `~/mcore-artifacts/isaac-rl`).
* **Archive layout:**
  * `models/<task>/gen<N>/<version>/model_<k>.pt` — full training checkpoints (`weights_uri` in `model_card.json`).
  * `runs/<task>/<experiment>/<run-id>/` — `manifest.json`, `metrics.jsonl`, `state.json`, `config.resolved.yaml`, `events.log`.
  * `data/<task>/<store-id>/` — zoned reference `.jsonl` stores plus `manifest.json` and `summary.json` (`archive_path` in each committed store manifest).
  * `archive_manifest.json` — SHA-256 inventory verified after every copy.
* **Committed exported weights (`< 5 MB`):** pure-NumPy SW-ORC inference bundles (`models/<task>/gen<N>/<version>/export/weights.npz` + `policy_export.json`) under 5 MB are committed directly to git (`!models/**/export/weights.npz` in `isaac-rl/.gitignore`), so `SW-ORC` loads `rl-policy` straight from the checkout with zero worktree or PyTorch dependency.
* **Resolution order:** `resolve_model` and `resolve_store` check the local worktree first, then `weights_uri` / `archive_path`, then `MCORE_RL_ARTIFACTS_DIR` (or `~/mcore-artifacts/isaac-rl`), verifying exact SHA-256 and `(geometry, plan_rules)` hashes before returning.
* **Retention rule:** never remove a worktree that produced a gated checkpoint or data store until its `.pt` weights, run manifest/metrics, and `.jsonl` stores are copied to `C:\Users\raymo\mcore-artifacts\isaac-rl\` with SHA-256 verified, and the committed model card and store manifests point to the durable paths. Keep archived artifacts for every registered model version and its parent chain until superseded and explicitly retired by the owner.

Inspect registered models:

```powershell
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli models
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
