# FW-MOT · Fork plan (FW-MOT-R07, R08)

How the upstream firmware becomes MCore firmware at the build stage. Nothing here is executed before the
03-review gate passes. **Nothing is ever pushed to the upstream repository** (github.com/0x23/MicroManipulatorStepper);
the fork lives only in this repository.

## 1. Baseline

| Item | Value | Source |
|---|---|---|
| Upstream repository | https://github.com/0x23/MicroManipulatorStepper | plan.md 6.1.3 |
| Commit | `552f773` ("Update README.md"), firmware `v1.0.7` | `git log`, `src/version.h` |
| Imported path | `firmware/MotionControllerRP/` (772 KiB, 61 files: `src/`, `include/`, `platformio.ini`, READMEs) | `du`, `find` on the clone |
| Licence | MIT, "Copyright (c) 2025 Github User '0x23'"; every source header says the text must be kept | upstream `LICENSE` |
| Build check | upstream `pio run -e pico` at `552f773`: see `calcs/upstream_build_check.md` | run in this stage |

## 2. Method: vendored copy (recommended, Q4)

| Option | Pros | Cons |
|---|---|---|
| **A. Vendored copy of `firmware/MotionControllerRP` + `UPSTREAM.md` + scripted re-sync (chosen)** | only the 772 KiB firmware enters the repo; the import commit is byte-identical to upstream, so `git diff <import-commit> -- …/src` is exactly the MCore patch set | re-sync is a scripted 3-way patch, not a git merge |
| B. `git subtree add` of the whole upstream repo | real merge history | pulls 71 MiB (40 MiB `.git`) of CAD, images and KiCad into MCore; subtree of a sub-folder needs `subtree split` upstream first |
| C. git submodule | tiny | the fork's own edits would need a second repo (a GitHub fork), which this task excludes |

Target layout (build stage):

```
platform/firmware/units/motion-firmware/04-build/src/
├── UPSTREAM.md                 repo URL, commit SHA, import date, sha256 of every imported file, re-sync log
├── LICENSE-upstream            verbatim upstream LICENSE (MIT)
├── sync_upstream.sh            re-sync script (section 4)
└── MotionControllerRP/         upstream tree, same layout so upstream patches apply
    ├── platformio.ini          envs pico / mcb_a / mcb_b / native (02-design/ci/platformio.ini)
    ├── src/…                   upstream files (small, listed edits only — section 3)
    ├── src/mcore/              all new MCore code (MIT, MCore header)
    │   └── math/               pure-math modules, also compiled by the native test env
    └── test/                   Unity host tests (FW-MOT-R19)
```

## 3. Commit sequence in the build PR(s)

1. **Import, verbatim.** Copy `firmware/MotionControllerRP` at `552f773` and `LICENSE`; write `UPSTREAM.md` with the
   sha256 list. No other change. CI `pio run -e pico` must pass (proves the import).
2. **Build system.** `platformio.ini` envs; pin `platform-raspberrypi` to a commit SHA (upstream points at a moving
   branch); add `.github/workflows/firmware-ci.yml` from `02-design/ci/` (Q6).
3. **Upstream hooks (the only edits to upstream files)** — each a small, separately reviewable commit:

| Upstream file | Edit | Why |
|---|---|---|
| `src/robot.h`, `src/robot.cpp` | joints held as `IRobotJoint*` (upstream already declares the interface, TODO in `robot_joint_interface.h`); kinematic model chosen by `MCORE_BOARD_A/B`; one call into `mcore::dispatch()` before "unknown machine command"; telemetry/safety service calls in the core-0 loop | R02, R05, R06, R16 |
| `src/robot_joint/robot_joint.h` | `RobotJoint : public IRobotJoint` (virtual `update`, `calibrate`) | R02 (coarse joint is a second implementation) |
| `src/main.cpp` | `mcore::init()` after `robot.init()`; board A motion-controller ISR period 500 → 250 µs when the force loop is built | R04, R05 |
| `src/hw_config.h` | `#include "mcore/board_config.h"` at the end (per-board pins: GPIO26 enable, GPIO27 fault, GPIO28 VM sense; per-axis pole pairs and amplitude caps) | R05, R18 |
| `src/command_parser/command_parser.cpp` | none expected; verified in the R16 test | — |

4. **MCore modules** in `src/mcore/` (one commit per module, each with its host tests): `kinematic_model_cartesian`,
   `linear_encoder_axis`, `coarse_axis_controller` + `coarse_joint`, `force_controller` + `tmag5273`, `safety_monitor`,
   `telemetry`, `calib_store`, `workspace_transform`, `soft_limits`, `mcore_commands` (M100–M128).

Upstream-edit budget: ≤ 150 changed lines in upstream files (checked in review with `git diff --stat <import>..HEAD -- MotionControllerRP/src ':!MotionControllerRP/src/mcore'`).

## 4. Re-sync with a newer upstream

`sync_upstream.sh <new-sha>`: clone upstream to a temporary directory, `git diff <old-sha> <new-sha> -- firmware/MotionControllerRP`
→ rewrite paths → `git apply -3` onto `04-build/src/MotionControllerRP`; conflicts are resolved by hand; update
`UPSTREAM.md` (new SHA, file hashes, log line); CI must pass; the change goes in its own PR `[MCORE-52] FW-MOT · upstream sync <sha>`.
Upstream changes are reviewed for G-code behaviour changes (R01, ICD-06) before merging. No sync after M5 (design freeze)
without an ADR.

## 5. Licence and attribution
* `LICENSE-upstream` kept verbatim; every upstream header kept verbatim (it requires so).
* New files: MIT (ADR-0007: firmware MIT), header names MCore and points to `LICENSE-upstream` for the upstream parts.
* `FIRMWARE_VERSION` becomes `v1.0.7-mcore.<n>` so `M58` shows both lineages (R16).

## 6. Build-stage task breakdown (child items, each ≤ 1 day, created when the unit enters Build)

| # | Task | Reqs | Sprint | Needed for |
|---|---|---|---|---|
| T1 | Import verbatim + UPSTREAM.md + LICENSE | R08 | S02 | everything |
| T2 | platformio envs, pinned platform, CI workflow, native test env | R07, R19 | S02 | everything |
| T3 | IRobotJoint refactor (no behaviour change; board A replay test) | R01 | S02 | M1 |
| T4 | Cartesian model + board-B G-code words + soft limits | R02, R12, R15 | S02 | M1 |
| T5 | LinearEncoderAxis: unwrap, CRC, int32 position + host tests | R03, R09 | S02 | M1 |
| T6 | CoarseAxisController dual loop + coarse joint + M128 | R11, R18 | S02 | M1 |
| T7 | Homing by stop + phase, M123 | R10 | S03 | M1 |
| T8 | LUT upload/commit/persist M120/M122, calib_store with CRC32 | R03, R14 | S03 | M1 |
| T9 | Telemetry M110/M111 + 50 nm step script for M1 | R06, R15 | S03 | M1 |
| T10 | Safety monitor (IRQ + poll), `!F`, M121; Rev A adapter pin | R05 | S03 | M1 bench safety |
| T11 | Workspace transform M125 + joint guard (board A) | R12, R13 | S03 | M1 |
| T12 | Force loop: TMAG5273 async I²C, ForceController, M100/M101 | R04 | S04 | M2 |
| T13 | θ attach/detach M124 | R17 | S06 | M4 |
