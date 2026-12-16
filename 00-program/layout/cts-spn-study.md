# CTS-SPN deck layout study (F9 / F11)

Plane: [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/) (PGM-REQ), parent
[MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ); relates to
[MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN) and the ARM-INT F9 study
[MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT, branch `MCORE-240-f9-cts-study`, ada314f).
Decision record: [ADR-0023](../decisions/ADR-0023-cts-spn-front-strip-layout.md) (proposed).
Calc scripts and raw outputs: [`calcs/cts_spn_study/`](calcs/cts_spn_study/). Date 2026-12-16, agent:claude-pgm-layout.

## Result

**A deck layout exists in which every CTS-SPN wafer hand-off passes the full SW-ORC rules on the strict
(real-cell) twin, with no exclusion: layout E.** Move CTS-SPN to the open front strip between WIO and FDR. Its seat
goes to (528, 140) with paddle heading −22°, and the coater turns −90° on the deck grid, so the fork approaches
exactly as today in the coater's own frame. ARM-RCK base plate C (rack slot 3 and the accessory block) moves on
the grid into the vacated CTS zone. On the CTS place and pick with fork and wafer, the arm self check is 6.7 mm
(rule 5), the nearest other station is 25.0 mm (rule 20), the nearest structure part (riser and ARM-INT) is 24.4 mm
(rule 10), the walls are 50.4 mm (rule 30) and the joint margin is 27.7° (rule 10). Every other hand-off and every
tool change passes or is unchanged.

The neck-to-raised-lid pair (finding F3, 7.4 mm vs 10) does not depend on the layout. A 58 mm lid stroke, or the twin
carrying the real ARM-WEE fork (12.0 mm, CTS-SPN design D4), clears it (§5).

**Candidates A (swap with CUR-HOT), B (open the WET-EXH corner) and C (move or rotate CTS-SPN in its zone) fail**,
and so does a fourth one, D (swap with the FDR zone). In each the arm, fork or wafer touches another station: the
WET-EXH wall, the CUR-HOT hotplate, the PRS-MFR frame or the PRS dock bar. A 990-case grid over the whole deck
shows why, and shows that the front strip is the only region where the low CTS hand-off fits (§3).

E moves two units that are in build (CTS-SPN, ARM-RCK). The hardware cost is about +$5 and no part is remade. **This is
an owner decision (§9, Q1–Q3).**

| Exclusion (SW-ORC `cli.SIM_EXCLUSIONS`) | Finding | With layout E |
|---|---|---|
| `cts-handoff-link4-base` | F9: link4 to the arm base 1.0 mm on the CTS paths | **removed**: self 6.7 mm on the whole place and pick |
| `cts-handoff-riser-arm-int` | F11: link6 and the fork into the riser C01 / P01 / P04 | **removed**: riser and ARM-INT parts ≥ 24.4 mm (rule 10); the CTS staging leg is no longer needed |
| `cts-lid-arm-int-neck` | F3: fork-neck allocation 7.4 mm under the raised lid | **removed with Q2**: lid stroke 58–60 mm (10.4 mm at 58), or the twin carries the ARM-WEE fork (12.0 mm) |
| `arm-self-fold-arm-int-r06` | F9 park fold (ARM-INT-R06) | **not a CTS item**: no CTS hand-off or CTS transit in E needs it. It stays until park is re-taught ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/), PR #80) |

![Layout E vs today: deck top view and iso at the governing sample of the CTS place path](img/cts_spn_E.png)

![Layout E: CTS-SPN place and pick on the strict twin (worst margin and self distance per frame)](img/cts_spn_E_handoff.gif)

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

Two other hand-offs fail today for reasons unrelated to CTS. They are unchanged in every candidate:

* WET-BNC: link3 passes 9.0 mm from the park rest P04 (rule 10, finding F10). The park-cradle work owns this.
* WIO-CAS slot 5: the fork neck passes 0.2 mm from the carrier top plate (rule 3, finding F2).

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
| B WET-EXH shell removed (best case) | FAIL | link4 → CUR-HOT hotplate M02: −0.9 / 20 | 0.6 (one-apart pair) | 18.6 | none (WET unchanged: its own F10) |
| C in-zone move, cradle removed | FAIL | fork tines → PRS-MFR frame angle: −0.3 / 20 | 6.46 | 13.1 | none |
| D swap with FDR, cradle removed | FAIL | link3 → PRS-DCK dock bar: −0.3 / 20 | 1.11 (one-apart pair) | 27.4 | none |
| **E front strip + plate C to the back** | **PASS** (F3 lid pair, §5) | link4 / fork self 6.66 / 5; other: fork tines → PRS-T2P envelope 25.0 / 20; structure: link1 → P04 24.4 / 10 | **6.66** | **27.7** | all pass (below) |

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
| CTS place / pick | PASS except F3 | 6.66 / 5 | 7.4 / 10 lid (F3) | 25.0 / 20 (fork tines → PRS-T2P) | 24.4 / 10 (link1 → P04) | 27.7 (identical with the scribe docked, `scribe_docked.py`) |
| CUR-HOT place / pick | PASS, unchanged | 1.58 / 0 | 5.9 / 3 | 32.6 / 20 | 25.1 / 10 | 15.9 |
| WET-BNC place / pick | unchanged (F10) | 0.6 / 0 | 12.4 / 10 | 28.1 / 20 | 9.0 / 10 (link3 → P04, F10) | 10.8 |
| WIO-CAS 1 / 3 | PASS, unchanged | 0.6 / 0 | ≥ 14.9 / 3 | ≥ 30.4 / 20 | 24.5 / 10 | ≥ 15.4 |
| WIO-CAS 5 | unchanged (F2) | 0.6 / 0 | 0.2 / 3 (F2) | 45.1 / 20 | 24.5 / 10 | 16.2 |
| WIO-PAL | PASS, unchanged | 2.4 / 0 | 4.1 / 3 | 22.5 / 20 | 34.9 / 30 | 30.7 |
| PRS-CHK (dock empty) | PASS, unchanged | 6.72 / 5 | 3.5 / 2 (dock bar) | 92.5 / 20 | 24.4 / 10 | 21.4 |
| RCK:1, 2, 4, 5 couple / release | PASS, unchanged | – | ≥ 25.8 / 10 | ≥ 30.1 / 20 | ≥ 24.6 / 10 | ≥ 20.2 |
| **RCK:3 at (485, 675)** couple / release | **PASS** (was jm 11.4) | 1.4 / 0 | 26.2 / 10 | 95.0 / 20 | 28.0 / 10 | **29.5** |
| PRS-DCK couple / release | PASS, unchanged | 0.6 / 0 | 29.7 / 10 | 92.5 / 20 | 23.2 / 10 | 14.7 |

**Transits** (`transits.py`, SW-ORC `Cell.plan_transit` on the strict twin: direct move, else two legs through the
park exit hub; candidates or RRT; whole path re-checked):

* PRS-CHK → CTS-SPN with the wafer: **passes** (1959 mm TCP).
* CTS-SPN → CUR-HOT with the wafer: **passes** (2813 mm).
* CTS ↔ park without a wafer: fails **only on the park leg itself**: fork tines → riser C01 −0.7 mm, link4 / fork →
  park rest P04 −0.32 mm. This is F10, `park-departure-arm-int`. It is the same on every station and is owned by the
  park cradle ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/), PR #80). The wafer is never in
  that leg.

### 4.2 Fit of layout E on the deck (`out/cand_E.json` fit, `deck_check.py`)

* The coater turned −90° about its spindle puts its base plate at x 451–605, y 58–318. Its 5 location and clamp holes
  (L1, L2 and 3 × M6) land at (512.5, 287.5), (512.5, 87.5), (462.5, 212.5), (462.5, 62.5) and (587.5, 62.5). All
  5 are **rev B deck grid holes** (FRM-BAS `deck_rev_b.py`). The coater is not modified.
* Plan-view gaps:
  * front door inner face (y 30): **28.0 mm** (ICD-01 1.5 wants 30 for a station; deviation proposed, Q3);
  * riser bottom plate P02: 32.0 mm;
  * PRS-T2P and FDR-TAP envelopes: 35 mm each;
  * rack slot-4 tool: 92 mm;
  * PRS-MFR: 161 mm.
* The chemistry tray end of the coater is 82 mm from the arm axis, inside the 100 mm arm-base keep-out of ICD-01 1.5.
  It is a low part (reservoir tops 112 mm above the deck), 32 mm from the riser in plan, and the twin checks it as a
  station body. A named exception is proposed (Q3).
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
  goes 200 → 205 mm above the deck. In the front strip that is under the proposed 210 mm zone height (ICD-01
  proposal). The front strip is not under the old 200 mm cap, which protected the arm corridor at the back.
* **Twin fork geometry:** SW-ORC carries the ARM-WEE fork STEP (SW-ORC design Q5). CTS-SPN design D4 measured
  12.0 mm with the real fork. No hardware change.

Recommendation: the twin fork geometry first (no cost). The 60 mm cylinder is the fallback if the twin with the real
fork still shows < 10 mm (Q2).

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
| **E** | link1 → ARM-INT-P04 park rest (structure, rule 10) | 24.42 | **24.74** | – |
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

| Q | Decision | Options | Recommendation |
|---|---|---|---|
| Q1 | Accept layout E (ADR-0023): CTS-SPN to the front strip at (528, 140), heading −22°, turned −90°; ARM-RCK plate C to the back centre, slot 3 at (485, 675) | accept / reject (the CTS hand-off stays simulation-only on the real cell) | **accept** |
| Q2 | F3 neck-to-lid pair | (a) SW-ORC carries the ARM-WEE fork geometry (no cost); (b) CTS-C02 60 mm stroke cylinder (~$0) | **(a), with (b) as the fallback** |
| Q3 | ICD-01 deviations for E | CTS base plate 28 mm from the front door inner face (rule 30); chemistry tray 82 mm from the arm axis (keep-out 100) | **accept both**, named in ICD-01 1.5 like the existing CTS back-face deviation |

TV-1 cycle time (`effects.py`): E changes the PRS → CTS and CTS → CUR transits, the CTS paths (19.0 s each way,
unchanged) and the dispense tool's RCK:3 ↔ dock moves (601 → 437 mm one way). On straight-line TCP travel at
250 mm/s the changed moves total 46.9 s today and 48.1 s in E: **+1.2 s per wafer** on a TV-1 run of about 75 min
(SW-ORC design 4), **+0.03 %**.

## 10. What changes where (this PR and after)

* **This PR:** this study and its scripts; renders; ADR-0023 (proposed); ICD-01 and ICD-03 change proposals marked
  *proposed* (not in force). `placements.yaml` and every unit design stay as they are.
* **After the owner accepts:**
  * PGM-REQ applies the ICD changes and `placements.yaml` (CTS-SPN and ARM-RCK plate C);
  * FRM-BAS re-generates the deck DXF before ORD-017;
  * CTS-SPN and ARM-RCK record the new placement;
  * ARM-INT re-teaches;
  * SW-ORC updates the poses and drops `cts-handoff-link4-base`, `cts-handoff-riser-arm-int` and (with Q2)
    `cts-lid-arm-int-neck`;
  * WET-EXH re-trims the branch orifice.
