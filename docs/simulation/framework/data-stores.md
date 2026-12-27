---
title: Data stores
description: Plan, near-sample, band-filter, reprove, and hash-verify content-addressed reference stores.
---

# Data stores

Build and manage content-addressed reference stores in WSL without manually setting `PYTHONPATH` or copying JSONL files across folders.

## Before you start

Run `mcore-rl doctor` and confirm `vendor_meshes` and `wsl_native_twin` both report `[PASS]`. Planning uses `mcore_twin_native` inside WSL at `nice -n 10` with at most 3 workers (`MCORE_ORC_TWIN_THREADS=1`).

!!! note "Strict hash provenance"
    Every JSONL row written by `p4_refs.py` carries `geometry` and `plan_rules`. Any store file, manifest, or row made at a different hash is refused immediately by `mcore-rl` with `StaleHashError`. There is no silent reuse.

## How stores flow through the registry

Follow how `mcore-rl data` plans paths in WSL, stamps both hashes, computes a content hash, and writes `manifest.json` under `isaac-rl/data/<task>/<store-id>/`.

```mermaid
flowchart TD
    Cmd[mcore-rl data plan / near] --> WSL[WSL ~/venvs/mcore-twin]
    WSL --> Plan[Cell.plan_transit · empty store]
    Plan --> Proof[Interval proof 0.05 mm + near-pair cert]
    Proof --> Zones[Annotate slow zones · ref_zones.py]
    Zones --> Stamp[Stamp geometry & plan_rules per row]
    Stamp --> Man[Write data/<task>/<store-id>/manifest.json]
```

![Registries and content-addressed hash provenance across tasks, data stores, and model cards](img/registries-provenance.svg)

## Subcommands

### Plan training or held-out stores (`data plan`)

```powershell
# Full Gen 1-4 training store (1200 random pairs, seed 266)
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli data plan `
  --task arm_transit --store-id train_s266 --split train --n 1200 --seed 266 --workers 2

# Fresh held-out store for Gen 3/4 (random + stored + recipe legs)
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli data plan `
  --task arm_transit --store-id heldout_s9266 --split heldout --n 200 --seed 9266 --for-gen 3 --workers 3
```

### Plan near-station starts (`data near`)

Near-station starts sample poses near every station hand-off anchor while staying clear of the held-out set, then apply shutter-band filtering (`band`) automatically unless `--no-band` is passed:

```powershell
C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli data near `
  --task arm_transit --store-id near_s1266 `
  --heldout data\arm_transit\heldout_s9266\heldout.jsonl `
  --seed 1266 --per-anchor 6 --workers 2
```

### Filter, reprove, summarize, and verify

```powershell
# Apply shutter-band filtering in place
python -m mcore_isaac_rl.cli data band data\arm_transit\train_s266\train.jsonl

# Re-run the native interval proof in place without re-planning (same hashes only)
python -m mcore_isaac_rl.cli data reprove data\arm_transit\train_s266\train.jsonl

# Summarize counts, planning time, and interval proof totals
python -m mcore_isaac_rl.cli data summary data\arm_transit\train_s266\train.jsonl --json summary.json

# List registered stores and verify integrity + hashes
python -m mcore_isaac_rl.cli data list --task arm_transit
python -m mcore_isaac_rl.cli data verify --task arm_transit --store-id train_s266
```

## What the certificates prove

* **Interval proof (`sampling_gap.py`):** Every planned segment between consecutive 4 mm / 1° samples is proven contact-free when the maximum moving-body travel is strictly less than the start-pose clearance; unproven intervals are bisected down to 0.05 mm of arc.
* **Near-pair certificate (`mcore_orc.twin.selfcol.near_pair_certificate`):** Static proof over the guarded joint box (joints >= `joint_margin_deg` from URDF limits) using the pinned full-resolution B601-DM STL meshes in `.rebot_cache`.
* **Slow-zone annotations (`twin-native/bench/ref_zones.py`):** Automatically run by `mcore-rl data plan` (when `mode == "plan"`) and `mcore-rl data near` before manifest registration. Records `zones: [[z0, z1], ...]` in cumulative Chebyshev joint arc `[rad]` wherever `Twin.slow_zone_at` holds (park cradle `ARM-INT-P09` and the flange tool's own rack slot). Both the RL policy and the TOPP-RA control run on the same zoned store so they obey identical `0.12 rad/s` slow-zone caps and `1.0 s` settle rests (`mcore_orc.cell.Cell.move_transit`, MCORE-261).
* **Plan clearance table (`plan_clearance.yaml`):** Captured in `plan_rules_hash()` so any change to clearance margins invalidates older stores automatically.

Continue to [Training](training.md).
