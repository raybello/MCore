# FW-MOT · Build plan

Code unit: no fab routes, no orders. Output = firmware (`.uf2` per board from CI) with host unit tests. Sequence from
`02-design/fork-plan.md` §6 (T1–T13); split into pull requests so the import is reviewable on its own.

Source layout deviation from fork-plan §2 (instruction for this stage, 2026-12-14): upstream is kept **unmodified** in
`src/vendor/MotionControllerRP/`; the PlatformIO project is `src/firmware/`; edits to upstream files are patches in
`src/firmware/patches/` applied at build time; MCore code is in `src/firmware/mcore/`. Same intent (R08: reviewable
upstream diff), stricter: `upstream_manifest.py --check` in CI proves the vendored tree is byte-identical.

| Step | Task (fork-plan §6) | Route / tool | Who | Est. h | PR | Depends on |
|---|---|---|---|---|---|---|
| 1 | T1 import verbatim at `552f773`, `UPSTREAM.md` (sha256 manifest), licence, re-sync script | git, Python | agent | 2 | 1 | 03-review gate |
| 2 | T2 PlatformIO envs `pico`/`mcb_a`/`mcb_b`/`native`, pinned platform SHA, `firmware-ci.yml` | PlatformIO 6.2.0, GitHub Actions | agent | 3 | 1 | 1 |
| 3 | T3 upstream hook patches (Robot members protected; `main.cpp` builds the MCore robot) | patches/ | agent | 2 | 2 | 2 |
| 4 | T4 Cartesian model, board-B G-code words (`A` deg, `R` deg/s), soft limits ±25.5 mm / θ ±183° | mcore/math + glue | agent | 4 | 2 | 3 |
| 5 | T5 linear encoder: CRC, WEAKFIELD, int32 unwrap, hold-last-good, 3-strike fault | mcore/math | agent | 4 | 2 | 3 |
| 6 | T6 coarse dual loop (open-loop field + encoder integral loop), coarse joint, `M128`, `M127` | mcore/math + glue | agent | 6 | 2 | 5 |
| 7 | T7 homing by hard stop + commissioned phase, `M123` | glue | agent | 3 | 2 | 6 |
| 8 | T8 LUT upload/commit `M120`/`M122`, calib files with header + CRC32 | mcore/math + LittleFS | agent | 4 | 2 | 5 |
| 9 | T9 telemetry `M110`/`M111` (`#T` lines) | glue | agent | 3 | 2 | 3 |
| 10 | T10 safety: enable input GPIO26 IRQ + poll, STBY low, `!F`, `M121`; Rev A opto adapter handling | glue | agent | 4 | 2 | 3 |
| 11 | T11 workspace transform (z ↦ (1,1,1)/√3 + yaw) `M125`, joint guard 5°–78° | mcore/math | agent | 3 | 2 | 3 |
| 12 | T12 force loop: board-A MC ISR 4 kHz, TMAG5273 non-blocking I²C on J5 (SDA = GPIO16, MCORE-99), `M100`/`M101` | mcore/math + glue | agent | 6 | 2 | 3 |
| 13 | T13 θ attach/detach `M124` | glue | agent | 2 | 2 | 6 |
| 14 | Flash both boards, run the bench checks listed in `build-log.md` (hardware-in-the-loop) | USB, scope | human (owner) | 4 | — | Rev A boards (ELC-MCB), adapter (MCORE-101) |

Gate 04-build (agent): code compiles for `mcb_a` and `mcb_b`, host unit tests pass in CI (README of this stage).
Hardware-in-the-loop checks belong to 05-verification and are listed (not run) in `build-log.md` until the unit
reaches that stage.

## Status (2026-12-14)
Steps 1–2: PR 1 (#36), CI green. Steps 3–12: PR 2, code done and host-tested (`build-log.md` results). Step 13
(θ): attach/detach done; θ homing and calibration wait for PRS-T4N data (build-log O1). Step 14: no hardware yet;
checks H1–H14 are listed in `build-log.md`.
