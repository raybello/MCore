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
| CUR-HOT-R08 | Insulation | housing outer surface ≤ 50 °C with the plate at 200 °C (DR-06; was CTS-HOT-R05; "printed" dropped 2026-12-14, CUR-HOT design review Q7, target unchanged) | T |
| CUR-HOT-R09 | Clean step | resist and epoxy share the plate: after every cure, ≥ 2 min at ≥ 150 °C with the lid raised and purge on before cooling for a soft bake; pins and lid underside wiped with IPA at every cassette change (SOP); no wafer contact except the 3 pins (ADR-0021) | I, D |

## Interfaces (each one references its ICD)
| Interface | ICD | What CUR-HOT provides / needs |
|---|---|---|
| Station ↔ deck | ICD-01 §1.3–1.6 | type P mount (3 pads, L1/L2 pins on grid holes, 3 × M6), one 60 × 25 pass-through; CUR zone, mass ≤ 5 kg, height cap; keep-outs (§1.5) and DR-06 heat rule |
| Wafer hand-off | ICD-03 §3.3, §3.4 | 3 proximity pins inside Ø80, 3 outer edge guides, ≥ 8 mm under the paddle footprint, A = 30, insertion heading, soft-bake place/pick at 115 °C (paddle dwell ≤ 10 s), cure pick ≤ 60 °C |
| Device protocol | ICD-06 §6.3 | `heater/1` (setpoint, temp, state, profile, autotune) + `E_OVERTEMP_HW`; new: lid (open/close/state), fans (on/off), purge (on/off) |
| Utilities | ICD-07 §7.1, §7.3, §7.5 | 24 V heater supply, 12/24 V fans, air for the lid actuator (new valve), N₂/air purge V19 ≤ 1 bar(g), station connector |
| Power and safety signals | ICD-09 §9.1, §9.9 | heater rail → CUR-HOT SSR; heaters off on MAIN and on WET PERMIT loss; SF-08 over-temperature chain |

## Dependencies
* ADR-0009: S1813 soft bake 115 °C / 60 s; H20E cure 150 °C / 10 min (R02).
* ICD-01 §1.3 CUR zone (≤ 5 kg, ≤ 150 mm), ICD-03 §3.3/3.4 seat and hand-off (soft bake: place/pick at 115 °C,
  paddle dwell ≤ 10 s; cure: pick ≤ 60 °C), ICD-06 `heater/1`, ICD-09 heater rail.
* SAF-HAZ-R10 (cutoff ≥ 100 °C below the lowest AIT), SF-08, DR-06, DR-10.
* SW-ORC schedules soft bakes and cures on the one plate and runs the R09 clean step.
* ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)): hand-off allocation (110, 470, 160); ARM-RCK
  ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)): the RCK zone corner next to the plate (ICD-01 open item 01-6);
  ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)): PT100 input, SSR PWM, SF-08 comparator;
  ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)): heater rail; SAF-HAZ
  ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)): T-01…T-04, F-04, P-02, SF-08.

## Open questions (requirements gate, 2026-12-14)
* R09: PRC-RCP ([MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/)) confirms on M2 wafers that a resist
  film baked after a cure shows no extra defects; if it does, the clean step grows (longer purge, or an IPA wipe per
  wafer, which would conflict with M4 zero-touch). **Raised:** carried by PRC-RCP's M2 test (ADR-0021 decision 3);
  CUR-HOT verifies R09 by D in 05. Not a design input.
* Gate moved M4 → M2 (TV-0 needs the soft bake): **resolved**, `unit.yaml` gate set to M2 (units.yaml, ADR-0021).
* R08 says "printed housing"; the design uses a 5052 sheet housing (no printed part within 30 mm of a hot surface),
  which meets the ≤ 50 °C target. **Raised** as design question Q7 (wording only, no target change).
* Placement, height cap, wall gap and the WIO paths past the plate are design questions Q1–Q3 (`02-design/design.md` §11).
