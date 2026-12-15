# FW-IO · Design review

| Field | Value |
|---|---|
| Plane | [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO) |
| Design commit | 8b7409f (branch MCORE-53-io-firmware-design) |
| Reviewers | raybello (owner); design questions Q1–Q9 answered by the Project Manager |
| Date | open |

What to review: `02-design/design.md` (§3 protocol table, §5 hardware-block and safety-function map, §6 state
machines, §7 trace of FW-IO-R01…R22, §12 questions), `02-design/channels.md` (generated from the ELC-IOB census),
`02-design/calcs/fw_io_calcs.out.md` (A–K, 0 failed checks), `02-design/calcs/target_build_check.md`,
`02-design/fw/` (core, target skeleton, simulator, C++ tests), `02-design/sim/` (generator, client, pytest suite).

How to check it yourself (no hardware): `cd 02-design/sim && pip install -e ".[dev]" && pytest` (45 tests; one of
them builds and runs the 44 C++ tests); `python -m mcore_iob_sim.client` opens the simulator on the console.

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
