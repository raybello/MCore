# PRS-CHK · 4-inch vacuum chuck + wafer nest — Requirements

Seeded from plan.md 6.1.4 on scaffold. This file is now the controlled copy for this unit.
Refined 2026-12-13 by agent:claude-prs-chk (MCORE-25) against plan.md **v1.1**. R01–R06 keep the plan.md v1.1
targets word for word (R06 updated from the v1.0 scaffold text to the v1.1 wording, plan.md change log item 7),
except R03 and R05, which carry the wording the owner approved on 2026-12-13 (PR #15, Q3 and Q4; plan.md and
ADR-0016 follow in the PGM-REQ PR).
Clarifications are in the notes below the table; they do not change the targets. R07–R13 are added and derive
from ICD-03, ICD-07, ICD-08 and PRS-FST-R04/R05 (IDs are never renumbered).

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-CHK-R01 | Seat | Ø 80 mm vacuum seat (DR-04), concentric grooves, flatness ≤ 5 µm, lapped | T |
| PRS-CHK-R02 | Mass | ≤ 90 g including fitting (pocketed 6061) | I |
| PRS-CHK-R03 | Locating | wafer edge located by fixed PEEK locators outside the paddle footprint (ICD-03); placement capture ±1.5 mm; flat orientation from the prealigner chain (ICD-03, ±0.5° at PRS) | T |
| PRS-CHK-R04 | Hold-down | ≥ 60 kPa vacuum; vacuum-present sensor; wafer does not slip under 200 mN lateral tool load | T |
| PRS-CHK-R05 | Fiducials | 2 reference fiducials engraved/scribed on the chuck seat face within the coarse-stage reach, for stage-to-camera calibration | I |
| PRS-CHK-R06 | Swap | kinematic seat per ICD-08: 3 balls on the fine stage, 3 dowel-pin-pair vees + magnetic preload on the chuck; re-seat repeat ≤ 5 µm; 6-inch chuck variant possible (v2) | T |
| PRS-CHK-R07 | Stack height | fine-stage seat plane (FST-TOP top face) to wafer top surface 12.6 ± 0.1 mm for a 525 µm wafer, i.e. wafer surface H_w = 240.0 mm above the granite at fine-stage neutral (ICD-08 8.2 allocation `TBD-PRS-CHK`) | I |
| PRS-CHK-R08 | Wafer hand-off | per ICD-03: the fork places and picks without lift pins at approach height A = 15 mm; no part of the chuck or its locators inside the paddle footprint (tines and root) over the descent from Z_s + A to Z_s − 6 mm, with the paddle off by up to ±1.5 mm (DR-03); insertion direction and flat orientation at PRS stated in design and fed back to ICD-03 | A, D |
| PRS-CHK-R09 | Stiffness | chuck compliance between the kinematic seat and any point of the patterning and placement fields ≤ 0.125 µm vertical and ≤ 0.05 µm lateral per 100 mN tool load (≤ 25 % of the PRS-FST-R05 allocation) | A |
| PRS-CHK-R10 | Vacuum timing | with the ICD-07 −70 kPa supply: hold-down ≥ 60 kPa reached ≤ 2 s after the valve opens; vacuum-present / wafer-absent discrimination ≥ 30 kPa at the station sensor; wafer released ≤ 0.5 s after the valve vents | A, T |
| PRS-CHK-R11 | Field support | the sealed, supported area under the wafer covers the full patterning field (50 × 50 mm centred) and placement field (28 × 50 mm, centre 11 mm toward the nozzle side) at every coarse-stage position (SYS-003) | A, I |
| PRS-CHK-R12 | Thermal | the chuck's thermal centre (fixed point) lies on the fine-stage axis; the chuck adds no lateral wafer drift at the field centre for a uniform temperature change | A |
| PRS-CHK-R13 | Keep-out above the wafer | nothing of the chuck above the wafer top surface inside r 50 mm; locators outside r 50 mm rise ≤ 3.5 mm above the wafer top (tool envelope input to ICD-02 / PRS-DCK) | I |

### Notes and clarifications (do not change the targets above)

* **R01** — "Ø 80 mm" is the maximum seat diameter (DR-04: every wafer seat ≤ Ø 80). Flatness ≤ 5 µm applies to the
  lapped seat face over the full Ø 80. Verification: microscope autofocus height map (PRS-OPT-R05, repeat ≤ 1 µm)
  over the stage-reachable area, which covers both fields (owner decision 2026-12-13, Q7: no optical flat). The
  seal land outside that area is checked indirectly by the R10 hold-down test.
* **R02** — 90 g covers the chuck body and everything that moves with it: vees, preload disc, locators, screws and
  the vacuum fitting. The wafer (9.6 g, ICD-03) and the tube are not included; with them the payload must stay
  ≤ 150 g (PRS-FST-R04).
* **R03** — "Placement capture ±1.5 mm" = a wafer released up to 1.5 mm off its nominal centre, in any direction,
  ends up fully on the seat and inside the locators. The flat is not located mechanically: a fixed fence cannot
  push the wafer onto it and retractable pins need an actuator on the fine stage (PRS-FST-R14). The plan.md v1.1
  text ("wafer edge and flat located by 3 retractable PEEK pins or a flat-finder fence") was changed by owner
  decision 2026-12-13 (Q3).
* **R04** — 60 kPa = below ambient (gauge), at the chuck. "Vacuum-present sensor" is the station sensor S3 of
  ICD-07 (ELC-IOB); PRS-FST-R14 allows no electronics on the moving end effector. The chuck must give the
  sensor a clear wafer-present / wafer-absent signal (R10). Slip test: 200 mN applied in the wafer plane at the
  field edge, wafer displacement < 1 µm (camera).
* **R05** — "Rim" read as: at the edge of the stage-reachable area of the chuck. The camera can only see points
  within the coarse travel (±25 mm) plus the fine-stage range (±3 mm) of the optical axis, so a fiducial at the
  Ø 80 rim (r 37–40 mm) is out of reach except on the diagonals at full fine-stage deflection (design §R05).
  The plan.md v1.1 text ("on the chuck rim") was changed by owner decision 2026-12-13 (Q4).
* **R06** — Re-seat repeat = 3σ of the chuck fiducial position (X, Y) over ≥ 30 lift-and-replace cycles
  (plan.md section 4 definition of 3σ). The seat geometry on the fine-stage side is fixed by ICD-08 8.5 and
  PRS-FST R10 (3 × Ø 6 balls, Ø 40 mm pitch circle at 90°/210°/330°, Ø 10 × 3 N52 magnet at the centre).
* **R07** — 12.6 mm is the ICD-08 allocation (calc D6). The tolerance ±0.1 mm is this unit's share of the ±6 mm
  H_w band (the rest is UNVERIFIED stage heights, PRS-CXY); a thicker or thinner wafer (500–550 µm, SYS-002)
  moves H_w by ±25 µm, absorbed by fine-stage Z.
* **R08** — Paddle footprint from ICD-03 §3.2: tines at |x| 43–53 mm in the paddle frame, root pad at (0, −48.5).
  The root bar is `TBD-ARM-WEE`; this unit assumes it lies at y ≤ −44 mm in the paddle frame and states that
  as an input to ARM-WEE (open question Q2). Z_s = seat top surface.
* **R09** — Allocation: PRS-FST-R05 allows 0.2 µm lateral and 0.5 µm vertical at 100 mN, measured at the wafer
  with the chuck on, so the chuck's share comes out of that budget. The chuck takes ≤ 25 % of each. Includes the
  kinematic-seat contacts. (A first draft of this row asked for 10 %; the design calc showed the Hertz contacts of
  the fixed PRS-FST ball seat alone use 0.033 µm lateral, so 25 % is the smallest share the ICD-08 seat can meet.
  Changed before design review; this is a derived row, not a plan.md target. Effect on PRS-FST: open question Q6.)
* **R10** — 30 kPa discrimination means the sensor reading with a wafer on the chuck and with an open chuck
  differ by ≥ 30 kPa, so one threshold separates them. Release ≤ 0.5 s is what lets the paddle pick without
  dragging the wafer (ICD-03 §3.4 pick sequence).
* **R11** — Field corners: patterning field r 35.4 mm; placement field corners (11 ± 14, ±25) → r ≤ 35.4 mm
  (PR #1 `pgm_rsk_calcs.py`). The seat is fixed to the stage, so "every coarse position" is the same chuck area.
* **R12** — Fixed point = intersection of the three radial vee axes (Maxwell coupling). A uniform ΔT then
  expands the chuck radially about the axis; field-point motion relative to the wafer is SW-VIS's (fiducial
  re-registration), not this unit's.
* **R13** — Needed by the tool designers: the probe card (PRS-T2P, 10–15° tilt), scribe and dispense bodies
  approach the field from the side and must clear the locators.

## Dependencies

| Unit / item | What PRS-CHK needs from it | What it needs from PRS-CHK |
|---|---|---|
| PRS-FST (MCORE-24) | seat: 3 × Ø 6 balls on Ø 40 PCD at 90/210/330°, ball centre 0.5 mm above the seat plane, Ø 10 × 3 N52 magnet flush at the centre, FST-TOP Ø 60; vacuum spiral to the chuck fitting (R09) | chuck mass and CG (R02), vee and preload-disc geometry, fitting location |
| PRS-CXY (MCORE-23) | hand-off (load) position of the coarse stage | chuck + wafer mass (moving load, PRS-CXY-R03) |
| PRS-MFR (MCORE-22) | bridge clear height ≥ H_w + 30 | H_w (R07) |
| PRS-OPT (MCORE-26) | objective front at H_w + 34; autofocus repeat for the flatness map | wafer plane height (R07), keep-out (R13) |
| PRS-DCK / tools (MCORE-27…31) | tool envelopes respect R13 | locator heights (R13) |
| ARM-WEE (MCORE-34) | paddle footprint, root bar position (R08), pad height | seat Ø, locator positions, approach height A |
| ARM-INT (MCORE-32) | taught PRS approach/hand-off poses | insertion direction, A, flat orientation (R08) |
| ELC-IOB (MCORE-50) | valve V1 (with vent) and sensor S3, restrictor (R10) | flow/pressure data for the sensor threshold |
| SW-VIS (MCORE-55) | stage-to-camera calibration on the chuck fiducials | fiducial positions and shape (R05) |
| WIO-PAL (MCORE-37) | flat orientation at pick (ICD-03 §3.3) | flat direction wanted at PRS |
| PGM-BOM (MCORE-62) | quotes for COTS parts | `02-design/bom.csv` |

## Interfaces

| Interface | Reference | Content for PRS-CHK |
|---|---|---|
| PRS stack | ICD-08 8.2, 8.5 | seat plane z = 227.4 mm, H_w ≈ 240 mm, kinematic seat, magnet preload, vacuum spiral |
| Wafer hand-off | ICD-03 §3.1–3.4 | Ø 80 seat, paddle footprint, approach height A = 15, flat orientation at PRS `TBD-PRS-CHK` |
| Utilities | ICD-07 §7.1, §7.5 | −70 kPa vacuum, 4 mm OD branch, valve V1, sensor S3 |
| DFT / wafer fiducials | ICD-05 | bare-wafer scan uses the chuck fiducials (R05) |
| Tool envelope | ICD-02 | keep-out above the wafer (R13) |

## Open questions

| # | Question | Resolution / status |
|---|---|---|
| Q1 | ICD-03 §3.3 asks every seat to stand ≥ 8 mm proud of any structure in the annulus r 40–56 mm. Edge locators must touch the wafer edge (r 50), so they sit in that annulus. Can the rule be read as "outside the paddle footprint" (tines and root) instead of the whole annulus? | **Owner 2026-12-13: yes.** ICD-03 §3.3 rule becomes "outside the paddle footprint" (PGM-REQ PR). |
| Q2 | Root bar of the paddle is `TBD-ARM-WEE`. | **Owner 2026-12-13: root bar at y ≤ −44 mm in Fp**, binding on ARM-WEE (ICD-03 §3.2, PGM-REQ PR). |
| Q3 | R03 asks for the flat to be located. The flat-to-centre distance varies 46.8–47.7 mm with the SEMI flat-length range, and a fixed fence cannot push the wafer onto it. | **Owner 2026-12-13: accepted.** Edge-only location; flat angle from the WIO-PAL chain. R03 reworded (here, plan.md, ADR-0016). |
| Q4 | R05 "on the chuck rim": the Ø 80 rim is outside the camera's reach. | **Owner 2026-12-13: accepted.** Fiducials on the seat face at r 33 mm. R05 reworded (here and plan.md). |
| Q5 | Insertion direction and flat orientation at PRS (ICD-03 `TBD-PRS-CHK`). | **Owner 2026-12-13: flat faces deck +Y.** Paddle enters from the front between the bridge columns; tool dock empty during a wafer hand-off (ICD-03 PRS row, PGM-REQ PR). |
| Q6 | The chuck's seat compliance (0.033 µm lateral at 100 mN) adds to the PRS-FST MVP estimate of 0.224 µm against the 0.2 µm of PRS-FST-R05 (PR #10). | **Owner 2026-12-13: raise the preload to 8 N.** Chuck lateral 0.027 µm at 100 mN (calcs §F); ICD-08 8.5 updated (PGM-REQ PR). |
| Q7 | Optical flat or autofocus map for R01 flatness. | **Owner 2026-12-13: microscope autofocus map**, no optical flat. |
| Q8 | Wafer-present sensing and release need a restrictor on the pump side of V1 and V1 as a 3/2 exhausting valve. | **Owner 2026-12-13: yes, add to ICD-07** (PGM-REQ PR). |
