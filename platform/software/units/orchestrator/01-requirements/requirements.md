# SW-ORC · Cell orchestrator — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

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

## Dependencies

## Open questions
