# ICD-08 · Precision station stack: granite, coarse XY, fine stage, chuck, bridge, microscope and dock mounting

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. Values marked `TBD-<unit>` are set by that unit's design after its 03-review; values marked UNVERIFIED wait for a measurement or datasheet. |
| Sides | PRS-MFR (MCORE-22) granite + bridge · PRS-CXY (MCORE-23) coarse XY · PRS-FST (MCORE-24) fine stage · PRS-CHK (MCORE-25) chuck · PRS-OPT (MCORE-26) microscope · PRS-DCK (MCORE-27) dock |
| Satisfies | DR-01, DR-02, DR-04, DR-08; PRS-MFR-R01, R03, R05, R06, R08; PRS-CXY-R03, R10; PRS-FST-R01, R10; PRS-CHK-R01, R06; PRS-OPT-R05, R08; PRS-DCK-R01, R07 |
| Sources | PR #5 (PRS-OPT design.md, stack heights and back plate), PR #7 (PRS-MFR design.md, station frame, stage-base thermal datum, dock pattern), PR #8 (PRS-CXY design.md, base plate and stack heights), PR #10 (PRS-FST design.md R10/R12, seat and bottom interface); owner decision 2026-12-13 (raise the bridge) |
| Calcs | `00-program/requirements/calcs/plan_v1_1_calcs.py` sections D6, D7, D8 |

## 8.1 Station frame
* Origin: the optical axis where it meets the granite top surface. X right, Y back (away from the
  operator), Z up (PR #7). All patterns in this ICD are given in this frame, with the coarse stages at
  mid-travel and the fine stage at its neutral pose.
* The optical axis is the XY datum for every unit in the stack. Every thermal fixed point (round dowel)
  sits on the optical axis or on the X = 0 plane so expansion is symmetric about the axis (PRS-MFR-R06;
  PR #7 thermal calc: frame share 0.010 µm/°C with the dowel on the axis).

## 8.2 Stack heights (z above the granite top, nominal)
| z [mm] | Level | Owner | Source |
|---|---|---|---|
| 0 | granite top (12 × 12 × 2 in, 304.8 × 304.8 × 50.8 mm, grade A) | PRS-MFR | owner decision 2026-12-13, PRS-MFR-R01 |
| 10.0 | PRS-CXY base plate top | PRS-CXY | PR #8 |
| 70.0 | fine-stage interface plane (top of the CXY top-plate riser pads) | PRS-CXY | PR #8; stage height 22 mm is UNVERIFIED until receipt inspection |
| 227.4 | chuck seat plane (FST-TOP top face), fine stage neutral | PRS-FST | 70.0 + 157.4 (PR #10) |
| 240 ± 6 | **wafer surface H_w** | PRS-CHK | 12.6 ± 0.1 mm from seat plane to wafer top for a 525 µm wafer (PRS-CHK-R07, PR #15); H_w = 240.0 |
| H_w ± 6 | fine-stage Z work zone | PRS-FST | PR #10 (R01 work zone Z −6 … +6 mm) |
| H_w + 34.0 | objective front (WD 34.0 mm) | PRS-OPT | PR #5 |
| H_w + 83 | top of the Ø34 objective barrel; below this only the barrel is present | PRS-OPT | PR #5 (OPT-R15) |
| ≥ H_w + 30 | underside of the bridge beam; adjustable **260–310 mm** | PRS-MFR | D6; owner decision to raise the bridge |
| H_w + 55 … H_w + 175 | microscope mounting face (bottom … top) | PRS-MFR / PRS-OPT | PR #5 |
| H_w + 346 (+30 cable) | camera top | PRS-OPT | PR #5 |

The owner's "chuck seat about 220 mm above the granite" is the 227.4 mm row. The v1.0 bridge clear
height of 90–140 mm is 130 mm short of H_w + 30 (D6), so the bridge is raised; see 8.6.

## 8.3 Granite ↔ PRS-CXY base plate
| Item | Value | Source |
|---|---|---|
| Round dowel | Ø6 h6 pin in Ø6 H7 hole at **(0, 0)**, on the optical axis | PR #7 thermal datum (2.3) applied to the PR #8 base plate |
| Diamond dowel | Ø6 diamond pin at **(0, +100)** (floats in Y) | inside the PR #8 base-plate outline (y −120 … +110) |
| Clamp | 4 × M6 in epoxied inserts at (±45, −105) and (±45, +95), i.e. 90 × 200 mm | PR #8 pattern |
| Plate | PRS-CXY base plate 120 × 230 × 10 mm 6061, holes for both 50 mm and 100 mm stages | PR #8 (PRS-CXY-R10, PRS-MFR-R08) |

Chosen over PR #7's separate stage base plate (MFR-107, ½ in, M5 grid): one plate fewer in the metrology
loop (DR-01, shorter loop), 12.7 mm less stack height and 1.70 kg off PRS-MFR's mass budget (24.30 of 25 kg,
PR #7 R07). PRS-MFR-R08 is still met because the CXY base plate carries holes for both stage lengths and a
new one is one Carvera part; the granite holes never change.

The granite insert pattern (this table plus the bridge feet, `TBD-PRS-MFR`) must be frozen before the
granite order (ORD-006) if the vendor installs the inserts.

## 8.4 PRS-CXY top plate ↔ PRS-FST base (FST-BAS)
| Item | Value | Source |
|---|---|---|
| Interface plane | FST-BAS underside on the CXY top-plate riser pads, z = 70.0, pads coplanar ≤ 20 µm | PR #8 (R13), PR #10 (R10) |
| Screws | 3 × M4 on R 60 mm at 0°, 120°, 240° (angles from +X, counter-clockwise), tapped in the CXY top plate | PR #10 |
| Dowels | 2 × Ø4 H7 on R 60 mm at 60° and 300° (one round, one diamond in FST-BAS) | PR #10 |
| Cable hole | Ø16 mm on the axis, through the top plate, to the drag chain | PR #10 (R14) |
| Envelope | fine stage within Ø170 mm, nothing above the seat plane | PR #10 (R12) |
| X half-width | **≤ 78 mm** over the work zone (105 column inner face − 25 X travel − 2 clearance). PRS-FST CAD: **77.43 mm** (+X, motor mount; −X 75.0, spiral anchor) → met, 2.57 mm to the column at X ±25, 1.07 mm at the ±26.5 hard stops. Cables and the vacuum spiral are not in the CAD and leave on ±Y, never along ±X | `00-program/requirements/calcs/icd08_fst_xwidth.py` from PRS-FST `fst_cad.py` (PR #29); [MCORE-121](https://plane.raybello.com/voltpak/browse/MCORE-121/) |

This replaces PR #8's placeholder (4 × M4 on 56 × 56), which PR #8 marked "until PRS-FST-R10 is defined".
The CXY top plate grows from 84 × 100 mm to at least Ø140 mm to carry the R 60 pattern: PRS-CXY to re-run
the clearance check and the R03 load (D8: ≤ 2.45 kg at 50 % of a 4.9 kg rating).

## 8.5 PRS-FST seat ↔ PRS-CHK
| Item | Value | Source |
|---|---|---|
| Balls | 3 × Ø6.000 mm 52100 G10 balls pressed in FST-TOP, protruding 3.5 mm, on Ø40 mm pitch circle at 90°, 210°, 330° | PR #10 (R10) |
| Vees | on the chuck: 3 radial vees, each two hardened Ø3 mm dowel pins (Maxwell coupling, same standard as PRS-DCK-R01) | PR #10 (a ball in a plain 6061 vee yields: 442 MPa > 276 MPa) |
| Preload | Ø10 × 3 mm N52 magnet in FST-TOP + steel disc on the chuck; **8 N** set by shims under the disc (gap ≥ 0.1 mm; UNVERIFIED until measured) + chuck weight. If the Ø10 × 3 magnet cannot reach 8 N, PRS-FST fits a larger magnet | PR #10; owner decision 2026-12-13 (PR #15, PRS-CHK Q6: raised from 4 N for stiffness) |
| Repeat | re-seat ≤ 5 µm (PRS-CHK-R06) | plan.md |
| Chuck | Ø80 mm vacuum seat (DR-04), seat plane to wafer top 12.6 mm; chuck underside 2.18 mm above the seat plane; vacuum barb at r 36 mm, 180°, pointing down | D6; PR #15 |
| Vacuum | PU 4/2.5 mm spiral from the anchor post at R 70 mm, az 180° to the chuck fitting | PR #10 (R09) |

## 8.6 Bridge ↔ microscope (PRS-OPT back plate)
| Item | Value | Source |
|---|---|---|
| Mounting face | flat, vertical, facing −Y, ≥ 90 (X) × 120 (Z) mm; flatness and squareness to the granite per PRS-OPT-R14 (≤ 2 mrad, shim allowed) | PR #5 |
| Face position | face plane 40.0 mm behind (+Y) the optical axis; face bottom edge at H_w + 55 mm (≈ 295 mm above the granite), top at ≥ H_w + 175 mm (≈ 415 mm) | PR #5 |
| Pattern | 4 × M6 at (x ±25, z H_w + 80) and (±25, H_w + 160), centre **H_w + 120**; 2 × Ø4 H7 dowel holes at (**x 0**, H_w + 70) and (0, H_w + 167), 97 mm apart. At H_w 240: M6 z 320 / 400, dowels z 310 / 407. Not the PRS-MFR `params.py` assumption (centre H_w + 115, dowels x ±35): PRS-MFR changes `OPT_PAT_ZC` and `OPT_DOWELS` before the bridge plate is made | PR #5 (`prs_opt_params.py` M6_Z, DOWEL_Z), confirmed at the PRS-OPT review 2026-12-14 (`microscope/02-design/calcs/review_checks_results.md` R1) |
| Mass on the face | ≤ 1.5 kg (PRS-OPT R12 rev. B, accepted at the PRS-OPT review; estimate 1.25 kg), heat ≤ 2.0 W in the body + ≈ 3 W camera counted toward SYS-013 | PR #5; PRS-OPT review 2026-12-14 |
| Keep-out | below H_w + 83 only the Ø34 barrel; illuminator arm on +X at H_w + 99 … 131; tools and dock approach from −X or ±Y | PR #5 (OPT-R15) |

PR #7 put the microscope on top of a box beam symmetric about the axis. That does not fit the optics:
the box is 82.5 mm tall, but only 49 mm (H_w + 34 … H_w + 83) of objective barrel is available under the
optics body, so the body cannot sit above the box. The face mount of PR #5 is therefore adopted. PR #7's
thermal warning stands: a face 40 mm off the beam's thermal centre can cost ≈ 1 µm/°C (PR #7, section 1).
**Rule for PRS-MFR:** the bridge's Y fixed point (its round dowel line) and its thermal centre in Y lie in
the plane Y = 0 through the optical axis, for example by centring the beam or its riser on Y = 0 with the
face on a bracket, and the R06 calc includes the face offset.

## 8.7 Bridge ↔ dock (PRS-DCK)
| Item | Value | Source |
|---|---|---|
| Face | horizontal, facing down, on the bridge (or a bracket on it), in front of the axis (−Y); z = `TBD-PRS-DCK` so the docked in-view tools put their working point within 0.3 mm of the axis at H_w | PR #7, plan 6.1 |
| Pattern | 4 × M6 at (±25, −25) and (±25, −45) + 2 × Ø4 H7 dowels at (±45, −45) | PR #7 (2.2) |
| Dock datum | the optical axis; nozzle axis 22.0 ± 0.5 mm from it (PRS-T4N-R07) | plan 6.1, ICD-02 |
| Connectors | 12-pin tool connector + separate 20-pin probe connector (ICD-02) | owner decision 2026-12-13 |

## 8.8 Bridge envelope
| Item | Value | Source |
|---|---|---|
| Clear span between columns | ≥ 160 mm (PR #7 design: 210 mm) | PRS-MFR-R03 |
| Clear height under the beam | adjustable 260–310 mm above the granite | D6, owner decision |
| Columns | 44.45 (X) × 101.6 (Y) × 440 mm 6061, centred on Y = 0 at x = ±127.225, standing on the granite; pins on Y = 0 under the column ends (round left, diamond right). > 300 mm Carvera axis: made by JLCPCB CNC or SendCutSend, whichever quotes cheaper | D7; owner decision 22 (2026-12-13); PRS-MFR design rev. B |
| Beam | one 6061 bridge plate on the column back faces; its front pad is the 8.6 face (y = +40.0); clear height (plate underside) 260–310 in 12.5 mm steps, nominal 272.5 | PRS-MFR design rev. B |
| Mass | PRS-MFR unit 28.83 kg ≤ 30 (PRS-MFR-R07); loaded station 34.74 kg ≤ 35 (ICD-01 §1.3) | owner decision 23; PRS-MFR `02-design/calcs/budgets_results.md` |
| Stiffness / f1 | bridge tip δ ≤ 0.005 µm for 0.5 N; f1 196–210 Hz (≥ 200 at 260–297.5 mm, 196 at 310) | PRS-MFR `02-design/calcs/bridge_fea_results.md` |

## 8.9 Open items
| # | Item | Owner |
|---|---|---|
| 1 | Measure the bought stage height (22 mm placeholder) and update z = 70.0 | PRS-CXY |
| 2 | Chuck stack height: **closed**, 12.6 mm (PR #15) | PRS-CHK |
| 3 | Bridge feet insert pattern on the granite, Y-symmetric thermal datum, riser for the 120 mm face: **closed** by PRS-MFR design rev. B (8 inserts at (±127.225 ± 10, ±82.55), pins on Y = 0; face = bridge-plate pad) | PRS-MFR |
| 4 | Dock face height and tool lengths | PRS-DCK |
| 5 | Cell height check: camera top ≈ 907 mm above the bench (D7) vs SYS-001 1100 mm with the FFU | FRM-ENC |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-14 | 8.4 fine-stage X half-width **77.43 ≤ 78 mm** recorded from the PRS-FST CAD (`00-program/requirements/calcs/icd08_fst_xwidth.py`), PRS-MFR 04-build entry condition 1 | agent:claude-prs-opt for PGM-REQ ([MCORE-121](https://plane.raybello.com/voltpak/browse/MCORE-121/)), PM under owner delegation |
| 2026-12-14 | 8.6 PRS-OPT hole positions (centre H_w + 120, dowels on x = 0) sent to PRS-MFR; mass 1.5 kg and camera heat accepted | agent:claude-prs-opt ([MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/)), PM under owner delegation |
| 2026-12-14 | 8.8 bridge envelope filled from PRS-MFR design rev. B; open item 3 closed | agent:claude-prs-mfr ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) |
| 2026-12-13 | 8.2 H_w = 240.0 confirmed; 8.5 preload 8 N (owner decision on PR #15, PRS-CHK Q6), chuck geometry; open item 2 closed | agent:claude-prs-chk (MCORE-25) |
| 2026-12-13 | Columns by JLCPCB CNC or SendCutSend (decision 22); PRS-MFR mass limit 30 kg (decision 23) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | First draft from PRs #5, #7, #8, #10 and the owner's raise-the-bridge decision (plan.md v1.1) | agent:claude-pgm-req (MCORE-61) |
