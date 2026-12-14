# ADR-0021 · One hotplate: CUR-HOT does soft bake and cure; CTS-HOT is dropped

* Status: accepted (owner decision 38, 2026-12-14, ARM-INT design review Q5)
* Date: 2026-12-14
* Plane: [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT, where the question came from),
  [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ), [MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) (CUR-HOT),
  [MCORE-39](https://plane.raybello.com/voltpak/browse/MCORE-39/) (CTS-HOT, cancelled)
* Related: plan.md 3.1, 3.2, 6.4, 6.6, 10.2 (M2, M4), 14; ICD-01, ICD-03, ICD-06, ICD-07, ICD-09; SYS-002, SYS-010,
  SYS-013, SYS-018; ELC-PWR-R02, R06; SAF-HAZ FMEA T-01…T-03, F-04, SF-08; ADR-0009 (S1813 soft bake 115 °C / 60 s)
* Calcs: `00-program/decisions/calcs/adr0021_one_hotplate.py` (H1–H7, output `adr0021_one_hotplate.out.txt`)

## Context
plan.md v1.2 had two hotplates: CTS-HOT (soft bake of the S1813 scribe mask, ≤ 150 °C, in the CTS zone next to the
coater) and CUR-HOT (H20E cure, rated 200 °C, in the CUR zone; "second instance of CTS-HOT"). The ARM-INT pose study
(PR #34, design §3, §B1/B2, finding P2) found **no position in the CTS zone where the arm can serve a soft-bake
hotplate** once the spin coater sits at x ≥ 510 mm, which it must to keep the arm's elbow off the WET wall
(ARM-INT Q4). CUR-HOT is already rated above the soft-bake temperature and is served by the arm at (110, 470).

## Decision
1. **One hotplate.** CUR-HOT (rated 200 °C, 215 °C hardware cutoff) does both the resist soft bake (115 °C / 60 s,
   ADR-0009) and the epoxy cure (H20E 150 °C / 10 min). **CTS-HOT is dropped**: removed from `00-program/units.yaml`,
   its folder deleted, Plane [MCORE-39](https://plane.raybello.com/voltpak/browse/MCORE-39/) cancelled. Its
   requirement IDs CTS-HOT-R01…R05 are marked DELETED in plan.md 6.4.2 (IDs are never reused) and their content moves
   to CUR-HOT-R01 and new CUR-HOT-R05…R08.
2. **Cool-down in the cycle.** After a cure the plate must drop from 150 °C to the 115 °C soft-bake setpoint and
   settle to ±0.5 °C before the next soft bake (CUR-HOT-R04). With the fan that R04 already requires this is about
   2.6 min, plus about 2 min settling (H3).
3. **Clean step between epoxy and resist.** Resist and epoxy share one plate. The wafer touches only the 3
   proximity pins; the risk is epoxy volatiles condensing on the lid and pins and dropping onto a resist film. After
   every cure the plate stays ≥ 150 °C with the lid raised and the purge on for ≥ 2 min before it cools for a soft
   bake, and the pins and lid underside are wiped with IPA at every cassette change (SOP, SAF-HAZ / PRC-RCP)
   (CUR-HOT-R09). PRC-RCP checks resist defects on M2 wafers baked after a cure.
4. **Schedule.** CUR-HOT is now needed for the TV-0 soft bake at **M2**, not M4: its unit gate moves M4 → M2
   (`units.yaml`), M2 reads "CTS-SPN, CUR-HOT (soft bake), WET-EXH usable", M4 keeps "CUR-HOT cure profile verified".
   Its design is no longer an M4-unit design for gate MV: exterior-accurate CAD by MV.
5. **Soft bake on a lidded plate.** The lid is raised or the purge runs during a soft bake (CUR-HOT-R03). A closed
   lid would hold ≈ 3 % of the PGMEA LEL from one wafer (H7), so this is a margin, not a fix of a hazard.

## Trade-off
| | Two hotplates (v1.2) | One hotplate (this ADR) |
|---|---|---|
| Stations | CTS-HOT + CUR-HOT | CUR-HOT only: one unit, one design, one build, one verification fewer |
| Arm reach | CTS hotplate unreachable (ARM-INT R09 23/24) | every hand-off passes (23/23) |
| Cost | — | ≈ $60–130 saved (H6, ALLOWANCE): plate stock, 2 heaters, PT100, cutoff, SSR, housing; plan.md 9 "Coat + wet + cure" $900–1 600 → **$840–1 470** |
| Mass | CTS zone ≤ 8 kg (coater + hotplate) | CTS zone ≤ **5 kg** (coater only), ≈ 3 kg saved (H6, ASSUMPTION); cell roll-up updated |
| Power | heater rail 2 × 250 W; ELC-PWR-R06 forbids both plates at full power together | one 250 W plate; plausible peak AC 1156 → **878 W** (H6); the load-management rule for two plates falls away; the 500 W heater rail keeps 250 W reserve |
| Cycle time | soft bake and cure in parallel | cure → soft bake needs ≈ 6.6 min (purge 2 + cool 2.6 + settle 2; H3) and soft bake → cure ≈ 1.8 min (H4). In a single-wafer flow this runs while the cell unloads, loads, prealigns and coats the next wafer: no added time. Worst case, if wafers are pipelined and the next one waits for the plate: ≈ 8.4 min per wafer, 1.8 % of SYS-010's 8 h (H5) |
| Contamination | none shared | resist and epoxy share one plate: clean step (decision 3) |
| Thermal (SYS-013) | two heat sources | one heat source; FRM-ENC-R08 partition analysis has one plate fewer |
| Schedule | CUR-HOT needed at M4 | CUR-HOT needed at M2 (TV-0); its design moves earlier |

## Consequences
* plan.md v1.2 change log row 31 and section 14 decision 38; 3.1 layout, 3.2 process flow, 6.4.2 (DELETED), 6.6.1,
  ELC-PWR-R02/R06, section 9, 10.2 M2/M4, 10.3, 12.1.
* `00-program/units.yaml`: CTS-HOT removed; CUR-HOT gate M4 → M2. `stations/coat-station/units/bake-hotplate/`
  deleted (scaffold content only). `00-program/layout/placements.yaml`: CTS-HOT entry removed.
* CUR-HOT requirements (stage requirements): R01, R03, R04 reworded; R05–R09 added from CTS-HOT-R01…R05 and this ADR.
* ICD-01 (CTS zone ≤ 5 kg, open item 01-5 closed), ICD-03 (seat table, dwell), ICD-06 (heater channel 0 =
  CUR-HOT, 1–2 spare), ICD-07 (load management), ICD-09 (heater rail).
* SYS-002, SYS-010, SYS-013, SYS-018 allocation columns; gates M2, M4, MV.
* SAF-HAZ: FMEA T-01…T-03, F-04 count one hotplate; interlocks SF-08; calc 4 checks the one cutoff (215 °C).
* Roll-ups: `00-program/requirements/calcs/mass_rollup.py` (CTS line 8 → 5 kg); `00-program/bom/calcs/rollup.py`
  section 9 band for "Coat + wet + cure".
* Risk: the plate becomes a shared resource in the cell schedule; SW-ORC schedules soft bakes and cures on one plate
  and runs the clean step (CUR-HOT-R09).

## Amendment note (2026-12-14, CUR-HOT design review, Project Manager under owner delegation)
Not a new decision; corrects the numbers of H3 and H5. H3 left out that a cured wafer may only be picked at ≤ 60 °C
(CUR-HOT-R04, ICD-03): cure end → plate ready for the next soft bake is purge 2 + cool to 58 °C 5.7 + heat to 115 °C
and settle 3.7 = **11.4 min**, not 6.6 min; soft bake → cure is 2.9 min (H4 said 1.8). In a single-wafer TV-1 flow
the one plate adds **2.0 min** (the R09 purge, 0.4 % of SYS-010's 8 h), not 0; the pipelined worst case is 11.4 min
(2.4 %), not 8.4 min (1.8 %). SW-ORC soft-bakes wafer N+1 before it cures wafer N, so the changeover on the critical
path is 2.9 min (CUR-HOT design review Q4). The cost saving of H6 stands; the CUR-HOT design costs ≈ $496 in bought
and sheet parts (jet cooling, double-wall housing, lid actuator were not in H6), rolled up in `00-program/bom/cost-rollup.md`.
Source: `stations/cure-station/units/cure-hotplate/02-design/calcs/cur_thermal.py` T6, T10
([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) (CUR-HOT), PR #53).
