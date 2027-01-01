---
title: CLI reference
description: Command-line subcommands and flags for mcore-rl, generated from the live parser.
---

# CLI reference (`mcore-rl`)

<!-- Generated directly from mcore_isaac_rl.cli.build_parser() via `mcore-rl docs generate`. -->

Run every RL training framework stage from a single command line.

## Before you start

Invoke as `mcore-rl <command>` (console script) or without installing into RBPC preset venvs via:

```powershell
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli <command>
```

## Top-level help

```text
usage: mcore-rl [-h]
                {doctor,data,train,gate,publish,render,export,status,pipeline,study,models,reproduce,validate,commission,docs} ...

MCore RL training framework: doctor, data stores, resumable training, gates, publishing, rendering, SW-ORC export, and
pipelines.

positional arguments:
  {doctor,data,train,gate,publish,render,export,status,pipeline,study,models,reproduce,validate,commission,docs}
    doctor              Check venvs, lock hash, GPU, WSL native twin stamp, runner idle, disk, hashes, and vendor meshes.
    data                Plan, filter, reprove, summarize, or inspect content-addressed stores (calls WSL safely).
    train               Run resumable chunked training for an experiment YAML.
    gate                Run a GPU, native, or paired split gate.
    publish             Publish a run summary into runs/p4/ and optionally register a model card.
    render              Regenerate Phase 4 plots, SVG diagrams, reports, and rollout GIFs.
    export              Export a trained policy into SW-ORC's mcore_orc.timing rl-policy slot.
    status              Show stage status, iteration, ETA, and last metrics for a run or all runs.
    pipeline            Run or inspect the full stage-graph pipeline.
    study               Run a declarative parameter sweep YAML.
    models              Inspect, validate, promote, roll back, or archive registered model cards.
    reproduce           Verify (--verify-only, CI-safe) or rebuild (--execute, manual RBPC only; typical cost 1.1-3.9 GPU-h
                        train, ~0.8 GPU-h + ~2.0 WSL CPU-h split gate, up to ~60 CPU-h if re-planning stores) a registered model
                        card from its manifest and check hashes.
    validate            Phase 6 independent validation (MCORE-268): check or record schema-validated scorecards into
                        model_card.json phase6_validation (never modifies stage or mcore_orc.timing.DEFAULT).
    commission          Sim-to-real commissioning protocol for B601-DM + ARM-WEE (MCORE-269): generate measurement templates,
                        analyze bench measurements (FLANGE_Z6, friction, backlash, latency, 10/25/50/100% wafer speed ramps,
                        vacuum leak-down), and emit calibrated mcore-rl DR overrides.
    docs                Generate live Config Reference, Model Manifest Reference, CLI Reference, and SVG diagrams.

options:
  -h, --help            show this help message and exit
```

## `mcore-rl doctor`

```text
usage: mcore-rl doctor [-h] [--json] [--cpu-only]

options:
  -h, --help  show this help message and exit
  --json      Print structured JSON instead of a human report.
  --cpu-only  Run CPU/checkout checks only (skip GPU and WSL).
```

## `mcore-rl data`

```text
usage: mcore-rl data [-h] {plan,near,band,reprove,summary,list,verify} ...

positional arguments:
  {plan,near,band,reprove,summary,list,verify}
    plan                Plan a training or held-out store in WSL using the verified native twin.
    near                Plan near-station training starts staying clear of a held-out store.
    band                Apply shutter-band filtering in place on store JSONL files.
    reprove             Re-run the native interval proof in place on planned store files.
    summary             Summarize store files (groups, CPU-hours, margins, hashes).
    list                List registered data stores and their twin hashes.
    verify              Verify a registered store's manifest, file SHA-256, and row twin hashes.

options:
  -h, --help            show this help message and exit
```

### `mcore-rl data plan`

```text
usage: mcore-rl data plan [-h] [--task TASK] --store-id STORE_ID [--split {train,heldout}] [--mode {plan,gen0}] [--n N]
                          [--seed SEED] [--workers WORKERS] [--for-gen FOR_GEN] [--no-stored] [--no-recipe] [--band]

options:
  -h, --help            show this help message and exit
  --task TASK           Registered task name (default: arm_transit).
  --store-id STORE_ID   Registry ID under data/<task>/<store-id>/.
  --split {train,heldout}
                        Dataset split.
  --mode {plan,gen0}    Planning mode.
  --n N                 Number of pairs to draw.
  --seed SEED           Planning RNG seed.
  --workers WORKERS     WSL native twin workers (1..3).
  --for-gen FOR_GEN     Filter planned pairs for generation 1..4.
  --no-stored           Held-out only: skip stored transit legs.
  --no-recipe           Held-out only: skip recipe transit legs.
  --band                Run shutter-band filtering after planning.
```

### `mcore-rl data near`

```text
usage: mcore-rl data near [-h] [--task TASK] --store-id STORE_ID --heldout HELDOUT [--seed SEED] [--per-anchor PER_ANCHOR]
                          [--workers WORKERS] [--no-band]

options:
  -h, --help            show this help message and exit
  --task TASK
  --store-id STORE_ID
  --heldout HELDOUT     Held-out JSONL file to keep clear of.
  --seed SEED
  --per-anchor PER_ANCHOR
  --workers WORKERS
  --no-band             Skip shutter-band filter after planning.
```

### `mcore-rl data band`

```text
usage: mcore-rl data band [-h] files [files ...]

positional arguments:
  files

options:
  -h, --help  show this help message and exit
```

### `mcore-rl data reprove`

```text
usage: mcore-rl data reprove [-h] files [files ...]

positional arguments:
  files

options:
  -h, --help  show this help message and exit
```

### `mcore-rl data summary`

```text
usage: mcore-rl data summary [-h] [--json JSON] files [files ...]

positional arguments:
  files

options:
  -h, --help   show this help message and exit
  --json JSON  Optional output JSON path.
```

### `mcore-rl data list`

```text
usage: mcore-rl data list [-h] [--task TASK]

options:
  -h, --help   show this help message and exit
  --task TASK
```

### `mcore-rl data verify`

```text
usage: mcore-rl data verify [-h] [--task TASK] --store-id STORE_ID

options:
  -h, --help           show this help message and exit
  --task TASK
  --store-id STORE_ID
```

## `mcore-rl train`

```text
usage: mcore-rl train [-h] [--run-id RUN_ID] [--set OVERRIDES] experiment

positional arguments:
  experiment       Path to experiment YAML.

options:
  -h, --help       show this help message and exit
  --run-id RUN_ID  Existing or new run ID.
  --set OVERRIDES  Override key=value (repeatable).
```

## `mcore-rl gate`

```text
usage: mcore-rl gate [-h] [--run-id RUN_ID] [--ckpt CKPT] [--model MODEL_ID] [--set OVERRIDES] {gpu,native,split} experiment

positional arguments:
  {gpu,native,split}  Gate mode.
  experiment          Path to experiment YAML.

options:
  -h, --help          show this help message and exit
  --run-id RUN_ID
  --ckpt CKPT         Explicit checkpoint path (else run ckpt/parent).
  --model MODEL_ID    Model registry ID to gate.
  --set OVERRIDES
```

## `mcore-rl publish`

```text
usage: mcore-rl publish [-h] --run-id RUN_ID [--set OVERRIDES] experiment

positional arguments:
  experiment

options:
  -h, --help       show this help message and exit
  --run-id RUN_ID
  --set OVERRIDES
```

## `mcore-rl render`

```text
usage: mcore-rl render [-h] [--cpu] [--gifs]

options:
  -h, --help  show this help message and exit
  --cpu       Run CPU plots, SVG diagrams, and reports.
  --gifs      Run rollout GIF renders.
```

## `mcore-rl export`

```text
usage: mcore-rl export [-h] (--model MODEL_ID | --ckpt CKPT) --out OUT [--slot SLOT] [--verify]

options:
  -h, --help        show this help message and exit
  --model MODEL_ID  Registered model ID (<task>/gen<N>/<version>).
  --ckpt CKPT       Direct checkpoint path.
  --out OUT         Output directory for policy_export.json + weights.npz.
  --slot SLOT       SW-ORC timing slot name (never 'classic').
  --verify          Register in mcore_orc.timing and verify clamp.
```

## `mcore-rl status`

```text
usage: mcore-rl status [-h] [--task TASK] [--experiment EXPERIMENT] [--run-id RUN_ID] [--all] [--json] [run_dir]

positional arguments:
  run_dir               Run directory path.

options:
  -h, --help            show this help message and exit
  --task TASK
  --experiment EXPERIMENT
  --run-id RUN_ID
  --all                 List all framework runs.
  --json
```

## `mcore-rl pipeline`

```text
usage: mcore-rl pipeline [-h] {run} ...

positional arguments:
  {run}
    run       Run an experiment end-to-end, resuming from the last finished stage.

options:
  -h, --help  show this help message and exit
```

### `mcore-rl pipeline run`

```text
usage: mcore-rl pipeline run [-h] [--run-id RUN_ID] [--from FROM_STAGE] [--to TO_STAGE] [--set OVERRIDES] experiment

positional arguments:
  experiment         Path to experiment YAML.

options:
  -h, --help         show this help message and exit
  --run-id RUN_ID    Run ID (re-use to resume an interrupted run).
  --from FROM_STAGE  Start at this stage.
  --to TO_STAGE      Stop after this stage.
  --set OVERRIDES    Override key=value (repeatable).
```

## `mcore-rl study`

```text
usage: mcore-rl study [-h] [--dry-run] sweep

positional arguments:
  sweep       Path to sweep YAML.

options:
  -h, --help  show this help message and exit
  --dry-run   Validate and list variants without running.
```

## `mcore-rl models`

```text
usage: mcore-rl models [-h] [--task TASK] [--json] {list,validate,promote,rollback,archive} ...

positional arguments:
  {list,validate,promote,rollback,archive}
    list                List committed model cards and their lifecycle stages.
    validate            Validate model cards against model_manifest.schema.json, lineage, exports, and registry_state.json.
    promote             Promote (staging -> candidate -> production) or retire a model card. Registry state only: never changes
                        mcore_orc.timing.DEFAULT ('classic') or what SW-ORC runs.
    rollback            Roll back candidate or production to the previous model. Appends an entry to registry_state.json without
                        rewriting history; never changes mcore_orc.timing.DEFAULT ('classic').
    archive             Copy and SHA-256 verify a model checkpoint and optional run logs into MCORE_RL_ARTIFACTS_DIR. Never
                        deletes files and stops with an error if a destination exists with a different SHA-256.

options:
  -h, --help            show this help message and exit
  --task TASK           Filter by task when listing models.
  --json                Print structured JSON.
```

### `mcore-rl models list`

```text
usage: mcore-rl models list [-h] [--task TASK] [--json]

options:
  -h, --help   show this help message and exit
  --task TASK
  --json
```

### `mcore-rl models validate`

```text
usage: mcore-rl models validate [-h] [--task TASK] [--model MODEL_ID] [--verify-weights] [--json]

options:
  -h, --help        show this help message and exit
  --task TASK       Optional task filter.
  --model MODEL_ID  Validate one model ID (<task>/gen<N>/<ver>).
  --verify-weights  Also verify raw .pt checkpoint SHA-256 on disk or in MCORE_RL_ARTIFACTS_DIR.
  --json            Print structured JSON.
```

### `mcore-rl models promote`

```text
usage: mcore-rl models promote [-h] --to {candidate,production,retired} [--reason REASON] [--actor ACTOR] [--verify-weights]
                               model_id

positional arguments:
  model_id              Registered model ID (<task>/gen<N>/<version>).

options:
  -h, --help            show this help message and exit
  --to {candidate,production,retired}
                        Target lifecycle stage (production requires verified Phase 6 scorecard).
  --reason REASON       Audit reason appended to registry_state.json.
  --actor ACTOR         Actor name recorded in registry_state.json.
  --verify-weights      Also verify raw .pt checkpoint SHA-256.
```

### `mcore-rl models rollback`

```text
usage: mcore-rl models rollback [-h] [--task TASK] --stage {candidate,production} [--to TO_MODEL_ID] [--reason REASON]
                                [--actor ACTOR] [--verify-weights]

options:
  -h, --help            show this help message and exit
  --task TASK           Registered task name (default: arm_transit).
  --stage {candidate,production}
                        Lifecycle stage pointer to roll back.
  --to TO_MODEL_ID      Explicit model ID to restore.
  --reason REASON       Audit reason appended to registry_state.json.
  --actor ACTOR         Actor name recorded in registry_state.json.
  --verify-weights      Also verify raw .pt checkpoint SHA-256.
```

### `mcore-rl models archive`

```text
usage: mcore-rl models archive [-h] [--ckpt CKPT] [--run-dir RUN_DIR] [--archive-root ARCHIVE_ROOT] [--no-update-card] model_id

positional arguments:
  model_id              Registered model ID (<task>/gen<N>/<version>).

options:
  -h, --help            show this help message and exit
  --ckpt CKPT           Explicit local checkpoint path to archive.
  --run-dir RUN_DIR     Optional run directory logs/configs to archive.
  --archive-root ARCHIVE_ROOT
                        Override durable archive root.
  --no-update-card      Do not update weights_uri in model_card.json after archiving.
```

## `mcore-rl reproduce`

```text
usage: mcore-rl reproduce [-h] [--verify-only | --execute] [--export-only] [--require-checkpoint] [--run-id RUN_ID] model_id

positional arguments:
  model_id              Registered model ID (<task>/gen<N>/<version>).

options:
  -h, --help            show this help message and exit
  --verify-only         CPU-only CI verification of schema, hashes, lineage, stores, and deterministic export probe (default).
  --execute             Manual RBPC command (refused in CI): re-run pipeline or export from manifest and check hashes.
  --export-only         With --execute on RBPC: rebuild pure-NumPy export from archived .pt checkpoint and verify hashes.
  --require-checkpoint  Fail --verify-only if the raw .pt checkpoint is not present on this host.
  --run-id RUN_ID       Optional run ID when executing full reproduction.
```

## `mcore-rl validate`

```text
usage: mcore-rl validate [-h] {check,record} ...

positional arguments:
  {check,record}
    check         CPU-only CI validation of a Phase 6 scorecard JSON against phase6_scorecard.schema.json.
    record        Validate a Phase 6 scorecard and record phase6_validation on model_card.json. Leaves model stage unchanged and
                  never modifies mcore_orc.timing.DEFAULT ('classic').

options:
  -h, --help      show this help message and exit
```

### `mcore-rl validate check`

```text
usage: mcore-rl validate check [-h] [--json] scorecard

positional arguments:
  scorecard   Path to Phase 6 scorecard JSON.

options:
  -h, --help  show this help message and exit
  --json      Print structured JSON.
```

### `mcore-rl validate record`

```text
usage: mcore-rl validate record [-h] [--json] model_id scorecard

positional arguments:
  model_id    Registered model ID (<task>/gen<N>/<version>).
  scorecard   Path to Phase 6 scorecard JSON.

options:
  -h, --help  show this help message and exit
  --json      Print structured JSON.
```

## `mcore-rl commission`

```text
usage: mcore-rl commission [-h] {template,analyze} ...

positional arguments:
  {template,analyze}
    template          Write a blank bench measurement JSON template.
    analyze           Validate bench measurements and generate DR override YAML + report.

options:
  -h, --help          show this help message and exit
```

### `mcore-rl commission template`

```text
usage: mcore-rl commission template [-h] --out OUT

options:
  -h, --help  show this help message and exit
  --out OUT   Output JSON template path.
```

### `mcore-rl commission analyze`

```text
usage: mcore-rl commission analyze [-h] [--out-dr OUT_DR] [--out-report OUT_REPORT] [--json] measurements

positional arguments:
  measurements          Input bench measurements JSON or YAML.

options:
  -h, --help            show this help message and exit
  --out-dr OUT_DR       Output calibrated DR override YAML path.
  --out-report OUT_REPORT
                        Output Markdown commissioning report path.
  --json                Print structured JSON result.
```

## `mcore-rl docs`

```text
usage: mcore-rl docs [-h] {generate} ...

positional arguments:
  {generate}
    generate  Regenerate config-reference.md, model-manifest-reference.md, cli-reference.md, and SVG diagrams.

options:
  -h, --help  show this help message and exit
```

### `mcore-rl docs generate`

```text
usage: mcore-rl docs generate [-h] [--out-dir OUT_DIR]

options:
  -h, --help         show this help message and exit
  --out-dir OUT_DIR  Target docs/simulation/framework directory.
```

Continue to [Data stores](data-stores.md).
