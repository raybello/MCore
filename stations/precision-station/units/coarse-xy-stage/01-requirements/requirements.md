# PRS-CXY · Coarse XY stage (2x 50 mm ballscrew + linear magnet encoders) — Requirements

Seeded from plan.md on scaffold (section 6.1.2). This file is now the controlled copy for this unit.
Rows R01–R10 are the plan.md targets, kept unchanged. R11–R13 are added by this unit (derived, not a
weakening). Clarifications of the plan.md wording are under "Notes per requirement".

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
| PRS-CXY-R11 | Encoder signal | flux density at the MT6835 sensing centre 36–200 mT over the full travel (datasheet minimum 30 mT + 20 % margin); WEAKFIELD status bit never set | A, T |
| PRS-CXY-R12 | Granite interface | base plate located on the granite by 2 dowels + ≤ 4 × M6 into the PRS-MFR inserts; re-mount repeatability ≤ 10 µm (matches PRS-MFR-R05) | I, T |
| PRS-CXY-R13 | Fine-stage interface | top plate carries the PRS-FST bottom plate with 2 dowels + screws (pattern from PRS-FST-R10); flatness of the mounting face ≤ 20 µm | I |

## Notes per requirement
* **R01** — "+ 3 mm over-travel" is read as **3 mm in total (1.5 mm beyond each end of the 50 mm working
  range, 53 mm between hard stops)**, because a 50 mm-stroke stage cannot give 56 mm. Owner to confirm (Q1).
  The encoder strip is sized for ±28.5 mm (57 mm) so either reading is covered on the sensing side.
* **R02** — receipt inspection also records the as-built dimensions the adapter plates depend on
  (`02-design/cad/stage_params.yaml`, every value marked UNVERIFIED until measured): body length/width/height,
  carriage hole pattern, base hole pattern, carriage height, mechanical stroke between internal stops.
* **R03** — the 50 % rule needs a stage rated ≥ 4 kg horizontal for a 2.0 kg moving load. Generic listings
  rate 2.5–3 kg (see design.md section 2). This is a known risk, raised as Q2; it is **not** weakened here.
* **R04/R05** — measured at the wafer plane with the microscope (PRS-OPT), not at the encoder, so Abbe errors
  are included.
* **R07** — "gap" = MT6835 package top surface to magnet faces. The design analysis (calcs/encoder_field.md)
  shows that 0.9 mm gives a lower raw error than 1.0 mm; 1.0 mm stays the nominal and 0.9 mm is the "tune" value.
* **R08** — "index by hard stop + encoder": the hard stop selects the 6 mm encoder period, the encoder gives
  the position inside the period.
* **R11** — added because the MT6835 accuracy and noise figures only hold for ≥ 30 mT (datasheet Rev 1.0, table 4),
  and the field of a Ø3 mm alternating array falls off quickly with distance (calcs/encoder_field.md).
* **R12, R13** — make the two mechanical interfaces of this unit explicit and testable (see Interfaces).

## Dependencies
| Unit / item | What PRS-CXY needs from it | Needed by |
|---|---|---|
| Owner (purchase) | 2 stages (+ 2 spare) of one listing, 60 × N52 Ø3 × 5 mm magnets, 2 MT6835 boards, 50 mm glass stage micrometer | M0 long-lead list (plan.md 9) |
| PRS-MFR (MCORE-22) | granite insert / dowel pattern for the base plate (PRS-MFR-R05, R08); bridge clear height vs. stack height | design review |
| PRS-FST (MCORE-24) | bottom-plate hole/dowel pattern and mass (PRS-FST-R10, R04); height of the wafer plane above the top plate (Abbe offsets) | design review |
| PRS-CHK (MCORE-25) | chuck mass ≤ 90 g (PRS-CHK-R02) for the load budget | design review |
| PRS-OPT (MCORE-26) | calibrated pixel scale and camera-to-stage rotation (PRS-OPT-R06) for the glass-scale calibration and R04/R05 tests | verification |
| ELC-MCB (MCORE-49) | Board B: 2 × NEMA 11 drivers ≤ 0.6 A, 2 × MT6835 on SPI (ELC-MCB-R03); encoder board with known sensing-centre position | build |
| FW-MOT (MCORE-52) | cartesian model (FW-MOT-R02), linear-encoder LUT + calibration routine (FW-MOT-R03), homing to hard stop | verification |
| SW-VIS (MCORE-55) | sub-pixel graduation-line finder for the glass-scale calibration | verification |

## Interfaces
| Interface | Counterpart | Reference |
|---|---|---|
| Base plate ↔ granite | PRS-MFR | PRS-MFR-R05/R08; **no ICD yet** — proposed new ICD-08 "PRS stack" (granite ↔ XY ↔ fine stage ↔ chuck), see PR |
| Top plate ↔ fine stage bottom plate | PRS-FST | PRS-FST-R10; proposed ICD-08 |
| Motor + encoder cables ↔ Board B | ELC-MCB | ELC-MCB-R03; connector pin-out in ICD-06 (device protocols / wiring) |
| G-code / M-code for X, Y, homing, encoder calibration | FW-MOT, SW-ORC | ICD-06 (MCB-A/B G-code set) |
| Station footprint | FRM-BAS | ICD-01 — via PRS-MFR (this unit has no direct deck interface) |
| Cables | — | DR-12 (drag chain ≥ 1 M cycles) |

## Open questions (owner) — raised on Plane MCORE-23 and in the PR
* **Q1 (R01)** Over-travel = 3 mm total (1.5 mm per end) or 3 mm per end? Recommendation: total.
* **Q2 (R03)** Generic stages are rated 2.5–3 kg; estimated Y moving load ≈ 1.9–2.4 kg = 64–97 % of rating
  (02-design/calcs/cxy_budgets_results.md section 1).
  Options: (a) buy a variant rated ≥ 4 kg; (b) ADR accepting the higher ratio (rating is a life figure, positioning is
  closed-loop); (c) lighten the fine stage (milled v1.0, PRS-FST-R08). Recommendation: (a) if a listing exists,
  else (b) for MVP plus (c) at v1.0.
* **Q3 (R02/R06)** Many "square linear rail" 50 mm stages ship with a **T6 × 1 trapezoidal lead screw**, not a
  ballscrew. Confirm the purchased listing states ballscrew (0601 or 0602). Recommendation: ballscrew, 1 mm lead.
* **Q4 (R11)** Use the AliExpress MT6835 module (sensing-centre position on the board unknown) or a small
  ELC-MCB encoder board with a defined sensing-centre position? Recommendation: ELC-MCB board (Intake for MCORE-49).
* **Q5 (R05)** Glass stage micrometer: 50 mm / 0.1 mm divisions, chrome on glass, with a calibration
  certificate ≤ ±1 µm. Confirm budget line (plan.md 9 lists "stage micrometer").
