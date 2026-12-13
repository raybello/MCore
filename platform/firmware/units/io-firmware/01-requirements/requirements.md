# FW-IO · Station I/O firmware — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.3.2 FW-IO · Station I/O firmware — MCORE-53
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FW-IO-R01 | Protocol | JSON-lines over USB-CDC: get/set/run/stream/fault, schema in ICD-06 | T |
| FW-IO-R02 | Heaters | PID with auto-tune, profile runner, software limit below the hardware cutoff | T |
| FW-IO-R03 | Spin | closed-loop rpm with ramp tables; refuses to spin without vacuum | T |
| FW-IO-R04 | Watchdog | heater and valve outputs off if host silent > 2 s | T |
| FW-IO-R05 | Feeders | RS-485 master, advance/peel/status | T |

## Dependencies

## Open questions
