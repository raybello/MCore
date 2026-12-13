# PRS-CXY · Coarse XY stage (2x 50 mm ballscrew + linear magnet encoders) — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 6.1.2 PRS-CXY · Coarse XY stage — MCORE-23
Two **50 mm linear stage actuators** (square linear slide rail + ballscrew, NEMA 11 / 28 mm stepper),
stacked at 90°. Each axis gets a **linear magnet-array encoder**: a strip of Ø3 × 5 mm N52 magnets with
alternating polarity at 3 mm pitch (period 6 mm) read tangentially by an MT6835 — the same
magnetic-gearing principle as the fine stage, laid flat. ~100 000 usable counts per period → ~60 nm
resolution; calibrated against a 50 mm glass stage micrometer.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-CXY-R01 | Travel | ≥ 50 mm each axis (+ 3 mm over-travel to hard stops) | T |
| PRS-CXY-R02 | On receipt: verify screw lead, backlash, straightness | record lead (expected 1–4 mm), straightness ≤ 10 µm / 50 mm, pitch/yaw ≤ 50 µrad | T |
| PRS-CXY-R03 | Load | moving load (X stage + fine stage + chuck) ≤ 50 % of rated stage load; ≤ 2.0 kg | A |
| PRS-CXY-R04 | Closed-loop repeatability (bidirectional) | ≤ 5 µm (3σ) over 100 moves anywhere in travel | T |
| PRS-CXY-R05 | Accuracy after encoder calibration | ≤ ±3 µm over 50 mm | T |
| PRS-CXY-R06 | Speed / settle | 10 mm/s moves; settle to ±2 µm in ≤ 300 ms | T |
| PRS-CXY-R07 | Encoder strip | milled 6061 holder, magnets bonded with polarity jig; sensor gap set by shim, 1.0 ± 0.1 mm (tune) | I |
| PRS-CXY-R08 | Homing | index by hard stop + encoder; home repeatability ≤ 2 µm | T |
| PRS-CXY-R09 | Cable | sensor and motor cables in a drag chain; no cable force on the fine stage | I |
| PRS-CXY-R10 | Upgrade path | 100 mm stroke stages of the same family fit the same adapter pattern (v1.1) | I |

## Dependencies

## Open questions
