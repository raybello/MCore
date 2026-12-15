# ARM-WEE · Wafer end effector (fork paddle) — Design

| | |
|---|---|
| Unit | ARM-WEE, Plane: [MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/) (ARM-WEE), gate M3 |
| Author | agent:claude-arm-wee, 2026-12-14 |
| Requirements | `../01-requirements/requirements.md` (R01–R05 from plan.md 6.2.3, R06–R18 added) |
| Inputs | ARM-ATC (PR #58), ARM-INT (PR #34), PRS-CHK (PR #15), PRS-DCK (PR #28), CTS-SPN (PR #51), WET-EXH (PR #50), CUR-HOT (PR #53), FRM-ENC (PR #56); ICD-03, ICD-04, ICD-07 §7.5 |
| Parameters | `calcs/wee_params.py`: every number of the CAD and the calcs, and the Fp ↔ Fm transform |
| Calcs | `calcs/wee_calcs.py` → `wee_calcs_output.txt` (sections A–P, quoted as calcs A … P); `calcs/wee_arm_check.py` → `wee_arm_check_output.txt` (arm check H, W, V, P, K, K2) |
| CAD | `cad/wee_cad.py` → `cad/ARM-WEE-M01/M02/P01.step`, `cad/ARM-WEE_handoff.step` (Fp, with wafer), `cad/export/ARM-WEE.step` + `.glb` (Fm, ADR-0018), `cad/cad_report.json` (masses and the ICD checks); placement in `00-program/layout/placements.yaml` (rack slot 5) |
| Visuals | `img/` (renders and GIFs by `tools/render.py`, plots by `img/render_wee.py`), §10 |
| BOM | `bom.csv`: **$79 against the $45 allocation** (`00-program/bom/cost-allocations.md`): $34 over, accepted at the design review (Q8) and carried into the MV cost-down study |

## 1. What it is

The fork is two milled 6061 parts on the ARM-ATC tool plate:

* **WEE-M02 paddle**: a 2.5 mm plate (4 mm stock faced both sides) with two tines, a root bar and a tail. Three
  static-dissipative PEEK vacuum pads stand 0.5 mm proud, so the fork is **3.0 mm thick over its whole footprint**.
  A vacuum groove on the underside, closed by polyimide film, feeds the pads.
* **WEE-M01 neck**: a flange on the ATC-TP plate, a strut and a base pad bolted on the paddle tail. It carries the
  ARM-INT fork pose through ARM-ATC's 5° wedge, so the wafer is level, 170 mm ahead of and 60 mm below the flange.
  Three tabs under the flange carry the rack vees.

Fork with its plate: **159 g** (cap 180 g, calcs K). Every made part is Carvera 6061 or PEEK (R17).

![Assembly](img/wee_assembly.png)

```
 Top view, paddle frame Fp (mm)                         Side view (Fp), level at a hand-off
            tine tips y +28 (full R5)                        flange (ARM-ATC master, 5 deg wedge)
       ┌─┐                     ┌─┐                              ╲  T (15.9, -142.5, 45.2)
       │▬│ pad (+-45.5, 16.8)  │▬│  stadium 8 x 2.2,              ╲ ATC-TP plate (Fm z = -a)
       │ │      ( wafer )      │ │  slot 6 x 0.8                  ╲ flange Ø48 + 3 rack tabs
       │ │  flat toward +Y     │ │                                 ╲strut
  x=±53│ │ ±43 inner span 86   │ │                            ┌─────╲──┐ base pad 32x26x7
       │ └──────────▬──────────┘ │ root pad (0, -48.5)    ────┴────────┴──────────────── paddle 2.5 + pads 0.5
       │      root bar y -62..-44│                            y -132   y -103         y -44     y 0     y +28
       └──╲                ┌─────┘ tail x 19..53 to y -132
           ╲───────────────┘   base pad + M5 port at y -116
```

**How it handles a wafer (ICD-03 §3.4).** The arm brings the wafer on the pads above the seat, comes down at
≤ 5 mm/s until the pads are at the seat top Z_s, and V6 vents the pads (30 ms, calcs D). The paddle goes on to Z_s − 3,
retreats along −heading and lifts. A pick is the same path backwards: vacuum is confirmed on S5 (wafer: −69 kPa(g);
no wafer: −0.05 kPa(g)) before the seat releases its vacuum.

![Place sequence](img/handoff_place.gif)

## 2. Results against the requirements

| Req | Design | Result | Status |
|---|---|---|---|
| ARM-WEE-R01 form | 4 mm 6061 faced to 2.5 + 0.5 pads; span 86.0 | 3.0 mm incl. pads over the whole footprint; inner span 86.0 (CAD, calcs A) | meets (I) |
| ARM-WEE-R02 contact | 3 ESD-PEEK stadium pads on r 48.5; land r 47.4–49.6 | nothing else within 0.40 mm of the wafer (calcs G); contact r ≥ 47 for a wafer up to ±0.40 mm off centre (calcs B) | meets (I, A) |
| ARM-WEE-R03 retention | 3 × 10.6 mm² effective vacuum area; S5 with a Ø0.3 restrictor at a forearm tee | **× 3.6** on 1 g at 50 kPa and μ 0.20 (× 1.7 on the slot-only bound: thin, §8); loss of one pad seen in **8 ms** (≤ 50) | meets (A); T in 05 |
| ARM-WEE-R04 cleanliness | backside edge band only, vertical place/pick, lapped PEEK land, bare 6061 cleaned in IPA | land pressure 0.06 MPa; 11 µm thermal slide on a cooling 115 °C wafer (calcs G) | design; T in 05 (20 transfers, microscope) |
| ARM-WEE-R05 tine sag | 2.5 mm paddle, 72 mm tines from a 106 mm root bar | **0.031 mm** at the pads, 1 g + 1 m/s² (× 10); first mode 88 Hz (calcs F) | meets (A); T in 05 |
| ARM-WEE-R06 geometry | tines \|x\| 43–53, tips y +28, root y ≤ −44, pads at the ICD positions | 0 mm³ of fork between the tines at y > −44; tips 2 mm inside the +30 that CTS-SPN / CUR-HOT used | meets (I) |
| ARM-WEE-R07 pose | neck built from `fp_from_fm()` (ARM-INT allocation + 5° wedge) | the TCP of the arm model and of the CAD agree to < 1 µm (assert in `wee_arm_check.py`) | meets (A) |
| ARM-WEE-R08 changer | ATC-TP, 3 × M3, U1 face seal, ID 22 kΩ | 0 mm³ in the Ø49 × 7 keep-out; U1 bore in the plate requested (Q2) | design |
| ARM-WEE-R09 PRS dock | everything over station y −100…−25 is the 2.5 mm paddle | max Fp z 0.0 vs 6.2 allowed at A = 15 (calcs A); PRS path score 0.66 | meets |
| ARM-WEE-R10 contact rules | backside band, vertical moves only | §6 | meets (I) |
| ARM-WEE-R11 hot wafers | PEEK pads (Tg 143 °C), polyimide film 260 °C | paddle +2.4 K per hot hand-off; pads at 115 °C (calcs I) | meets (A) |
| ARM-WEE-R12 ESD | ESD PEEK pads, bare 6061, ground lead to pad-PCB GND | τ 0.01–140 ms through 1e5–1e9 Ω (calcs J) | design; ground path needs Q2 |
| ARM-WEE-R13 mass | CAD + COTS | **159 g** with the plate (cap 180); arm load 334 g = 22 % of 1.5 kg (calcs K) | meets |
| ARM-WEE-R14 arm reach | ARM-INT model + designed fork + wafer, FRM-ENC scene | PRS, CUR, CTS pass on their paths; **WET, WIO prealigner and WIO cassette pass only on the new paths of §5 (Q3, Q5)** | meets with Q3 / Q5 |
| ARM-WEE-R15 vacuum circuit | V6 3/2 exhausting + Ø0.3 restrictor + S5 at a forearm tee | 69 kPa discrimination; 8 ms loss detection; 30 ms release (calcs D) | meets (A) |
| ARM-WEE-R16 rack | 3 radial vees on r 40 at 40/140/230° | CG 15.2 mm inside the vee triangle; slot 5 path 0.68; the paddle hangs outside the RCK zone (Q4) | design; Q4 |
| ARM-WEE-R17 fabrication | all made parts Carvera (6061, PEEK) | §13 | meets (I) |
| ARM-WEE-R18 safety | no electrics, R5 tips, edges broken | strength ≥ × 94 on yield at 3 g (calcs E, O) | meets (A) |

## 3. Parts

| Part | What | Route | Why this route |
|---|---|---|---|
| WEE-M02 paddle | 106 × 160 × 2.5 from 4 mm 6061, pad pockets, underside groove + film recess, M3 countersinks | Carvera 6061 | R01; faced both sides for a flat, stress-relieved blade; groove on the same machine |
| WEE-M01 neck | flange Ø48 + 3 tabs to r 46 with vees, strut, base pad 32 × 26 × 7, U1 gland and M5 port | Carvera 6061 | 3 setups, face A on the WEE-FIX angle block (65° tilt, 30° yaw) |
| WEE-P01 pads × 3 (+3 spares) | ESD PEEK stadium 8 × 2.2 × 1.1, slot 6 × 0.8 × 0.15, Ø0.8 hole, press fit | Carvera PEEK | wear part; tops fly-cut coplanar in place |
| WEE-FIX | angle block for the neck's face-A setup | Carvera 6061 offcut | build aid |
| WEE-C01…C06 | 2 M5 × Ø3 push-in fittings, 60 mm PU tube, screws and dowels, polyimide film, AS568-001 O-rings, ground lead | COTS | `bom.csv` |
| (ELC-IOB) S5, restrictor | paddle sensor S5 and Ø0.3 restrictor on the forearm tee, specified here, bought on the ELC-IOB budget (Q8) | COTS | ICD-07 S5 / V6 (Q7) |

**Vacuum path.** U1 on the ATC-TP → AS568-001 face seal in the neck flange → Ø1.6 bore → M5 push-in fitting → 60 mm
PU tube → fitting on the base pad → Ø1.6 bore → O-ring at the base/paddle joint → underside groove (297 mm,
1.2 × 0.8) → Ø0.8 hole through each pad → 6 × 0.8 slot in the land. Volume 506 mm³.

**Assembly.** Press the pads into the paddle and fly-cut their tops. Bond the film over the groove. Bolt the base pad
on the paddle (3 × M3 flat head from below, 2 dowels, O-ring). Fit the fittings and the tube. Bolt the neck to the
ATC-TP with 3 × M3 × 10 (the fourth hole sits under the strut and stays empty, calcs E). Fit the ground lead.

![Parts: paddle](img/part_M02_paddle.png)
![Parts: neck](img/part_M01_neck.png)

## 4. Interfaces

**Interface T (ICD-04 §4.3; ARM-ATC R14).**

* One ATC-TP plate made by ARM-ATC, 4 × M3 tapped on a 30 mm square. The fork uses 3 of them: the −x−y hole sits
  under the strut, with no key access. 3 × M3 hold the joint with × 275 on opening at 3 g (calcs E).
* Everything of the fork stays inside Ø49 down to 7.0 mm under T: flange r 24 to z −7.5. The tabs start below.
* **U1 through the plate (Q2):** the current ATC-TP has seal flats but no bore. The fork plate needs a Ø1.5 bore at
  Fm (−6, 6) and a flat underside for the fork's AS568-001 face seal.
* ID: 22 kΩ on the plate's pad PCB (ARM-ATC code for the fork).

**Fork pose (ARM-INT §4.3 with the ARM-ATC wedge).** `wee_params.fp_from_fm()` builds the transform from the
ARM-INT numbers (30° pitch, −30° crank, 170 / 60 mm) and the 5° wedge. Interface T sits at Fp (15.9, −142.5, 45.2).
The arm check asserts that the arm model's TCP and the CAD's wafer centre coincide.

**ICD-03 §3.2 (paddle).** Span 86.0, tines \|x\| 43–53, root at y ≤ −44, pads at (±45.5, 16.8) and (0, −48.5), pad
tops 0.5 proud. Three refinements go to PGM-REQ (Q1):

* tine tips y +28 (was open; CTS-SPN and CUR-HOT assumed ≤ 30);
* stadium pads 8 × 2.2 instead of round: a round pad cannot stay in the 3 mm band and still hold vacuum (calcs B);
* the minimum retreat is **55 mm** (calcs L).

**ICD-07 §7.5 (V6, S5; Q7).**

* V6: 3/2 valve exhausting when off.
* Ø0.3 restrictor and S5 on a tee on the forearm, ≤ 0.35 m of tube from U1: loss detection 8 ms, release 30 ms.
* With the tee under the deck (2 m): detection 36 ms (still ≤ 50) but release 131 ms.

**Rack (ICD-04 §4.6, ARM-RCK; Q4).** In the rack the master axis is vertical, so the paddle hangs 65° down and
reaches 169 mm under the plate. Three radial 90° vees under the tabs (r 40, 40/140/230°) sit on three cradle balls.
The vees are **2.0 mm deep** and the tabs have 1.5 × 45° lead-in chamfers on their lower side edges (ARM-RCK review Q4,
[MCORE-203](https://plane.raybello.com/voltpak/browse/MCORE-203/), applied 2026-12-15 in `wee_params.py` / `wee_cad.py`:
neck 81.48 → 80.92 g, fork 158.8 g). 1.3 mm of the 3.3 mm tab stays above the vee apex.

![Neck before / after MCORE-203, from below: 2.0 mm vees and 1.5 mm tab chamfers](img/M01_neck_vee_diff.png)

* The fork's centre of mass (incl. plate) lies 15.2 mm inside the vee triangle, so gravity holds it (calcs N).
* A Ø8 column under every vee is free of fork parts down to z −70, so the cradle posts can reach the vees.

![Rack pose](img/wee_rack_pose.png)

## 5. Arm reach and clearance (R14; `calcs/wee_arm_check.py`)

**Model.** The ARM-INT model is used unchanged (URDF, collision points, 200 mm riser, study rules). The scene is
FRM-ENC's (PR #56): CUR-HOT, CTS-SPN, the WET-EXH wall and shutter, the moved rack slots, the real walls and roof, and
every enclosure body. The changer is ARM-ATC's master with the wedge.

**What is new here.** ARM-INT and ARM-ATC modelled the fork as a line of r 8 mm points from T to the paddle root.
Here the tool is the designed fork: paddle outline, neck, tabs, strut, base and fittings, plus the 100 mm wafer on the
loaded segment. It is 1,877 points on a 4 mm grid with r 4 mm, so the paddle is modelled 2.75 mm thicker than it is.
Every path runs in 3 mm steps with continuous IK.

![Hand-off summary](img/handoff_summary.png)

| Path (designed fork, wafer on the descent) | ARM-INT fork model | Designed fork | Worst point | Result |
|---|---|---|---|---|
| PRS chuck (A 15, 130 mm retreat along −Y) | 0.66 | **0.66** | 108 mm to the walls | pass |
| CUR hotplate (design path, lid open) | 0.45 | **0.56** | 31.2 mm to the rack | pass |
| CTS coater (design path) | 0.04 | **0.04** | joint margin 10.4° (CTS-SPN's known minimum) | pass |
| WET spin-etch, ARM-INT 130 mm retreat | −0.24 | **−1.19** | paddle tail −3.8 mm into the CTS lid at 130 mm | FAIL |
| **WET spin-etch, heading 166°, retreat 60 mm (proposed, Q3)** | — | **0.11** | joint margin 11.1° on the lift; 58.5 mm to other bodies; 6.2 mm to the shutter opening edge | pass |
| WIO prealigner (240, 80), ARM-INT allocation | 0.40 | **−1.08** | wafer 1.6 mm from the front wall (rule 30) | FAIL |
| WIO cassette slot 1 / 9 (105, 80), ARM-INT allocation | 0.14 / 0.64 | **−1.13** | wafer and tines 0.1 mm from the front wall | FAIL |
| **WIO prealigner (240, 120), heading −75°, retreat 70 (proposed, Q5)** | — | **0.14** | 22.8 mm to the CUR lid | pass |
| **WIO cassette (130, 120), seats z 180–220, heading −110°, retreat 90 (proposed, Q5)** | — | **0.12 / 0.20** | 22.5 mm to the CUR lid (slot 1) | pass |
| RCK slot 5: couple, lift 60 with the hanging fork, yaw 90 | — | **0.68** | 33.5 mm to the WIO cassette | pass |

![Clearance along the paths](img/arm_path_clearance.png)

**What changed against the earlier checks.**

* **WET (Q3).** ARM-INT's 130 mm straight retreat already failed on joint margin (MCORE-150). With the real paddle the
  tail also enters the CTS lid at 130 mm. The paddle needs only 55 mm (calcs L), so a seat-sized **60 mm retreat at
  heading 166°** passes every rule. It is the WET equivalent of CTS-SPN's 60 mm. The paddle, neck and wafer pass the
  150 × 100 shutter opening with 6.2 mm to its edge. Joint margin 11.1° is thin (§8).
* **WIO (Q5).** At ARM-INT's allocations (y 80) the wafer reaches the real front wall (inner face y 30). ARM-INT's
  model never carried a wafer. The scan in arm check V shows:
  * seat y 100 still fails the 30 mm wall rule;
  * the prealigner passes at **(240, 120)**, heading −75°, retreat 70;
  * the cassette passes at **(130, 120)** with the used seats raised to **z 180–220** (ICD-03 §3.4 already names
    raising the seats 20 mm as an option), heading −110°, retreat 90.
  * WIO-CAS and WIO-PAL are at requirements; these are design inputs for them, not a WIO design.
* **PRS (own station, arm check P).** At the A = 15 approach the wafer top comes within **4.0 mm** of the bridge plate
  underside. That uses PRS-MFR's worst-case 260 mm clear height. The paddle stays under the dock bar: max Fp z 0.0
  against 6.2 allowed (calcs A). The PRS-DCK arms underside is 22.7, the same as the pad (PRS-DCK design §2); the end
  blocks at \|x\| ≥ 106 are outside the paddle.
* **Rack (Q4, arm check K / K2).** No slot keeps the hanging paddle inside the RCK zone. In slot 5 at yaw 90 it hangs
  over x 132–314, y 186–264, down to deck z 28. That is 34 mm from other stations, but it leaves the zone at
  x < 155, and it is only 2.3 mm from slot 1's 80 × 80 tool envelope (an envelope, not a real body). Slot 6 would hang
  into the arm base. ARM-RCK must reserve this bay (Q4).

**Retreat lengths (calcs L).** The tines leave the wafer after 55.0 mm. That gives 5.0 mm margin on the CTS-SPN 60 mm,
35 on CUR-HOT 90, 35 on WIO 90 and 15 on the proposed WIO prealigner 70.

## 6. Requirement by requirement

### ARM-WEE-R01 / R06 Form and geometry (calcs A)

* The 4 mm stock is faced both sides to 2.50 ± 0.03 (flatness ≤ 0.05), so the whole footprint (tines, root bar and
  the level tail under the PRS dock) is 2.5 + 0.5 = 3.0 mm.
* The root bar and the tail stay 3.0 mm thick too: the seats are only ≥ 8 mm proud under the whole footprint
  (ICD-03 §3.3). CUR-HOT's root cut is 8.1 deep, so a 4 mm root would leave 0.7 mm instead of 2.
* The inner tine/root corners are R0.8 reliefs cut into the root bar, so nothing stands inside the footprint
  (0 mm³ between the tines at y > −44).

### ARM-WEE-R02 / R10 Contact (calcs B, G)

**Pad shape.** A round pad that fits the r 47–50 band is ≤ Ø3. Its vacuum area is too small for R03. So the pads are
**stadiums 8 × 2.2** laid tangent to the edge:

* the land covers r 47.4–49.6, and the 6 × 0.8 slot r 48.1–48.97;
* a wafer up to **±0.40 mm** off centre keeps the land at r ≥ 47 and the slot under the flat backside (≤ 49.7);
* placed wafers are within ±0.3 (arm ± 0.2, prealigner ± 0.1). The cassette pick depends on how well the cassette
  centres the wafer (Q6).

**Clearance to the wafer.** Every other fork surface is ≥ 0.40 mm under the wafer, after bow 40 µm, sag 11 µm and the
pad-height tolerance 0.05.

**The flat.** The flat (toward +Y, \|x\| ≤ 16.25) is never over a pad.

**Stability.** The wafer CG is 16.8 mm inside the pad triangle.

### ARM-WEE-R03 Retention (calcs C)

* **Effective area.** 10.6 mm² per pad (the slot plus half the land, the usual linear pressure drop across a lapped
  land).
* **Clamp.** 1.59 N at 50 kPa and 2.07 N at 65 kPa.
* **Lateral hold.** With μ 0.20 (PEEK on an etched Si backside, UNVERIFIED) the hold is **× 3.6** on 1 g at 50 kPa
  (R03 asks × 3), and × 4.6 at the expected 65–69 kPa.
* **Lower bound.** Counting the slot alone gives × 1.7–2.7. This is the thin margin of the design (§8); the 05 test
  measures it.
* **Vacuum lost.** In transfer (≤ 1.0 m/s², ARM-INT-R03) the hold is × 35. With vacuum lost, friction alone holds up
  to 1.96 m/s².

### ARM-WEE-R04 Cleanliness

* Contact only on the backside band, only vertical motion, PEEK land pressure 0.06 MPa, no sliding during a hand-off.
* The polished / film face is never touched.
* Bare 6061 (no anodise to craze at 115 °C) is ultrasonically cleaned in IPA. The pads are wear parts (3 spares).
* A 115 °C wafer cooling on the pads slides 11 µm at the land: vacuum goes off within 0.3 s of the placement.
* Test: 20 transfers per station, microscope count ≤ 10 particles ≥ 1 µm (ICD-03 §4).
* The wafer at WET is spin-dried before the pick. The paddle is never wetted (DR-05 does not apply), but it passes
  through the WET opening; the 05 test inspects it for corrosion after WET cycles.

### ARM-WEE-R05 Sag (calcs F)

* Beam model of the paddle (variable width) clamped at the base pad, plus the neck strut: **0.031 mm** at the pads at
  1 g + 1 m/s² (R05 ≤ 0.3, × 10). The tines alone add 3 µm.
* First mode about 88 Hz, far above the ARM-INT ramp rate.

### ARM-WEE-R11 Hot wafers (calcs I)

* **Soft bake (115 °C place and pick).** The pads see 115 °C (ESD PEEK: Tg 143 °C, service ~200 °C, UNVERIFIED per
  grade). The polyimide film is rated 260 °C.
* **Paddle temperature.** The paddle takes 5.7 W from the plate during the ≤ 10 s dwell and 1.2 W through the pads:
  +2.4 K per hot hand-off. It stays < 40 °C.
* **Cure pick** at ≤ 60 °C adds nothing.
* **Choice: vacuum over edge grip.** An edge grip needs a moving finger on the fork, power across the changer, and a
  contact on the wafer edge, which would hit the PRS edge locators and the CUR guides at r 50.3. A vacuum pad on the
  backside band is passive, and it is the plan's R02. Hot wafers do not change this: the pads stay cool enough and
  the wafer is never gripped harder than its own vacuum.

### ARM-WEE-R12 ESD (calcs J)

* **Path to ground.** Wafer → ESD PEEK pad (1e6–1e9 Ω/sq class) → bare 6061 paddle and neck → ground lead under a
  plate screw → ATC-TP pad PCB GND (pin 2) → arm ground. The ATC-TP and the master faces are anodised, so the lead is
  needed (Q2).
* **Decay.** τ ≤ 140 ms (139 pF).
* **Test.** Resistance pad-to-ground 1e5–1e9 Ω, and charge decay with a charged-plate monitor.

### ARM-WEE-R13 Mass (calcs K)

| Item | Mass |
|---|---|
| Made parts (CAD) | 125.8 g |
| COTS (est.) | 13.3 g |
| ATC-TP plate | 20.3 g |
| **Fork total** | **159 g** (cap 180) |
| With the wafer and the master | 334 g (ARM-INT-R08 ≤ 600; 22 % of the B601-DM's 1.5 kg) |

### ARM-WEE-R15 Vacuum circuit (calcs D)

* **Circuit.** V6 (3/2, exhausting) → Ø0.3 restrictor → S5 tee → 0.35 m PU Ø4/2.5 → U1. The same arrangement as the
  PRS chuck line (ICD-07 §7.5 V1 / S3).
* **Readings.** −69 kPa(g) with a wafer, −0.05 kPa(g) open.
* **Timing.** One pad lifting: S5 above −50 kPa(g) in 8 ms. Wafer gone: 2.7 ms. V6 venting: pads above −5 kPa(g) in
  30 ms.
* **Air.** The paddle draws 0.5 l/min from the header when open.

### ARM-WEE-R16 Rack (calcs N, arm check K)

* Three vees, CG inside the triangle by 15.2 mm, 0.94 N on the heaviest vee.
* The master couples from above, as for every tool.
* Cradle balls, posts, the presence sensor and the hanging bay are ARM-RCK's (Q4).

### ARM-WEE-R18 Strength (calcs E)

| Case | Value | Factor |
|---|---|---|
| Tine at the root, 3 g | 1.1 MPa | × 249 on yield |
| Tail at the base pad, 3 g | 2.9 MPa | × 94; × 89 in fatigue at 1.1 g |
| Neck strut, 3 g | 0.33 MPa | × 838 |
| Plate screws | 4.9 N worst | × 275 on joint opening |
| Snag at a tine tip | 40 N out of plane / 160 N in plane | yield load |

**Snag.** The ARM-INT collision threshold must stay below 40 N at the TCP. The tine is a sacrificial part; a spare
paddle is cheap.

## 7. Software and control

* `pick(station)` / `place(station)` (ARM-INT §7) run the ICD-03 §3.4 sequence with the paths of §5 and check S5
  at each step:
  * pick: vacuum at the pads ≤ −50 kPa(g) before the seat releases;
  * place: vent, wait for S5 > −5 kPa(g), then go down to Z_s − 3.
* **Fault.** S5 above −50 kPa(g) while carrying → `ARM_E06` (vacuum lost): controlled stop at ≤ 1.0 m/s².
* **Tool check.** The fork ID (22 kΩ) is checked after coupling.

## 8. Compliance and safety (IEC/UL 61010-1, ADR-0020; calcs O)

| Item | Value | Basis |
|---|---|---|
| Electrical | none on the fork (ground lead only); S5 at 5 V on the arm side | 61010-1 6; DR-10 |
| Sharp edges | tine tips full R5, all edges broken 0.3 × 45° | 61010-1 8.2.1 |
| Hot surfaces | paddle < 40 °C; 115 °C wafers only inside the closed, interlocked cell | 61010-1 10.1 |
| Moving parts | the arm's (ARM-INT, SAF-HAZ); fork 0.16 kg | 61010-1 7.3 |
| Falling wafer | friction holds at the 1.0 m/s² limit; `ARM_E06` stops the arm in ≤ 50 ms | SAF-HAZ FMEA input |

**Thin margins (flagged):**

* **Retention on the slot-only bound** × 1.7–2.7 against × 3 (× 3.6 on the effective area). Test in 05; if it is short,
  go to a 6.6 × 1.0 slot (calcs C) or raise the vacuum.
* **PRS bridge plate** 4.0 mm above the wafer at A = 15, if the bridge sits at its lowest 260 mm. A = 10 gives 9 mm
  (Q1).
* **WET joint margin** 11.1° (rule 10°) on the proposed path.
* **CTS joint margin** 10.4°: CTS-SPN's known minimum, unchanged by this unit.
* **Rack** 2.3 mm to slot 1's 80 × 80 envelope, and outside the RCK zone (Q4).
* **Cassette centring** ±0.4 mm for the edge-exclusion rule (Q6).

## 9. Cost (AGENTS.md 4a)

**BOM $79 vs allocation $45 (cost-allocations.md): $34 over.** All lines are allowances, not quotes. Decision Q8
(design review, 2026-12-14): S5 and its restrictor move to the ELC-IOB budget (its allocation +$18), and the +$34 is
carried into the MV cost-down study (`allocations.py` OVERRUNS table).

| Line | Amount | Basis |
|---|---|---|
| 6061 stock (4 mm plate + 76 mm bar) | $28 | allowance |
| Static-dissipative PEEK sheet | $25 | allowance |
| Fittings, tube, film, O-rings, screws, ground lead | $26 | allowance |

**Levers:**

* 6061 from PRS / ATC offcuts: −$28.
* S5 and the restrictor carried by the ELC-IOB sensor budget, as the other station sensors S3–S8: −$18 (**done**, Q8).
* Plain PEEK instead of ESD PEEK: −$17. Not recommended: it gives up R12.

`allocations.py` now covers ARM-WEE's milled lines with WEE-STK, like ATC-STK. Re-run at the design review on main:
projected cell $19,378 → **$19,430** (ARM-WEE $79 + S5 $18 on ELC-IOB). The MV recovery share for ARM-WEE is $40.

## 10. Visuals and how to regenerate

| File | What | Command |
|---|---|---|
| `img/wee_assembly.png` | iso, iso-left, front, top with a wafer (Fp, level) | `python3 tools/render.py assembly …/cad/ARM-WEE_handoff.step --unit ARM-WEE --views iso,iso-left,front,top` |
| `img/part_M02_paddle.png`, `part_M01_neck.png`, `part_P01_pad.png` | made parts | `tools/render.py part …` |
| `img/wee_rack_pose.png`, `img/rack_pose_turn.gif` | the export frame Fm = rack pose (plate level, paddle hanging) | `tools/render.py assembly/gif …/cad/export/ARM-WEE.step` |
| `img/handoff_place.gif` | place: descent 15 mm with the wafer, release to Z_s − 3, retreat 60 mm | `tools/render.py gif --script …/cad/wee_cad.py:place --param s --range 0 3` |
| `img/arm_path_clearance.png`, `img/handoff_summary.png` | clearance along every path, path scores | `python3 img/render_wee.py` |
| `img/M01_neck_vee_diff.png`, `M01_neck_vee_diff_iso.png` | neck before / after MCORE-203 (vees 1.2 → 2.0 mm, 1.5 mm tab chamfers) | `tools/render.py diff …/cad/ARM-WEE-M01.step --before de3f538 --view bottom` (and `iso`) |
| `img/cell_context.png` | the fork in rack slot 5 in the cell | `python3 tools/assemble_cell.py --png …` |

## 11. Design review decisions (Project Manager under owner delegation, 2026-12-14; `../03-review/review.md`)

Q1–Q7 accepted as recommended; Q8 decided as below. Added at the review: a retention pull test in 05 (§12).

| # | Question | Decision |
|---|---|---|
| Q1 | ICD-03 §3.2 / §3.4 updates | **Accept:** tine tips y +28, stadium pads 8 × 2.2 at the C5 positions, minimum retreat 55 mm, PRS approach A 15 → **10** (bridge plate 4 → 9 mm). PGM-REQ intake |
| Q2 | ATC-TP for the fork | **ARM-ATC adds** a Ø1.5 U1 through-bore with a flat underside seal face, and a GND point (pad-PCB pin 2 to a bare M3 hole) on the fork's plate. ARM-ATC intake |
| Q3 | WET hand-off path ([MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/)) | **Adopt** heading 166°, release, **60 mm** retreat at Z_s − 3, lift 40 (score 0.11, opening 6.2 mm). It replaces the failing 130 mm retreat. ARM-INT / PGM-REQ intake |
| Q4 | Fork in the rack | **Slot 5 at yaw 90°;** ARM-RCK reserves the hanging bay x 132–314, y 186–264, down to deck z 28. The bay leaves the RCK zone at x < 155 (ICD-01 §1.3 change through PGM-REQ). The cradle puts 3 balls under the vees (r 40 at 40/140/230° in Fm) and keeps slot 1's tool body ≥ 20 mm from the bay. ARM-RCK intake |
| Q5 | WIO seat positions | **WIO-PAL at (240, 120)**, heading −75°, retreat 70. **WIO-CAS at (130, 120)** with used seats at z 180–220, heading −110°, retreat 90. ARM-INT's y 80 puts the wafer on the front wall. WIO intake |
| Q6 | Wafer centring in the cassette | **WIO-CAS-R0x:** the cassette (or a centring step before the first pick) holds the wafer within ±0.4 mm of the slot centre line, so the first pick keeps the contact band at r ≥ 47 |
| Q7 | S5 location | **S5 and the Ø0.3 restrictor on a tee on the forearm**, ≤ 0.35 m from U1: 8 ms detection, 30 ms release; V6 3/2 exhausting. ELC-IOB / ARM-INT intake |
| Q8 (cost) | BOM $97 vs $45 | **Decided: $79.** S5 + the restrictor ($18) move to the ELC-IOB budget; ESD PEEK kept (R12); the +$34 goes into the MV cost-down study ([MCORE-183](https://plane.raybello.com/voltpak/browse/MCORE-183/)) |

**Open build items:**

* **OI-1:** ESD PEEK grade and sheet.
* **OI-2:** polyimide film sealing test (−70 kPa, decay ≤ 2 kPa / 10 s); fallback 0.1 mm 304 shim bonded with epoxy.
* **OI-3:** μ PEEK/Si coupon.
* **OI-4:** wafer bow and flat length from the wafer supplier (ICD-03 03-3).

## 12. Verification approach (05)

| Req | Test |
|---|---|
| R01 / R06 | calipers and height gauge: span, thickness incl. pads, tip y, pad positions |
| R02 / R10 | witness wafer with a thin marker film: contact marks only at r 47–50 |
| R03 | **retention pull test (design review):** a seated wafer at 50 kPa, pulled sideways with a force gauge through a clamp in the edge exclusion; pass ≥ 0.283 N (3 × 1 g) before slip, 10 pulls on 3 wafers, measured vacuum logged. It settles the slot-only bound (× 1.7) against the effective-area figure (× 3.6). μ coupon; S5 trace for a pad lifted with a shim (≤ 50 ms) |
| R04 | 20 transfers per station, particle count under the PRS microscope |
| R05 | dial indicator at the pads, wafer on / off |
| R11 | 10 soft-bake cycles at 115 °C, thermocouple on the paddle, pad inspection |
| R12 | pad-to-ground resistance, charge decay |
| R14 | taught paths run with clearances measured (feeler / camera) |
| R15 | S5 readings wafer / no wafer, vent time |
| R16 | 20 rack cycles, re-pick within ATC capture |

## 13. Carvera-milled parts (rev 1, AGENTS.md 3b)

Rules: route `mill-carvera`, envelope 300 × 200 × 130, 6061 / PEEK, 1/8 in shank tools, internal radius ≥ 0.8,
pockets ≤ 4 × tool Ø, two-sided parts on dowels (plan 5.1, DR-08).

| Part | Size (mm) | Stock | How | Tolerance check | Machine time |
|---|---|---|---|---|---|
| WEE-M02 paddle | 106 × 160 × 2.5 | 6061 plate 4 × 112 × 166 | face both sides on a vacuum or tape fixture; groove with a 1/32 in cutter from below; flip on 2 dowels; profile and pockets with a 1/16 in cutter | thickness 2.50 ± 0.03 and flatness 0.05 over 160: OK with a fly-cut pass | 4.1 h |
| WEE-M01 neck | 78 × 67 × 63 | 6061 bar 76 × 76 × 70 | (1) base face and holes; (2) 3D outline from above with a 1/8 in ball; (3) face A on WEE-FIX, then the U1 bore, gland and screw holes normal to it | face A to base angle ± 0.1° (taught out, ICD-03 1° at release) | 23.0 h |
| WEE-P01 pads × 6 | 8 × 2.2 × 1.1 | ESD PEEK sheet 2 mm | from the sheet, 6 per fixture; 0.8 mm slot cutter on a 1/8 in shank; tops fly-cut in place | coplanar ≤ 0.02 | 1.3 h |
| WEE-FIX | 60 × 60 × 50 | 6061 offcut | angle block, 1 setup | — | 7.2 h |

**Machine time.** 35.5 h in queue priority P5 (`00-program/bom/calcs/carvera_rev1.py`, model M1–M6). With the
recommended JLCPCB split the Carvera still meets M3 (285.0 of 360 h, on main after PRs #62 and #64). Nothing that fits the envelope and the
material list goes elsewhere: the fittings, screws, film, sensor and restrictor are bought parts. **Fallback** if
the neck's 23 h is too long: a 3D-printed PETG fixture for setup 3 (saves ~5 h), or JLCPCB CNC for WEE-M01 only.
