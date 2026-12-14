# System requirements (baseline)

| | |
|---|---|
| Unit | PGM-REQ · [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) |
| Status | **BASELINE CANDIDATE**, owner signs at gate M0 (2026-12-27) |
| Source | plan.md section 4 (SYS-001 … SYS-024), **v1.1** 2026-12-13 (signed by the owner 2026-12-14), copied verbatim; v1.1 changes: plan.md change log rows 1–4, 7, 16, 21 and section 14 decisions 10–13, 16; SYS-024 changed after M0 change control by v1.2 change log row 7 (decision 34, ADR-0017) |
| Allocation source | plan.md v1.1 sections 6–7 unit requirements (seeded into each unit's `01-requirements/requirements.md`) and ICD-01…08 |
| Calculations | `00-program/requirements/calcs/icd_calcs.py` → `icd_calcs.out` (cited as C1…C8); `00-program/requirements/calcs/plan_v1_1_calcs.py` → `plan_v1_1_calcs.out.txt` (cited as D1…D11); `00-program/requirements/calcs/mass_rollup.py` → `mass_rollup.md` (cell mass roll-up, SYS-024) |

**Change control.** After M0 a SYS requirement changes only here, with an ADR in `00-program/decisions/`,
and the change is then mirrored into plan.md section 4. IDs are never renumbered. SYS-016 changed by owner decision 36
(ADR-0019, plan.md v1.2 change log row 12, 2026-12-14).

**Allocation status legend.**
**Covered** = the listed unit requirements, met together, satisfy the SYS requirement.
**Partial** = something is allocated but a named piece is missing or inconsistent.
**Gap** = nothing allocated; owner decision needed.
Gaps are numbered G-nn and summarised at the end with a recommended fix.

Verification: **T** test, **A** analysis, **I** inspection, **D** demonstration. "3σ" = over ≥ 30 samples.

## 1. Requirements and allocation

| ID | Requirement | Target (MVP) | Stretch | Ver. | Allocated to | Status |
|---|---|---|---|---|---|---|
| SYS-001 | Footprint of complete cell incl. enclosure | ≤ 850 × 1000 mm; height ≤ 1100 mm above bench | — | I | FRM-BAS-R01, FRM-ENC-R01, ICD-01 | Partial (G-01) |
| SYS-002 | Wafer format | 100 mm Si, 500–550 µm, SEMI flat | 6-inch via swap kit (v2) | I | PRS-CHK-R01, R03, R06; ARM-WEE-R01, R02; WIO-CAS-R01; WIO-PAL-R01…R03; CTS-SPN-R02; CTS-HOT-R01; WET-BNC-R03; CUR-HOT-R01; ICD-03 | Covered |
| SYS-003 | Patterning field / placement field | 50 × 50 mm centred / 28 × 50 mm, centre 11 mm off the wafer centre toward the nozzle side (D1) | full wafer (v1.1) | T | PRS-CXY-R01, R10; PRS-FST-R01; PRS-T4N-R06, R07; SW-CAM-R01; ICD-02 §2.6; ICD-08 | Covered (D1; G-02 closed) |
| SYS-004 | Minimum trace / gap, guaranteed (yield ≥ 95 % of structures) | 20 / 20 µm | 10 / 10 µm | T | PRS-T1S-R05, R06; PRC-RCP-R01…R04; CTS-SPN-R05; WET-BNC-R05; PRS-OPT-R03; SW-VIS-R05; SW-CAM-R01; PRC-TVY-R01 | Covered |
| SYS-005 | Scribed gap width control | ±2 µm (3σ) about nominal | ±1 µm | T | PRS-T1S-R02, R06, R07; PRS-FST-R05; FW-MOT-R04; PRC-RCP-R02, R03; SW-VIS-R05 | Partial (G-03) |
| SYS-006 | Layer-to-step registration (pattern → dispense/place/probe) | ≤ ±5 µm (3σ) | ±2 µm | T | SW-VIS-R01, R03; PRS-OPT-R06, R07; PRS-DCK-R02; PRS-FST-R03, R10; PRS-CXY-R04, R05; PRS-CHK-R04, R06; PRS-MFR-R06; PRS-T4N-R06; PRS-T3D-R03; ELC-MCB-R03, R05; FW-MOT-R02, R03; ICD-08 | Partial (G-04) |
| SYS-007 | Placement accuracy, X/Y and θ | ±15 µm, ±0.5° (3σ) | ±8 µm, ±0.2° | T | FDR-UPC-R03; PRS-T4N-R02, R03, R06, R07; SW-VIS-R06; PRS-CXY-R05; PRS-DCK-R02; FDR-TRY-R01, R02; FDR-TAP-R02 | Partial (G-05) |
| SYS-008 | Probe contact on 150 × 150 µm DFT pads | 100 % first-touch contact over 100 touchdowns | 80 µm pads | T | PRS-T2P-R01…R03, R05; PRS-FST-R01; SW-VIS-R03; SW-CAM-R01; ICD-05 | Covered (budget C6) |
| SYS-009 | Electrical test capability | 0.1 Ω–10 MΩ ±1 %; isolation 10 MΩ–1 GΩ ±10 % (owner 2026-12-13); ±10 V, 1 nA–100 mA | ±1 % to 1 GΩ | T | ELC-TMB-R01…R04 (R02 ±10 % at 1 GΩ, R03 switch leakage ≤ 0.5 nA); PRS-T2P-R04 (20-pin probe connector); PRS-DCK-R04; ICD-02 §2.4 | Covered (D4; G-06, G-07 closed) |
| SYS-010 | End-to-end cycle time for TV-1 | ≤ 8 h unattended | ≤ 4 h | D | SW-ORC-R02…R04; ARM-INT-R03; PRS-CXY-R06; WIO-PAL-R04; CTS-HOT-R04; CUR-HOT-R02, R04 | Partial (G-08) |
| SYS-011 | Unattended operation | load cassette → unload + report with zero touches | — | D | SW-ORC-R01…R04; ARM-INT-R04, R07; ARM-ATC-R04; ARM-RCK-R01, R02; WIO-CAS-R03; FDR-TAP-R03; PRS-T3D-R04; WET-EXH-R04; SW-UI-R02 | Covered |
| SYS-012 | Reliability | 10 consecutive TV-1 runs, ≥ 80 % net yield each, no aborts | 20 runs | D | PRC-TVY-R02, R04; PRC-RCP-R06; SW-ORC-R04; ARM-ATC-R06; PRS-DCK-R04; PRS-T1S-R07; PRS-T2P-R06 | Covered |
| SYS-013 | Thermal stability in precision zone | ≤ ±0.5 °C over 1 h; drift ≤ 1 µm / 10 min after 60 min warm-up | ±0.2 °C | T | FRM-ENC-R04; PRS-MFR-R06; PRS-FST-R06; CTS-HOT-R05; DR-06 | Gap (G-09) |
| SYS-014 | Vibration, tip-to-wafer, arm parked, FFU on | ≤ 0.1 µm RMS (camera-measured, 30 fps, 60 s) | 0.05 µm | T | PRS-MFR-R02, R04; ARM-INT-R01, R06; PRS-FST-R05; PRS-OPT-R07; ICD-08 | Partial (G-10) |
| SYS-015 | Cleanliness at precision and coat zones | ISO 14644 class 7 at rest (≤ 352 000 particles ≥ 0.5 µm / m³) | class 6 | T | FRM-ENC-R03; WET-EXH-R01, R05; ARM-WEE-R04; ICD-07 §7.4 | Partial (G-11; G-16 closed) |
| SYS-016 | Safety | door interlocks stop motion and heaters < 100 ms; e-stop Cat 0 on motor power, except the arm: Cat 1 (controlled stop, then power off), front doors locked until the arm is parked; development mode (software-selected, hardware key switch, arm ≤ 250 mm/s, hold-to-run, logged, no WET PERMIT) lets the arm run with a front door open; chemistry only with extraction confirmed (owner decision 36, ADR-0019) | — | T | ELC-PWR-R03…R05 (R03: SF-13 heat/smoke input, Cat 1 arm output, guard-lock release, key-switch WET PERMIT inhibit); FRM-ENC-R02 (front-door guard locking); ARM-INT-R05; ELC-MCB-R04; FW-MOT-R05; FW-IO-R04; ELC-IOB-R02; CTS-HOT-R03; CUR-HOT-R01; WET-BNC-R07, R08; WET-EXH-R02, R06; SAF-HAZ-R01, R03 | Covered (D5) |
| SYS-017 | Chemical containment | secondary containment ≥ 110 % of total liquid stored in the cell | — | I | WET-EXH-R03, R04; SAF-HAZ-R05; FRM-BAS-R05 | Covered |
| SYS-018 | Power | single 100–240 VAC inlet, ≤ 1.5 kW peak (owner 2026-12-13; budget in ELC-PWR-R06, calc D3) | — | T | ELC-PWR-R01 (IEC C20 16 A inlet), R02 (heater rail 500 W, rail sum 1250 W DC), R06 (power budget ≤ 1.5 kW, no simultaneous full-power heat-up of CTS-HOT and CUR-HOT; no compressor on the cell, ADR-0017) | Covered (D3: plausible peak 1156 W, margin 344 W; G-12 closed) |
| SYS-019 | Data | every run logs recipe version, all set-points, metrology images, probe results, to SQLite + PNG | — | I | SW-ORC-R05; SW-VIS-R05; SW-UI-R02; PRC-TVY-R04; ICD-06 | Covered |
| SYS-020 | Fabrication route | every made part manufacturable on AD5M, Carvera Air, SendCutSend or JLCPCB (section 5) | — | I | every hardware unit's `02-design/bom.csv`, enforced by `tools/gate_check.py` rule 4 against `00-program/fab-routes.yaml` | Covered |
| SYS-021 | Modularity | each station mounts on the deck grid with ≤ 4 bolts, 1 power/data connector, 1 utility block; replaceable in ≤ 30 min | — | D | PRS-MFR-R07; ICD-01; ICD-07; ICD-08 §8.1 | Gap (G-13) |
| SYS-022 | MVP bill of materials cost (one cell, excl. labour and program consumables) | ≤ $12 000 | ≤ $9 000 | A | PGM-BOM (`00-program/bom/master-bom.csv`, `00-program/bom/cost-rollup.md`) | Partial (G-14) |
| SYS-023 | Noise | ≤ 60 dBA at 1 m during processing | — | T | — | Gap (G-15) |
| SYS-024 | Mass | complete cell incl. enclosure, empty bottles, ≤ 170 kg (owner decision 34, 2026-12-14, ADR-0017; was 130 kg); compressed air is supplied from outside the cell | — | I | FRM-BAS-R04 (feet rated for ≤ 170 kg, factor ≥ 2; ≥ 150 kg feet), R12 (FRM-BAS ≤ 34 kg); FRM-ENC-R01 (hybrid panels); PRS-MFR-R07 (≤ 30 kg, D7); ICD-01 §1.3 station budgets; ICD-07 (compressor off the cell); ADR-0017 design-to-mass caps; roll-up `calcs/mass_rollup.md` | Covered (G-19 closed: roll-up 144.9–161.7 kg, margin 8.3 kg; 40 kg are budgets of undesigned stations) |

## 2. Gaps and inconsistencies

Each gap names the owner unit that would carry the fix. Gaps closed by plan.md v1.1 are kept for traceability and
marked **CLOSED** with the closing change. These are proposals: changing another unit's
requirements goes through that unit's owner (AGENTS.md §3), and weakening any requirement needs an ADR.

| Gap | SYS | Finding | Evidence | Recommended fix (owner unit) |
|---|---|---|---|---|
| G-01 | 001 | FRM-BAS-R01 fixes the frame at 850 × 1000 mm, and the deck alone is already 1000 × 850 (ICD-01). Nothing limits what sticks out past the frame: panel thickness, door hinges and handles, e-stop, IEC inlet, exhaust duct spigot. | plan.md 7.1, ICD-01 §1.1 | Add FRM-ENC-R07: "no protrusion beyond the 850 × 1000 mm outline except the exhaust duct, which is excluded and declared" (FRM-ENC). |
| G-02 | 003 | The 22 mm nozzle offset that sets the 28 × 50 mm placement field appears only in the narrative text of plan.md 6.1, not in an ID'd requirement. | plan.md 6.1 "Tool geometry" | **CLOSED (v1.1):** PRS-T4N-R07 "nozzle axis 22.0 ± 0.5 mm from the optical axis" added (plan change log row 21); placement field fixed as 28 × 50 mm, centre +11 mm toward the nozzle (row 1, D1). |
| G-03 | 005 | No error budget shows how ±2 µm (3σ) gap control is met. PRS-T1S-R07 allows a 20 % width growth with tip wear, which is 1.6 µm on an 8 µm line and uses up most of the ±2 µm band. | PRS-T1S-R06, R07 | Gap-width error budget calc in PRC-RCP 02-design (force ripple, tip wear, resist thickness ±3 %, etch undercut ≤ 1 µm). Consider tip-swap trigger at 10 % growth. |
| G-04 | 006 | No registration error budget. Coarse stage repeatability alone (≤ 5 µm, PRS-CXY-R04) equals the full ±5 µm, so the requirement relies on vision closing the loop on wafer fiducials (SW-VIS-R03 ≤ 1 µm) after every coarse move. No unit states that rule. | PRS-CXY-R04, SW-VIS-R03 | Add SW-ORC/SW-VIS requirement: "every registration-critical step re-acquires a local fiducial after the last coarse move"; registration budget calc (SW-VIS). |
| G-05 | 007 | The placement chain (up-camera ±3 µm, θ ±0.05°, nozzle offset ≤ 2 µm, stage ≤ 3 µm) has no allocation for part shift during placement release and epoxy cure. | FDR-UPC-R03, PRS-T4N-R06, PRC-RCP-R05 | Add PRC-RCP-R07: "part shift from place to post-cure ≤ 5 µm (3σ) on 0402 and SOIC-8" (PRC-RCP). |
| G-06 | 009 | SYS-009 asks for ±1 % up to 1 GΩ. ELC-TMB-R02 states ±1 % only to 10 MΩ ("isolation to 1 GΩ"). ELC-TMB-R03 allows ≤ 1 nA relay leakage. At 10 V, 1 GΩ draws only 10 nA, so 1 nA leakage is a 10 % error. The 1 nA end of SYS-009 is below that same leakage. | ELC-TMB-R02, R03 | **CLOSED (v1.1):** option (a) taken: SYS-009 isolation 10 MΩ–1 GΩ ±10 %, ELC-TMB-R02 ±10 % at 1 GΩ, ELC-TMB-R03 leakage ≤ 0.5 nA (owner decision 13, change log row 4, D4). ADR recording the relaxation: PGM-RSK (plan section 14 note). |
| G-07 | 009 | 16 probe needles plus 2 guards cannot pass through the 8-pin dock connector (PRS-DCK-R04). PRS-T2P-R04 routes the needles "to the dock connector". | PRS-DCK-R04, PRS-T2P-R04 | **CLOSED (v1.1):** separate 20-pin probe connector at the dock; PRS-DCK-R04, PRS-T2P-R04 (owner decision 10, change log row 5). |
| G-08 | 010 | No per-step cycle-time budget exists, so the 8 h target cannot be checked until M4. | — | Cycle-time budget table in SW-ORC 02-design, checked in simulation (SW-ORC-R07). |
| G-09 | 013 | Only monitoring is allocated (FRM-ENC-R04). No unit controls or isolates the precision zone from the two hotplates (≤ 250 W each), the PSUs or the PC. PRS-FST-R06 assumes "enclosure stable". | FRM-ENC-R04, CTS-HOT-R03 | Add FRM-ENC-R08: thermal partition between the PRS zone and the CTS/CUR hotplates, with a heat-load analysis (FRM-ENC). |
| G-10 | 014 | FFU fan vibration and vacuum pump/compressor vibration are not allocated. Only the arm (ARM-INT-R01) and the feet (PRS-MFR-R02) are. | FRM-ENC-R03, FRM-BAS-R05 | Add FRM-ENC/FRM-BAS requirement: FFU and pumps on isolation mounts; vibration at the granite ≤ TBD µm/s (FRM). |
| G-11 | 015 | FRM-ENC-R03 specifies airflow only. No unit verifies the ISO class 7 particle count, and the FFU cannot hold positive pressure against the wet extraction (see G-16). | FRM-ENC-R03, C7 | Add FRM-ENC particle-count test (ISO 14644-1 sampling at PRS and CTS) to the verification plan (FRM-ENC). |
| G-12 | 018 | The rail nameplates sum to 1230 W DC, which is about 1367 W AC at 90 % efficiency, against ≤ 1.2 kW peak. The two hotplates (2 × 250 W) exceed the 480 W heater rail if they run at the same time. | ELC-PWR-R02, CTS-HOT-R03, CUR-HOT-R01, C8 | **CLOSED (v1.1):** SYS-018 1.5 kW; heater rail 500 W, rail sum 1250 W DC (ELC-PWR-R02); inlet IEC C20 16 A (ELC-PWR-R01); ELC-PWR-R06 power budget forbids simultaneous full-power heat-up of CTS-HOT and CUR-HOT (owner decision 11, change log row 2, D3: plausible peak 1456 W). |
| G-13 | 021 | Only PRS-MFR-R07 carries a deck-interface requirement. No other station unit requires ≤ 4 bolts, 1 connector, 1 utility block and ≤ 30 min swap. | plan.md 6.x | ICD-01 §1.4 and ICD-07 §7.3 now define the interface. Add one "complies with ICD-01 and ICD-07" requirement to every station unit (all station units). |
| G-14 | 022 | Definition settled in v1.1: one cell excluding labour and program consumables (change log row 16). The projection on that basis is $9,787–12,787, so the upper bound exceeds the $12 000 target by $787 and the $9 000 stretch is not reachable with current choices. | `00-program/bom/cost-rollup.md`, plan.md §9 | PGM-BOM tracks it weekly and applies the levers in `cost-rollup.md` §4. |
| G-15 | 023 | No unit carries the noise requirement. The likely sources are the vacuum pump, compressor, FFU and extraction fan. | — | Add a noise allocation to FRM-BAS (pump/compressor enclosure) and FRM-ENC (FFU), with a sound-level test at M3. |
| G-16 | 015, 016 | Air balance: the wet extraction pulls ≥ 120 m³/h, but the FFU supplies 32–97 m³/h (0.1–0.3 m/s over 300 × 300 mm). The cell cannot then stay +2–5 Pa above the room (FRM-ENC-R03). | WET-EXH-R02, FRM-ENC-R03, C7 | **CLOSED (v1.1):** wet make-up air from the room via its own grille, WET-EXH-R05 (new); FRM-ENC-R03 excludes the wet sub-enclosure from the FFU balance (owner decision 16, change log row 11). |
| G-17 | 016 | Preliminary counts give 19 solenoid valves and 9 pressure/vacuum sensors, against 16 valve outputs and 6 sensor inputs on ELC-IOB-R04. | ICD-07 §7.5, C7 | ELC-IOB: 24 valve outputs and 12 analog inputs, or an expansion board on the I²C/SPI header (ELC-IOB-R06). |
| G-18 | 024 | No unit carries a cell mass roll-up. FRM-BAS-R12 (≤ 34 kg) and PRS-MFR-R07 (≤ 30 kg) are the only mass allocations. FRM-BAS's own `01-requirements/requirements.md` and `02-design/design.md` still state the v1.0 90 kg cap; its placeholder allocations give a cell of about 121 kg (MCORE-75), inside 130 kg with 9 kg margin. **CLOSED 2026-12-14 (MCORE-46):** cell roll-up `calcs/mass_rollup.py` → `calcs/mass_rollup.md` (DESIGN lines read from 02-design files, ESTIMATE lines from ICD budgets and allowances A-1…A-9); FRM-BAS-R04 now traces to SYS-024 = 130 kg and its calcs carry the 130 kg load case (C4b, C9). The roll-up result opens G-19. | FRM-BAS-R04, R12; PRS-MFR-R07; D7; FRM-BAS `02-design/design.md` R04 | Per-station mass allocation in ICD-01 and a mass column in the master BOM (PGM-REQ, PGM-BOM); FRM-BAS updates R04 to 130 kg (FRM-BAS, MCORE-46): done. |
| G-19 | 024 | The cell roll-up gives **160.6–199.8 kg** against ≤ 130 kg, over even at the low end. The largest lines are FRM-ENC (32–48 kg, allowance: 4.14 m² of 4–6 mm polycarbonate, 2020 cage, FFU), FRM-BAS 33.1 kg (design), the loaded PRS station 30.3–32.4 kg (mostly design), utilities 6–13 kg and the six ICD-01 station budgets (40 kg). ICD-01 §1.3 updated to SYS-024 = 130 kg and PRS-MFR-R07 = 30 kg (2026-12-14). Mass-reduction study `calcs/mass_reduction_study.md`: (a) every option incl. cell-boundary and allocation cuts 124.5–137.0 kg, still over on the high column; (b) keeping every requirement 155.9–175.0 kg; (c) recommended, (b) + hybrid two-wall panels (FRM-ENC-R01) + compressor off the cell (ICD-07) 143.0–158.1 kg → cap 170 kg, feet ≥ 105 kg each. **CLOSED 2026-12-14 (owner decision 34, ADR-0017):** scenario (c) adopted, SYS-024 raised to 170 kg, FRM-ENC-R01 hybrid panels, compressor off the cell (ICD-07), design-to-mass caps; FRM-BAS-R04 feet ≥ 150 kg (C9: 106.2 kg needed), C4b re-run at 170 kg (R10 passes). Roll-up with the decision: 144.9–161.7 kg vs 170 kg, PASS. | `calcs/mass_rollup.md`; `calcs/mass_reduction_study.md`; ADR-0017; ICD-01 §1.3; FRM-ENC-R01; ICD-07 | Done: owner decision 34 and ADR-0017; FRM-ENC-R01, ICD-07, ICD-01 §1.3 and FRM-BAS-R04/C4b/C9 updated. Remaining (open items, not bookkeeping: each changes a design at 03-review): PRS-MFR books the ICD-08 stack without MFR-107 (MFR-1, −1.7 kg), Plane: [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/) (PRS-MFR); FRM-BAS selects and weighs ≤ 25 g brackets (BAS-2, −1.9 kg), Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS); each capped unit confirms its cap in 02-design. |

## 3. Requirements traceability summary

* 24 SYS requirements (plan.md v1.1): 12 Covered, 9 Partial, 3 Gap (SYS-013, SYS-021, SYS-023).
* Open gaps: G-01, G-03, G-04, G-05, G-08, G-09, G-10, G-11, G-13, G-14, G-15, G-17. Closed by v1.1: G-02, G-06, G-07, G-12, G-16. Closed 2026-12-14: G-18 (cell mass roll-up), G-19 (SYS-024 = 170 kg, ADR-0017).
* Every one of the 39 staged units in `00-program/units.yaml` appears in at least one allocation.
* Each gap above is either closed by an owner decision at M0 or carried as a Plane Intake item against its owner unit.

## 4. Owner decisions requested at M0

All six were decided by the owner on 2026-12-13 (plan.md section 14).

| Q | Question | Options | Recommendation | Decision |
|---|---|---|---|---|
| Q-01 | Dock and tool-changer connector size. The nozzle needs ≥ 11 contacts (ICD-02 §2.4, ICD-04 §4.4). | (a) 12-pin on both, change PRS-DCK-R04 / ARM-ATC-R03 by ADR; (b) keep 8 pins, local MCU in the nozzle | (a) | (a), plan §14 #10 |
| Q-02 | How the 16 probe needles reach the TMB (G-07) | (a) separate 20-pin probe connector on the dock; (b) cable on the probe tool plugged by hand | (a) | (a), plan §14 #10 |
| Q-03 | SYS-009 range above 10 MΩ (G-06) | (a) ±1 % to 10 MΩ, pass/fail isolation to 1 GΩ (ADR); (b) keep ±1 % to 1 GΩ and require ≤ 10 pA leakage | (a) | ±10 % at 1 GΩ with ≤ 0.5 nA leakage (variant of (a)), plan §14 #13 |
| Q-04 | Air supply pressure (ICD-07 §7.1) | (a) 5.0 bar(g) supply; (b) 4.0 bar and cap dispense at 3.5 bar | (a) | (a), plan §14 #15 |
| Q-05 | Wet make-up air path (G-16, ICD-07 §7.4) | (a) room air via its own wet-side grille; (b) larger FFU ≥ 0.37 m/s | (a) | (a), plan §14 #16 |
| Q-06 | SYS-022 cost definition (G-14) | (a) excl. labour and program consumables; (b) excl. labour only | (a) | (a), plan change log row 16 |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-13 | Baseline candidate: SYS table copied from plan.md §4; allocation column, status and gap list G-01…G-17 added | agent:claude-pgm-req (MCORE-61) |
| 2026-12-14 | Updated to plan.md v1.1 (signed by the owner 2026-12-14): SYS-003, SYS-009, SYS-018, SYS-022 text; SYS-024 added; ICD-08 and the v1.1 unit requirements (ELC-PWR-R06, ELC-TMB-R02/R03, PRS-T4N-R07, PRS-CHK-R06, PRS-FST-R10, WET-EXH-R05/R06, WET-BNC-R08) added to the allocation; G-02, G-06, G-07, G-12, G-16 closed; G-14 rewritten; G-18 added; Q-01…Q-06 decisions recorded | agent:claude-pgm-req (MCORE-61) |
| 2026-12-14 | G-18 closed: cell mass roll-up added (`calcs/mass_rollup.py`, `mass_rollup.md`); FRM-BAS-R04 traced to SYS-024 = 130 kg; G-19 opened (roll-up 160.6–199.8 kg vs 130 kg); SYS-024 status updated | agent:claude-frm-bas (MCORE-46) |
| 2026-12-14 | G-19: mass-reduction study added (`calcs/mass_reduction_study.py`, `.md`); ICD-01 §1.3 cell and PRS figures updated to v1.1 (130 kg, 30 kg); SYS-024 unchanged (owner decision pending) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-14 | SYS-024 raised 130 → 170 kg (owner decision 34, ADR-0017: scenario (c) of the mass-reduction study); allocation and status updated; G-19 closed (roll-up 144.9–161.7 kg); mirrored into plan.md v1.2 section 4 (change log row 7) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-14 | SYS-016: arm Cat 1 stop, front-door guard locking until the arm is parked, key-switched development mode without WET PERMIT (owner decision 36, ADR-0019); allocation adds ELC-PWR-R03 (SF-13, Cat 1 output, guard lock, key switch) and FRM-ENC-R02 (guard locking); mirrored into plan.md v1.2 section 4 (change log row 12) | agent:claude-saf-haz ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) |
| 2026-12-14 | Decision 34 applied to power and cost: compressor removed from ELC-PWR-R06 and calc D3 (peak 1156 W, margin 344 W to SYS-018 1.5 kW); SYS-018 row updated; utilities BOM line re-priced (PGM-BOM A11, $363–891); G-19 open items MFR-1 and BAS-2 assigned to PRS-MFR and FRM-BAS | agent:claude-pgm-req (MCORE-61) |
