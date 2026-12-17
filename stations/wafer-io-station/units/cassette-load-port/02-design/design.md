# WIO-CAS · Cassette load port — Design

Plane: [MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/) (WIO-CAS) · stage design · agent:claude-wio · 2026-12-14.
Designed together with WIO-PAL ([MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)), which shares the WIO station
base plate. Inputs: ARM-WEE design (PR #61) and intake [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/)
(seat positions, ±0.4 mm centring), CUR-HOT intake [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/) (retreat),
ICD-01, ICD-03, ADR-0019 (guard-locked front doors), AGENTS.md 3b (Carvera first) and 4a (cost).

![WIO-CAS assembly with 5 wafers and the retaining bar](img/wio-cas_assembly.png)

## 1. Summary

* **A standard 4-inch cassette cannot be served by the ARM-WEE fork** (calcs A). The fork's tines sit at |x| 43–53 mm
  (inner span 86, DR-04), right where every side-wall cassette holds the wafer edge (|x| ≥ 47) and has its walls
  (|x| > 50). This follows from the fork and the wafer radius alone, with no cassette dimension needed. So R01
  cannot be met as written; the design proposes a change (Q1).
* **The design is a fork-compatible 5-slot carrier.** Each wafer lies on its own 2 mm 6061 shelf. The shelf fits
  between the tines like a Ø80 seat, and the wafer touches only 4 ESD-PEEK buttons in the r 47–50 edge band. The shelves
  hang from 2 ground posts behind the tine tips. The open front faces the arm. 2 PEEK stops at the back locate the
  wafer. For SEMI M1 100 ± 0.5 mm wafers, R07 (±0.4) holds with the lot diameter fed forward to the pick pose:
  ±0.22 mm worst case (§4.3, PM review round 1, Q5).
* **Pitch 10 mm, seats at deck z 180 / 190 / 200 / 210 / 220.** These are the ARM-WEE Q5 heights. Each slot is a
  plain ICD-03 seat: the shelf below sits 9.45 mm under the seat in the paddle footprint (rule ≥ 8).
* **Hand-off:** carrier at bench (130, 120), paddle heading −110°. Horizontal slot entry at Z_s + 2, release to
  Z_s − 3, a 90 mm retreat, then lift 50.
  * Every slot passes the ARM-INT model with the designed fork and the wafer. The worst point is 22.5 mm to the
    CUR lid (slot 1), with a joint margin of 16.4°.
  * The CAD sweep keeps the fork and wafer clear of every carrier part and of the other wafers, also with the
    DR-03 errors (§5).
* **Operator:** the operator carries the carrier (0.55 kg with 5 wafers) through the front door and sets it on a
  printed kinematic nest (3 balls / 3 vees, 2 lead-in posts).
  * A removable retaining bar holds the wafers in while the carrier is carried. The bar is parked in a reed-switch
    socket on the base plate.
  * A seated switch and the bar reed go to ELC-IOB. The arm enters only when both are true.
* **No new moving parts or sensors in the carrier.** Slot occupancy uses the fork's own vacuum sensor S5 as a touch
  check, plus the slot list given at run start (Q3 for R03).
* **Cost:** BOM $94 vs allocation $60 (cost-allocations.md), **$34 over** (Q11). All made parts are Carvera
  (6061, ESD PEEK) or AD5M (PETG nest). Carvera time is 24.7 h in queue P5 (§10).

## 2. Concept choice (R01)

| Option | What it takes | Verdict |
|---|---|---|
| Standard PP cassette, fork enters the slots | impossible: tines at \|x\| 41.5–54.5 (with DR-03) overlap the side-wall teeth and walls (calcs A) | rejected |
| Second, narrow fork (outer \|x\| ≤ 44) for the cassette only | rack spare slot, second ATC plate and paddle (~$90), 4 tool changes per wafer, backside contact at r ~40 (outside the ICD-03 edge band), changes ARM-WEE, ARM-RCK and ARM-INT | rejected for rev 1 (Q1 option b) |
| Cassette indexer (Z elevator + belt/pusher to a transfer seat) | 2 motors, ~$250, a new mechanism, wafer sliding | rejected |
| **Carrier designed for the fork (chosen)** | no moving part; uses the existing fork and the ARM-WEE heights; wafers are hand-loaded into the carrier on the bench (5 wafers, vacuum wand, as from the supplier's shipper) | **chosen** |

The carrier keeps SYS-011 intact: the operator loads the carrier, and the cell runs from there to unload with zero
touches. The supplier's cassette or shipper stays outside the cell. Moving 5 wafers into the carrier is a bench step
in the SOP (SAF-HAZ, PRC-RCP).

## 3. Placement and hand-off (R04, R05, R06, R09)

| Item | Value | Source |
|---|---|---|
| Slot seat (wafer centre) | bench (130, 120); Z_s = deck + 180, 190, 200, 210, 220 | ARM-WEE Q5 ([MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/)), calcs B |
| Paddle heading | −110° (toward the front-left; the open face of the carrier faces the arm) | `calcs/wio_arm_check.py` V: −105/−110 pass, −115 fails on joint margin (9.6°) |
| Sequence | place: entry at Z_s + 2 with the wafer, set down 3.0 mm short of the stops, release to Z_s − 3, retreat 90, lift 50. Pick: the reverse, centred on the stop-seated pose | ICD-03 §3.4; calcs C |
| Retreat | 90 mm: the tine tips pass the neighbouring wafers' front edge after 81.4 mm incl. DR-03 (84.4 for a returned wafer set 3 mm forward) | calcs C (R05 named 110 at z 160; Q4) |
| Unit extent | bench x 64–188, y 60.4–178.7 above the base plate; top 253.5 above the deck | `cad/cas_cad_output.txt` C |
| Wall rule | 30.4 mm to the front inner face (bottom plate), 34 mm to the left (bar parking boss); rule ≥ 30 | ICD-01 §1.5 |
| WIO zone | the carrier front reaches y 178.7 (zone y ≤ 150) and the top 253.5 (zone height ≤ 200): **zone change Q2** | ICD-01 §1.3 |

![WIO layout: allocation, ARM-WEE proposal and this design](img/wio_layout.png)

The front door opening is 2 × 456 × 747 mm (FRM-ENC §12a). The carrier sits 60–179 mm behind the front inner face,
and the operator reaches it without going past the arm envelope (R04). The front doors stay guard-locked until the
arm is parked and its power is off (ADR-0019, FRM-ENC-R02/R15). The operator therefore never meets a moving arm.

### 3.1 Pick exit from slot 1 with the real fork (post-review, PM-approved 2026-12-16, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

With the real ARM-WEE fork in the SW-ORC twin (finding F3, layout E placement PR) the slot 1 pick exit (125 mm at
Z_s + 2 with the wafer, SW-ORC F2) brought the fork neck to **11.3 mm** from the closed CUR-HOT lid pan (rule 20).
Seat, heading −110°, entry, release depth and the 90 mm place retreat are unchanged. From slot 1 the pick exit now
**rises 10 mm** (to the slot 2 exit height) between 70 and 125 mm out, then lifts 50 mm: fork → CUR lid **20.6 mm**,
wafer → carrier **14.9 mm** (3). A straight exit cannot do it: ≤ 110 mm puts the wafer into the carrier top plate on
the lift (−0.8 mm), ≥ 115 mm brings the fork under 20 mm to the lid. Slots 2–5 unchanged; slot 5 now also passes
(F2 was an artifact of the ARM-INT neck allocation). SW-ORC `poses.WIO_PICK_RISE_AT`; ICD-03 §3.4. No hardware change.

![WIO-CAS slot 1 pick: straight 125 mm exit vs the raised exit](../04-build/img/retaught_wio_cas_slot1.png)

## 4. The carrier and the nest

### 4.1 Carrier (Fc = the paddle frame of slot 1)

| Part | Design |
|---|---|
| WIO-CAS-M01 shelf (× 5) | 2.0 mm 6061. Between the tines: \|x\| ≤ 38.5, front edge y −39 (root bar at y ≤ −44). Ears to the posts start at y 34.5, behind the tine tips (+28 + DR-03 + 2°). Ø5 H7 reamed post holes. R0.9 corners (DR-08) |
| WIO-CAS-B01 buttons (4 per shelf) | ESD PEEK Ø4, 0.5 proud. At r 48.5: front corners θ −45°/−135° (between the tines and in front of the root bar), back θ 65°/115° (under the wafer even with the flat 10° off) |
| WIO-CAS-B02 stops (2 per shelf) | ESD PEEK Ø3 at r 51.5 (face at r 50.0), θ 55°/125°. Top 1.0 above the seat, so a lifted wafer clears them by 1.0 |
| Posts | 2 × Ø5 h6 ground 303 rods at (±44, 40), behind the tine tips. Ø10 round spacers faced to 8.00 ± 0.02 set the pitch. M3 into the rod ends |
| WIO-CAS-M03/M04 plates | 6 mm 6061 bottom and top plates (r 54 disc + post and bar bosses). The bottom plate carries the 3 balls and sits 12 mm under slot 1 (ICD-03 ≥ 8). The top plate carries the handle |
| Retaining bar | Ø6 303 rod at (0, −55) in front of the wafers, from the top plate into a blind socket in the bottom plate. Printed knob with a magnet |
| Mass | 506 g empty, 554 g with 5 wafers (CAD; R09 ≤ 1 kg) |

### 4.2 Nest (WIO-CAS-P01, printed, R02)

* **Pedestal:** a printed PETG pedestal (90 × 90, hollow) brings the vee plane to deck + 157.
* **Kinematic seat:** 3 radial vees, each made of 2 hardened Ø4 dowels, take the 3 Ø7.94 balls of the bottom plate
  (a Maxwell coupling). This is DR-02 exact constraint (3-2-1 in function, R02).
* **Contact angle and loads:** contact normals 35.9° from vertical; 1.1 N per contact, Hertz p0 1.14 GPa; repeat ~1 µm
  (calcs D).
* **CG:** the loaded carrier CG sits 5.3 mm from the triangle centre (inradius 20).
* **Lead-ins:** 2 lead-in posts (inner face r 57, 45° chamfer) behind and beside the carrier. With the vees they
  capture the plate from ±5 mm (R10). No post points toward the rack or the prealigner; the first layout had one
  there and failed the neighbour checks (§5, §7).
* **Seated switch (CAS-C05):** a roller-lever snap switch under the bottom plate. It closes only with the plate on
  its balls. Input `din/wio_carrier_seated`.
* **Bar parking (CAS-P04 + C07):** a socket on the base plate at bench (72, 72) with a reed switch. The magnet is in
  the bar knob. Input `din/wio_bar_parked`.
* **ESD path (CAS-C06):** a spring contact from the bottom plate to the base plate, because the printed nest
  insulates (calcs G).

### 4.3 Wafer location for the first pick (R07; ARM-WEE Q6)

* **SOP:** load each wafer with its flat toward the stops (±10° by eye), then push it against both stops.
* **Location:** the 2 stops at ±35° from +Y form a vee on the round edge. They stay clear of the flat even when it is
  10° off (6° margin).
* **Wafer size (PM review round 1, Q5):** the design is for SEMI M1 100 ± 0.5 mm wafers. The 10 wafers already bought
  carry no diameter tolerance, and users will load standard wafers.
* **Seat shift:** through the 2-stop vee a wafer's centre moves by 1.22 × ΔR. For a 99.5 / 100.5 mm wafer that is
  **+0.306 / −0.305 mm** (calcs F).
* **Budget about the nominal pose (as first designed):** stops ±0.03, posts ±0.03 and the taught pose ±0.10, plus the
  0.305 size term, give **±0.47 mm** worst case against ±0.40. **This fails.**
* **No stop geometry fixes it:**
  * The size term is ΔR / cos α ≥ 0.25 for any stop angle α.
  * The only size-neutral reference, the wafer's front edge on the root side, lies inside the paddle sweep. A front
    stop pin at θ −40…−55°, r 51 overlaps the swept root bar or a tine by 0.2–0.5 mm.
* **Pad check (the constraint behind R07; calcs F):** every ARM-WEE pad land must stay at r ≥ 47 (ICD-03 §3.1) and
  every vacuum slot ≥ 0.3 mm inside the wafer edge. Picking at the nominal pose, a 100.5 mm wafer puts the root-pad
  land **0.065 mm inside r 47**, and a 99.5 mm wafer leaves the slot only 0.016 mm.
* **Design change: lot-diameter feed-forward.**
  * The run carries the lot diameter, from the supplier CoC or one wafer measured on the bench (±0.1 mm). It is a
    required `wafer_d_mm` in `POST /runs`.
  * SW-ORC moves every slot pick pose by seat_shift(R_lot).
  * The prealigner measures R on every wafer to ~1 µm (WIO-PAL pal_calcs B). SW-ORC stops the run if
    |R_meas − R_lot| > 0.1 mm.
  * With this, the centre error about the size-corrected pose is ±0.061 + ±0.16 = **±0.22 mm worst case** against
    ±0.40.
  * Every pad keeps **≥ 0.18 mm** (band) and **≥ 0.26 mm** (slot) for 99.5–100.5 mm wafers.
* **R07 is reworded accordingly** (`01-requirements/requirements.md`). The PM allowed this because the prealigner is
  downstream of every first pick: every carrier pick goes to WIO-PAL first (SW-ORC intake
  [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/), which also holds the feed-forward).
* **Remaining risk:** a wrong lot diameter. The prealigner cross-check stops the run after the first wafer. 05 tests
  the feed-forward with 99.5 mm and 100.5 mm gauge discs.
* **Returns:** a wafer returned by the arm is set down 3.0 mm short of the stops. Even with the full DR-03 errors
  (+1.5 mm in x and y) it clears the stop pins. Earlier sweeps used 0.75 mm and 2.0 mm; with those errors the wafer
  touched a pin, because an x error moves it toward one of the two angled stops (§5).
* **Unloading (SOP):** a returned wafer's front edge is at y −53, 1 mm inside the retaining-bar line. Before the bar
  goes back in, the operator pushes each wafer against its stops with the wand. The bar tip has a 1 mm chamfer.

## 5. Paddle clearance in the stack (R08; ICD-03 §3.3)

**ICD-03 §3.3 (≥ 8 mm proud inside the footprint)**, `cad/cas_cad_output.txt` I:

| Slot | Highest structure in the paddle footprint below the seat |
|---|---|
| 1 | bottom plate, 12.0 mm under the seat |
| 2–5 | the wafer of the slot below, 9.45 mm under the seat; the shelves are outside the footprint |

**CAD sweep (cas_cad.py H).** The designed ARM-WEE fork (paddle, 3 pads, film from `ARM-WEE_handoff.step`) and the
carried wafer are moved along the pick and place sequences of slots 1, 3 and 5:

* **Steps:** 6 mm along the 90 mm path and every height change at the seat.
* **Error cases:** nominal, plus the 4 DR-03 corners (±1.5 mm in x and in y, ±2° yaw with the same sign as the x error).
* **Method:** every frame is screened with surface samples (0.5 mm) and a KD-tree. The worst frame is then measured
  exactly with BRepExtrema.

| Sequence (slots 1, 3, 5 are identical) | Nominal | Worst with DR-03 errors | Where (nearest body) |
|---|---|---|---|
| pick: entry under the wafer at Z_s − 3, rise, hover, exit 90 mm | 1.06 mm | 1.00 mm (dx ±1.5, dy +1.5) | lifted wafer at hover over the stop-pin tops (designed 1.0 mm) |
| place: entry at hover with the wafer, set down 3 mm short of the stops, release, exit | 1.00 mm | **0.51 mm exact** (BRepExtrema; sampled 0.55) at dx −1.5, dy +1.5, yaw −2 | carried wafer 1 mm above its own buttons; with the errors, to the stop pin |

* **No contact in any frame, with or without the errors**; the fork itself is never the nearest body, so every fork
  clearance is larger than the table values.
* **R08 met:** > 0 with the errors, ≥ 1.0 nominal.
* **Two earlier sweeps failed and changed the design:**
  * a 0.75 mm, then a 2.0 mm set-down back-off let a returned wafer touch a stop pin with the errors (now 3.0 mm);
  * the first nest had a lead-in post toward the prealigner and the rack (removed, §4.2).
* Output: `cad/cas_cad_output.txt` H and `cad/cad_report.json`.

**SEMI M1 wafer sizes (PM review round 1, Q5):** `cas_cad.py --dia 99.5 / 100.5`, slots 1 and 5, same DR-03 corners.
These runs are conservative: they leave out the feed-forward. Every seated wafer sits against the stops with its size
shift, and a picked wafer rides on the paddle with that offset.

| Wafer | Nominal | Worst with DR-03 errors (exact) | Where |
|---|---|---|---|
| 99.5 mm (shift +0.306) | 1.00 mm | **0.73 mm** | the wafer to be placed, over a stop pin at set-down |
| 100.0 mm | 1.00 mm | 0.51 mm | as above |
| 100.5 mm (shift −0.305) | 1.00 mm | **0.33 mm** | as above |

* No contact at either size. Outputs: `cad/cas_cad_output_d99.5.txt`, `cad/cas_cad_output_d100.5.txt`,
  `cad/cad_report_d*.json`.

![Place in slot 3: entry at hover, set down, release, 90 mm retreat](img/handoff_place.gif)

![Slot 3 entry frame (s = 0.09): top, iso, iso-left and front views](img/handoff_entry_views.png)

*Slot 3 entry frame (s = 0.09).* In the iso view of the GIF the near post (Fc (−44, 40), bench (158, 67)) overlaps
the incoming wafer in projection only. The top view shows both posts on the stop side, behind the tine tips. The
exact distance at this frame is 2.00 mm (to the slot's own buttons, 2 mm below the wafer). Along the whole entry the
wafer stays ≥ 2.0 mm from every part until it stops 1.04 mm above the stop-pin tops.

## 6. Mapping, presence and interlocks (R03, R11)

* **Slot list:** SW-ORC gets the slot list from `POST /runs {cassette_slots: [...]}` (ICD-06 §6.5). It keeps the
  state of each slot for the whole run.
* **Touch check (proposed for R03):** before the first pick from a slot, the fork enters at Z_s − 3, rises to Z_s with
  the paddle vacuum on, and S5 (ARM-WEE) reads it.
  * Vacuum within 50 ms means the wafer is present. No vacuum means the slot is empty: the fork lowers, retreats and
    SW-ORC flags the slot.
  * The check costs ~6 s per slot (5 slots: 30 s) and needs no hardware.
  * "Cross-slotted" cannot happen: each wafer lies on its own shelf with stops, 10 mm from the next (R03's failure
    modes are covered by the geometry).
  * A double-stacked wafer is not detected. This is an **accepted limitation** (PM round 1, Q3): each shelf holds one
    wafer, and the SOP plus the operator's visual check at loading cover it.
* **Interlocks (R11):**
  * `din/wio_carrier_seated` (switch) and `din/wio_bar_parked` (reed) are 24 V inputs on ELC-IOB (expansion board,
    ELC-IOB-R09). They are new ICD-06 paths (Q9).
  * SW-ORC sends the arm into WIO-CAS only when both are true. A carrier knocked off its seat or a bar left in place
    stops the run before the arm enters.
  * These are process interlocks, not safety functions. The operator is protected by the guard-locked doors.

## 7. Arm reach and clearance (R05, R06; `calcs/wio_arm_check.py`)

**Model.** The ARM-WEE check head is imported unchanged:

* the ARM-INT URDF, the 200 mm riser and the study rules;
* the FRM-ENC scene with CUR-HOT, CTS-SPN, WET-EXH, the rack slots and the real walls;
* the ARM-ATC master and the designed fork with the wafer as point bodies.

ARM-INT's placeholder WIO boxes are replaced by bodies sliced from this design's CAD: per z band, the xy outline of
the real parts (carrier with 5 wafers, nest, base plate, prealigner) is tiled into 5 mm strips. Paths are walked in
3 mm steps with continuous IK.

![Clearance and joint margin along the WIO paths](img/arm_path_clearance.png)

| Path (designed fork + wafer, 3 mm steps) | Score | Worst point | Joint margin | Result |
|---|---|---|---|---|
| Slot 1, z 180, heading −110, retreat 90, lift 50 | **0.12** | 22.5 mm to the CUR lid at the end of the retreat | 16.4° | pass |
| Slot 2, z 190 | 0.20 | 36.0 mm to the walls (front) | 24.8° | pass |
| Slot 3, z 200 | 0.20 | 36.0 mm to the walls | 24.7° | pass |
| Slot 4, z 210 | 0.20 | 36.0 mm to the walls | 24.8° | pass |
| Slot 5, z 220 | 0.20 | 36.0 mm to the walls | 25.0° | pass |
| Slots 1–5 at heading −105 | 0.10–0.21 | 22.0 mm to the CUR lid (slot 1) | ≥ 23.2° | pass (spare heading) |
| Slots 1–5 at heading −115 | −0.04…−0.00 | joint margin 9.6–10.0° | | FAIL |
| **Neighbours with the WIO bodies (N):** CUR hotplate design path | 0.56 | 31.2 mm to the rack | 34.7° | pass |
| Rack slot 5: couple + lift with the hanging fork (ARM-WEE K) | 0.12 | 22.3 mm to the WIO-CAS carrier | 31.1° | pass |
| Hanging fork in rack slot 5 (static) | | 23.1 mm to the nearest WIO body | | pass (≥ 20) |

Arm links to the carrier (own station) stay ≥ 91 mm. The rule ≥ 10 is met everywhere.
The ARM-INT allocation of y 80 fails here (ARM-WEE V: the wafer reaches the front wall), as does a 110 mm retreat at
z 160. The raised seats and the 90 mm retreat are the change to R05 (Q4).

## 8. Requirement by requirement

| Req | How it is met | Status |
|---|---|---|
| WIO-CAS-R01 cassette | Not met as written: a standard PP cassette cannot be served by the DR-04 fork (calcs A). A 5-slot fork-compatible carrier replaces it (§2) | approved (PM round 1, Q1); plan.md change in PGM-REQ MCORE-209 |
| WIO-CAS-R02 nest + seated detection | printed PETG nest with 3 ball/vee pairs (exact constraint) and a seated switch (§4.2) | met; T in 05 |
| WIO-CAS-R03 mapping | slot list + touch check with S5 (§6); cross-slotting is impossible by geometry; a double wafer is not detected (accepted limitation) | approved (PM round 1, Q3); plan.md change in PGM-REQ MCORE-209 |
| WIO-CAS-R04 access | carrier 60–179 mm behind the front inner face, through the 456 mm door, arm parked (ADR-0019) | met; I |
| WIO-CAS-R05 arm clearance | seats raised 20 mm (z 180 vs 160) and a 90 mm retreat; every slot ≥ 22.5 mm from other stations along the whole path (§7) | met; retreat change approved (PM round 1, Q4) |
| WIO-CAS-R06 hand-off pose | §3; `placements.yaml` `handoffs:` updated | met; A |
| WIO-CAS-R07 first-pick location | stops + SOP + lot-diameter feed-forward. Size-corrected pose ±0.22 worst vs ±0.40; pads ≥ 0.18 mm band and ≥ 0.26 mm slot for 99.5–100.5 mm wafers (calcs F, §4.3) | met as reworded (PM round 1, Q5); T in 05 with 99.5 / 100.5 gauge discs |
| WIO-CAS-R08 paddle clearance | ≥ 9.45 mm proud; CAD sweep §5 | met; A |
| WIO-CAS-R09 envelope and mass | ≥ 30 mm from the walls (30.4 front); mass 1.24 kg WIO-CAS + 1.03 kg WIO-PAL = 2.27 ≤ 5 kg; carrier 0.55 kg; zone and height exceed ICD-01 | met; zone change approved (PM round 1, Q2), PGM-REQ MCORE-209 |
| WIO-CAS-R10 operator loading | kinematic nest with ±5 mm capture, retaining bar, parking socket (§4.2) | met; D in 05 |
| WIO-CAS-R11 interlock inputs | 2 × 24 V inputs to ELC-IOB, SW-ORC gating (§6) | met; T |
| WIO-CAS-R12 contact and cleanliness | ESD PEEK buttons and stops only; no sliding contact in the arm sequences (set down 3.0 mm short of the stops); ESD path via CAS-C06 | met; I |
| WIO-CAS-R13 safety (61010-1) | no live parts > 24 V, no moving parts, stable to 36° (tilt test 10°), edges broken; a displaced carrier is detected (calcs D, G) | met; A |
| WIO-CAS-R14 cost and route | $94 vs $60 (§10); Carvera and AD5M | over allocation; accepted by the owner for rev 1 (Q11) |

## 9. Safety and compliance (IEC/UL 61010-1) and thin margins

* **cl. 6 (electrical):** only two 24 V signal inputs, DR-10. The carrier aluminium is bonded to the base plate and
  the deck (PE) through CAS-C06.
* **cl. 7 (mechanical):** no moving part and no stored energy. The carrier stays seated on the nest up to a 36° tilt
  (the 10° stability test passes). Edges are broken 0.3 mm. The handle is printed PETG.
* **cl. 8 (strength):** the carrier is behind the guard-locked doors and is not part of the enclosure (FRM-ENC carries
  the 30 N / 5 J tests).
  * A 5 N press on a shelf: 0.23 mm, factor 36 on yield.
  * A 40 N paddle crash: 1.86 mm, factor 4.5 (calcs E).
* **cl. 9 (fire):** the PETG nest is > 300 mm from the hotplate. There is no heat source in WIO-CAS.
* **Thin margins (flagged):**
  * R07 pad band: 0.18 mm (land) and 0.26 mm (slot) with the feed-forward. Without it, a 100.5 mm wafer fails by
    0.065 mm, so a wrong lot diameter is caught by the prealigner cross-check.
  * Sweep at 100.5 mm: 0.33 mm exact (place set-down over a stop pin, §5).
  * Slot 1 path: 22.5 mm to the CUR lid (rule 20) and joint margin 16.4°.
  * The bottom plate is 30.4 mm from the front inner face (rule 30).
  * The vee contact stress is 1.14 GPa (hardened pins and balls needed; calcs D).

## 10. Carvera-milled parts (AGENTS.md 3b) and cost

| Part | Stock | Setups | Critical tolerance vs Carvera | Est. time |
|---|---|---|---|---|
| CAS-M01 shelf × 5 | 6061 2.0 mm sheet | 3 (2 shelves per setup, tabs) | Ø5 H7 post holes: drilled Ø4.8, **hand-reamed** (H7 is tighter than the Carvera holds; fallback per AGENTS.md 3b); flatness from the sheet | 3.7 h |
| CAS-M02 spacers × 12 | 6061 9.5 mm plate | 1 | length 8.00 ± 0.02: faced in one setup, then checked with a micrometer (fallback: lap on glass) | 2.9 h |
| CAS-M03 / M04 plates | 6061 6.35 mm | 2 each | Ø5 H7 sockets reamed; ball pockets ±0.02 | 3.8 + 3.8 h |
| CAS-M06 WIO base plate | 6061 9.5 mm, 260 × 100 | 2 | pads coplanar ≤ 0.05; L1/L2 Ø8 H7 reamed (ICD-01) | 4.8 h |
| CAS-B01 / B02 buttons, stops | ESD PEEK Ø6 rod | 1 | buttons faced as a set after pressing (0.50 ± 0.02 proud) | 3.7 + 2.0 h |

The nest, handle, knob and parking boss are printed (plan.md 5.1 cost rule: not metrology loop, not hot, not wetted).
The post rods are bought ground rods; turning them is not a Carvera job. Machine time is from `00-program/bom/calcs/carvera_rev1.py` (model M1–M6, ±50 %): WIO-CAS 24.7 h + WIO-PAL 14.8 h = **+39.5 h in queue P5**; the queue goes 285.2 → 324.7 h and still meets M3 (done 2027-03-12 vs 2027-03-21, `carvera_rev1_results.md`).

**Cost: BOM $94 vs allocation $60 (`00-program/bom/cost-allocations.md`), $34 over.**

* **Price basis:** stock allowances CAS-STK $40 and CAS-PK $12 (UNVERIFIED). Every COTS line is an ESTIMATE without a
  listing read.
* **Levers:**
  * 6061 from PRS/ATC/WEE offcuts (−$25 to −$40).
  * ESD PEEK from the ARM-WEE WEE-PK offcut (−$12).
  * Plain M3 into tapped rods instead of the Misumi rods: no, because the rods give R07.

**Owner decision Q11: accepted for rev 1.** The levers are listed as MV-study candidates in `cost-allocations.md`.

## 11. Dependencies and intakes

* Intake [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/) (WIO seats and centring): implemented here (`implemented_by`).
* Intake [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/) (WIO retreats vs the CUR lid): implemented with the raised seats and a 90 / 70 mm retreat.
* ARM-INT intake [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/): the WIO paths to teach are in `placements.yaml` `handoffs:` and §7.
* PGM-REQ (separate PR, PM review): ICD-01 WIO zone and height (Q2); plan.md 6.3.1 R01/R03/R05 (Q1, Q3, Q4); ICD-03 §3.3/3.5 carrier row; ICD-06 `din/` paths (Q9).

## 12. Open questions and decisions

**PM review round 1 (PR #66, 2026-12-14):**

* Q1–Q4 and Q6–Q10 are approved as recommended.
* Q3 limitation recorded: there is no double-wafer detection, since each shelf holds one wafer.
* Q5 is handled as above.
* Q11 is accepted by the owner for rev 1, with the levers going into the MV study (`cost-allocations.md`).

Intakes filed:

* PGM-REQ [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/)
* SW-ORC [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/): routing, first pick to WIO-PAL, CUR lid closed during WIO moves, lot-diameter feed-forward, touch check, interlocks
* ELC-MCB [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)

| # | Question | Recommendation |
|---|---|---|
| Q1 | R01 asks for a standard 25-slot PP cassette, which the 86 mm fork cannot serve (calcs A). Replace it? | **Yes: R01 → "fork-compatible 5-slot carrier (ICD-03 seats, 10 mm pitch), hand-loaded on the bench"**. (b) A second narrow fork tool is the fallback if standard-cassette loading becomes a customer need (v1.1) |
| Q2 | The carrier reaches bench y 179 and deck + 254 (ICD-01 WIO zone: y ≤ 150, height ≤ 200) | **Extend the WIO zone to y ≤ 185 for x ≤ 200 and the height to ≤ 260 inside the carrier footprint**. The area x < 155, y 150–185 is unassigned; the rack and CUR paths keep ≥ 22 mm (§7) |
| Q3 | R03 "reflective sensor swept by the arm": no such sensor exists on the fork | **Accept the touch check with S5 + the run's slot list** (zero hardware). Alternative: a reflective micro-sensor in each shelf with pogo contacts in the nest (+$35) |
| Q4 | R05 names a 110 mm retreat (or seats raised 20 mm) | **Raised seats (z 180–220) and a 90 mm retreat**: 110 at z 160 fails (ARM-WEE V); 90 clears the stack by 8.6 mm |
| Q5 | Wafer diameter tolerance | **PM round 1: not accepted.** Design to SEMI M1 100 ± 0.5. Done: lot-diameter feed-forward, R07 reworded, sweeps at 99.5 and 100.5 mm pass (§4.3, §5) |
| Q9 | New ICD-06 paths | `din/wio_carrier_seated`, `din/wio_bar_parked` (WIO-CAS); `align/run`, `align/state` (WIO-PAL) |
| Q11 (owner, cost) | WIO-CAS $94 vs $60 (+$34); WIO-PAL $192 vs $140 (+$52) | **Owner: accepted for rev 1**; the levers are MV-study candidates (`cost-allocations.md`: offcut stock, S6 into the ELC-IOB budget) |
