---
title: Experiment config reference
description: Schema-validated YAML keys and --set overrides for mcore-rl experiments.
---

# Experiment config reference

<!-- Generated from mcore_isaac_rl/framework/experiment.schema.json via `mcore-rl docs generate`. -->

Define every training, gating, and parameter-sweep run in a single YAML file under
`isaac-rl/experiments/<task>/<name>.yaml`, validated against
`mcore_isaac_rl/framework/experiment.schema.json` (JSON Schema Draft 2020-12).

## Before you start

Generation physics, domain randomisation ranges, PPO defaults, and exit bars are read from
`mcore_isaac_rl.p4_spec` at load time and never copy-pasted into YAML. Any key can be overridden
from the command line with `--set key.subkey=value` and is recorded verbatim in `config.resolved.yaml`.

## Schema keys

| Key | Type | Default / Req | Description |
|---|---|---|---|
| `schema_version` | const `1` | **required** | Experiment schema format version (must be 1). |
| `name` | string | **required** | Short experiment identifier used in run directory paths (`runs/<task>/<name>/<run-id>/`). (regex `^[a-z0-9][a-z0-9_-]*$`) |
| `description` | string | `''` | Human-readable summary of what this experiment trains or evaluates. |
| `task` | string | **required** | Registered task name in `mcore_isaac_rl.framework.registries` (e.g. `arm_transit`). |
| `generation` | integer | **required** | Curriculum generation index (0..4); generation physics, DR, and exit bar are read from `p4_spec`. (>= 0, <= 4) |
| `parent_model` | string | null | `None` | Parent model registry ID (`<task>/gen<N>/<version>`) to warm-start or re-gate from, or null for fresh weights. |
| `allow_prior_parent_hash` | boolean | `False` | Explicit opt-in when warm-starting or re-gating a parent model trained at an earlier geometry/rules hash. Never silent: recorded in manifest.json. |
| `data` | object | `{}` | Training and held-out reference store references (by registry ID) and optional automatic planning specs. |
| `data.train_stores` | array | `[]` | List of registered data store IDs for training (e.g. `["train_s266", "near_s1266"]`). |
| `data.heldout_store` | string | null | `'fresh'` | Registered held-out store ID, or `"fresh"` to plan held-out pairs at gate time. |
| `data.train_plan` | object | null | `None` | Optional auto-planning spec executed by the `data` stage when a referenced training store is absent. |
| `data.train_plan.store_id` | string | optional | Registry ID to assign to the planned training store. |
| `data.train_plan.mode` | string (`'gen0'`, `'plan'`, `'near'`) | `'plan'` | `p4_refs.py` planning mode. |
| `data.train_plan.n` | integer | `1200` | Number of random pairs to sample/plan. (>= 1) |
| `data.train_plan.seed` | integer | `266` | Deterministic planning RNG seed. |
| `data.train_plan.workers` | integer | `2` | Parallel WSL native-twin workers (max 3 per RBPC rules). (>= 1, <= 3) |
| `data.train_plan.for_gen` | integer | null | `None` | Optional generation filter for planning. (>= 0, <= 4) |
| `data.train_plan.per_anchor` | integer | `6` | Near-station starts per anchor (when `mode` is `near`). (>= 1) |
| `data.train_plan.apply_band` | boolean | `False` | Run shutter-band filtering (`p4_refs.py band`) after planning. |
| `data.heldout_plan` | object | null | `None` | Parameters for fresh held-out planning in the `data` or `gate` stage. |
| `data.heldout_plan.store_id` | string | null | `None` | Optional registry ID to register the freshly planned held-out store under. |
| `data.heldout_plan.mode` | string (`'gen0'`, `'plan'`) | `'plan'` | `p4_refs.py` mode (`gen0` for Gen 0 straight pairs, `plan` for Gen 1-4). |
| `data.heldout_plan.n` | integer | `200` | Number of random held-out pairs to draw before generation filtering. (>= 1) |
| `data.heldout_plan.seed` | integer | `9266` | Held-out planning seed (must differ from training seed). |
| `data.heldout_plan.workers` | integer | `3` | Parallel WSL native-twin workers (max 3). (>= 1, <= 3) |
| `data.heldout_plan.for_gen` | integer | null | `None` | Generation filter (`None` uses the experiment's `generation`). (>= 0, <= 4) |
| `data.heldout_plan.no_stored` | boolean | `False` | Skip SW-ORC stored transit legs in held-out planning (smoke only). |
| `data.heldout_plan.no_recipe` | boolean | `False` | Skip recipe transit legs in held-out planning (smoke only). |
| `training` | object | `{}` | Resumable chunked PPO + Lagrangian training settings and budget. |
| `training.iterations` | integer | `0` | Total target PPO iterations (`0` skips training, e.g. for reproduction/re-gating experiments). (>= 0) |
| `training.chunk_size` | integer | `50` | Iterations per resumable Isaac Lab process invocation. (>= 1) |
| `training.num_envs` | integer | null | `None` | Parallel Isaac Lab environments (defaults to `p4_spec.PPO['num_envs']` = 2048). (>= 1) |
| `training.seed` | integer | `266` | Base RNG seed for training. |
| `training.max_gpu_hours` | number | `24.0` | Hard GPU-hour budget cap; pipeline stops cleanly between chunks if exceeded. (> 0) |
| `training.snapshot_every_chunk` | boolean | `False` | Run a 16-episode visual snapshot and curve refresh after each training chunk. |
| `training.ppo` | object | `{}` | Optional overrides on top of `p4_spec.PPO`. |
| `training.ppo.num_steps_per_env` | integer | optional | (>= 1) |
| `training.ppo.learning_rate` | number | optional | (> 0) |
| `training.ppo.schedule` | string (`'adaptive'`, `'fixed'`) | optional |  |
| `training.ppo.desired_kl` | number | optional | (> 0) |
| `training.ppo.gamma` | number | optional | (>= 0, <= 1) |
| `training.ppo.lam` | number | optional | (>= 0, <= 1) |
| `training.ppo.clip_param` | number | optional | (> 0) |
| `training.ppo.entropy_coef` | number | optional | (>= 0) |
| `training.ppo.num_learning_epochs` | integer | optional | (>= 1) |
| `training.ppo.num_mini_batches` | integer | optional | (>= 1) |
| `training.ppo.value_loss_coef` | number | optional | (>= 0) |
| `training.ppo.max_grad_norm` | number | optional | (> 0) |
| `training.ppo.init_noise_std` | number | optional | (> 0) |
| `training.ppo.actor_hidden` | array | optional |  |
| `training.ppo.critic_hidden` | array | optional |  |
| `training.ppo.activation` | string (`'elu'`, `'relu'`, `'tanh'`, `'silu'`) | optional |  |
| `training.lagrangian` | object | `{}` | Optional overrides on top of `p4_spec.Lagrangian`. |
| `training.lagrangian.lam` | number | optional | (>= 0) |
| `training.lagrangian.floor` | number | optional | (>= 0) |
| `training.lagrangian.kp` | number | optional | (>= 0) |
| `training.lagrangian.ki` | number | optional | (>= 0) |
| `training.lagrangian.leak` | number | optional | (>= 0, <= 1) |
| `training.lagrangian.lam_max` | number | optional | (> 0) |
| `training.lagrangian.limit` | number | optional | (>= 0) |
| `env` | object | `{}` | Environment, drive-controller, margin-gate, DR, and vacuum overrides (replaces all legacy `p4_eval.py` CLI flags). |
| `env.dr` | object | `{}` | Domain randomisation toggles and overrides. |
| `env.dr.ff_error` | boolean | null | `None` | Enable feedforward model errors (+-15% inertia/mass, +-10% payload). |
| `env.dr.plant_dr` | boolean | null | `None` | Enable joint friction/damping DR. |
| `env.dr.ff_scale_fixed` | number | null | `None` | Fixed feedforward scale (study override). |
| `env.dr.mu_override` | number | null | `None` | Single friction coefficient across all episodes (control study). (> 0) |
| `env.drive` | object | `{}` | Drive model settings (including drive mode (c) and speed floor). |
| `env.drive.corner_dv` | number | null | `None` | Corner joint-velocity jump limit [rad/s]. (> 0) |
| `env.drive.settle` | boolean | null | `None` | Enable settle integral. |
| `env.drive.settle_v` | number | null | `None` | Commanded joint speed below which settle integral stays on [rad/s]. (>= 0) |
| `env.drive.int_mode` | string | null (`'rest'`, `'always'`, `'off'`, `None`) | `None` | Drive integral mode (`always` for drive mode (c)). |
| `env.drive.int_leak` | number | null | `None` | Drive integral leak rate [1/s] (0.5/s in drive mode (c)). (>= 0) |
| `env.drive.gcorr` | boolean | null | `None` | Online per-joint gravity feedforward correction (true in drive mode (c)). |
| `env.drive.speed_floor` | number | null | `None` | Minimum path speed fraction of the joint cap (0.05 = 3 deg/s). (>= 0, <= 1) |
| `env.drive.strict_corners` | boolean | `False` | Enforce strict Gen 3/4 corner speed bounds. |
| `env.drive.dwell_s` | number | `0.0` | Rest dwell at the start before motion [s]. (>= 0) |
| `env.drive.post_hold_s` | number | `0.0` | Hold at the goal after arrival [s]. (>= 0) |
| `env.gate_profile` | object | `{}` | Margin-bound gate profile settings. |
| `env.gate_profile.mode` | string | null (`'provable'`, `'heuristic'`, `'off'`, `None`) | `None` | Margin gate mode. |
| `env.gate_profile.scale_mm` | number | null | `None` | Heuristic gate scale [mm]. (> 0) |
| `env.gate_profile.refine_mm` | number | null | `None` | Evaluator refine margin of the gate profile [mm]. (> 0) |
| `env.gate_profile.self_bound` | string | null (`'global'`, `'pair'`, `None`) | `None` | Self-pair bound mode (`global` 2*S or per-pair `pair`). |
| `env.vacuum` | object | `{}` | Vacuum retention regime overrides. |
| `env.vacuum.mode` | string | null (`'loss'`, `'gravity'`, `None`) | `None` | Evaluation vacuum regime override (`loss` or `gravity`). |
| `env.vacuum.hold_s` | number | null | `None` | Vacuum force decay time after a loss [s]. (>= 0) |
| `gate` | object | `{}` | Evaluation gate settings. Exit thresholds are read directly from `p4_spec.GATES[generation]`. |
| `gate.mode` | string (`'gpu'`, `'native'`, `'split'`) | `'native'` | Gate type: `gpu` (GPU rollout only), `native` (GPU rollout + tracking + full native interval proof), or `split` (paired policy vs TOPP-RA GPU + native subset). |
| `gate.episodes` | integer | null | `None` | Number of evaluation episodes (null uses `p4_spec.EVAL_EPISODES[gen]` for DR gens or held-out pair count for non-DR gens). (>= 1) |
| `gate.seed` | integer | `9266` | Evaluation RNG seed. |
| `gate.workers` | integer | `2` | Parallel WSL native-twin grading workers (max 3). (>= 1, <= 3) |
| `gate.keep_traj_margin_mm` | number | `1.0` | Split gate: GPU clearance threshold [mm] below which an episode is graded natively. (>= 0) |
| `gate.exclude_test_only` | array | `[]` | Explicitly documented test-only context IDs (e.g. `heldout-stored-0012`) excluded from policy-failure counts and reported apart. |
| `gate.allow_smoke_bar` | boolean | `False` | Only for smoke experiments: pass the gate when plumbing succeeds with 0 crashes/NaNs and 0 native misses/unresolved intervals, without requiring full-training success rate. |
| `publish` | object | `{}` | Publishing run summaries to `runs/p4/<run_slot>` and registering model cards in `models/`. |
| `publish.enabled` | boolean | `False` | Run the publish stage. |
| `publish.run_slot` | string | null | `None` | Target subfolder under `isaac-rl/runs/p4/` (e.g. `gen3`). |
| `publish.register_model` | object | null | `None` | Optional model registry registration entry. |
| `publish.register_model.version` | string | optional | Model version tag (e.g. `v1`, `v2`). (regex `^v[0-9]+([a-z0-9._-]*)?$`) |
| `publish.register_model.notes` | string | `''` | Model card notes. |
| `render` | object | `{}` | Visual and report rendering stage. |
| `render.cpu` | boolean | `False` | Run `p4_render_all --cpu` (plots, diagrams, MkDocs results page). |
| `render.gifs` | boolean | `False` | Run `p4_render_all --gifs` (rollout GIFs). |
| `export` | object | `{}` | Exporting the trained policy into SW-ORC's `mcore_orc.timing` selector. |
| `export.enabled` | boolean | `False` | Run the SW-ORC export stage. |
| `export.slot` | string | `'rl-policy'` | Timing slot name (must not be `classic`). |
| `export.verify_whole_path` | boolean | `True` | Verify speed-class clamp and twin whole-path check on exported policy. |
| `stages` | array | null | `None` | Explicit ordered list of pipeline stages (null runs the full default graph, skipping disabled stages). |

## Minimal example (`experiments/arm_transit/smoke.yaml`)

```yaml
schema_version: 1
name: smoke
task: arm_transit
generation: 0
training:
  iterations: 5
  chunk_size: 5
  num_envs: 64
  seed: 266
gate:
  mode: native
  episodes: 16
  allow_smoke_bar: true
```

Continue to [CLI reference](cli-reference.md).
