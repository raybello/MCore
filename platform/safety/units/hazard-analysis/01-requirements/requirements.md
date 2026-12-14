# SAF-HAZ · Hazard analysis, SOPs, compliance — Requirements

Seeded from plan.md section 7.6.1 on scaffold. This file is now the controlled copy for this unit.
Rows R01–R05 are the plan.md targets; R04 and R05 carry the current plan wording (v1.1 change log rows 12–13,
brought in at the 03-review, 2026-12-14). Rows R06–R11 are derived requirements added in
S01 (2026-12-13); each one tightens or makes a plan.md target testable, none weakens one.

#### 7.6.1 SAF-HAZ · Hazard analysis, SOPs and compliance path — MCORE-60
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SAF-HAZ-R01 | Hazard analysis | FMEA covering motion, pinch, heat, chemicals (iodide etch, ceric ammonium nitrate, acetone, IPA), electrical, fire; every high risk mitigated by design | A |
| SAF-HAZ-R02 | SDS & SOPs | SDS library; SOPs for chemical loading, waste, spill, first aid; PPE list | I |
| SAF-HAZ-R03 | Interlock verification | test matrix covering every interlock, run at M3 and M5 | T |
| SAF-HAZ-R04 | Compliance path | first sale as a US R&D kit built to IEC/UL 61010-1 (laboratory equipment), no chemicals shipped (owner decision 2026-12-13); EU (Machinery Regulation 2023/1230, LVD, EMC) after a CE file; labelling; decision recorded as ADR | A |
| SAF-HAZ-R05 | Solvent safety | acetone, IPA and the EBR solvent ≤ 1 L in the cell including waste; no ignition sources in the wet sub-enclosure (heaters outside it, spin motor/ESC per WET-BNC-R08); solvent dispense only with extraction proven in hardware (ELC-PWR-R03 WET PERMIT) | I |
| SAF-HAZ-R06 | Risk method | FMEA per IEC 60812 with S/O/D 1–10; "high" = RPN ≥ 100, or S ≥ 9 with O ≥ 3 (severity is not reduced by mitigation); every high row has a design (not PPE/procedure-only) mitigation and a post-mitigation rating below "high" | A |
| SAF-HAZ-R07 | Safety-function specification | every interlock is listed as a safety function with trigger, sensor, logic, action, response time and a required performance level (PLr) per ISO 13849-1; response-time budget ≤ 100 ms for SYS-016 functions | A |
| SAF-HAZ-R08 | Chemical segregation | oxidiser/acid stream (ceric ammonium nitrate + nitric acid) never shares a bottle, drain path or containment compartment with the solvent stream; iodide stream separate from both | I |
| SAF-HAZ-R09 | Solvent vapour | with extraction running, the modelled worst single-bottle solvent spill keeps the exhaust concentration ≤ 25 % of the lower explosive limit (LEL) | A |
| SAF-HAZ-R10 | Hot surfaces vs. ignition | every heater's hardware cutoff temperature is ≥ 100 °C below the lowest auto-ignition temperature of any flammable liquid in the cell | A |
| SAF-HAZ-R11 | Labelling | GHS label on every chemical container and waste bottle; ISO 7010 warning signs at each hazard; rating plate per the chosen compliance path | I |

## Verification notes
* R01, R06, R07, R09, R10: analysis documents and calcs in `02-design/` (reviewed at 03-review, re-issued at M3 and M5).
* R03: the test matrix is designed in `02-design/interlocks.md`; it is executed at M3 and M5 and the results land in `05-verification/results/`.
* R05, R08, R11: inspection of the built cell against `02-design/calcs/inventory.md` and the label list.

## Dependencies
SAF-HAZ produces requirements and checks for these units; it builds no hardware itself.

| Unit | What SAF-HAZ needs from it | Why |
|---|---|---|
| FRM-ENC (MCORE-47) | door switch type, PL rating, door positions; panel material flammability rating | SF-02, SF-03, fire rows of the FMEA |
| ELC-PWR (MCORE-48) | safety-relay model, response time, which rails are removed | SF-01…SF-06 timing (R07), SYS-016 |
| ELC-IOB (MCORE-50) | heater comparator cutoff, leak/level/airflow inputs | SF-06…SF-09 |
| FW-IO (MCORE-53), FW-MOT (MCORE-52) | watchdog, enable-input response (FW-MOT-R05 ≤ 1 ms) | SF-01, SF-10 |
| SW-ORC (MCORE-54), SW-UI (MCORE-57) | interlock preconditions, alarm display, safety-state logging | software layer of each safety function |
| WET-BNC (MCORE-40), WET-EXH (MCORE-41) | chemistries, puddle volumes, bottle sizes, extraction flow, tray volume | R05, R08, R09, SYS-017 |
| CTS-SPN (MCORE-38), CUR-HOT (MCORE-42; the one hotplate since ADR-0021, CTS-HOT MCORE-39 dropped) | spin speeds, lid interlock, heater cutoffs, EBR solvent | R10, SF-04, SF-08 |
| ARM-INT (MCORE-32) | arm behaviour on power loss (brakes or not), speeds | SF-01, SF-02, FMEA motion rows |
| PRC-RCP (MCORE-58) | final chemical list and per-wafer volumes | R02, R05 inventory |
| PGM-RSK (MCORE-63) | files the compliance ADR | R04 |
| GTM-DOC (MCORE-64) | publishes SOPs and PPE list in the manuals | R02 |

## Interfaces (ICD references)
| ICD | SAF-HAZ content |
|---|---|
| ICD-01 Station ↔ deck | wet sub-enclosure boundary = the ignition-source-free zone (R05); keep-out for heaters |
| ICD-06 Device protocols | safety state (relay status, which input tripped) must be a readable IOB/orchestrator message (ELC-PWR-R05); fault codes for every safety function |
| ICD-07 Utilities | exhaust Ø 100 mm with airflow switch (WET-EXH-R02); N₂/air pressure pot ≤ 0.5 bar with relief valve ≤ 0.7 bar(g) and normally-open vent (§7.5, 03-review); lockable air inlet shut-off for lockout/tagout; vacuum −70 kPa as the spin interlock signal |

ICD-07 carries its items since the 03-review; the ICD-06 safety-state message is still requested from PGM-REQ (open question 6).

## Open questions
Each was raised as a Plane Intake item. **All closed at the 03-review (2026-12-14)**; decisions in `03-review/review.md`.

1. **Arm on power loss (ARM-INT, [MCORE-69](https://plane.raybello.com/voltpak/browse/MCORE-69/)).** Seeed and Damiao documents list no holding brake for the B601-DM motors (checked 2026-12-14). **Closed:** owner decision 36, ADR-0019: arm Cat 1 stop, front doors locked until the arm is parked (SF-11), key-switched development mode (SF-14).
2. **Chemical valve power (ELC-PWR, [MCORE-70](https://plane.raybello.com/voltpak/browse/MCORE-70/)).** **Closed:** WET PERMIT is in ELC-PWR-R03 since plan v1.1.
3. **Fire detection (ELC-PWR, FRM-ENC).** **Closed:** SF-13 heat/smoke detector is an ELC-PWR safety input (ELC-PWR-R03, plan v1.2 row 14); no unattended chemistry before M5 (owner decision 37).
4. **EBR solvent (CTS-SPN, [MCORE-72](https://plane.raybello.com/voltpak/browse/MCORE-72/)).** **Closed:** PGMEA-based (CTS-SPN-R04, ICD-07 V10); counted in the 1 L limit; AIT 315 °C already the R10 basis.
5. **Extraction fan motor (WET-EXH).** **Closed:** brushless, motor outside the vapour stream (WET-EXH-R02, plan v1.1).
6. **ICD-06/ICD-07 (PGM-REQ, [MCORE-71](https://plane.raybello.com/voltpak/browse/MCORE-71/)).** ICD-07 §7.5 now carries the pot relief ≤ 0.7 bar(g), the normally-open vent and the lockable air inlet; CUR-HOT-R01 cutoff 215 °C. The ICD-06 safety-state message stays open with PGM-REQ (ICD-09 draft, [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)).
7. **Who ships chemicals (GTM-BIZ, [MCORE-73](https://plane.raybello.com/voltpak/browse/MCORE-73/)).** **Closed:** no chemicals shipped (owner decision 14); compliance path filed as ADR-0020 (proposed, owner to accept: [MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/)).
