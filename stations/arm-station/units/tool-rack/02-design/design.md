# ARM-RCK · Tool rack — Design

| | |
|---|---|
| Unit | ARM-RCK, Plane: [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) (ARM-RCK), gate M3 |
| Author | agent:claude-arm-rck, 2026-12-14 |
| Requirements | `../01-requirements/requirements.md` (R01–R04 from plan.md 6.2.4, R05–R19 added). **Owner decision 2026-12-14: 5 tools, the spare is removed** (R01; PGM-REQ record [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)) |
| Inputs | ARM-INT (PR #34: model, rules), ARM-ATC (PR #58: ATC-TP plate, master envelope, unlatch only on PRESENT), ARM-WEE (PR #61: fork collar vees, fork CAD; rack bay intake [MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/)), CUR-HOT (PR #53), FRM-ENC scene (PR #56), **WIO-CAS / WIO-PAL (PR #66 @ a1e798c: carrier and prealigner bodies, extended WIO zone, their hand-off paths)**; ICD-01/02/04; the PRS dock side slide-in keeps the plate 60 mm from C and the 80 × 80 envelope (coordinator, 2026-12-14) |
| Parameters | `calcs/rck_params.py`: every number of the CAD and the calcs, with its source |
| Calcs | **PM round 3 (F1): `calcs/rck_twin_check.py` → `rck_twin_check_output.txt` (SW-ORC twin, every path, before/after), `calcs/rck_f1_brep_check.py` → `rck_f1_brep_check_output.txt` (exact BRep, PRS motion extremes), `calcs/rck_twin_runs_output.txt` (TV-1 / e2e engine runs)**; `calcs/rck_calcs.py` → `rck_calcs_output.txt` (sections A–K, quoted as calcs A … K); `calcs/rck_layout.py` → `rck_layout_output.txt` (slot search); `calcs/rck_sweep.py` (other stations' swept paths); `calcs/rck_arm_check.py` → `rck_arm_check_output.txt` (arm check R, P, H, X, E, B); `calcs/rck_wio_clearance.py` → `rck_wio_clearance_output.txt` |
| CAD | `cad/rck_cad.py` → part STEPs, `cad/export/ARM-RCK.step` + `.glb` (ADR-0018, deck frame), `cad/ARM-RCK_with_tools.step` (renders); placement in `00-program/layout/placements.yaml` |
| Visuals | `img/` (renders by `tools/render.py`, plots and the arm GIF by `img/render_rck.py`), section 10 |
| BOM | `bom.csv`: **BOM $228 vs allocation $90 (cost-allocations.md): +$138 after the PM's two cost levers, accepted for rev 1 by the owner (Q7)** |

## 1. What it is

Five cradles hold the five tools (scribe, probe, dispense, nozzle, wafer fork) by their **tool-plate frame** only.
Each tool carries a small collar under its ARM-ATC tool plate with three radial vees, and each cradle is a yoke with
three PEEK balls under those vees, on a square aluminium column. The master comes down on the plate from above, as at
the dock. Nothing in the rack touches a tool body, so the PRS tool redesigns (the side slide-in dock) change nothing
here as long as the tools keep the collar.

![Rack with the parked tools](img/rck_assembly.png)

| Slot | Tool | Collar class | Plate centre (deck) | Plate top (deck z) | Yaw | Tool hangs toward |
|---|---|---|---|---|---|---|
| 1 | scribe | D | (170, 280) | 120 | −135° | deck heading −45° |
| 2 | probe | D | (290, 310) | 120 | −90° | 0° |
| 3 | dispense | D | (360, 200) | 120 | −120° | −30° |
| 4 | nozzle | D | (310, 440) | 120 | −45° | +45° |
| 5 | wafer fork | F | **(720, 410)** (PM round 3, F1) | 200 | −120° | −30° |
| — | accessory block (purge cup, brush, scribe target) | — | (450, 260) | top 140 | 0° | — |

```
 Section through a docking-tool slot (Fm: interface T at z 0, +Z up; deck z = 120 + Fm z)
 z  0   ┤══ ATC-TP plate (Ø50 + lugs) ══╗ master comes down from above (Ø60 to z -6.1)
 z -4.3 ┤──── rack collar RCK-M05 (Ø48 disc under the plate; the tool bracket screws through it) ────
 z -7.5 ┤   tab (12 wide, r 34–46, 1.5 mm side chamfers) ── vee 90°, 2.0 deep ── 270° tab to r 56.5: steel target
 z -10.8┤   tab underside ──────── Ø4 PEEK ball ─────────── magnet N52 Ø10 × 4, 0.5 mm gap
 z -12.1┤══ yoke RCK-M01 top face = ball plane (1/4 in 6061, 1.5 mm reliefs under the tabs, Ø4 lead-in dowels) ══
 z -18.4┤══ yoke underside, 3 mm square socket ══
        │   column: 3/4 in 6061 square tube on an M6 tie-rod (nut on the yoke, thread in the base)
 z -112.7┤══ base plate RCK-S01 (1/4 in 6061) on 3 shim-ring pads, 3-2-1 on the deck grid ══
```

**Why a collar and a magnet (the plate alone cannot hold a docking tool).** The master envelopes the whole ATC-TP
plate (pads on top, the latch ring around it, the lug inserts under the lugs down to z −6.1). The only plate area a
cradle could touch is the 0.5 mm annulus between the plate edge and the Ø49 tool keep-out. And a docking tool's centre
of mass sits 45–65 mm toward C (ICD-04 §4.7), outside any support that fits under the plate. The collar puts three
vees at r 40 below z −7.5, under the master's inserts and inside the keep-out depth rule. The magnet holds the far vee
down (calcs B). The fork's centre of mass is inside its triangle, so it needs no magnet.

**Two collar classes, one cradle design.**

| Class | Tools | Vees (Fm) | Hold-down | Collar |
|---|---|---|---|---|
| F | wafer fork (ARM-WEE) | 40 / 140 / 230° (ARM-WEE's pattern) | gravity: CG 15.2 mm inside the triangle | ARM-WEE neck tabs (vees cut 2.0 deep, Q4) |
| D | scribe, probe, dispense, nozzle | 15 / 165 / 270°: every vee, ball and post at Fm y ≤ 16.5, outside the ICD-02 80 × 80 body (y ≥ 20) | N52 magnet under a steel target on the 270° tab | RCK-M05, made by ARM-RCK, given to the tool units (Q3) |

**Why the docking tools sit lower (z 120) and the slots moved.** Three findings drove the layout (§5):

1. With the 60 mm plate bracket (ICD-04 §4.7), a docking tool reaches from Fm y −46 to +126. The ICD-01 §1.3 slots
   overlap each other by up to 6.8 mm (arm check B).
2. At plate z 200, a docking tool's body (z 150–195) sits in the arm's swept volume. The arm passes there when it
   serves WIO, CUR and the feeders: wherever the arm can reach a slot, the swept path is closer than 20 mm (median
   −10 mm, best +7 mm). At z 120 the docking tools and their cradles stay inside the 120 mm that ARM-INT allocated to
   the rack, and every other station's path keeps ≥ 30.1 mm (arm check E).
3. The fork is parked only while a docking tool is on the arm. Its old slot 5 bay (ARM-WEE pose (275, 225)) took the
   space of two docking cradles. It moved to the corridor behind the arm at (440, 580) (Q2b), checked against the
   docking-tool paths only. **PM round 3 (SW-ORC finding F1, [MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/)):
   the empty cradle stays on the deck while the fork runs the wafer paths, and at (440, 580) it lay under the wrist on
   the CTS-SPN and WET-BNC hand-offs (contact). The cradle moved to (720, 410), yaw −120, plate z 200, in the empty
   front strip of the PRS zone (§5a, Q2d), where every path clears it (CTS 28.0 mm, WET 45.0 mm).**

## 2. Results against the requirements

| Req | Design | Result | Status |
|---|---|---|---|
| ARM-RCK-R01 slots | 5 cradles (owner decision: no spare): 4 class D, 1 class F, each with a reflective presence sensor | §3, calcs H | meets (design); T in 05 |
| ARM-RCK-R02 extras | accessory block: PP purge cup, nylon brush, Si target chip | arm check X: cup 0.71, brush 0.60, target 0.45 | meets (A); D in 05 |
| ARM-RCK-R03 build | SendCutSend base plates and yoke blanks, Carvera finishing, PEEK balls, vees on the tools | §13 | changed by the owner's Carvera rule (Q6) |
| ARM-RCK-R04 position | 5 slots of §1; docking plates at z 120, fork at z 200; the rack leaves the ICD-01 zone; fork cradle in the PRS-zone front strip (PM round 3) | §5, §5a | Q1, Q2 approved; **ICD-01 zone exception Q2d** |
| ARM-RCK-R05 plate-frame interface | collar standard in Fm; nothing inside the master envelope + 2 mm: posts ≥ 3.5 mm outside r 30 at the inserts' height, collar tabs 1.4 mm under the inserts | calcs A | meets |
| ARM-RCK-R06 re-seat | Maxwell vees, 45° flanks (tan 45 > μ 0.3: self-centring) | ~3 µm estimate vs ±100 µm (calcs F) | meets (A); T in 05 |
| ARM-RCK-R07 capture | 2.0 mm vee mouths + 1.5 mm tab chamfers against Ø4 dowel posts | 2.00 mm / 2.86° both classes (1.20 / 2.73° with the fork as built, Q4) | meets with Q4 |
| ARM-RCK-R08 retention | magnet 5.3 N (model) on class D; gravity on the fork | tipping × 2.44 at CG y 65 (× 1.71 if the pull is 30 % low: **thin**, OI-2); 0.5 g bump: every vee stays loaded (≥ 1.1 N D, ≥ 0.06 N F) | meets (A, thin); T in 05 |
| ARM-RCK-R09 forces | pull-off = magnet + weight | 7.8 N (9.4 N if the magnet is 30 % strong) ≤ 10 | meets |
| ARM-RCK-R10 presence | ITR8307 + comparator on RCK-J01, 1.5 mm under a flat land of the back tab | 11 mA per slot, 55 mA for 5, open drain to the IOB | design; T in 05 (OI-3) |
| ARM-RCK-R11 arm paths | ARM-INT model, real rack + parked tools, PR #66 WIO bodies, 2 mm steps; **SW-ORC twin on every hand-off (PM round 3)** | every slot passes (scores 0.14–0.62); arm links ≥ 25.5 mm from the rack; carried tool ≥ 7.4 mm from the other slots (rule 5, Q2c); other stations ≥ 28.2 mm; every other station's path ≥ 30.1 mm from the rack (ARM-INT model, empty fork cradle included) and **≥ 28.0 mm on the SW-ORC twin (CTS-SPN)** | meets (A) |
| ARM-RCK-R12 parked envelopes | 3D point clouds; slot 5 exact BRep (PM round 3) | pairs ≥ 7.4 mm (rule 5, Q2c); other stations ≥ 22.8 mm; arm-base keep-out cleared by 2.2 mm; WIO-CAS carrier 41.0 mm; slot 5 + parked fork ≥ 53.0 mm from every station, ≥ 58.7 mm from PRS-CXY/FST/CHK at the CXY hard stops | meets (A); keep-out thin |
| ARM-RCK-R13 hot surfaces | — | 50.8 mm to the CUR lid, 54.3 mm to the plate (≥ 43) | meets |
| ARM-RCK-R14 mass | CAD + fasteners | 1.76 kg (≤ 4.0) | meets |
| ARM-RCK-R15 fixing | 3-2-1 per base plate (PM review round 1): 1 locating pin, 2 M6 clamp bolts, 3 shim-ring pads on the deck grid | 5 plates; a refitted plate needs its slot re-taught | meets with Q6 |
| ARM-RCK-R16 electrical safety | 5 V from the IOB, no exposed live parts, recessed magnets | calcs J | meets (I) |
| ARM-RCK-R17 fabrication | Carvera: 5 yokes (finishing), 4 collars, accessory block; laser: 5 base plates + 5 blanks; JLCPCB: sensor PCBs | §13 | meets (I) |
| ARM-RCK-R18 extras reachable | accessory block at (450, 260) | arm check X | meets (A) |
| ARM-RCK-R19 cost | `bom.csv` | $228 vs $90 (collars in the tool budgets, 3-2-1 fixing) | **over, accepted for rev 1 by the owner (Q7)** |

## 3. Parts

| Part | What | Route | Why this route |
|---|---|---|---|
| RCK-M01 yoke D × 4 / RCK-M02 yoke F × 1 | 1/4 in 6061 sector r 31–54 with lobes (D trimmed to Fm y ≤ 18.5; F bore contoured outside the fork's lift shadow + 1.5 mm, `rck_fork_shadow.py`); top face = ball plane; reamed ball holes, reamed 4 H7 post holes, reliefs under the tabs, magnet and sensor pockets, column socket, M6 clearance | SendCutSend blank (RCK-S02/S03) + Carvera finishing | a flat profile: the laser cuts it in the base-plate order; the Carvera does only the precise features (2.2 h for four, 1.1 h for the fork yoke) |
| RCK-M05 rack collar × 4 | Ø48 × 6.5 disc + 3 tabs with 2.0 mm vees and 1.5 mm side chamfers, target pocket, 4 × M3, wire bore, U1/U2 bores | Carvera 6061 | tool-side precision part, 2 setups (12.1 h for four) |
| RCK-M04 accessory block | cup and brush pockets, target land | Carvera 6061 | small block from an offcut |
| RCK-S01 base plates A–E | one per column group, 76–175 mm, tapped tie-rod holes, 1 locating-pin hole, 2 M6 | SendCutSend 6061 1/4 in | plain profiles, one order with the blanks |
| RCK-C04 column tube × 6 | 3/4 in square 6061 tube, saw-cut 105 mm (docking), 184 mm (fork), 126 mm (accessory) | COTS, cut by hand | square ends by saw + file; the fork column's end face needs Z > 130 mm |
| RCK-C01…C12 | PEEK balls Ø4, N52 magnets, tie-rods, Ø4 dowels, locating pins, shim rings, cup, brush, Si chip, harness | COTS | — |
| RCK-J01 × 5 | ITR8307 + LMV331 sensor PCBA, 7.6 × 10 mm (opto 2.5 mm off centre) | JLCPCB | FR4 (no fiberglass on the Carvera) |

**Assembly order.**

1. Press the balls and the dowels into the yokes. Fit the magnets with shims (force gauge: 5.3 N at the target, OI-2).
2. Screw each tie-rod into its tapped base plate, slide on the column tube and set the yoke on top (square socket).
   Align the yoke yaw with the slot gauge (a printed template of the slot axes, ±0.5°) and torque the nut to ~3.5 N·m.
3. Set each base plate on the deck on its locating pin, then 2 M6 bolts through the shim-ring pads (a third pad sits
   around the pin). Teach the slot after every refit: the rotation is held by the clamp friction only.
4. Fit the sensor PCBs into their pockets. Route the harness under the base plates to the RCK pass-through.
5. Fit the accessory column with the cup, the brush and the chip.

## 4. Interfaces

**Tool side (ICD-04 §4.6, proposed; Q3).** The rack interface is defined in the tool-plate frame Fm and nothing else:

* collar underside (vee plane) at z −10.8; tabs z −7.5 … −10.8, 12 wide, r 34–46 (class D 270° tab to r 56.5);
* three 90° radial vees **2.0 mm deep** centred on r 40: class F at 40/140/230°, class D at 15/165/270°;
* 1.5 × 45° chamfers on the lower side edges of every tab (the lead-in, against the rack posts);
* class D: a Ø10 × 2 low-carbon steel target flush in the 270° tab at r 51; a flat, bare or clear-anodised land beside
  the vee on the back tab (sensor), r 34–44, 2–6 mm off the vee axis;
* rack columns kept free of tool parts below the collar: r ≤ 9.5 around each ball and post down to z −20, and the yoke
  plan area **all the way down** (the pick is a straight 60 mm lift, so anything under the yoke comes up through it):
  class D r 31–54, the side away from Fm +Y, y ≤ 18.5; class F the yoke contoured around the ARM-WEE fork's shadow
  (`calcs/rck_fork_shadow.json`, 1.5 mm gap; PM check round 2, `03-review/review.md`);
* docking tools: the tool bracket screws to the collar underside on the ATC-TP 4 × M3 / 30 mm square (the screws go
  through the collar into the plate). The collar adds 6.5 mm between the plate and the bracket and 36 g (calcs I).

**Arm side.** ARM-ATC R16: OPEN only on PRESENT from this slot. Pick: the master comes in OPEN 60 mm above T and goes
down to T at ≤ 20 mm/s; it LOCKs, checks the ID, then lifts 60 mm. The magnet lets go within the first millimetre
(calcs C). Place: the reverse, with OPEN on PRESENT. No rock at the rack. Taught poses: T at the five slot positions of
§1 (docking plates at z 120, fork at z 200).

**IOB (ICD-06; Q5).** 5 digital inputs (open drain, pull-up on the IOB), 5 V 55 mA for 5 sensors.

**Deck (3-2-1, PM review round 1).** One plate per column group (`cad/cad_report.json` base_plates): A (slot 1),
B (slot 2), C (slot 3 + accessory), D (slot 4), E (slot 5 fork). Each has 1 locating pin (Ø8 g6 in a reamed 8 H7 hole)
and 2 M6 clamp bolts on deck grid holes, with a 1.0 mm shim-ring pad under each bolt and around the pin. The pin sets
X/Y; the clamp friction holds the rotation, so **a refitted plate needs its slot re-taught** (SW-ORC / ARM-INT
teach step, R15).

## 5. Slot layout (R04, R11, R12; `calcs/rck_layout.py`, `calcs/rck_sweep.py`, `calcs/rck_arm_check.py`)

![Layout before / after](img/layout_before_after.png)

**Search.** Candidate plates on a 10 mm grid at 15° yaw steps in the RCK zone and the open arm corridor
(x 110–600, y 110–610). Docking candidates sit at plate z 120, fork candidates at z 200. Each candidate must pass:

* **G:** ≥ 20 mm from every other station body (FRM-ENC scene with the PR #66 WIO bodies), ≥ 30 mm inside the walls,
  outside the r 100 arm-base keep-out, ≥ 43 mm from the CUR plate and lid. 6,613 docking and 6,458 fork candidates pass.
* **A0:** reach T and T + 60 mm with the carried tool under the ARM-INT rules. 2,176 docking and 2,456 fork candidates
  pass.
* **S:** stay ≥ 20 mm from the swept volume of every other station's accepted path (arm links + tool + wafer, 534 k
  voxels). The fork is checked only against the docking-tool paths (PRS dock, feeders, trays, up-camera), because it
  is on the arm for every wafer path. 2,071 docking and 2,438 fork candidates pass.
* **P:** parked envelopes and cradles ≥ 5 mm apart (Q2c). A random-restart search picks the fork plus 4 docking slots
  with the least footprint outside the RCK zone, then walks every pick path with the arm.

**What the search showed.**

* With 10 mm between parked envelopes, at most 3 docking tools fit with the PR #66 WIO bodies (4 before them).
  With 5 mm, 4 fit plus the fork.
* Nothing fits with the fork kept at the ARM-WEE slot 5 pose: its hanging bay over x 132–314, y 186–264 takes the room
  of two docking cradles.
* A fifth docking tool (the old spare) never fits under these rules; the owner removed it.

## 5a. Fork cradle relocation (PM round 3, SW-ORC finding F1, [MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/))

![Top view before / after: the arm at the CTS sample nearest the rack](img/f1_top_before_after.png)

**Finding.** The SW-ORC digital twin (PR #75, design §8.6 F1) refused the CTS-SPN and WET-BNC hand-offs by default:
at (440, 580) the empty slot 5 cradle (RCK-M02 yoke, column, base plate E) lies under link 5 / link 6 / changer, and
the hand-offs touch it (−0.6 mm, contact; the twin subtracts the tessellation deviation). The simulation ran with the
exclusion `rck-slot5-fork-cradle`. Two causes: Q2b checked the fork position against the docking-tool paths only
(the fork is on the arm for the wafer paths), and `calcs/rck_arm_check.py` E dropped the whole class F slot from the
wafer paths, so the **empty cradle**, which stays on the deck, was never a body for them. Fixed: E keeps the empty
cradle (`RACK_NF`).

**Search.** Swept volume of every SW-ORC path (twin moving bodies: link hulls, changer, fork, tines, wafer; all
wafer hand-offs incl. the WIO-CAS slots 1–5, the docking-tool paths, the PRS dock, the joint moves from and to park),
3 mm voxels, plus the ARM-INT feeder / tray / up-camera paths (`rck_sweep.py`). Candidates on a 20 mm × 30° grid
(10 mm × 15° near the result), plate z 200, the real slot 5 parts and the parked ARM-WEE fork. Rules: empty cradle
≥ 20 mm from the wafer paths, cradle + parked fork ≥ 20 mm from the docking-tool paths and the stations, ≥ 5 mm from
the other slots, ≥ 30 mm from the walls, outside the r 100 arm-base keep-out, and inside B601 J1 reach (mount yaw 90°,
J1 ±160°: no slot can sit at base headings −125° … −55°, the front centre of the corridor).

* **The arm corridor (ICD-01 §1.5, x ≤ 620) has no pose.** The front centre (x 480–560, y 140–240, which clears
  every path by ≥ 50 mm) is in the J1 dead zone: no IK at plate height. The rest is under the CTS / WET / PRS paths
  or within 20 mm of FDR-TRY / PRS-MFR (best corridor candidate (560, 590): −19.8 mm against the rule).
* **The empty front strip of the PRS zone** (x 620–1000, y 300–465: the PRS-MFR frame starts at y 465) holds the
  fork with margin. **Result: plate (720, 410), yaw −120, z 200** (column foot (676, 410), base plate E 76 × 76 on
  the deck grid, pin (662.5, 362.5), bolts (662.5, 387.5) and (687.5, 362.5)).

**Checks at (720, 410)** (outputs in `calcs/`):

| Check | Result | Rule |
|---|---|---|
| SW-ORC twin, every wafer hand-off (`rck_twin_check_output.txt`), nearest ARM-RCK part | CTS-SPN **28.0 mm** (was −0.6, contact), WET-BNC **45.0** (was −0.6), CUR 38.0, WIO-PAL 44.3, WIO-CAS slots 1–5 ≥ 45.0, PRS chuck 92.5; no ARM-RCK pair amber or red | ≥ 20 |
| Twin, docking tools at RCK:1–4 and the PRS dock with the fork parked | unchanged: links / tool ≥ 10.2 mm from the rack; PRS dock 92.5 | ≥ 10 own station |
| Twin, fork place / pick at RCK:5 | links ≥ 34.1 mm from the rack, joint margin **38.3°** (SW-ORC seed updated) | ≥ 10 / ≥ 10° |
| ARM-INT model, slot 5 pick path (`rck_arm_check_output.txt` R) | score **0.62**, joint margin **38.3°**, other stations 72.9 mm, arm → rack 25.5 mm | ≥ 0 / ≥ 10° / ≥ 20 / ≥ 10 |
| Exact BRepExtrema, cradle + parked fork (`rck_f1_brep_check_output.txt`) | PRS-MFR **57.7 mm** (tray), PRS-DCK bar 192.4, scribe parked in the dock 207.2, PRS-OPT 253.9, FDR-TRY 53.0, FDR-UPC **53.0**, FDR-TAP 183.0, CTS-SPN 228.0, ARM-INT 88.0, other rack slots 170.1 | ≥ 20 (≥ 5 rack) |
| BRepExtrema, PRS-CXY + FST + CHK at the 9 corners of the CXY hard stops (±26.5 mm) | worst **58.7 mm** at (−26.5, −26.5) | ≥ 20 |
| Exact seat-and-lift check, slot 5 (`../cad/rck_lift_check_output.txt`) | unchanged by the move (cradle and fork move together): 0 frames with overlap | 0 |
| SW-ORC engine, e2e-smoke and TV-1 (1 and 2 wafers) with the exclusion removed (`rck_twin_runs_output.txt`) | TV-1 2 wafers 77/77, 1 wafer 39/39, e2e-smoke 15/15: Complete, **no alarms** | Complete, no alarm |

**Access (PM condition 3).** The cradle and the parked fork occupy x 666–845, y 310–464, deck z 30–200, behind the
feeder tray (y ≤ 295) and in front of the PRS-MFR tray (57.7 mm). They are 305 mm behind the right front door plane
(door x 512–968) and their top (deck z 200) is 122 mm below the PRS chuck seat plane (bench 507.8). A hand reaching
through the right door to the chuck for maintenance or wafer recovery passes over them; they do not block it. The
fork lifts out of its cradle by hand (60 mm straight up) when more room is needed, and base plate E comes off with 2
bolts (re-teach slot 5 after a refit, R15).

**Deviation (ICD-01 §1.3 / §1.5, Q2d).** The slot 5 column (≤ 200 mm) stands in the PRS zone's front strip, outside
the RCK zone, as the Q2b position stood in the arm corridor. The strip holds no PRS hardware (PRS-MFR from y 465) and
the PRS units keep ≥ 57.7 mm at their motion extremes. The PM folds the ICD-01 text into the PGM-REQ catch-up after
this PR. `rck_cad.py` keeps base plates out of the PRS zone from y 465 (the frame front) instead of y 300.

**Park pose.** The transits in the TV-1 / e2e runs go through the current ARM-INT park [0, −75, −10, 70, 0, 0].
A self-collision finding on that park (SW-UI, vendor meshes) will change it in a separate ARM-INT PR; the transits
through park and the slot 5 pick are re-checked there.

## 5b. Layout E: base plate C to the former CTS zone (ADR-0023, in effect; placement PR [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

The owner accepted layout E on 2026-12-16 (ADR-0023). Base plate C (slot 3 + the accessory block) is re-fixed on the
deck grid **+125 x, +475 y**: `rck_params.PLATE_C_MOVE`; `rck_cad.base_plates()` builds the plate where it was designed
and checked (`PRE_E`) and translates it by the grid multiple, so it is the same part with its holes on grid holes.

| Item | Before | After |
|---|---|---|
| Slot 3 (dispense, class D) | (360, 200), yaw −120, plate top z 120 | **(485, 675)**, yaw −120, z 120 |
| Plate C (175 × 124) | x 316–490, y 190–314 | **x 441–615, y 665–789** (31 mm to the back inner face) |
| 3-2-1 fixing | pin (337.5, 262.5), bolts (387.5, 287.5), (462.5, 212.5) | **pin (462.5, 737.5), bolts (512.5, 762.5), (587.5, 687.5)** |
| Accessory block | x 414–486, y 249–271 | **x 539–611, y 724–746** |
| Slot 3 couple / release, strict twin | joint margin 11.4° | **jm 29.5°, own 26.2 / 10, other 95.0 / 20, structure 28.0 / 10, self 1.4 / 0 (one-apart pair)** |

* Every other slot and the fork cradle (slot 5) are unchanged and pass (placement_check.py).
* **Carvera route:** RCK-M04 (accessory block) and the yokes are the same parts with the same stock and toolpaths;
  only their deck position changes. Plate C stays SendCutSend (RCK-S01). No change to `carvera_rev1.py`.
* **Cost: BOM $408 vs allocation $90 (cost-allocations.md), unchanged** (+$0: same parts and quantities); the overrun
  stays as accepted by the owner (Q7).
* Slot 3 is re-taught on the cell (the pin sets X/Y; SW-ORC seed `poses.SEEDS["RCK:3"]`).

![Deck before / after](../04-build/img/layout_E_deck.png)
![RCK slot 3 dock and undock on the strict twin](../04-build/img/layout_E_rck3_dock.gif)

## 6. Arm reach and clearance (R11, R18; `calcs/rck_arm_check.py`)

**Model.** The ARM-INT model unchanged (URDF, collision points, 200 mm riser, study rules), the FRM-ENC scene with
ARM-INT's RCK box removed and the PR #66 WIO bodies in place of ARM-INT's WIO boxes, ARM-ATC's master with the wedge,
the designed ARM-WEE fork. The rack is its real geometry as 4 mm point clouds (radius 3.46 mm, conservative): every
cradle and every parked tool (docking tools as the ICD-02 envelope, the fork as designed).

| Path (2 mm steps, continuous IK) | Score | Worst point | Along the whole path: other stations / arm links → rack / tool → other slots / joint margin |
|---|---|---|---|
| Slot 1 scribe: approach 60 (empty), lift 60 with the tool | 0.26 | approach 2 mm | 36.5 / 25.5 / 7.4 / 42.2° |
| Slot 2 probe | 0.49 | approach 0 mm | 50.8 / 25.5 / 11.5 / 33.0° |
| Slot 3 dispense | 0.14 | approach 0 mm, joint margin **11.4°** | 28.2 / 25.5 / 23.8 / 11.4° |
| Slot 4 nozzle | 0.14 | lift 62 mm, σ_min 0.114 | 33.8 / 25.5 / 24.8 / 20.2° |
| Slot 5 fork (720, 410), PM round 3 | 0.62 | approach 62 mm | 41.6 / 25.5 / 244.8 / 38.3° |
| Accessories (docking tool, working point 120 mm off the plate, dip 8 mm) | cup 0.71, brush 0.60, target 0.45 | — | other stations ≥ 59 mm |

Rules: other stations ≥ 20 mm, arm links → rack ≥ 10 mm, carried tool → other slots ≥ 5 mm (Q2c), joint margin ≥ 10°,
walls ≥ 30 mm, σ_min ≥ 0.10.

**Every other station's path with the rack present (arm check E; ≥ 20 mm).**

| Path | Nearest rack body |
|---|---|
| CUR hotplate (design path) | 30.1 mm |
| WIO-PAL (255, 120), −70°, retreat 70 (PR #66) | 30.1 mm |
| CTS coater (design path) | 37.6 mm |
| WIO-CAS (130, 120), z 180–220, −110°, retreat 90 (PR #66) | 50.1–90.1 mm |
| WET 166°, retreat 60 (ARM-WEE Q3) | 59.5 mm |
| PRS dock, feeders, trays, up-camera (the fork parked at (720, 410)) | ≥ 74.2 mm (feeder lane 3) |
| PRS chuck | 171.6 mm |

**Clearance to the WIO-CAS carrier of PR #66** (`rck_wio_clearance_output.txt`): the parked rack and tools are 41.0 mm
from the carrier (31.0 mm from the prealigner). The arm, master and tool along every rack pick path stay ≥ 40.4 mm from
the carrier (slot 1) and ≥ 28.2 mm from the prealigner (slot 3). PR #66 checked the ARM-WEE slot 5 fork pick at 22.3 mm
from the carrier; with the fork at (720, 410) (PM round 3), its pick path is 344.6 mm from it.

![Clearance along every pick path](img/arm_path_clearance.png)
![Arm at every slot](img/rack_pick_paths.gif)

## 7. Requirement by requirement

### R05 Plate-frame interface (calcs A)

* The master's lowest point is the lug inserts at Fm z −6.1. The collar tabs start at z −7.5, 1.4 mm under them
  (ARM-WEE uses the same 1.4 mm). The tab roots start at r 20, inside the Ø49 keep-out only below z −7.5.
* The lead-in posts stand at r ≥ 33.5 and reach z −6.0, ≥ 3.5 mm outside the master's Ø60 (r 30) at the inserts'
  height and nowhere above the plate.
* Ball plane: ball centre z −11.63, yoke top −12.07 (both classes with Q4).

### R06 Re-seat (calcs F)

Ø4 PEEK balls in 45° vees self-centre (tan 45 = 1 > μ 0.3). The friction-limited residual is ~1 µm per contact
(Slocum's estimate, normal stiffness 876 N/mm). With ×3 for placement scatter, the plate centre repeats to ~3 µm
against ±100 µm. The docking column sways 1 µm under a 0.5 g bump (1,445 N/mm, first mode 339 Hz); the fork column
gives 229 N/mm and 152 Hz. T: 20 cycles in 05.

### R07 Capture (calcs G)

| Class | Vees only | Vees + posts | DR-03 |
|---|---|---|---|
| D | 2.00 mm / 2.86° | 2.00 mm / 2.86° | meets |
| F with Q4 (2.0 mm vees) | 2.00 / 2.86° | 2.00 / 2.86° | meets |
| F before Q4 (1.2 mm vees) | 1.20 / 1.72° | 1.20 / 2.73° | below; ARM-WEE now has the 2.0 mm vees (MCORE-203) |

No post may stand toward the hanging side (Fm +Y), because it would be inside the tool body. There the vee mouth alone
gives the capture, which is why the vees are 2.0 mm deep. ARM-INT's worst hand-off error is 0.78 mm / 0.36°.

![Capture](img/capture.png)

### R08 Retention, R09 forces (calcs B, C)

* **Fork.** CG 15.2 mm inside its vee triangle. Under a 0.5 g bump in any direction every vee keeps ≥ 0.06 N (CG
  height from the ARM-WEE export, z −36.7). Gravity only.
* **Docking tool, 250 g, CG anywhere in Fm y 45–65.**
  * Without the magnet the 270° vee lifts (−2.7 N).
  * A factor of 2 on tipping needs 4.37 N of magnet at y 65. The design pull is **5.33 N** (model) at the 0.5 mm gap:
    × 2.44.
  * If the real pull is 30 % lower, the factor is × 1.71 (**thin**, OI-2). The gap is shim-set and force-gauge checked
    in 04; a Ø10 × 5 magnet in the same pocket is the fallback.
* **Bump.** 0.5 g in any direction, CG y 45–65: every vee keeps ≥ 1.1 N.
* **Pick.** 5.3 N + 2.5 N = **7.8 N** axial (R09 ≤ 10). It is 9.4 N if the pull is 30 % above the model. The magnet
  force falls off within the first mm. ARM-ATC holds 110 N (× 14). No rack actuator.

![Magnet pull](img/magnet_pull.png)

### Contact stress (calcs D)

On a 45° 6061 flank, the heaviest vee is a docking tool with the magnet (4.8 N). Ø4 PEEK ball: peak pressure 139 MPa,
max shear 43 MPa against PEEK's 59 MPa shear yield. That is × 1.37 (**thin**, but the ball is the replaceable rack
part), and × 3.2 for the 6061 vee on the tool. A steel ball would load the tool's 6061 vee to × 0.54: it would brinell
the tools. Fork: × 2.7.

### Strength and stiffness (calcs E)

Worst case: the arm pushes 25 N (ARM-INT, no lever) on a seated tool.

| Item | Value | Factor |
|---|---|---|
| tab root bending, 12 × 3.3, 17.3 N at r 40 | 12.7 MPa | × 22 (1.3 mm left above the 2.0 mm vee) |
| yoke, farthest vee 82 mm from the column, 1/4 in | 15.3 MPa, 0.16 mm elastic | × 18 |
| column tube 3/4 × 1/16 in: 2 kN tie-rod preload + 25 N at 64 mm | 20.2 MPa | × 13.6 |
| tube joint opening under the push moment | — | × 11.9 |
| M6 thread hand-tapped in the 1/4 in base plate | 5.7 kN strip | × 2.9 on the preload |
| tube buckling under the preload | 112 kN | × 56 |

### R10 Presence (calcs H)

An ITR8307 reflective opto sits 1.5 mm under a flat land of a tab (class D: the 270° tab; class F: the 40° tab, since
the 230° tab land is inside the fork's lift shadow), at r 39.8, 4 mm off the vee axis. A comparator (LMV331) sits with
it on a 7.6 × 10 mm PCB (long side radial) in a yoke pocket centred 6.5 mm off the vee axis: the pocket clears the
ball hole by 1.05 mm and the magnet pocket by 1.45 mm (PM check round 2).

* Seated: near the opto's peak response (~1 mm).
* Collar 3 mm up: gap 4.5 mm, about 20 % of the seated signal (datasheet curve). That is below the comparator
  threshold, which is set at 50 % of the seated signal in 05.
* Output: open drain to an IOB input, 11 mA per slot.
* Non-contact: it adds no force to the seat.
* OI-3: the part choice and the land finish. Black anodise would kill the signal, so the land is left bare or
  clear-anodised (ICD rule above).

### R13 Hot surfaces (arm check H)

The nearest rack part or parked tool is 50.8 mm from the closed CUR lid, 54.3 mm from the plate and 88.5 mm from the
open lid (≥ 43). Nothing on the rack is printed (DR-06).

### R14 Mass (calcs I)

Modelled parts 1,488 g + fasteners, dowels, harness 275 g = **1.76 kg** (≤ 4.0). The rack collar adds 36 g to each
docking tool (inside its 250 g, ICD-02 §2.3).

## 8. Compliance and safety (IEC/UL 61010-1, ADR-0020; calcs J)

| Item | Value | Basis |
|---|---|---|
| Shock | 5 V DC only on the rack (sensors) | DR-10; below 61010-1 6.3.1 hazardous-live |
| Energy / fire | IOB 5 V branch fused (ICD-09); 55 mA for 5 sensors | limited-energy circuit (61010-1 9.4) |
| Moving parts | none on the rack; the arm's hazards are ARM-INT / SAF-HAZ | 61010-1 7.3 |
| Magnets | 4 × N52 Ø10 × 4, recessed, 5.3 N: no pinch a person can feel; a pacemaker note goes in the manual | SAF-HAZ note |
| Sharp edges | edges broken 0.3 × 45°, dowel tops chamfered 0.5 | 61010-1 8.2.1 |
| Hot surfaces | 50.8 mm from the CUR plate and lid; nothing printed on the rack | R13, DR-06 |
| Operator access (PM round 3) | the fork cradle sits 305 mm behind the right front door, 122 mm under the PRS chuck seat plane, under the reach line to the chuck; the fork lifts out by hand | §5a |
| Falling tool | a tool not seated reads not-PRESENT, so ARM-ATC will not open (R16); a dropped 250 g tool falls ≤ 120 mm (fork ≤ 200 mm) inside the closed cell | equipment damage only (SAF-HAZ FMEA input) |

**Thin margins (flagged; accepted by the PM at review round 1, 2026-12-15, all measured in 05):**

* magnet tipping factor if the pull is 30 % below the model: × 1.71 (OI-2);
* PEEK ball contact: × 1.37;
* slot 3 dispense joint margin: 11.4° against 10° (path score 0.14);
* parked envelopes 7.4 mm apart and the carried tool 7.4 mm from slot 2 (rule 5 mm, Q2c), on ICD-02 allowances;
* the arm-base keep-out cleared by 2.2 mm (slot 2 cradle);
* fork capture until Q4 is done: 1.20 mm.

## 9. Cost (AGENTS.md 4a)

**BOM $228 vs allocation $90 (cost-allocations.md): $138 over, accepted for rev 1 by the owner (Q7, 2026-12-15); the
remaining levers go to the MV cost-down study (`cost-allocations.md`, overruns table).**
No line is a quote: all are ASSUMPTION or catalogue-class prices.

| Line | Amount | Basis |
|---|---|---|
| 5 base plates + 5 yoke blanks (SendCutSend) | $90 | ASSUMPTION (ELC-PWR-P01 class) |
| Sensor PCBA × 10 + harness × 5 (kept, PM Q5) | $37 | ASSUMPTION (small JLCPCB PCBA lines) |
| Locating pins (5), fixing kits (5) | $40 | catalogue class |
| PEEK balls, magnets, dowels, tie-rods | $25 | catalogue class |
| Column tube 4 ft | $22 | catalogue class |
| Cup, brush | $8 | — |
| Accessory-block offcut | $5 | ASSUMPTION |

**Applied at the PM review (round 1), −$46:**

* The rack collars RCK-M05 and their steel targets move to the tool units' budgets, where ICD-04 §4.6 puts them
  (~$5.30 per docking tool: 5/16 in 6061 stock and a Ø10 × 2 steel disc; PRS-T1S/T2P/T3D/T4N, [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)).
  ARM-RCK still mills them on the Carvera.
* 3-2-1 fixing on every base plate instead of full type P: 1 pin and 2 clamp bolts instead of 2 pins and 3 bolts. A
  refitted plate needs its slot re-taught (§4).

Not taken: the bare-sensor / IOB-ADC lever (−$25). The PM keeps the small sensor PCBAs (Q5), because the IOB is not
designed yet and 5 more ADC channels is a poor trade.

Why it is still over:

* The $90 allocation assumed one printed rack with steel vee inserts.
* The owner's Carvera rule, the plate-frame interface and the hold-down for off-axis tools made it metal yokes on
  columns.
* The layout spreads the rack over five base plates.

**MV cost-down candidates (owner decision Q7):**

* Yoke blanks and base plates from the ORD-017 deck-sheet remnant, if it fits (about −$40). It needs supplier
  contact, so it is an owner action on ORD-017 ([MCORE-214](https://plane.raybello.com/voltpak/browse/MCORE-214/)).
* One combined base plate where neighbouring slots allow (about −$15).
* The sensor PCBAs on one shared rack panel (about −$10).

**PM round 3 (F1, MCORE-226): no cost change.** `bom.csv` sum $227.75, unchanged (same parts and quantities; base plate E keeps its 76 × 76 size, only its hole positions move); `allocations.py` re-run gives no change.

Re-run on this branch: `00-program/bom/calcs/allocations.py` → projected cell **$19,654** (was $19,516 on main before
this PR; `cost-allocations.md`, `cost-rollup.md`).

## 10. Visuals and how to regenerate

| File | What | Command |
|---|---|---|
| `img/rck_assembly.png` | the rack with the parked tools (iso, top, front, right) | `python3 tools/render.py assembly …/cad/ARM-RCK_with_tools.step --unit ARM-RCK --views iso,top,front,right` |
| `img/part_M01_yoke_D.png`, `part_M02_yoke_F.png`, `part_M05_rack_collar.png` | made parts (Fm) | `tools/render.py part …/cad/ARM-RCK-<part>_Fm.step --views iso,top,bottom` |
| `img/place_slot1.gif` | a docking tool (collar, plate, ICD-02 body envelope) coming down 25 mm into slot 1, interference check | `tools/render.py gif --script …/cad/rck_cad.py:place --param dz --range 25 0 --collide --collide-min 0.001` |
| `img/place_slot5.gif` | the ARM-WEE fork (export STEP) coming down the full 60 mm lift into slot 5, interference check | `tools/render.py gif --script …/cad/rck_cad.py:place5 --param dz --range 60 0 --collide --collide-min 0.001` |
| `img/M02_yoke_F_diff.png` | fork yoke before/after the PM check round 2 (contoured bore, reliefs, sensor at 40°) | `tools/render.py diff …/cad/ARM-RCK-M02_yoke_F_Fm.step --before <sha>` |
| `cad/rck_lift_check_output.txt` | exact seat-and-lift check, slots 1 and 5, dz 0–60 mm: overlap and min distances | `python3 cad/rck_lift_check.py` |
| `img/layout_before_after.png`, `arm_path_clearance.png`, `magnet_pull.png`, `capture.png`, `rack_pick_paths.gif` | calcs plots and the arm at every slot | `python3 img/render_rck.py` |
| `img/cell_context.png` | the rack in the cell | `python3 tools/assemble_cell.py --png …` |
| `img/f1_top_before_after.png` | PM round 3 (F1): top view of the rack and the arm corridor, fork cradle at (440, 580) and (720, 410), the arm at the CTS sample nearest the rack | `python3 img/render_f1.py` (SW-ORC twin) |
| `img/f1_handoffs.gif` | PM round 3 (F1): CTS-SPN place before and after, WET-BNC place, fork placed into slot 5; red = contact, amber = below the rule | `python3 img/render_f1.py` |
| `img/f1_cradle_diff.png` | ARM-RCK export before / after (top, iso) | `tools/render.py diff …/cad/export/ARM-RCK.step --before origin/main` |

`assemble_cell.py` warns on bounding-box overlaps between ARM-RCK and CUR-HOT, WET, WIO and ARM-INT. The rack is spread
around the arm, so its one bounding box covers parts of its neighbours. The real distances are point-to-body in arm
check P (≥ 22.8 mm to every station, 2.2 mm outside the arm-base keep-out).

## 11. Open questions (for the design review)

Q1–Q6 were decided by the Project Manager on 2026-12-15 (PR #68 review round 1, `../03-review/review.md`): all as
recommended, except that Q5 keeps the small sensor PCBAs. The owner accepted Q7 (cost) the same day. Owner decision
already taken: **5 tools, the spare is removed** (2026-12-14; R01, plan.md 6.2.4, ICD-01 §1.3, ICD-02 §2.7, ARM-ATC;
PGM-REQ record [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)).

| # | Question | Recommendation |
|---|---|---|
| Q1 | R04 / ICD-01 §1.3 put the plate tops at deck z 200. At z 200 a docking tool sits in the arm's swept paths to WIO, CUR and the feeders wherever the arm can reach it. | **Docking-tool plates at z 120, the fork at z 200.** The docking tools and their cradles then stay inside the ≤ 120 mm that ARM-INT allocated to the rack, and every other path keeps ≥ 30.1 mm. ICD-01 §1.3/§1.5 and R04 via PGM-REQ ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)). |
| Q2 | The ICD-01 §1.3 slot list does not hold docking tools with the 60 mm bracket (−6.8 mm overlaps), and the rack no longer fits the RCK zone. | **Adopt the 5 slots of §1.** The rack zone becomes the 5 slot columns plus the accessory block (≤ 120 mm high except the fork column, ≤ 200). The ICD-01 §1.5 corridor rule names these columns. PGM-REQ [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/). |
| Q2b | The fork's ARM-WEE pose (275, 225) leaves no room for 4 docking cradles. | **Fork at (440, 580), yaw −120, plate z 200** (passes its pick path at 0.21; 346.8 mm from the WIO carrier). The fork only has to clear the docking-tool paths, which it does by ≥ 127 mm. `placements.yaml` ARM-WEE entry moved in this PR; closes [MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/). |
| **Q2d (PM round 3, F1)** | The fork cradle at (440, 580) lies under the wrist on the CTS-SPN and WET-BNC hand-offs (SW-ORC twin: −0.6 mm, contact). Q2b checked it against the docking-tool paths only, and `rck_arm_check.py` E dropped the whole class F slot, empty cradle included, from the wafer paths. | **Cradle at (720, 410), yaw −120, plate z 200** (§5a). Clears every path (CTS 28.0, WET 45.0 mm), the PRS units at their motion extremes by ≥ 57.7 mm, fork pick score 0.62 / joint margin 38.3°. **Design deviation: ICD-01 §1.3/§1.5 zone exception** (the front strip of the PRS zone, x 620–1000, y 300–465, is empty; the corridor reasoning of Q2b). The PM folds the ICD-01 text into the PGM-REQ catch-up. No ordered part and no cost changes. |
| Q2c | Clearance between parked tools: with 10 mm, only 3 docking tools fit with the PR #66 WIO bodies. | **≥ 5 mm between parked envelopes, and between the carried tool and the other slots on the vertical pick path.** The arm links keep 10 mm and other stations 20 mm. The envelopes are ICD-02 allowances (the scribe is 56 × 56 plus a 20 mm lower body), and ARM-INT leaves the tool's clearance within its own station to the ICDs. Measured with the real tools in 05. |
| Q3 | The rack holds docking tools through a collar under the ATC-TP plate (class D vees, steel target); ICD-04 §4.6 said "the ICD-02 ball set". | **Adopt the collar standard (§4); ARM-RCK makes the 4 RCK-M05 collars.** The tool brackets attach 6.5 mm lower; +36 g per tool. Intake [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/). |
| Q4 | The fork's 1.2 mm vees give 1.20 mm capture (DR-03 asks 1.5). | **ARM-WEE cuts its vees 2.0 deep and chamfers the tab sides 1.5 × 45°** (CAM change, fork in build): capture 2.00 mm / 2.86°. Intake [MCORE-203](https://plane.raybello.com/voltpak/browse/MCORE-203/). |
| Q5 | Presence sensing on the IOB. | **5 open-drain digital inputs + 5 V 55 mA** on the ELC-IOB expansion board. Intake [MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/). |
| Q6 | R03 "SendCutSend base + printed cradles with steel vee inserts", and the base-plate fixing. | **R03 → "SendCutSend base plates and yoke blanks, Carvera finishing, PEEK balls; vees on the tools"** (owner Carvera rule). **Decided at the review: 3-2-1 fixing per plate** (1 pin, 2 M6 bolts, 3 shim pads); a refitted plate is re-taught. |
| Q7 (owner) | BOM $228 vs the $90 allocation (+$138; cell $19,654), after the PM's two levers. | **Owner decision 2026-12-15: accepted for rev 1**; the ORD-017 remnant lever and the others go to the MV cost-down study ([MCORE-214](https://plane.raybello.com/voltpak/browse/MCORE-214/)). |

**Open build items:**

* **OI-1:** PEEK Ø4 ball supplier and grade.
* **OI-2:** magnet pull measured on the first yoke with a force gauge; shims to 4.4–6 N; Ø10 × 5 fallback.
* **OI-3:** ITR8307 choice, comparator threshold and land finish; ambient IR in the closed cell.
* **OI-4:** slot-gauge template for the yoke yaw at assembly.
* **OI-5 (PM review):** 0.5 g bump test on the parked fork. Its smallest vee load is +0.06 N (calcs B): positive but
  small. Tap or shake test in 05 with the fork seated; no vee may lift (camera or feeler at the three vees).

## 12. Verification approach (05)

| Req | Test |
|---|---|
| R01 / R10 | each slot: PRESENT when seated; not PRESENT with the collar 3 mm up and when empty; all 5 tools |
| R06 | 20 place / pick cycles per collar class, dial indicator on the plate centre and a camera mark |
| R07 | tool set down by hand on a jig at ±1.5 mm / ±2° offsets: seats without binding |
| R08 | force gauge at the docking-tool CG point (y 65): no vee lifts below 2 × weight; tap test at 0.5 g |
| R09 | force gauge on the plate: pull-off ≤ 10 N |
| R11 / R18 / Q2c | taught paths run with clearances measured (feeler, camera), with the real tools in their slots |
| R13 | thermocouple on the nearest rack part with CUR at 200 °C |
| R15 | remove and refit each base plate 3 times, re-teach the slot each time, then 10 picks per slot: re-pick within the ARM-ATC capture |
| R08 (fork, OI-5) | 0.5 g bump on the parked fork: no vee lifts |

## 13. Carvera-milled parts (rev 1, AGENTS.md 3b)

Rules: route `mill-carvera`, envelope 300 × 200 × 130, 6061 / PEEK, 1/8 in shank tools, internal radius ≥ 0.8,
pockets ≤ 4 × tool Ø, two-sided parts re-registered on features (plan 5.1, DR-08). Times from
`00-program/bom/calcs/carvera_rev1.py` (queue P5).

| Part | Size (mm) | Stock | Setups | Critical tolerance vs the Carvera | Time |
|---|---|---|---|---|---|
| RCK-M01 yoke D × 4 | 108 × 81 × 6.35 | SendCutSend blank (near-net) | 2 | ball-hole position ±0.05: OK (Carvera ±0.005 class). The 4 H7 post holes and the Ø3.90 ball holes are drilled undersize and **hand-reamed** (Carvera H7 is marginal) | 2.2 h (4 per fixture) |
| RCK-M02 yoke F × 1 | 108 × 95 × 6.35 | blank | 2 | as M01 | 1.1 h |
| RCK-M05 rack collar × 4 | 90 × 81 × 6.5 | 6061 5/16 in plate | 2 | vee depth 2.0 ± 0.05 and position ±0.05 at r 40: OK with a 90° chamfer mill; collar face flat to the plate (clamped by the 4 M3) | 12.1 h (4 per fixture) |
| RCK-M04 accessory block | 72 × 22 × 12 | 1/2 in offcut | 2 | none tight | 1.3 h |

**PM round 3 (F1):** the fork cradle move changes no part geometry: RCK-M02 (6061, no FR4/G10) is the same part with the same setups and 1.1 h; only base plate E (SendCutSend) gets its grid holes at the new place. The Carvera queue is unchanged.

The Carvera queue goes from 324.7 h (main, after PR #66) to **340.8 h** (+16.7 h for the rack, −0.6 h for one tool plate
fewer) and still meets M3 (2027-03-16; `carvera_rev1_results.md`).

Parts that fit the envelope but go elsewhere: the base plates RCK-S01 (≤ 175 × 124) and the yoke blanks go to
SendCutSend. They are plain 2D profiles that ship in one order and cost no Carvera time. The column tubes are bought
and cut by hand. The sensor PCBs are FR4 (JLCPCB).
