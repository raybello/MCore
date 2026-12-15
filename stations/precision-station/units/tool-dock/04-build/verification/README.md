# PRS-DCK · Docking-scene verification (scribe tool, ATC master, PRS optics)

Plane: [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) (PRS-DCK), with
[MCORE-28](https://plane.raybello.com/voltpak/browse/MCORE-28/) (PRS-T1S),
[MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/) (PRS-OPT),
[MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/) (ARM-ATC). Also resolves intake
[MCORE-190](https://plane.raybello.com/voltpak/browse/MCORE-190/) and re-checks
[MCORE-128](https://plane.raybello.com/voltpak/browse/MCORE-128/). Date 2026-12-14, agent:claude-prs-dck.

An outside render job said the scribe tool cannot reach its dock: from above, its front arm hits the objective once
it is more than about 10 mm above its seat. From the front, it must come in about 42 mm above its seat to clear the
dock bar, pins and cups, and that height is in the objective's path. The 30 mm focus slide is not enough. This folder
checks that claim on the merged CAD only. None of that job's "render only" dock edits are used.

## 0. Owner decision 2026-12-14: option 2, side slide-in dock with the objective fixed: PASS

The owner chose option 2 of section 3. The objective never moves. Sections 1–3 below are the record of the rev A
collision check that led to it.

**Design** (rev B):
* **DCK-BAR rev B**: `../jlcpcb/dck_bar_rev_b.py`, applied in `00-program/bom/calcs/jlc_cnc_package.py`, which
  writes the ORD-018 STEP, PDF and renders.
  * The pad back edge moves from y −25 to **−41.5**, and the tool opening is filled.
  * Posts: **6 → 3**. The front pair sits at |x| 8…16, and the +X side post is the slide end stop. Straight to
    z 40.5, 45° × 1 chamfer to **41.5**.
* **PRS-T1S rev B**: `tool-scribe/04-build/mill/t1s_cad_rev_b.py`.
  * The column moves behind the pad: y −38…−30.
  * Blades 0.05 × 6, 15 mm free: k 85.8 N/m.
  * Upper stop arm top at z 27.0.
  * Pad PCB at rel (−18, −3) (MCORE-115).
  * New T1S-ADB bracket to the ATC-TP at Fz (0, −120).
* **Path** (offsets of the ball plate from its seat, Fz):
  * Docking: approach +Y at (x −34, lift 40) → descend to lift **4.5** → slide **+X 34** → latched drop 4.5 → seated.
  * Undocking: master couples → 3° rock about the ball 2–3 line → lift 2 tilted → level to 4.5 → slide −X 34 →
    lift 40 → retreat −Y.
  * Fine stage at a Z retract of **6 mm** for the whole tool change.
* **Why these numbers:**
  * 4.5 mm is the lowest lift at which ball 3 clears the magnet cup (top z 39.2) by 2 mm. The vees are then 3.0 mm
    under the balls, and the posts 2.5 mm under the plate.
  * 4.5 is also the highest lift at which the scribe arm stays ≥ 2 mm under the objective (top 27.0 + 4.5 = 31.5,
    objective 34.0).
  * x −34: the working arm and the sensor bracket (x ≤ 13) clear the objective (r 17) by ≥ 4 mm during the descent.
  * The −X side keeps the ARM-INT J4 margin at ≥ 11.5°. The +X mirror gives 8.0° and fails.

| File | What |
|---|---|
| `side_slide_scene.py` → `side_slide_output.txt`, `side_slide_steps.json` | full docking and undocking, every moving body against every static body, ≤ 1 mm steps (drop 0.5 mm, rock 0.25°): 610 steps |
| `side_slide_arm_check.py` → `side_slide_arm_check_output.txt` | ARM-INT pose study (ARM-ATC's `atc_arm_check.py` model unchanged) on the new path, 2 mm steps, continuous IK, both sides |
| `ICD-change-request.md` | the ICD-02/04/08 and SW-ORC-R08 text for PGM-REQ (docking rule for every tool) |
| `../img/side_slide_{iso,front,right,top}.gif` | the sequence from 4 angles. Red: interference. Orange: a rule pair < 2 mm. Neither occurs |
| `../img/side_slide_poses.png` | seated, slide start, rock end, approach |

**Results** (pass rule: 0 interferences; ≥ 2 mm to the objective and the dock everywhere, except the coupling faces
inside the seat zone; arm rules of study.py):

| Check | Result |
|---|---|
| Interferences, 610 steps | **0** |
| Minimum distance to PRS-OPT (objective fixed at focus) | **2.50 mm**: T1S-FRM upper stop arm, during the slide |
| Minimum distance to the dock, rule pairs | **2.07 mm**: T1S-FRM column over the 12-pin block at the 40 mm approach lift. Rock: column to pad edge **2.61 mm** |
| Coupling faces in the seat zone | ≥ 0.25 mm (ball plate to the cup lip by design), no interference. Intended contacts: balls on vees, 12-pin compression |
| Stylus to wafer, Z retract 6 | **3.44 mm** at the end of the 3° rock |
| MCORE-128 seated overlaps (T1S-FRM × cup, T1S-BPL × 12-pin, T1S-SBK × bar) | **gone** (0 mm³) |
| ARM-INT, dock and undock (−X side) | **pass** (score 0.15): **J4 ≥ 11.5°** at the 40 mm lift, own station ≥ 30.6 mm, other ≥ 99 mm, walls 91 mm, σ_min 0.26 |
| ARM-INT, same path mirrored to +X | fails: J4/J6 8.0–8.9° |

**Capture:** the posts guide the last 2 mm of the drop. They give ±1.5 mm at the chamfer top on the −Y and +X
sides. The vees capture ±3.5 mm across each vee. R06 (±1.5 mm / 2°) is met by the vees. With 0.5 mm side clearance,
the posts are now end stops, not funnels.

**Every file, render and spec that relies on the dock geometry** (repository search for DCK-BAR, dock, lead-in,
posts, docking sequence, H_w + 40, the 60 mm offset, opening, lift to 30):

| Where | What it says | Status |
|---|---|---|
| `../jlcpcb/DCK-BAR.step`, `.pdf`, `_renders.png`, `README.md` | the ORD-018 part | **updated** (rev B, generated) |
| `00-program/bom/calcs/jlc_cnc_package.py` | DCK-BAR drawing rows 8 and 9, receipt checks, mods | **updated** |
| `00-program/bom/orders/ORD-018-…md` | DCK-BAR line, envelope, quote notes | **updated** (status stays draft) |
| `../cad/PRS-DCK_revB_assembly.step`, `00-program/layout/placements.yaml` (PRS-DCK, PRS-T1S) | cell CAD | **updated**. Cell re-rendered (`build/cell_report.md`, `docs/img/mcore-cell.png`) |
| `../build-log.md`, PRS-T1S, ARM-ATC and ARM-INT `04-build/build-log.md` | build-stage deviations: bar, tool, path, teach points | **updated** |
| PRS-T1S `04-build/mill/*` and `bom-changes.csv`; `00-program/bom/calcs/carvera_rev1.py` (+ results, `carvera-rev1.md`), `allocations.py`, `cost-allocations.md` | scribe rev B, new T1S-ADB, Carvera queue +0.2 h, cost unchanged | **updated** |
| `../img/side_slide_*.gif`, `side_slide_poses.png` | rev B visuals | **new** |
| ICD-02 §2.1, 2.3, 2.9, 2.10, open item 02-6; ICD-04 4.7; ICD-08 8.7 corridor; plan.md SW-ORC-R08 and the change table; SW-ORC `01-requirements` | docking rule for every tool | **change request** `ICD-change-request.md` → PGM-REQ intake [MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/) (AGENTS.md 3). Not edited here |
| PRS-DCK `02-design/design.md` 2 (posts, opening, z 44.5), `dck_params.py` (POST_TOP_Z, OPENING_*, BAR_Y), `dck_cad.py`, `dck_calcs.py` (plate-to-post gap), `cad/DCK-BAR.step`, `PRS-DCK_assembly.step`, `03-review/review.md` Q5/Q8 | rev A design record (passed stage) | **superseded** by the build-log entry and `dck_bar_rev_b.py`. Not edited (gate record) |
| PRS-T1S `02-design/design.md` 1 (column y −53…−43, blades 28 mm, "≥ 16 mm opening"), `t1s_params.py`, `cad/*.step`, `03-review` item 4 | rev A tool | **superseded** by the PRS-T1S build log and `04-build/mill` |
| PRS-T1S `02-design/scribe-trials.md` | trial plan | **not affected**. Checked: T0 noise 0.023 ≤ 0.033 mN, T1 breakaway unchanged, forces inside the 129 mN stop |
| ARM-ATC `02-design/design.md` 5 and the table at line 171, `calcs/atc_arm_check.py` D/W | vertical dock path, J4 14.5° | **superseded** by the ARM-ATC build log and `side_slide_arm_check.py` (J4 11.5°) |
| ARM-INT `02-design/design.md` 4.4, `calcs/scene.py` "PRS dock pad" box (y to −25) | dock offset (unchanged), pad box | box is **conservative** (larger than rev B). Unchanged |
| PRS-OPT `02-design/design.md` (ICD-02 row: illuminator on +X, so tools approach from −X or ±Y) | approach side | **consistent**: the slide comes from −X |
| ICD-03 neck under the dock (≤ H_w + 20.7 for y −100…−25) | paddle corridor | still valid. Rev B is shorter (to −41.5), and the bar underside is unchanged at H_w + 22.7 |
| 60 mm plate offset (ICD-02 §2.10 / ICD-04 4.7), tool plan envelope, ARM-RCK | rack and changer | **unchanged** |
| `dock_scene.py`, `options_check.py`, `dock_sequence_focus_*.gif`, `dock_seated.png` | PR #65 rev A check | kept as the record. Marked rev A |
| plan.md 916 (ICD-02 summary "lead-in posts"), ADR-0001 (DR-03 lead-ins), FMEA M-08 | generic | still true |

## Rev A record (PR #65)

| File | What |
|---|---|
| `dock_scene.py` | builds the scene, runs the sequence, makes the GIFs (shared venv `/Users/raybello/.venvs/mcore-cad`, `tools/render.py` as the library) |
| `dock_scene_output.txt` | all results: MCORE-190 check, seated pairs, lift limits, every interference per path segment |
| `dock_scene_steps.json` | per-step interferences and minimum clearance (323 steps) |
| `options_check.py` → `options_check_output.txt` | fix option 1 checked on the same scene |
| `../img/dock_sequence_focus_{iso,front,right,top}.gif` | the sequence from 4 angles. Red: bodies in interference. Orange: clearance < 5 mm |
| `../img/dock_seated.png` | the seated state from 4 angles |

## 1. Scene (merged CAD, frame Fz: optical axis, z above the focal plane H_w = 240)

* **PRS-MFR:** columns and bridge plate (`PRS-MFR_assembly_h272p5.step`, z − 240).
* **PRS-OPT:** `prs_opt_assembly.step`. The objective, body, insert, tube, camera and LED move together on the coarse-focus
  slide. Nominal focus is mid-slide (±15 mm, design R05). The back plate is fixed.
* **PRS-DCK:** the order STEP `04-build/jlcpcb/DCK-BAR.step` plus cup, magnet, pins, connectors and Hall from
  `PRS-DCK_assembly.step`.
* **PRS-T1S:** `PRS-T1S_assembly.step` without its Ø60 tool plate at C (superseded by ICD-02 2.10). The ARM-ATC
  tool plate ATC-TP is placed at Fz (0, −120), top at z 49.5 (ICD-02 2.10). The **adapter bracket is modelled here**:
  nobody has drawn it yet. It is the smallest bracket that meets the ATC-TP keep-out (Ø49 to 7 mm below T) and passes
  between the front posts (hub Ø20, strap 10 mm wide at z 41.5–45.46).
* **ARM-ATC:** the master from `export/ARM-ATC.step` (5° wedge, LOCKED), coaxial with the ATC-TP.
* **PRS-FST, PRS-CHK and PRS-CXY:** at their `placements.yaml` positions, lowered by the **3 mm Z retract**
  (ICD-02 2.3), so the wafer top is at z −3.

**Sequence** (ARM-ATC design 5, `atc_arm_check.py` D, PRS-DCK R15):

* **Docking:**
  1. Approach +Y at a lift of 30 mm (the retreat run backwards).
  2. Vertical descent 30 → 0 mm. The lead-in posts act over the last 5 mm.
  3. SEATED.
  4. Master up 20 mm, empty.
* **Undocking:**
  1. Master down 20 mm.
  2. Couple.
  3. 3° rock about the ball 2–3 line.
  4. Lift 5 mm tilted.
  5. Level.
  6. Lift to 30 mm.
  7. Retreat −Y 100 mm.

The check covers every moving body against every static body at 1 mm steps (0.25° steps in the rock). It reports the
interference volume where bodies overlap (OpenCascade common) and the minimum distance (BRepExtrema) for pairs within
5 mm.

**The arm links were not re-run.** The ARM-INT model in `atc_arm_check.py` already covers this exact path: arm links
26.3 mm from the PRS and J4 margin 14.5°. Here, the bodies that check reduced to an 80 × 80 box (the real tool, the
master and the dock) are checked exactly. The J4 margin for a longer lift comes from `atc_arm_check_output.txt`:
12.2° at 40 mm, 9.8° at 50 mm, and ≥ 10° up to 48 mm.

## 2. Results

### 2.1 Verdict: the collision is real

| Check (objective at focus unless stated) | Result |
|---|---|
| Highest straight lift from the seat before the tool hits the objective | **6.5 mm**: T1S-FRM upper stop arm (top z 27.5) × objective front (z 34) |
| Same, objective at the top of its 30 mm slide (+15) | **21.5 mm** |
| Same, objective at the bottom of the slide (−15) | 0 mm: the seated tool already hits the objective |
| Lowest lift from which a straight −Y retreat clears the dock, stack and frame | **42.5 mm**: T1S-FRM column (bottom z 2) × front lead-in posts (top z 44.5); 1.3 mm³ at 42.0 |
| Objective raise needed for that retreat | 42.5 − 6.5 = **36.0 mm** above focus. The slide gives +15 |

**Interference along the established path.** All 323 steps have at least one interference. In the seated, master
and rock steps, the only interferences are the MCORE-128 overlaps (2.2). Everywhere else the objective or the dock bar
is hit as well.

| Path segment | Steps with interference | Worst pairs (max volume, location in Fz) |
|---|---|---|
| Approach +Y at lift 30 | 101 / 101 | T1S-FRM × DCK-BAR 1086 mm³ (0, −82, 38); T1S-FRM × magnet 700 mm³; T1S-MOV × objective 615 mm³ (0, −11.5, 43.5) |
| Vertical descent 30 → 0 | 31 / 31 | T1S-MOV × objective 615 mm³ (steps 0–18, i.e. lift 30–12); T1S-FRM × objective 269 mm³ (lift 30–7); T1S-SBK × DCK-BAR 216 mm³ (lift 25–10, the bracket is wider than the 18 mm opening); T1S-FRM × DCK-CUP 104 mm³ (whole descent) |
| Seated, master up/down 20, rock | all | T1S-FRM × DCK-CUP 104 mm³ (135–160 mm³ during the rock and tilted lift); T1S-BPL × conn12 67 mm³ |
| Lift to 30 | 24 / 24 | as in the descent: objective from lift 6.5 mm, SBK × bar |
| Retreat −Y at lift 30 | 100 / 100 | as in the approach |

So both the "from above" and the "from the front" claims hold. Neither path is clear: the vertical path is blocked by
the objective above 6.5 mm, and the horizontal path needs 42.5 mm. **The cause is the tool, not the dock bar.** The
scribe's working arm sits 6.5 mm under the objective when docked, so the scribe can only enter or leave the dock by
moving sideways. Meanwhile its column hangs 37.5 mm below the ball plate, through the dock, so it can only enter or
leave by moving vertically. ICD-02 2.3 puts a working arm under the objective for every docking tool (probe,
dispense, nozzle), so the same conflict applies to all four tools.

### 2.2 Seated state: MCORE-128 is **not** fixed

| Pair | Seated | Note |
|---|---|---|
| T1S-FRM × DCK-CUP | **103.5 mm³** at (0, −51, 31) | the T1S column (y −53…−43) overlaps the cup (Ø22, to y −49); PRS-T1S fix: column depth ≤ 5.5 mm (front at −48.5) or a cup notch |
| T1S-BPL × conn12 | **67.3 mm³** at (−18, −63, 39.8) | the T1S pad pocket is still at rel (0, −20); [MCORE-115](https://plane.raybello.com/voltpak/browse/MCORE-115/) moves it to rel (−18, −3) (then only the intended 0.70 mm compression is left) |
| T1S-SBK × DCK-BAR (descent) | 216 mm³, lift 10–25 | the sensor bracket reaches x 13; the opening is \|x\| ≤ 9. PRS-T1S fix: bracket inside \|x\| ≤ 8 |
| balls × vee pins | 0 mm³, contact | intended |
| ATC-TP × front posts | 3.2 mm | clear |
| modelled bracket × front posts / pins | 1.0 / 3.6 mm | clear |

The PRS-T1S STEP on main is still the pre-[MCORE-115](https://plane.raybello.com/voltpak/browse/MCORE-115/) design:
the pad sits at rel (0, −20), there is a steel target, and the plate sits at C. The overlaps are on the tool side.
DCK-BAR needs no change for them.

### 2.3 MCORE-190: the order STEP matches the design text

| STEP | Post top | Inner face straight to | M2 cup holes |
|---|---|---|---|
| `02-design/cad/DCK-BAR.step` (dck_cad.py) | 42.3 | 38.7 (chamfered over the whole post) | missing |
| `04-build/jlcpcb/DCK-BAR.step` (ORD-018) | **44.5** (text 44.5) | **41.5** (text 41.5) | **present** at (±9, −60) |

The defect is real in the 02-design STEP. The order STEP (`jlc_cnc_package.py dck_mods`) is correct and was used for
every check here. The 02-design STEP is superseded by the build-log entry of 2026-12-14. It stays as the gate record,
because 02-design is a passed stage.

### 2.4 Other finding: the 3° rock puts the stylus 0.44 mm above the wafer

The rock about the ball 2–3 line (y −50) lifts ball 1 and lowers everything on the +Y side. The stylus tip, 50 mm
behind the pivot, drops 2.56 mm. With the 3 mm Z retract, the tip ends **0.44 mm** above the wafer surface (the chuck
body is 0.96 mm away). This matters for any fix that keeps the rock. It needs a Z retract of ≥ 6 mm during the release
(FST range permitting), or a rock in the other direction.

## 3. Fix options

| # | Option | Changes (unit) | Dock repeatability | Scribe stiffness | Optics | Arm reach | Cost / schedule |
|---|---|---|---|---|---|---|---|
| **1** | **Motorised objective retract.** The optics group lifts ≥ 39 mm above focus for a tool change (verified: L 43.5 + R 39 → 0 hits, 2.0 mm to the objective; R 38 → 1.0 mm). Then the existing path runs with the lift raised from 30 to 43.5 mm | PRS-OPT: the coarse-focus slide becomes a motorised slide, ≥ 45 mm above focus + the 15 mm below, hard stop and clamp at focus; back plate ~30 mm taller. ARM-ATC / ARM-INT: dock lift 30 → 44 mm. PRS-T1S: the 3 MCORE-128 fixes. SW-ORC: retract → swap → return → autofocus → WP check. **DCK-BAR: no change** | unchanged (same vertical seat, same latched descent) | unchanged | the objective moves at every swap. Axial position is restored by autofocus (FST Z). Lateral repeat of the slide (a few µm, UNVERIFIED) shifts the camera-to-wafer registration, so fiducials are re-read after every swap; the WP check is already mandatory. A guided carriage with a clamp replaces the clamped joint: stiffness/drift to re-check against R10/R11 | J4 margin ≈ 11.6° at 44 mm (12.2° at 40, ≥ 10° to 48 mm; `atc_arm_check_output.txt`), above the 10° rule but less margin | stepper lead-screw slide + driver channel, about $100–250 (ESTIMATE, no quote). PRS-OPT body and back plate are not yet milled: about 2–3 days of redesign. **ORD-018 can go as drawn** |
| 2 | **Side slide-in dock.** The tool comes down beside the axis (x + 30), slides −X 30 mm at 3 mm lift (the front arm passes under the objective with 3.5 mm to spare), then drops 3 mm onto the vees | **DCK-BAR changes:** pad back edge −25 → −41 (the opening and the back posts go), the slide-side post goes, the remaining posts are cut to ≤ 41.5 (no chamfer). PRS-T1S: column moves behind the pad (y −40…−28), flexure lowered (blades z 6/16) so the clamp foot passes under the pad. ICD-02: side-slide rule for every tool. ARM-ATC/INT: path with an X slide, re-check reach at x + 30 | same vees; capture (R06 ±1.5 mm / 2°) shrinks to the 2 mm post overlap, so it needs re-analysis | blade clamp moves, about the same stiffness if the blade length stays 28 mm | the optics stay clamped (best for metrology) | new path, J4 not yet checked | parts about $0. **DCK-BAR redesign: ORD-018 held 3–5 days.** T1S frame redesign; ICD change for T2P/T3D/T4N |
| 3 | **Retractable working arm on each tool.** The flexure and stylus slide −Y ≥ 26 mm before the lift | PRS-T1S (and T2P/T3D/T4N): one slide and actuator per tool; DCK-BAR unchanged | unchanged | a joint in series with the force flexure: stiffness and the R14 WP calibration at risk | unchanged | unchanged | 4 mechanisms; not recommended |

**Recommendation: option 1.**

* One actuator in one unit fixes the conflict for all four docking tools.
* The dock coupling, ICD-02 and the scribe flexure all stay as they are.
* The dock-side change is zero, so **DCK-BAR can be ordered as drawn on ORD-018** (due 2026-12-18).

The price is a moving objective. Before PRS-OPT freezes the slide, it must show that the clamped focus position holds
R10/R11, and the fiducials are re-read after every swap. If the owner prefers an objective that never moves, option 2
is the alternative. Option 2 changes DCK-BAR, so ORD-018 would have to wait.

Whichever option is chosen, the three PRS-T1S fixes in 2.2 are needed, and so is a ≥ 6 mm Z retract (or a reversed
rock) during the release (2.4).
