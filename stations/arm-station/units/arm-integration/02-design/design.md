# ARM-INT · reBot B601-DM integration — Design

| | |
|---|---|
| Unit | ARM-INT, Plane: [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT), gate M3 |
| Author | agent:claude-arm-int, 2026-12-14 |
| Inputs | `01-requirements/requirements.md` (R01–R16); plan.md v1.2 3.1, 5.2, 6.2; ADR-0014, ADR-0015, ADR-0017; ORD-001; ICD-01, 02, 03, 04, 06, 07, 08; FRM-BAS design (pedestal, C6, C10); PRS-MFR rev. B (PR #30); PRS-DCK (PR #28); SAF-HAZ interlocks and FMEA; owner decision 2026-12-14 (Cat 1 stop, maintenance mode) |
| Arm model | Seeed-Projects/reBot-DevArm @ `99255f66f2667e8dd6cf914a09253947290d26e3`, `Rebot_Arm_description/DM/urdf/ReBot_Arm_DM.urdf` (joints, limits, masses) and `DM/meshes/collision/*.STL` (link shapes, downsampled into `calcs/data/b601dm_collision_points.csv`); CERN-OHL-W-2.0 |
| Calcs | `calcs/arm_calcs.py` → `calcs/arm_calcs_output.txt` (sections A–K, quoted as §A … §K); model `calcs/arm_model.py`, scene `calcs/scene.py`, solver `calcs/study.py`, `calcs/reach.py`; draft poses `calcs/poses_draft.yaml` |
| CAD | `cad/arm_int_cad.py` (CadQuery) → STEP files, `cad/arm_int_cad_output.txt`, ADR-0018 export `cad/export/ARM-INT.step` / `.glb` (placement updated in `00-program/layout/placements.yaml`) |
| Visuals | `img/render.py` → `img/bench_top.png`, `img/bench_iso.png`, `img/arm_paths.gif`, `img/dock_offset.png`, `img/riser_and_parts.png`, `img/arm-int_export_views.png` (shared renderer) |
| BOM | `bom.csv` |

## 1. What this unit is

ARM-INT makes the bought B601-DM a working cell component. It covers:

* where the arm stands and how it is fixed: a riser on the FRM-BAS pedestal;
* where every station hand-off must be for the arm to reach it, and with which tool orientation;
* how precise each hand-off is against the DR-03 lead-ins;
* how the arm is stopped, parked and powered;
* how its cables run;
* the software interface SW-ORC uses.

The arm itself is not modified. Its stock gripper comes off and the ARM-ATC changer master bolts to the wrist flange.

The method is a full kinematic study built on the vendor's own URDF and collision meshes:

* 6 DOF, the joint limits as published, soft limits 5° inside them;
* every link checked against a box model of every station in the plan 3.1 / ICD-01 layout;
* the station boxes take the current designs where they exist: PRS-MFR rev. B, PRS-DCK, FRM-BAS. Elsewhere they take
  the ICD-01 allocations.

Each hand-off is solved together with its approach, release and retreat poses. A pose passes when all of these hold:

* ≥ 10° to every URDF joint limit;
* ≥ 20 mm to other stations and ≥ 10 mm to the station served;
* ≥ 30 mm to the enclosure walls;
* position-Jacobian σ_min ≥ 0.10 m/rad, i.e. away from singularities (§B1).

### 1.1 Three findings that shape the design

1. **J5 is ±90°, so a level tool can point at most about ±60° off the radial direction from the arm base (§A3).**
   * The PRS entry along deck +Y (ICD-03, owner decision 30) then fixes where the PRS axis may sit. At **(790, 640)**
     the +Y entry is 52° off radial (§A4).
   * The wafer fork therefore gets a **−30° crank**: the paddle is yawed relative to the flange, so the flange stays
     within 22° of radial.
   * The fork also gets a **30° pitch**: the flange points down while the paddle stays level. This lets the same fork
     reach seats 120–200 mm above the deck and the PRS chuck at 343 mm (§B1).
2. **With the flange pointing down, the arm reaches the tool plate only from ~200 mm below to ~200 mm above its base (§A3).**
   * The PRS dock tool plate sits at 392 mm above the deck (H_w + 49.5, PRS-DCK).
   * A riser of **200 mm** is the lowest that passes all seven critical hand-offs (§A5: 0 mm 3/7, 100 mm 5/7, 150 mm 6/7,
     200 mm 7/7).
3. **The B601-DM wrist hangs ~90 mm to the side of the flange axis (URDF lateral offsets 54 + 37.5 mm).**
   * When the changer comes straight down onto the PRS dock, the wrist lands in the microscope (PRS-OPT) envelope. With
     the ICD-04 plate over the ball-circle centre C, as PRS-DCK has it, the interference is −22 mm.
   * With the plate **60 mm in front of C** the clearance is +28 mm (§B3, `img/dock_offset.png`). This is open
     question Q1.
   * The same offset explains why stations close to a wall or to a tall neighbour fail. It drives the layout changes
     in Q3–Q5.

![Top view](img/bench_top.png)

## 2. Results against the requirements

| Req | Result | Status |
|---|---|---|
| R01 mount | 6061 tube 90 × 90 × 3, **200 mm**, clamped between the FRM-BAS pedestal and the arm base by 4 × M4 rods on the 64 mm pattern. Riser assembly 0.77 kg (cap 0.8, ADR-0017; CAD). Base tilt 51 µrad at the design moment, 0.028 mm at the TCP; rocking mode 178 Hz (§I). PRS motion from arm acceleration 38.2 nm ≤ 50 nm with the PRS-MFR rev. B f1 = 196 Hz (§G) | meets by analysis; T in 05 |
| R02 limits | every hand-off pose that passes has ≥ 30 mm to the walls and ≥ 20 mm to other stations; soft limits 5° inside the URDF limits; Cartesian keep-outs = the station boxes in `calcs/scene.py` | meets for the passing stations; see Q3–Q5 |
| R03 speeds | 250 mm/s free, 20 mm/s corridor, 5 mm/s final (ICD-03). With a wafer: ≤ 1.0 m/s², ≤ 10 m/s³ (2× margin to friction-only slip at 1.96 m/s², §E). Without a wafer: 2.0 m/s² | meets by analysis |
| R04 poses | approach / hand-off / release / retreat solved for every station (§B2); draft joint values in `calcs/poses_draft.yaml`; re-teach with the teach pin tool P05 | design done; D in 05 |
| R05 collision | Damiao current limits + driver following-error monitor; Cat 1 stop: 50 ms detection + 2 m/s² → 28 mm at 250 mm/s, 1.1 mm at 20 mm/s (§F1); arm power in the safety chain | meets by analysis; T in 05 |
| R06 precision interlock | park pose **[0, −75, −10, 70, 0, 0]°**, torque-held during PRS fine operations, ≥ 79 mm from everything; SW-ORC refuses a PRS fine step unless `state().parked` | meets |
| R07 driver | §7: `rebot_driver` over the vendor SDK (motorbridge), ICD-06 6.5 API, simulator with the same API | design; code in 04 |
| R08 payload | 0.60 kg = 40 % of 1.5 kg. Static torque over all poses: J2 10.9 N·m = 40 % of the 27 N·m URDF effort (121 % of the 9 N·m rated, UNVERIFIED) | meets (A); continuous-torque check in 05 |
| R09 reach | **23 of 24** hand-offs pass the full sequence (§B1/B2): WIO cassette (2 slot heights), prealigner, CTS coater, WET, CUR, PRS chuck, PRS dock, 6 rack slots, 6 feeder lanes, up-camera, 2 trays. **The CTS soft-bake hotplate has no feasible position in the CTS zone** (Q5) | **partly met: Q5** |
| R10 capture | worst-case sum 0.78 mm, RSS 0.36 mm inside ±1.5 mm (margin 0.72 mm); 0.36° inside ±2° (§C) | meets |
| R11 tool interfaces | interface F from the vendor STEP (§4.2); fork allocation (§4.3); master ≤ Ø60; docking-tool plate offset (§4.4, Q1) | design; Q1 open |
| R12 stop and access | Cat 1 sequence, door lock until parked, park rest P04, keyed maintenance mode (§6) | design; T in 05 |
| R13 power | 240 W peak (vendor 24 V / 10 A) on its own 15 A branch; motion rail worst case 500 W ≤ 600 W; stop energy 0.54 J into the discharge module (§H) | meets by analysis |
| R14 cabling | service loops J1 376 mm, J4 164 mm, J6 233 mm; torsion-rated 12-core cable; clips P03 (§8, §J) | design |
| R15 control interface | §7 | design |
| R16 mass and height | arm 4.7 + riser 0.77 = 5.5 kg ≤ 5.5 (no margin: weigh on receipt); highest parked point 656 mm vs roof allocation 794 mm | meets (A), tight |

## 3. Bench layout seen from the arm (allocations to the station units)

The arm base is at (480, 400) (plan 3.1). J1 = 0 points to deck +Y.

* J1 can turn ±155° from there (soft limits), so the **front of the cell (deck −Y) is the J1 gap**. Nothing is
  served from the front centre, which keeps the operator side clear.
* Every point below is a hand-off allocation to the owning unit. The unit confirms it or moves it in its own design,
  then re-runs `calcs/arm_calcs.py` with the new point in `calcs/scene.py`.

| Station (unit) | Hand-off point (deck, mm) | Tool / orientation | Result (§B1/B2) | Allocation and condition |
|---|---|---|---|---|
| WIO cassette (WIO-CAS) | (105, 80), slots at z 160…200 | fork, heading −110° (paddle into the cassette) | pass, joint margin 34°, 64 mm to own | cassette on a stand: lowest used slot at z ≥ 160. Open face toward heading 70° (toward the arm). 5 wafers in alternate slots (ICD-03 3.5) |
| WIO prealigner (WIO-PAL) | (240, 80, 160) | fork, heading −82° | pass, 28° | chuck top at z 160 |
| CTS coater (CTS-SPN) | (510, 775, 120) | fork, heading 70° | pass, 21° | **x ≥ 510**: with the coater any closer to the WET wall, the elbow hits it (§B1) |
| CTS hotplate (CTS-HOT) | none feasible in the CTS zone | — | **fail** at (385, 765): elbow into WET | **Q5** |
| WET spin-etch (WET-BNC) | (210, 690, 150) | fork, heading 163° | pass, 15° | **WET-EXH arm-side wall at x ≤ 300 and ≤ 400 high** for y 550–850; paddle opening on that wall (Q4) |
| CUR hotplate (CUR-HOT) | (110, 470, 160) | fork, heading 139° | pass, 31° | plate at z 160 |
| PRS chuck (PRS-CHK) | axis **(790, 640)**, wafer underside z 342.5 | fork, heading 90° (+Y, ICD-03) | pass, 43° | **Q2**: PRS axis position |
| PRS dock (PRS-DCK) | ICD-04 plate top at (790, 520, 392) | changer vertical | pass, 16° | **Q1**: plate 60 mm in front of C |
| Tool rack (ARM-RCK) | 6 slots at ≥ 80 mm pitch, plate top z 200: (195, 305), (275, 305), (355, 305), (325, 225), (245, 385), (325, 395) | changer vertical | all 6 pass, joint margin 20–52° | **Q3**: rack area x 155–395, y 185–435, cradles ≤ 120 high |
| Feeders (FDR-TAP) | 6 lanes x 650…810 (32 mm pitch), y 260, nozzle tip z 125 | nozzle vertical | pass, 23–45° | lanes ≤ x 810 |
| Up-camera (FDR-UPC) | nozzle tip (690, 175, 90) | nozzle vertical | pass | |
| Trays (FDR-TRY) | (790, 160, 65), (790, 220, 65) | nozzle vertical | pass | |
| Park | joints [0, −75, −10, 70, 0, 0]° | fork on | ≥ 79 mm clear, 20° margin | park rest on the riser (§6.2) |

Station bodies modelled (heights are the ICD-01 allocations unless a design exists):

* granite 103 mm above the deck, per PRS-MFR rev. B;
* bridge columns and plate, objective, PRS-OPT envelope and dock bar, per PRS-MFR rev. B and PRS-DCK;
* the remaining station boxes as listed in `calcs/scene.py`.

![Isometric](img/bench_iso.png)

![Arm paths](img/arm_paths.gif)

## 4. Interfaces

### 4.1 Mount (R01, ICD-01 type R, FRM-BAS-R06/R11)

```
 side view (deck frame)                          arm base link 92 x 92 (B601-DM)
                                   ┌─────────────┐ ← 4 x M4 thread-formed in the arm base (rod tops, 8 mm engagement)
   P01 top plate 92 x 92 x 3.175 → ╞═════════════╡   z = 206.35 arm base plane
                                   │ │         │ │
   C01 tube 90 x 90 x 3, 200 long  │ │ 4 x M4  │ │   rods on the 64 mm square, inside the tube
                                   │ │ rods    │ │   P04 park rest on the +Y face (2 x M4 rivet nuts)
   P02 bottom plate 100 x 100 →    ╞═════════════╡
   FRM-BAS pedestal 170 x 150 x 6.35 ═══════════════   z = 6.35
   deck 6.35 ═════════════ nyloc nuts in the Ø9 deck reliefs (FRM-BAS) ═══════
```
* Load path: arm → rods in tension, tube in compression → pedestal → deck sandwich → 4040 "+" under the arm
  (FRM-BAS C6).
* Design moment 23.3 N·m: twice the largest static base moment over every pose, 11.7 N·m (§D4). This is under
  FRM-BAS's 57.6 N·m, so **FRM-BAS needs no change**. Their 0.38 m CoG assumption was conservative.
* M4 rod preload 2 kN against a 182 N increment per rod at the design moment (11×, §I). Tube end bearing 7.7 MPa.
* Why a tube and not the "milled riser" of R01:
  * a 200 mm riser does not fit the Carvera's 130 mm Z;
  * a milled block or an 80 × 80 profile with plates would exceed the 0.8 kg ADR-0017 cap;
  * the plain tube is 0.54 kg (CAD, with the cable window), COTS and cut to length to 193.65 mm. The riser assembly
    with plates and rods is 0.77 kg.

  The two 3.175 mm locating plates are SendCutSend parts in the FRM-BAS deck order.

### 4.2 Interface F: the wrist flange (ICD-04 open item 04-1)

Measured from the vendor STEPs with CadQuery:

* `hardware/reBot_B601_DM/Metal_Parts/02_FLANGE.step`: Ø34.8 × 9.75 mm 6061 flange, **6 × Ø2.7 (M3 tapped) on a
  Ø27 circle at 60°**, Ø14 through bore with steps Ø17 / Ø19 (spigot);
* `02_Gripper_Connector_A.step`: mates on 4 of the 6 holes (±60°, ±120°) with Ø3.2 + Ø6 counterbore (M3 SHCS), plus
  a Ø14 centre bore.

The flange face lies 53 mm along link6 +Z (collision-mesh end; the gripper body starts at 48 mm). These values are
**UNVERIFIED until measured on the delivered arm** (04-build). Decisions:

* the stock gripper (connector A/B, fingers, gripper motor) is removed;
* the ARM-ATC adapter replaces `02_Gripper_Connector_A` on all 6 M3 holes, centred on the Ø14 bore;
* the gripper motor and fingers are kept as spares.

### 4.3 Wafer fork geometry (allocation to ARM-WEE, ICD-03 3.2)

The study fixes these values; ARM-WEE designs the paddle to them:

* wafer centre (Fp origin) **170 mm ahead** of the flange centre along the paddle heading, **60 mm below** it;
* flange pitched **30° down**, paddle level;
* paddle yawed **−30°** from the flange heading (crank: flange heading = paddle heading − 30°);
* the neck stays level for its last 60 mm before the root bar (y ≤ −44 in Fp). It therefore passes under the PRS dock
  pad (paddle ≤ H_w + 20.7 for y −100…−25, PRS-DCK). The PRS chuck sequence clears the dock pad by 58 mm (§B1);
* clocking: with the paddle level, the flange +x axis points up, so J6 ≈ 0 at every wafer hand-off (§B1 joints);
* fork mass ≤ 0.18 kg including its tool plate (§D1).

### 4.4 Docking tools at the PRS dock (ICD-02, ICD-04, PRS-DCK)

The changer comes down vertically, as PRS-DCK designs it, at ≤ 2 mm/s latched descent.

* The B601-DM wrist hangs beside the flange (finding 3). The **ICD-04 plate of every docking tool must sit 60 mm in
  front (−Y) of the ball-circle centre C**, i.e. at y −120 from the axis. Then the arm stays 28 mm clear of the right
  column and > 55 mm in front of the PRS-OPT envelope (§B3). With the plate over C the wrist enters the PRS-OPT body
  by 22 mm.
* Cost of the offset: each tool carries its plate on a 60 mm bracket, about +10 g of 6061 against the 250 g limit.
  PRS-T1S is already in build, so it gets an adapter bracket.
* Recommended in Q1. The alternative is a tool plate on the tool's −Y face with a horizontal changer approach. It
  costs more: a new ICD-04 4.6 convention and a new rack.
* Release pull: PRS-DCK's 24.4 N (22.9 N with the 3° rock) plus the tool weight needs J2 15.9 N·m and J3 12.0 N·m.
  That is 59 % / 44 % of the 27 N·m URDF effort, but above the ~9 N·m rated torque (UNVERIFIED). It is a ≤ 1 s peak:
  **feasible, no lever needed** (§D3). Test in 05 before PRS-DCK drops its lever fallback.

### 4.5 Tool rack (ARM-RCK)

* Plate-up cradles, changer from above (ICD-04 4.6).
* With the wrist offset, slots closer than ~120 mm to the left wall or next to the 290 mm-tall cassette fail.
  (405, 225) falls in the J1 front gap. A single cradle in the back corridor (400, 605) blocks the coater retreat.
* The six slots that work sit in one cluster at x 155–395, y 185–435, at ≥ 80 mm pitch (ICD-02 tool envelope
  80 × 80), plate top z 200, cradles ≤ 120 high, outside the r 100 arm-base keep-out.
* That area spills out of the ICD-01 RCK zone (x 0–250, y 150–300) into the arm corridor. This is Q3.

## 5. Requirement by requirement

### ARM-INT-R01 · Mount
* Height **200 mm** (§A5); riser and fixing as in §4.1.
* Stiffness: tube I = 1.319 × 10⁶ mm⁴, tilt 51 µrad at 23.3 N·m, TCP shift 0.028 mm at 0.55 m (§I).
* Motion at the PRS (§G):
  * base reaction 8.1 N (4.03 kg at 2 m/s²) moves the ≥ 144.9 kg cell by 55.6 mm/s²;
  * the PRS isolators (10–12 Hz) pass it at 1.04× for ≥ 100 ms acceleration ramps (the R03 jerk limit);
  * tip-to-wafer motion = a/(2π f1)² with the bridge f1 = 196 Hz (PRS-MFR rev. B lowest): **38.2 nm** ≤ 50 nm.
  * If the arm excited the isolator resonance, the figure would be 92 nm. That is why R03 carries a jerk limit, and
    why R06 parks the arm during fine operations.
* Verification: PRS camera on a static fiducial while the arm runs transfers (T in 05).

### ARM-INT-R02 · Workspace limits
* Joint soft limits: URDF limits − 5° (J1 ±155°, J2 −175…−5°, J3 −175…−5°, J4 −102…85°, J5 ±85°, J6 ±175°).
* Cartesian keep-outs: the boxes of `calcs/scene.py`, loaded by the driver as axis-aligned boxes. The driver checks
  every commanded pose and interpolated path point against them (link point clouds, 8 mm voxels), refusing any move
  that comes within 20 mm, or within 10 mm inside the corridor of the station served.
* Walls and roof at 40 mm inside the deck edge and 794 mm above the deck (FRM-ENC to confirm).

### ARM-INT-R03 · Speeds
* Three speed classes (ICD-03 3.4, ICD-06 6.5): free 250 mm/s, corridor 20 mm/s, final 5 mm/s.
* With a wafer on the paddle: ≤ 1.0 m/s² and ≥ 100 ms ramps. With vacuum lost, friction alone holds to 1.96 m/s²
  (μ 0.2 PEEK/Si, UNVERIFIED); with 50 kPa on three Ø6 pads, 90 m/s² (§E).
* Without a wafer: 2.0 m/s².
* Transfer time 22.4 s; 8.2 min of arm time per wafer, far inside SYS-010 (§K).

### ARM-INT-R04 · Poses
* `config/poses.yaml` (04-build) holds, per station: approach, hand-off, release (fork only), retreat, speed class
  per segment and the tool id. It is seeded from `calcs/poses_draft.yaml`.
* Teach: fit the teach pin tool P05 (ICD-04 plate + Ø3 pin, TCP 40 mm below the plate). Jog in maintenance mode to
  the station's datum feature (seat centre mark, dock C, cradle centre). `teach(station, pose)` stores the joints and
  the Cartesian pose; the hand-off offset is computed from the tool geometry.
* Target ≤ 10 min per station.
* Station swaps keep poses because ICD-01 type P feet re-seat within 29 µm.

### ARM-INT-R05 · Collision
* The Damiao drives run in MIT/position mode with current limits.
* The driver watches the joint following error and the current residual against a gravity model (URDF masses).
  Above a threshold it commands a Cat 1 stop within one 2 ms CAN cycle. The ≤ 50 ms budget is detection.
* Stop distance 28 mm at 250 mm/s, 1.1 mm at 20 mm/s (§F1).
* Thresholds are set in 05 from 20 transfer runs: 3× the 99.9th percentile of the residual.

### ARM-INT-R06 · Precision interlock
* Park pose **[0, −75, −10, 70, 0, 0]°** with the fork on. It reaches ≤ 140 mm from the base axis, its top is at
  656 mm, and it keeps ≥ 79 mm to everything (§F2).
* Torque-held (the B601-DM has no brakes, SAF-HAZ M-03).
* `state().parked` is true only when the joints are within 0.5° of the park pose and the speed is zero. SW-ORC-R03
  refuses PRS fine steps otherwise.
* Unpowered, J3 turns ≤ 10° to its 0° stop and the forearm lands on the park rest P04 (§6.2).

### ARM-INT-R07 / ARM-INT-R15 · Driver and control interface: see §7.

### ARM-INT-R08 · Payload
* 0.25 kg tool + 0.35 kg master and adapter = 0.60 kg (40 %).
* Static joint torques over all hand-off poses with 0.6 kg at 60 mm past the flange: J2 10.9, J3 6.7, J4 2.1,
  J5 0.84 N·m. That is 40 %, 25 %, 30 % and 12 % of the URDF effort (§D2).
* J2 is above the ~9 N·m rated torque (UNVERIFIED) in the most stretched pose. Measure the J2 current there in 05.
  If it runs hot, move the nearest station 30 mm toward the arm.

### ARM-INT-R09 · Reach: §3, §B1/B2. All stations pass except CTS-HOT (Q5).

### ARM-INT-R10 · Repeatability vs capture (§C)

| Term | mm |
|---|---|
| arm repeatability (vendor README < ±0.2) | 0.200 |
| ARM-ATC tool-to-flange (ARM-ATC-R02) | 0.050 |
| wafer on the pads (allocation to ARM-WEE) | 0.200 |
| teach error with P05 | 0.200 |
| station re-seat (ICD-01 H7/g6 Ø8) | 0.030 |
| arm thermal (0.6 m Al, 5 K) | 0.071 |
| riser tilt | 0.028 |
| **worst-case sum** | **0.78** (capture ±1.5: margin 0.72) |
| RSS | 0.36 |

Angle: 0.2 mm across the Ø64 master pin circle = 0.36° against ±2°.

### ARM-INT-R11 · Tool interfaces: §4.2–4.4.

### ARM-INT-R12 · Stop category, access and maintenance mode: §6.

### ARM-INT-R13 · Power (§H)
* The arm is on a 15 A fused branch of the 24 V / 600 W motion rail, after the safety contactor.
* Figures: 240 W peak (vendor 24 V / 10 A); about 150 W moving (decisions C8, UNVERIFIED); 60 W holding (estimate,
  measure in 05).
* Rail worst case: arm peak + stages 60 W + one spin motor 200 W = 500 W ≤ 600 W.
* Stopping returns ≤ 0.54 J. The Seeed power discharge module for the B601-DM (C04) clamps the bus. 2000 µF does not
  hold 0.54 J within +0.5 V: at a nominal 24 V rail, 2000 µF rises to ≈ 33 V, far above the 28 V drive over-voltage
  limit; holding to +0.5 V (24 → 24.5 V) would need ≈ 45 mF. The discharge module is the rail protection, not a
  second line. (Correction applied 2026-12-15; original claim was incorrect — ordered ORD-001 MCORE-78.)

### ARM-INT-R14 · Cabling: §8.

### ARM-INT-R16 · Mass and height
Arm 4.7 kg (UNVERIFIED, weigh on receipt) + riser 0.77 kg = 5.47 kg ≤ 5.5. Highest point 656 mm parked. The FRM-ENC
roof allocation is 794 mm.

## 6. Safety: Cat 1 stop, door lock, park rest, maintenance mode (R05, R06, R12)

### 6.1 Stop sequence (owner decision 2026-12-14: arm Cat 1, everything else as SYS-016)
```
 trigger (e-stop, door-open request, collision, fault)
   │ 0 ms     safety relay: motion rail for stages/spin + heaters OFF (< 100 ms, unchanged)
   │          arm branch: delayed output starts (ELC-PWR, ≤ 0.5 s), arm STOP input asserted to the driver (IOB)
   │ ≤ 50 ms  driver commands a controlled stop at 2 m/s² (1 m/s² with a wafer)
   │ ≤ 175 ms arm stopped at 250 mm/s (28 mm travel)
   │ ≤ 500 ms delayed safety output opens the arm branch even if the driver did nothing
   ▼          arm unpowered: links settle on gravity; in park the forearm sits on P04
```
* Door-open request (SF-11): the operator presses the request button. SW-ORC finishes or aborts the step, the driver
  moves to park at corridor speed, and `parked` is confirmed by the joint readback. The IOB then releases the
  FRM-ENC guard lock. If the arm fails to park within 20 s, the door stays locked and an alarm is raised.
* E-stop: Cat 1 for the arm (above), Cat 0 for everything else (SAF-HAZ SF-01 changes accordingly: OI-2).

### 6.2 Park rest P04
* A printed PETG post with a TPU-padded vee, bolted to the +Y face of the riser tube (2 × M4 rivet nuts C08).
* The vee sits 2 mm under the lowest forearm point of the park pose: r 83 mm from the base axis, z 262 mm above the
  deck (§F2). Its exact position comes from `calcs/data/park.json` into `cad/arm_int_cad.py`.
* Unpowered, the arm moves ≤ 5 mm before it rests (R12).
* The rest takes the static load only: about 2 N·m at J3, i.e. ~25 N at the contact (§F2).

### 6.3 Keyed maintenance mode (owner decision 2026-12-14; ADR-0014: safety stays in hardware)
```
               ELC-PWR safety relay MAIN ── arm branch contactor ──┐
  key switch C09 (2 NO, key out = AUTO) ──┐                         │
  enabling device C10 (3-pos, 2 ch) ──────┼── "MAINT OK" = key AND enable (both channels)
  door switches (coded) ──────────────────┘   arm branch closes if: doors closed  OR  MAINT OK
  IOB reads: key position, enable position, mode request from software → driver set_mode("maintenance")
  WET PERMIT (relay #2) has the key switch NC contact in series: MAINTENANCE ⇒ no chemistry, in hardware
```
* Key switch C09 (key removable only in AUTO) enables the mode in hardware.
* SW-UI selects it: `set_mode("maintenance")` is refused unless the IOB reports the key in MAINT.
* Arm speed is capped at 250 mm/s TCP by the driver. A hardware speed monitor is not available on the B601-DM. The
  hard limit is therefore the enabling device: releasing it or squeezing it to position 3 opens the arm branch (Cat 0
  in maintenance).
* Heaters and stages stay off with a door open, as today.
* Every entry and exit is logged by SW-ORC (who, when, duration) and listed in the run record (SYS-019).
* Hardware wiring belongs to ELC-PWR. ARM-INT specifies it here and lists C09/C10 in its BOM until ELC-PWR takes
  them (Q6).

## 7. Control interface (R07, R15; ICD-06 6.5)

```
 SW-ORC ──(python API, asyncio)── rebot_driver ──┬── vendor SDK (motorbridge, Apache-2.0) ── USB-CAN (Damiao) ── 6 × DM-J43xx
                                                 ├── safety.py: keep-out boxes, speed classes, soft limits
                                                 ├── kinematics.py: URDF FK/IK (same code as calcs/arm_model.py)
                                                 └── sim.py: same API, kinematic simulator (no SDK, for CI)
 IOB ── STOP input, door-request, key / enable state ──► SW-ORC ──► driver.stop() / set_mode()
```
* **Device:** `/dev/mcore/arm-can` (udev rule on the USB-CAN serial number, ICD-06 6.1); CAN 1 Mbit/s; the SDK
  holds the 2 ms motor loop.
* **API (ICD-06 6.5 plus):**
  * motion: `move_to_pose(name|pose, speed_class)`, `pick(station)`, `place(station)`, `couple_tool(id)`,
    `release_tool()`;
  * holding: `park()`, `hold()`;
  * status: `state()` (joints, TCP, tool id, `parked`, mode, speed class, fault), `faults()`, `clear_faults()`;
  * teaching and modes: `teach(station, pose)`, `set_mode("auto"|"maintenance")`, `estop_state()`;
  * streaming: `stream(hz=50)` async generator.
* `pick`/`place` run the ICD-03 3.4 sequence and check the paddle vacuum (IOB) at each step. `couple_tool` checks
  the latch and the tool ID (ARM-ATC).
* **Fault codes:**

  | Code | Fault |
  |---|---|
  | `ARM_E01` | CAN timeout |
  | `ARM_E02` | joint over-current |
  | `ARM_E03` | following error / collision |
  | `ARM_E04` | soft limit |
  | `ARM_E05` | keep-out violation refused |
  | `ARM_E06` | vacuum lost on the paddle |
  | `ARM_E07` | tool ID mismatch |
  | `ARM_E08` | park not confirmed |
  | `ARM_E09` | mode refused (key not in MAINT) |
  | `ARM_E10` | motor over-temperature |

  They go into ICD-06 (PGM-REQ change).
* **Simulator:** `sim.py` integrates the commanded joint trajectories at 500 Hz with the R03 limits and reports the
  same state. SW-ORC-R07 runs the full TV-1 flow in CI against it.
* **Tests (04/05):** unit tests against the simulator (API, keep-out refusal, speed classes); hardware-in-the-loop
  tests on the arm (repeatability, stop distance, collision threshold).
* SDK risk (R1): if the vendor SDK lacks a call, the driver talks to the Damiao drives directly over CAN using their
  documented MIT-mode frames. The driver's interface does not change.

## 8. Cabling (R14, DR-12)

* Arm power and CAN: vendor harness inside the arm. From the base it runs down the outside of the riser in a PU
  spiral to the deck pass-through (FRM-BAS ARM pass-through) and to the under-deck DIN carrier P06 (USB-CAN board +
  discharge module).
* Changer bundle:
  * 12-core torsion-rated cable (C05) + 2 × PU 4/2.5 tubes (C06), from a bulkhead on the riser to the master;
  * clipped to the arm with 8 printed clips P03 on hook-and-loop straps;
  * service loops for the full soft travel (§J): J1 376 mm (loop around the riser, r 60), J4 164 mm, J6 233 mm;
  * total ≈ 1.4 m per conductor.
* The used J6 range in the study is −121…157°, inside the ±175° soft limit. Cable life is rated ≥ 1 M torsion
  cycles ±180°/m (igus CFROBOT class, UNVERIFIED pn).
* No cable touches a station; the bundle stays inside the link point clouds plus 10 mm.

## 9. Changes requested from other units (separate PRs; owners review)

| To | Change |
|---|---|
| PGM-REQ: ICD-01 §1.3/1.5 | arm riser 200 mm (type R, 4 × M4 rods on the 64 mm square, no extra holes); RCK area per Q3; WET arm-side wall per Q4; PRS axis per Q2; J1 gap at the front; cassette top ≤ 290 mm |
| PGM-REQ: ICD-03 §3.2/3.4 | fork geometry (§4.3); per-station insertion headings and hand-off points (§3); cassette slots ≥ z 160 |
| PGM-REQ: ICD-04 §4.2 | interface F (Ø34.8 flange, 6 × M3 on Ø27, Ø14 bore, face 53 mm from J6); gripper removed; master ≤ Ø60 in its bottom 40 mm; plate offset (Q1) |
| PGM-REQ: ICD-06 §6.5 | added calls and fault codes (§7) |
| PGM-REQ: SYS-016 (OI-1) | arm Cat 1; keyed maintenance mode |
| SAF-HAZ (OI-2) | SF-11 required; new SF-14 maintenance mode + IT-14; FMEA M-01…M-03 |
| ELC-PWR (OI-3) | delayed (≤ 0.5 s) arm branch output; key switch + enabling device in the arm branch; 15 A arm fuse; STOP input |
| FRM-BAS | none needed (moment 23.3 ≤ 57.6 N·m); rod length 222 mm noted |
| FRM-ENC | roof ≥ 686 mm above the deck at the arm (656 + 30); front-door guard lock |
| ARM-WEE, ARM-ATC, ARM-RCK, PRS-DCK | §4.3, §4.2/4.4, §4.5, §4.4 |

## 10. Open questions (Project Manager answers design questions; Q7 needs the owner)

| # | Question | Recommendation |
|---|---|---|
| Q1 | Docking-tool ICD-04 plate over the dock ball-circle centre C (PRS-DCK as designed) puts the B601-DM wrist 22 mm into the PRS-OPT envelope. | Offset every docking tool's plate **60 mm toward −Y** from C (28 mm clearance, §B3); PRS-T1S gets an adapter bracket in build; ICD-02/04 updated. |
| Q2 | PRS optical axis position on the deck is TBD (FRM-BAS / PRS-MFR). | **(790, 640)**: the lowest-J5 position that keeps the PRS-MFR tray and seats in the PRS zone with the +Y entry (§A4). |
| Q3 | The ICD-01 RCK zone (x 0–250, y 150–300) cannot hold 6 tool cradles the arm can serve. | Move the RCK area to x 155–395, y 185–435 (part of the arm corridor, outside the r 100 base keep-out), 6 cradles at the §3 positions, ≤ 120 mm high, plate tops at z 200. |
| Q4 | The WET sub-enclosure wall at x 330 up to 600 mm blocks the arm's elbow when it serves CTS and WET. | WET-EXH keeps the arm-side wall at **x ≤ 300 and ≤ 400 mm high** for y 550–850 (C10 range is 400–600). |
| Q5 | No position in the CTS zone works for the soft-bake hotplate once the coater sits at x ≥ 510. | Use **one hotplate (CUR-HOT, already rated to 200 °C) for both soft bake and cure**, sequenced by SW-ORC; CTS-HOT is dropped. This is a scope change (one unit fewer): the owner decides. Fallback: widen the CTS zone into the PRS zone by moving the PRS axis to x ≥ 830. That breaks the +Y entry margin, so it is not recommended. |
| Q6 | Key switch and enabling device: ARM-INT BOM or ELC-PWR BOM? | ELC-PWR owns all safety-chain hardware; ARM-INT keeps the spec (§6.3) and moves C09/C10 when ELC-PWR reaches design. |
| Q7 | Buy the Seeed power discharge module (C04)? | Yes, with the first arm-related order after 03-review; price UNVERIFIED. This is a purchase, so it is an owner decision. |
| Q8 | The B601-DM rated torque (~9 N·m J1–J3, ~3 N·m J4–J6) is UNVERIFIED and J2 reaches 10.9 N·m static in the most stretched pose. | Accept for design; measure J2 current and temperature in 05 over 20 transfer cycles; if over, move the WIO cassette 30 mm toward the arm. |

## 11. Fabrication routes and why

| Part | Route | Why |
|---|---|---|
| C01 riser tube | COTS cut to length | 200 mm exceeds the Carvera Z (130 mm); a stock tube is the lightest rigid option (0.56 kg, ADR-0017 cap 0.8) |
| P01/P02 locating plates | SendCutSend 6061 1/8 in | flat profiles; ship with the FRM-BAS deck order |
| P03 clips, P04 park rest, P06 DIN carrier | AD5M PETG | dry, ambient, not in a metrology loop (cost rule: print) |
| P05 teach pin tool | Carvera 6061 | it carries the ICD-04 plate features whose repeatability matters (the slots) |
| C02–C10 | COTS | standard parts |

## 12. Verification approach (05)

* R01: PRS camera fiducial noise with the arm running transfers vs parked.
* R02: driver keep-out unit tests; run every taught pose and check clearances with feeler gauges at the closest
  points listed in the output.
* R03: wafer slip check, 20 transfers, camera mark on wafer and paddle.
* R04: timed re-teach.
* R05: stop distance with a high-speed camera; collision test against a foam block.
* R06: park readback; PRS fine operation refused when not parked.
* R07/R15: simulator CI, then hardware-in-the-loop.
* R08: J2 current and temperature.
* R09: all poses taught.
* R10: 100 hand-offs at each of the dock and the PRS chuck, offset measured with the camera.
* R12: IT-01, IT-02 and IT-11, plus new IT-14 (maintenance mode) with an oscilloscope on the arm branch.
* R13: rail voltage during a 250 mm/s stop.
* R14: inspection and a 2 000-cycle J6 / J1 exercise.
* R16: weigh the arm.

## 13. UNVERIFIED (each closes with a datasheet or a measurement)

* Flange face position and thread of interface F; the arm screw thread (thread-formed M4 in the base).
* Arm mass 4.7 kg; rated joint torques; holding and moving power; joint brakes (none assumed).
* Repeatability ±0.2 mm (vendor README).
* μ PEEK/Si 0.2; paddle pad size.
* Riser tube stock part number; M4 preload in the thread-formed arm base.
* Discharge module part number and price; cable part numbers.
* FRM-ENC wall and roof positions.
* Station heights and positions are allocations until each unit's design confirms them.
