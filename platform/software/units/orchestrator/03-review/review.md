# SW-ORC · Design review

| Field | Value |
|---|---|
| Plane | [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC) |
| Design commit | the head of branch `MCORE-54-sw-orc-orchestrator` (see the PR) |
| Reviewer | Project Manager under owner delegation (review rounds on PR #75, 2026-12-15); signed 2026-12-15 at c005b6f |
| Date | 2026-12-15 (round 1) |
| Agent pre-review | agent:claude-sw-orc, 2026-12-15 (A1–A10 below); not an approval |

What to review: `02-design/design.md` (§2 industry design language and PackML mapping, §7 interlocks and read-back,
§8 twin and findings F1–F7, §10 the interface for SW-UI, §16 questions Q1–Q11), `01-requirements/requirements.md`
(R13–R36 with sources, conflicts C1–C11), `02-design/orc/` (package, tests), `02-design/calcs/twin_benchmark.out.md`,
`02-design/img/`.

How to check it yourself (no hardware): `cd 02-design/orc && pip install -e ".[dev]" && pytest` (the FW-IO simulator
is compiled from the firmware sources on first use, C++17); `mcore-orc run --recipe e2e-smoke --slots 1 --gantt
gantt.png` runs one simulated wafer; `mcore-orc serve --sim` starts the API on :8000 (`mcore-orc add-user` first).

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) The ARM-RCK slot-5 fork cradle at (440, 580) lies under the wrist on the CTS and WET hand-off paths (finding F1); the default twin refuses both hand-offs, the simulation runs with a named exclusion | H | ARM-RCK Q2b decides the fork cradle position; intake to ARM-RCK / ARM-INT | |
| A2 | (agent pre-review) WET shutter: FW-IO closes it by itself after 20 s, but the WET-BNC hand-off at the ICD-03 corridor speed takes longer, and at the end of the 143 mm exit the wafer is still in the shutter plane (F5, F7) | H | Q11: 100 mm/s through the opening and park before closing (implemented); WET-EXH/FW-IO confirm the auto-close time; intake | |
| A3 | (agent pre-review) Free transits between stations were never designed by a unit; the twin plans them (RRT through park) and stores them | M | Q1; stored legs are reviewable data, re-checked on load | |
| A4 | (agent pre-review) The twin's fork is the ARM-INT allocation; under the raised CTS lid it is 4.6 mm more pessimistic than the ARM-WEE STEP (F3) | M | Q5: ARM-WEE flange-frame export; simulation allowance until then | |
| A5 | (agent pre-review) The FW-IO simulator does not model the paddle vacuum or tool ID voltages; SW-ORC's plant model supplies them in simulation (C11) | L | accepted; the real driver reads `ain/5/kpa`, `dock/state.id_v`, `atc/state.id_v` | |
| A6 | (agent pre-review) PRS units have no GLB export; a 0.58 MB tessellation cache with a source hash stands in (Q7) | L | PRS units export per ADR-0018 at their next change | |
| A7 | (agent pre-review) `Cell.real()` (serial ports, vendor SDKs) and the SF-11 door-request wiring are not in this skeleton (Q9) | M | 04-build tasks | |
| A8 | (agent pre-review) The S2 "air low" threshold (400 kPa) has no source (Q8) | L | ICD-07 / FRM-BAS to state the switching point | |
| A9 | (agent pre-review) USB-C network link needs a host-to-host path the N100 PC lacks (Q2) | M | USB-C Ethernet adapter on the cell PC (~$20, PGM-BOM) | |
| A10 | (agent pre-review) ICD-06 §6.7 is superseded by design §10; ICD-03/02/01 values differ from the later unit designs (C1–C6, C9) | M | PGM-REQ catch-up PR (intake) | |

Agent pre-review by agent:claude-sw-orc on 2026-12-15.

## PM decisions, review round 1 (2026-12-15)

| # | Decision | Applied in |
|---|---|---|
| Q1 | Accepted: transits through park, stored as reviewable data, re-checked on load; ARM-INT teaches the end points in 04-build | design §8.5, §16 |
| Q2 | Accepted: USB-C Ethernet adapter on the cell PC (fixed link-local address), program BOM ~$20, no order; TLS with a pinned self-signed cell certificate in 04-build | PGM-BOM intake [MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/) (the master BOM is generated from unit BOMs, so not added here) |
| Q3 | Accepted: no OPC UA endpoint in rev 1, OPC UA names kept | design §2.2 |
| Q4 | Accepted: FW-MOT adds M130/M131 | [MCORE-230](https://plane.raybello.com/voltpak/browse/MCORE-230/) |
| Q5 | Accepted: ARM-WEE exports the fork in the flange frame; `cts-lid-arm-int-neck` stays only until then, logged on every run | design §8.6 F3 |
| Q6 | Accepted: no override of amber or red in any mode; re-teach or change the rule by ADR | design §8.3 |
| Q7–Q10 | Accepted as recommended (400 kPa until ICD-07 states it; `Cell.real()` and SF-11 wiring in 04-build; keep M4) | design §16 |
| F1 | Accepted as a real ARM-RCK defect; a separate ARM-RCK task moves the fork cradle; default config keeps refusing, the named exclusion is for simulation only | [MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/); benchmark adds the F1 contact on exact geometry |
| Q11 / F5 / F7 | **Change required (holds the gate):** FW-IO stays at 20 s; WET staging poses outside the shutter band, 100 mm/s through the opening, close outside the band before the move to park, window timed open command → closed read-back, target ≤ 12 s, never in the band past 15 s (guard + retract), test for a slow hand-off | design §7, §8.6, §11 R11; `actions._wet_handoff`; `tests/test_wet_window.py` |

| # | Finding (round 1) | Severity | Resolution | Commit |
|---|---|---|---|---|
| R1-1 | Pre-entry pose on the WET entry line at Z_s + 25 outside the band (PM item 1) is not reachable: one IK branch, link4 within 20 mm of the PRS-MFR column from ≈ 158 mm out, contact from ≈ 168 mm; the band needs ≈ 174 mm. Every pose 175–200 mm out at headings ±40° and +0…60 mm hits the PRS | H | staging pose = last sample of the planned transit with arm, fork and wafer ≥ 10 mm outside the band, reached with the shutter closed; same rule, off the line | |
| R1-2 | Window target 12 s: measured 12.40–12.42 s (max 12.42 s) in TV-1; the in-band motion at the ICD-03 corridor speeds and the simulator's 60°/s joint-speed assumption (UNVERIFIED) is ≈ 11.3 s + 2 × 0.5 s shutter strokes | M | within the 15 s guard and 7.5 s inside the 20 s auto-close; levers: measured joint speeds (ARM-INT 05), ARM-WEE fork geometry (shorter in-band transit) | |
| R1-3 | Benchmark had no arm, fork or wafer body | M | F1 case added (link6 hull, changer cylinder vs the slot-5 cradle STEP, BRepExtrema vs fcl) | |

## PM sign-off (2026-12-15, head c005b6f)

Checked by the reviewer: the WET window code path (`actions.py` staging split at the band, the 15 s look-ahead guard
that retracts before continuing, window timed from the open command to the closed read-back) and
`tests/test_wet_window.py` (normal pick inside the guard with the shutter closed and the arm out of the band; a forced
9 s slow hand-off ends in ORC_WET_WINDOW with the arm retracted, the shutter closed by command and no auto-close).
CI green at c005b6f (49 tests, 92 % coverage).

* **R1-1 accepted:** the staging pose is the last transit sample with arm, fork and wafer >= 10 mm outside the band,
  reached with the shutter closed; the in-band path is checked on the twin like every other path.
* **R1-2 accepted:** 12.42 s against the 12 s target still leaves 7.6 s to the FW-IO 20 s auto-close, and the 15 s guard
  is the hard limit. The 60 deg/s joint speed is unverified: ARM-INT measures it in 04-build and SW-ORC re-times the
  window with it; if the measured window exceeds 15 s the WET hand-off stays refused until it is fixed.
* **F1** (slot-5 fork cradle under the wrist) is an ARM-RCK defect, fixed in its own PR (MCORE-226); the default
  config keeps refusing the CTS and WET hand-offs until that merges and the exclusion is removed.

**03-review passed** by the Project Manager under owner delegation (`approved_by: raybello`, as PRs #54, #66, #74).
