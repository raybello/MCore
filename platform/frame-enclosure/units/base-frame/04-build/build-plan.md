# FRM-BAS + FRM-ENC · Build plan · assembly kit 1 (Ottawa)

## Review revision · 25 December 2026

**Use the [frame build guide](../../enclosure/04-build/frame-guide.md) for this revision.** Reason recorded as “owner decision, 2026-12-25: no 4040, 2020 only”. Use the [qualification record](../../base-frame/04-build/calcs/qualification.md) for section acceptance, key fits, loading and the build-stage tests.

R01 and ICD-10 §10.2 now specify 2020 throughout. R04 uses twelve shimmed through-bolted feet. R10 is unchanged. R12 transfers 2 kg to the cage and retains 32 kg. P04 has a 9 mm sole with fitted bush and a 12 mm window. Use 6 mm keyed angles, through-bolt the pedestal and seat on the twelve S18 inserts. The owner cost question is whether paired deck quotes can recover the CA$267.21 increase over the first 2020 base. See the [load cases and release conditions](../04-build/calcs/retrofit.md). BOM CA$1,684.01 vs rounded current allocation CA$1,684.20 (cost-allocations.md), including replacement value for ten bars on hand.

### Carvera-milled parts for this revision

Mill twelve P04 shoes from 21 × 21 × 30.5 mm aluminium blanks in four setups, ±0.05 mm against nominal machine capability ±0.005 mm. Allow 13.20 h for the batch. Inspect after re-registration. Order the oversize deck from the revised drawings.

## Earlier design record

The original frame sections, deck files, support hardware, pocket drawings and prices below are historical. Do not cut from them.

Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS),
[MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC). Date 2026-12-14, agent:claude-frm-bas.
Owner goal (2026-12-14): build the frame and the enclosure now, in Ottawa, while the stations are still settling.
FRM-ENC's own build plan (`../../enclosure/04-build/build-plan.md`) points here: the two units are built as one kit.

What is in this folder:

| Path | What |
|---|---|
| `sendcutsend/deck_rev_b.py` → `deck_plate_{1,2}.dxf`, `_tapped.dxf`, `deck_layout_rev_b.{png,dxf}`, `deck_rev_b_report.md` | **the deck cut files to send** (rev B, section 1.2) and their checks |
| `calcs/prs_recheck.py` → `prs_recheck.md` | R10 re-run with the PRS at (790, 640) on its 3 pucks (MCORE-137) |
| `mill/make_jigs.py` → `BAS-J01/J02.step`, `ENC-G01.step` | Carvera jobs of kit 1 (section 5) |
| `cad/render_steps.py` → `img/kit1_*.png` (+ FRM-ENC `04-build/img/kit1_*.png`) | the step renders (section 4) |
| `00-program/bom/frame-enclosure-canada.md` (from `00-program/bom/calcs/frame_enclosure_canada.py`) | Canada sourcing list, kit 1 / kit 2 buy lists and totals |

## 1. Freeze: every open item that touches building the frame and enclosure

Verdicts: **CLOSED** (by design here, with the calc), **NON-BLOCKING** (with the reason), **OWNER** (only the
owner can do it: the orders in section 3). Nothing else needs the owner.

### 1.1 Items

| # | Item (source) | Verdict | How / why |
|---|---|---|---|
| F01 | PRS axis moved to (790, 640) on pucks (660, 520), (920, 520), (790, 780): re-run C4c ([MCORE-137](https://plane.raybello.com/voltpak/browse/MCORE-137/)) | **CLOSED** | `calcs/prs_recheck.md`: removal change **0.161 mm** pinned (was 0.297 with the old 4-point model), **0.231 mm** with the CG anywhere ±25 mm; R10 ≤ 0.30 PASS. The PRS may now weigh 45.1 kg before R10 (entry condition 4 margin 0.36 → 10.3 kg). Frame unchanged. |
| F02 | PRS pass-through (680, 500) vs the station (MCORE-137) | **CLOSED** | it sat under the PRS cone seat (660, 520). Rev B moves it to **(675, 340)**: front-left of the PRS zone, off the tray (y ≥ 477), 15.0 mm from the ymem_750 face (R09 ≥ 15), no seat within 35 mm (`deck_rev_b_report.md`). |
| F03 | RCK zone now x 155–395, y 185–435; its pass-through (125, 200) is outside it (MCORE-137) | **CLOSED** | kept at (125, 200): the old RCK corner (x < 155, y 150–300) is free deck next to the new zone, while the new zone is full of cradles (ICD-01 §1.3 slots) and the ymem_250 flange. 45 mm from the side rail. |
| F04 | CUR zone loses the corner x 155–260, y 300–435 (MCORE-137) | **CLOSED** | zones redrawn in rev B (drawing only). The CUR pass-through moves from (125, 325), which the CUR base plate does not cover, to **(160, 525)** under the CUR-HOT base-plate harness opening x 130–190, y 513–538 (`cur_cad.py`): check PASS. |
| F05 | **Deck grid origin (found in this freeze)** | **CLOSED** | the 02-design DXFs put the M6 grid on multiples of 25 mm; ICD-01 §1.2 and every merged station base plate use **x, y = 12.5 + 25 i**. Rev A would have missed every station hole by 12.5 mm (CTS-SPN 0/5, CUR-HOT 0/5 holes present). Rev B: 5/5 and 5/5; 978 grid holes, 1 014 M6 positions to tap if all are tapped. |
| F06 | Hold-downs under grid holes (found) | **CLOSED** | rev A hold-down (210, 537.5) was 2.5 mm from the CUR clamp hole (212.5, 537.5), so a station hole was lost under a hold-down screw. Rev B puts the hold-down rows at y 100 / 300 / 525 / 750 and the arm-member ones at x 350 / 625: every hold-down sits between grid rows, no grid hole is lost (min web 7.75 mm). Same P07 bracket, slid along the slot. 36 hold-downs kept. |
| F07 | CTS Ø40 exhaust pass-through at (515, 778) (ICD-01 §1.6, "FRM-BAS cuts it") | **NON-BLOCKING** | as specified it straddles the plate seam and sits over the ymem_500 member (x 480–520): a hose cannot pass. Not cut by SendCutSend; **hole-sawn (Ø40 bi-metal) at CTS install** at the position CTS-SPN confirms (proposal: (560, 770), 20 mm clear of the seam member and the back rail). Intake raised to CTS-SPN/PGM-REQ. The frame and the rest of the deck do not depend on it. |
| F08 | Deck tapping: cut-only Ø5.0 vs SendCutSend-tapped ([MCORE-130](https://plane.raybello.com/voltpak/browse/MCORE-130/), 03-review D1) | **OWNER** (rule exists) | the decision rule is set (tap at SendCutSend only if it adds < ≈ US$250). Rev B gives both variants; the owner prices both in one SendCutSend cart and orders one. Nothing in the assembly changes: hand tapping uses jig BAS-J02. |
| F09 | Leg and foot part numbers (bom C04, C13, review entry condition 2) | **CLOSED** | legs: 4 × 110 mm of the 4040 (cut list). Foot: Elesa makes the LS.A-40-8.5 only with M8/M10/M12 studs (LS.A datasheet), so the "Elesa M6 stem" does not exist and M8 breaks DR-09. Chosen **Ganter GN 343.2-25-M6-63-KR** (steel, M6 × 63 stud, Ø25 base, rubber pad): static load **7.5 kN = 765 kg** ≥ 150 kg (R04), factor 14.4 on the worst foot (53.2 kg, C9); nominal pad-to-bracket height kept at 25 mm by the stud setting, so C2 (139.8 mm under-deck) is unchanged. Deviation BD-04. |
| F10 | Bracket choice BAS-2 | **CLOSED** (03-review D6) | P07 bent 5052, 23.0 g, SendCutSend. Cast 4040 brackets (sold locally) would add ~2 kg and break R12 (≤ 34 kg); not used. |
| F11 | Pass-throughs of the undesigned stations (WIO, FDR, ARM; ICD-01 §1.6) | **NON-BLOCKING** | the 8 zone pass-throughs are cut now; a station that needs a different opening gets a Ø40 hole-sawn one at install and the unused one a blank TPU cover. FDR moved (680 → 675, 250): rev A was 10 mm from the ymem_750 face, R09 wants 15. |
| F12 | Station placements still moving | **NON-BLOCKING** | members, legs and the deck grid do not depend on where stations sit (fixed 25 mm grid, ICD-01); R10 now has 10 kg of PRS margin (F01). |
| F13 | ICD-10 values ([MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)) | **CLOSED** + one change | as-designed values are in ICD-10 (change log 2026-12-14). One build change: band bolts **M5 × 30 ISO 7380** instead of M6 (F16); ICD-10 §10.2 update requested from PGM-REQ (intake). |
| F14 | FRM-ENC Q4: wet-door sensor risk time | **NON-BLOCKING** | the part is decided (Pilz PSEN ma1.4p-59, passive reed); its risk time comes from the operating manual at order and IT-03 measures it. The switch mounts concealed in the jamb slot after the door is hung (kit 2). |
| F15 | FRM-ENC Q7: UL 94 rating of the 6 mm two-wall | **NON-BLOCKING** (purchase condition) | the PM rule stands: buy only a grade with a UL 94 rating at 6 mm in writing (Laird Plastics Ottawa is a SABIC/Palram dealer; the SABIC Thermoclear brochure claims UL 94 without a class; Palram lists ASTM D-635 CC-1 only for Sunlite FR). No document → PM fallback (solid PC roof or FR-core ACM). It gates only the two-wall purchase (step E3), not the frame, cage or doors. |
| F16 | FRM-ENC P8: M6 button head (dk 10.5) in the 2020 slot-6 cavity, UNVERIFIED | **CLOSED** | **M5 × 30 ISO 7380 A2** (dk 9.5, k 2.75) into **M5 slot-8 T-nuts**: fits every slot-6 2020 channel; DR-09 (M2–M6) met; load is 26 kg on 38 bolts. Length: 2020 below the channel floor ≈ 14 + gasket 3 + deck 6.35 = 23.4 mm → 6.6 mm into the T-nut. Deviation BD-03. |
| F17 | FRM-ENC P11: PSENmlock mini variant, power-loss behaviour, release | **NON-BLOCKING** | kit 2; the header holes are drilled at install from the delivered part; the 119.5 × 40 × 20 envelope stays reserved (49 mm arm margin). |
| F18 | FRM-ENC P5: HDPE seal frame 10 mm from the CUR housing | **NON-BLOCKING** | CUR-HOT confirms its outer skin ≤ 60 °C there; the fallback is a 5052 strip added on the frame. |
| F19 | ELC-PWR S2 e-stop box (y 470–530) and B18 detector ([PR #57](https://github.com/raybello/MCore/pull/57)) | **NON-BLOCKING** | the left-panel notch and the roof holes are cut in the two-wall at install (knife / step drill). |
| F20 | [MCORE-171](https://plane.raybello.com/voltpak/browse/MCORE-171/): T1/T2 clips on the PRS tray | **NON-BLOCKING** | sensors are kit 2 and clip onto the PRS tray, not onto the frame or enclosure. |
| F21 | Plate flatness and laser position tolerance (R03, R08, UNVERIFIED) | **NON-BLOCKING** | measured on receipt (ORD-017 receipt checks); shims C14 take out local errors. |
| F22 | B601-DM M4 screw thread (R11, UNVERIFIED) | **NON-BLOCKING** | pedestal holes are Ø4.5 clearance; the screw is picked when the arm arrives. |
| F23 | Vacuum-pump mounts C15 (R15) | **NON-BLOCKING** | the pump stands on the bench; mounts are bought with the pump. |
| F24 | Under-deck heights (MCORE-75) | **CLOSED** (03-review D3) | 139.8 / 129.8 mm; zones ≤ 125 mm. |
| F25 | Cost against allocation | reported | kit 1 + kit 2 = CA$5,975 = US$4,268 vs FRM-BAS + FRM-ENC allocations US$3,629: **over by US$639**, mostly the guard-lock reseller price (US$563 vs the GBP 267.89 Pilz listing used in the design) and retail 1 m bars. Lever: a Pilz Canada quote (−US$450 if it matches the eshop price) and Misumi cut lengths. Question for the owner on Plane with the kit-2 order, not a blocker for kit 1. |

**Owner question (one):** none blocks the build beyond placing the kit-1 orders of section 3 (five `[YOU]` items in
Plane). The cost note F25 is raised with the kit-2 Pilz order.

### 1.2 Deck rev B (the files to send)

![Deck rev B](sendcutsend/deck_layout_rev_b.png)

*Rev B top view: grid at 12.5 + 25 i (ICD-01 §1.2), hold-downs (orange) between grid rows, PRS pass-through at
(675, 340), CUR at (160, 525), FDR at (675, 250). Checks in `sendcutsend/deck_rev_b_report.md`.*

## 2. Interfaces that must not change after the frame is built

Checked against every merged unit design (CTS-SPN, CUR-HOT, WET-EXH, PRS-MFR family, ARM-INT, ARM-ATC, ELC-PWR,
ELC-MCB) and the cell assembly (`python3 tools/assemble_cell.py` on this branch: 16/29 units from CAD, **no warning
involves FRM-BAS or FRM-ENC**; the 2 warnings are ARM-INT with the undesigned rack and tool envelopes).

| Interface | Frozen value (bench frame, mm) | Later units are constrained to |
|---|---|---|
| Deck top | z **186.18** nominal (196.18 feet fully up) | station heights from here (ICD-01 §1.3) |
| Deck grid | M6 at **x, y = 12.5 + 25 i**, usable x 62.5–937.5, y 62.5–787.5; Ø5.0 cut, tapped by hand where used (or SendCutSend-tapped Ø5.16, F08); holes over a member are blind (6.35 mm of thread) | type P/K/R feet on grid holes only (ICD-01 §1.4); station screws ≤ base plate + 6 mm where a hole sits over a member; preload ≤ 2.5 kN (≈ 3 N·m, C6) |
| Band | 40 mm on all four edges, **38 Ø6.6** at 20 mm inset (x 100…900, y 100…700 + corners); no station hardware | the cage only (ICD-10 §10.2) |
| Member lines (under the deck) | X = 20, 250, 500, 750, 865, 980; Y = 20, 830; Y = 400 between X 250 and 750 | station feet within 60 mm of a member line for < 0.1 mm settle (C5); seam at x = 500: stations straddling it use a slotted hole (C7) |
| Hold-downs | 36 at x = member ± 40, y 100 / 300 / 525 / 750, arm members x 350 / 625, y 360 / 440 | these 36 positions are not grid holes |
| Pass-throughs | 80 × 40 obround: WET (150, 575), CTS (400, 675), PRS (675, 340), CUR (160, 525), RCK (125, 200), WIO (150, 100), FDR (675, 250), ARM (350, 580) | harness and tubes through these; anything else is a Ø40 hole-sawn at install (F07, F11) |
| Arm pedestal | centre (480, 400), 4 × Ø4.5 on a 64 mm square, top z 192.53; keep-out r 100 | ARM-INT riser pattern |
| Legs, feet | legs under the rails at x 250 / 750, y 20 / 830; feet inside the 1000 × 850 outline | under-deck equipment clear of the legs and foot brackets (x 230–330 at the front and back rails) |
| Under-deck | clear 139.8 nominal / 129.8 feet down; WASTE x 25–325, y 560–805; VAC PUMP x 345–485, y 600–800; AIR x 800–975, y 620–820; ≤ 125 high | ELC, WET-EXH cabinet, pump, air group inside these heights (R16) |
| Enclosure inner faces | **x 30 / 970, y 30 / 820**, roof underside z 980 (793.8 above the deck) | stations ≥ 30 mm inside (ICD-01 §1.5; approved deviations CTS 5 mm back, CUR ≥ 4 mm left); arm ≥ 30 mm (calc R: 48.4) |
| Cage posts | corners; front centre x 490–510; back x 630–650; wet jambs y 532–552 and 808–828 | nothing mounted through these planes |
| Door openings | front: 2 × 456 wide × 747 high (frames x 32–488 and 512–968, z 211–958), outward to 105°; wet door y 542–818, deck + 155…410, hinged at y 820 | front stations reachable within ≈ 650 mm of the front plane; door swing area in front of the bench kept free (install guide) |
| Sealing faces | band gasket under the cage bottom rails (z 186.2–189.2); wet sealing face **x = 40** (HDPE, y 532–828, deck…deck + 420, aperture y 572–788, deck + 20…380) | WET-EXH collar gasket on x = 40 |
| Wet-side openings | Ø112 at (y 730, z 271.2), 2 × Ø22 at (y 600 / 630, deck + 40), grille y 580–780, deck + 200…380; skirt: cabinet door y 564–801, Ø52 at (y 780, z 100) | WET-EXH duct, aqueous lines, cabinet |
| Roof | FFU opening x 637.5–942.5, y 422.5–727.5 on 4 cross rails; CUR canopy x 60–220, y 420–550 from deck + 640; Ø100 vent (140, 485) | PRS top ≤ deck + 720 (PRS-OPT top at 875 bench: 85 mm under the filter); arm transit ≥ 20 mm from the canopy |
| Envelope | x 0.5–996, y 0.5–846, top 1082 (1092 feet up) ≤ 1100 | nothing above 1100 or outside the outline except the declared ICD-10 §10.1 protrusions |

## 3. Kit 1 · buy list (CAD, before 13 % HST)

Full table with every alternative, link, basis and substitution: `00-program/bom/frame-enclosure-canada.md`.

| Order (one `[YOU]` item each) | What | CA$ |
|---|---|---|
| K1-SCS · SendCutSend (ships to Ottawa, duties collected) | deck rev B × 2, pedestal + 4 foot brackets, 76 × P07, 5 solid PC panels, HDPE wet seal frame, shipping | 1,598.80 |
| K1-EXT · 3D Printing Canada + Spool3D | 8 × 1 m 4040 slot 8, 21 × 1 m 2020 slot 6, shipping | 718.56 |
| K1-AMZ · Amazon.ca + Bearings Canada | T-nuts (M6 slot 8, M5 slot 8), 60 2020 corner sets, A2 screws, rivnuts, 6 hinges, catches, shims, PETG + TPU | 350.00 |
| K1-OTT · Ottawa run (Home Depot, Canadian Tire, Metal Supermarkets, Laird Plastics) | foil tape, EPDM foam tape × 5, 2 × 8 ft 3/4 in tube, 2 sheets 6 mm two-wall with UL 94 document, U-profile | 475.93 |
| K1-FEET · Elesa Canada (Ganter) | 4 × GN 343.2-25-M6-63-KR + shipping | 120.00 |
| **Kit 1 total** | | **3,263.29** (3,687.52 with HST) |

LISTING lines: CA$868.09 of it; the rest is ESTIMATE until the cart or quote. Tools the owner may not have
(tap, transfer punches, rivnut tool, torque driver, straightedge, level, mitre-saw blade, hole saw): ≤ CA$405.
Kit 2 (FFU, guard locks, door sensor, sensors, LEDs, film): CA$2,711.88, ordered when ELC-PWR wiring is ready.

## 4. Assembly order (owner, with renders)

Torques: M6 into slot-8 T-nuts **1.8 N·m** for the pedestal (C6), 4–5 N·m for the P07 joints (ASSUMPTION, check the
T-nut maker's figure); M6 into deck taps ≤ 3 N·m (C6); M5 band bolts 2.5 N·m (ASSUMPTION). Orange = new in the step.

**Before you start (day 0):** check every cut length against the cut list (±0.5 mm), deburr, and weigh 5 P07
brackets (≤ 25 g, ORD-017 receipt). Lay the deck plates on the bench, measure 4 grid pitches against the datum
mark and the flatness (R03/R08 receipt checks). Tap the 36 hold-down holes now with BAS-J02 (plates off the frame,
cutting fluid, chips blown out), and any station holes already known (CTS-SPN, CUR-HOT, section 2 list). Apply the
foil tape (Nashua 322) to the **underside** along the hole rows (≈ 30 m), not over the hold-downs.

**Cutting (mitre saw, non-ferrous blade, stop block per length):** 4040: 6 × 770, 2 × 210, 4 × 110 from the 1 m bars
(2 bars stay 1000; legs from one setup so all four are equal). 2020: 4 × 980, 6 × 790, 8 × 750.8, 2 × 305, 2 × 256,
1 × 600. Tube: per door 2 × 456 and 2 × 706.8 (45° mitres).

| Step | Do | Check | Tools |
|---|---|---|---|
| F1 | Perimeter ring **upside down on the flattest surface you have** (the deck plates laid on the bench work): 2 × 1000 rails, 2 × 770 sides, 2 P07 per joint on the inner side faces, T-nuts pre-loaded in the slots | diagonals equal ±1 mm | hex keys, square |
| F2 | Interior Y members at x 250 / 500 / 750 / 865 and the two 210 mm arm members at y 400, 2 P07 per joint; slide the 36 hold-down P07 + T-nuts into the member side slots now (they can not go in later at the closed ends) | members flush with the rails on the bench (feeler ≤ 0.1) | |
| F3 | Legs (110) at x 250 / 750 under both rails, 2 P07 each; foot brackets on the leg face towards x = 500; feet GN 343.2 with jam nut, 5 mm stud exposed. Flip the frame onto the feet | under-deck clear 139.8 ±1 | level |
| F4 | Deck: plate 1 at the datum corner (Ø4 mark front-left), plate 2 butted (gap ≤ 0.2 mm feelers, front edges on the straightedge); hold-down screws M6 × 8 from below; level the feet, then shim the hold-downs to ≤ 0.3 mm over the deck (1 m straightedge + feelers or a dial grid) | R03 ≤ 0.3 mm, R08 seam | straightedge, feelers, level |
| F5 | Pedestal (480, 400): 4 × M6 × 20 through pedestal and deck into T-nuts (2 in the seam member, 2 in the arm members), 1.8 N·m. Seam tape on top; TPU grommets in the 8 pass-throughs | pedestal flat on the deck | torque driver |
| E1 | Cage bottom ring: lay the 2020 bottom rails on the band, transfer-punch the 38 band holes from below through the deck, drill Ø6.6 with jig BAS-J01; EPDM strip on the band; M5 × 30 button heads (head in the 2020 channel) into M5 T-nuts in the 4040 top slot. Remove any interim perimeter screws | rails on the 20 mm inset line | drill, BAS-J01, transfer punches |
| E2 | Posts (8), top ring, FFU cross rails, wet rails, back mid rail with 2020 inside corner brackets | cage diagonals ±1 mm, posts plumb | level, square |
| E3 | Fixed solid PC (wet lower with Ø112 + 2 × Ø22, back lower), HDPE wet sealing frame at x 30.5–40; two-wall walls and roof with U-profile on the flute ends, printed PETG clips (≈ 1 per 250 mm); roof FFU opening covered with a temporary panel until kit 2 | panels off in ≤ 2 min (R06 demo) | knife, step drill |
| E4 | Doors: mitred 3/4 in tube frames + ENC-G01 gussets (M4 rivnuts), 4.5 mm PC on the outside, 2 hinges per door on the post outer edges, handles, magnetic catches; EPDM seal on the frames; wet door with its grille holder | 0–105° swing without contact (design `door_swing.gif`) | rivnut tool |
| E5 | Skirt (two-wall) in the bottom slot of the perimeter rails, openings: WET cabinet (left), air/mains/data (right), PSU louvre (front), outlet (back) | footprint ≤ 1000 × 850, top ≤ 1100 | tape, height gauge |

![Frame steps](img/kit1_frame_steps.png)

![Joint detail](img/kit1_joint_detail.png)

![Enclosure steps](../../enclosure/04-build/img/kit1_enclosure_steps.png)

*Rendered by `cad/render_steps.py` with `tools/render.py` from the 02-design exports, the rev B deck and the P07
geometry of `layout.py`. Hold-down brackets sit under the deck (not visible in F4).*

**Hours (owner):** cutting 3 h, deck checks + tapping 3 h, frame F1–F5 5 h, cage E1–E2 5 h, panels and doors E3–E4
8 h, skirt 2 h: **≈ 26 h** (ESTIMATE). Kit 2 (FFU, locks, sensors, wiring with ELC-PWR) follows.

## 5. Carvera jobs (kit 1; route mill-carvera, material rule: aluminium, no fiberglass)

| Part | Stock | Setups | Critical tolerance vs Carvera | Machine time | Why on the Carvera |
|---|---|---|---|---|---|
| BAS-J01 band-hole drill guide (60 × 40 × 30, 20.4 channel, Ø6.6 guide) | 6061 bar 63 × 43 × 31.5 | 2 | channel width 20.4 +0.1 (easy) | 2.3 h | 38 square holes through the 2020 rails; no one sells it |
| BAS-J02 tap guide block (40 × 40 × 25, Ø6.1 bore) | 6061 43 × 43 × 26.5 | 1 | bore Ø6.1 ±0.02 by helical interpolation (within ±0.005 holding) | 0.9 h | keeps 36 + station taps square to the 6.35 mm deck |
| ENC-G01 door corner gusset × 8 (L 60 × 19, 1/8 in, 4 × Ø4.5) | 6061 1/8 in plate 64 × 64 each | 1 (8 per fixture) | hole positions ±0.1 | 4.0 h | needed when the local tube is cut, not gated by any order |

Total **7.3 h**, priority P0 in the Carvera queue (`00-program/bom/calcs/carvera_rev1.py`, `carvera-rev1.md`).
Not on the Carvera: the deck (larger than 300 × 200), P07 and foot brackets (bent), the PC panels (> 300 mm), the
HDPE seal frame (420 × 296 > 300 × 200), legs (end-facing a 40 mm face needs 40 mm of flute, > 4 × D with a 1/8 in
tool; the feet level any length difference anyway). FRM-BAS-P05 (HDPE WET cover) stays a P7 Carvera part when
WET-EXH adds its holes.

## 6. Build schedule

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| Place the 5 kit-1 orders | owner action items (Plane, section 3) | human | 1 | this PR |
| Carvera P0 jobs | mill-carvera | human | 7.3 machine | 6061 bar + 1/8 in plate |
| Receipt checks (lengths, plates, P07 mass) | calipers, straightedge | human | 2 | deliveries |
| Cut, tap, tape (day 0) | mitre saw, BAS-J02 | human | 6 | deliveries, J02 |
| F1–F5 frame | hand tools | human | 5 | day 0 |
| E1–E5 enclosure | hand tools, BAS-J01, ENC-G01 | human | 15 | frame, J01, G01, two-wall with UL 94 document |
| Kit 2 (FFU, locks, sensors) | | human + ELC-PWR | TBD | ELC-PWR wiring |
| Build log + photos | `build-log.md` | agent + human | — | each step |
