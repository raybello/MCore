# PRS-CXY · Coarse XY stage (2x 50 mm ballscrew + linear magnet encoders) — Requirements

Seeded from plan.md on scaffold (section 6.1.2). This file is now the controlled copy for this unit.
**Version v1.2 (2026-12-14)**: rows R01–R10 match plan.md v1.2 section 6.1.2 word for word. R11–R13 are added by
this unit (derived, not a weakening). Clarifications of the plan.md wording are under "Notes per requirement";
the change log is at the end.

#### 6.1.2 PRS-CXY · Coarse XY stage — MCORE-23
Two **50 mm linear stage actuators** (square linear slide rail + **ballscrew 0601, 1 mm lead**, rated ≥ 4.9 kg,
NEMA 11 / 28 mm stepper; T6×1 lead-screw variants are not accepted — owner decision 2026-12-13), stacked at 90°. Each axis gets a **linear magnet-array encoder**: a strip of Ø3 × 5 mm N52 magnets with
alternating polarity at 3 mm pitch (period 6 mm) read tangentially by an MT6835 — the same
magnetic-gearing principle as the fine stage, laid flat. ~100 000 usable counts per period → ~60 nm
resolution; calibrated against a 50 mm glass stage micrometer with 0.1 mm divisions and a ≤ ±1 µm certificate
(owner decision 2026-12-13). Interfaces to the granite and the fine stage: ICD-08.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-CXY-R01 | Travel | ≥ 50 mm each axis (+ 3 mm over-travel to hard stops) | T |
| PRS-CXY-R02 | On receipt: verify screw lead, backlash, straightness | record lead (expected 1 mm, ballscrew 0601), straightness ≤ 10 µm / 50 mm, pitch/yaw ≤ 50 µrad | T |
| PRS-CXY-R03 | Load | moving load on each carriage ≤ 50 % of rated stage load; stages rated ≥ 4.9 kg, so ≤ 2.45 kg (calc D8) | A |
| PRS-CXY-R04 | Closed-loop repeatability (bidirectional) | ≤ 5 µm (3σ) over 100 moves anywhere in travel | T |
| PRS-CXY-R05 | Accuracy after encoder calibration | ≤ ±3 µm over 50 mm | T |
| PRS-CXY-R06 | Speed / settle | 10 mm/s moves; settle to ±2 µm in ≤ 300 ms | T |
| PRS-CXY-R07 | Encoder strip | milled 6061 holder, magnets bonded with polarity jig; sensor gap set by shim, 1.0 ± 0.1 mm (tune) | I |
| PRS-CXY-R08 | Homing | index by hard stop + encoder; home repeatability ≤ 2 µm | T |
| PRS-CXY-R09 | Cable | sensor and motor cables in a drag chain; no cable force on the fine stage | I |
| PRS-CXY-R10 | Upgrade path | 100 mm stroke stages of the same family fit the same adapter pattern (v1.1) | I |
| PRS-CXY-R11 | Encoder signal | flux density at the MT6835 sensing centre 36–200 mT over the full travel (datasheet minimum 30 mT + 20 % margin); WEAKFIELD status bit never set | A, T |
| PRS-CXY-R12 | Granite interface | base plate located on the granite by 2 dowels + ≤ 4 × M6 into the PRS-MFR inserts, pattern per ICD-08 8.3; re-mount repeatability ≤ 10 µm (matches PRS-MFR-R05) | I, T |
| PRS-CXY-R13 | Fine-stage interface | top plate carries the PRS-FST bottom plate with 2 dowels + screws, pattern per ICD-08 8.4; flatness of the mounting face ≤ 20 µm | I |

## Notes per requirement
* **R01** — "+ 3 mm over-travel" means **3 mm in total (1.5 mm beyond each end of the 50 mm working range,
  53 mm between hard stops)** — owner decision 2026-12-13 (Q1). FW-MOT soft limits are ±25.5 mm (FW-MOT-R12),
  inside the ±26.5 mm hard stops. The encoder strip is sized for ±28.5 mm (57 mm).
* **R02** — receipt inspection also records the as-built dimensions the adapter plates depend on
  (`02-design/cad/stage_params.yaml`, every value marked UNVERIFIED until measured): body length/width/height,
  carriage hole pattern, base hole pattern, carriage height, mechanical stroke between internal stops, mass.
  No adapter plate is milled before this inspection (04-build rule, owner decision 2026-12-13).
* **R03** — stage = PBC BE111S-B0601-50 (owner decision 21), required rating ≥ 4.9 kg horizontal, so each carriage
  carries ≤ 2.45 kg. The rating and whether the BE111S has its own guided carriage are confirmed on the owner's
  PBC call ([MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)); if it has none, the 2 × MGN9 rail
  add-on (design.md 3.1) carries the load and the rule applies to the rail rating.
* **R04/R05** — measured at the wafer plane with the microscope (PRS-OPT), not at the encoder, so Abbe errors
  are included.
* **R07** — "gap" = MT6835 package top surface to magnet faces. Tuned nominal **0.95 mm**, set band 0.85–1.05 mm
  (owner decision 2026-12-13, the "(tune)" of the target): it keeps the field ≥ 37 mT over the whole band (R11).
* **R08** — "index by hard stop + encoder": the hard stop selects the 6 mm encoder period, the encoder gives
  the position inside the period.
* **R11** — added because the MT6835 accuracy and noise figures only hold for ≥ 30 mT (datasheet Rev 1.0, table 4),
  and the field of a Ø3 mm alternating array falls off quickly with distance (calcs/encoder_field.md).
* **R12, R13** — make the two mechanical interfaces of this unit explicit and testable (see Interfaces).

## Dependencies
| Unit / item | What PRS-CXY needs from it | Needed by |
|---|---|---|
| Owner (purchase) | 2 PBC BE111S-B0601-50 (+ 2 spare, ORD-002, after the PBC call), 60 × N52 Ø3 × 5 mm magnets, 2 MT6835 modules (ORD-008), 50 mm glass stage micrometer (ORD-012) | M0 long-lead list (plan.md 9) |
| PRS-MFR (MCORE-22) | granite insert / dowel pattern for the base plate (ICD-08 8.3); bridge clear height vs. stack height (ICD-08 8.2) | done (ICD-08) |
| PRS-FST (MCORE-24) | bottom-plate hole/dowel pattern (ICD-08 8.4) and mass (1.433 kg v1.0, PRS-FST-R11); wafer plane H_w = 240 mm (ICD-08 8.2) | done (ICD-08) |
| PRS-CHK (MCORE-25) | chuck mass ≤ 90 g (PRS-CHK-R02) for the load budget | design review |
| PRS-OPT (MCORE-26) | calibrated pixel scale and camera-to-stage rotation (PRS-OPT-R06) for the glass-scale calibration and R04/R05 tests | verification |
| ELC-MCB (MCORE-49) | Board B: 2 × NEMA 11 drivers ≤ 0.6 A (PBC motor rated 1.00 A, run at 0.6 A), 2 × MT6835 on SPI (ELC-MCB-R03); small encoder board with a defined sensing centre at v1.0 | build / v1.0 |
| FW-MOT (MCORE-52) | cartesian model (FW-MOT-R02), linear-encoder LUT + calibration routine (FW-MOT-R03), homing to hard stop, soft limits ±25.5 mm (FW-MOT-R12) | verification |
| SW-VIS (MCORE-55) | sub-pixel graduation-line finder for the glass-scale calibration | verification |

## Interfaces
| Interface | Counterpart | Reference |
|---|---|---|
| Base plate ↔ granite | PRS-MFR | ICD-08 8.3 |
| Top plate ↔ fine stage bottom plate | PRS-FST | ICD-08 8.4 (seat plane z 70.0, placeholder until the stage is measured) |
| Motor + encoder cables ↔ Board B | ELC-MCB | ELC-MCB-R03; connector pin-out in ICD-06 (device protocols / wiring) |
| G-code / M-code for X, Y, homing, encoder calibration | FW-MOT, SW-ORC | ICD-06 (MCB-A/B G-code set) |
| Station footprint | FRM-BAS | ICD-01 — via PRS-MFR (this unit has no direct deck interface) |
| Cables | — | DR-12 (drag chain ≥ 1 M cycles) |

## Open questions (owner) — all answered in the design review (03-review/review.md, 2026-12-14)
| # | Question | Answer |
|---|---|---|
| Q1 (R01) | Over-travel 3 mm total or per end? | **3 mm total, 53 mm between hard stops** (owner decision 2026-12-13) |
| Q2 (R03) | Stage rating vs the 50 % rule | **PBC BE111S-B0601-50, rated ≥ 4.9 kg** (decision 21); R03 = ≤ 2.45 kg (plan.md v1.2) |
| Q3 (R02/R06) | Ballscrew or T6 lead screw? | **Ballscrew 0601, 1 mm lead** (decision 21) |
| Q4 (R11) | AliExpress MT6835 module or ELC-MCB encoder board? | **ORD-008 modules for M1**, sensing centre measured on receipt; ELC-MCB small board is a v1.0 item (owner decision 2026-12-13) |
| Q5 (R05) | Glass stage micrometer spec | **50 mm, 0.1 mm divisions, ≤ ±1 µm certificate** (decision 20, ORD-012) |

Still open, on the owner action track: BE111S guide/carriage, rating, stroke and moment rating (PBC call,
[MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)).

## Change log
| Version | Date | Change | By |
|---|---|---|---|
| v1.0 | 2026-12-13 | R01–R10 from plan.md v1.0, R11–R13 added, Q1–Q5 raised (PR #8) | agent:claude-prs-cxy |
| v1.2 | 2026-12-14 | R01–R10 brought to plan.md v1.2 6.1.2 (R02 lead 1 mm ballscrew 0601; R03 ≤ 50 % of ≥ 4.9 kg → ≤ 2.45 kg); R12/R13 point to ICD-08 8.3/8.4; notes R01 (53 mm between stops, soft limits ±25.5), R02 (no milling before receipt), R03 (PBC, MGN option), R07 (nominal gap 0.95 mm); Q1–Q5 answered. No target weakened: R03's 2.0 kg became 2.45 kg by plan.md v1.2 (owner decision 21, calc D8), not by this unit | agent:claude-prs-cxy ([MCORE-23](https://plane.raybello.com/voltpak/browse/MCORE-23/)) |
