# ARM-INT · reBot B601-DM integration — Design

| | |
|---|---|
| Unit | ARM-INT, Plane: [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT), gate M3 |
| Author | agent:claude-arm-int, 2026-12-14 |
| Inputs | `01-requirements/requirements.md` (R01–R16); plan.md v1.2 3.1, 5.2, 6.2; ADR-0014, ADR-0015, ADR-0017; ORD-001; ICD-01, 02, 03, 04, 06, 07, 08; FRM-BAS design (pedestal, C6, C10); PRS-MFR rev. B (PR #30); PRS-DCK (PR #28); SAF-HAZ interlocks and FMEA; owner decision 2026-12-14 (Cat 1 stop, maintenance mode) |
| Arm model | Seeed-Projects/reBot-DevArm @ `99255f66f2667e8dd6cf914a09253947290d26e3`, `Rebot_Arm_description/DM/urdf/ReBot_Arm_DM.urdf` (joints, limits, masses) and `DM/meshes/collision/*.STL` (link shapes, downsampled into `calcs/data/b601dm_collision_points.csv`); CERN-OHL-W-2.0 |
| Calcs | `calcs/arm_calcs.py` → `calcs/arm_calcs_output.txt` (sections A–K, quoted as §A … §K); model `calcs/arm_model.py`, scene `calcs/scene.py`, solver `calcs/study.py`, `calcs/reach.py`; draft poses `calcs/poses_draft.yaml` |
| CAD | `cad/arm_int_cad.py` (CadQuery) → STEP files, `cad/arm_int_cad_output.txt`, ADR-0018 export `cad/export/ARM-INT.step` / `.glb` (placement updated in `00-program/layout/placements.yaml`) |
| Visuals | `img/render.py` → `img/bench_top.png`, `img/bench_iso.png`, `img/arm_paths.gif`, `img/dock_offset.png`, `img/riser_and_parts.png` (the park pose, pre-seat pose and seat apexes from `calcs/data/park.json`; riser and park cradle from `cad/export/ARM-INT.step`), `img/arm-int_export_views.png` (shared renderer); park cradle renders `calcs/park_cradle_renders.py` → `img/park_cradle_*.png` / `.gif` |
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

The station boxes and zones in this top view, the isometric and the path GIF are the design-stage study scene
(`calcs/scene.py`). The riser, the park cradle (orange) and the seated park pose are current: `img/render.py` reads
them from `cad/export/ARM-INT.step` and `calcs/data/park.json` (§6.2). The arm in the current cell is in
`img/park_cradle_cell_context.png`.

## 2. Results against the requirements

| Req | Result | Status |
|---|---|---|
| R01 mount | 6061 tube 90 × 90 × 3, **200 mm**, clamped between the FRM-BAS pedestal and the arm base by 4 × M4 rods on the 64 mm pattern. Riser assembly 0.77 kg (cap 0.8, ADR-0017; CAD). Base tilt 51 µrad at the design moment, 0.028 mm at the TCP; rocking mode 178 Hz (§I). PRS motion from arm acceleration 38.2 nm ≤ 50 nm with the PRS-MFR rev. B f1 = 196 Hz (§G) | meets by analysis; T in 05 |
| R02 limits | every hand-off pose that passes has ≥ 30 mm to the walls and ≥ 20 mm to other stations; soft limits 5° inside the URDF limits; Cartesian keep-outs = the station boxes in `calcs/scene.py` | meets for the passing stations; see Q3–Q5 |
| R03 speeds | 250 mm/s free, 20 mm/s corridor, 5 mm/s final (ICD-03). With a wafer: ≤ 1.0 m/s², ≤ 10 m/s³ (2× margin to friction-only slip at 1.96 m/s², §E). Without a wafer: 2.0 m/s² | meets by analysis |
| R04 poses | approach / hand-off / release / retreat solved for every station (§B2); draft joint values in `calcs/poses_draft.yaml`; re-teach with the teach pin tool P05 | design done; D in 05 |
| R05 collision | Damiao current limits + driver following-error monitor; Cat 1 stop: 50 ms detection + 2 m/s² → 28 mm at 250 mm/s, 1.1 mm at 20 mm/s (§F1); arm power in the safety chain | meets by analysis; T in 05 |
| R06 precision interlock | park pose **[−147.5, −80, −30, −8, −8, −90]°** seated on the padded park cradle (§6.2): every joint carried with no tool, the fork or the docking tool, so removing power moves nothing; self ≥ 19.2 mm, cell rules +1.7 mm (the cradle's 1.0 mm designed-fit floor, link4 → P08), J1 margin 12.9°; SW-ORC refuses a PRS fine step unless `state().parked` (seated within 0.5°) | meets by analysis (MCORE-240) |
| R07 driver | §7: `rebot_driver` over the vendor SDK (motorbridge), ICD-06 6.5 API, simulator with the same API | design; code in 04 |
| R08 payload | 0.60 kg = 40 % of 1.5 kg. Static torque over all poses: J2 10.9 N·m = 40 % of the 27 N·m URDF effort (121 % of the 9 N·m rated, UNVERIFIED) | meets (A); continuous-torque check in 05 |
| R09 reach | **23 of 24** hand-offs pass the full sequence (§B1/B2): WIO cassette (2 slot heights), prealigner, CTS coater, WET, CUR, PRS chuck, PRS dock, 6 rack slots, 6 feeder lanes, up-camera, 2 trays. **The CTS soft-bake hotplate has no feasible position in the CTS zone** (Q5) | **partly met: Q5** |
| R10 capture | worst-case sum 0.78 mm, RSS 0.36 mm inside ±1.5 mm (margin 0.72 mm); 0.36° inside ±2° (§C) | meets |
| R11 tool interfaces | interface F from the vendor STEP (§4.2); fork allocation (§4.3); master ≤ Ø60; docking-tool plate offset (§4.4, Q1) | design; Q1 open |
| R12 stop and access | Cat 1 sequence, door lock until parked, park cradle P07–P11 (outboard column, Step 0), keyed maintenance mode (§6) | design; T in 05 |
| R13 power | 240 W peak (vendor 24 V / 10 A) on its own 15 A branch; motion rail worst case 500 W ≤ 600 W; stop energy 0.54 J into the discharge module (§H) | meets by analysis |
| R14 cabling | service loops J1 376 mm, J4 164 mm, J6 233 mm; torsion-rated 12-core cable; clips P03 (§8, §J) | design |
| R15 control interface | §7 | design |
| R16 mass and height | arm 4.7 + riser 0.77 = 5.5 kg ≤ 5.5 (no margin: weigh on receipt); highest parked point 673 mm vs the FFU underside 794 mm (120 mm margin, rule 30) | meets (A), tight on mass |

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
| Park | joints [−147.5, −80, −30, −8, −8, −90]° | any tool state | cell +1.7 mm (link4 → P08 at the 1.0 mm designed-fit floor), J1 margin 12.9° | seated on the park cradle: two TPU vees on cantilevers from one column at deck (618, 346) (§6.2, Step 0 option A′) |

Station bodies modelled (heights are the ICD-01 allocations unless a design exists):

* granite 103 mm above the deck, per PRS-MFR rev. B;
* bridge columns and plate, objective, PRS-OPT envelope and dock bar, per PRS-MFR rev. B and PRS-DCK;
* the remaining station boxes as listed in `calcs/scene.py`.

![Isometric](img/bench_iso.png)

![Arm paths](img/arm_paths.gif)

The GIF ends with the park: pre-seat pose, then the 15 mm seating leg onto the cradle (`calcs/data/park.json`).

## 4. Interfaces

### 4.1 Mount (R01, ICD-01 type R, FRM-BAS-R06/R11)

```
 side view (deck frame)                          arm base link 92 x 92 (B601-DM)
                                   ┌─────────────┐ ← 4 x M4 thread-formed in the arm base (rod tops, 8 mm engagement)
   P01 top plate 92 x 92 x 3.175 → ╞═════════════╡   z = 206.35 arm base plane
                                   │ │         │ │
   C01 tube 90 x 90 x 3, 200 long  │ │ 4 x M4  │ │   rods on the 64 mm square, inside the tube
                                   │ │ rods    │ │   (the park cradle stands on the deck, §6.2)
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
* **Roof SF-13 detector keep-out** ([MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/)).
  - The boxes are the B13 smoke and B18 heat detectors (ELC-PWR `pwr_params.py` DET, DET2) + 30 mm (ICD-09 §9.7).
  - They are enforced today by SW-ORC for every move in every mode, free jog included. The SW-ORC arm driver gate
    refuses with `ARM_E05` before the arm moves, and the SW-ORC twin carries them as rule-0 bodies (SW-ORC design §7,
    `config/twin.yaml` `keepout:`).
  - When `safety.py` is built (§7), it loads the same boxes from that file rather than a copy.
* **Hand-off paths are checked along the whole path, not at their end points** ([MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/), ICD-03 §3.4 path rule).
  - `calcs/study.py` (`best_pose`) scores only the end points of approach, release and retreat, so it is a pose
    *finder*, not the clearance check.
  - The clearance check of every approach, entry, release, retreat and lift is SW-ORC's whole-path check: TCP lines
    with continuous IK every ≤ 4 mm, each sample checked at ≤ 4 mm and ≤ 1° per joint against every rule, before
    every motion (SW-ORC design §8.3, `tests/test_handoff_path_check.py`).
  - The CTS coater case from the item is in that test. This unit's old allocation (510, 775, heading 70.4°, 130 mm
    retreat) clears the WET sub-enclosure by ≥ 20 mm at both retreat end points but touches it mid-retreat.
  - Taught poses in 04-build are accepted only when that check passes.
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
* **Transit hubs** (SW-ORC `mcore_orc/kinematics.py`; the planner's mid-point between stations):
  `HUB_DEG` = [0, −70, −35, 60, 0, 0]° (MCORE-240) for every tool state without a wafer; with a wafer on the fork the
  **wafer hub** `HUB_WAFER_DEG` = [−23.921, −91.366, −41.676, 29.918, −59.447, −77.978]°, also the hold pose with a
  wafer ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) Step 0b, owner decision 2026-12-19: SW-ORC
  bounds the paddle tilt to 30° while a wafer is on the fork; the paddle is tilted 65° at `HUB_DEG`). The wafer hub is
  the hand-off orientation (`R_flange_fork`, paddle level, tilt 0.0°) at the old hub's TCP + (−50, +100, +100) mm,
  paddle heading 180°, picked by a clearance search (`platform/software/units/orchestrator/04-build/src/twin-native/
  bench/wafer_hub.py`, `wafer_hub.json`: 100 grid positions × 24 headings, strict twin with the fork and a wafer):
  smallest clearance margin 27.96 mm (strict twin, exact meshes: link6 to the fork neck, 32.96 mm against the 5 mm
  self rule; every pair the twin reports as a lower bound lies above it; `wafer_hub.json` `exact_margin`; the GPU
  evaluator's 8.76 mm is its unrefined lower bound for link4 to the fork neck), joint margin 30.5° (rule 10°), σ_min
  0.128 m/rad (floor 0.10, `calcs/study.py`). Hold-time clearance there: the park cradle 81.1 mm (link1 → P10
  cantilever, rule 10), CTS-SPN 151.4 mm with the lid closed and 130.2 mm with it raised (rule 20; box-gap lower
  bounds). Renders: `isaac-rl/img/p3_wafer_hub.png` (both hubs, tilt labelled), `isaac-rl/img/p3_wafer_leg.gif` (a
  stored wafer leg through the wafer hub). PM review of the pose in the Step 0b PR; ARM-INT re-teaches it with the
  hand-off poses in 04-build.

### ARM-INT-R05 · Collision
* The Damiao drives run in MIT/position mode with current limits.
* The driver watches the joint following error and the current residual against a gravity model (URDF masses).
  Above a threshold it commands a Cat 1 stop within one 2 ms CAN cycle. The ≤ 50 ms budget is detection.
* Stop distance 28 mm at 250 mm/s, 1.1 mm at 20 mm/s (§F1).
* Thresholds are set in 05 from 20 transfer runs: 3× the 99.9th percentile of the residual.

### ARM-INT-R06 · Precision interlock
* Park pose **[−147.5, −80, −30, −8, −8, −90]°** (MCORE-240, `calcs/park_cradle.py`), seated on the park cradle
  (§6.2). The old park [0, −75, −10, 70, 0, 0]° self-collides on the vendor meshes (8 pairs) and is retired.
* Envelope (vendor meshes + tools): radius 402 mm from the base axis, top 673 mm above the deck, 120 mm under the FFU
  (rule 30).
  * The 140 mm / 656 mm of the first design came from the point model; on the vendor meshes the old park measures
    197 mm. The radius is larger because the arm lies over the cradle toward deck (600, 200).
  * Cell rules (ICD-03 3.4, no exclusions): +19.9 mm (fork tines → FRM-ENC walls).
  * Front door: 80 mm (the lowest parked y).
  * J1 at −147.5°: margin 12.9° to the URDF limit, 7.9° to the soft limit; repeatability ±0.04°.
  * Point model (`calcs/arm_calcs.py` §F2, the model other units' clearance calcs use; re-run 2026-12-23,
    [MCORE-277](https://plane.raybello.com/voltpak/browse/MCORE-277/)): seated park radius 338 mm, top 673 mm,
    71 mm to the other stations and walls (nearest: walls; rule 30 mm, R02), joint margin 13°, gravity torque
    J2 / J3 / J4 3.78 / 5.07 / 1.29 N·m on the cradle. The 79 mm of the first F2 search belongs to the retired park
    and stays in §F2 as the record. `calcs/poses_draft.yaml` now carries the seated park.
* Held by the cradle, not by torque: every joint is carried with no tool, the fork or the docking tool.
* `state().parked` is true only when the arm is seated: joints within 0.5° of the park pose and the speed is zero.
  SW-ORC-R03 refuses PRS fine steps otherwise.
* Unpowered on the seat, the arm moves ≤ 0.11°. Unpowered anywhere on the final leg, it sags onto the cradle and
  friction holds it ≤ 2.6° off the seat (§6.2); SW-ORC re-seats it on power restore.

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
Arm 4.7 kg (UNVERIFIED, weigh on receipt) + riser 0.77 kg = 5.47 kg ≤ 5.5 (the cradle stands on the deck and is not part of this budget). Highest point 673 mm parked. The FRM-ENC
roof allocation is 794 mm.

## 6. Safety: Cat 1 stop, door lock, park cradle, maintenance mode (R05, R06, R12)

### 6.1 Stop sequence (owner decision 2026-12-14: arm Cat 1, everything else as SYS-016)
```
 trigger (e-stop, door-open request, collision, fault)
   │ 0 ms     safety relay: motion rail for stages/spin + heaters OFF (< 100 ms, unchanged)
   │          arm branch: delayed output starts (ELC-PWR, ≤ 0.5 s), arm STOP input asserted to the driver (IOB)
   │ ≤ 50 ms  driver commands a controlled stop at 2 m/s² (1 m/s² with a wafer)
   │ ≤ 175 ms arm stopped at 250 mm/s (28 mm travel)
   │ ≤ 500 ms delayed safety output opens the arm branch even if the driver did nothing
   ▼          arm unpowered: links settle on gravity; in park the arm already rests on the cradle
```
* Door-open request (SF-11): the operator presses the request button. SW-ORC finishes or aborts the step, the driver
  moves to park at corridor speed, and `parked` is confirmed by the joint readback. The IOB then releases the
  FRM-ENC guard lock. If the arm fails to park within 20 s, the door stays locked and an alarm is raised.
* E-stop: Cat 1 for the arm (above), Cat 0 for everything else (SAF-HAZ SF-01 changes accordingly: OI-2).

### 6.2 Park cradle P07–P11 (MCORE-240; review.md items 24–28; Step 0 option A′)

Plane: [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT). Owner direction 2026-12-15: the
arm parks resting on a fixed padded cradle, so removing power moves nothing. Calcs `calcs/park_cradle.py` (output
`park_cradle_output.txt`, data `calcs/data/park.json`, `park_sag.json`), exact check `cad/park_cradle_brep.py`
(output `park_cradle_brep_output.txt`), CAD `cad/arm_int_cad.py`, renders `calcs/park_cradle_renders.py`.

![Park on the cradle](img/park_cradle_park.png)

![Before / after](img/park_cradle_before_after.png)

![Riser, park cradle and the arm seated in it (img/render.py)](img/riser_and_parts.png)

**What it is.**
* **Two vees under the arm.** The P09 vee sits under link6, on its J5-side half; the flange-side half is taken by
  the ARM-ATC master and tool envelopes. The P08 vee sits under link3, next to J4. Each head is one BASF Ultrafuse TPU 95A print
  with every outer edge R2.
  * P09 has 90° flanks and a 120° funnel lead-in, 10 mm long on each side. It captures ±9.7 mm.
  * P08 is a plain 90° vee. It captures ±1.0 mm against the 0.56 mm worst-case stack. There is no room for a
    lead-in, because the J4 housing of link4 sits 1.2 mm from its flank tips.
* **Support (Step 0 option A′, below).** One 1 × 1/8 in 6061 square tube column (C12) at deck **(618, 346)**, outside
  the CTS-SPN zone, carries both heads on two Carvera 6061 cantilevers: P11 (157 mm, link6) and P10 (97 mm, link3,
  43 mm below its head, which stands on a 61 mm C15 post). Stack on one M6 tie-rod (C13), preloaded from the top:
  P07 – lower tube – P11 – upper tube – P10 – nut. P07 (3/8 in, L-shaped 64 × 88) is located 3-2-1 on the deck grid
  (ICD-01 1.4): pin (637.5, 312.5), clamp bolts (587.5, 337.5) and (612.5, 387.5). There is no drilling into ordered
  parts, and nothing touches the riser. One source for every dimension: `calcs/cradle_support.py`.
* **Fixing.** Each head socket slips 6 mm over a 3/4 in square 6061 bar (C15) standing in a 12 mm pocket of its
  cantilever (M5 from below) and is held by 2 × M3 × 8 screws into the bar, with their heads sunk ≥ 3 mm in the TPU.

![Seats](img/park_cradle_seats.png)

| Check (exact geometry: full-resolution vendor meshes, the head prisms, SW-ORC tool envelopes) | Result | Rule |
|---|---|---|
| Support, no tool / fork / docking tool (vendor URDF masses, LP, μ 0.3) | every joint carried, residual 0.000 N·m; largest pad force 13.5 N; TPU 0.45 MPa (× 2.2 on 1.0 MPa), 0.05 mm | all joints, incl. J2 |
| Seat and fixed final leg (15 mm, joint line, 20 mm/s), all tool states | non-contact ≥ 1.22 mm (calc), **3.41 mm** on the CAD with its R2 edges (BRep), link4 → P08; SW-ORC twin 2.67 mm (link4 → P08), 7.43 mm (link6 → its C15 spigot); self ≥ 16.6 mm; the pre-seat ≥ 11.7 mm from the cradle | 1.0 mm, contact only link3/link6 on their pad faces (item 25) |
| Capture | link6 ±9.7 mm, link3 ±1.0 mm; needed at contact: the 0.56 mm stack (drift across the vees 0 at the seat, the Cat 1 stop of 1.10 mm acts along the leg) | ≥ 0.56 mm |
| Power-off sag, from the seat and 3–15 mm up the leg, both inertia bounds, all tool states | on the seat: ≤ 0.11° of motion. From the leg: friction-held ≤ 2.6° off the seat. Every pair outside items 26/27 ≥ **2.50 mm** (link5 → the link3 head and its P10 / post support, the head with its support), **5.42 mm** exact BRep on the CAD. J4 turns ≤ 3.66° | 1.0 mm (item 26); J4 ≤ ±10° (item 27) |
| Worst sag hit | 221 mJ (all the potential energy, no losses); ≤ 841 mm/s; R30 into the TPU head with 38.1 mm of TPU to the column: 2.28 mm, 243 N, 1.6 MPa, **strain 6.0 %** | ≤ 12.5 % = half the ISO 815 test strain; BASF Ultrafuse TPU 95A compression set 38 % (72 h, 23 °C), [TDS v1.0](https://cdn.shopify.com/s/files/1/0264/8791/4555/files/Ultrafuse_TPU_95A_TDS_EN_v1.0.pdf) (item 30): × 2.1 |
| Support: column, cantilevers, post, fixings (`calcs/arm_calcs.py` L, 3D frame `calcs/cradle_frame.py`; PM conditions 2026-12-19) | static deflection at the seats, both heads seated, worst lateral direction: link3 0.137 mm, link6 0.203 mm (+ TPU 0.22 / 0.43 mm); power-off hits 197 N (link3, 221 mJ) / 115 N (link6, 98 mJ), approach at 20 mm/s ≤ 5.0 N; members × 7.9 (column foot), tie-rod × **2.4** (the preload joint opens at the hit: 3,745 N), tube pockets × 16.9, link3 post (C15) × 10.4, P07 deck screws × 6.0, P07 bending × 4.5; seat clearance after deflection and TPU: link3 2.31 mm (× 2.3 on the 1.0 mm floor), link6 6.79 mm; first mode 67 Hz empty, 25 Hz with the parked arm (drop holding torque once seated) | every margin ≥ 2 (PM) |
| Every other path: hand-offs, rack and dock tool paths | `park_cradle_brep_output.txt`: every wafer hand-off ≥ 13.0 mm (CUR-HOT, link2 → P08 head), the rack and dock tool paths ≥ 20.0 mm (RCK:5 fork → P07); the scripted PR #84 record path old park → via → pre-seat is **below** the rule (fork neck −0.10 mm on the riser top plate P01, independent of the cradle; link6 0.00 mm on P11): it is not a cell path, the move into the pre-seat is planned by SW-ORC (below). SW-ORC twin: 32 of 32 taught hand-off and tool plans pass; tools **carried** at the rack (couple lift, release approach): fork ≥ 19.2 mm, RCK:2–4 tools ≥ 35.0 mm. CTS-SPN stays F9 (below) | 10 mm |

![Final leg and power-off sag](img/park_cradle_settle.gif)

**Power-off rule** (review.md items 26–27). In an uncontrolled sag, link3 and link6 may touch any surface of their
own TPU head. So may the link4 J4 housing at the link3 head: that is the link4 faces within 45 mm of the J4 axis that
stay within 0.35 mm of the link4 surface over J4 park ±20° (measured rim runout 0.3 mm), 16.6 % of the link4 area.
Every other pair keeps 1.0 mm.

![J4 housing](img/park_cradle_j4_housing.png)

**SW-ORC requirements** (notes for SW-ORC; the R37 text changes after PR #77):
* `parked` = seated: joints within 0.5° of the park pose and the speed is zero. The twin shows the parked arm as
  "seated (designed fit)". The designed-fit floor belongs to the cradle bodies (1.0 mm, seat and fixed final leg
  only; item 25).
* Re-seat on power restore: if the arm is not seated within tolerance, hold position first. Then run a slow re-seat
  under the full collision rules (lift along the final leg to the pre-seat
  [−147.5, −76.172, −31.241, −4.341, −8, −90]°, then seat again at 20 mm/s) before any other move.
* The fixed final leg runs from the pre-seat to the park at ≤ 20 mm/s at the TCP (15 mm).
* Once seated, the driver drops the holding torque (the cradle carries every joint): the coupled arm-on-column
  lateral mode is ≥ 23 Hz (lower bound, `calcs/arm_calcs.py` L), near a position-loop bandwidth (UNVERIFIED).
  - Implemented in SW-ORC (`devices/arm.py`, SW-ORC design §7, [MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/)).
  - The torque drops only when the arm is parked, still, not held for a PRS fine step, has no fault, and
    `arm_park_seated` reads true.
  - Before any move, the servos come back at the measured joints, hold 1 s and are verified (seated, ≤ 0.1°),
    else `ARM_E08`.
  - It ships **off** until bench check B-250 measures the drive at servo disable (UNVERIFIED), and the 05 tap test
    confirms the mode.
* The approach into the pre-seat is planned by SW-ORC (after PR #77) with the cradle as a body: ≥ 5 mm inside the
  **cradle approach zone** (the volume within 60 mm of the pre-seat), 10 mm everywhere else (review.md item 29). A
  straight J2 lift above the pre-seat comes to 4.5 mm (link5 → P08), so it is a planned path, not a fixed lift.
* Power loss away from the cradle: the B601-DM has no brakes. A power loss during motion relies on the ELC-PWR
  delayed arm output (≤ 0.5 s) and the driver Cat 1 ramp; a free fall needs that output to fail; the cradle sag
  analysis covers the final 15 mm only (item 31; SAF-HAZ intake
  [MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/), ramp confirmation
  [MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/)).
  **PGM-REQ catch-up 2026-12-21** (`00-program/requirements/calcs/arm_cat1_holdtime.py`, ICD-09 §9.5, SAF-HAZ M-11):
  with mains present the ramp ends at 175 ms (300 ms with a wafer) against K5 ≥ 403 ms, provided the Cat 1 stop is
  a constant-deceleration ramp and does not reuse the 100 ms jerk ramp of ordinary moves (366 / 400 ms with it). A
  **mains drop** is different: the safety controller and the arm rail lose power within ≈ 12–40 ms, so there is no
  controlled stop and the arm sags from wherever it is; owner decision 2026-12-21: a ≈ 0.5 F rail buffer + mains-fail input is decided at M5 from the IT-11 sag and hold-up data; no buffer in rev 1.

**Proximity sensor (owner question).** It is worth it. A seated arm is a safety-relevant state: it releases the door
lock (SF-11). Joint readback alone cannot tell "seated" from "held by friction 1° off the seat after a sag", and the
B601-DM encoders are UNVERIFIED after a power cycle. Recommendation: one diffuse optical sensor in the P09 head,
looking up at link6 through a 4 mm hole, on a spare ELC-IOB digital input, about $25 (ASSUMPTION). That input is a
cross-unit change (ELC-IOB channel map, PGM-REQ): intake [MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/).
**Channel confirmed 2026-12-21 (PGM-REQ catch-up):** `arm_park_seated` on ELC-IOB X-J6.11 (DI24, 24 V PNP, census
#147; ICD-06 `din/arm_park_seated`; ICD-09 §9.5). ARM-INT adds the sensor and its bracket hole to this BOM and the
P09 head in its next PR; `parked` then needs the joint readback **and** this input.

**Carvera-milled parts** (AGENTS.md §3b):

| Part | Stock | Setups | Critical tolerance vs what the Carvera holds | Machine time |
|---|---|---|---|---|
| P07 cradle base plate | 6061 3/8 in offcut 70 × 92 | 1 | Ø8 H7 pin hole: helical interpolation, fallback hand reamer; the rest ±0.1 | 1.24 h |
| P10 cantilever, link3 | 6061 1 in, 92 × 120 | 2 (flip on the Ø6.5 rod hole + stock face) | 10 mm tube pocket and 12 mm spigot pocket square to the plate faces (Carvera ±0.1, holds); 25 mm thick = 2 × 12.5 per side (≤ 4 × the 1/8 in tool) | 12.48 h |
| P11 cantilever, link6 | 6061 1 in, 41 × 192 | 2 (as P10) | as P10; 188 mm length inside the 200 mm Y axis | 5.88 h |

Hours from `00-program/bom/calcs/carvera_rev1.py` (priority 5, arm hand-offs; `carvera_rev1_results.md`). P10 and P11
nest in one 6 × 8 in plate. The heads are TPU, which is soft by function (item 26), so they are printed (the Step 0
condition named "both heads" on the Carvera; they stay TPU by review.md item 26, PM decision 2026-12-15). The column
tubes and the C15 bars are COTS, saw-cut and drilled by hand (the 290 mm tube exceeds the Carvera Z).
**Carvera schedule (owner decision 2026-12-19):** with P10/P11 on the Carvera, plan A2's M3 batch is **7 h (2 working
days) late and finishes 2027-03-23**; M4 stays on time. The owner accepted the slip (option a); no JLCPCB part is
planned. Lever recorded, not applied: saw-rough the P10 blank before milling (`LEVERS_NOT_APPLIED`). This is a
schedule item, not a requirement change.

**Cost.** BOM **$1,302** vs allocation **$1,233** (`00-program/bom/cost-allocations.md`): **+$69**, the cradle stock and
fixings ($69: P10 + P11 1 in 6061 $32, P07 3/8 in $4, 2 ft 1 × 1/8 in tube $15, 3/4 in bar $4, M6 rod $4, pin and
bolts $8, screws $2), ASSUMPTION at the CXY-M0x stock class (2 × the CXY-M01 1/2 in rate for 1 in plate). Q9 updated
(below).

**F9 (CTS-SPN hand-off) stays open.** It is a SW-ORC self-collision finding: the arm comes within 5 mm of its own base
on the CTS-SPN place and pick. The study `calcs/f9_cts_study/README.md` (branch MCORE-240-f9-cts-study) shows that
neither a fork change nor a CTS-SPN move fixes it in this layout. The recommendation is a PGM-REQ layout study. The
CTS teach is unchanged, and WEE-M01 and ORD-018 are unaffected.

**Step 0: the outboard support (option A′; [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) Phase 3
Step 0, owner choice 2026-12-19, PM conditions 2026-12-19).** The cradle of PR #84 stood in the front strip before
layout E (ADR-0023) gave that strip to the coater: its P07 and link3 column overlapped CTS-SPN (base plates, tray,
bottle, lock, cylinder: 57,790 mm³ over 20 pairs, CAD exports) and the CTS lid arm M08, so the lid could not stroke
in Isaac Sim (0 %), and P07 also overlapped the FDR-TRY plate (4,699 mm³). The heads stay where they are (the park
pose and seats are unchanged; `park_cradle.py` asserts it). Their support moved:

* **Where.** One column at deck **(618, 346)**, the position searched against every static part and the carried
  paths: the free strip between the coater (x ≤ 605) and the tray plate (x ≥ 625, y ≤ 295) failed (the fork racked
  in RCK slot 5 stands 3.5 mm from a column at (626, 312), so the carried fork came to 0 mm on the couple lift and the
  release approach, rule 10 mm); (600, 345) put the P10 column block 2 mm under link2 on the CUR-HOT hand-offs. At
  (618, 346): link2 16.5 mm on CUR-HOT, the carried fork 19.2 mm, statics ≥ 3.0 mm.
* **P10 low, head on a post.** P10 sits 43 mm under the link3 head, so link2 passes over the column on the FDR
  picks: at the FDR-TRY / FDR-TAP / FDR-UPC targets of their designs (PRS-T4N, best wrist yaw, SW-ORC twin) the column,
  cantilevers and post keep ≥ 15.6 mm above the 10 mm rule. With P10 at head height they came to ≈ 1 mm. The P08
  head itself is unchanged: FDR-TRY bay 3 FL comes to 4.2 mm from it, on main as now (a finding on the PR #84 park
  location, reported separately).
* **Static clearance (cell check of the exports, booleans).** 0 mm³ overlap with every unit, the CTS lid at 0 to 55 mm
  stroke included. Nearest: CTS-SPN M10 tray 3.0 mm to P07 (worst-case build stack **1.29 mm ≥ 1.0**,
  `calcs/cradle_stackup.py`), FDR-TRY 10.5 mm, fork racked in RCK slot 5 20.1 mm, RCK slot 5 plate 24.4 mm, FRM-BAS
  arm pedestal 15 mm; the upper parts ≥ 13 mm worst case. ICD-01 named exception (PGM-REQ PR): the column stands in
  the arm corridor and the free corner, outside the CTS zone; the cantilevers and heads pass over the CTS and FDR
  zones above their height caps; P07 takes a deck-level strip of the CTS zone.
* **The CTS-SPN lid strokes** in Isaac Sim with colliders on: 99.999 % of its 55 mm, hold error 0.0003 mm, no
  penetration (`benchmarks/p2b_mechanism_stroke.md` in isaac-rl; was 0 %, stopped on the link3 column).
* **SW-ORC twin**: park and the park exit leg seated for every tool state; 32 of 32 hand-off and tool plans; stored
  transits re-planned: 62 legs in 39 contexts (geometry `879845c513873fb6`), all 62 pass on the native and the Python checker (5 of the old 62 crossed the new column).

![Step 0: the ARM-INT export before (origin/main, two columns from P07 in the front strip) and after (one outboard column, P10 low, the link3 head on its post)](img/park_cradle_step0_diff.png)

![Step 0 before / after](../../../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_step0_before_after.png)

![The cradle in the cell](img/park_cradle_cell_context.png)

![P10 cantilever, link3 (Carvera 6061, 88 × 115 × 25)](img/ARM-INT-P10_park-cradle-cantilever-link3.png)

![P11 cantilever, link6 (Carvera 6061, 37 × 188 × 25)](img/ARM-INT-P11_park-cradle-cantilever-link6.png)

![P07 base plate (Carvera 6061 3/8 in, L 64 × 88)](img/ARM-INT-P07_park-cradle-base.png)

![Sections along the cantilevers](../../../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_step0_section.png)

![CTS-SPN lid stroke with the outboard cradle (Isaac Sim, PhysX, colliders on)](../../../../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_step0_cts_lid_stroke.gif)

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
* **Open interface item (Q10, [MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/)):** joint-target
  streaming with velocity targets and torque feedforward is not specified here or in ICD-06. In simulation it was what
  kept a planned path within 0.5 mm (§10 Q10).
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
| FRM-ENC | roof ≥ 703 mm above the deck at the arm (673 + 30; the FFU underside at 794 gives 120); front-door guard lock |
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
| Q9 | The park cradle (MCORE-240) adds $35 (stock and fixings, ASSUMPTION): ARM-INT BOM $1,268 vs allocation $1,233. **Updated 2026-12-19 (Step 0 option A′):** the outboard support makes it **$69, BOM $1,302, +$69** (an earlier $58 figure had an arithmetic error). | **PM decision under the owner's cost delegation of 2026-12-17: accepted** (review.md Q9); rolled into `cost-allocations.md` and the MV study (`allocations.py` OVERRUNS). Lever for the MV study: P10/P11 from PRS/ATC 1 in 6061 offcuts (−$32). Earlier levers: drop the Ø8 locating pin (C14) and locate P07 on two grid bolts with a printed jig (−$5). |
| Q8 | The B601-DM rated torque (~9 N·m J1–J3, ~3 N·m J4–J6) is UNVERIFIED and J2 reaches 10.9 N·m static in the most stretched pose. | Accept for design; measure J2 current and temperature in 05 over 20 transfer cycles; if over, move the WIO cassette 30 mm toward the arm. |
| Q10 (open interface item, [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), 2026-12-20; tracked in [MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/)) | **Joint-target streaming and torque feedforward.** In simulation (isaac-rl Phase 4, PhysX), following a twin-proven path within SW-ORC's 0.5 mm `PLAN_MARGIN` needed three things: position targets ramped at the drive rate (240 Hz in sim), a velocity target, and an inverse-dynamics torque feedforward. With 50 ms step targets the path was left by up to 8 mm; with all three, 0.03 mm (exact model). With the feedforward model wrong by ±15 % (masses / inertias) and ±10 % (payload) it was 5.9 mm again: a static gravity error against the placeholder PD (Kp 180 N·m/rad, UNVERIFIED). Which layer could run that loop on the real cell, and at what rate? **What the sources say:** the drives run "MIT/position mode with current limits" (§6, R05); "the SDK holds the 2 ms motor loop" over USB-CAN at 1 Mbit/s (§7). The ICD-06 §6.5 API has `move_to_pose(…, speed_class)` and a 50 Hz state `stream`. **Not specified anywhere:** a setpoint-streaming call, velocity targets, torque feedforward, the host command rate, and which device runs the 2 ms loop (cell PC with the SDK, the USB-CAN adapter or the drive). ADR-0014 says the PC never closes a servo loop. ICD-09 says nothing on the command path (open item 09-2). The vendor links in ADR-0019 are not quoted for control modes or frame rates. | **Not decided; a proposal only:** `rebot_driver` streams MIT-mode frames (position, velocity, Kp, Kd, torque feedforward) per joint from the cell PC at the SDK loop rate. The drive closes PD and current, so the PC closes no loop (ADR-0014). The feedforward comes from the URDF model (`calcs/arm_model.py`). CAN load estimate (not measured): 6 command + 6 reply frames of ~125 bit per cycle is ~0.75 Mbit/s at 500 Hz (75 % of 1 Mbit/s) and ~0.38 Mbit/s at 250 Hz. **Bench (04-build):** stream Phase 4 held-out references at (a) waypoints with a speed class (today's API) and (b) 250 / 500 Hz MIT frames with feedforward; log the encoders at ≥ 500 Hz; compute cross-track deviation per link with `isaac-rl/scripts/p4_tracking.py` against the 0.5 mm plan margin; identify the static gravity model. Owners: ARM-INT (driver), SW-ORC (path execution), PGM-REQ (an ICD-06 §6.5 streaming call). [MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/) covers the bench measurement, the gravity-model identification, the drive interface spec and the plan margin from measured data (`twin.yaml` `rules.plan_margin_mm`). |

## 11. Fabrication routes and why

| Part | Route | Why |
|---|---|---|
| C01 riser tube | COTS cut to length | 200 mm exceeds the Carvera Z (130 mm); a stock tube is the lightest rigid option (0.56 kg, ADR-0017 cap 0.8) |
| P01/P02 locating plates | SendCutSend 6061 1/8 in | flat profiles; ship with the FRM-BAS deck order |
| P03 clips, P06 DIN carrier | AD5M PETG | dry, ambient, not in a metrology loop (cost rule: print) |
| P08/P09 park cradle heads | AD5M TPU 95A | soft by function (review.md item 26): a link may hit them in a power-off sag; not machinable |
| P07 park cradle base plate | Carvera 6061 3/8 in | flat, one setup, Ø8 H7 locating hole; fits the Carvera envelope and material list (§6.2) |
| P10/P11 cradle cantilevers | Carvera 6061 1 in | two setups each (≤ 12.7 mm per side), pockets square to the faces; fit the 300 × 200 × 130 envelope (§6.2) |
| C12 cradle column, C15 head spigots / post | COTS tube and bar, saw-cut and drilled | the 290 mm tube exceeds the Carvera Z; square tube and bar need only square ends and drilled/tapped holes |
| P05 teach pin tool | Carvera 6061 | it carries the ICD-04 plate features whose repeatability matters (the slots) |
| C02–C10 | COTS | standard parts |

## 12. Verification approach (05)

* R01: PRS camera fiducial noise with the arm running transfers vs parked.
* R02: driver keep-out unit tests; run every taught pose and check clearances with feeler gauges at the closest
  points listed in the output.
* R03: wafer slip check, 20 transfers, camera mark on wafer and paddle.
* R04: timed re-teach.
* R05: stop distance with a high-speed camera; collision test against a foam block.
* R06: park readback; PRS fine operation refused when not parked. Cradle: tap test of each column with the arm seated and torque off (first mode ≥ 23 Hz, `calcs/arm_calcs.py` L).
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
