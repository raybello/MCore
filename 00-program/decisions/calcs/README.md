# PGM-RSK calculations

`pgm_rsk_calcs.py` computes every derived number quoted in the ADRs and in `00-program/risks.md`.
Output: `pgm_rsk_calcs.out.txt` (regenerate after any input change:
`python3 00-program/decisions/calcs/pgm_rsk_calcs.py > 00-program/decisions/calcs/pgm_rsk_calcs.out.txt`).
References in the ADRs and risks look like `calcs C5`.

| Calc | Subject | Used by |
|---|---|---|
| C1 | Arm angular / thermal error vs micron work | ADR-0001 |
| C2 | Placement field geometry under the 22 mm nozzle offset | ADR-0002, ADR-0011, P3 |
| C3 | Arm work radius to station points | R29 |
| C4 | Microscope resolution, sampling, FOV, USAF groups | ADR-0001, R33, P4 |
| C5 | Scribe force, line width, passes per 20 µm gap, tip life | ADR-0008, R2, R17, P5 |
| C6 | Au thin-film sheet and trace resistance | ADR-0010, R5 |
| C7 | Isolation measurement vs relay leakage | R18, P6 |
| C8 | Electrical power budget vs SYS-018 | R15, P7 |
| C9 | FFU supply vs wet extraction; wet face velocity | R14, R25, P8 |
| C10 | Acetone vapour vs LEL in the wet sub-enclosure | R13 |
| C11 | Hotplate heat-up | cross-check of CTS-HOT-R04 (passes); since ADR-0021 the same plate is CUR-HOT (R07), re-checked in `adr0021_one_hotplate.py` H4 |
| C12 | Cell air temperature rise from internal heat | R16 |
| C13 | Program wafer budget | R20, P9 |
| C14 | Owner review workload | R24 |
| C15 | Wafer mass | P10 |

`adr0021_one_hotplate.py` (output `adr0021_one_hotplate.out.txt`) holds H1–H7 for ADR-0021 (one hotplate):
plate thermal mass, cooling constant from CUR-HOT-R04, cure → soft-bake changeover, SYS-010 effect, power/mass/cost
saved, soft-bake solvent under the lid. C8 (two hotplates, 500 W) is the v1.0 record; H6 gives the one-hotplate figure.

## Sources for inputs
* plan.md requirement IDs as cited inline in the script.
* Aluminium CTE 23.1e-6 /K, Au bulk resistivity 2.21e-8 Ω·m, acetone density 0.784 g/ml and molar mass 58.08 g/mol: CRC Handbook of Chemistry and Physics.
* 6061 cp 896 J/kg·K: MatWeb, Aluminum 6061-T6 — https://www.matweb.com/search/DataSheet.aspx?MatGUID=b8d536e0b9b54bd7b69e4124d8f1d20a
* Acetone LEL 2.5 % v/v: NIOSH Pocket Guide — https://www.cdc.gov/niosh/npg/npgd0004.html
* Mitutoyo M Plan Apo 10×: NA 0.28, WD 33.5 mm, f 20 mm — https://www.mitutoyo.com/webfoo/wp-content/uploads/E14020-378_Infinity-CorrectedObjectives.pdf (UNVERIFIED link; values match PRS-OPT-R01)
* USAF 1951: resolution = 2^(group + (element−1)/6) lp/mm (MIL-STD-150A definition).
* Upstream Open Micro-Manipulator: 30 kHz closed loop, 50 nm steps, "absolute accuracy significantly worse" — README of https://github.com/0x23/MicroManipulatorStepper ; MIT licence (LICENSE file); TB6612FNG drivers, MT6835 encoders, RP2350 (electronics/ in that repo).

## Assumptions (UNVERIFIED — what would verify each)
| Input | Value | Verify by |
|---|---|---|
| Resist hardness (C5) | 0.3 GPa | PRC-RCP scribe DOE: line width vs force at S04; or nanoindentation literature for S1813 |
| Au film resistivity (C6) | 2.4–3.0e-8 Ω·m | 4-point sheet-resistance measurement of a delivered wafer (owner, on receipt); supplier CoA |
| TV-1 supply current (C6) | 20 mA at 5 V | PRC-TVY TV-1 schematic + SW-CAM-R03 check |
| TV-1 outline length (C5) | 600 mm | SW-CAM-R02 toolpath of the TV-1 layout |
| Pass overlap (C5) | 30 % | PRC-RCP scribe DOE |
| AC loads (C8) | 600 W | PGM-BOM quotes for pump, compressor, fans, FFU; ELC-PWR power budget |
| Arm moving power (C8) | 150 W | reBot B601-DM datasheet |
| PSU efficiency (C8) | 0.90 | chosen PSU datasheet (ELC-PWR) |
| Wet sub-enclosure height (C10) | 400–600 mm | WET-EXH design CAD |
| Internal heat (C12) | 100–300 W | FRM-ENC thermal budget at design |
| Wafer use per activity (C13) | table | PRC-RCP / PRC-TVY test plans |
| Plane units needing review (C14) | 39 | `python3 tools/gate_check.py` unit count |
