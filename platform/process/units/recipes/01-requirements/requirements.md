# PRC-RCP · Process recipes — Requirements

Controlled copy of plan.md 7.5.1 (v1.2; PGM-REQ catch-up #2, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)),
refined 2026-12-21 for the 01-requirements gate ([MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/)).
R01–R07 keep the plan.md targets word for word in the first sentence and add how each one is made verifiable
(measured quantity, sample count, tool). R08–R14 are new derived requirements that follow from SYS-016/017/019,
SAF-HAZ-R05, DR-11 and the SW-ORC recipe format; none of them changes another unit's requirement.

Verification: **T** test, **A** analysis, **I** inspection, **D** demonstration. "3σ" = over ≥ 30 samples (plan.md 4).
"Wafer temperature" = the top surface of a wafer on the CUR-HOT 0.1 mm proximity pins.

## 1. Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRC-RCP-R01 | Coat | spin curve (thickness vs rpm) for the chosen resist; bake time/temp. **Refined:** S1813-class resist (ADR-0009) on CTS-SPN; spin curve measured at ≥ 4 speeds spanning 3000–6000 rpm, ≥ 5 sites per wafer within Ø70 mm, fitted as t = k·rpm⁻ⁿ; the chosen speed gives 1.3 µm ±3 % over Ø70 mm (CTS-SPN-R05, the thickness the scribe force window assumes); soft bake 115 °C / 60 s at the wafer (S1800 datasheet) ±2 °C, with the time counted after the wafer is within 1 K (CUR-HOT T5) | T |
| PRC-RCP-R02 | Scribe | line width vs force and speed; chosen window gives SYS-004/005. **Refined:** single-line width measured vs force (≥ 5 levels) and speed (≥ 3 levels in 0.5–5 mm/s, PRS-T1S-R02) on S1813 over Cr/Au; the frozen window (force, speed, pass count, pitch) gives a 20 µm nominal gap with yield ≥ 95 % of TV-0 isolation structures (SYS-004) and gap width ±2 µm 3σ about nominal after etch (SYS-005, ≥ 30 gap measurements); resist cleared to metal over 100 % of the path (PRS-T1S-R05) | T |
| PRC-RCP-R03 | Etch | Au and Cr etch rate and over-etch; undercut ≤ 1 µm. **Refined:** Au (KI/I₂) and Cr (ceric ammonium nitrate) etch rates measured on WET-BNC at the cell temperature, each with ≥ 3 timed points; over-etch ≥ 20 % of the measured clear time for each metal; undercut per edge ≤ 1 µm (measured as (post-etch gap − pre-etch scribed width) / 2 at ≥ 30 sites); isolation ≥ 10 MΩ at 10 V across every TV-0 comb after etch (SYS-009 range) | T |
| PRC-RCP-R04 | Strip/clean | residue-free strip verified at 50×. **Refined:** after strip no resist or particle residue ≥ 2 µm on 5 fixed fields per wafer plus the TV sites, inspected at ≥ 50× total magnification with ≤ 1.5 µm optical resolution (PRS-OPT 10×/NA 0.28 meets this; Q3), and probe contact < 1 Ω on Au per PRS-T2P-R03 | T |
| PRC-RCP-R05 | Dispense/cure | dot size vs time/pressure; cured joint resistance ≤ 0.1 Ω (0402) and shear ≥ 5 N. **Refined:** H20E dot diameter vs pulse time (≥ 4 levels) and pressure (≥ 3 levels) on PRS-T3D, dot CV ≤ 10 % (PRS-T3D-R02); per-joint resistance ≤ 0.1 Ω measured 4-wire on a Kelvin joint structure (≥ 30 joints); 0402 shear ≥ 5 N (≥ 10 parts, shear tester per Q6); cure ≥ the H20E minimum schedule (150 °C / 5 min at the coldest point of the wafer) | T |
| PRC-RCP-R06 | Freeze | each recipe versioned, with DOE data and SPC limits, signed by the owner. **Refined:** a frozen recipe is a SW-ORC recipe file (R08) with `status: frozen`, semantic version, `signed_by` = an owner id from `00-program/people.yaml`, and `sources` that point at its DOE data and SPC-limit files in the repo; any change to a frozen value bumps the version and needs a new signature; SW-ORC runs only frozen recipes in Production mode (Q9) | I |
| PRC-RCP-R07 | Hotplate offsets | bake and cure recipes set the CUR-HOT plate setpoint + an offset for the wafer on 0.1 mm proximity pins (model: wafer 2.1 K below the plate at the soft bake, 2.6 K at the cure, 1.3 K spread over Ø100; CUR-HOT calcs), calibrated in 05 with a thermocouple bonded to a scrap wafer (CUR-HOT review Q5). **Refined:** offset measured at 115 and 150 °C, ≥ 5 points on the wafer, ≥ 3 placements each; the recipe stores the calibrated offset and its date; recalibrate when CUR-HOT plate, pins or lid change | T |
| PRC-RCP-R08 | Recipe file | every recipe is a YAML file that validates against the SW-ORC recipe JSON Schema (`mcore_orc/schemas/recipe.schema.json`, SW-ORC-R02) and passes the SW-ORC plan check on the twin; every process value in it carries a source (DOE file or datasheet) | I, T |
| PRC-RCP-R09 | Run record | every run logs the recipe name and version and every process set-point and its read-back (spin speeds and times, plate setpoint, offset and wafer temperature estimate, scribe force and speed, etch and strip times and volumes, dispense pressure and time, cure time), plus the metrology images and results of the DOE responses (SYS-019) | I |
| PRC-RCP-R10 | Chemistry safety | every recipe step that dispenses a chemical runs only with the hardware WET PERMIT or the CTS lid interlock true (SYS-016, ELC-PWR-R03, WET-BNC-R07, CTS-SPN-R11); solvent inventory in the cell, including DOE extras and waste, stays ≤ 1 L (SAF-HAZ-R05); no recipe or DOE run requires opening a door or handling a chemical outside the SOPs (`SAF-HAZ 02-design/sops.md`) | I, A |
| PRC-RCP-R11 | Temperatures | no recipe sets a CUR-HOT plate setpoint above 195 °C (SW-ORC `hotplate` limit; CUR-HOT-R01 200 °C rating, 215 °C cutoff); wafer temperature ≤ 60 °C at every arm pick (CUR-HOT-R04) | I |
| PRC-RCP-R12 | Light | resist steps (coat to strip) run under ≥ 500 nm light only (DR-11); no recipe step turns on light below 500 nm while resist is on the wafer | I |
| PRC-RCP-R13 | Material life | every recipe records the lot and open date of the resist, etchants and epoxy; the orchestrator refuses a step whose material is past its life (H20E pot life, etchant capacity) as stated in the design | I, D |
| PRC-RCP-R14 | Budget | DOE and freeze use ≤ the program wafer budget assigned to PRC-RCP (C13: 2 re-coatable + 8 coated wafers up to M2, plus M4 bring-up share) and state consumables cost per wafer; buying stays with the owner (AGENTS.md 4a) | A |

## 2. Trace to system requirements and station units

| PRC-RCP | SYS | Station / unit used (requirement it relies on) | Interface |
|---|---|---|---|
| R01 coat | SYS-004/005 via the force window, SYS-015 | CTS-SPN (R01 speed, R04 dispense, R05 uniformity); CUR-HOT soft bake (R02, R05) | ICD-06 IOB `spin/0/recipe`, `heater/1/*`; ICD-07 V9/V10 |
| R02 scribe | SYS-004, SYS-005, SYS-006 | PRS-T1S (R01 force, R02 regulation, R05 line quality, R06 3–8 µm width), PRS-FST, PRS-CXY, SW-VIS-R05 metrology | ICD-02 dock, ICD-06 FW-MOT `M100/M101` |
| R03 etch | SYS-004, SYS-009 | WET-BNC (R01 chemistries, R02 volumes, R04 rinse, R05 etch end), WET-EXH (R01, R02 extraction) | ICD-06 IOB `wet/0/*`; ICD-07 |
| R04 strip | SYS-008 (probe contact), SYS-015 | WET-BNC (R01 acetone/IPA), PRS-OPT (R01–R03), SW-VIS-R05 | ICD-06 |
| R05 dispense/cure | SYS-007 (part seating), SYS-009, SYS-012 | PRS-T3D (R01–R04), CUR-HOT cure (R02, R04, R09), ELC-TMB 4-wire R | ICD-02 U2, ICD-07 V2/V3, ICD-05 DFT pads |
| R06 freeze | SYS-012, SYS-019 | SW-ORC (recipe loader, `signed_by`, `status`) | SW-ORC-R02 schema |
| R07 offsets | SYS-016 (heat), SYS-019 | CUR-HOT (R01 pins, R05 uniformity; calcs T2) | ICD-06 `heater/1/setpoint_c` |
| R08–R09 | SYS-019 | SW-ORC (R02 recipes, run record) | recipe.schema.json |
| R10 | SYS-016, SYS-017 | WET-BNC-R07, WET-EXH-R02/R06, ELC-PWR-R03, SAF-HAZ-R05 | ICD-07 §7.1 WET PERMIT |
| R11 | SYS-016 | CUR-HOT-R01, R04; SW-ORC `hotplate` | ICD-06 |
| R12 | SYS-004 (resist integrity) | PRS-OPT-R04 amber, FRM-ENC lighting | DR-11 |
| R13 | SYS-012 | SW-ORC material timers (PRS-T3D 4.x pot-life timer) | — |
| R14 | SYS-022 (excl. consumables) | PGM-BOM master-bom LL-08b, LL-12, LL-16…LL-20 | 00-program/bom |

Downstream users: PRC-TVY (TV-0 structures carry the DOE; TV-1/TV-2 run the frozen recipes) and SAF-HAZ (FMEA
rows C-01…C-12, T-01, T-02, F-01, F-04 cover the chemistry and heat the recipes use).

## 3. Dependencies
* **Owner (physical work, purchases):** coated wafers (LL-08b, approved), resist LL-16, etchants LL-17/18, solvents
  LL-19/20, H20E LL-12; every DOE run and measurement is owner work in 05-verification.
* **Units that must be built first:** CTS-SPN, CUR-HOT, WET-BNC, WET-EXH, PRS-T1S, PRS-T3D, PRS-OPT, SW-VIS,
  SW-ORC (all at build on main, 2026-12-21).
* **PRC-TVY:** TV-0 layout carries the DOE structures (combs, line-width ladder, Kelvin joint structure; Q5 in
  design).

## 4. Open questions (raised for 02-design; resolved or forwarded there)
| # | Question | Where it goes |
|---|---|---|
| RQ1 | R04 "50×": total magnification or a 50× objective? | design Q3 (PM) |
| RQ2 | R05 shear ≥ 5 N on an 0402 vs the H20E die-shear strength and the 0402 joint area | design Q4 (PM; requirement change would be PGM-REQ) |
| RQ3 | R06 "runs only frozen recipes in Production" needs SW-ORC behaviour | design Q9 (SW-ORC, via PGM-REQ intake) |
| RQ4 | Film-thickness tool for R01 (CTS-SPN Q8 left it to 05) | design Q1 (owner purchase choice) |
