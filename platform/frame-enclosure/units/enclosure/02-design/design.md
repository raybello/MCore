# FRM-ENC · Enclosure, doors, interlocks, fan filter — Design

## Review revision · 25 December 2026

**Use the [frame build guide](../../enclosure/04-build/frame-guide.md) for this revision.** Reason recorded as “owner decision, 2026-12-25: no 4040, 2020 only”. Use the [qualification record](../../base-frame/04-build/calcs/qualification.md) for section acceptance, key fits, loading and the build-stage tests.

Retain the cage geometry, interlocks and 38 anchors. Use indexed carriers at ≤70 mm pitch and removable PC diaphragms with external 5052 shear facings. The opaque rear, left, fixed right front and roof fields preserve the clear door windows. FRM-ENC-R20 limits lateral movement to 0.80 mm with no reaction at the locks. R11 now includes 2 kg from the base for the carriers and skins. Fit captive spreading bars in both facing slots at every band fixing. Order 21 metre bars including one spare separately from the base. BOM CA$3,639.42 vs rounded current allocation CA$3,640.00 (cost-allocations.md), excluding the program spare. The revised allocation is CA$617.40 above the previous design. **Owner question** Can combined panel and amber film quotes recover the increase before purchase? No savings assumed.

## Earlier design record

The original frame sections, deck files, support hardware, pocket drawings and prices below are historical. Do not cut from them.

Plane: [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC). Requirements: `../01-requirements/requirements.md`.
Parameters: `calcs/enc_params.py` (every dimension, one file). Calcs: `calcs/enc_calcs.py` → `calcs/enc_calcs_output.txt`
("calc X" below). Arm check: `calcs/enc_arm_check.py` → `calcs/enc_arm_check_output.txt` (calc R). CAD:
`cad/enc_cad.py` → `cad/export/FRM-ENC.step` + `.glb` (ADR-0018; unit frame = bench frame, placement [0, 0, 0]).
BOM: `bom.csv`. Images: `img/`. How to re-run: `calcs/README.md`, `cad/README.md`.

![Cutaway with context](img/cutaway_context.png)

*Cutaway (roof, front doors, front-left wall and front skirt hidden). Enclosure parts: 2020 cage on the deck band,
4.5 mm solid PC (amber) on the doors, wet side and the lower back behind the spinners, 6 mm two-wall PC elsewhere,
H13 FFU over the PRS, CUR plume canopy with its roof relief vent (top left), wet sealing frame at x = 40, under-deck
skirt. Context envelopes (not FRM-ENC parts): deck, WET-EXH sub-enclosure, CUR-HOT (red), CTS-SPN, PRS (dark).*

## 1. Concept and why
| Decision | Chosen | Rejected and why |
|---|---|---|
| Cage | **2020 B-type slot 6** on the 40 mm band, rails centred on the band-hole line (x/y 10–30 from each edge), panels **outside** the cage | 4040 cage: +8 kg (1.74 vs 0.50 kg/m), not needed for 5 Pa and a 2.8 kg FFU (calc E4). Panels inside the cage: the inner faces would move 6 mm inward and the panels would need clips on the arm side |
| Doors | 2 front doors split at x 500, **20 × 20 × 1.5 square-tube frames** + 4.5 mm PC outside, hinged on the post outer edges, opening outward to 105° | 2020 door frames: +0.93 kg (calc M). Frameless 4.5 mm doors: too floppy at 767 × 472 (ADR-0017 ENC-4) |
| Guard locking (R02, ADR-0019) | **Pilz PSENmlock mini**: RFID-coded safety locking device, guard locking up to PL d Cat 3, F_Zh 1950 N, one per front door on the header, $340 (same part PGM-BOM priced in PR #55) | Schmersal AZM40 (PL e, F_Zh 2000 N): $768 each, $856 more for the pair, which puts FRM-ENC over its $2,066 allocation; R02 asks for PL d. Omron D4NL tongue lock + separate coded sensor: low coding level (ISO 14119 type 2), more wiring |
| FFU (R03) | **Own build to the ADR-0017 cap**: H13 mini-pleat 305 × 305 × 69 in the roof opening, 5052 plenum, 2 × 120 × 38 mm 24 V PWM fans, **closed loop on a Sensirion SDP810 cell Δp** | Bought 300 × 300 FFU: 230 V, 6–8 kg, over the 3.5 kg cap and DR-10 (mass study ENC-5). Open-loop speed: the cell pressure then depends on the unknown leakage (calc A6: 0.7–8.4 Pa over 0.1–0.3 m/s) |
| FFU position | over the **PRS** (centre (790, 575)): supply air reaches the precision zone first, hotplate downstream (risk R16 mitigation) | over the arm: the PRS then breathes air that has passed the arm and the hotplate |
| Cell relief (R03, R18) | a **designed Ø100 relief vent with a gravity backdraft flap in the roof over the CUR hotplate**, inside a ceiling canopy | relying on gap leakage only: the pressure would depend on build quality; with the flap the cell cannot back-flow unfiltered air through the vent when the WET shutter opens |
| Thermal partition (R08) | **ceiling canopy + relief vent over the hotplate** (removes the plume), **sealed deck + vented skirt** for the PSUs/PC, FFU over the PRS | a full-height wall at the PRS zone edge (x 620): the arm crosses that plane at z 223–674 mm over y 197–498 for the PRS and FDR hand-offs, so it would need a 0.17 m² portal (§6) |
| Deck holes (ICD-10 10-1) | **aluminium foil tape on the deck underside** over the grid-hole rows; a station bolt simply pierces it | snap plugs: none fit a 6.35 mm plate in Ø5; open holes leak 142 m³/h at 3.5 Pa, more than the FFU can supply (calc A4) |
| Noise (R09) | **under-deck skirt** of 6 mm two-wall PC with louvres; dBA allocation in calc C | absorbing lining around the pump: the pump is not chosen yet (MCORE-132); the skirt also closes the under-deck for touch and dust and carries the WET cabinet and air openings |

## 2. Layout (bench frame, mm; deck top z 186.18)
| Item | Position | Source |
|---|---|---|
| Cage rails | x/y 10–30 from each deck edge (centred on the band holes at 20 mm inset); bottom rails z 189.2–209.2 on a 3 mm gasket; top rails z 960–980 | ICD-10 §10.2; `enc_params.py` |
| Inner faces | **x 30 / 970, y 30 / 820**; roof panel underside **z 980 = 793.8 above the deck** | ARM-INT allocation 40 / 960 / 40 / 810 and 794 (R10) |
| Panel outer faces | sides/back/roof x 4, x 996, y 846; doors y 5.5; hinge knuckles y ≥ 0 | R07 |
| Posts | 4 corners, front centre x 490–510, back x 630–650, wet-door jambs y 532–552 and 808–828 | `enc_params.POSTS` |
| Front doors | L x 32–488, R x 512–968 (frames), PC 767 × 472 × 4.5; z 211–958; hinge axes (10, 4) and (990, 4) | §5 |
| Guard locks | PSENmlock mini on the header inner face (envelope 119.5 × 40 × 20, UNVERIFIED), x 365–484.5 (L) and 515.5–635 (R), y 30–50, z 920–960 | §5 |
| Wet side (x = 0) | lower fixed 4.5 mm PC y 542–818, deck…deck + 155 with Ø112 at (y 730, deck + 85) and 2 × Ø22 at (y 600 / 630, deck + 40); **wet door** 4.5 mm PC y 542–818, deck + 155…410 with the 200 × 180 grille (y 580–780, deck + 200…380), hinged at y 820, RSS16-class coded switch on the front jamb | WET-EXH design §2, §13; R16 |
| Wet sealing frame | HDPE 9.53 mm, x 30.5–**40.0**, y 532–828, deck…deck + 420, aperture = collar aperture y 572–788, deck + 20…380 | WET-EXH Q4; R16 |
| Back lower panel | 4.5 mm solid PC x 4–640, deck…deck + 310 (behind WET and CTS) | R12 |
| FFU | filter x 637.5–942.5, y 422.5–727.5, z 960–1029 on four 2020 cross rails; plenum to 1079; guard + G4 pad to **1082** | R03, SYS-001 |
| CUR canopy | 5052 1 mm, x 60–220, y 420–550, from **deck + 640** (bench 826.2) to the roof; Ø100 relief vent + flap at (140, 485) | R08; calc R §H |
| Sensors (R04) | T1/T2 TMP117 on the PRS-MFR tray edges (628 / 952, 640, deck + 110); RH/T SHT45 on the back top rail (500, 800); T3 room reference at the FFU intake | §7 |
| Skirt | 6 mm two-wall, planes x 4/996, y 4/846, bench z 3–139.8; openings: WET cabinet door (left, y 564–801, z 2–121), air/mains/data (right, y 680–760), PSU intake louvre (front, x 70–230), outlet (back) | R09, R16; ICD-10 §10.6 |

![Assembly](img/assembly.png)

*Assembly as exported (`cad/export/FRM-ENC.step`, 75 named parts, bench frame): bounding box x 0.5–996, y 0.5–846,
z 3–1082 (`cad/enc_cad_output.txt`).*

## 3. Frame interface (ICD-10)
### 3.1 Band and bolts (§10.2)
The four bottom rails sit on a closed-cell EPDM foam strip (3 mm compressed) on the band and take the **38 M6 band
bolts** through Ø6.6 holes drilled in the rails at the FRM-BAS band-hole positions: ISO 7380 button head A2 (Ø10.5,
3.3 high) slid into the 2020 top slot cavity, through the rail, band hole and into the T-nut in the 4040 top slot.
The fit of a Ø10.5 head in the slot-6 cavity (≈ 11 mm) is **UNVERIFIED** until the profile is chosen; the fallback is a
cast 2020 foot plate per hole (+0.4 kg). The enclosure (25.9 kg) bears on the perimeter rails, which FRM-BAS C4b
already loads with the non-station mass.
### 3.2 Sealing (§10.3) and the deck holes (ICD-10 open item 10-1)
Gap leakage is budgeted at **33.8 cm²** effective (calc A3): door seals 6.4, panel joints 8.0, band gasket 1.1,
8 grommets 4.0, taped deck holes 13.4 (5 % residual), roof penetrations 1.0. That is 17.9 m³/h at +3.5 Pa. Untaped,
the ≈ 1360 open Ø5 grid holes alone are 267 cm² and leak **142 m³/h** (calc A4), more than the FFU's 100 m³/h at
0.3 m/s, so they are closed by **50 mm aluminium foil tape on the deck underside** along the hole rows (≈ 30 m,
bom C17). The seam (x = 500) gets the same tape on top (FRM-BAS 10-2 option (a)). This answers 10-1.
### 3.3 Exhaust and wet interfaces (§10.4, §10.5)
All WET-EXH allocations to FRM-ENC are built in: sealing face at x = 40, grille in the wet door, Ø112 spigot hole
and 2 × Ø22 bulkheads in the fixed lower wet panel, the cabinet-door opening and the Ø52 branch hole in the left skirt,
and FFU high on request (calc A8). This answers ICD-10 10-3 on the FRM-ENC side.

## 4. Air (R03, R18) — calc A
| Quantity | Value | Requirement |
|---|---|---|
| FFU flow at 0.1 / 0.2 / 0.3 m/s (305 × 305 filter) | 33.5 / 67.0 / 100.5 m³/h | R03 range |
| H13 Δp at 0.2 m/s clean / end of life | 67 / 133 Pa (laminar from 150 Pa at 0.45 m/s, UNVERIFIED catalogue value) | — |
| Fans (2 × San Ace 9LG1224P1G001, 368.7 Pa, 6.92 m³/min) | 57 % speed, 14 W at nominal; 90 %, 56 W at 0.3 m/s with an end-of-life filter | DR-10 (24 V) |
| Relief vent | 40.1 m³/h at +3.5 Pa needs 75.7 cm² effective (Ø98 sharp): Ø100 flap damper trimmed by a slide at commissioning | R03 |
| Open loop, shutter closed | +0.66 / +3.47 / +8.40 Pa at 0.1 / 0.2 / 0.3 m/s | shows why the loop is needed |
| **Closed loop at +3.5 Pa** | 0.17 / 0.20 / 0.25 / 0.31 m/s for leakage × 0.5 / 1 / 2 / 3; holds ≥ +2 Pa up to **× 4.55** the estimate | **R18 × 2: met** |
| WET shutter open (≤ 20 s), flap shut below 0.5 Pa | −0.43 Pa at 0.2 m/s; **+0.50 Pa** at 0.3 m/s (FFU high on the hand-off, WET-EXH allocation) | R18 ≥ −1 Pa: met |
| Wet make-up | from the room through the wet-door grille; the cell gives the sub-enclosure only 8.9 m³/h leakage, shutter closed | R03 note, WET-EXH-R05 |

The SW side: ELC-IOB runs the PI loop on the SDP810 (ICD-06 I²C), sets the fan PWM, alarms if the loop saturates at
0.3 m/s without reaching +2 Pa (door open, leak, filter end of life) and on fan tacho loss. The filter is changed at
2 × initial Δp, read from the fan speed needed at the set point.

![Air balance](img/air_balance.png)

## 5. Doors and interlocks (R02, R15) — calcs E5, F
* **Front doors: guard locking.** Each door has a Pilz PSENmlock mini (RFID-coded safety locking device, guard
  locking up to PL d Cat 3, F_Zh 1950 N; pilz.com) on the header; its actuator is on the door frame. The **unlock** output is driven only through the
  ELC-PWR hardware path when K5 (arm power) is off (SF-11, ADR-0019) **and** the MAIN motion and heater rails are off
  (rule proposed here, Q2). The switch's risk time (not stated in the data found; the AZM40's is 200 ms) then never guards a running hazard, so the
  30 ms SF-02 switch allocation does not apply to the locked doors (R15 second branch). In development mode (key
  switch, ADR-0019) the doors unlock with the arm powered at ≤ 250 mm/s under hold-to-run; SF-02 still drops the
  other rails on opening.
* **Power loss:** the lock variant is ordered so that a power cut leaves a locked door locked (spring lock with
  power to unlock, or bistable), with the tool-operated auxiliary release on the switch for rescue and service
  (variant and release to confirm at order, P11). No whole-body access exists, so no inside
  escape release is needed (R15).
* **Wet-side door:** coded magnetic safety switch Pilz PSEN ma1.4p-59 / PSEN ma1.4-10 ($98.30), no lock (plan R02; PM decision Q4). Its passive reed contacts go straight to the PNOZmulti 2 inputs, so the switch adds well under 1 ms. The stated value is to be confirmed from the Pilz manual at order and measured in IT-03. The switch and actuator are mounted concealed in the jamb slot (low coding level, ISO 14119). Its risk time must be ≤ 30 ms to keep
  the SF-03 budget of 96 ms (SAF-HAZ calc 5); not stated in the data I have, so **UNVERIFIED** (Q4).
* **Holding force:** 1950 N (an older Pilz leaflet says 1500 N) vs EN ISO 14119's 1000 N for a hinged guard and vs ≈ 70 N arm push: factors 1.95 (1.5) and 28.
* Door motion: 0 interference frames over 0–105° (`render.py gif --collide`), wet door 0–100° also 0.

![Front door swing](img/door_swing.gif) ![Wet door swing](img/wet_door_swing.gif)

## 6. Thermal partition (R08) — calc B, calc R
**Why not a wall at x = 620.** Sweeping the ARM-INT model through every PRS and FDR hand-off path shows the arm links
cross the plane x = 620 at z 223–674 mm above the deck over y 197–498 (the elbow and forearm reach over the zone edge).
A wall there needs a ≈ 0.17 m² portal; with the FFU's 0.019 m³/s the portal outflow is only 0.11 m/s, which barely
beats the buoyant counter-flow and gains little over an open cell. (Same sweep, scratch study; recorded as calc B8.)

**What is built instead** (each part removes one heat source from the PRS air):
1. **FFU over the PRS:** the PRS breathes filtered room air first. Only the recirculated fraction of the mixed cell
   air reaches the fine stage, taken as **F_REC = 0.25** (ASSUMPTION: downflow jet 0.43 m above the wafer; measured at
   M3 with T1/T2).
2. **CUR canopy + relief vent:** the hotplate plume (36.4 m³/h at the canopy mouth for 40 W) leaves through the roof
   vent, which carries 40.1 m³/h; capture taken as **80 %** (ASSUMPTION; verified with the vent temperature).
3. **Sealed deck + vented skirt:** the PSUs and PC (≈ 60 W, ASSUMPTION) are under the deck and vent to the room
   through the skirt louvres; about 6 W crosses deck plate 1 (x 0–500), which does not carry the PRS.

| Event within 10 min | Δ heat into the cell air | Mixed cell air | PRS side-to-side (≤ 0.89 K) |
|---|---|---|---|
| CUR 115 → 200 °C (23 → 53 W, 80 % captured) | 6.0 W | 0.27 K | 0.07 K |
| CUR lid opened | 3.7 W | 0.17 K | 0.04 K |
| arm moving ↔ parked (60 W hold, up to 100 W) | 40 W | 1.78 K | 0.45 K |
| CTS spin | 30 W | 1.34 K | 0.33 K |
| arm + CTS together | 70 W | 3.12 K | **0.78 K — margin 1.14, THIN** |

Without the canopy the CUR step alone is 0.33 K instead of 0.07 K. The worst case is the arm and the coater, not the
hotplate; both are steady while the PRS does fine work (ARM-INT-R06 parks the arm), so SYS-013's ±0.5 °C/1 h is set
mainly by the **room**: the FFU passes room-temperature changes straight to the PRS (only the granite's thermal mass
filters them). That makes a site requirement (room ≤ ±0.5 °C/h during fine operations) that only PGM-REQ can add
(Q6). The R04 sensors measure all of it from M1 on.

## 7. Environment and light (R04, R05, R01 DR-11)
* **Sensors:** T1/T2 TMP117 (±0.1 °C) on the left and right edge of the PRS-MFR tray at fine-stage side positions
  (side-to-side term of R08), T3 TMP117 at the FFU intake (room reference), SHT45 (T + RH) on the back top rail.
  All I²C to ELC-IOB, logged at 1 Hz (SYS-019); alarm when T1 or T2 leave ±0.5 °C of their 1 h mean (R04). The clips
  on the PRS-MFR tray are an allocation to PRS-MFR (two M3 holes or adhesive pads), in Q5.
* **Light:** 2 × 0.94 m amber (590 nm) 24 V strips in aluminium channels on the front and back top rails, 9 W,
  PWM-dimmed by ELC-IOB. **Film:** amber UV-blocking film (< 1 % below 500 nm, to confirm from the film data sheet) on
  3.54 m² of panels (every panel that passes room light, two-wall included; calc L1). The skirt needs none.

## 8. Materials, routes and fabrication
| Part | Route | Why |
|---|---|---|
| 2020 cage, door tubes | COTS cut to length | standard; same order as FRM-BAS LL-14 |
| Doors, wet panels, back-lower panel (4.5 mm PC) | SendCutSend polycarbonate 0.177 in | R01 names SendCutSend; 0.177 in is its stock ≥ 4 mm (R01 note: 4.5 meets "4 mm" as a minimum; +0.6 kg vs 4 mm, Q1) |
| Two-wall PC 6 mm | COTS, bought cut to size (eplastics/Palram/Covestro dealer) | R01; not a SendCutSend material |
| Wet sealing frame | SendCutSend HDPE 3/8 in | flat, chemical-safe (DR-05 not strictly needed: it faces the gasket, not liquid) |
| FFU plenum, CUR canopy, grille holder | SendCutSend 5052, bent | non-combustible over the hotplate (R13) |
| Handles, clips | AD5M PETG | dry, ambient (DR-06 met: canopy is 5052) |

## 8a. Cost against allocation (AGENTS.md 4a) — calc K
**BOM $1,958 vs allocation $2,066 (`00-program/bom/cost-allocations.md`)**, $108 under. Big lines and their basis:
2 × Pilz PSENmlock mini $680 (pilz.com listing), H13 filter $60 + 2 fans $140 + plenum $30 + Δp sensor $35 (own-build
FFU, estimates and DigiKey listing), two-wall PC $155 (eplastics listing), 4.5 mm PC panels $142 (SendCutSend
estimate), 2020 cut list $82 (estimate), amber film $120 (estimate), wet-door PSEN ma1.4p-59 $98 (pilz.com).
`calcs/allocations.py` re-run in this PR: one cell $19,137 (was $19,244).

## 9. Mass (R11) — calc M
| Group | Design | Roll-up |
|---|---|---|
| Panels, doors PC, skirt, seal frame | 9.85 kg | 9.93 |
| Cage 2020 (16.4 m) + door tubes (4.65 m) | 9.59 kg | 8.40 |
| FFU | 2.37 kg | 3.50 (cap: **met**) |
| Hardware, guard locks, lights, sensors, canopy, vent | 4.09 kg | 2.00 |
| **Total** | **25.84 kg** | **23.8 — over by 2.04 kg** |

The roll-up's open questions are answered: two-wall at 1.3 kg/m² (Makrolon multi UV 2/6-6) holds; the "wet-door
window" is 0.07 m² (door) + 0.04 m² (lower panel), not 0.3 m², but the R12 back-lower panel (0.20 m² of solid) and the
skirt (0.59 kg) were not in the roll-up. The cell high estimate on main (164.5 kg since ELC-PWR, PR #54) moves to
**166.5 kg ≤ 170 (SYS-024 met, 3.5 kg margin)**. R11 was not met against 23.8 kg; the Project Manager raised the allocation to **26.0 kg** (Q1, 2026-12-14). The cuts considered were
(4 mm solid PC bought cut to size instead of SendCutSend 4.5 mm −0.6 kg; drop the back-lower solid panel −0.7 kg
and accept the M-06 residual behind the spinners; skirt only around the pump −0.4 kg).

## 10. Strength, fragments, fire (R12, R13, R14) — calcs D, E
* **Fragments (M-06):** half a wafer (4.8 g) at the CTS rim speed (6000 rpm, 31.4 m/s) carries 2.37 J; a corner hit
  needs ≈ 7.7 J to shear-plug 4.5 mm PC (τ 36 MPa, 21 mm contact perimeter): **factor 3.2** (WET-BNC at 3000 rpm:
  12.9). Every operator-side line of sight from both chucks ends on 4.5 mm PC (front doors, wet door and lower wet
  panel, back-lower panel). The model is quasi-static and conservative for PC; the 05 impact test confirms it.
* **IEC 61010-1 cl. 8:** 8.2.1 static 30 N at the door centre: 4.0 mm, 4.5 MPa (factor 13.7 on 62 MPa yield);
  8.2.2 impact 5 J < 7.7 J plug energy. Two-wall walls deflect ≈ 17 mm under 30 N (skins only): they protect from no
  mechanical hazard (the arm stays ≥ 48 mm inside them, calc R), so 8.2.1 passes as "no hazard exposed" (finding P3).
* **Panels at +5 Pa:** 0.01 mm — irrelevant. **FFU on the cross rails:** 0.29 mm sag (≤ 1). **Hinges:** 14 N each.
* **Fire (F-03, IEC 61010-1 cl. 9):** the enclosure is not the fire enclosure: every non-limited circuit (PSUs, heater
  drivers) sits in the ELC-PWR metal enclosure and the CUR heaters in their 5052 housing, under the canopy, which is
  5052 too. No PC is within 30 mm of a heated surface (DR-06): the CUR housing (x 50–230, double wall, outer skin
  cooled by its chimney gap) is 40 mm from the left panel (x ≤ 10). The HDPE wet sealing frame (x 30.5–40, y ≥ 532)
  is 10 mm from the housing's back-left corner (y ≤ 548); CUR-HOT must confirm that outer skin stays ≤ 60 °C there
  (finding P5). PC grades must carry a UL 94 rating at their thickness: solid 4.5 mm PC is commonly
  UL 94 HB/V-2 (supplier yellow card at order); for the two-wall sheet no UL 94 file was found for Makrolon multi UV
  (Palram's Palsun UL file lists a 6 mm rating code, not a UL 94 class) — **UNVERIFIED, Q7**.

## 11. Noise (R09) — calc C
| Source | Allocation at 1 m |
|---|---|
| FFU (2 fans at duty through the filter; estimate 52.2 dBA from a 64 dBA full-speed rating, 50 log n) | 53 dBA |
| Extraction (site fan off the cell, ADR-0022; WET-EXH allocation) | 45 dBA |
| Vacuum pump behind the skirt (5 dB insertion loss, ASSUMPTION) → **≤ 59 dBA at the source** | 54 dBA |
| Process: arm, spin motors, stages, valves | 54 dBA |
| **Sum** | **58.7 dBA ≤ 60 — margin 1.3 dB, THIN** |

**Decision on the skirt or lining (ICD-10 10-4): skirt**, with the pump requirement "≤ 59 dBA at 1 m" passed to the
pump selection ([MCORE-132](https://plane.raybello.com/voltpak/browse/MCORE-132/)). The FFU figure is an estimate
from a different fan's rating; the fallback is one larger, slower fan (e.g. 140 mm) in the same plenum. Measured at
M3 (R09).

## 12. Arm clearance (R10) — calc R
The two SF-13 detectors and the S2 e-stop box (ELC-PWR parts on FRM-ENC mounts, at the Q9/Q10 positions) are in the
scene as enclosure bodies. Every hand-off path of `scene.py` (23 paths) was walked with continuous IK in the scene of the merged station designs
(CUR-HOT PR #53, CTS-SPN PR #51, WET-EXH PR #50), with the **real** inner faces and roof and every enclosure part as a
body: top rails, FFU cross rails and filter, CUR canopy, guard locks, LED strips, PRS tray sensors, wet sealing frame.

* **0 failures:** nearest enclosure part **49.0 mm** (canopy, WIO prealigner retreat), nearest wall/roof **48.4 mm**
  (FDR tray A, front wall); rule 20 / 30 mm. **No path passes without the enclosure and fails with it**; three FDR
  paths improve (walls 30 / 970 instead of the allocated 40 / 960).
* **Canopy height:** 640 mm above the deck keeps ≥ 20 mm; a full-housing duct, or the canopy at ≤ 560, hits the WIO
  cassette and prealigner paths (section H of the output). This is why the canopy is small and high.
* **Roof:** highest arm point on any path 687 mm above the deck, parked 659 mm; rail/filter underside 773.8 mm →
  **86 mm** clearance (≥ 30). Roof inner face 793.8 ≥ 686 (ICD-10 §10.1). The 0.2 mm under the 794 allocation is
  covered by the measured 86 mm.
* The WET path (score −0.24 with and without the enclosure) fails on ARM-INT's joint margin at the straight retreat;
  that is WET-EXH's recorded ARM-INT intake, not an enclosure finding.

![Arm clearance](img/arm_clearance.png)

![In the cell](img/cell_context.png)

*FRM-ENC in the assembled cell (`tools/assemble_cell.py`).*

## 12a. Service access (FRM-ENC-R06)
* **Doors open:** the front opening is 2 × 456 mm wide and 747 mm high. Every front and middle station (WIO, RCK, CUR,
  arm, FDR, PRS front) is within ≈ 650 mm of the front plane. The stations at the back are reached through
  tool-less panels: CTS (y 651–805) and the PRS back through the back panels, WET through the wet door and the left
  panels.
* **Panels without tools in ≤ 2 min:** each panel is held on the cage face by printed PETG quarter-turn clips into
  the 2020 slot, one per ≈ 250 mm of edge: the largest panel (right wall, 842 × 794) has 10 clips at ≈ 5 s each, plus
  lifting it off its bottom ledge: ≈ 1 min (to demonstrate in 05). The roof panel stays bolted (FFU and canopy hang
  on it), so it is not a service panel. Doors lift off their hinge pins.

## 12b. Requirement compliance
| Requirement | Design answer | Status / verification |
|---|---|---|
| FRM-ENC-R01 envelope, panels, film | 2020 cage; 4.5 mm solid PC (SendCutSend) on doors and wet side; 6 mm two-wall elsewhere, flutes sealed; FFU top 1082 (+10 feet = 1092 ≤ 1100); amber film 3.54 m² (§2, §7, calc G1, L1) | met by design; I |
| FRM-ENC-R02 doors, coded switches, guard locking | 2 front doors with PSENmlock mini RFID guard locks (PL d Cat 3), wet door with a PSENcode coded switch (§5) | met by design; T (IT-01…03, IT-11) |
| FRM-ENC-R03 FFU, downflow, +2–5 Pa, wet excluded | H13 305 × 305 FFU, 0.17–0.31 m/s on a Δp loop holding +3.5 Pa; wet make-up from the room (§4, calc A) | met by analysis; T at M3 |
| FRM-ENC-R04 3 T + 1 RH, alarm | T1/T2/T3 TMP117 + SHT45, logged, ±0.5 °C alarm (§7) | met by design; T |
| FRM-ENC-R05 amber dimmable light | 2 × 0.94 m 590 nm strips, PWM (§7, calc L2) | met; I |
| FRM-ENC-R06 service | §12a | met by design; D in 05 |
| FRM-ENC-R07 protrusions | bounding box x 0.5–996, y 0.5–846, z ≤ 1082 (1092 feet up); declared: WET-EXH spigot/branch/aqueous lines, right-side entries, door swing (§2, calc G) | met; I |
| FRM-ENC-R08 thermal partition | canopy + vent over the CUR, sealed deck + vented skirt, FFU over the PRS; 0.78 K ≤ 0.89 K worst (§6, calc B) | met by analysis, margin 1.14 THIN (Q8); T at M3 |
| FRM-ENC-R09 noise, skirt decision | allocation 58.7 dBA ≤ 60; skirt chosen; pump ≤ 59 dBA at source (§11, calc C) | met by analysis, margin 1.3 dB THIN (Q8); T at M3 |
| FRM-ENC-R10 arm clearance | 23 paths, 0 failures, min 49.0 / 48.4 mm; roof 86 mm (§12, calc R) | met by analysis |
| FRM-ENC-R11 mass ≤ 26.0 kg (PM Q1; was 23.8) | 25.84 kg; FFU 2.37 ≤ 3.5 (§9, calc M) | met (allocation raised by the PM, Q1) |
| FRM-ENC-R12 fragment barrier | 4.5 mm PC on every operator-side line of sight; factor 3.2 (§10, calc D) | met by analysis; T (impact) in 05 |
| FRM-ENC-R13 flammability | non-combustible canopy; UL 94 rated PC required at order; two-wall rating open (§10) | open: Q7 |
| FRM-ENC-R14 strength | 30 N: factor 13.7; 5 J < 7.7 J; FFU sag 0.29 mm; F_Zh 1950 N (calc E) | met by analysis (walls: P3); T in 05 |
| FRM-ENC-R15 timing | locked doors open only with hazards off (Q2); wet sensor ≤ 30 ms to confirm (§5, calc F) | met for the front doors; wet door open (Q4) |
| FRM-ENC-R16 wet interfaces | all built in (§3.3) | met; I |
| FRM-ENC-R17 electrical | all 24 V; bonding straps; IOB I/O (§14, §15) | met by design; T (ET-01) |
| FRM-ENC-R18 air robustness | loop absorbs × 4.55 leakage; shutter open +0.50 Pa at FFU high (calc A7, A8) | met by analysis; T at M3 |
| FRM-ENC-R19 cost stated and flagged | FRM-ENC $1,958 vs its $2,066 allocation (PR #55); frame + enclosure $3,521 vs the plan §9 line $0.9–1.6k, covered by the owner's per-unit allocation decision (calc K, Q3) | met |

## 13. Open questions (each with a recommendation)

**Decided 2026-12-14 by the Project Manager under owner delegation (`03-review/review.md`):** Q1, Q2, Q5–Q11 accepted as
recommended; Q3 is covered by the owner's cost decision (per-unit allocations, PR #55), FRM-ENC within its allocation;
Q4: Pilz PSEN ma1.4p-59 reed switch on the wet door.
| # | Question | Recommendation | To |
|---|---|---|---|
| Q1 | Mass 25.9 kg vs the 23.8 kg roll-up allocation (R11) | **Raise the FRM-ENC allocation to 26.0 kg** in the roll-up (cell high 166.5 kg ≤ 170, margin 3.5 kg); keep the 4.5 mm solid panels for M-06 | PM (PGM-REQ roll-up) |
| Q2 | Guard-lock release condition | **Unlock only when K5 (arm) is off AND the MAIN motion and heater rails are off** (not K5 alone), so the guard-lock risk time never guards a running hazard; add to SF-11 and ICD-09 | PM (SAF-HAZ, ELC-PWR) |
| Q3 | Cost: FRM-ENC $2,033 is within its $2,066 unit allocation (PGM-BOM PR #55, merged), but frame + enclosure is $3,596 (FRM-BAS $1,563 as priced in PR #55) against the plan §9 line of $900–1,600: an overrun of $2.0–2.7k | **Owner decision**: accept the plan-line overrun and use the PR #55 per-unit allocations (recommended), or ask for cuts (FRM-BAS brackets and quotes, PR #55 candidates). Upgrading the locks to AZM40 (PL e) would add $856 | owner ([YOU] item) |
| Q4 | Wet-door sensor risk time ≤ 30 ms unverified | **Pick the sensor on a stated risk time ≤ 30 ms**; if none at the price, guard-lock the wet door too (unlock on WET PERMIT off + pot vented, SF-03/SF-12) | PM (SAF-HAZ) |
| Q5 | T1/T2 sensors on the PRS-MFR tray edges | **Accept** as an allocation to PRS-MFR: two clip points at (628 / 952, 640, deck + 110) | PM (PRS-MFR) |
| Q6 | SYS-013 depends on the room: the FFU passes room temperature changes to the PRS | **Add a site requirement** to the install guide: room ≤ ±0.5 °C/h and no direct HVAC jet on the cell; PGM-REQ adds it to SYS-013's note | PM (PGM-REQ, GTM-DOC) |
| Q7 | UL 94 rating of the two-wall sheet unknown (F-03) | **Buy only a two-wall grade with a UL 94 file at 6 mm** (HB minimum, per R13); if none, use 4 mm solid PC on the top (+2.6 kg) or 3 mm ACM (FR core) | PM (SAF-HAZ) |
| Q8 | Thermal margin 1.14 (arm + CTS) and noise margin 1.3 dB are thin | **Accept for design review**; both are measured at M3 (R08, R09). Fallbacks: a 100 mm PC downstand around the FFU opening (arm keeps ≥ 86 mm to the roof) to lower F_REC; a slower 140 mm fan | PM |
| Q9 | The ELC-PWR wet-side e-stop box (pwr_params.ES2: x 0–40, y 490–550, deck + 300…370; merged PR #54) overlaps the wet-door jamb post (y 532–552) | **Move the box to y 470–530** (same size, head to −Y); FRM-ENC notches the left panel there and the box screws to the jamb post's front face | PM (ELC-PWR) |
| Q10 | The ELC-PWR B18 heat detector (Ø85 at (125, 465)) sits inside the CUR canopy on top of its relief vent; the two do not fit together in the canopy (158 × 128 mm inside) | **Move B18 to (275, 485)**, 12.5 mm right of the canopy, still over the hotplate/rack area; arm clearance re-run in calc R | PM (ELC-PWR) |
| Q11 | ELC-PWR feeds the FFU from a C13 mains outlet (XS2, 60 W) | **The FFU is 24 V DC** (DR-10, ADR-0017 ENC-5): 14 W nominal, 56 W peak on the control 24 V or a fused branch of PS1; XS2 becomes a spare or is dropped | PM (ELC-PWR) |

## 14. Allocations to other units
| To | Allocation |
|---|---|
| FRM-BAS | band bolts replaced by the cage bolts (38 × M6 × 30); seam taped on top (10-2 (a)); deck-underside hole tape at assembly; skirt clips in the bottom slot of the perimeter rails |
| WET-EXH | as built: sealing face x = 40, grille, Ø112, 2 × Ø22, cabinet opening, Ø52; FFU high during each WET hand-off |
| ELC-PWR | mounts for its parts: SF-13 B13 at (150, 330) and B18 at (275, 485) (Q10) on the roof underside; S2 e-stop box at x 0–40, y 470–530 (Q9) with the left-panel notch; FFU on 24 V, not the XS2 C13 outlet (Q11); PSENmlock mini lock control and safety outputs into MAIN; unlock gated by K5 off and MAIN rails off (Q2); PE bonding point for the cage; 24 V for FFU (≤ 56 W peak), LEDs 9 W, sensors (power budget: FFU 60 W AC entry → 14–56 W DC) |
| ELC-IOB | FFU PWM ×2 + tacho ×2, LED PWM, I²C: SDP810, 3 × TMP117, SHT45; door state inputs (diagnostic) |
| SW-ORC / SW-UI | Δp loop set point 3.5 Pa, FFU high during WET hand-offs, alarms (loop saturated, fan stop, T1/T2 ±0.5 °C), door unlock request |
| PRS-MFR | T1/T2 clip points on the tray (Q5) |
| ARM-INT | walls 30 / 970 / 30 / 820 and roof 793.8 replace the 40 / 960 / 40 / 810 / 794 allocation; transit moves keep ≥ 20 mm from the canopy (x 60–220, y 420–550, above deck + 640) |
| Utilities (vacuum pump) | ≤ 59 dBA at 1 m at the source; fits the skirted under-deck zone |
| PGM-REQ | ICD-10 updates (§3); R07, R10–R19 into plan.md 7.1.2; roll-up (Q1); site temperature note (Q6) |

## 15. IEC/UL 61010-1 mapping (compliance path, SAF-HAZ ADR-0020)
| Clause | Topic | How FRM-ENC meets it |
|---|---|---|
| 5 | marking | ISO 7010 W019/W024 near the doors, M004 on the wet door (SAF-HAZ labels); the enclosure gives the flat faces |
| 6.5.2 | protective bonding | every cage part bonded via star washers; each door by a 6 mm² braid; ≤ 0.1 Ω (R17, ET-01) |
| 7.3 | moving parts | front doors guard-locked until the arm is parked and the rails are off (§5); arm ≥ 48 mm inside the walls (calc R) |
| 8.2.1 / 8.2.2 | static 30 N, impact 5 J | calc E2, D3 (doors); walls as "no hazard exposed" (P3) |
| 9 | spread of fire | not the fire enclosure; non-combustible canopy; UL 94 rated PC (Q7) |
| 10 | temperatures | no heated surface touches a panel (canopy 5052; DR-06) |
| 12 | radiation (light) | amber light only, film on panels (DR-11) |
| 13.2 | released gases | wet zone extracted (WET-EXH); cell overpressure keeps the vent outward |

## 16. Sources
* Pilz PSENmlock mini: https://www.pilz.com/en-INT/products/sensor-technology/safety-switches-with-guard-locking/psenmlock-mini-safety-locking-devices
  (F_Zh 1950 N, F1max 3900 N, guard locking up to PL d Cat 3; an older leaflet gives 1500 N); price GBP 267.89 =
  $340 and PSENcode about EUR 165 = $173 (pilz.com eshop listings, as in PGM-BOM PR #55, read 2026-12-14).
* Schmersal AZM40 (alternative): products.schmersal.com (AZM40Z-ST-1P2P: F_Zh 2000 N, reaction ≤ 100 ms, risk
  time ≤ 200 ms, bistable); $768.00, https://www.advantageelectricsupply.com/part/schmersal/azm40z-st-1p2p/2059901 (read 2026-12-14).
* PGM-BOM per-unit cost allocations: PR #55 (`00-program/bom/calcs/allocations.py`, FRM-ENC $2,066, FRM-BAS lines).
* Omron D4NL-2EFA-B power-to-unlock £197.30 (RS UK), D4NL2DFAB $270.60 (Master Electronics) (read 2026-12-14).
* Sanyo Denki 9LG1224P1G001: 6.92 m³/min, 368.7 Pa (DigiKey); 9SG 120 × 38 24 V 64 dB (RS); 38.4 W (RS 9LG listing).
* H13 305 × 305 × 69 mini-pleat: Interfilter and Ulpatek catalogues (size exists; Δp column UNVERIFIED).
* Two-wall 6 mm PC: Covestro Makrolon multi UV 2/6-6 (1.3 kg/m²); eplastics 4 × 8 ft clear twin-wall $64.98.
* Polycarbonate E 2350 MPa, yield 62 MPa, 1.20 g/cm³ (Covestro Makrolon data). Roark's Formulas, table 11.4 (plates).
* Morton, Taylor and Turner plume (Q = 0.15 F^1/3 z^5/3); Idelchik Cd 0.61 (as WET-EXH).
* EN ISO 14119 (guard locking, hinged guard 1000 N); IEC 61010-1 cl. 6, 7, 8, 9, 10, 12, 13 (clause values as in the
  SAF-HAZ compliance path; standard text not in the repo).
