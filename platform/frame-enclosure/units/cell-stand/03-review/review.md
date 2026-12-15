# FRM-STD · Design review

Plane: [MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/) (FRM-STD). PR [#76](https://github.com/raybello/MCore/pull/76).

| Field | Value |
|---|---|
| Design commit | round 0: 454c475; round 1: e3dbf0f; round 2: dca579d; round 3: this branch head (see the PR) |
| Reviewers | Project Manager under owner delegation (rounds 1-4, 2026-12-15); signed at 3689471 |
| Date | 2026-12-15 |

## Project Manager decisions, round 1 (2026-12-15)

| Q | Decision |
|---|---|
| Q1 | **Accepted:** a unit (FRM-STD) under `platform/frame-enclosure`. |
| Q2 | **Accepted:** build-up tipping factor 1.40 with the guide rule (feet down, no pushing on the enclosure top until the stations are in); the rule is a boxed warning in the guide where the frame and enclosure go on (step 12). |
| Q3 | **Not accepted as it stands:** a tap test after the build is not a mitigation for a thin margin; reach ≥ 22.5 Hz (factor 1.25 on 18 Hz) on a stiffness that can be sourced (finding 2). |
| Q4 | **Accepted:** site placements later through PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)). |
| Q5 | **Accepted:** keep the shelf. |

The PM noted the guide pictures are of the quality asked for and the calcs are well sourced.

## Findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | "No play" under the owner's design load: S2 LC2 with the person + 50 kg at the back-right corner gave −6.5 kg on the front-left pad (uplift, the stand rocks on 3 pads). Every pad must keep ≥ 20 kg in every LC2 corner case. | H | Parked support moved to 4 steel levelling feet at the sill ends, 1252 x 811 mm apart (was 1183 x 721), and 60 kg of ballast (2 concrete-mix bags in a tote, front-left of the shelf). Smallest reaction **25.5 kg** (calc S2). The analysis shows why the ballast is needed: without it 3.7 kg, and even feet under the exact top corners give only 13.1 kg, because the cell's centre of mass sits right and back of centre. R08 updated. S2, S8, S9 re-run; drawings M, N and the renders updated. | round 1 |
| 2 | R06 19.0 Hz vs 18 Hz rested on an assumed NBR pad that dominated the sway stiffness. | H | The rubber leaves the load path: Ganter GN 343.2-60-M16-80-OS steel feet (no cap, 7 kN, Ganter table) carry the parked stand; the casters only roll (their pads stay up). Springs with published moduli: M16 stud bending (ISO 724), stud bearing in plywood (EN 1995-1-1 K_ser), glued plywood walls (APA Gv·tv). Lowest mode **23.4 Hz** (factor 1.30 on 18 Hz; target 22.5 met); sensitivity with half the anchorage stiffness 21.3 Hz. Floor assumption: concrete slab. The tap test stays as the check. R06 wording updated. | round 1 |
| 3 | Confirm the front doors (outward to 105°) clear the top edge and anything on the stand at full swing, with the measured clearance in the guide. | M | Doors rotate about vertical hinges, so their height never changes: lowest door point bench z 201.2 (FRM-ENC export STEP), stand top z 0 → **201 mm** at every angle (calc S9b); stated in guide step 12 with the wet-door limit (341 mm over the wing). | round 1 |
| 4 | Cost note: add what drives the cost. | L | Shopping list and guide: plywood 26 %, hardware 21 %, steel feet 17 %, finish 14 %, casters 8 %. Total now **954.83 CAD + HST = 1078.96 CAD**. | round 1 |

## Owner decisions, round 2 (2026-12-15)

| # | Decision |
|---|---|
| O1 | The stand fits the owner's floor space **1400 (X) x 840 (Y) mm**; it replaces the 1372 x 940 top (FRM-STD-R01, plan.md row 52). Everything of the stand stays inside it in plan, caster swivel circles included. |
| O2 | The 840 mm is a hard wall at the back: the cell's back face is flush with the stand back; the cell front overhangs the stand front by **5.5 mm** on the operator side (accepted). |
| O3 | Q6 closed: the steel levelling feet are **not** added to the kit-1 feet order MCORE-194; they are bought through MCORE-237 after the PM signs 03-review. |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 5 | Redesign for 1400 x 840 (O1, O2). | H | Frame flush front and back (front beam G at y 0, back panel D at y 840); cell at (294, -6): left 294.5 / right 110 mm; feet 1280 x 746.5 mm apart; casters 152.5 mm in from the sill ends (swivel circles inside). Re-run: smallest foot reaction 30.1 kg (60 kg ballast, minimum 36 kg at its spot, now held by screwed cleats P, Q), lowest mode 23.6 Hz, tipping 2.90 / 24.2° (push to the back governs), build-up 2.13, rolling 1.57, no thresholds with the cell installed. Side allowances and what does not fit (exhaust riser vs wet door, cabinet branch hose): calc S12, design Q8, Q9. Every guide picture and drawing regenerated. | round 2 |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 6 | Q9: the Ø52 cabinet branch leaves the skirt inside the cabinet-door opening (y 780, z 100 in y 564-801, z 2-121) and its hose crosses the back drawer's pull-out path. | M | **Routed (PM, 2026-12-15):** a WET-EXH / FRM-ENC issue inside the cell, not a stand issue; intake [MCORE-241](https://plane.raybello.com/voltpak/browse/MCORE-241/) with the clearance numbers and the top view. | round 2 |
| 7 | Q8: no exhaust riser position inside the 840 line keeps the wet door's full swing (≈ 70° max). | M | **Decided (owner, round 3 below).** | round 3 |

## Owner decision, round 3 (2026-12-15): Q8

| # | Decision |
|---|---|
| O4 | **Q8 decided:** the exhaust duct goes **down, then out to the right toward the window**. The wet door keeps its **full swing, no door stop**. Everything beyond the stand's right edge is a site part (the owner part). |
| P1 | **PM, after the first 4 in proposal was stopped** (all-4 in route: fan short by 6 Pa with a 2-elbow, 3 m site run and a dirty filter): 5 in galvanized from a 4 -> 5 in increaser, no reduction at the stand exit; the owner continues in 5 in to the window (rigid galvanized or semi-rigid aluminium, sealed joints, ≤ 2 elbows, ≤ 3 m, backdraft damper, window terminal); worst case ≥ 15 Pa above the WET-EXH requirement at 148 m³/h; the drain screw at the low point and the 1 % rise stay; the 5 in vs 4 in difference goes to WET-EXH as intake [MCORE-242](https://plane.raybello.com/voltpak/browse/MCORE-242/) (no change in the cell). |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 8 | Route the exhaust through the stand (O4, P1). | H | 4 in over the wing (so the wet door clears the PP-HT stub by **15 mm** at every angle) and through a Ø114 cutout in the top at (135, 495); the increaser hangs right under the top, so the top cutout stays at 4 in (P1 asked for the increaser at the spigot; under the top keeps the door clearance and a smaller top hole, at 3 Pa of extra loss, included). 5 in low elbow with the drain screw, 5 in run between the shelf and the top behind the ballast, rising 1 % to a Ø140 hole in the right panel C. Under the shelf was checked and rejected (the 5 in run needs 160 mm, the bay has 140). Clearances: drawers 12 mm, ballast 11 mm, back cleat 32 mm, side aprons J 15 / 39 mm (calc S13, solid intersection in the CAD). **Fan:** worst case 120.8 Pa of suction at the cell flange vs the WET-EXH need of 95 Pa: **25.8 Pa** above it (≥ 15); fan at full speed moves 159 m³/h with the dirty filter. **Stand:** right wall C with the hole 95.6 % of the plain wall stiffness, lowest mode **23.4 Hz** (was 23.6), shear factor 61; ballast turned and moved to the front (front lip R, back cleat P laid flat): smallest foot reaction **33.5 kg** (was 30.1), tipping **3.12** (2.90), build-up **2.01** (2.13), stand **103.5 kg** (100.4). Cost **1074.83 CAD + HST = 1214.56 CAD** (953.81 / 1077.81), the owner part 177.34 CAD separately. Guide step 13 (cutout drawing, exploded, done and route renders) and MCORE-237 updated. | round 3 |
| 9 | PM review of round 3 (0599a81): the duct carries solvent vapour, so the joints need a listed sealant; the unlisted in-store tape is dropped. | M | Every joint gets 3 #8 screws plus UL 181A-P / 181B-FX listed foil tape (3M 3340, Uline Canada S-24297, 64.00 CAD, ships to Ottawa) or UL 181 listed duct mastic (guide step 13, shopping S33, MCORE-237). The online backdraft damper (Vortex 5 in, homedepot.ca 1001690360) and the window terminal (5 in wall hood in a plywood window insert panel) are listed as the owner part. Cost **1127.87 CAD + HST = 1274.49 CAD**; owner part 176.34 CAD. The increaser under the top was accepted as built. | round 3 |

## PM sign-off (2026-12-15, head 3689471)

Checked by the reviewer: the calcs summary (feet >= 33.5 kg in every LC2 corner case, lowest mode 23.4 Hz on sourced
stiffnesses, tipping 3.12 and build-up 2.01, strength factors >= 2), the owner decisions (1400 x 840 space, back flush,
5.5 mm front overhang, exhaust down and out to the right with the wet door at full swing), the exhaust run (5 in,
worst-case fan margin 25.8 Pa against the >= 15 Pa set by the PM; UL 181 sealing), and the guide pictures (step 5,
part G, the stand with the cell, the top-view allowances, step 13). Parts are bought by the owner through MCORE-237.
Q9 (cabinet branch hose) is routed to MCORE-241; the 5 in vs 4 in note to MCORE-242.

**03-review passed** by the Project Manager under owner delegation (`approved_by: raybello`, as PRs #54, #66, #74, #75).
