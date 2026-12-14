# PRS-CHK · 4-inch vacuum chuck + wafer nest — Design

| | |
|---|---|
| Unit | PRS-CHK, Plane MCORE-25, gate M1 |
| Author | agent:claude-prs-chk, 2026-12-13 |
| Inputs | `01-requirements/requirements.md` (R01–R13), ICD-08 8.2/8.5, ICD-03, ICD-07, ICD-05, PRS-FST design (PR #10), plan.md v1.1 |
| CAD | `cad/chk_cad.py` (CadQuery 2.8) → `cad/CHK-BOD_chuck-body.step`, `cad/CHK-LOC_locator.step`, `cad/PRS-CHK_assembly.step`; run log `cad/chk_cad_output.txt` |
| Calcs | `calcs/chk_calcs.py` → `calcs/chk_calcs_output.txt` (sections A–K, quoted as §A … §K below) |
| BOM | `bom.csv` |

## 1. Concept

A one-piece milled 6061 chuck that sits on the fine stage's three balls. It has three jobs:

1. **Seat (R01, R04, R11).** A lapped Ø 80 face with four concentric grooves plus one radial groove, fed from below
   through a single M5 barb. Both process fields lie inside the outer groove.
2. **Kinematic swap (R06, R07).** On the underside are three radial vees, each made of two hardened Ø 3 dowel pins
   pressed into milled slots. A steel disc sits over the fine stage's central magnet. This is the ICD-08 8.5 /
   PRS-FST R10 seat, adopted unchanged.
3. **Wafer nest (R03, R08).** Four small PEEK locator blocks stand on thin arms just outside the wafer edge
   (contact radius 50.3 mm), each with a 45° lead-in. Their positions keep every part of the chuck out of the
   ICD-03 paddle footprint (tines and root), even with the paddle 1.5 mm off.

Nothing electrical is on the chuck. The vacuum-present signal comes from the station sensor S3 (ICD-07), which needs
a restrictor upstream of the valve (§D). The chuck is passive.

```
 Top view, chuck frame (X right, Y back = deck +Y; paddle enters along +Y from the front)

              flat (+Y)  y = 47.3
       L ─────────────────────── L         L = PEEK locator, contact face at r 50.3
       (125°)    ________     (55°)            +Y pair at 35° from +Y, −Y pair at 44.4° from −Y
            .  ´  ring 37  ` .                 grooves: rings r 10/20/28/37 + radial groove at 180°
   tine   /   ´ ring 28  `     \   tine        seat Ø80 (r 40), field corners r 35.4 inside ring 37
 |x|43-53|  ( ring 20 ( ⊙ ) )   | |x|43-53     ⊙ axis = fine-stage axis = optical axis (stage mid-travel)
   ←port  \   ` ring 10 ´     /                port: M5 barb under the radial groove, r 36, 180°
            ` .  ______  . ´                   + fiducials at (23.3, 23.3) and (−23.3, −23.3)
       L                       L
     (225.6°)                (314.4°)
   ════════ paddle root bar (y ≤ −44, TBD-ARM-WEE) ════════
```

### 1.1 Alternatives considered

| Topic | Option | Verdict |
|---|---|---|
| Wafer location (R03) | 3 retractable PEEK pins | **Rejected.** A pin touching the wafer edge must stand at r ≈ 50–53 mm. At every angle where three pins could be spread around the wafer, at least one lands in the tine band \|x\| 43–53 (for example at 120°: (44.8, −25.9)), so it would have to retract whenever the paddle is present. That is the whole time the wafer is being placed. Retracting needs an actuator on the moving end effector, which PRS-FST-R14 does not allow (only the vacuum spiral is permitted there), and it costs mass under R02. |
| | Fixed flat-finder fence on the flat | **Rejected as the locator.** The flat sits 46.8–47.7 mm from the centre depending on flat length (§J). Nothing pushes the wafer onto a fence, so a fence on its own locates nothing. |
| | **Fixed 4-point edge cage outside the paddle footprint, 45° lead-ins** | **Chosen.** Passive, no cables, 0.5 g of PEEK. Captures ±3.05 mm, locates to 0.47 mm (nominal wafer), keeps the paddle footprint clear (§H, CAD). The flat is not located: see R03 and Q3. |
| Vees (R06) | ball directly in a 6061 vee | Rejected by PRS-FST: 442–580 MPa against a 276 MPa yield (PR #10 §J). |
| | **two hardened Ø 3 dowel pins per vee, pressed in milled slots** | **Chosen** (ICD-08 8.5). Peak contact pressure 1002 MPa (§E). |
| Preload | magnet in the chuck | Rejected. The magnet is in FST-TOP (ICD-08), so the chuck carries only a steel disc. |
| | **steel countersunk disc Ø 12 × 2 + shims** | **Chosen.** Gap 0.68 mm before shimming, set to 0.5 mm with 0.1/0.2 mm shims. |
| Vacuum entry | side (radial) port | Rejected. It needs a second setup, and the fitting would sit in the tine band. |
| | **vertical M5 barb from below at r 36, 180°** | **Chosen.** Clear of FST-TOP (r 30) and the tine band (barb hex reaches \|x\| 40.6). |
| Fiducials (R05) | on the Ø 80 rim | Rejected. The camera can reach r 37–40 only on the diagonals, at full fine-stage deflection (§I). |
| | **engraved crosses on the seat face at (±23.3, ±23.3)** | **Chosen.** Reachable with the coarse stage alone; used with no wafer loaded. |

## 2. Geometry

### 2.1 Stack (chuck frame: origin on the axis in the fine-stage seat plane, z = 227.4 mm above the granite)

| Level | z [mm] | Source |
|---|---|---|
| FST-TOP top face (seat plane), magnet top flush | 0 | ICD-08 8.5, `fst_cad.py` |
| ball centres / ball tops | 0.5 / 3.5 | ICD-08 8.5 |
| preload disc bottom (before shims) | 0.682 | §A |
| ball–pin contacts (45°) | 2.621 | §A |
| **chuck underside = vee-pin bottoms** | **2.182** | §A: pins flush, centre at 3.682, spacing 6.364 |
| vee slot ceiling (pin tops); ball clearance 1.68 | 5.182 | §A |
| top-plate ceiling (underside pockets end) | 9.075 | CAD (3.0 mm top plate) |
| locator-arm top | 10.575 | 1.5 mm under the wafer overhang |
| **seat top Z_s** | **12.075** | 12.6 − 0.525 |
| **wafer top = H_w** | **12.600 → 240.0 above the granite** | R07, ICD-08 8.2 |
| locator top | 15.675 (H_w + 3.075) | §H, R13 |

### 2.2 Parts

| Part | Description | Route |
|---|---|---|
| CHK-BOD | 6061-T6 body, bounding box 81.0 × 87.9 × 9.89 mm, 28.36 cm³ (76.6 g). Ø 80 seat, top plate 3.0 mm; underside pocket from r 9 to r 37.5 leaving a centre boss (Ø 18), 3 vee bosses (r 12–28, 14.4 wide), 6 radial ribs (3 mm) and the port boss (Ø 8). Grooves 1.6 × 0.5 mm at r 10/20/28/37 plus a radial groove at 180° (r 10→37). Ø 1.0 feed from the radial groove at r 36 into the M5 tap drill (4.5 deep from below). Centre: Ø 12.2 × 0.5 counterbore + M3 blind tap (6 deep) for the disc. 4 arms (6 wide, 3.5 thick, top at Z_s − 1.5) with Ø 3.4 holes for the locator screws. Fiducials: 2 engraved crosses, ±1 mm arms, 0.13 wide, 0.05 deep. | mill-carvera |
| CHK-LOC | PEEK block 4.5 (radial) × 6 (tangential) × 5.1 mm. Vertical contact face at r 50.3 up to Z_s + 0.6, then a 45° chamfer to r 53.3, flat top. M3 tapped from below (Ø 2.5 × 4). | mill-carvera (PEEK) |
| vee pins | 6 × Ø 3 × 12 hardened dowel (h6). Slots 3.0 wide (milled with a 1/16 in tool), 3.0 deep, at ±3.182 mm about each vee axis, r 14–26. The rib between each pin pair is relieved 1.8 mm deep over r 16.5–23.5 for the ball. | cots |
| preload disc | steel countersunk disc Ø 12 × 2 (magnet counterpart) + M3 × 5 FHCS, gap shims DIN 988 3 × 6 × 0.1/0.2 | cots |
| barb | M5 male barb for PU 4/2.5 tube, with sealing washer | cots |

## 3. How each requirement is met

### PRS-CHK-R01 Seat — meets by design; flatness by process and test
Seat Ø 80.0 (DR-04). Four concentric grooves plus one radial groove, 1.6 × 0.5 mm (1/16 in tool, DR-08). Field
corners at r 35.36 sit on the land inside the r 37 groove, and the outer seal land runs r 37.8–40 (§C). Flatness
≤ 5 µm: the face is cut on the Carvera, then hand-lapped on lapping film (9 µm, then 3 µm) on a float-glass plate,
removing ≤ 10 µm (§K). **Never lap on the metrology granite.** The grooves deflect the wafer by 0.6 nm at 60 kPa,
which is negligible (§C). Verification: an autofocus height map over the stage-reachable area (r ≤ 35, PRS-OPT-R05
repeat ≤ 1 µm), plus an optical flat under the 590 nm amber illuminator (0.295 µm per fringe) for the full Ø 80.
Whether to buy an optical flat is owner question Q7. The lap is a process risk because 6061 can embed abrasive;
the fallback is a JLCPCB CNC part with a ground face.

### PRS-CHK-R02 Mass ≤ 90 g — meets, 1.3 g margin
88.7 g (§B). That is the CAD body 76.6 g + locators 0.5 + pins 4.0 + disc 1.8 + screws 2.8 + barb 3.0 (barb is an
**UNVERIFIED** estimate). The margin is thin. If the barb comes in heavier, take 2 g off the arms or the rim
(rim 2.5 → 2.0 mm saves ≈ 1.6 g). Fine-stage payload with the wafer and tube end: 101.3 g ≤ 150 g (PRS-FST-R04).
Body CG (−0.21, 0.10) mm from the axis (CAD).

### PRS-CHK-R03 Locating — edge: meets; flat: not mechanically located (Q3)
Four fixed PEEK blocks at 55°, 125°, 225.6° and 314.4° cage the wafer edge. The angular gaps (70.0, 100.6, 88.8
and 100.6°) are all below 180°, so the wafer cannot escape. Contact radius 50.3 mm. Location band: 0.47 mm for a
Ø 100.0 wafer, 0.86 mm for Ø 99.5, 0.08 mm for Ø 100.5 (§H; the SEMI M1 diameter tolerance ±0.5 is **UNVERIFIED**).
Capture: a wafer edge landing anywhere up to r 53.3 meets the 45° chamfer and slides in (PEEK/Si µ ≈ 0.3 < 1).
That gives ±3.05 mm capture for the largest wafer, against R03's ±1.5 mm.
This uses the "PEEK pins" material and the capture of R03. It is neither "retractable pins" nor a "flat-finder
fence" (see 1.1 for why both fail here). **The flat is not located**: its angle comes from the WIO-PAL prealigner
chain (ICD-03 §3.3, ±0.5° at PRS before vision). The first pattern step is aligned to the stage, and every later
step is aligned to the scribed wafer fiducials (SW-VIS-R03), so the flat angle only affects how the pattern sits on
the wafer cosmetically. The flat chord (±19–20.5° about +Y) never reaches a locator (nearest at 31.6°, §J).
Proposed R03 wording: "wafer edge located by fixed PEEK locators outside the paddle footprint, capture ±1.5 mm;
flat orientation from the prealigner chain (ICD-03)". The owner decides (Q3).

### PRS-CHK-R04 Hold-down — meets by analysis; sensor via ICD-07 change
ICD-07 supplies −70 kPa(g), giving ≥ 60 kPa at the chuck (10 kPa margin, ICD-07 C7). Clamp force at 60 kPa is
59.9 N counting the grooves only, up to 269 N over the sealed area. With µ 0.15 (an assumed lower bound) the wafer
slips only at ≥ 9.0 N, 45× the 200 mN tool load (§C).
**Vacuum-present sensor:** S3 at the PRS station block (ICD-07 §7.5) reads −70 kPa(g) with a wafer and
−0.3 kPa(g) with the chuck open, a 70 kPa difference. This works **only if** a Ø 0.3 mm restrictor sits on the pump
side of valve V1. Without it the pump holds the line and both cases read the same (§D). The open-chuck leak through
the restrictor is 0.50 l/min. This is a change to ICD-07 (restrictor + V1 as a 3/2 valve that exhausts to air),
raised to PGM-REQ / ELC-IOB as Q8.

### PRS-CHK-R05 Fiducials — meets in function; location differs from "rim" (Q4)
Two engraved crosses (V-bit 30°, 0.1 mm tip, 50 µm deep, 0.127 mm wide) at (23.3, 23.3) and (−23.3, −23.3),
r 32.95, on the land between the r 28 and r 37 grooves. Both are inside the ±25 mm coarse travel with 1.7 mm
margin. They are 65.9 mm apart, so 20 nm tracking noise gives 0.43 µrad of rotation noise, against the 50 µrad of
PRS-OPT-R06 (§I). They are engraved before lapping and survive a ≤ 10 µm lap (§K). Use: stage-to-camera
calibration and chuck-position reference with no wafer loaded, and the bare-wafer scan of ICD-05 (chuck position,
then the wafer by mechanical location ±0.47 mm). With a wafer on the chuck they are covered. The Ø 80 rim is out of
camera reach except at full fine-stage deflection on the diagonals (r 39.6, §I), so "on the rim" cannot be met as
worded. Proposed plan.md wording is in Q4.

### PRS-CHK-R06 Swap — meets by design; repeatability by test
The seat follows ICD-08 8.5. The fine stage carries 3 × Ø 6 balls on a Ø 40 PCD at 90/210/330° with the Ø 10 × 3
N52 magnet. The chuck carries 3 radial vees made of Ø 3 hardened pin pairs, with centres 6.364 mm apart so the
contacts sit at 45° (CAD tangency error 0.000 µm), plus the steel disc. Preload is 4 N from the magnet
(**UNVERIFIED**, set by shims and measured) plus 0.96 N of weight. That gives 1.17 N per contact, a peak Hertz
pressure of 1002 MPa, 18× slip margin against 200 mN, and lift-off at 4.96 N against the 0.042 N vacuum-spiral force
(§E). A three-groove coupling repeats to well under 1 µm (Slocum 1992), against the ≤ 5 µm target. Test: 30 lifts,
reading the fiducial position each time. The thermal centre of a Maxwell coupling is the intersection of the vees,
which is the axis (R12).
The coupling has three-fold symmetry, so the chuck also seats rotated by ±120°. An engraved index line on the rim at
90° must line up with a mark on FST-TOP (a request to PRS-FST). SW-VIS catches a mis-clocked chuck because the
fiducials appear 120° away.
**6-inch variant (v2):** it keeps the same three vees, disc and port positions, so the fine-stage seat does not
change. Its mass must be re-checked against PRS-FST-R04 then.

### PRS-CHK-R07 Stack height — meets
Seat plane to wafer top is 12.600 mm for a 525 µm wafer, giving H_w = 240.0 mm (CAD and §A). Tolerance stack, all
of it on this part: vee-pin slot depth (±0.01), pin diameter (h6, −0.006), seat face (±0.02 after the lap), so the
±0.1 allocation is met. A 500–550 µm wafer moves H_w by ±0.025 mm, which the fine-stage Z absorbs.

### PRS-CHK-R08 Wafer hand-off — meets by CAD check; ICD-03 inputs (Q1, Q2, Q5)
* **Insertion:** the paddle enters along deck +Y from the front, between the bridge columns (inner faces at
  x = ±105, PR #7). The paddle frame Fp is then the chuck frame, and the flat (+Y in Fp, ICD-03) faces deck **+Y**.
  Approach height A = 15 mm (ICD-03). At Z_s + 15 the paddle (tine bottom Z_s + 12) clears the locator tops
  (Z_s + 3.6) and is still 19 mm under the objective front (H_w + 34).
* **Footprint check (CAD):** the tines (\|x\| 43–53, grown to 41.5–54.5 for the DR-03 ±1.5 mm error) and the root
  bar (y ≤ −44, grown to −42.5) were swept from Z_s − 6 to Z_s + 18. Overlap with the body, locators, pins, disc and
  barb is **0 mm³**. A self-test with the tines moved in to \|x\| 38 found an overlap of 946 mm³, so the check does
  detect collisions. Worst locator corner: \|x\| 40.48, y −41.25.
* **Coarse-stage load position:** mid-travel (chuck centre on the axis). It cannot move far enough to get out from
  under the bridge (±25 mm), so the hand-off takes place under the objective.
* **Constraints this sets on others:** the paddle root bar must stay at y ≤ −44 mm in Fp (ARM-WEE, Q2), and the tool
  dock in front of the axis (ICD-08 8.7) must be **empty** during a wafer hand-off, because a docked tool hangs in the
  paddle path (SW-ORC / PRS-DCK, Q5). The ICD-03 "≥ 8 mm proud in r 40–56" rule needs to read "outside the paddle
  footprint" (Q1).

### PRS-CHK-R09 Stiffness — meets by analysis
At 100 mN (§F), the six Hertz contacts (k_n 5450 N/mm, full 6-DOF stiffness matrix, load at the wafer top) give
0.044 µm vertical at the worst field corner and 0.033 µm lateral. A lower-bound cantilever of the top plate alone,
r 20→35.4 with the ribs ignored, adds 0.039 µm vertical. Totals are 0.084 / 0.033 µm against 0.125 / 0.05 µm.
Raising the magnet preload to 8 N with shims lowers the lateral figure to 0.027 µm. At the nozzle's 1.0 N placement
force the chuck moves 0.84 µm vertically, which the 3–5 mm nozzle compliance absorbs (PRS-T4N-R03). These figures
count against the PRS-FST-R05 budget, which is measured at the wafer (Q6).

### PRS-CHK-R10 Vacuum timing — meets by analysis with the ICD-07 change
Line volume is 5.60 cm³ (§D). Through the Ø 0.3 restrictor the line reaches −60 kPa in **0.61 s** (target ≤ 2 s).
Release through the V1 exhaust (effective Ø 0.8, **UNVERIFIED**) takes **0.087 s** to reach −0.1 kPa(g), where the
residual pull of 99 mN roughly equals the wafer's weight; the tube adds only a 1.1 kPa drop. If the vent went back
through the restrictor it would take 0.62 s and fail, which is why the restrictor goes on the pump side of V1.
Discrimination is 70 kPa (target ≥ 30).

### PRS-CHK-R11 Field support — meets
Both fields' corners sit at r 35.36 (patterning and placement, D1). The outer groove's inner edge is at r 36.2, so
the fields lie entirely on the sealed, grooved seat (§C). The seat is fixed to the stage, so this holds at every
stage position.

### PRS-CHK-R12 Thermal — meets by design
The fixed point is on the axis (radial vees). A uniform temperature change moves the field centre by 0 µm/K and the
field corner radially by 0.84 µm/K; over the SYS-013 ±0.5 °C band that is ±0.42 µm. Vertical growth is 0.24 µm/K,
which autofocus takes out (§G). Chuck-to-wafer differential growth is handled by fiducial re-registration (SW-VIS).

### PRS-CHK-R13 Keep-out above the wafer — meets
Inside r 50 nothing stands above the wafer top. The locators (r 50.3–54.8) rise to H_w + 3.075 mm (≤ 3.5). Tool
designers (PRS-T1S/T2P/T3D/T4N) must keep tool bodies above H_w + 3.5 at r ≥ 50 around the four locator azimuths,
or anywhere outside r 50, when working at the field edge. This goes into ICD-02 through PRS-DCK.

## 4. Interfaces

| Interface | Where | Content |
|---|---|---|
| FST ↔ CHK seat | ICD-08 8.5 (adopted unchanged) | 3 balls/vees at 90/210/330° on Ø 40, magnet + disc, gap 0.5 mm by shims; index mark at 90° (new, request to PRS-FST) |
| Stack | ICD-08 8.2 | seat plane → wafer top 12.6 mm, H_w = 240.0; resolves `TBD-PRS-CHK` |
| Vacuum | ICD-07, PRS-FST R09 | M5 barb at r 36, 180°, pointing down, for PU 4/2.5 (the fine-stage spiral ends at the FST-TOP notch, r 29, 180°); S3 + Ø 0.3 restrictor on the pump side of V1 (3/2, exhausting) is a proposed ICD-07 change |
| Wafer hand-off | ICD-03 | PRS row: seat Ø 80, 4 edge locators, insertion +Y from the front, flat to deck **+Y** (the ICD currently says −Y, `TBD-PRS-CHK`), A = 15, root bar y ≤ −44 (to ARM-WEE), dock empty during hand-off |
| Chuck fiducials | ICD-05 | (±23.3, ±23.3) crosses on the seat face, chuck frame |
| Tool envelope | ICD-02 | keep-out of R13 |

Proposed ICD changes go to PGM-REQ (MCORE-61) in a separate PR, as AGENTS.md §3 requires. They are listed in this
unit's PR for the owner.

## 5. Fabrication routes (cheapest legal route per part)

* **CHK-BOD, Carvera Air, 6061-T6.** It is in the metrology loop (DR-01: metal only) and needs a lapped face.
  The part is 81 × 88 × 10 mm, inside 300 × 200 × 130. Stock is 100 × 100 × 12.7 plate with 2 × Ø 4 tooling dowel
  holes in the stock margin, which register the second setup (DR-08). Op 1 (underside): pockets, vee slots
  (1/16 in tool), relief slots, counterbore, M3 and M5 tap drills, arm undersides. Op 2 (top, flipped onto the
  dowels): face, grooves, feed hole, fiducial engraving, then the profile cut to free the part. Then lap, tap,
  press the pins, fit the disc and locators. Internal corners are r 0.8 (1/16 in) in the slots and r 1.6 (1/8 in)
  in the pockets. The CAD draws sharp corners; the CAM adds the tool radius. Pocket depth 6.9 mm is ≤ 4 × 3.175.
* **CHK-LOC, Carvera, PEEK.** A small 3-axis part with a 45° chamfer from a 90° chamfer mill. Six made (2 spare).
  Printing is not allowed because the part touches the wafer (cleanliness) and PEEK is named in R03.
* **COTS:** dowel pins, disc, screws, shims, barb. Prices are blank until PGM-BOM quotes them; nothing is ordered
  by this design.

## 6. Build and verification notes (for 04-build / 05-verification)

1. Machine the body, deburr, lap (§K), check flatness, clean (IPA).
2. Press the vee pins with a flat arbor so they sit flush with the underside. Check that the three pin-pair top
   lines are coplanar within 10 µm (height gauge).
3. Fit the disc with no shim, seat the chuck, measure the gap (feeler) and the lift-off force (spring gauge), and
   shim to 0.5 mm / ≈ 4 N. Record the force: it closes the UNVERIFIED magnet figure.
4. Fit the locators (M3 × 6), check contact radius 50.3 ± 0.05 with a Ø 100.6 ring gauge or calipers across pairs.
5. Tests: R01 flatness map, R04 slip (200 mN, < 1 µm), R06 30 re-seats, R10 sensor reading open/closed and timing,
   R08 20 paddle hand-offs (M3 evidence), R03 placements at ±1.5 mm offsets.

## 7. Risks and open questions

| # | Item | Plan |
|---|---|---|
| Q1 | ICD-03 "≥ 8 mm proud in r 40–56" vs edge locators | ICD-03 wording "outside the paddle footprint", PGM-REQ |
| Q2 | Root-bar position of the paddle (TBD-ARM-WEE) | Input to ARM-WEE: y ≤ −44 mm in Fp |
| Q3 | R03 flat location | Owner to accept the prealigner chain or ask for an active pusher (adds a vacuum or air line through the spiral) |
| Q4 | R05 "on the rim" | plan.md wording: "on the seat face within the coarse-stage reach" |
| Q5 | Dock must be empty during a wafer hand-off; flat faces deck +Y at PRS | SW-ORC sequencing; ICD-03 PRS row |
| Q6 | Chuck share of the PRS-FST-R05 stiffness budget | Note at the PRS-FST review; 8 N preload option |
| Q7 | Optical flat for R01 (≈ Ø 100, λ/4) or autofocus map only | Owner; recommendation: autofocus map first, buy the flat only if the map is inconclusive |
| Q8 | ICD-07: Ø 0.3 restrictor on the pump side of V1; V1 is a 3/2 exhausting valve | PGM-REQ / ELC-IOB |
| U1 | Magnet pull 4 N, barb mass, V1 exhaust Ø 0.8, SEMI diameter/flat tolerances, PEEK/Si friction | UNVERIFIED; each closes by datasheet or measurement in 04/05 |
| U2 | Mass margin 1.3 g | Lightening options in R02 |
| U3 | Lapping 6061 to ≤ 5 µm | Process risk; fallback: JLCPCB CNC with a ground face |
