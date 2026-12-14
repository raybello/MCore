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
