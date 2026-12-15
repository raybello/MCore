# FW-IO · Design review

| Field | Value |
|---|---|
| Plane | [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO) |
| Design commit | 8b7409f (branch MCORE-53-io-firmware-design); Q2/Q8 follow-ups at the PR head |
| Reviewer | Project Manager under owner delegation (PR #74 comment 7728212086, 2026-12-15); `GATE.md` signed `raybello` (as PR #66) |
| Date | 2026-12-15 |
| Agent pre-review | agent:claude-fw-io, 2026-12-15 (A1–A8 below); not an approval |

What to review: `02-design/design.md` (§3 protocol table, §5 hardware-block and safety-function map, §6 state
machines, §7 trace of FW-IO-R01…R22, §12 questions), `02-design/channels.md` (generated from the ELC-IOB census),
`02-design/calcs/fw_io_calcs.out.md` (A–K, 0 failed checks), `02-design/calcs/target_build_check.md`,
`02-design/fw/` (core, target skeleton, simulator, C++ tests), `02-design/sim/` (generator, client, pytest suite).

How to check it yourself (no hardware): `cd 02-design/sim && pip install -e ".[dev]" && pytest` (46 tests; one of
them builds and runs the 46 C++ tests); `python -m mcore_iob_sim.client` opens the simulator on the console.

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) "Reads back every block" needs logic-side status bits and two firmware outputs (EC_OK, LATCH_RESET) that the ELC-IOB census does not list as channels (design Q2) | H | proposed in `board_map.h`; ELC-IOB adds them at schematic capture (intake) | |
| A2 | (agent pre-review) GPIO map and chain bit order are the firmware's proposal (Q1) | M | provisional; only `board_map.h` changes when ELC-IOB fixes it | |
| A3 | (agent pre-review) 7 new error codes, the `fault` and `sim` ops, stream limits and deferred replies change ICD-06 (Q3) | M | PGM-REQ PR after this review | |
| A4 | (agent pre-review) Host watchdog keeps the fan relay, FFU loop, LED and ARM OFF request (RQ1, Q8) | M | reasoned in design §5; PM decides | |
| A5 | (agent pre-review) Solvent pulse 3.5 s against a limiter minimum of 3.6 s leaves 0.1 s (calc D) | L | the limiter is the barrier; if it ever acts the firmware reports `E_HWMISMATCH`; lower to 3.0 s if WET-BNC's dispense volume allows | |
| A6 | (agent pre-review) Spin feedforward, PWM frequency, LED DIM range, sensor ranges and the feeder register map are UNVERIFIED (design §10, Q4, Q7) | M | config values; fixed in 04-build from datasheets and bring-up measurements | |
| A7 | (agent pre-review) The target I²C sensor drivers and the MAX31865 setup are stubs in the skeleton; until 04-build every I²C sensor reads "not answering" (fail safe: FFU at 0.5, EC never OK, dock never SEATED) | L | 04-build task (design §9 step 2) | |
| A8 | (agent pre-review) The RP2350B target build is not yet in CI (repo-level workflow, Q6) | L | `ci/fw-io-ci.yml` installed in the build-stage PR; host tests already run in `code-units` | |

Agent pre-review by agent:claude-fw-io on 2026-12-15.

## Review (Project Manager, [PR #74 comment](https://github.com/raybello/MCore/pull/74#issuecomment-7728212086), 2026-12-15)

What the reviewer checked:

* the HB1–HB8 table: each block is commanded, read back and has a fault code, and none is defeated;
* the watchdog timing: 2.000–2.001 s against SF-10 ≤ 2.1 s;
* the channel table generated from `io_census.yaml`;
* the test and coverage counts.

| # | Finding / question | Severity | Resolution | Commit |
|---|---|---|---|---|
| R1 (Q1) | `board_map.h` is the firmware's proposal | M | **Approved:** provisional until ELC-IOB schematic capture | – |
| R2 (Q2) | Read-back bits and the EC_OK and LATCH_RESET outputs are not census channels | H | **Approved:** ELC-IOB 04-build adds them on the spare 165/595 bits ([MCORE-222](https://plane.raybello.com/voltpak/browse/MCORE-222/)). **Note:** until they exist the firmware reports the read-back as unavailable and never assumes OK. **Done:** `HwStatus::valid`, `kReadbackFitted = false`, `hw/readback` and the `*_hw` fields read `"unavailable"`, `E_SENSOR hw/readback` stays listed, comparisons skipped, design §5; tests `readback_unavailable_*` and `test_readback_unavailable` | this PR |
| R3 (Q3) | ICD-06 additions | M | **Approved:** into ICD-06 §6.3 at the next PGM-REQ catch-up ([MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/)) | – |
| R4 (Q4) | Feeder register map | M | **Approved:** ICD-06 §6.6 proposal; FDR-TAP confirms before 04-build | – |
| R5 (Q5) | Stream load vs the USB FS floor | L | **Approved:** 400 lines/s total; measure at bring-up | – |
| R6 (Q6) | Target-build CI workflow | L | **Approved:** in the build-stage PR | – |
| R7 (Q7) | Spin feedforward assumptions | M | **Approved:** config value from CTS-SPN OI-1 and a step test | – |
| R8 (Q8) | What the host watchdog keeps running | M | **Approved.** **Note:** record the reasoning (vapour extraction; an unbraked arm sags when its drives lose power, so it is kept holding while ARM STOP stays in hardware). **Done:** design §5 | this PR |
| R9 (Q9) | Spare heater channels | L | **Approved:** refuse with `E_RANGE` | – |

## Review outcome (2026-12-15)

The Project Manager approved Q1–Q9 as recommended, with the notes on Q2 and Q8 done in this PR. 03-review passes
under the owner delegation, as on PR #66. The owner action
[MCORE-224](https://plane.raybello.com/voltpak/browse/MCORE-224/) is not needed and is closed with a pointer to the
review. The unit advances to build.
