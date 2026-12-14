# SW-ORC · Cell orchestrator — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows SW-ORC-R08, SW-ORC-R09, SW-ORC-R10, SW-ORC-R11, SW-ORC-R12 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

#### 7.4.1 SW-ORC · Orchestrator — MCORE-54
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-ORC-R01 | Drivers | async drivers + simulators for MCB-A, MCB-B, IOB, TMB, arm, cameras | T |
| SW-ORC-R02 | Recipes | versioned YAML recipes (step, station, parameters, preconditions, postconditions) | T |
| SW-ORC-R03 | State | wafer/tool/station state machine; refuses any step whose interlocks are not satisfied | T |
| SW-ORC-R04 | Recovery | pause/resume, abort to safe state, resume a run from the last completed step | T |
| SW-ORC-R05 | Logging | SYS-019 complete run record | T |
| SW-ORC-R06 | API | REST + WebSocket used by SW-UI and scripts | T |
| SW-ORC-R07 | Tests | ≥ 80 % line coverage, full TV-1 run in simulation in CI | T |
| SW-ORC-R08 | Docking | ICD-02 §2.9 rules at the PRS dock: latched descent ≤ 2 mm/s over the last 2 mm, unlatch only on SEATED, abort on NOT SEATED after 1 s, tool rails on only on SEATED, WP check after every docking, PRS wafer hand-off only on EMPTY with no tool ID | T |
| SW-ORC-R09 | Scribe tiles | after each coarse-stage tile move (`B G1 …` / `B M53`) read back the coarse encoder and add (target − actual) to every board-A XY of that tile, so the seam offset meets SW-CAM-R07 (≤ 1.0 µm 3σ: 0.82 µm with it, 1.02 µm without; SW-CAM calcs C) | T |
| SW-ORC-R10 | One hotplate | sequence the one CUR-HOT plate so that the soft bake of wafer N+1 runs before the cure of wafer N (cure → soft bake 11.4 min, soft bake → cure 2.9 min, CUR-HOT calcs T6); keep the arm out of the CUR zone while the air supply S2 is low (the open lid can fall closed); hotplate setpoints = recipe temperature + the PRC-RCP-R07 offset | T |
| SW-ORC-R11 | WET hand-off | FFU to high → open the WET shutter → wait for `shutter_open` → hand-off → shutter closed → FFU back, all ≤ 20 s; no dispense with the shutter open; daily fan-off proof test (10 s) of the airflow switch at start-up (WET-EXH design §10) | T |
| SW-ORC-R12 | Coat flow | re-prealign the wafer at WIO-PAL after the CUR-HOT soft bake (spin chucks return it within ±15° only); no PRS fine step while the coater spins above 1000 rpm (CTS-SPN review Q2, Q5) | T |

## Dependencies

## Open questions
