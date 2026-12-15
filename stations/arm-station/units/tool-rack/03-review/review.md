# ARM-RCK · Design review

| Field | Value |
|---|---|
| Unit | ARM-RCK, Plane: [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) (ARM-RCK) |
| Design reviewed | `02-design/` at 0d5515e (agent design gate); round 1 changes at de3f538, round 2 fix at 42c2329 |
| Reviewers | Project Manager under owner delegation: round 1 (Q1–Q6) and round 2 (exact check of the parked fork at slot 5) on 2026-12-15; owner (Q7 cost) on 2026-12-15. `GATE.md` signed `raybello` (as PR #66) |
| Agent pre-review | agent:claude-arm-rck, 2026-12-14 (findings P1–P10 below). It is not an approval |
| Date | 2026-12-14 (pre-review), 2026-12-15 (review, gate) |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution proposed | Commit |
|---|---|---|---|---|
| P1 | The ICD-01 §1.3 slot list does not hold docking tools with the ICD-04 §4.7 60 mm bracket: envelopes overlap by up to 6.8 mm (arm check B) | H | New 5-slot layout (design Q2), arm-checked | 0d5515e |
| P2 | At plate z 200 every reachable docking slot sits inside the arm's swept paths to WIO, CUR and the feeders (median −10 mm, best +7 mm against 20) | H | Docking plates at z 120, within ARM-INT's 120 mm rack allocation (Q1): other paths ≥ 30.1 mm | 0d5515e |
| P3 | A plate-only seat cannot hold a docking tool: the master envelopes the plate, and the tool's CG is 45–65 mm off the plate axis | H | Rack collar standard in Fm (class D vees 15/165/270°, 2.0 mm deep) + magnet hold-down (Q3) | 0d5515e |
| P4 | The ARM-WEE fork bay at (275, 225) is inside the CUR (−9.4 mm) and WIO paths and takes the room of two docking cradles | H | Fork moved to (440, 580), yaw −120; it only has to clear the docking-tool paths (≥ 127 mm) (Q2b); closes MCORE-187 | 0d5515e |
| P5 | With 10 mm between parked envelopes only 3 docking tools fit with the PR #66 WIO bodies | M | 5 mm between parked envelopes and for the carried tool on the vertical pick path; arm links keep 10, stations 20 (Q2c); measured in 05 | 0d5515e |
| P6 | Fork capture 1.20 mm with ARM-WEE's 1.2 mm vees (DR-03 asks 1.5) | M | ARM-WEE cuts 2.0 mm vees + 1.5 mm tab chamfers (Q4, MCORE-203) | 0d5515e |
| P7 | Magnet pull is a model (5.3 N); tipping factor × 1.71 if 30 % low | M | Force-gauge check and shims in 04 (OI-2); Ø10 × 5 fallback | 0d5515e |
| P8 | Thin margins: slot 3 joint margin 11.4°, keep-out cleared by 2.2 mm, PEEK contact × 1.37 | L | Accepted with tests in 05; listed in design.md §8 | 0d5515e |
| P9 | Small base plates have L1–L2 56–135 mm apart (ICD-01 §1.4 asks ≥ 150) | L | Accept (≤ 0.03 mm at the vees, Q6) | 0d5515e |
| P10 | BOM $274 against the $90 allocation | M | Owner question Q7, levers in design.md §9 | 0d5515e |

## Decisions (Project Manager under owner delegation, PR #68 review round 1, 2026-12-15)

| # | Decision | Applied in |
|---|---|---|
| Q1 | **Approved:** docking-tool plates at deck z 120, the fork at z 200 | design.md §1, §5; PGM-REQ [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) (R04, ICD-01 §1.3/§1.5) |
| Q2 / Q2b | **Approved:** the 5 slots as tabled; fork at (440, 580), yaw −120; [MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/) closed | `placements.yaml` (ARM-RCK, ARM-WEE, parked PRS tools) |
| Q2c | **Approved:** ≥ 5 mm between parked envelopes. The carried tool keeps 7.4 mm, ≥ 5.9 mm after the DR-03 ±1.5 mm error; arm links 10 mm, stations 20 mm. Measured in 05 | R11, R12; design.md §12 |
| Q3 | **Approved:** rack-collar standard in the tool-plate frame | ICD-04 §4.6 via [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/) |
| Q4 | **Approved:** ARM-WEE vees 2.0 mm deep + 1.5 mm tab chamfers | [MCORE-203](https://plane.raybello.com/voltpak/browse/MCORE-203/) |
| Q5 | **Approved:** 5 digital inputs + 5 V on ELC-IOB. **The small sensor PCBAs stay**; the bare-sensor / ADC lever is not taken (the IOB is not designed yet; 5 ADC channels is a poor trade for $25) | [MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/); `bom.csv` RCK-J01 |
| Q6 | **Approved:** new R03 wording | requirements R03 copy via PGM-REQ |
| Q7 | **Owner decision 2026-12-15: BOM $228 vs $90 (+$138) accepted for rev 1** after the two levers below; the ORD-017 remnant lever and the others go to the MV cost-down study | owner item [MCORE-214](https://plane.raybello.com/voltpak/browse/MCORE-214/); `cost-allocations.md` overruns table |

**Changes made before the gate (round 1):**

* Cost lever 1: the rack collars RCK-M05 and their steel targets go to the tool units' budgets (~$5.30 per docking tool;
  [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)). ARM-RCK still mills them.
* Cost lever 2: 3-2-1 fixing on every base plate (1 locating pin, 2 M6 clamp bolts, 3 shim-ring pads). A refitted
  plate needs its slot re-taught (design.md §4, assembly step 3, R15 test in §12).
* BOM $274 → **$228**; `allocations.py` re-run: projected cell **$19,654**; `cost-allocations.md`, `cost-rollup.md`
  updated.
* The ORD-017 deck-sheet remnant lever (about −$40) stays an owner action: noted on [MCORE-214](https://plane.raybello.com/voltpak/browse/MCORE-214/).
* OI-5 added: 0.5 g bump test on the parked fork (smallest vee load +0.06 N).

**Thin margins accepted, all measured in 05:** magnet × 1.71 at −30 % pull (OI-2 force gauge and shims, Ø10 × 5
fallback); PEEK contact × 1.37; slot 3 joint margin 11.4°; arm-base keep-out 2.2 mm; fork vee load in a 0.5 g bump
(OI-5).

## PM check round 2 (2026-12-15): parked fork at slot 5 overlapped the neck

**Finding (PM):** RCK-M02 yoke s5 overlapped WEE-M01 neck by 1.1 mm³ and the RCK-C01 PEEK balls by 8.3 mm³.

**Causes:**

1. Balls (8.3 mm³): the ARM-WEE export still had the 1.2 mm vees, while the cradle seats the balls for the MCORE-203
   2.0 mm vees (0.8 mm lower). Applied MCORE-203 in the ARM-WEE CAD: `wee_params.py` VEE_DEPTH 2.0 and TAB_CHAMFER 1.5,
   `wee_cad.py` chamfers; export, part STEPs and GLB regenerated (neck 81.48 → 80.92 g, fork 158.8 g).
2. Yoke, seated (1.1 mm³): the fork strut root corner (−22, −22) reaches r 31.1; the yoke bore was r 31.
3. Yoke, on the lift (found by the new exact lift check, up to 346 mm³ at dz 25). The pick is a straight 60 mm lift,
   and the fork blade root behind the neck (r 33.2 to 41.7 at 140° to 222°, z −29 to −43) sits under the yoke ring, so
   the fork could not leave the rack at all. The point clouds did not catch this: they check a tool against the other
   slots and stations, not against its own cradle.
4. Sensor PCB, fork lift (0.26 mm³ at dz 30): the J01 pocket at the 230° tab was inside the fork's lift shadow.
5. Found on the way, slot 1: (a) the sensor pocket cut 54 % of the 1 mm wall around the ball hole on the sensor tab
   (D 270°, and the old F 230°); (b) the D yoke lobes at 15° and 165° reached Fm y 22.5, inside the ICD-02 body
   envelope (y ≥ 20), by up to 7.8 mm³. `place()` had hidden (b) by starting its envelope 2 mm short.

**Fix:**

* RCK-M02 bore contoured outside the fork's plan-view shadow below the yoke top, dilated by **1.5 mm**
  (`02-design/calcs/rck_fork_shadow.py` → `rck_fork_shadow.json`, from the ARM-WEE export STEP); base bore r 33. A
  2.0 mm gap would leave 1.0 mm of wall at the 230° ball hole; with 1.5 mm it is ≥ 1.6 mm. Still a flat laser profile.
* Class F: the 230° tab keeps only its +1 lead-in post (the −1 post was in the shadow); the sensor moves to the 40° tab.
* Sensor PCBA 7.6 × 10.0 mm, long side radial, pocket centre r 39.8 at tangential +6.5 mm, so it clears the ball hole by
  1.05 mm and the D magnet pocket by 1.45 mm. The ITR8307 sits 2.5 mm off the PCB centre, still on the 2 to 6 mm tab land.
  Class D: the 270° tab keeps only its −1 post.
* RCK-M01 trimmed to Fm y ≤ 18.5 (1.5 mm from the ICD-02 envelope); `place()` uses the true envelope edge.
* Capture (`rck_calcs_output.txt` G) is unchanged: 2.00 mm / 2.86° for both classes, with and without posts.

**Verification:** `02-design/cad/rck_lift_check.py` → `rck_lift_check_output.txt`. Exact BRep, tool at dz 0 to 60 mm
in 25 frames: **0 frames with overlap** for slot 1 and slot 5.

| Slot 5, fork seated (dz 0) | min distance |
|---|---|
| PEEK balls to vee flanks | **0.000 mm, touching** (2 contact lines per vee, ±2° on the flanks; 0 mm³) |
| yoke RCK-M02 to neck: collar underside over the yoke top | **1.273 mm** vertical (ball stand-off) |
| yoke RCK-M02 to fork, plan view | ≥ 1.5 mm (bore contour) |
| lead-in posts to tab sides | 0.500 mm (POST_GAP, by design) |
| sensor PCB to tab underside | 1.500 mm (SENSOR_GAP) |
| column tube | 11.35 mm |

| Slot 5, lift dz > 0 (60 mm) | min distance |
|---|---|
| yoke | 1.600 mm (dz 30) |
| balls | 0.353 mm (dz 0.5), opening |
| posts | 0.500 mm (dz 0.5) |
| sensor PCB | 2.000 mm (dz 0.5) |
| column | 11.43 mm |

Slot 1 (D) after the fix: yoke 1.273 mm seated and ≥ 1.500 mm on the lift, balls touching, magnet 0.5 mm seated
(POLE_GAP), sensor PCB 1.5 mm.

Visuals: `02-design/img/place_slot5.gif` (fork lifted 60 → 0 mm, `--collide`: no red frame),
`place_slot1.gif`, `M02_yoke_F_diff.png` (before/after), `part_M01_yoke_D.png`, `part_M02_yoke_F.png`.
Arm pick check re-run with the new cradle model: `02-design/calcs/rck_arm_check_output.txt`.

## Findings (reviewer)

| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| PM-R1 | Round 1: Q1–Q6 | — | Approved as tabled (Q5 keeps the sensor PCBAs); follow-ups in PGM-REQ [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/), ICD-04 [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/), ARM-WEE [MCORE-203](https://plane.raybello.com/voltpak/browse/MCORE-203/), ELC-IOB [MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/) | de3f538 |
| PM-R2 | Round 1: Q7 cost $228 vs $90 | owner | **Owner: accepted for rev 1** after the two levers (collars to the tool budgets, 3-2-1 fixing); the remaining levers go to the MV study ([MCORE-214](https://plane.raybello.com/voltpak/browse/MCORE-214/)) | de3f538 |
| PM-R3 | Round 1: thin margins (magnet × 1.71 at −30 %, PEEK contact × 1.37, slot 3 joint margin 11.4°, keep-out 2.2 mm, fork bump OI-5) | thin margin | Accepted for design; measured in 05 | de3f538 |
| PM-R4 | Round 2: the parked fork at slot 5 overlapped the cradle: yoke 1.1 mm³, PEEK balls 8.3 mm³ | major | **Fixed at 42c2329, re-checked by the reviewer and accepted.** MCORE-203 applied in the ARM-WEE CAD (2.0 mm vees); RCK-M02 bore contoured outside the fork shadow + 1.5 mm; the balls touch the vee flanks with 0 mm³ and the dowels keep 0.5 mm | 42c2329 |
| PM-R5 | Round 2, found during the fix: the fork could not lift out of the rack (blade root under the yoke ring, up to 346 mm³ on the 60 mm lift); the sensor pocket cut the ball-hole wall; the D yoke reached 2.5 mm into the ICD-02 body envelope | major | **Fixed at 42c2329.** Exact seat-and-lift check `02-design/cad/rck_lift_check.py`: slots 1 and 5, dz 0–60 mm, 0 frames with overlap; arm check re-run, every slot passes | 42c2329 |
| PM-R6 | ARM-WEE renders out of date after MCORE-203 | minor | Regenerated before the gate, with a before/after of the neck (`wafer-end-effector/02-design/img/M01_neck_vee_diff.png`) | gate commit |

**Result:** the design review passed on 2026-12-15. The Project Manager signed under owner delegation (`GATE.md`
approved_by raybello; evidence: [PR #68](https://github.com/raybello/MCore/pull/68), this review.md,
[MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)). The unit advances to build.
