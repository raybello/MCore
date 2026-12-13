# ELC-PWR · Power and safety chain — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.2.1 ELC-PWR · Power and safety chain — MCORE-48
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-PWR-R01 | Inlet | IEC C14 inlet, fused, switched, EMI filter, PE bonded to frame and deck | I, T |
| ELC-PWR-R02 | Rails | 24 V / 600 W (motion, arm), 24 V / 480 W (heaters), 12 V / 100 W (fans, valves), 5 V / 50 W (logic) | T |
| ELC-PWR-R03 | Safety relay | dual-channel safety relay: e-stop (front) + door switches + extraction OK (for wet) → removes motor and heater power (STO-like), manual reset | T |
| ELC-PWR-R04 | Response | power removed ≤ 100 ms after door open or e-stop | T |
| ELC-PWR-R05 | Status | safety state readable by IOB and orchestrator | T |

## Dependencies

## Open questions
