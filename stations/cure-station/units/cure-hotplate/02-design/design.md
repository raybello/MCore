# CUR-HOT · Hotplate (soft bake + cure) — Design

Plane: [MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) (CUR-HOT). Gate M2 (ADR-0021). Author
agent:claude-cur-hot, 2026-12-14. Requirements: `../01-requirements/requirements.md` (R01–R09).
Every number comes from `calcs/cur_thermal.py` → `calcs/cur_thermal_output.txt` [T..], `calcs/cur_calcs.py` →
`calcs/cur_calcs_output.txt` [A.., D.., S.., E.., F.., I..], `calcs/cur_arm_check.py` → `calcs/cur_arm_check_output.txt`
[ARM], or `cad/cur_cad.py` → `cad/cur_cad_output.txt` [CAD]. Shared parameters: `calcs/cur_params.py`.
**Calcs: 13/13 thermal checks and 21/21 design checks pass; the hand-off meets every ARM-INT rule along its path.**

Frame **Fh** (ADR-0018 local frame): origin at the wafer centre on the deck top, X/Y = bench axes, Z up. Placement:
Fh origin at bench **(140, 458, 186.18)** (`00-program/layout/placements.yaml`). The paddle frame Fp (ICD-03 3.2) is
Fh turned 45° (paddle heading 135°): tine channels, root cut and heaters run diagonally on a square plate.

![Assembly, lid closed](img/cur-hot_assembly.png)

## 1. What this unit has to solve

* **One hotplate for two processes** (ADR-0021, owner decision 38): S1813 soft bake 115 °C / 60 s and H20E cure
  150 °C / 10 min on the same plate, with a clean step between epoxy and resist (R09) and a cool-down to ≤ 60 °C
  before every cure pick (R04).
* **The old position did not exist physically.** The ARM-INT allocation centred the 150 mm plate on (110, 470): the
  plate reached x 35, inside the 40 mm FRM-ENC cage band, and 30 × 40 mm into the RCK zone. The CUR zone left of the
  rack is an L with arms 115 mm wide; a 150 mm square needs a 150 mm disk, so **no 150 mm plate fits the CUR zone as
  drawn** [A1]. Some of the RCK corner has to go to CUR (Q1).
* **The arm reaches a CUR seat only in a narrow band**: with the ARM-INT fork (pitch 30°, crank −30°) headings 170–200°
  have no IK at all; 130–140° pass; seats below z 155 bring the arm links within 20 mm of the rack [ARM C].

## 2. Concept and alternatives

| Choice | Options considered | Decision and reason |
|---|---|---|
| Position | ARM-INT allocation (110, 470); inside the L only (impossible, [A1]); into the WET zone (heater inside the WET sub-enclosure: SAF-HAZ-R05 forbids) | **Wafer centre (140, 458), housing x 50–230, y 368–548**: 10 mm from the cage, 4 mm from the WET-EXH envelope, using the RCK corner x < 260, y > 338. Rack slots 4 and 5 move to (355, 225) and (275, 225), both pass the ARM-INT check [ARM S] (Q1) |
| Seat height / heading | Z_s 105–165, heading 125–180 (scan [ARM C]) | **Z_s 160, heading 135°**, A 30, straight 90 mm retreat: score 0.45, ≥ 29.0 mm to every other station, joint margin ≥ 15.9° along the whole path |
| Paddle access to a flat plate | Ø80 pedestal (wafer edge 10 mm off the plate: ±1 °C impossible); lift pins (DR-04 forbids) | **Two tine channels 14 × 8.1 mm (13 until the owner decision of 2026-12-22, §9b) and a root/neck cut milled into the plate** along the paddle heading: ICD-03's ≥ 8 mm under the paddle footprint, the wafer stays on a full plate except two edge strips [D1, T2] |
| Wafer support | flat contact; proximity pins | **3 ZrO₂ pins at r 35, 0.10 mm proud** (R01, DR-04), **3 PEEK edge guides** (contact r 50.3, 45° lead-in, one on the flat) for the DR-03 capture; guides 2.2 mm outside the grown tine and 2.1 mm outside the grown root footprint [D4, D5, D5c; §4.2a] |
| Heaters | silicone pad (≤ 200 °C rating, no margin); 4 × printer cartridges | **2 × 24 V 125 W Ø6.35 × 101.6 cartridges** (R06) in underside grooves with BN paste and clamp strips, at \|x_p\| 26 inside the island; position and span from a scan [T2]. Grooves instead of bores: a 100 mm deep Ø6.35 bore breaks DR-08 on the Carvera |
| Cooling (R04) | natural (28 min); fan across the top; jets on the underside | **Impinging jet array**: 2 radial blowers → plenum → 1 mm 304 plate with 49 × Ø4 jets 20 mm under the plate: h 102 W/m²K [T4] → 150 → 60 °C in **5.4 min** (R04 ≤ 10) |
| Lid (R03, R09) | lift lid (needs head room the arm uses, [ARM W]); slide (no room) | **5052 pan hinged on the −X edge, opened 85° by a pneumatic rotary actuator**: every lid point lies above the hinge axis, so it never sweeps over the plate; 0 interference frames over the travel; top z 166.9 closed |
| Housing (R08) | printed (DR-06 needs ≥ 30 mm from the plate: 220 mm square, does not fit) | **5052 double wall with an 8 mm vented chimney**: outer wall 30 °C at a 200 °C plate [T7]; printed parts only on the cold side (blower ducts) |
| Plate location | fixed screws (0.6 mm growth at 200 °C moves the wafer) | **3 PEEK standoffs with pins in radial slots**: thermal centre = wafer centre, the hand-off point does not move with temperature [D7] |
| Over-temperature | firmware limit only | **SF-08 hardware comparator (210 °C) + manual-reset bimetal per heater (210 ± 5 °C)**, both ≤ 215 °C (R01, DR-10) [T8] |

## 3. Placement and the arm (R01; ICD-01, ICD-03)

![Bench layout: CUR-HOT, RCK zone corner released, rack slots 4/5 moved](img/layout.png)

* Wafer centre (140, 458), seat **z 160**, paddle heading **135°**, A **30**, release to pad top Z_s − 3, straight
  **90 mm** retreat along −heading at Z_s − 3 (the tine tips at +30 pass the wafer edge at 80 mm [D3]), lift.
* Footprint x 45–230, y 338–548 (actuator outside the −Y wall) [CAD]; closed height **173 mm** (actuator top; lid top
  166.9), lid open to 321 mm only while the arm serves CUR, standing over the −X edge [A2, A5].
* **ARM-INT check** (`calcs/cur_arm_check.py`, the ARM-INT model on main unchanged, every station; CTS-SPN as merged
  in PR #51):
  * **The CUR hand-off meets every ARM-INT rule along its whole path** (2 mm steps, continuous IK): worst point at
    the end of the retreat: **29.0 mm** to the rack box (rule ≥ 20), joint margin 15.9° (≥ 10), σ_min 0.172, 137 mm
    to the own station, 70.9 mm to the walls. Lower seats fail (Z_s 150: 19.0 mm), headings 170–200 have no IK.
  * **Rack**: with the MCORE-257 slot layout (5 slots; slot 5 fork at (650, 450), slot 4 nozzle at (170, 385))
    all 5 cradles keep 105 mm pitch and pass ARM-INT's method; A3 reads 100 mm (DR-06 ≥ 30) [A3, ARM S].
  * **CTS-SPN** with its own path in this scene: 20.5 mm to the WET wall at x ≤ 300 (unchanged by CUR), 60.9 mm at
    x ≤ 285 [ARM K]. The WET wall stays where it is; the CTS seat (535, 728) is untouched.
  * **WIO paths pass the CUR front edge.** ARM-INT's generic 130 mm horizontal retreat brings the tool changer to
    10.5 mm (cassette slot 1) and 7.4 mm (prealigner) of the CUR lid. With retreats sized to the seat — 110 mm for a
    cassette pick, 90 mm for the prealigner (tines past the wafer edge) — they pass at **23.1 mm** and **28.0 mm**;
    raising the cassette seats 20 mm also passes (28.2 mm) [ARM W] (Q3).
  * Everything else (PRS chuck and dock, 6 rack slots, 6 feeders, up-camera, 2 trays, WIO slot 9) passes ARM-INT's
    end-point method; the WET spin-etch path failure (9.5° joint margin on ARM-INT's own pose) is unchanged and
    already in the ARM-INT intake [ARM E/P].

![Arm-link clearance along the CUR hand-off path and the WIO paths past CUR](img/arm_path_clearance.png)

![Hand-off: top view with the grown paddle footprint, section along a tine at release](img/handoff.png)

![Hand-off section animated: approach, place, release, retreat in the channels, lift](img/handoff.gif)

![Hand-off in 3D (shared renderer, lid open)](img/handoff_3d.gif)

## 4. Chosen design

| Part | Description | Route |
|---|---|---|
| M01 base plate | 6061 180 × 180 × 6 + 3 pads; L1 Ø8 H7 at Fh (−77.5, −70.5), L2 slot at (72.5, −70.5) (grid holes, 150 apart), 3 × M6 clamps, 2 blower inlet grilles, 60 × 25 pass-through | Carvera |
| M02 hotplate | 6061 150 × 150 × 12, top at z 159.9; tine channels \|x_p\| **41.0–55.0** (14.0 wide, was 41.5–54.5; owner decision 2026-12-22, MCORE-266) and root/neck cut y_p < **−42.0** (R1, coordinator 2026-12-22, §9c; was −42.5, corrected 2026-12-16 from −45.5), both 8.1 deep; 2 heater grooves from below (heated length y_p **−40.5…61.1**); 3 radial slots; flat ≤ 0.02 mm over Ø100, bead blast | Carvera, 2 setups on dowels |
| M03, C01, C11 | 2 clamp strips; 2 × 24 V 125 W cartridges, 6.2 W/cm² [T9]; boron nitride paste | Carvera / COTS |
| M04, M05 | 3 PEEK standoffs Ø12 with Ø4 pins in the radial slots on 3 6061 posts from the base plate | Carvera |
| C07, M06 | 3 ZrO₂ Ø3 pins lapped to 0.10 ± 0.01 mm proud at r 35; 3 PEEK edge guides | COTS / Carvera |
| C02, C03 | PT100 class A under the wafer centre, 3 mm below the top; 2 manual-reset bimetal cutoffs (one per heater) on the outer strip | COTS |
| S03, S04 | 304 jet plate 1 mm, 49 × Ø4 at 20.5 mm pitch, 20 mm under the plate; 5052 plenum tray | SendCutSend |
| C04, P01 | 2 × 75 × 30 mm 24 V radial blowers on the base, PETG ducts to the plenum (cold side, DR-06) | COTS / AD5M |
| S01, S02 | 5052 outer wall and inner shield, 8 mm chimney, vents top and bottom, rim z 148 | SendCutSend |
| S05, M07, C10, C05, C09 | lid pan 160 × 160 (5052, 2 mm, red), hinge on the −X edge at z 156.9, size-15 pneumatic rotary actuator 0–85°, purge diffuser in the lid | SendCutSend / Carvera / COTS |
| C06, C08 | DC SSR 25 A in the inlet air; station connector + terminal block | COTS |

Parts and sizes: `bom.csv` (28 lines; bought and sheet parts **≈ $496**, all ALLOWANCE/ESTIMATE, no quotes [I4]).
Mass: made parts 2.34 kg (CAD) + bought ≈ 0.93 kg = **3.27 kg** ≤ 5 kg [I3]. Exports:
`cad/export/CUR-HOT.step` + `.glb` (lid closed), `cad/CUR-HOT_lid-open.step` (lid open, wafer on the pins).

![Lid open, wafer on the pins](img/cur-hot_lid_open.png)

![M02 hotplate: channels, root cut, pin and guide holes](img/part_M02_hotplate.png)

![Lid travel 0–85°, 0 interference frames](img/cur-hot_lid_travel.gif)

The unit in the cell (`tools/assemble_cell.py`):

![Cell context](img/cell_context.png)

### 4.2a Post-review correction: root cut, edge guides and heaters (ICD-03 §3.3 sign error; PM-approved 2026-12-16)

Found when the SW-ORC twin started carrying the real ARM-WEE fork (finding F3, layout E placement PR, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)). ICD-03 §3.3
grows the paddle footprint by the DR-03 ±1.5 mm; `cur_params.ROOT_CUT_Y` was `ROOT_Y - DR03` = −45.5, which **shrank** the
root footprint. The real root bar (front edge y_p −44, ARM-WEE `ROOT_Y`) then had 1.5 mm of plate top under it: the
paddle went **0.97 mm into M02** and touched heater **C01** from the hover (Z_s + 2) down to the release depth, on the
place and the pick. The twin had excused it as a seat-part fit; only the heater contact showed. The two lower edge
guides (axis y_p −40.4, Ø5) also reached 0.4 mm into the corrected footprint. Moving the paddle instead would put the
wafer 2.5 mm off the seat, beyond the 1.5 mm capture, so the plate was corrected (Project Manager, 2026-12-16):

| Item | Before | After | Check |
|---|---|---|---|
| Root / neck cut | y_p < −45.5 | **y_p < −42.5** (`ROOT_Y + DR03`) | D5b ICD-03 3.3 [calcs] |
| Lower edge guides (contact points, Fp) | (±32.3, −38.5) | **(±35.07, −36.06)**, same contact r 50.3, mid-way between the grown tine and root footprints | D5 2.2 mm, D5c 2.1 mm [calcs] |
| Heaters (same 101.6 mm CUR-C01 cartridges, grooves shifted) | y_p −44.0…57.6 | **−40.5…61.1** (−41.0…60.6 before §9c) | D8: groove wall 0.5 mm to the cut (as reviewed), 19.0 mm to the plate edge [calcs]; PT100 (0, 0) and cutoff (−60, 10) unchanged, not on the heater lines |
| Plate uniformity over Ø100 at 115 °C (R05 ±1 °C) | ±0.43 °C (high-loss ±0.59) | **±0.48 °C** (±0.65) | T2a, T2b PASS [T2] |
| Wafer range over Ø100 / Ø94 | 1.27 / 1.23 K | 1.44 / 1.39 K | reported (Q5) |
| Plate (M02) mass | 563 g | 558 g | [CAD] |
| Fork ↔ M02 / heater C01 / guides on the hand-off (strict twin, no excuse, 1 mm steps) | −0.97 (contact) / contact / – | **0.5 / 2.0 / 2.7 mm** (no contact; 1.5 mm nominal to the cut, the DR-03 margin) | `00-program/layout/calcs/cts_spn_study/seat_parts_check.py` |

M02 is not yet milled (`04-build/mill/` empty), so nothing is remade. Carvera route unchanged (machine time 6.30 → 6.40 h, `00-program/bom/calcs/carvera_rev1_results.md`): the cut is the same
8.1 mm pocket 3 mm longer, same tools, same 2 setups (00-program/bom/carvera-rev1.md).

![Hand-off: CUR-HOT pick, main plate vs corrected plate (real ARM-WEE fork)](../04-build/img/retaught_cur_hot_pick.png)
![M02 before / after](../04-build/img/m02_root_cut_diff.png)

### 4.1 Control and interlocks (R02, R06; SF-08, DR-10, ICD-09)
```
 heater rail 24 V (ELC-PWR MAIN; off on WET PERMIT loss) ─► bimetal 1 ─► heater 1 ─┐
                                                          ─► bimetal 2 ─► heater 2 ─┴─► DC SSR (PWM 1 Hz) ─► 0 V
 SSR input ◄── ELC-IOB heater PWM  AND  SF-08 comparator OK (independent sensor, trips 210 °C, latched)
 PT100 (control, under the wafer centre) ──► ELC-IOB ──► FW-IO PI loop, ICD-06 heater/1 (software limit 200 °C)
 fans: ELC-IOB 24 V outputs (heater PWM forced 0 while fans run)      lid: 5/2 valve, de-energised = OPEN
 purge: V19 (ICD-07) ≤ 1 bar(g), 1 l/min soft bake, 3 l/min clean step
```
* Two independent hardware layers: the SF-08 comparator (own sensor, 210 °C, latched, ≤ 1 s) removes the SSR drive;
  each bimetal (210 ± 5 °C, manual reset) breaks its heater's current. Worst plate peak 216.2 °C with the bimetal at
  +5 °C and the heaters' stored heat; runaway at 250 W takes 31 s from 200 to 210 °C [T8].
* Fail states: power loss → heaters off, fans off, lid opens (valve de-energised = OPEN; the plate cools faster and
  nothing is trapped); air loss → an open lid can fall closed under its own weight (0.13 J, 2.7 N at the edge [S5]),
  so SW-ORC keeps the arm out of the CUR zone while the air-supply sensor S2 (ICD-07) reads low; controller watchdog →
  heater and valve outputs off ≤ 2 s (ICD-06, FW-IO-R04).

### 4.2 Operating sequences (R02, R04, R09)
* **Soft bake**: plate idles at 115 °C (+2.1 K offset, see Q5) → lid open → place (≤ 10 s paddle dwell) → lid closed,
  purge 1 l/min → 75 s (wafer within 1 K after 12 s [T5]) → lid open → pick.
* **Cure**: plate heated to 150 °C (+2.6 K) while the PRS places parts (115 → 150 in 1.6 min [T3]) → place → lid
  closed 10 min → **clean step: lid open, purge 3 l/min, 2 min at 150 °C** (R09) → fans, lid open, cool to 58 °C on
  the PT100 (5.7 min) → pick (wafer ≤ 0.4 K above the plate [T4]).

![Cure then soft bake on one plate](img/thermal_profile.png)

## 5. Thermal design (R02, R04, R05, R07, R08)

| Item | Result | Requirement |
|---|---|---|
| Plate uniformity over Ø100 at 115 °C, lid closed + purge (design) | **±0.48 °C**; high-loss case ±0.65; lid raised ±0.87 [T2] (±0.43 / ±0.59 / ±0.79 before the §4.2a correction) | R05 ±1 °C |
| Wafer on the pins (proximity 0.1 mm) | range 1.44 K over Ø100, 1.39 over Ø94 (1.27 / 1.23 before §4.2a); mean 2.2 K below the plate setpoint (calibrated offset); the strips over the tine channels are coldest [T2] | report (Q5) |
| Wafer heat-up on the pins | τ 2.6 s, within 1 K after 12 s; plate dip 0.99 K when a cold wafer lands [T5] | R02 ±2 °C |
| Heat-up 25 → 115 / 25 → 150 / 115 → 150 / 150 → 200 | **3.9** / 5.5 / 1.6 / 2.5 min at 250 W [T3] | R07 ≤ 8 min |
| Tracking on a 10 °C/min ramp; soak | 1.4 K; 0.12 K at the 150 °C soak [T6] | R02 ±2 °C, R05 ±0.5 °C |
| Holding 200 °C | 53 W of 250 W [T3] | control authority |
| Cool 150 → 60 °C (fans, lid open) / 200 → 60 | **5.4** / 6.8 min; 28 min without fans [T4] | R04 ≤ 10 min (1.8×) |
| Cure (150 °C) → soft-bake setpoint settled | 2.4 min [T4] | R04 ≤ 5 min |
| Housing outer / inner shield at a 200 °C plate | **30 °C** / 45 °C [T7] | R08 ≤ 50 °C |
| Closed lid at 150 / 200 °C | 57 / 72 °C: a functional hot surface, red, W017 label [T7] | DR-06: no printed part within 30 mm |

![Uniformity: plate top and wafer at 115 °C](img/thermal_uniformity.png)

![Heat-up and fan cool-down](img/thermal_ramps.png)

The model is a 2-D conduction solve of the plate (thickness map with the channels and cuts) coupled to the wafer
through the gap, with convection and radiation losses from cited correlations (Incropera, Martin 1977). Its
assumptions (emissivities, FFU downflow, blower curve, heater contact conductance, PI tuning) are marked in the code;
05 measures uniformity with a thermocouple wafer and the cool-down with the real blowers.

## 6. One plate, two processes: clean step and cycle time (R09, SYS-010; ADR-0021)

* **Clean step**: after every cure the plate stays at 150 °C for 2 min with the lid open and purge at 3 l/min, then
  cools (R09). The wafer touches only the 3 ZrO₂ pins; pins and lid underside are wiped with IPA at every cassette
  change (SOP, SAF-HAZ). The closed lid runs at 57 °C during a cure, so epoxy volatiles that condense will do so on
  the lid underside, not on the plate: the wipe covers it. PRC-RCP checks resist defects after a cure on M2 wafers.
* **Correction to ADR-0021 H3**: the ADR counted cure → soft-bake as purge + cool 150 → 115 + settle = 6.6 min. A
  cured wafer can only leave at ≤ 60 °C (R04), so the real changeover is purge 2 + cool to 58 °C 5.7 + heat to
  115 °C and settle 3.7 = **11.4 min** [T6 A].
* **Effect on TV-1** (SYS-010 ≤ 8 h): the plate is busy 19.8 min per run (soft bake 1.8 + cure 17.9), 4.1 % of 8 h.
  In the single-wafer flow only the purge adds critical-path time versus two plates: **2.0 min (0.4 %)**. If wafers
  are pipelined and wafer N+1 waits for the plate, the worst case adds 11.4 min (2.4 %, ADR-0021 H5: 8.4); if SW-ORC
  bakes N+1 **before** curing N, the changeover is 115 → 150 °C, 2.9 min, and runs while the arm brings N from the
  PRS [T10] (Q4).

## 7. Requirement trace

| Req | How it is met | Evidence |
|---|---|---|
| CUR-HOT-R01 design | 6061 150 × 150 × 12; 3 ZrO₂ pins 0.10 mm at r 35 (inside Ø80); rated 200 °C (53 W hold), comparator 210 °C + bimetal 205–215 °C ≤ 215 °C; 100 K under the PGMEA AIT 315 °C | [CAD], [T3], [T8], [D4], [F2]; I in 05 |
| CUR-HOT-R02 profiles | PI on the PT100, 250 W; ramp tracking 1.4 K, soak 0.12 K, wafer-landing dip 0.99 K; ICD-06 `heater/1/profile` steps | [T5], [T6]; T in 05 |
| CUR-HOT-R03 atmosphere | hinged lid; purge diffuser on V19; soft bake runs lid closed + purge 1 l/min (3 % LEL without purge, ADR-0021 H7) | [CAD], [F3]; I |
| CUR-HOT-R04 cool-down | jet array 102 W/m²K: 150 → 60 °C 5.4 min; 150 → 115 °C settled 2.4 min | [T4]; T in 05 |
| CUR-HOT-R05 range/stability/uniformity | ambient + 10 → 200 °C; ±0.48 °C over Ø100 (design), ±0.65 high-loss (§4.2a); stability ±0.12 K soak | [T2], [T6]; T (thermocouple wafer) |
| CUR-HOT-R06 heaters | 2 × 24 V 125 W cartridges, PT100, independent cutoff (SF-08 + bimetals); sheath 240 °C at the cutoff | [T8], [T9]; T |
| CUR-HOT-R07 heat-up | 3.9 min ≤ 8 | [T3]; T |
| CUR-HOT-R08 insulation | 5052 double wall, chimney: outer 30 °C at 200 °C; printed ducts only on the cold side (Q7: wording "printed housing") | [T7]; T |
| CUR-HOT-R09 clean step | §6: 2 min at 150 °C, lid open, purge 3 l/min, then cool; IPA wipe SOP; pins only contact | [T6 A]; I, D |

## 8. Interfaces
* **ICD-01**: type P mount (M01); footprint x 45–230, y 338–548; mass 3.27 kg ≤ 5; **deviations** (Q1, Q2): RCK
  corner x < 260, y > 338 to CUR; rack slots 4 → (355, 225), 5 → (275, 225); CUR height cap 150 → 180; housing 10 mm
  and actuator 5 mm from the enclosure inner face (≥ 30 asked).
* **ICD-03**: CUR seat (140, 458, 160), heading 135°, A 30, release Z_s − 3, straight 90 mm retreat, lift; 3 pins +
  3 edge guides; flat kept (guide on the flat); ≥ 8.2 mm under the paddle footprint. WIO retreats: Q3.
* **ICD-06**: `heater/1` as is; add `heater/1/lid` (open/close/state), `heater/1/fans` (on/off), `heater/1/purge`
  (on/off/lpm), `E_LID` (reed switch timeout) (Q6).
* **ICD-07**: V19 purge (exists); **new valve V21** (lid actuator 5/2, de-energised = open), 2 blower outputs 24 V
  (≈ 6 W each), reed inputs ×2; air 1.5 bar(g) to the actuator (Q6).
* **ICD-09**: heater rail → 2 bimetals in series with the heaters → DC SSR on the unit; SF-08 comparator on ELC-IOB
  with its own sensor; 15 A slow-blow branch fuse [E3].

## 9. Safety and IEC/UL 61010-1 compliance (ADR-0020 path: 61010-1, -2-010 for heating equipment, -2-081)

| Clause (61010-1 unless noted) | Hazard | Measure and number | Verification |
|---|---|---|---|
| 6 electric shock | — | 24 V DC only on the unit (ES1/SELV), sheaths and plate bonded to PE | I |
| 7.3 moving parts | lid | closing force 2.7 N at the lid edge, 0.13 J free fall [S5]; doors interlocked | T |
| 9 fire / 9.3 | heater wiring, SSR | PTFE wire 200 °C, heater terminals inside the metal housing (fire enclosure), SSR in the inlet air | I |
| 10.1 surface temperature | housing, lid, plate | housing 30 °C ≤ 65 °C (metal, Table 19, UNVERIFIED: standard not read); plate and lid are heated by function: red lid, IEC 60417-5041 / ISO 7010 W017 labels, temperature on SW-UI, heaters off on door open (SF-02) [T7] | T at M3 |
| 10.4 / -2-010 temperature limiter | runaway (FMEA T-01) | SF-08 comparator 210 °C + manual-reset bimetal per heater 205–215 °C, independent of the control loop; peak 216.2 °C [T8] | T: SAF-HAZ IT-08 |
| 13 / -2-081 flammable vapour (F-04) | PGMEA, acetone, IPA | cutoff 215 °C vs lowest AIT 315 °C (100 K, SAF-HAZ-R10); sheath ≤ 240 °C [T9]; WET at −ΔP; soft-bake solvent 3 % LEL closed [F2–F4] | A |
| 13 asphyxiation (P-02) | N₂ purge | 0.18 m³/h vs 120 m³/h extraction: O₂ ≥ 20.87 % [F1] | A |
| 16 reasonably foreseeable misuse | touching the plate after a run | plate shown hot on SW-UI until < 60 °C, cool-down with fans, heat-resistant gloves (SAF-HAZ PPE) | I |

Safety margins in one place: cooling 1.8× [T4], heat-up 2.1× (3.9 vs 8 min) [T3], control authority 4.7× at 200 °C
[T3], housing 20 K under R08 [T7], cutoff 100 K under the lowest AIT [T8], SSR 2.4× [E1], lid actuator 2.3× [S4],
mass 1.5× [I3], wafer–plate gap 48 µm worst case [D6], arm path 29.0 / 20 mm [ARM], rack cradles 100 / 30 mm from hot
surfaces [A3] (slot 5 fork, closest; MCORE-257 layout).

## 9b. Tine channels widened to 14.0 mm (owner decision 2026-12-22, MCORE-266)

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

* **Decision.** The owner approved the 14.0 mm channel on 2026-12-22, with the 05 check below (§10).
* **Cost.** BOM unchanged: same stock, tools and setups. The channel pass is 0.5 mm wider per side.
* **Why.** The SW-ORC clearance rules apply to the executed arm (ADR-0025, SW-ORC design 8.3). The fork against M02
  needs rule 0 + 0.5 mm + the slow-zone tracking D (0.70 mm) = **1.20 mm** per side. The 13.0 mm channel gives 1.50
  mm nominal. The taught tolerance stack takes 0.73 mm worst-case:
  - plate growth at 200 °C toward the tine, 0.18;
  - arm repeatability, 0.20;
  - ATC re-coupling, 0.13;
  - teach residual, channel wall and tine edge, station swap.

  That leaves 0.77 mm. At **14.0 mm** (|x_p| 41.0–55.0) 1.27 mm is left. Source:
  `platform/software/units/orchestrator/02-design/calcs/cur_channel_stack.py`.
* **What changes.** `cur_params.CH_SIDE` 1.5 → 2.0 (was DR-03); the channels and the root cut are 0.5 mm wider per side,
  same 8.1 mm depth. M02 mass 550.9 → 545.0 g. Same Carvera tools and setups; M02 is not milled yet.
* **Re-checks.**
  - Thermal (`calcs/cur_thermal_output.txt`): 13/13 pass; T2a ±0.47 °C, T2b ±0.63, T6a 1.33 K.
  - Guides: D5d gives 1.7 mm of plate between each lower edge guide and the channel wall (was 2.2).
  - Pins and heater grooves: unchanged, about 9 / 12 mm away.
* `cur_calcs`: 25/25 checks pass, A3 included (slot 5 at 100 mm from the hot plate and lid, after #117).

![M02 before / after: channels 13.0 -> 14.0 mm](img/m02_channel_14_diff.png)

## 9c. Root/neck cut end y_p −42.5 → −42.0, heaters +0.5 mm (R1, coordinator 2026-12-22, MCORE-266)

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

* **Why.** Along the paddle heading, the fork root (y_p −44) sat 1.5 mm from the end of the root/neck cut. That is the
  DR-03 allowance, sized as the channels were before §9b. The executed-arm need is 1.20 mm (SW-ORC design 8.3). The
  taught tolerance stack (about 0.73 mm worst-case, the same terms as the channel; plate growth at y_p −42.5 at
  200 °C is 0.18 mm toward the fork) leaves 0.77 mm at 1.5 mm nominal, and 1.27 mm at **2.0 mm**. The SW-ORC twin
  read 0.76 mm (1.50 − M02 0.637 − fork 0.1); at 2.0 mm it reads about 1.26 mm.
* **What changes.**
  - `cur_params.ROOT_CUT_Y = ROOT_Y + CH_SIDE` (−42.0).
  - `HEATER_Y` −40.5…61.1: heaters and clamp strips (M03) +0.5 mm, which keeps the 0.5 mm groove wall to the cut.
  - M02 mass 545.0 → 544.2 g. Same Carvera tools and setups. No ICD or cost effect.
* **Re-checks.**
  - `cur_calcs` 26/26: D8 groove wall 0.5 mm, heater 19.0 mm to the plate edge (was 19.5); D5c guides 2.1 mm outside
    the grown root footprint; new D5e guides 1.6 mm of plate from the cut (≥ 1 mm).
  - Thermal 13/13: T2a ±0.47 °C, T2b ±0.64 °C, T6a 1.33 K.

![M02 before / after: root/neck cut end -42.5 -> -42.0](img/m02_root_cut_r1_diff.png)

## 10. Risks and open items for 04-build
* OI-1 cartridge heater 24 V 125 W 1/4 × 4 in: confirm a listing (watt density 6.2 W/cm² is low); fallback 2 × 125 W
  Ø8 in a 12 mm plate is too thin: keep Ø6.35.
* OI-2 blower curve: the 21.8 m³/h at 143 Pa point is from an assumed curve; R04 has 1.8× margin, so a blower 40 %
  weaker still passes. Measure on the bench.
* OI-3 bimetal DC rating at 5.2 A / 28 V: if none is rated, the bimetal switches the coil of a DC heater relay on the
  unit (same function).
* OI-4 rotary actuator torque at 1.5 bar(g) (0.3 N m assumed, 0.13 needed).
* Pins lapped to 0.10 ± 0.01 mm; plate flatness 0.02 mm over Ø100 (Carvera fly-cut) checked with a dial gauge.
* **Tine channel walls, root/neck cut end and fork edges (MCORE-266, 05 check).** On M02, measure against the plate
  datums:
  - the position of both walls of each tine channel (|x_p| 41.0 / 55.0, §9b);
  - the position of the root/neck cut end (y_p −42.0, §9c);
  - each assumed ±0.03 mm.

  On the ARM-WEE paddle, measure the tine edges and the root bar edge (y −44), each assumed ±0.05 mm.

  These are the assumed terms of the tolerance stack across the channels and along the heading
  (`platform/software/units/orchestrator/02-design/calcs/cur_channel_stack.py`; the SW-ORC twin needs 1.20 mm with
  1.25–1.35 mm at 2.0 mm nominal, `04-build/src/twin-native/bench/cur_whole_plan.md`). If any is larger, re-run the
  stack before the first hot hand-off.

## 11. Questions (recommended answers; Project Manager unless noted)

| # | Question | Recommendation | Who |
|---|---|---|---|
| Q1 | No 150 mm plate fits the CUR zone as drawn [A1]. Release the RCK corner **x < 260, y > 338** to CUR and move rack slot 5 (245, 385) → **(275, 225)** and slot 4 (325, 225) → **(355, 225)**? | **Yes.** All 6 cradles keep 80 mm pitch and pass ARM-INT's method; the CUR hand-off keeps ≥ 29 mm along its path; cradles ≥ 43 mm from hot surfaces (DR-06). Alternatives: shrink the plate to ≤ 115 mm (breaks R05 over Ø100 and R01, needs an ADR) or put it in the WET zone (SAF-HAZ-R05 forbids). PGM-REQ updates ICD-01 1.3 and the ARM-RCK/ARM-WEE placements (intake). Until then `assemble_cell` warns ARM-RCK ↔ CUR-HOT (zone placeholder) and ARM-WEE ↔ CUR-HOT (fork parked in the old slot 5). After MCORE-257 CUR moved to (860, 458) and ARM-RCK slots were updated; A3 now reads 100 mm (slot 5 fork, closest) [A3]. | PM, PGM-REQ, ARM-RCK |
| Q2 | ICD-01: the seat must be at z 160 for the arm (ARM-INT's own allocation), so the closed unit is 173 mm tall vs the CUR cap 150; the housing is 10 mm (actuator 5 mm) from the enclosure inner face vs ≥ 30 | **Raise the CUR cap to 180 and allow ≥ 4 mm at the left wall** (the open lid stays 4.5 mm inside the inner face; same as CTS-SPN Q3) | PM (PGM-REQ) |
| Q3 | WIO paths: ARM-INT's generic 130 mm retreat at the cassette (slot 1) and the prealigner reaches 10.5 / 7.4 mm of the CUR lid | **Size the WIO retreats to the seat**: cassette pick 110 mm (23.1 mm clear), prealigner 90 mm (28.0 mm). Alternative: cassette seats 20 mm higher (28.2 mm). ARM-INT and WIO-CAS/WIO-PAL confirm in their designs (intake) | PM, ARM-INT, WIO |
| Q4 | Sequencing on one plate: cure → soft bake takes 11.4 min (ADR-0021 H3 said 6.6: it missed the ≤ 60 °C pick) | **SW-ORC soft-bakes wafer N+1 before it cures wafer N** (changeover 2.9 min, off the critical path); keep R09 as written (purge after the cure, 2 min). Running the purge in the last 2 min of the cure would save 2 min but changes R09: not recommended for M2 | PM, SW-ORC |
| Q5 | The wafer sits 2.1 K (soft bake) / 2.6 K (cure) below the plate setpoint and spreads 1.3 K over Ø100 (channels) | **Recipes set the plate setpoint + offset; 05 calibrates the offset with a thermocouple bonded to a scrap wafer** (no purchase now; R05 stays a plate requirement) | PM, PRC-RCP |
| Q6 | Interface additions: ICD-06 lid/fans/purge resources, ICD-07 new lid valve V21 + 2 fan outputs + 2 reed inputs (adds to the IOB count, G-17) | **Accept; PGM-REQ folds them into ICD-06/07 with ELC-IOB** | PM (PGM-REQ) |
| Q7 | R08 says "printed housing"; the design uses a 5052 sheet housing (30 °C at 200 °C) because a printed housing must be ≥ 30 mm from the plate (DR-06) and does not fit | **Reword R08 to "housing outer surface ≤ 50 °C"** (target unchanged) | PM (PGM-REQ) |
| Q8 | Cost: ≈ $496 bought/sheet parts (ALLOWANCE) vs ADR-0021 H6's $60–130 for a hotplate; the jet cooling, double-wall housing and lid actuator were not in H6 | **PGM-BOM rolls it into "coat + wet + cure" after quotes;** owner decision only if the roll-up breaks SYS-022 | PM (PGM-BOM) |

### Decisions (Project Manager under owner delegation, 2026-12-14)

Design review **approved** (PR #53; owner item [MCORE-158](https://plane.raybello.com/voltpak/browse/MCORE-158/)
approved by the Project Manager and released). Every question answered as recommended:

| # | Decision | Follow-up |
|---|---|---|
| Q1 | **Accepted:** RCK corner x < 260, y > 338 released to CUR; rack slot 5 → (275, 225), slot 4 → (355, 225) | PGM-REQ intake [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/): ICD-01 1.3, ARM-RCK and ARM-WEE placements |
| Q2 | **Accepted:** CUR height cap 180 mm; ≥ 4 mm to the left enclosure wall, valid because the housing outer surface stays ≤ 50 °C (30 °C at a 200 °C plate) | [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/) (ICD-01 1.3, 1.5) |
| Q3 | **Accepted:** seat-sized retreats: WIO cassette 110 mm, prealigner 90 mm | ARM-INT / WIO intake [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/) |
| Q4 | **Accepted:** SW-ORC soft-bakes wafer N+1 before it cures wafer N. ADR-0021 H3/H5 corrected to 11.4 min by an amendment note (not a new decision) | [MCORE-161](https://plane.raybello.com/voltpak/browse/MCORE-161/); `00-program/decisions/ADR-0021-…md` amendment note |
| Q5 | **Accepted:** setpoint offsets calibrated in 05 with a thermocouple bonded to a scrap wafer | 05 test plan; [MCORE-161](https://plane.raybello.com/voltpak/browse/MCORE-161/) |
| Q6 | **Accepted:** PGM-REQ folds the lid/fans/purge resources, V21, fan outputs and reed inputs into ICD-06/07 with ELC-IOB | [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/) |
| Q7 | **Accepted:** R08 reads "housing outer surface ≤ 50 °C with the plate at 200 °C" (target unchanged) | plan.md 6.6.1 and `01-requirements/requirements.md` updated in this PR |
| Q8 | **Accepted:** PGM-BOM roll-up updated now: "Coat + wet + cure" from the CTS-SPN, WET-EXH and CUR-HOT design BOMs ($2 435 – $2 592 incl. a WET-BNC allowance); **one cell $10 826 – $13 512** vs SYS-022 $12 000 | `00-program/bom/calcs/rollup.py`, `cost-rollup.md`, plan.md 9 updated in this PR |
