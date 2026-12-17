# CTS-SPN deck layout study (F9 / F11)

Plane: [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/) (PGM-REQ), parent
[MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ); relates to
[MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN) and the ARM-INT F9 study
[MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT, branch `MCORE-240-f9-cts-study`, ada314f).
Decision record: [ADR-0023](../decisions/ADR-0023-cts-spn-front-strip-layout.md), **accepted** by the owner on 2026-12-16 (item 25)
with both deviations; the PM chose option (a) for F3. Numbers are on main after PR #82 (native twin) and PR #84 (park
cradle), re-run on 2026-12-16.
Calc scripts and raw outputs: [`calcs/cts_spn_study/`](calcs/cts_spn_study/). Date 2026-12-16, agent:claude-pgm-layout.

## Result

**A deck layout exists in which every CTS-SPN wafer hand-off passes the full SW-ORC rules on the strict
(real-cell) twin, with no exclusion: layout E.** Move CTS-SPN to the open front strip between WIO and FDR. Its seat
goes to (528, 140) with paddle heading −22°, and the coater turns −90° on the deck grid, so the fork approaches
exactly as today in the coater's own frame. ARM-RCK base plate C (rack slot 3 and the accessory block) moves on
the grid into the vacated CTS zone. On the CTS place and pick with fork and wafer, the arm self check is 6.7 mm
(rule 5) and the nearest other station is 25.0 mm (rule 20). The smallest structure margin is 18.4 mm (fork tines
to the door R hinge frame, 48.4 mm against 30), so the riser and the park cradle (rule 10) are at ≥ 28.4 mm. The walls
are 50.4 mm (rule 30) and the joint margin is 27.7° (rule 10). Every other hand-off and every
tool change passes or is unchanged.

The neck-to-raised-lid pair (finding F3, 7.4 mm vs 10) does not depend on the layout. **PM decision (a):** the twin
carries the real ARM-WEE fork in the flange frame (12.0 mm, CTS-SPN design D4). A 58–60 mm lid stroke is the fallback
only if the real fork still fails (§5).

**Candidates A (swap with CUR-HOT), B (open the WET-EXH corner) and C (move or rotate CTS-SPN in its zone) fail**,
and so does a fourth one, D (swap with the FDR zone). In each the arm, fork or wafer touches another station: the
WET-EXH wall, the CUR-HOT hotplate, the PRS-MFR frame or the PRS dock bar. A 990-case grid over the whole deck
shows why, and shows that the front strip is the only region where the low CTS hand-off fits (§3).

E moves two units that are in build (CTS-SPN, ARM-RCK). The hardware cost is about +$5 and no part is remade.
**Accepted by the owner on 2026-12-16 (§9)**, together with the two ICD-01 deviations. The owner's conditions on the
front-door deviation are proven in §11: two gaps were found and filed as
[MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/) (SW-ORC) and
[MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/) (WET-EXH).

| Exclusion (SW-ORC `cli.SIM_EXCLUSIONS`) | Finding | With layout E |
|---|---|---|
| `cts-handoff-link4-base` | F9: link4 to the arm base 1.0 mm on the CTS paths | **removed**: self 6.7 mm on the whole place and pick |
| `cts-handoff-riser-arm-int` | F11: link6 and the fork into the riser C01 / P01 / P04 | **removed**: riser and ARM-INT parts ≥ 28.4 mm (rule 10); the CTS staging leg is no longer needed |
| `cts-lid-arm-int-neck` | F3: fork-neck allocation 7.4 mm under the raised lid | **removed by decision (a)**: the twin carries the ARM-WEE fork (12.0 mm); fallback lid stroke 58–60 mm (10.4 mm at 58) |
| `arm-self-fold-arm-int-r06` | F9 park fold (ARM-INT-R06) | **not a CTS item**: no CTS hand-off or CTS transit in E needs it. Park was re-taught on the cradle in PR #84 ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)); the placement PR removes it |

![Layout E vs today: deck top view and iso at the governing sample of the CTS place path](img/cts_spn_E.png)

![Layout E: CTS-SPN place and pick on the strict twin (worst margin and self distance per frame)](img/cts_spn_E_handoff.gif)

*Refreshed in the placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/), `placement_renders.py`):
the E render and GIF are now the cell as placed, after PR #84 (park cradle, no P04) and with the real ARM-WEE fork as
the twin's fork body. The renders of the rejected candidates A–D below are the study's, made before PR #84 (they still
show the old park rest P04).*

**Placement PR result** (`placement_check.py`, `out/placement_E.json`): every hand-off and tool change passes on the
strict twin with no exclusion. CTS place / pick: self 6.5 / 5, fork → raised lid **11.2 / 10 (F3 closed, option a; no
lid-stroke change)**, fork → motor C01 3.6 / 3, other 22.5 / 20, structure 48.4 / 30, joint margin 27.7°; RCK:3 jm 29.5°.
Loading the real fork found three non-CTS pairs, fixed by PM-approved re-teaches in the same PR: WET-BNC heading
169°, WIO-CAS slot 1 raised pick exit, CUR-HOT root cut corrected (ICD-03 §3.3 sign error).

## 1. Method

* **Twin:** the SW-ORC strict twin on main after PR #77 and PR #79 (`mcore_orc.twin.validator.Twin` with no
  exclusion, the real-cell configuration). The arm self check is SW-ORC-R37: vendor B601-DM meshes, red on contact,
  amber under 5 mm, with a contact-only rule for links one apart. Every ARM-INT, FRM and ELC part is a hard body
  (SW-ORC-R38). The rules are 10 mm to the station served (3 mm for the tool and wafer, 10 mm under a raised lid),
  20 mm to other stations, 30 mm to the walls, 10 mm to the deck and a 10° joint margin.
* **Paths:** `poses.wafer_path` for every ICD-03 hand-off, place and pick with fork and wafer. The CTS path is the
  140 mm entry at Z_s + A under the raised lid, the release, and the 60 mm retreat turned 4°. Each path is swept at
  ≤ 4 mm TCP and ≤ 1° per joint (`sample_path`). The scene is set as `Cell.validate_plan` sets it: the station's lid
  (and the WET shutter) open, the fork on the flange, the other tools in their slots, and the PRS dock empty for the
  PRS hand-off. IK seeds are the ARM-INT draft seeds, plus seed families turned in J1 by the change of bearing when a
  seat moves. Every distinct IK solution is checked, and the best one is kept. The deck grid and the screens ran with
  the scribe docked in PRS-DCK, which is conservative, since a pipelined TV-1 can have it there.
* **Moving a unit:** a rigid deck move of all its parts, with its hand-off seat and heading moving with it. Lids
  open about their moved hinge. The CTS retreat turn is +4° counter-clockwise in the coater's own frame (away from
  its drive motor, CTS-SPN design 3). `poses.py` writes this turn as "toward deck +X", which is the same thing for
  the coater as placed today (`lib._patch_cts_turn`).
* **Coarse first:** an 8 mm sweep over the deck grid and the candidate screens. Then 4 mm on the candidates, and
  OpenCascade BRepExtrema between the STEP B-rep parts and the twin's bodies as solids on the governing pairs
  (`exact.py`).
* **Scripts:** `lib.py` (twin, moves, checks), `grid.py`, `grid_e.py`, `analyze_grid.py`, `candidates.py` with
  `layouts.json`, `lid_stroke.py`, `transits.py`, `effects.py`, `exact.py`, `deck_check.py`, `renders.py` and
  `report_tables.py`. Outputs are in `out/` and renders in `../../img/cts_spn_*`. They run with
  `calcs/cts_spn_study/run.sh <script>` (shared venv, SW-ORC package on the path).

## 2. Today (baseline)

The strict twin reproduces F9 and F11 on today's layout (`out/cand_today.json`). On the CTS place and pick:

* self −1.37 mm, red (base_link / link5);
* link6 into the riser tube C01, −0.7 mm on the twin. On exact geometry this is contact, with 368 mm³ of overlap;
* fork neck to the raised lid 7.4 mm (rule 10, F3);
* link3 to the WET-EXH wall 20.3 mm, which is 0.3 mm over the rule;
* joint margin 10.3°.

Other hand-offs, unrelated to CTS and unchanged in every candidate:

* WET-BNC failed before PR #84 (link3 9.0 mm from the park rest P04, rule 10, finding F10). It passes on main now
  that the park cradle replaced P04.
* WIO-CAS slot 5 still fails: the fork neck passes 0.2 mm from the carrier top plate (rule 3, finding F2).

## 3. Where can a CTS hand-off live? (deck grid)

`grid.py` put a CTS-class hand-off at every 50 mm seat 240–460 mm from the arm axis, with the heading 30°, 45° and
60° either side of radial. That is 990 cases, of which 568 have IK. Every other unit stayed in place. Every violating
pair was kept, so `analyze_grid.py` can answer "what would have to move". Physics drives the result: the seat is low
(Z_s 125 mm above the deck, below the arm's shoulder on its 200 mm riser), and the 140 mm horizontal entry plus the
170 mm fork reach bring the flange back toward the base. Two things follow:

* With the heading radial, the wrist folds into the arm's own base (F9).
* With the heading turned about 45°, the self check clears 6.5–7.7 mm, but the elbow swings out to one side and the
  forearm drops to about 310–350 mm bench height over a wide arc (`swept.py`, figure below). The arc must be free of
  stations by 20 mm.

![Swept arm and fork, CTS heading 35 / 42 / 48 at today's seat (colour = z)](img/cts_spn_swept_B.png)

| Hypothesis (units moved away; arm self, structure, walls and joint margin must still pass) | Passing cases |
|---|---|
| A: CUR-HOT out of its zone, CTS seats in the CUR zone | 0 of 61 (WET-EXH and WET-BNC always in the way) |
| B: WET-EXH sub-enclosure ignored, CTS seats in the CTS zone | 0 of 78 (WET-BNC and CUR-HOT remain) |
| B': WET-EXH and WET-BNC both ignored | 0 of 78 (CUR-HOT hotplate or PRS-MFR remain) |
| C: slot-5 fork cradle moved, CTS seats in the CTS zone | 0 of 78 (PRS-MFR frame) |
| C': cradle moved and the whole PRS ignored | 2 of 78 (not buildable: the PRS cannot move) |
| D: FDR units and the slot-5 cradle moved, CTS seats in the FDR zone | 0 of 49 (PRS dock bar) |
| E: front strip x 330–620, y ≤ 250, the slot-3 tool moved | 0 of 55 (the slot-3 cradle and the accessory block on the same base plate C) |
| **E, refined (`grid_e.py`, 20 mm / 5°): ARM-RCK plate C moved** | **28 of 396 cases with IK pass: seats x 520–580, y 120–200, heading −30…−5°, self 6.5–8.0 mm, joint margin 12.6–30.4°** |

## 4. Candidates (strict twin, 4 mm / 1° sweep)

Full per-hand-off tables (min clearance per rule class and the pair that limits it) are in `out/tables.md`, generated
by `report_tables.py` from `out/cand_*.json`. Summary of the CTS place path (pick is the same within 0.1 mm):

| Layout | CTS hand-off | Governing pair, distance / rule (mm) | Self (5) | Joint margin (10°) | Other hand-offs it changes |
|---|---|---|---|---|---|
| today | FAIL | link6 → ARM-INT-C01 riser: −0.7 / 10 (exact: contact, 368 mm³) | −1.37 red | 10.3 | – |
| A swap with CUR-HOT | FAIL | fork neck → WET-EXH arm-side wall: contact / 20 (exact: contact, 117 mm³) | 6.59 | 21.9 | CUR at the back: link3 → WET-EXH wall, contact; WET-BNC other 5.8 / 20 |
| B WET-EXH shell removed (best case) | FAIL | link4 → CUR-HOT hotplate M02: −0.9 / 20 | 0.6 (one-apart pair) | 18.6 | none |
| C in-zone move, cradle removed | FAIL | fork tines → PRS-MFR frame angle: −0.3 / 20 | 6.46 | 13.1 | none |
| D swap with FDR, cradle removed | FAIL | link3 → PRS-DCK dock bar: −0.3 / 20 | 1.11 (one-apart pair) | 27.4 | none |
| **E front strip + plate C to the back** | **PASS** (F3 lid pair, §5) | link4 / fork self 6.66 / 5; other: fork tines → PRS-T2P envelope 25.0 / 20; structure: fork tines → door R hinge frame 48.4 / 30 | **6.66** | **27.7** | all pass (below) |

Renders, today vs candidate (top view and iso; the CTS-SPN unit is blue and a body in a failing pair is red):
[A](img/cts_spn_A.png) · [B](img/cts_spn_B.png) · [C](img/cts_spn_C.png) · [D](img/cts_spn_D.png) ·
[E](img/cts_spn_E.png).

![A: CTS-SPN in the CUR zone](img/cts_spn_A.png)
![B: WET-EXH corner open](img/cts_spn_B.png)
![C: CTS-SPN moved in its zone](img/cts_spn_C.png)
![D: CTS-SPN in the FDR zone](img/cts_spn_D.png)

### 4.1 Layout E, every hand-off and tool change (`out/cand_E.json`)

| Path | Result | Self | Own station | Other stations | Structure | Joint margin |
|---|---|---|---|---|---|---|
| CTS place / pick | PASS except F3 | 6.66 / 5 | 7.4 / 10 lid (F3) | 25.0 / 20 (fork tines → PRS-T2P) | 48.4 / 30 (fork tines → door R hinge frame) | 27.7 (identical with the scribe docked, `scribe_docked.py`) |
| CUR-HOT place / pick | PASS, unchanged | 1.58 / 0 | 5.9 / 3 | 32.6 / 20 | 35.0 / 10 (link2 → park cradle C12) | 15.9 |
| WET-BNC place / pick | PASS, unchanged (F10 closed by PR #84) | 0.6 / 0 | 12.4 / 10 | 28.1 / 20 | – (no structure part within the screen distance) | 10.8 |
| WIO-CAS 1 / 3 | PASS, unchanged | 0.6 / 0 | ≥ 14.9 / 3 | ≥ 30.4 / 20 | ≥ 51.3 / 30 | ≥ 15.4 |
| WIO-CAS 5 | unchanged (F2) | 0.6 / 0 | 0.2 / 3 (F2) | 45.1 / 20 | 67.1 / 30 | 16.2 |
| WIO-PAL | PASS, unchanged | 2.4 / 0 | 4.1 / 3 | 22.5 / 20 | 34.9 / 30 | 30.7 |
| PRS-CHK (dock empty) | PASS, unchanged | 6.72 / 5 | 3.5 / 2 (dock bar) | 92.5 / 20 | 35.1 / 10 (park cradle C13) | 21.4 |
| RCK:1, 2, 4, 5 couple / release | PASS, unchanged | – | ≥ 25.8 / 10 | ≥ 30.1 / 20 | ≥ 28.0 / 10 (docking tool → deck plate) | ≥ 20.2 |
| **RCK:3 at (485, 675)** couple / release | **PASS** (was jm 11.4) | 1.4 / 0 | 26.2 / 10 | 95.0 / 20 | 28.0 / 10 | **29.5** |
| PRS-DCK couple / release | PASS, unchanged | 0.6 / 0 | 29.7 / 10 | 92.5 / 20 | 23.2 / 10 | 14.7 |

**Transits** (`transits.py`, SW-ORC `Cell.plan_transit` on the strict twin, main after PR #84: direct move, else two
legs through the hub; candidates or RRT; whole path re-checked; CTS staging leg not used):

* PRS-CHK → CTS-SPN with the wafer: **passes** (1959 mm TCP).
* CTS-SPN → park and park → CTS-SPN without a wafer: **pass** (1639 mm each), through the new park cradle exit.
  Before PR #84 these failed only on the old park leg (F10).
* CTS-SPN → CUR-HOT with the wafer: **passes** (2813 mm).
* The park exit pose passes with and without the wafer.

So no exclusion at all is needed for the CTS hand-off or its transits in layout E (F3 aside, §5).

### 4.2 Fit of layout E on the deck (`out/cand_E.json` fit, `deck_check.py`)

* The coater turned −90° about its spindle puts its base plate at x 451–605, y 58–318. Its 5 location and clamp holes
  (L1, L2 and 3 × M6) land at (512.5, 287.5), (512.5, 87.5), (462.5, 212.5), (462.5, 62.5) and (587.5, 62.5). All
  5 are **rev B deck grid holes** (FRM-BAS `deck_rev_b.py`). The coater is not modified.
* Plan-view gaps:
  * front door inner face (y 30): **28.0 mm** (ICD-01 1.5 wants 30 for a station; deviation accepted with conditions, §11);
  * riser bottom plate P02: 32.0 mm;
  * PRS-T2P and FDR-TAP envelopes: 35 mm each;
  * rack slot-4 tool: 92 mm;
  * PRS-MFR: 161 mm.
* The chemistry tray end of the coater is 82 mm from the arm axis, inside the 100 mm arm-base keep-out of ICD-01 1.5.
  It is a low part (reservoir tops 112 mm above the deck), 32 mm from the riser in plan, and the twin checks it as a
  station body. Accepted as a named deviation (§11.3).
* The coater's own Ø33 exhaust hole moves with it. The deck Ø40 hole goes from (515, 778) to **(578, 160)**, 18 mm
  from the x 500 member (FRM-BAS-R09 ≥ 15). It is hole-sawn at install (BD-05, not yet cut). The M01 base plate has
  no harness cut-out, so the deck harness slot can sit beside the coater. Proposed: **(400, 150)**, 40 mm to the
  nearest member, replacing (400, 675).
* ARM-RCK base plate C (175 × 124, 3-2-1 fixing on grid holes) moves +125 x, +475 y. Both are multiples of the
  25 mm grid. The plate goes to x 441–615, y 665–789, 31 mm from the back inner face. Slot 3 moves (360, 200) →
  **(485, 675)** and the accessory block (purge cup, nozzle brush, scribe tip target) goes to (539–611, 724–746).
  The parked dispense tool PRS-T3D moves with it.

## 5. The F3 lid pair (not a layout item)

The SW-ORC fork-neck body is the ARM-INT allocation (spheres on the neck points). Under the raised CTS lid it passes
7.4 mm from the lid in every layout (`lid_stroke.py`, layout E): the pair is set by the lid stroke and the fork
geometry, not by where the coater sits. Two ways to clear it, both independent of the layout:

| Lid stroke (mm) | 55 (design) | 58 | 60 | 62–70 |
|---|---|---|---|---|
| Fork neck → raised lid (rule 10), twin | 7.4 | **10.4** | > 10.4 (the lid is no longer the closest own-station pair) | same |
| same, exact (BRepExtrema, neck spheres) | 8.5 | **11.5** | – | – |
| Closest own-station pair | neck → lid | neck → lid | fork tines → C01 motor 4.92 / 3 | same |

* **Lid stroke 60 mm:** CTS-SPN BOM line CTS-C02 already lists the SMC CXSM10-60 as an alternate. The raised lid top
  goes 200 → 205 mm above the deck. In the front strip that is under the accepted 210 mm zone height (ICD-01
  proposal). The front strip is not under the old 200 mm cap, which protected the arm corridor at the back.
* **Twin fork geometry:** SW-ORC carries the ARM-WEE fork STEP (SW-ORC design Q5). CTS-SPN design D4 measured
  12.0 mm with the real fork. No hardware change.

**Decided (PM, 2026-12-16): option (a)**, the twin carries the real ARM-WEE fork geometry in the flange frame. The
58–60 mm lid stroke is the fallback only if the twin with the real fork still shows < 10 mm.

## 6. Exact geometry on the governing pairs (`exact.py`, `out/exact_*.json`)

`exact.py` takes the station parts from the unit STEP exports, placed and moved like the twin. It builds the moving
bodies as solids from the twin's own bodies: link hulls grown by the voxel radius, the changer cylinder, the tines,
the wafer prism, and the fork neck as its exact spheres (ARM-INT allocation points and radii). At the path sample
where the twin finds the pair closest, it measures the pair with OpenCascade BRepExtrema. Where the bodies touch, it
also gives the overlap volume (BRepAlgoAPI_Common).

| Layout | Pair (CTS place unless noted) | Twin (conservative) mm | Exact mm | Overlap mm³ |
|---|---|---|---|---|
| today | link6 → ARM-INT-C01 riser tube | −0.7 | contact | 368 |
| A | fork neck → WET-EXH arm-side wall | contact | contact | 117 |
| A | CUR-HOT place: link3 → WET-EXH arm-side wall | contact | contact | 21 791 |
| B | link4 → CUR-HOT M02 hotplate | −0.87 | contact | 8 595 |
| C | fork tines → PRS-MFR frame angle | contact | contact | 108 |
| D | link3 → PRS-DCK dock bar | contact | contact | 2 256 |
| E (before PR #84) | link1 → ARM-INT-P04 park rest (structure, rule 10; P04 removed by PR #84) | 24.42 | 24.74 | – |
| **E** | fork tines → PRS-T2P (other, rule 20; envelope box, no CAD) | 25.03 | **25.03** | – |
| **E** | fork neck → raised lid M07 (F3, rule 10), lid stroke 55 | 7.4 | **8.5** | – |
| **E** | fork neck → raised lid M07, lid stroke 58 | 10.4 | **11.5** | – |

The arm self pairs have no B-rep (vendor meshes). They are reported as the SW-ORC fcl distance minus the decimation
deviation of both meshes, which is conservative by up to 2.5 mm per pair. For E the governing self pair is
link4 / changer at 6.66 mm (rule 5).

## 7. Exhaust, utilities, service access, airflow

| Item | A | B | C | D | **E** |
|---|---|---|---|---|---|
| CTS solvent exhaust (ICD-07 7.4, 15 m³/h) | shorter run to WET-EXH | unchanged | unchanged | longer | Ø40 deck hole → (578, 160); PP hose 0.6 → about 1.3 m under the deck, east of ELC-IOB (x ≤ 537) and over ELC-TMB (z ≤ 40) to the WET-EXH branch; **+10.9 Pa at 15 m³/h** (5.2 m/s, Re 11 000, Blasius, `effects.py`); taken from the branch orifice at the WET-EXH plenum, which WET-EXH re-trims (open item) |
| CTS harness (ICD-07 7.3) | – | – | – | – | slot (400, 675) → (400, 150); the coater now sits over ELC-IOB (x 255–537, y 15–205), so the harness is shorter than the 0.8 m H01 |
| WET-EXH sub-enclosure | – | **shell rebuilt** (and still fails) | – | – | unchanged |
| FFU airflow (ICD-07 7.4) | CUR plume canopy must move to the back, next to the PRS | – | – | – | unchanged balance (the coater still draws 15 m³/h through its bowl); the solvent source leaves the metrology frame side |
| Service access (front doors, ICD-10) | – | – | – | – | **better** for the coater (refill, bowl cleaning: directly behind the front door). **Worse** for rack slots 1, 2, 4 (reached over the 200 mm coater) and for slot 3 (back centre, about 650 mm from the front door). The arm changes tools; manual rack access is for maintenance only |
| Heat (DR-06) | the hotplate moves next to PRS-MFR (thermal drift risk) | – | – | – | unchanged (CUR stays) |
| Mass (SYS-024) | 0 | 0 | 0 | 0 | 0 (same parts) |

## 8. Cost, BOM and re-work

E BOM delta: **about +$5** for the extra 0.7 m of Ø32 PP hose (CTS-C13 is $20 for 0.6 m, ESTIMATE, CTS-SPN
bom.csv). With Q2 = cylinder, CTS-C02 goes to the 60 mm stroke variant at about the same price (ESTIMATE). No
part is remade, so the allocations in `00-program/bom/cost-allocations.md` are unchanged. No unit BOM changes in this
PR, so `allocations.py` is not re-run.

| Unit (stage) | A | B | C | D | **E (re-work list)** |
|---|---|---|---|---|---|
| CTS-SPN (build) | move + new deck plate holes | – | move | move | placement, deck pass-throughs and hand-off pose; **no part change**; with Q2 = cylinder, CTS-C02 60 mm stroke |
| CUR-HOT (build) | move, lid hinge side, canopy | – | – | – | – |
| WET-EXH (build) | – | redesign (shell, shutter, guides) | – | – | branch orifice re-trim (+10.9 Pa) |
| WET-BNC (build) | – | lid cylinder and lock in the corner must move | – | – | – |
| ARM-RCK (build) | – | – | slot-5 cradle relocation | slot-5 cradle relocation | plate C re-fixed on the grid at +125, +475 (same parts); slot table; accessory positions |
| FRM-BAS (build, ORD-017 draft) | holes | – | holes | holes | `deck_rev_b.py`: CTS harness slot (400, 675) → (400, 150) before ORD-017 is placed; Ø40 hole-saw position (578, 160) at install |
| FRM-ENC (build) | canopy move | wet-side panel | – | – | – |
| FDR-* (requirements) | – | – | – | zone moves | FDR zone unchanged (35 mm to the coater) |
| ARM-INT (build) | re-teach | re-teach | re-teach | re-teach | `config/poses.yaml`: CTS hand-off and RCK:3 re-taught |
| SW-ORC (build) | placements | placements | placements | placements | placements `handoffs` CTS-SPN and RCK slot 3; `poses.RACK[3]`; the CTS retreat turn in the coater frame; drop the CTS staging leg and the 3 CTS exclusions |

## 9. Recommendation and owner decisions

**Recommend layout E.** It is the only layout found that passes every CTS hand-off on the strict twin. It costs about
$5, remakes no part, needs no new design in any unit, and reuses the deck grid. It moves two units in build (CTS-SPN,
ARM-RCK) and changes ICD-01 zones and ICD-03 §3.4, so it goes to the owner:

| Q | Decision | Options | Recommendation | **Decided 2026-12-16** |
|---|---|---|---|---|
| Q1 | Accept layout E (ADR-0023): CTS-SPN to the front strip at (528, 140), heading −22°, turned −90°; ARM-RCK plate C to the back centre, slot 3 at (485, 675) | accept / reject (the CTS hand-off stays simulation-only on the real cell) | **accept** | **accepted** (owner, item 25) |
| Q2 | F3 neck-to-lid pair | (a) SW-ORC carries the ARM-WEE fork geometry (no cost); (b) CTS-C02 60 mm stroke cylinder (~$0) | **(a), with (b) as the fallback** | **(a)**; 58–60 mm stroke only if the real fork still fails (PM) |
| Q3 | ICD-01 deviations for E | CTS base plate 28 mm from the front door inner face (rule 30); chemistry tray 82 mm from the arm axis (keep-out 100) | **accept both**, named in ICD-01 1.5 like the existing CTS back-face deviation | **both accepted** (owner), the door deviation on conditions (a) and (b), proven in §11 and recorded in ICD-01 §1.5 |

TV-1 cycle time (`effects.py`): E changes the PRS → CTS and CTS → CUR transits, the CTS paths (19.0 s each way,
unchanged) and the dispense tool's RCK:3 ↔ dock moves (601 → 437 mm one way). On straight-line TCP travel at
250 mm/s the changed moves total 46.9 s today and 48.1 s in E: **+1.2 s per wafer** on a TV-1 run of about 75 min
(SW-ORC design 4), **+0.03 %**.

## 10. What changes where (this PR and after)

* **This PR:** this study and its scripts; renders; **ADR-0023 accepted**; ICD-01 §1.7 and ICD-03 §3.4 marked
  **accepted** (effective with the placement PR); the two deviations and their conditions recorded in ICD-01 §1.5.
  `placements.yaml` and every unit design stay as they are.
* **Placement PR (next, spec from the PM):**
  * `placements.yaml` (CTS-SPN and ARM-RCK plate C) and the CTS-SPN and ARM-RCK CAD placement;
  * ARM-INT re-taught hand-offs;
  * SW-ORC removes `cts-handoff-riser-arm-int`, `cts-handoff-link4-base` and `arm-self-fold-arm-int-r06`, and
    re-plans `transits.json` without them;
  * `cts-lid-arm-int-neck` goes once the twin carries the ARM-WEE fork geometry.
* **Other units, after it:**
  * FRM-BAS re-generates the deck DXF before ORD-017;
  * WET-EXH sizes the branch orifice and adds the branch to its calcs (MCORE-252);
  * SW-ORC adds the coat dispense precondition (MCORE-251).

## 11. Conditions of the front-door deviation (owner item 25)

The owner accepted the CTS-SPN base plate 28 mm from the front door inner face (rule 30) on two conditions.

### 11.1 (a) No dispense with a front door open

| Layer | Chain | Source |
|---|---|---|
| Hardware (the control) | Door L or R opened → coded switch → safety relay MAIN (SF-02) → **WET PERMIT off** (SF-02, and SF-14 forces it off in development mode) → K3/K4 open → **WET valve rail 24 V off** → V9 (resist) and V10 (EBR) de-energise; both are 3/2 exhausting valves, so the reservoirs vent and nothing is pushed to the nozzle. V9/V10 are also in series with the CTS lid-closed switch (SF-04). Response ≤ 100 ms, PLr d. | SAF-HAZ `02-design/interlocks.md` §1 and SF-02, SF-04, SF-14; ICD-09 power diagram (K3/K4 → WET valve rail → V9/V10); ICD-07 §7.5 V9/V10; CTS-SPN `bom.csv` CTS-V09; CTS-SPN design R11 |
| Doors closed in normal running | Front doors stay guard-locked until the arm is parked and unpowered (SF-11, ADR-0019) | SAF-HAZ SF-11; FRM-ENC design §5 |
| Software (operator messages, not a safety layer) | `coat` checks `safety_ok`, `readback_ok` and `not_maintenance`. `safety_ok` accepts `ok_no_wet_permit` (`interlocks.py` line 76), and nothing checks `wet_permit` or `airflow` before the recipe calls V9/V10 (`actions.py` `Coat`). | SW-ORC `mcore_orc/actions.py`, `interlocks.py` |

**Result:** the condition holds in hardware. Software has a **gap**: in development mode, or whenever WET PERMIT is
down, the coat recipe spins the wafer while V9/V10 have no power. The resist is not dispensed, which wastes the wafer
but is no hazard. Filed as intake [MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/): `coat` should
require `wet_permit` and `airflow` and refuse development mode, as `wet_ready` does for WET, and SW-ORC should keep the
CTS lid closed in development mode unless the arm serves CTS.

### 11.2 (b) Solvent capture with the coater next to the door (`door_conditions.py`, `out/door_conditions.json`)

Capture is a property of the coater: the bowl inflow scales with the branch flow, and the vapour concentration with
its inverse (CTS-SPN calcs G2, G6, G7). Layout E changes the branch flow only through the longer hose: +0.7 m of Ø32
at 15.5 Pa/m adds 10.9 Pa (`effects.py`). The WET-EXH calcs do not model the coater branch tie-in (**gap, filed as
[MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/)**), so the tie-in suction is bracketed from a low
20 Pa up to the duct static at the spigot, 58.9 Pa relative to the cell (WET-EXH C2 13.6 + 41.8 Pa below the room;
cell at +3.5 Pa, ICD-07 §7.4).

| Tie-in suction | Orifice | WET-EXH flow | Branch m³/h | Bowl-gap inflow, lid closed (criterion 0.4 m/s) | Vapour at 3× evaporation (limit 25 % LEL) |
|---|---|---|---|---|---|
| 58.9 Pa | re-trimmed | nominal 148 m³/h | 15.0 | 4.50 m/s (11.2×) | 11.3 % |
| 58.9 Pa | as today | nominal | 13.8 | 4.14 m/s (10.3×) | 12.3 % |
| 58.9 Pa | as today | at the 100 m³/h trip | 9.3 | 2.79 m/s (7.0×) | 18.2 % |
| 20 Pa | as today | nominal | 12.1 | 3.62 m/s (9.1×) | 14.0 % |
| **20 Pa (worst)** | **as today** | **at the trip** | **8.2** | **2.45 m/s (6.1×)** | **20.8 %** |

The study's bracket goes down to 20 Pa; a tie-in below about 9 Pa would push the worst case past 25 % LEL at 3×
evaporation, which MCORE-252 closes with the real number.

* **Door open.** With a front door open, the cell cannot hold +3.5 Pa. The whole FFU supply (32–97 m³/h, ICD-07
  §7.4) then leaves through the door R opening (0.34 m², FRM-ENC design: x 512–968, z 211–958) at
  **0.03–0.08 m/s**. That is 57× below the closed-lid bowl inflow, and 3.2× below even the open-bowl inflow (0.25 m/s,
  G7), and no dispense happens with the lid open (SF-04).
* **No dispense without extraction.** V9/V10 cannot open without WET PERMIT, and WET PERMIT needs the airflow switch
  (SF-05). The bounding "all solvent in 30 s" case (35 % LEL, G5) therefore cannot occur without extraction.
* **Result:** capture holds at every point of the bracket: margin ≥ 6.1× on inflow, ≤ 20.8 % LEL. WET-EXH re-trims
  the orifice for 15 m³/h with the layout-E hose and adds a commissioning anemometer check of the bowl inflow
  (CTS-SPN-R11, method T) under MCORE-252.

### 11.3 Chemistry tray in the arm-base keep-out

Tray 82 mm from the arm axis (keep-out 100). Conditions:

* the tray stays ≤ 112 mm above the deck and 32 mm in plan from the riser bottom plate P02 (`out/cand_E.json` fit);
* the SW-ORC twin checks the coater as a station body on every path (the CTS hand-off passes the coater at ≥ 25.0 mm
  to other stations and its own parts at their rule).

Both are recorded in ICD-01 §1.5.
