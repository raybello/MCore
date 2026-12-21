# SAF-HAZ calculations

`safety_calcs.py` (Python 3 stdlib) is the single source for every number in `../design.md`.
Rerun it after any input changes and paste the output below. Inputs and their sources are in the
script header; ASSUMED inputs belong to the named unit, UNVERIFIED inputs name the check that settles them.

| # | Calc | Requirement | Result |
|---|---|---|---|
| 1 | Solvent inventory incl. waste (237 ml solvent waste jar, CTS waste counted) and fill per 10-wafer run | SAF-HAZ-R05 | 847 ml ≤ 1000 ml with everything full to the brim, PASS without any rule (153 ml margin); 580 ml with the refill rule; a run fills 100 ml of the 237 ml jar (float 200 ml) |
| 2 | Secondary containment per stream | SYS-017, SAF-HAZ-R08 | ≥ 4815 ml in total, 6 compartments (resist and CTS waste on CTS-SPN) |
| 3 | Spill vapour dilution (EPA pool-evaporation model) | SAF-HAZ-R09 | acetone 6.2 % LEL (18.6 % at 3× evaporation), PASS |
| 4 | Heater cutoff vs auto-ignition | SAF-HAZ-R10 | CUR-HOT PASS at 215 °C (the one hotplate, ADR-0021) (100 °C; CUR-HOT-R01 v1.2, was 220 °C → FAIL) |
| 5 | Stop response-time budget | SYS-016, SAF-HAZ-R07 | 96 ms allocated ≤ 100 ms (4 ms margin; measured at M3) |
| 6 | Metal mass to waste | SAF-HAZ-R02 waste SOP | ≤ 30 mg Au, ≤ 0.6 mg Cr per wafer |
| 7 | Stored pressure (air 5 bar customer supply, pot 0.5 bar, relief ≤ 0.7 bar) | FMEA P-01, P-03; SOP S6 | relief/set 1.40; isolation at the lockable inlet shut-off |
| 8 | Moving and lifting (NIOSH 23 kg) | FMEA S-03, S-04; SOP S7 | cell 170 kg never lifted by hand; frame + enclosure ≥ 3 people; PRS station ≥ 2 |

## Limits of the models
* Calc 3 uses perfect mixing of the vapour into the extraction flow. Near the pool the concentration is
  above LEL whatever the flow is, which is why R05 bans ignition sources in the wet zone. The 3× row
  covers a warmer room (acetone vapour pressure is 270 mmHg at 30 °C vs 180 mmHg at 20 °C per
  [CAMEO](https://cameochemicals.noaa.gov/chemical/8), ratio 1.5) plus local air speed above 0.4 m/s.
* Calc 5 is an allocation, not a measurement. Component times come from the parts ELC-PWR and
  FRM-ENC choose; IT-01…IT-03 in `../interlocks.md` measure the real chain.

## Output (2026-12-21, PGM-REQ catch-up MCORE-61: 237 ml solvent waste jar, PRC-RCP per-wafer use, fill per run)
```
## 1. Solvent inventory (SAF-HAZ-R05, limit 1000 ml incl. waste)
  acetone supply bottle (strip)                   250 ml
  IPA supply bottle (rinse)                       250 ml
  EBR solvent, coat station (PGMEA-based, CTS-SPN-R04 v1.2)    50 ml
  waste: solvent (237 ml jar, counted brimful)    237 ml
  waste: CTS spin-off (EBR + resist, CTS-SPN-R12)    60 ml
  every solvent bottle and both solvent wastes full to the brim at once: 847 ml -> PASS without any SOP rule (margin 153 ml)
  same with the WET solvent waste at its SF-07 float level (200 ml): 810 ml
  with the refill rule (supplies full, wastes emptied, + 30 ml resist barrel): 580 ml -> PASS (margin 420 ml)
  fill per 10-wafer run (PRC-RCP recipe): WET solvent waste 10 ml/wafer -> 100 ml vs float 200 ml / brim 237 ml -> PASS (margin 100 ml to the float = 10 wafers; 42% of the jar)
  fill per 10-wafer run: CTS waste 2.5 ml/wafer -> 25 ml vs 60 ml -> PASS
  check at the old ASSUMED 25 ml/wafer: 250 ml per run > 200 ml: the SF-07 float would stop dispense after 8 wafers (hardware), never an overflow
  rule: empty both solvent wastes at the end of every 10-wafer run (SOP S2) and at every solvent refill (SOP S1 step 0); acetone supply lasts 42 wafers, IPA 62

## 2. Secondary containment (SYS-017 >= 110 % of all liquid; R08 one compartment per stream)
  compartment iodide   : liquid   750 ml -> needs >=   826 ml
  compartment oxidiser : liquid   750 ml -> needs >=   826 ml
  compartment solvent  : liquid   787 ml -> needs >=   866 ml
  compartment aqueous  : liquid  2000 ml -> needs >=  2200 ml
  compartment resist   : liquid    30 ml -> needs >=    33 ml
  compartment cts-waste: liquid    60 ml -> needs >=    66 ml
  TOTAL liquid 4377 ml -> containment >= 4815 ml
  if all trays share the WET footprint 330 x 300 mm (0.099 m2): min wall height 48.6 mm (before compartment walls)

## 3. Solvent vapour dilution (SAF-HAZ-R09, <= 25 % LEL in the exhaust)
  acetone x1 evap: 0.126 g/s -> 0.156 % vol =   6.2 % LEL -> PASS
  acetone x3 evap: 0.377 g/s -> 0.466 % vol =  18.6 % LEL -> PASS
  acetone 250 ml bottle (198 g) evaporates in ~26 min at x1
  IPA     x1 evap: 0.024 g/s -> 0.028 % vol =   1.4 % LEL -> PASS
  IPA     x3 evap: 0.071 g/s -> 0.085 % vol =   4.2 % LEL -> PASS
  IPA     250 ml bottle (198 g) evaporates in ~140 min at x1
  extraction FAILED: 250 ml acetone -> 82 L vapour; mixed into the whole cell (935 L) = 8.7 % vol vs LEL 2.5 % -> flammable; mitigation is SF-05/SF-06 (heaters off, alarm) + no ignition sources in WET zone (R05), not dilution
  normal process: 5 ml acetone puddle evaporated in 60 s = 0.066 g/s -> 3.3 % LEL

## 4. Heater cutoff vs auto-ignition (SAF-HAZ-R10, margin >= 100 C)
  CUR-HOT: cutoff 215 C, lowest AIT 315 C (PGMEA in S1813) -> margin 100 C -> PASS
  (CUR-HOT at the v1.1 cutoff 220 C would give 95 C -> FAIL; changed to 215 C)
  EBR solvent is PGMEA-based (CTS-SPN-R04): its AIT is the 315 C already used as the lowest value
  acetone AIT 465 C, IPA AIT 399 C (CAMEO)

## 5. Stop response-time budget (SYS-016 / ELC-PWR-R04 <= 100 ms)
    30 ms  coded door switch OSSD off (allocation; vendor datasheet to confirm, UNVERIFIED)
    50 ms  safety relay release (allocation; Pilz PZE X4 class lists 30 ms typ / 50 ms max, model TBD by ELC-PWR)
     1 ms  motor driver enable -> outputs off (FW-MOT-R05 <= 1 ms)
    15 ms  DC rail contactor / SSR drop-out (allocation, UNVERIFIED)
  TOTAL 96 ms -> PASS (margin 4 ms); measured at M3/M5 by IT-01..IT-03

## 6. Metal dissolved into waste per wafer (worst case: full 100 mm wafer etched)
  area 78.5 cm2 -> Au 30.3 mg into iodide waste, Cr 0.56 mg into Cr-etch waste
  per 10-run campaign: Au <= 303 mg, Cr <= 5.6 mg

## 7. Stored pressure: customer air and the wet pressure pot
  air supply 5.0 bar(g) from the customer (ICD-07); the lockable inlet shut-off isolates and vents the cell side (lockout/tagout point, SOP S6)
  pressure pot set 0.5 bar(g), relief <= 0.7 bar(g): relief / set = 1.40 (opens only on regulator failure); the 5 bar header can reach the pot only through the regulator -> relief must pass the regulator's full flow (WET-BNC to size, UNVERIFIED)

## 8. Moving and lifting (NIOSH load constant 23 kg per person, ideal conditions)
  complete cell (SYS-024 cap): 170.0 kg -> >= 8 people at <= 23 kg each
  frame + enclosure, stations removed: 56.0 kg -> >= 3 people at <= 23 kg each
  PRS station (PRS-MFR unit): 30.0 kg -> >= 2 people at <= 23 kg each
  -> the complete cell is never lifted by hand: stations out first, then a 3-person frame lift, or a lift table / pallet jack (SOP S7)
```
