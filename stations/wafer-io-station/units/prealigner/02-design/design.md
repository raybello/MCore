# WIO-PAL · Prealigner — Design

Plane: [MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/) (WIO-PAL) · stage design · agent:claude-wio · 2026-12-14.
Designed with WIO-CAS ([MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/)): same PR, same station base plate,
same arm check (`stations/wafer-io-station/units/cassette-load-port/02-design/calcs/wio_arm_check.py`). Inputs: ARM-WEE
(PR #61, intake [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/)), PRS-CHK-R03 and ADR-0016 (flat from the
prealigner chain, ±0.5° at PRS), ICD-03 §3.3/3.4, CUR-HOT intake [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/),
DR-04/10/11, AGENTS.md 3b/4a.

![WIO-PAL assembly with a wafer](img/wio-pal_assembly.png)

## 1. Summary

* **Spindle:** a Ø60 vacuum chuck on a Ø10 hollow 303 shaft in 2 × 6900 bearings, with a 2-O-ring rotary vacuum
  gland. It is driven through a bellows coupling by a NEMA 17 with an MT6835 on its rear shaft (R01).
* **Edge sensing (R02):** a TSL1401CL linear CCD sits under the wafer edge on the tip side of the paddle, outside the
  paddle footprint. An 850 nm LED behind a Ø0.5 pinhole on a post shines obliquely over the edge onto it.
  * There is **no jaw over the wafer**, so the paddle keeps the plain ICD-03 vertical approach (A = 30).
  * The shadow offset (2.10 mm) is a constant and is calibrated out.
* **Accuracy (pal_calcs B, Monte Carlo of the scan and the reference fit):**
  * centre 99.7 % **8 µm**; total with calibration 38 µm vs ±100 (R03);
  * flat **0.035°** from the fit, **0.185° total** with an assumed 0.10° encoder INL (R03 ±0.2: **thin**, measured in 05).
* **Cycle:** 4.3 s (R04 ≤ 20 s).
* **Position:** **(255, 120)**, Z_s deck + 160, heading **−70°**, A 30, retreat 70, lift 30.
  * ARM-WEE proposed (240, 120): that puts the prealigner wafer 10 mm from the carrier's wafers (Q6).
  * The path passes the ARM-INT model at **0.20** (worst: 36 mm to the front wall, joint margin 35.8°).
* **Orientation chain to PRS:** prealigner → PRS directly is worst-case 0.47° (≤ 0.5). Through the CUR plate it is
  0.74° worst / 0.34° RSS, so the last stop before a PRS visit should be the prealigner (Q10).
* **Electronics:** a third ELC-MCB v4 board (MCB-C, from the spare PCBs) runs the spindle, the encoder and the CCD.
  V7/S6 stay on ELC-IOB (ICD-07).
* **Cost:** BOM $192 vs allocation $140, **$52 over** (Q11).
* **Carvera:** 7 milled 6061 parts, 14.8 h in queue P5 (`carvera_rev1.py`).

## 2. Concept (R01, R02)

| Choice | Alternatives | Why |
|---|---|---|
| Rotate-and-measure spindle, centre offset handed to the arm (ARM-INT picks at seat + offset) | mechanical centring (pusher/jaws) | no moving part on the wafer edge; the arm already places with ±0.2 mm, so a measured offset is enough for the ±0.4 mm pad band (R09) |
| TSL1401CL under the edge + oblique IR light from a post | (a) C-sensor with the light on an upper jaw: the wafer would have to slide in horizontally (non-standard approach); (b) reflective edge detection from below: depends on the backside finish | the post stays outside the wafer and paddle footprint, the ICD-03 vertical approach is kept |
| Hollow shaft + O-ring gland, motor coaxial through a coupling | hollow-shaft stepper (rare, UNVERIFIED parts); belt drive (backlash on the angle) | the encoder is on the motor shaft with a torsionally stiff coupling between it and the chuck |

## 3. Placement and hand-off (R05, R06, R07, R14)

| Item | Value | Source |
|---|---|---|
| Chuck axis | bench (255, 120); chuck top Z_s = deck + 160 | Q6; `calcs/pal_calcs.py` F; `wio_arm_check.py` V |
| Paddle heading | −70° (the paddle comes from the back-right, tips toward the front) | `wio_arm_check.py` V: −70 0.20, −75 0.14, −80 0.04, −65 see output |
| Sequence | place: descend from Z_s + 30 with the wafer, set down, release to Z_s − 3, retreat 70 along +110°, lift 30. Pick: entry at Z_s − 3 at the seat offset by the measured centre, rise, lift | ICD-03 §3.4 |
| Retreat | 70 mm: the tines leave the wafer after 55 mm (ARM-WEE wee_calcs L); 90 comes 14 mm from the CUR lid (fails) | R05 named 90 (Q8) |
| Edge sensor | CCD at Fp angle 120°, r 42.5–50.6, 2 mm under the seat; LED at r 63, 18 mm above the seat | `calcs/pal_params.py` |
| Extent | bench x 215–315, y 67–160, top 184 above the deck (LED head); 37 mm from the front inner face | `cad/pal_cad_output.txt` C |
| Mounting | sub-plate (WIO-PAL-M05) on the WIO-CAS base plate, 2 dowels + 4 × M4 | WIO-CAS design §4 |

![WIO layout](../../cassette-load-port/02-design/img/wio_layout.png)

## 4. Edge sensor and fit (R02, R03, R09, R10, R11)

![Edge sensor geometry and Monte Carlo fit](img/edge_sensor.png)

**Optics (pal_calcs A):**

| Item | Value |
|---|---|
| Ray angle and shadow offset | 39° from vertical; the shadow of an edge at r_e falls at r_e − 2.10 mm, the same at every angle, calibrated once |
| Edges in the window | r 44.6–52.7. Offsets measured: ±2.43 mm for 99.5 mm wafers, ±2.69 for 100.0, ±2.48 for 100.5 (SEMI M1; R10 ±2.0 met at every size) |
| Penumbra | 76 µm (1.2 px) |
| Height errors | a symmetric bow of 40 µm moves the shadow 33 µm radially at every angle: it changes R, not the centre or the flat |
| Light (R11) | 850 nm (DR-11), IR-pass filter on the CCD, LED-off frames subtracted. The beam crosses only the edge band (r ≥ 49), never the patterned field |

**Scan and fit (pal_calcs B; the reference for MCB-C firmware and SW-ORC):**

1. Scan 720 lines in one turn at 30 rpm (360 Hz line rate).
2. Fit a least-squares circle to the points; points more than 0.2 mm below the circle are the flat and are left out.
3. Fit a line to the straight part of the flat.

The Monte Carlo covers 2000 wafers with offsets up to 2 mm, a random flat, SEMI M1 Ø 100 ± 0.5 (PM round 1), 10 µm edge noise (assumed 1/6 px),
1/8 px steps and 5 µm runout:

| Output | Result (99.7 %) |
|---|---|
| Centre | 7.8 µm from the fit; **38 µm** total with the runout residual and the calibration (R03 ±100, factor 2.6) |
| Radius | ~1 µm (99.7 %) about the calibrated shadow offset: this is the cross-check for the WIO-CAS lot-diameter feed-forward (SW-ORC stops at \|R − R_lot\| > 0.1 mm) |
| Flat | 0.035° from the fit; **0.185°** total with the assumed MT6835 INL over the ±15° re-check window (0.10°) and the reference calibration (0.05°) |

* **THIN MARGIN 0.015° on the flat:** the INL term is an assumption. 05 measures it, and the fallback is the MT6835
  self-calibration plus a LUT from a turn of the reference wafer.
* **R09:** SW-ORC passes (dx, dy) in the deck frame to `pick(offset)`. The wafer then sits on the paddle within
  ±0.23 mm (ARM-WEE band ±0.4).
* **R03 "rotated flat-to-reference":** the flat is turned to +Y in Fp (deck −70°), then re-checked within ±15° at
  10 rpm and corrected.
* **Calibration:** the arm places a reference wafer; the prealigner and the PRS camera give the flat angle in the arm's
  frame. This fixes the 0.05° reference term.

## 5. Spindle and vacuum (R01, R12; pal_calcs E)

| Item | Value |
|---|---|
| Torque | inertia 53 kg·mm²; 0 → 60 rpm in 0.1 s 3 mN·m + gland 30 + seals 10 = 43 mN·m vs 400 holding (factor 9) |
| Wafer hold | 50 kPa over r ≤ 28 gives 123 N; slip torque 0.49 N·m vs 0.75 mN·m inertial (factor 650; R12 ≥ 3) |
| Bearings and gland | 6900-2RS loaded < 1 N; FKM O-ring gland at 0.031 m/s surface speed |
| Vacuum | V7 (3/2 exhausting) and S6 on ELC-IOB (ICD-07 §7.5), M5 port on the housing |

## 6. Paddle clearance (R07; ICD-03 §3.3)

**ICD-03 §3.3:**

* The highest structure inside the paddle footprint is the sub-plate, **143 mm under the seat** (rule ≥ 8).
* The housing (Ø40), the motor (42 mm square) and the tower (66 × 50) all lie inside r 41.4, between the tines.
* The CCD block and the LED post are on the tip side, behind the tine tips.

**CAD sweep (`cad/pal_cad.py` H).** The designed fork and the carried wafer are moved along the place and pick
sequences in 3 mm steps, nominal and with the 4 DR-03 corners (±1.5 mm, ±2°). Fixed bodies: every prealigner part,
the wafer on the chuck, and the WIO-CAS carrier with its 5 wafers. Screening uses surface samples and a KD-tree; the
worst frame is measured exactly with BRepExtrema.

| Sequence | Nominal | Worst with DR-03 errors | Where (nearest body) |
|---|---|---|---|
| place: A 30 descent with the wafer, set down, release, retreat 70, lift 30 | 1.00 mm | 1.00 mm | carried wafer 1 mm above the chuck (set-down frame, by design) |
| pick: entry under the wafer at Z_s − 3, rise, hover, lift | 2.00 mm | 2.00 mm | lifted wafer at hover over the chuck |
| **fork alone** (H2, `cad/pal_fork_output.txt`) | 3.00 mm | **2.00 mm exact** | root pad under the wafer on the chuck at the rise frame |
| **to WIO-CAS** (carrier, nest, its 5 wafers) | 5.0 mm | **4.8 mm** | fork tail over the WIO-CAS nest pedestal during the retreat / entry |

No contact in any frame. Every fork-to-prealigner distance (CCD block, LED post, chuck, housing) is ≥ 2.0 mm with the
errors. R07 is met (> 0 with the errors, ≥ 1.0 nominal, ≥ 3 mm to WIO-CAS).

**SEMI M1 wafer sizes (PM round 1, Q5):** `pal_cad.py --dia 99.5 / 100.5`. The wafer is on the paddle and the chuck
with the carrier seat offset (±0.31 mm), and WIO-CAS holds 5 wafers of the same size.

* Both sizes: nominal 1.00 mm and 1.00 mm with the DR-03 errors (the set-down frame, by design); **4.84 mm** to WIO-CAS.
* No contact. Outputs: `cad/pal_cad_output_d99.5.txt`, `cad/pal_cad_output_d100.5.txt`.

![Place on the prealigner, retreat and flat turned to +Y](img/handoff_place.gif)

## 7. Arm reach and clearance (R05, R06; `wio_arm_check.py` V)

| Path (designed fork + wafer, 3 mm steps) | Score | Worst point | Joint margin | Result |
|---|---|---|---|---|
| **(255, 120), heading −70, A 30, retreat 70, lift 30 (design)** | **0.20** | 36.0 mm to the front wall at 16 mm of the approach; 26 mm to the CUR lid on the retreat | 35.8° | pass |
| heading −75, retreat 70 | 0.14 | 22.8 mm to the CUR lid | 31.7° | pass |
| heading −80, retreat 70 | 0.04 | 20.9 mm to the CUR lid | 32.1° | pass |
| heading −65, retreat 70 | 0.06 | 30.4 mm to the CUR actuator; wall 31.9 | 30.2° | pass |
| any heading, retreat 90 (R05 as written) | −0.14…−0.40 | 11.9–17.2 mm to the CUR lid/actuator | | FAIL |
| (240, 120), heading −75, retreat 70 (ARM-WEE Q5, for reference) | 0.14 | 22.8 mm to the CUR lid | 31.7° | pass, but 10 mm wafer-to-wafer to the carrier (pal_calcs F) |

![Clearance along the WIO paths](../../cassette-load-port/02-design/img/arm_path_clearance.png)

## 8. Orientation chain to PRS (R08; pal_calcs C)

The arm's yaw per hand-off is ±0.135° (±0.2 mm over the ±85 mm paddle). This is an ASSUMPTION: the B601-DM data give
position repeatability only. 05 measures it with the PRS camera.

| Route | Arm hand-offs | Worst | RSS | vs ±0.5° |
|---|---|---|---|---|
| prealigner → PRS (first visit, fiducial scan) | 2 | 0.47° | 0.28° | meets (thin) |
| prealigner → CUR → PRS | 4 | 0.74° | 0.34° | RSS only |

Q10 therefore recommends that every PRS visit that needs the flat comes straight from the prealigner. After a coat
and soft bake the route is CTS → CUR → WIO-PAL → PRS. This is an SW-ORC / PRC-RCP routing rule, and it adds one
prealign (4.3 s) per such visit.

## 9. Electronics (R12, ICD-06/07/09)

**MCB-C.** A third ELC-MCB v4 board (Pico 2 / RP2350, 3 × TB6612, 3 × MT6835 on SPI), assembled from one of the 3 bare
spare PCBs of ORD-009.

| Connection | Use |
|---|---|
| Axis 1 | the NEMA 17 (1.0 A, inside the TB6612's 1.2 A) with the MT6835 on the motor rear shaft |
| GPIO28 / ADC2 | TSL1401 analog out (unused on Rev A; Rev B uses it for VM sense) |
| Axis-3 pins | SI/CLK and the LED enable |
| Power and safety | 24 V MAIN motion rail with the safety enable (ICD-09, as MCB-A/B) |

* **ICD-06 (FW-MOT extension):** `align/run` → `{dx_mm, dy_mm, flat_deg, r_mm, ok}`, plus `align/state` (Q9).
* **Pin use:** to confirm with ELC-MCB (Q7).
* **Vacuum:** V7 and S6 on ELC-IOB.
* **Harness:** motor 4-core, encoder 6-core and sensor 5-core shielded, through the WIO pass-through.

## 10. Requirement by requirement

| Req | How it is met | Status |
|---|---|---|
| WIO-PAL-R01 spindle | Ø60 chuck, NEMA 17 + MT6835 (§2, §5) | met; I |
| WIO-PAL-R02 edge sensing | TSL1401CL, 360° scan (§4) | met; T in 05 |
| WIO-PAL-R03 output | centre 38 µm, flat 0.185° (99.7 %, with assumed INL); flat turned to +Y | met, **thin on the flat**; T |
| WIO-PAL-R04 cycle | 4.3 s (pal_calcs D) | met; T |
| WIO-PAL-R05 arm clearance | the 90 mm retreat fails (14.3 mm to the CUR lid); a 70 mm retreat passes at 0.20 | met; retreat change approved (PM round 1, Q8) |
| WIO-PAL-R06 hand-off pose | (255, 120), z 160, −70°, A 30, retreat 70; `placements.yaml` updated | met; A |
| WIO-PAL-R07 seat and clearance | Ø60 ≤ Ø80; 143 mm proud; CAD sweep §6 | met; A |
| WIO-PAL-R08 orientation chain | 0.47° worst direct (§8) | met with routing approved (PM round 1, Q10), SW-ORC MCORE-208 |
| WIO-PAL-R09 centre output | ICD-06 `align/run` → `pick(offset)`; ±0.23 mm on the paddle | met; T |
| WIO-PAL-R10 range | edges r 44.6–52.7: ±2.7 mm | met; T |
| WIO-PAL-R11 light | 850 nm, edge band only | met; I |
| WIO-PAL-R12 vacuum | 123 N, factor 650 | met; T, A |
| WIO-PAL-R13 safety | ≤ 24 V; ≤ 60 rpm, 13 N stall at the rim; MAIN rail off with a door open (§11) | met; A |
| WIO-PAL-R14 mass and envelope | 1.03 kg ≤ 1.5; 37 mm from the front wall; x ≤ 315 inside the WIO zone | met; I |
| WIO-PAL-R15 cost and route | $192 vs $140 (§12) | over; accepted by the owner for rev 1 (Q11) |

## 11. Safety and compliance (IEC/UL 61010-1) and thin margins

* **cl. 6:** 24 V max (DR-10). PE bonding through the base plate.
* **cl. 7.3 (moving parts):**
  * The chuck is a smooth Ø60 disc at ≤ 60 rpm (0.19 m/s), and the firmware caps the speed.
  * The stepper stalls at 13 N at the rim, far under the 150 N force limit (UNVERIFIED clause text).
  * No shear points: the CCD block and the LED post are ≥ 8 mm from the rim.
  * The MAIN motion rail is off whenever a door is open (ICD-09).
* **cl. 9:** the motor stays < 60 °C (≤ 10 % duty); there is no heater.
* **cl. 8:** the unit is behind the guard-locked doors.
* **Thin margins (flagged):**
  * flat 0.015° (assumed INL);
  * orientation chain direct 0.03° (assumed arm yaw);
  * hand-off: the fork passes 4.8 mm above the WIO-CAS nest pedestal during the retreat (same station, rule ≥ 3);
  * arm path: 36 mm to the front wall (rule 30).

## 12. Carvera-milled parts (AGENTS.md 3b) and cost

| Part | Stock | Setups | Critical tolerance vs Carvera | Est. time |
|---|---|---|---|---|
| PAL-M01 chuck | 6061 Ø65 × 12 | 2 | top flat ≤ 0.01: **lapped** after milling (the Carvera does not hold it); grooves 1.0 × 0.5 | 2.0 h |
| PAL-M02 housing | 6061 Ø45 × 36 | 2 | 2 × Ø22 H7 bearing bores coaxial ≤ 0.01: helical, then **hand reamer** (fallback: JLCPCB CNC) | 2.8 h |
| PAL-M03 tower (4 plates) | 6061 6.35 mm | 2 | motor pilot Ø22.2 | 5.6 h |
| PAL-M04 CCD block | 6061 | 1 | sensor pocket ±0.05 | 0.6 h |
| PAL-M05 sub-plate | 6061 9.5 mm | 1 | dowel holes ±0.02 | 2.1 h |
| PAL-M06 / M07 stem and post | 12 mm bar / Ø10 rod | 1 each | lengths ±0.1 | 0.6 + 1.0 h |

The spindle shaft (PAL-C01) is turned 303 stainless, so it goes to JLCPCB CNC as CTS-J01 did; it is not a Carvera part.

**Cost: BOM $192 vs allocation $140 (`00-program/bom/cost-allocations.md`), $52 over.**

* **Price basis:**
  * V7 valve $35 (CTS-V08 class);
  * MCB-C $32 (ELC-MCB A-PCBA basis);
  * S6 $18 (as ARM-WEE S5);
  * stock $25 (allowance);
  * everything else ESTIMATE, UNVERIFIED.
* **Levers:**
  * S6 into the ELC-IOB sensor budget, as was done for ARM-WEE S5 (−$18);
  * offcut stock (−$25);
  * MCB-C carried by ELC-MCB as its third board (moves −$32 out of this unit, not out of the cell).

**Owner decision Q11: accepted for rev 1**, with the levers as MV-study candidates (`cost-allocations.md`).

## 13. Open questions and decisions

**PM review round 1 (PR #66):**

* Q6–Q10 are approved as recommended.
* Q5: the design is for SEMI M1 100 ± 0.5 mm wafers. The window, the fit and the sweeps are re-run above, and all pass.
* Q11 is accepted by the owner for rev 1.

Intakes: ELC-MCB [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/), SW-ORC [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/), PGM-REQ [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/).

| # | Question | Recommendation |
|---|---|---|
| Q6 | Position (240, 120) (ARM-WEE Q5) or (255, 120)? | **(255, 120), heading −70°**: 25 mm between the prealigner wafer and the carrier wafers instead of 10 (pal_calcs F); the arm path improves (0.20 vs 0.14) |
| Q7 | Controller | **MCB-C = a third ELC-MCB v4 board** from the spare PCBs; ELC-MCB confirms GPIO28/ADC2 and the axis-3 pins (intake) |
| Q8 | R05 names a 90 mm retreat | **70 mm** (90 fails at 14.3 mm from the CUR lid; the tines are clear after 55) |
| Q9 | ICD-06 paths | `align/run`, `align/state` on MCB-C (FW-MOT); `din/wio_*` on ELC-IOB |
| Q10 | Orientation chain to PRS | **SW-ORC routing rule: every PRS visit that needs the flat comes straight from the prealigner** (CTS → CUR → WIO-PAL → PRS) |
| Q11 (owner) | WIO-PAL $192 vs $140 (+$52) | see WIO-CAS Q11: accept for rev 1, +$86 for both units into the MV study, levers −$43 to −$75 |
