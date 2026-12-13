# SAF-HAZ · Hazard analysis, SOPs, compliance — Requirements

Seeded from plan.md section 7.6.1 on scaffold. This file is now the controlled copy for this unit.
Rows R01–R05 are the plan.md targets, kept unchanged. Rows R06–R11 are derived requirements added in
S01 (2026-12-13); each one tightens or makes a plan.md target testable, none weakens one.

#### 7.6.1 SAF-HAZ · Hazard analysis, SOPs and compliance path — MCORE-60
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SAF-HAZ-R01 | Hazard analysis | FMEA covering motion, pinch, heat, chemicals (iodide etch, ceric ammonium nitrate, acetone, IPA), electrical, fire; every high risk mitigated by design | A |
| SAF-HAZ-R02 | SDS & SOPs | SDS library; SOPs for chemical loading, waste, spill, first aid; PPE list | I |
| SAF-HAZ-R03 | Interlock verification | test matrix covering every interlock, run at M3 and M5 | T |
| SAF-HAZ-R04 | Compliance path | written plan for selling: research-use kit, UL/CE considerations (machinery, low-voltage, EMC), labelling; decision recorded as ADR | A |
| SAF-HAZ-R05 | Solvent safety | acetone/IPA quantities ≤ 1 L in cell; no ignition sources in the wet sub-enclosure (heaters outside it) | I |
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
| CTS-SPN (MCORE-38), CTS-HOT (MCORE-39), CUR-HOT (MCORE-42) | spin speeds, lid interlock, heater cutoffs, EBR solvent | R10, SF-04, SF-08 |
| ARM-INT (MCORE-32) | arm behaviour on power loss (brakes or not), speeds | SF-01, SF-02, FMEA motion rows |
| PRC-RCP (MCORE-58) | final chemical list and per-wafer volumes | R02, R05 inventory |
| PGM-RSK (MCORE-63) | files the compliance ADR | R04 |
| GTM-DOC (MCORE-64) | publishes SOPs and PPE list in the manuals | R02 |

## Interfaces (ICD references)
| ICD | SAF-HAZ content |
|---|---|
| ICD-01 Station ↔ deck | wet sub-enclosure boundary = the ignition-source-free zone (R05); keep-out for heaters |
| ICD-06 Device protocols | safety state (relay status, which input tripped) must be a readable IOB/orchestrator message (ELC-PWR-R05); fault codes for every safety function |
| ICD-07 Utilities | exhaust Ø 100 mm with airflow switch (WET-EXH-R02); N₂/air pressure pot ≤ 0.5 bar with relief valve; vacuum −70 kPa as the spin interlock signal |

ICD-06 and ICD-07 are still drafts without these items; they are requested from PGM-REQ through Plane Intake (see open questions).

## Open questions
Each one is raised as a Plane Intake item (MCORE project) for the owning unit. None blocks this unit's design; each changes a mitigation, not the hazard list.

1. **Arm on power loss (ARM-INT).** The B601-DM uses Damiao DM-J4310-2EC / DM-J4340P-2EC actuators ([openelab](https://openelab.io/blogs/learn/seeed-rebot-b601-dm-damiao-motors)); no source found that says they have holding brakes. A Cat 0 stop may let the arm fall. Recommendation: front-door guard locking with controlled park before unlock (SF-11), and an ADR allowing Cat 1 for the arm only.
2. **Chemical valve power (ELC-PWR).** ELC-PWR-R03 removes motor and heater power only; dispense valves and pressure-pot supply are on the 12 V rail. They must also be removed by the safety chain (extraction/lid/leak/door). Recommendation: a "wet permit" safety output feeding the wet-valve rail.
3. **Fire detection (ELC-PWR, FRM-ENC).** Unattended 8 h runs (SYS-010/011) with flammable solvents and heaters; no fire detection exists in plan.md. Recommendation: heat/smoke detector input in the safety chain.
4. **EBR solvent (CTS-SPN).** CTS-SPN-R04 names an "EBR solvent" without saying which. If it is acetone, the coat zone holds solvent next to the soft-bake hotplate and counts toward the 1 L limit (R05).
5. **Extraction fan motor (WET-EXH).** An inline fan whose motor sits in the vapour stream is a potential ignition source. Recommendation: EC/brushless fan with motor outside the airstream, or a rating for the zone.
6. **ICD-06/ICD-07 (PGM-REQ).** Add the safety-state message and the airflow-switch / relief-valve items listed above.
7. **Who ships chemicals (GTM-BIZ).** Shipping the etchants and solvents in process kits makes MCore a dangerous-goods shipper (acetone and IPA are Class 3; Transene 1020 Cr etch is UN3093, Class 8/5.1 per its [SDS](https://nanofab.usc.edu/files/2018/07/CHROMIUM-ETCH-2mw0yvf.pdf)). Recommendation: customers buy chemicals locally; MCore publishes the list.
