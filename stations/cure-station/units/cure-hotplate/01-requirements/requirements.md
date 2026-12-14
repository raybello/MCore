# CUR-HOT · Hotplate (soft bake + cure) — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.
Updated 2026-12-14 from plan.md v1.2 rows 15 and 31: CUR-HOT is the cell's one hotplate (owner decision 38,
[ADR-0021](../../../../../00-program/decisions/ADR-0021-one-hotplate-soft-bake-and-cure.md)); the dropped CTS-HOT
requirements CTS-HOT-R01…R05 are carried in R01 and R05–R08, R09 is the clean step between epoxy and resist.
Calcs: `00-program/decisions/calcs/adr0021_one_hotplate.py` (H1–H7).

#### 6.6.1 CUR-HOT · Hotplate (soft bake + cure) — MCORE-42
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| CUR-HOT-R01 | Design | the cell's one hotplate for resist soft bake and epoxy cure (ADR-0021): milled 6061, 150 × 150 × 12 mm, 3 proximity pins (0.1 mm gap) inside Ø 80 mm (DR-04; was CTS-HOT-R01); rated to 200 °C, 215 °C hardware cutoff (≥ 100 °C below the lowest auto-ignition temperature in the cell, SAF-HAZ-R10) | I |
| CUR-HOT-R02 | Profiles | ramp/soak/cool profiles, ±2 °C tracking; default H20E cure 150 °C / 10 min; default S1813 soft bake 115 °C / 60 s (ADR-0009) | T |
| CUR-HOT-R03 | Atmosphere | lidded, optional N₂ purge port; lid raised or purge on during a soft bake (ADR-0021 H7) | I |
| CUR-HOT-R04 | Cool-down | ≤ 60 °C before arm pick (fan-assisted) in ≤ 10 min; cure (150 °C) → soft-bake setpoint (115 °C, settled ±0.5 °C) in ≤ 5 min (ADR-0021 H3) | T |
| CUR-HOT-R05 | Range / stability | ambient + 10 → 200 °C; ±0.5 °C stability; ±1 °C uniformity across Ø 100 mm at 115 °C (was CTS-HOT-R02) | T |
| CUR-HOT-R06 | Heaters | 2 × 24 V cartridge heaters (≤ 250 W total), PT100 feedback, independent hardware cutoff per R01 (was CTS-HOT-R03) | T |
| CUR-HOT-R07 | Heat-up | 25 → 115 °C ≤ 8 min (was CTS-HOT-R04; ADR-0021 H4: 4.7 min without losses) | T |
| CUR-HOT-R08 | Insulation | printed housing ≤ 50 °C outer surface with the plate at 200 °C (DR-06; was CTS-HOT-R05) | T |
| CUR-HOT-R09 | Clean step | resist and epoxy share the plate: after every cure, ≥ 2 min at ≥ 150 °C with the lid raised and purge on before cooling for a soft bake; pins and lid underside wiped with IPA at every cassette change (SOP); no wafer contact except the 3 pins (ADR-0021) | I, D |

## Dependencies
* ADR-0009: S1813 soft bake 115 °C / 60 s; H20E cure 150 °C / 10 min (R02).
* ICD-01 §1.3 CUR zone (≤ 5 kg, ≤ 150 mm), ICD-03 §3.3/3.4 seat and hand-off (soft bake: place/pick at 115 °C,
  paddle dwell ≤ 10 s; cure: pick ≤ 60 °C), ICD-06 `heater/1`, ICD-09 heater rail.
* SAF-HAZ-R10 (cutoff ≥ 100 °C below the lowest AIT), SF-08, DR-06, DR-10.
* SW-ORC schedules soft bakes and cures on the one plate and runs the R09 clean step.

## Open questions
* R09: PRC-RCP confirms on M2 wafers that a resist film baked after a cure shows no extra defects; if it does, the
  clean step grows (longer purge, or an IPA wipe per wafer, which would conflict with M4 zero-touch).
* Gate moved M4 → M2 (TV-0 needs the soft bake): design and build of this unit now sit on the M2 path.
