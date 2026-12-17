# CTS-SPN · Spin coater — Design

Plane: [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN). Gate M2. Author agent:claude-cts-spn, 2026-12-14.
Requirements: `../01-requirements/requirements.md` (R01–R19).
Every number comes from `calcs/cts_calcs.py` → `calcs/cts_calcs_output.txt` (section letters in brackets, e.g. [B11]),
from `calcs/cts_arm_check.py` → `calcs/cts_arm_check_output.txt` [ARM], or from `cad/cts_cad.py` →
`cad/cts_cad_output.txt` [CAD]. Shared parameters: `calcs/cts_params.py`. Calcs result: **27/27 checks pass**.

Frame **Fc** (ADR-0018 local frame): origin on the spindle axis at the deck top, X/Y parallel to the bench frame, Z up.
Placement: Fc origin at bench **(535, 728, 186.18)** (`00-program/layout/placements.yaml`).

![Assembly, lid closed](img/cts-spn_assembly.png)

## 1. What changed around this unit

* **CTS-HOT is dropped** (owner decision 38, ADR-0021, plan v1.2 row 31, PR #49). CUR-HOT does the soft bake and the
  cure. The coater is the only unit in the CTS zone, so it can use the whole zone width x 330–620; the zone mass
  budget is 5 kg (ICD-01 1.3).
* **The arm reaches the coater only at x ≥ 510** (ARM-INT §3). With x ≥ 510 and a Ø154 bowl, the coater fills the
  zone from x 357 to 617 [A2].
* The bowl cannot meet the ICD-01 "≥ 30 mm inside the enclosure walls" rule: the zone is 200 deep, the band takes 40,
  30 more leaves 130 mm for a Ø154 bowl. The design keeps 5 mm to the back inner face (Q3) [A4].

## 2. Concept and alternatives

| Choice | Options considered | Decision and reason |
|---|---|---|
| Drive | direct drive under the chuck; belt drive with the motor beside the bowl | **Belt, 1:2 step-up (GT2 20 T spindle / 40 T motor).** The bowl, spindle and seal need the 120 mm under the seat, so a coaxial motor does not fit; at 1:1 the 42BLR83 has only 16 N mm left at 6000 rpm vs 48 needed [B14]. At 1:2 the motor runs ≤ 3000 rpm with a 7.1× torque margin [B11] and 96 % speed margin [B13] |
| Motor + controller | hobby sensored outrunner + VESC; industrial 24 V hall BLDC + driver | **StepperOnline 42BLR83-24-01 (24 V, 0.179 N m, 6200 rpm no-load, halls) + BLD-305S driver** (R06 "sensored BLDC + ESC"). $33 motor (listing); VESC low-speed PID is reported rough (vesc-project forum), and IOB closes the speed loop anyway on the spindle tach |
| Speed feedback | motor halls; spindle slot disc | **Spindle tach/index disc (35 slots + 1 solid) and an IR slot sensor.** Reads the spindle, so a broken belt cannot fake "0 rpm" for the lid lock (SF-04); 0.02–0.35 % period resolution [B19]; the solid slot is the index for R08 |
| Vacuum to the chuck | rotary union; hollow shaft + lip seal | **Hollow 316 shaft (Ø4 bore) + one PTFE lip seal at its lower end** in a seal block. One seal (≈ 30 N mm worst case) keeps the torque budget [B8]; a spare seal is in the BOM |
| Splash containment vs arm access | tall fixed bowl (paddle can't descend); dispense arm over an open bowl; **low bowl + lid with a skirt** | **Low PP bowl (rim 14 mm under the seat) + PP lid whose skirt drops 10 mm inside the bowl wall.** The paddle passes over the rim with 8 mm to spare at release [D3]; spin and dispense happen with the lid closed, which contains splash, gives a ≥ 4.5 m/s inward gap velocity [G6] and keeps FFU downflow off the wet film |
| Lid motion | hinge (swings into the PRS zone or the band); slide (skirt blocks it); **vertical lift** | **Guided twin-rod cylinder, 55 mm stroke, on the −X side.** Lid top raised 200.0 mm ≤ 200 cap [A6]; skirt 12.0 mm over the wafer at approach [D4]; 0 interference frames over the travel (lid GIF) |
| Nozzles | moving dispense arm | **Both nozzles fixed in the lid**: resist on the axis 7.5 mm over the wafer, EBR at r 45. No moving arm, dispense only with the lid closed (R11) |
| Dispense | syringe pump; dispense valve on the liquid | **Time-pressure from vented reservoirs** (V9 resist, V10 EBR: 3/2 air valves, nothing wetted), PVDF check valve (7 kPa crack) at each nozzle keeps the line primed and stops drips; reservoir level ≥ 41 mm under the nozzle tip [F6]. RSS volume error ±2.8 % vs ±5 % [F5] |

## 3. Placement and the arm (R07, R14)

![Bench layout](img/layout.png)

* Spindle at bench **(535, 728)**, seat at **z 125**, paddle heading **68°**, and a **60 mm retreat turned 4° toward
  +X** before the lift (Project Manager review Q1, 2026-12-14: ≥ 20 mm along the whole path). x ≥ 510 (ARM-INT);
  x ≤ 535 keeps the base inside x 620; y keeps the Ø154 bowl inside y 651–805.
* Footprint x 357–617, y 651–805 [A2, A3]; 10 mm to the PRS-MFR tray [A5]; lid closed 145 mm, raised 200.0 mm above the
  deck (55 mm stroke, nozzle tubes in grooves) [A6]. The −X side (chem tray, motor, cylinder) stays ≤ 126 mm high
  except the cylinder column.
* **ARM-INT check [ARM]** (`calcs/cts_arm_check.py`, the ARM-INT model on main, every station, every body):
  * **The coater hand-off meets every ARM-INT rule along its whole path**, checked every 2 mm with continuous IK:
    approach, release, retreat and lift. Worst point at 54 mm into the retreat: **20.5 mm** to the WET arm-side wall
    (rule ≥ 20), joint margin 15.0° (≥ 10), σ_min 0.140 (≥ 0.10), 107.8 mm to the own station, 166 mm to the walls.
  * The first design (525, 728, 120, heading 70°, straight retreat) reached only **12.0 mm**, and ARM-INT's own
    allocation (510, 775, 120, straight 130 mm retreat) **goes 8.4 mm into the WET wall** mid-path; ARM-INT's end-point
    check cannot see either.
  * How the margin was found: scans over seat x 510–545, y 728–733, z 120–135, heading 64–72°, retreat turn 0–8° and
    length 58–60 mm. Every configuration with a straight retreat stays below 20 mm, or gives up joint margin
    (headings 69–72° drop under 10° at the approach); headings 75–115° have no IK (J5). Turning the retreat 4° toward
    +X (away from the wall) and raising the seat 5 mm gives the 20.5 mm. The neighbouring variants plateau at
    20.1–20.7 mm, so this is the most the coater alone can give: **the margin over the rule is 0.5 mm.** More margin
    would need another station to move (WET wall at x ≤ 285: + about 6 mm, ARM-INT/WET-EXH scope).
  * The 4° turn moves the tines 4.2 mm sideways during the retreat; the tine–chuck gap stays 8.8 mm [D9b]. It also
    moves the −x tine tip toward the wafer edge: with the ARM-WEE full-round tips (y +28, R5, PR #61) the tip is
    **2.25 mm outside the wafer** when the paddle lifts [D7]. A square tip at y +30 (the earlier assumption) would sit
    1.0 mm inside the wafer outline and catch its edge on the lift, so the round tips are required by this path.
* **3D hand-off cycle check** (`img/render_handoff_3d.py`, 2026-12-15): the CTS-SPN CAD export, the ARM-WEE fork as
  designed (`ARM-WEE_handoff.step`) and the wafer, through the whole cycle (lid opens 55 mm, place on the checked path,
  retreat, lid closes and locks, short spin, stop and index, lid opens, pick, lid closes): 1188 samples (≤ 1 mm of
  motion each, 0.25 mm at the seat), exact distances (OpenCascade BRepExtrema) between every moving body (fork, wafer,
  lid, nozzle tubes, lid arm and rods) and every other body. **0 collisions, 0 samples below a rule.** Minima:

  | Pair | Minimum | Rule | Where |
  |---|---|---|---|
  | fork ↔ chuck M05 | 11.3 mm | ≥ 2.28 [D9] | 26 mm into the turned retreat (8.8 mm [D9b] is the lateral bound) |
  | fork ↔ bowl M06 | 8.0 mm | ≥ 2 (ICD-03 3.4) | release and retreat, tines over the rim [D3] |
  | fork ↔ other CTS body | 4.55 mm | ≥ 2 (ICD-03 3.4) | BLDC motor C01 (top z 126, 1 mm above the seat) beside the paddle, 11 mm into the retreat |
  | fork, carried wafer ↔ raised lid | 12.0 mm | ≥ 10 [D4] | wafer under the skirt at Z_s + A |
  | seated wafer ↔ fork | 2.25 mm at the lift | > 0 | round tip at the wafer edge [D7]; 3 mm under the wafer at release depth |
  | seated wafer ↔ closing lid | 5.5 mm | > 0 | EBR nozzle tip |
  | lid ↔ bowl | 2.0 mm | > 0 | skirt inside the bowl wall (radial) |

  Arm-link clearances are not in this scene; `calcs/cts_arm_check.py` checks them along the same path (above).
  * **Every other hand-off passes ARM-INT's end-point method** with the coater in place (lid closed): 22 targets
    (cassette, prealigner, WET, CUR, PRS chuck and dock, 6 rack slots, 6 feeders, up-camera, 2 trays).
  * Path check of ARM-INT's own sequences: 21 of 22 pass. **WET spin-etch fails on joint margin (9.5° vs 10° at 95 mm
    into its 130 mm retreat).** That is ARM-INT's own pose: the result is identical with no coater in the scene. The
    coater keeps **20.2 mm** from that path (its closed lid is the nearest body there). Added to the ARM-INT intake.

![Q1: arm clearance to the WET wall along the coater hand-off path](img/q1_wet_clearance.png)

![Hand-off section and paddle over the chuck](img/handoff.png)

![Hand-off cycle in 3D: lid opens, place, retreat, lid closes and locks, spin, lid opens, pick, lid closes; exact clearance and its pair per frame](img/handoff.gif)

![Clearance vs time for every pair group over the hand-off cycle, with the rule lines](img/handoff_clearance.png)

## 3a. Layout E: the coater in the front strip (ADR-0023, in effect; placement PR [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

The owner accepted layout E on 2026-12-16 (ADR-0023, study `00-program/layout/cts-spn-study.md`,
[MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)). §3 above is the design as reviewed at (535, 728);
the placement now is:

* **Spindle and hand-off (528, 140), Z_s 125, the coater turned −90° on the deck grid, paddle heading −22°.** In the
  coater's own frame the approach, the 140 mm entry under the raised lid, the release and the 60 mm retreat turned 4°
  away from the drive motor are those of §3. Base plate x 451–605, y 58–318; L1 (512.5, 287.5), L2 (512.5, 87.5) and
  the 3 × M6 clamps (462.5, 212.5), (462.5, 62.5), (587.5, 62.5) are rev B grid holes. **No part changes.**
* **Strict SW-ORC twin, real ARM-WEE fork, no allowance** (`00-program/layout/calcs/cts_spn_study/placement_check.py`):

  | Pair class | Clearance / rule (mm) | Pair |
  |---|---|---|
  | arm self | **6.5 / 5** | link5 / fork |
  | own station, raised lid (F3) | **11.2 / 10** | fork → M07 lid |
  | own station | **3.6 / 3** | fork → C01 motor |
  | other stations | **22.5 / 20** | fork → PRS-T2P envelope |
  | structure | **48.4 / 30** | tines → door R hinge frame |
  | walls / joint margin | 50.4 / 30; 27.7° / 10° | |

  The F3 lid pair passes with the real fork, so the lid stroke stays 55 mm (the 58–60 mm fallback is not used).
* **Deviations (owner-accepted, ICD-01 §1.5):** base plate 28.0 mm to the front door inner face (30); chemistry tray
  82 mm to the arm axis (100). Conditions: SF-02 → WET PERMIT → V9/V10 chain; capture margin ≥ 6.1× (study §11);
  gaps [MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/) (SW-ORC) and
  [MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/) (WET-EXH).
* **Exhaust and harness:** deck Ø40 at (578, 160), hole-sawn at install; harness slot (400, 150) (FRM-BAS, before
  ORD-017); hose CTS-C13 0.6 → 1.3 m (`04-build/bom-changes.csv`).
* **Cost:** BOM $863 → **$868 (+$5, hose)**; CTS-SPN has no separate allocation line (designed unit in the "coat + wet +
  cure" line, `cost-allocations.md`); projected cell $20,832 → $20,837.
* **Carvera-milled parts:** unchanged (same parts, same stock, setups and machine time; `00-program/bom/carvera-rev1.md`).

![Deck before / after (top, iso)](../04-build/img/layout_E_deck.png)
![CTS place and pick poses, RCK slot 3](../04-build/img/layout_E_handoff_poses.png)
![CTS place and pick on the strict twin](../04-build/img/cts_spn_E_handoff.gif)

## 4. Chosen design

| Part | Description | Route |
|---|---|---|
| M01 base plate | 6061, 260 × 154 × 6 + 3 pads 1 mm proud; L1 Ø8 H7 at Fc (−147.5, −15.5), L2 slot at (52.5, −15.5) (200 mm apart, grid holes); 3 × M6 clamps at (−72.5, −65.5), (77.5, −65.5), (77.5, 59.5), all reachable from above | Carvera |
| M02 drive plate | 6061 6 mm at z 37–43, carries the bearing housing and the motor (slotted ±4 mm for belt tension) | Carvera |
| M03 bearing housing | 6061, Ø40 tube + Ø60 flange, z 43–103, two 61800-2Z bearings 53 mm apart | Carvera |
| J01 spindle shaft | 316, Ø10 g6, Ø4 bore, flange Ø24 × 4 under the chuck, z 9–113 | JLCPCB CNC turning |
| M05 vacuum chuck | PEEK Ø60 × 12, seat at **z 125**, 2 ring + 4 radial grooves inside r 26, skirt Ø56/52 over the bowl collar (labyrinth) | Carvera |
| M04 seal block + C06 | 6061 block, PTFE lip seal on the polished shaft end, M5 port → V8 line | Carvera |
| M09 tach disc + C14 | Ø50 × 1.5, 35 slots + 1 solid (index), IR 940 nm slot sensor | Carvera |
| Drive | 42BLR83 motor shaft-down at Fc (−100, −40); GT2 40 T → 20 T, 280 mm belt [B18]; belt guard S02 | COTS / SendCutSend |
| M06 bowl | PP, Ø154/146, rim **z 111** (Z_s − 14), floor z 60–66 sloped 2° to the drain, collar Ø50 to z 105, exhaust Ø32 at Fc (−20, 50), drain Ø8 at (50, −20); on 3 standoffs | Carvera |
| M07 lid | PP, top Ø152 × 4 with its underside at z 137 and 2 mm grooves for the tubes, skirt Ø142/136 down to **z 102.5** (2 mm radial gap to the bowl wall, 8.5 mm overlap), resist nozzle tip z 133, EBR nozzle at r 45 aimed outward | Carvera |
| Lid actuator | guided twin-rod cylinder 2 × Ø10 × 55 at Fc (−100, 45), lid arm M08; 5/2 valve V20 (lid **down** when de-energised), 1.5 bar(g) regulator, meter-out flow controls (≈ 50 mm/s) | COTS |
| Lock + switch | 24 V solenoid bolt, spring-extended (locked unpowered), engaging the lid arm plate; coded non-contact lid switch | COTS |
| Chemistry | M10 HDPE tray (185 ml) with the 30 cc amber resist barrel and the 50 ml EBR bottle; M11 PP cup (103 ml) with the 60 ml waste bottle + level switch under the drain | Carvera / COTS |
| Driver | BLD-305S under the deck at the CTS pass-through (in the ELC enclosure: fire enclosure) | COTS |

Parts and sizes: `bom.csv` (39 lines, **≈ $885** with listings and estimates [I4]). Mass: made parts 1.61 kg
(CAD) + bought ≈ 1.34 kg = **2.97 kg** ≤ 5 kg [I3]. Exports: `cad/export/CTS-SPN.step` + `.glb` (lid closed);
`cad/CTS-SPN_lid-open.step` (lid raised, reference wafer).

![Lid raised with a wafer on the chuck](img/cts-spn_lid_open.png)

Made parts (shared renderer, iso / front / top with size and volume): chuck M05, bowl M06, lid M07, shaft J01.

![M05 chuck](img/part_M05.png)
![M06 bowl](img/part_M06.png)
![M07 lid](img/part_M07.png)
![J01 shaft](img/part_J01.png)

The coater in the cell (`tools/assemble_cell.py`):

![Cell context](img/cell_context.png)

![Lid travel 55 mm, 0 interference frames](img/cts-spn_lid_travel.gif)

### 4.1 Control and interlocks (R09, R10, R11, SF-04, SF-09)
```
 24 V motion rail (ELC-PWR K1/K2, Cat 0) ──► vacuum switch S-VAC (closed ≥ 45 kPa) ──► lid switch (closed+locked) ──► IOB EN out ──► driver EN
 driver: speed input ◄── IOB spin PWM (ELC-IOB-R03);  spindle tach/index ──► IOB tach input (closed loop, FW-IO-R03)
 lock coil ◄── IOB lock output  AND  hardware zero-speed (no tach edge for 0.5 s, retriggerable monostable on ELC-IOB)  AND  driver EN off
 V9 / V10 coils ◄── WET valve rail (WET PERMIT: extraction proven) ──► lid switch (closed) ──► IOB valve outputs
 V8 (chuck vacuum): 3/2, chuck ON VACUUM when de-energised, check valve + Ø0.3 restrictor upstream (ICD-07 7.5 pattern)
 V20 (lid): 5/2, lid DOWN when de-energised; air loss leaves the lid down under its own weight
```
* No spin without vacuum, in hardware [C1, C2]; after a trip the chuck keeps vacuum 4.7× longer than the 0.74 s coast
  [B21, C8, C9].
* The lid cannot open while the spindle turns: the lock needs the spindle-side zero speed, so a broken belt or a
  stuck driver still keeps it locked. Lid open removes the drive enable and the dispense valve power in hardware.
* Fail states: power loss → lid stays down and locked, chuck on vacuum, valves vented (reservoirs depressurised);
  air loss → lid stays down (weight 1.7 N), dispense stops.

### 4.2 Default recipe (R19, owner PRC-RCP)
Dispense 2 ml static at the centre (lid closed) → 500 rpm 5 s → ramp 3000 rpm/s to **4640 rpm** 30 s (1.3 µm per the
S1813 curve [B2]) → 1000 rpm, EBR 0.5 ml → 2000 rpm 10 s dry → controlled stop → index → lid up. **104 s** from arm
arrival to departure [J2] (R18 ≤ 120 s). Soft bake follows on CUR-HOT.

## 5. Requirement trace

| Req | How it is met | Evidence |
|---|---|---|
| CTS-SPN-R01 speed | 300–6000 rpm at ≤ 3000 motor rpm; ramp needs 12.8 N mm, peak motor torque 25 N mm vs 179 rated (7.1×) [B9–B11]; 96 % speed margin [B13]; closed loop on the spindle tach, period resolution ≤ 0.35 % per slot, averaged over a revolution [B19]; multi-step = recipe steps (R19) | A now, T in 05 |
| CTS-SPN-R02 chuck | PEEK Ø60 (DR-04, ICD-03); runout: bearings ISO P0 (10 µm), seat skimmed on the assembled spindle, 48 mm bearing span, first mode 2.8 kHz [E4] → ≤ 0.05 mm by T; vacuum switch in the enable (4.1) | T in 05 |
| CTS-SPN-R03 bowl | PP bowl with drain and Ø32 exhaust; lid interlocked (4.1); no splash: lid skirt overlaps the bowl wall 10 mm with 4.5 m/s inward air [G6] | T in 05 (dye test) |
| CTS-SPN-R04 dispense | time-pressure, ±2.8 % RSS [F5]; centre nozzle 7.5 mm over the wafer; EBR nozzle at r 45; EBR PGMEA-based, 50 ml reservoir (SAF-HAZ inventory) | T (gravimetric) in 05 |
| CTS-SPN-R05 uniformity | 4640 rpm inside the 3500–5500 best-uniformity band; ±1 % speed → ±0.48 % thickness [B3]; closed lid keeps FFU downflow off the film | T in 05 (needs a thickness method, Q8) |
| CTS-SPN-R06 motor | sensored BLDC + driver; tach to IOB from the spindle disc | I |
| CTS-SPN-R07 hand-off | seat 14 mm proud of the rim [D2], tines 8 mm over the rim at release [D3], raised skirt 12.0 mm over the wafer [D4], tine–chuck gap 13 mm, 8.8 mm after the 4° retreat [D9, D9b] (exact 3D minimum 11.3 mm, hand-off GIF), round tine tips 2.25 mm outside the wafer edge at the lift point after the 60 mm turned retreat [D7]; every ARM-INT rule met along the whole path, 20.5 mm to the WET wall (Q1 closed) [ARM] | A, D in 05 |
| CTS-SPN-R08 orientation | index stop from 60 rpm creep, error ≈ 3.7° [B22] vs ±15° allowed; window to the root pad ±156° [D12, D13] | T in 05 |
| CTS-SPN-R09 lid | 4.1; closing force 21.5 N ≤ 75 N [E12], 0.2 mJ [E13]; fail-closed, fail-locked | T (SAF-HAZ IT-04) |
| CTS-SPN-R10 vacuum/trip | 4.1; SF 3.4 at the 45 kPa switch point with the wafer 1.5 mm off centre [C2]; vacuum outlasts the coast 4.7× [C9] | T |
| CTS-SPN-R11 vapour | 15 m³/h → 3.7 % LEL at the modelled rate, 11 % at 3× [G2]; bounding "all in 30 s" 35 % LEL [G5] is why V9/V10 sit on the WET PERMIT rail and behind the lid switch | A, T (anemometer) |
| CTS-SPN-R12 chemicals | DR-05 wetted parts: PP bowl/lid, PEEK chuck, PFA lines, PVDF check valves, HDPE tray; 30 / 50 / 60 ml; tray 185 ml and cup 103 ml ≥ 110 % | I |
| CTS-SPN-R13 light | IR 940 nm sensor; opaque PP lid; amber barrel; no LEDs on the unit | I |
| CTS-SPN-R14 envelope | [A2–A6]; ICD-01 type P mount; 2.97 kg ≤ 5 kg [I3]; back-wall gap 5 mm (Q3, accepted) | I |
| CTS-SPN-R15 utilities | block lines V8, V9, V10, V20 (2 lines); 42 W peak, 31 W at 6000 rpm on the 24 V motion rail [H2, H3] | T |
| CTS-SPN-R16 rotating parts | largest fragment 0.43 J vs 1.0 J shear-plug of skirt + bowl (2.3×) [E8–E10], second barrier 4 mm PC doors; PEEK chuck SF 487, wafer SF 106, shaft SF 36 [E1–E3]; belt guarded | A, T (deliberate break) |
| CTS-SPN-R17 compliance | section 9 | A, I |
| CTS-SPN-R18 cycle | 104 s [J2] | D |
| CTS-SPN-R19 interface | section 8 | T |

## 6. Interfaces
* **ICD-01:** type P mount on grid holes (M01); footprint and height [A]; **deviations:** back-wall gap 5 mm (Q3), a
  second deck pass-through Ø40 for the exhaust at bench (515, 778) next to the 60 × 25 harness slot (Q4).
* **ICD-03:** spin chuck Ø60, seat z 125, A = 20 (Q7, accepted), insertion heading 68°, release, then a 60 mm retreat
  turned 4° toward deck +X and the lift (§3); flat orientation "any" on the chuck, returned within ±15° by the index.
* **ICD-06:** `spin/0` stays; add `spin/0/lid` (open/close/state), `spin/0/index` (run/state), dispense steps
  `valve/V9|V10/pulse_ms` and `spin/0/recipe` (list of rpm, ramp, time, dispense) (Q6).
* **ICD-07:** V8 hold-on-de-energise + check valve (SAF-HAZ M-10, recorded here); V9/V10 are air valves on the WET valve
  rail; **new V20** lid valve; S7 coater vacuum + a mechanical switch; coater exhaust branch 15 m³/h (Q4, Q6).
* **ELC-IOB:** spin PWM + tach, lock output, zero-speed AND, inputs lid / level / bolt; **FW-IO:** closed loop on the
  spindle tach, index stop, ramp tables.

## 7. Calculations
`calcs/cts_calcs.py` (A–J) and `calcs/cts_arm_check.py` (uses the ARM-INT calcs folder on main, PR #34). Sources per input are in the code comments: S1813 curve (UCR Nanofab procedure quoting the
manufacturer), S1800 G2 data sheet (uniformity band), PGMEA LEL 1.3 % (OSHA chemical data 820, Sigma-Aldrich SDS),
vapour pressure 3.37 hPa (Sigma-Aldrich SDS), EPA RMP evaporation equation (as SAF-HAZ calc 3), StepperOnline motor
page, SKF bearing data (UNVERIFIED), ASTM A276 316, Victrex PEEK. **Assumptions to close in 04-build:** motor rotor
inertia and mass (OI-2), lip-seal friction and leak (OI-3), driver features (OI-1), S1813 viscosity, Si-on-PEEK friction 0.2.

## 8. Software and firmware hooks
FW-IO closes the speed loop on the spindle tach (period measurement) and runs ramp tables; IOB refuses spin without
vacuum (`E_NOVAC`) and without lid closed+locked (`E_INTERLOCK`); the index stop creeps at 60 rpm and brakes on the
index edge + offset; SW-ORC sequences hand-off → lid → recipe → index → lid → pick, never opens V9/V10 without WET
PERMIT, and (Q5) runs no PRS fine step while the coater exceeds 1000 rpm (2.96 N imbalance at 100 Hz [E6]).

## 9. Safety and IEC/UL 61010-1 compliance (R16, R17; ADR-0020 path: 61010-1 + -2-081)

| Clause | Hazard | Measure and number | Verification |
|---|---|---|---|
| 6 (6.3) electric shock | — | only 24 V DC on the unit (≤ 60 V DC ES1/SELV limit) [H7]; driver under the deck in the ELC enclosure | I |
| 7.3 moving parts | spinning chuck, belt, lid | lid locked until spindle 0 rpm + drive off (SF-04, PLr c); belt guard; lid closing force 21.5 N ≤ 75 N, 0.2 mJ [E12, E13] | T: SAF-HAZ IT-04 |
| 7.7 expelled parts | wafer breaks at 6000 rpm | 2.37 J total, largest fragment 0.43 J vs 1.0 J (skirt + bowl) [E7–E10]; second barrier 4 mm solid PC doors | T: deliberate break at 6000 rpm, lid closed |
| 8 mechanical resistance | — | lid lock bolt 2.8 MPa even at a full 5 bar valve fault [E14] | A |
| 9.3 fire enclosure | driver, motor | driver inside the ELC metal enclosure; motor and sensors 24 V, outside the bowl vapour space (below the floor, behind the collar labyrinth) | I |
| 10.1 surface temperature | motor case, seal block | no heater in the unit; seal friction ≤ 19 W into an aluminium block [H5]; measure at the M3 run | T |
| 11.3 spillage | resist, EBR, waste | HDPE tray 185 ml, PP cup 103 ml (≥ 110 %); lid closed during dispense | I |
| 13.1 / 61010-2-081 | solvent vapour | 15 m³/h exhaust, ≤ 11 % LEL at 3× the modelled evaporation [G2]; dispense only with WET PERMIT + lid closed | A, T |
| 16 misuse | lid opened by hand while spinning | spring lock holds 79 N, unlocked only at 0 rpm [E14] | T |

Safety margins in one place: torque 7.1× [B11], speed 1.96× [B13], hold-down 3.4× (DR-03 worst) / 6.5× [C2],
vacuum vs coast 4.7× [C9], chuck stress 487× [E1], wafer stress 106× [E2], shaft 36× [E3], first mode 28× the
spin frequency [E4], fragment containment 2.3× [E10], LEL 25 % / 11 % = 2.3× at 3× evaporation [G2], dispense
tolerance 5 / 2.8 = 1.8× [F5], mass 5 / 2.97 = 1.7× [I3], arm to WET wall 20.5 / 20 mm along the path [ARM].

## 10. Risks and open items for 04-build
* OI-1 BLD-305S manual: confirm hall input, brake input, speed-pulse output, 0–5 V / PWM speed input, size. Fallback:
  BLD-510B (StepperOnline, 12–48 V).
* OI-2 motor rotor inertia and mass (not on the listing): the torque margin is large enough that a 5× error still passes.
* OI-3 lip seal: measure friction torque and leak at 6000 rpm on the bench before the bowl goes on.
* R05 needs a film-thickness method (Q8).

## 11. Questions and decisions (Project Manager review under owner delegation, 2026-12-14)

| # | Question | Recommendation → decision | Who |
|---|---|---|---|
| Q1 | The 60 mm paddle retreat brings the arm elbow to 12 mm of the WET arm-side wall (rule ≥ 20 mm); ARM-INT's own allocation goes 8 mm *into* it on the same path | **Accept 12 mm as a taught corridor at ≤ 20 mm/s** (Cat 1 stop distance 1.1 mm at 20 mm/s, ARM-INT F1, so the margin is > 10× the stop distance), and ask ARM-INT to path-check every hand-off (intake). Alternative: WET wall at x ≤ 285 (18 mm) → **Not accepted:** restore ≥ 20 mm along the whole path. **Done:** seat (535, 728, 125), heading 68°, retreat turned 4° → 20.5 mm (§3) | PM |
| Q2 | The coater returns the flat within ±15° (enough for the paddle pads), not the ±0.5° SW-VIS needs at the PRS | **Re-prealign at WIO-PAL after the CUR-HOT bake** (≈ 40 s per wafer, no hardware). Alternative: spindle encoder + servo drive (≈ +$80 and firmware) → **Accepted.** | PM |
| Q3 | The bowl comes to 5 mm of the enclosure back inner face; ICD-01 1.5 asks ≥ 30 mm | **Allow ≥ 5 mm for CTS** (no moving part at the wall; the lid stays inside y 804); PGM-REQ amends ICD-01 1.5 → **Accepted** (ICD-01 change in the PGM-REQ intake). | PM (PGM-REQ) |
| Q4 | The coater needs a 15 m³/h solvent exhaust; ICD-07 has only the wet exhaust, and the FFU supplies 32–97 m³/h | **A 15 m³/h branch into the WET-EXH extraction, under the deck through a second Ø40 pass-through, set by a fixed orifice; FRM-ENC includes it in the +2–5 Pa balance.** Intake to WET-EXH, FRM-ENC, FRM-BAS → **Accepted** (ICD-07 change in the PGM-REQ intake). | PM |
| Q5 | 2.96 N imbalance at 100 Hz while spinning | **SW-ORC: no PRS fine step while the coater spins above 1000 rpm** (≈ 45 s per wafer) → **Accepted.** | PM |
| Q6 | ICD-06/07 additions: V20 lid valve, lock output, zero-speed AND, a second signal connector for CTS, V9/V10 on the WET valve rail, V8 hold-on-de-energise | **Accept; PGM-REQ folds them into ICD-06/07** (they also add to the IOB count conflict G-17) → **Accepted** (ICD-06/07 changes in the PGM-REQ intake). | PM (PGM-REQ) |
| Q7 | ICD-03 lists A = 40 for CTS as a proposal | **A = 20 mm** (the raised lid must stay under the 200 mm cap; the rim is 14 mm below the seat) → **Accepted** (ICD-03 change in the PGM-REQ intake). | PM |
| Q8 | R05 (1.3 µm ±3 %) needs a thickness measurement | **Decide at 05:** a spectral reflectometer (USB spectrometer + reflection probe) or a lab measurement of 2 coated wafers. Either one is a purchase for the owner then; nothing to buy now → **Accepted.** | PM, later owner |
| Q9 | The Plane item text says the coater is "also used as the spin-rinse-dry after wet steps" | **No:** WET-BNC-R04 does rinse/dry; keeping water and etchants out of this bowl keeps its waste in the solvent stream (SAF-HAZ-R08) → **Accepted.** | PM |
| Q10 | Cost ≈ $885 (estimates) against the plan 9 "coat + wet + cure" line of $840–1470 (ADR-0021) shared with WET-BNC, WET-EXH and CUR-HOT | **PGM-BOM rolls it up after quotes;** the $185 of valves and regulators may already sit in the PGM-BOM utilities line. Not an owner decision unless the roll-up breaks SYS-022 → **Accepted.** | PM (PGM-BOM) |
