# Build guide · 2020 frame and enclosure

Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS) · Plane: [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC)

Build the support grid on the finished [cell stand](../../cell-stand/02-design/build-guide.md), level it under load, then add the cage. All coordinates are millimetres from the front left of the deck, X right, Y back, Z up from the tabletop. Drawing B uses the stand origin instead.

![The 2020 frame with the two front doors closed and the filter above the precision station](img/frame.png)

**Failed joint and drift screens. See the [qualification record](../../base-frame/04-build/calcs/qualification.md). Do not torque or load this revision. Hold cutting until the profile, bracket and bolted-foot checks in the [engineering record](../../base-frame/04-build/calcs/retrofit.md) are signed off.** No powered operation until the safety tests pass. Allow two people for handling, about a day for the base and two days for the cage and checks, plus milling, sealing and electrical commissioning. These are planning allowances for a first build.

## 0 · Safety and tools

Park on the locked steel feet with the stand ballast installed. Disconnect mains, lock out air, discharge stored energy and remove chemicals. Use lifting help for the plates. Never lift by the cage, door frames or deck corners. Keep the cell off the casters during assembly.

Use a guarded saw rated for nonferrous stock, clamps, end stops, eye and hearing protection, file, deburring tool, drill guide, drill press, tap guide, M4 rivnut tool, metric hex keys and calibrated torque driver. Have a square, tape, calipers, straightedge, precision level, feelers, dial indicator on an independent reference, and a calibrated protective-bond tester available. Keep gloves away from rotating tools. Collect chips before fitting seals or electrical parts.

## 1 · Base materials

The tables use the unit BOMs and the [Canada sourcing list](../../../../../00-program/bom/frame-enclosure-canada.md). Amounts are estimated CAD before tax and delivery, using the list's 1.40 CAD/USD basis. Pack prices and minimum quantities can change the checkout total. Use the ten existing bars for the base. The table shows replacement value.

<!-- BASE BOM -->

| ID | Part | Qty | CAD line | Source |
|---|---|---:|---:|---|
| P01 | Deck plate 1 (X 0-500; datum corner) | 1 | 420.00 | SendCutSend |
| P02 | Deck plate 2 (X 500-1000) | 1 | 420.00 | SendCutSend |
| P03 | Arm pedestal (B601-DM base to frame) | 1 | 49.00 | SendCutSend |
| P04 | Slotted metal foot with side access | 12 | 33.60 | Metal Supermarkets Ottawa |
| P05 | WET pass-through cover plate | 1 | 7.00 | owner Carvera Air |
| P06 | Pass-through grommet (dry zones) | 7 | 9.80 | owner AD5M |
| P07 | 2020 structural angle kit with two M5 screws and slot nuts | 56 | 47.82 | Amazon.ca |
| C01 | 2020 slot 6 front and rear | 2 | 159.99 | Owner stock |
| C02 | 2020 slot 6 six Y rails incl. x135 | 6 | 0.00 | Owner stock |
| C03 | 2020 slot 6 arm ties | 2 | 0.00 | Owner stock |
| C04 | 2020 slot 6 legs | 12 | 0.00 | Owner stock |
| C06 | M6 slot-6 slide nut | 42 | 17.64 | Canadian extrusion distributor |
| C07 | Deck hold-down bridge with M5 slot hardware | 36 | 100.80 | Canadian extrusion distributor |
| C08 | M6x8 socket head cap screw A2-70 ISO 4762 | 36 | 7.56 | generic |
| C09 | M6x12 button head screw A2-70 ISO 7380 | 38 | 10.64 | generic |
| C10 | M6x20 socket head cap screw A2-70 ISO 4762 | 4 | 1.40 | generic |
| C11 | M6 washer A2 ISO 7089 | 42 | 5.88 | generic |
| C12 | M4 socket head cap screw A2-70 (arm base to pedestal) | 4 | 1.12 | generic |
| C13 | M5 × 14 button head, foot to leg | 12 | 5.04 | Fastenal Ottawa |
| C14 | Slotted shims incl 0.03/0.05/0.10/0.25/0.50 mm | 1 | 25.20 | generic |
| C15 | Vacuum pump isolation mount, M6 stud, elastomer | 4 | 22.40 | generic |
| C16 | M6 washer for foot or spare | 12 | 2.52 | Fastenal Ottawa |
| PE | Bonding leads, lugs, serrated washers and hardware | 1 | 70.00 | Electrical distributor Ottawa |
| P08 | Skirt infill set from ENC C05 offcuts | 1 | 0.00 | C05 offcuts |

<!-- END BASE -->

## 2 · Base cuts and machining

![Ten 1 m bars with the paired 790 mm rails and 130 mm legs and one arm tie on each of bars 9 and 10](img/base-cuts.png)

1. Check straightness, end squareness and actual blade loss on scrap. Both 1000 rails need factory-square ends at finished length. Stop if either is short or needs trimming. The diagram allows 3 mm **per cut**, no facing allowance. All joints butt to the end face. No hidden connector length.
2. Leave bars 1 and 2 whole. From each of 3–8 cut one 790 and one 130. Cut one 230 and three 130 from each of 9 and 10. Keep the two 368 remnants for coupons. Total finished 8760, saw loss 60, offcuts 1180.
3. Match the twelve legs within 0.1 and rails within 0.2 per the C01–04 cutting tolerances. Break edges and clean every slot. Confirm the core takes an M5 × 0.8 thread. Drill Ø4.2 where required and tap the lower end of each leg for at least 10 mm of full thread. Reject a broken-through core. No horizontal end taps.
4. Mill the [P04 foot](../../base-frame/04-build/mill/foot2020.step) from 6061-T6. Use 18 × 18 × 29 finished blanks. Machine the side window 14 wide and 15 high, R1 in the corners, leaving a 6 sole and 8 cap. Work from both faces with a 3.175 rougher, finish the corners in shallow passes with adequate tool reach. Drill Ø8.5 on centre through the sole and Ø5.5 through the cap. Keep faces parallel to 0.05, deburr and try one complete joint before repeating.

### Prepare the metal top

![Plate machining drawing from the bench front left, 12 anchors and a dedicated earth stud](img/metal-top.png)

Order S18 from the [stand shopping list](../../cell-stand/02-design/shopping_list.md) using the [1:1 DXF](../../cell-stand/02-design/cad/metal-top.dxf). Check 1400 × 840 × 2, 6061-T6, the left exhaust opening and the 13 through holes. Coordinate tolerance ±0.10 per axis. The front edge is at the bottom of the drawing.

![Upward bolts in the metal face plate over the plywood backing](img/plate.png)

Install per step 12 of the stand guide, including the retrofit if already built. Confirm twelve upward M6 × 20 bolts and one PE terminal on the left wing. Capture the heads before bonding the plate. Verify flatness ≤0.30 peak-to-valley over the supported surface. Never tap the thin face sheet.

## 3 · Assemble the base

### Step 1 · Square the grid

![Front and rear rails, six Y members and two short arm ties before the deck goes on](img/grid.png)

Lay the two 1000 rails upside down on a flat reference with centrelines at Y 20 and 830. Slide in the captured slot nuts before closing any end. Butt the six 790s between them at X 20, 135, 250, 500, 750 and 980. Fit the two 230s at Y 400 between X 250 and 750, one each side of the seam rail. Fit paired P07 M5 slot-6 angles at all 16 ends. Keep the deck face flush.

**Check** both outside diagonals against √(1000² + 850²) = 1312.44. Adjust until they agree within 0.5 (assembly target). Tighten in opposing pairs to the qualified hardware torque. Mark each fastener and check again.

### Step 2 · Add legs and feet

![Machined leg foot with central M6 clearance and access through the side](img/foot.png)

From the side window, fit an M5 × 14 ISO 7380 screw up through the 8 cap and into the leg core. Drive it through the bottom hole to 0.8 N·m on the qualified dry coupon. Confirm 6 mm effective engagement and that the M6 bolt below cannot touch the M5 head. Keep the side window accessible to a thin 10 mm spanner. Fit nuts before putting service boxes in the way.

![Twelve legs meet the lower face of the grid without offset brackets](img/pads.png)

Fit two rated M5 angles per leg. The twelve centres below are in the deck frame. Only the occupied intersections of the four rows are drilled. The bench coordinates add 294 to X and subtract 6 from Y. Every bolt is coaxial with the leg above it.

<!-- SUPPORTS -->

| Pad | Rail X, Y | Leg and foot X, Y |
|---|---|---|
| 1 | 20, 20 | 20, 20 |
| 2 | 980, 20 | 980, 20 |
| 3 | 980, 830 | 980, 830 |
| 4 | 220, 830 | 220, 830 |
| 5 | 20, 560 | 20, 560 |
| 6 | 135, 560 | 135, 560 |
| 7 | 250, 560 | 250, 560 |
| 8 | 500, 560 | 500, 560 |
| 9 | 750, 380 | 750, 380 |
| 10 | 980, 380 | 980, 380 |
| 11 | 552, 20 | 552, 20 |
| 12 | 750, 830 | 750, 830 |

<!-- END SUPPORTS -->

**Check** the left service inlet remains accessible, the IOB tray and waste cabinet slide into place and no pad touches the skirt. Check the full bracket and screw heads against the installed parts. Reject any interference.

### Step 3 · Locate and level on the bench

![Bolted frame on its machined grid before the deck is fitted](img/level.png)

1. Number the legs as above. With help lower the unloaded grid squarely onto the twelve bolts. Start with 0.83 of stainless shim at each sole (29 foot + 130 leg + 20 grid + 6.35 deck + 0.83 = 186.18). Use the Ø8.5 float to centre the 2020, without levering a bolt against its hole. Fit a Ø12 × 1.6 washer and full M6 × 1 A2 nut through each window. At nominal shim, 20 − 2 − 0.83 − 6 − 1.6 = 9.57 of thread remains, enough for a 5 mm nut and two clear pitches.
2. Set 1, 2 and 3 to the datum plane. Bring 4 into contact. With the nuts loose, slide full-bearing shim packs under the other eight feet until a 0.05 feeler just refuses entry. Watch an independent dial indicator above each leg. Stop if the rail rises. Repeat until no corner rocks. Maintain full bearing and clearance at the ends of the bolts.
3. Snug in order 1, 3, 2, 4, 7, 9, 6, 10, 8, 5, 11, 12. Make three passes at 0.4, 0.8 and 1.2 N·m using a calibrated thin crowfoot at right angles. These are conditional assembly settings from the engineering record. Check torque access on a coupon before making the batch. Mark the nuts, sweep the grid again, and re-shim if tightening changed the plane. No nut should pull a gap closed.
4. Verify the 12 contacts, unchanged deck datum, all conduit paths and access to the disconnect. The [foot-by-foot screen](../../base-frame/04-build/calcs/support-screen.md) requires every leg. Never omit one to clear a cable.

### Step 4 · Fit the deck and arm pedestal

![Two deck halves meeting on X 500 and the pedestal spanning the short ties](img/deck.png)

Use only the candidate [left](../../base-frame/04-build/sendcutsend/deck_plate_1_2020.dxf) and [right](../../base-frame/04-build/sendcutsend/deck_plate_2_2020.dxf) drawings after approval. The older rev B slots conflict with X 135. Keep all 38 Ø6.6 perimeter holes open. Tap the selected Ø5 grid and hold-down holes M6 × 1 with the square guide. Protect the underside. Fit 35 offset bridges (one spare) with M5 slot hardware and M6 × 8 deck screws from below. Check every tip stays below the working face. Fit the temporary M6 perimeter screws and washers. Fix the pedestal at (425,400), (550,400), (500,350), (500,450) with four M6 bolts into rated nuts. The four base fasteners for the arm are M4.

Sweep the seam, station seats and perimeter against a common reference. Shim at support lines with clean stainless stock. **Check** deck top Z 186.18 nominal, peak-to-valley ≤0.30 after levelling, step across the seam checked, all eight service slots clear. Repeat at working load and after removing and replacing the precision station. Record the height map and the change at every point.

## 4 · Cage materials and cuts

Set aside **21 additional 1 m bars**. Cut 20 and leave one spare whole. The two front door frames use separate thin-wall square tube.

<!-- CAGE BOM -->

| ID | Part | Qty | CAD line | Source |
|---|---|---:|---:|---|
| C01 | 2020 slot 6 bars incl. one spare | 21 | 336.04 | Spool3D |
| C02 | Square tube 20 x 20 x 1.5 mm 6063, cut (2 door frames, 4.65 m) | 1 | 39.20 | local metal supplier |
| C03 | Cast 2020 corner brackets + M5 T-nuts + screws | 60 | 50.40 | Misumi or generic |
| C04 | M5 x 30 A2 ISO 7380 and slot-6 nut | 38 | 29.26 | Amazon.ca |
| P01 | Front door panel 4.5 mm polycarbonate (left) | 1 | 67.20 | SendCutSend |
| P02 | Front door panel 4.5 mm polycarbonate (right) | 1 | 67.20 | SendCutSend |
| P03 | Wet-side door 4.5 mm PC with the 200 x 180 grille cut-out (WET-EXH-R05) | 1 | 19.60 | SendCutSend |
| P04 | Wet lower fixed panel 4.5 mm PC, Ø112 spigot + 2 x Ø22 bulkhead holes | 1 | 14.00 | SendCutSend |
| P05 | Back lower panel 4.5 mm PC behind WET/CTS (x 360-996, deck to +310) | 1 | 30.80 | SendCutSend |
| P06 | Wet sealing frame HDPE 3/8 in with the collar aperture (x 960-969.5) | 1 | 44.80 | SendCutSend |
| P07 | FFU plenum 5052 1 mm, bent box 325 x 325 x 50, 2 x Ø116 fan holes | 1 | 42.00 | SendCutSend |
| P08 | CUR plume canopy 5052 1 mm, open box 160 x 130 x 154 (hood) | 1 | 30.80 | SendCutSend |
| P09 | Wet door grille pad holder, perforated 5052 0.8 mm | 1 | 16.80 | SendCutSend |
| P10 | Printed parts: door handles (3), panel clips (40), sensor clips (4), cable clips (AD5M, PETG) | 1 | 8.40 | owner AD5M |
| C05 | Two-wall PC sheet 6 mm, clear, cut to size: walls, roof, skirt (3.0 m2, flutes sealed with U-profile/tape) | 1 | 217.00 | eplastics.com / Palram / Covestro dealer |
| C06 | Flute sealing U-profile / alu tape, EPDM panel gaskets, closed-cell foam band gasket (≈ 25 m) | 1 | 63.00 | McMaster / generic |
| C07 | Safety locking device, RFID-coded guard locking, 24 V, PL d Cat 3, F_Zh 1950 N + actuator (front doors) | 2 | 952.00 | Pilz |
| C08 | Coded magnetic safety switch + actuator, 2 NO reed + 1 aux, M8, 24 V (wet-side door) | 1 | 137.62 | Pilz |
| C09 | Aluminium profile hinges 20 series (4 front + 2 wet) + magnetic door catches (3) | 1 | 42.00 | Misumi / generic |
| C10 | HEPA H13 mini-pleat filter 305 x 305 x 69 mm, aluminium frame, gasket | 1 | 84.00 | Interfilter / Ulpatek / generic |
| C11 | Axial fan 120 x 38 mm 24 V PWM + tacho, high static | 2 | 196.00 | Sanyo Denki (DigiKey) |
| C12 | Amber UV-blocking film (cut-off >= 500 nm), 5 m2 (DR-11) | 1 | 168.00 | lithography safe-light film supplier |
| C13 | Amber LED strip 24 V 590 nm, 2 x 0.94 m, alu channel + diffuser | 1 | 42.00 | generic |
| C14 | Temperature sensors TMP117 (±0.1 °C) x 3 + SHT45 (T/RH) x 1, I2C breakouts | 1 | 86.80 | Adafruit / SparkFun |
| C15 | Differential pressure sensor ±125 Pa, I2C, for the FFU closed loop | 1 | 49.00 | Sensirion (DigiKey) |
| C16 | Ø100 backdraft damper (gravity flap), PP (roof relief vent over the CUR) | 1 | 21.00 | generic ventilation |
| C17 | Aluminium foil tape 50 mm x 50 m (deck underside hole rows, seam) | 1 | 39.20 | 3M 425 class |
| C18 | PE bonding straps (braided, 6 mm2) for doors and panels + star washers | 1 | 25.20 | generic |
| C19 | Cable glands / grommets, harness to ELC-IOB (sensors, fans, LEDs, switches) | 1 | 35.00 | generic |
| C20 | G4 pre-filter pad + wire fan guards (2) | 1 | 14.00 | generic |
| PE | Extrusion bonding leads, lugs, serrated washers and hardware | 1 | 70.00 | Electrical distributor Ottawa |

<!-- END CAGE -->

![Twenty work bars, eight equal posts and the two mixed short-piece bars](img/cage-cuts.png)

Cut 1–4 to 980, 5–10 to 790 and 11–18 to 750.82. Bar 19 gives 600 and 305. Bar 20 gives 305 and two 256. At 3 mm kerf the 23 pieces use 16388.56, the cuts use 69 and the remnants total 3542.44. A post remnant is too short for a 256. End brackets consume no length.

## 5 · Assemble the enclosure

### Step 5 · Seal and bolt the lower ring

![Four 2020 bottom rails centred on the deck hole lines](img/ring.png)

Dry-fit two 980s between X 10 and 990 and two 790s between Y 30 and 820. Transfer the deck holes with BAS-J01 and a punch. On each long rail use X 20, 100, 200, 300, 400, 470, 530, 600, 700, 800, 900 and 980. On each short rail use Y 100 through 700 in steps of 100. Drill Ø6.6 through the channel floor on centre, deburr both faces, clean and verify on the actual deck. Keep the original holes.

Replace temporary hardware with M5 slot-6 nuts and M5 × 30 ISO 7380 A2 buttons per BD-03. Feed the heads in from the ends before closing corners. Fit continuous closed-cell EPDM and tighten evenly to the verified setting. **Check** 12 + 12 + 7 + 7 fasteners, 3 compressed gasket, lower rail top Z 209.18, no bottomed screws, lifted corners or gaps.

### Step 6 · Fit posts, roof rectangle and filter rails

![Eight uprights including the wet-side jambs and four rails around the filter aperture](img/posts.png)

Clamp temporary diagonals while the cage is open. Install the four corner posts, front centre X 500, rear X 360 and right jambs Y 542 and 818. Fit the upper rectangle to match the base. Use C03 M5 angles. Place the two extra 790s at X 47.5 and 372.5 and the 305s at Y 412.5 and 737.5. Add the rear 600 between X 370 and 970 at Z centre 496.18. Place the two 256 wet rails between Y 552 and 808 at Z centres 341.18 and 596.18.

**Check** posts plumb, opposite diagonals equal on each face, top surface Z 980, clear filter aperture 305 square. Keep braces until racking restraint is verified.

### Step 7 · Close the fixed panels

![The fixed roof, wall panels and lower skirt around the deck](img/walls.png)

Fit the solid fragment barriers and wet sealing frame on the right per the panel drawings. Seal the twin-wall flutes, fit EPDM and panel clips, and close unused deck holes and seam from below with C17. Keep grommets around live cable paths. Fit amber film, skirt and edge guards. Clip the four 20-high infills from the C05 offcuts between the skirt and the shallower rails, two 992 long front and rear and two 830 long on the sides. Inspect for gaps all the way around. Do not leave a finger path into the service space.

**Check** panels cannot dislodge, chemical containment stays separate, no exposed burrs, and the inlet, isolator, exhaust and relief paths remain accessible. Keep the temporary braces in place until the permanent lateral restraint has passed the push test. Temporary braces do not authorize operation.

### Step 8 · Hang and interlock the doors

![Both front guard locks above the opening and the right-side chemical access door](img/doors.png)

Assemble the 20 × 20 × 1.5 tube frames with four ENC-G01 gussets per door. Fit M4 rivnuts using the insert maker’s hole gauge. Attach the 767 × 472 solid panels with M4 × 10 hardware. Fit two hinges per front door at Z centres 331.2 and 838. Locate the two PSENmlock bodies on the fixed upper rail at X 365–484.5 and 515.5–635, Z 920–960. Fit the actuators on the moving frames using the manufacturer’s gap gauge. Keep stops independent of sensors.

Fit the right-side hinges at Y 828, Z 386.2 and 556.2. Align the coded wet switch at Y 515–545, Z 446.2–516.2. Provide strain relief and a flexible bond across each hinge line.

![Front door travel through 105 degrees](../02-design/img/door_swing.gif)

![Wet access door travel and side clearance](../02-design/img/wet_door_swing.gif)

**Check** full travel by hand with power isolated. No cable pulls taut, latch carries door weight or actuator touches the sensor body. Check tool release access. Do not bypass either safety channel.

### Step 9 · Fit the filter and finish bonding

![Filter plenum and guarded intake over the left precision zone](img/frame.png)

Seat the H13 filter on its gasket, fit plenum, fans, intake guard and G4 pad. Add the cure hood, relief flap, sensors and amber light channels. Route only the specified ≤24 V DC circuits outside the power box. **Check** guard top Z 1082, filter sag ≤1, fans inaccessible and all service panels removable without disturbing stations.

## 6 · Final inspection and test record

1. Isolate and prove dead. Fit a dedicated green/yellow 2.5 mm² copper lead from the plate PE stud to the power enclosure PE star and an independent strap from that stud to the frame. Prepare bare metal under the ring terminals and use a serrated washer and locking nut. Never rely on the twelve foot bolts. From the ELC-PWR PE stud bond each deck half, every extrusion including short ties, legs, filter rails, every metal panel, door tube, hinge, lid, guard, hood and exposed bracket. Use dedicated lugs, serrated washers at prepared conductive seats and flexible straps on removable or moving parts. Anodising and hinges cannot serve as the return path.
2. Have the qualified tester zero the leads and perform ET-01 from the inlet PE pin to each part with a calibrated bond tester under the applicable IEC/UL 61010-1 §6.5.2 procedure. For the plug-connected cell apply the greater of 25 A or twice rated input current for 60 s per §6.5.2.4 after confirming the applicable supply configuration and edition. Record instrument, test current, duration, locations and resistance. Repeat with doors open and closed. **Reject any reading above 0.10 Ω** per ELC-PWR-R17. A continuity buzzer alone cannot qualify the bond.
3. Keep operation inhibited until ET-02/03 and the [safety test matrix](../../../../safety/units/hazard-analysis/02-design/interlocks.md) pass. Verify the front locks retain until hardware confirms arm power off and guarded hazards are safe. Verify the wet switch signals within 30 ms and the required stop within 100 ms. Test restart inhibition, emergency stops, exhaust and containment. Log each result.
4. Require the R14 guard tests (30 N with Ø12 probe and 5 J impact) without hazardous access, the interlock holding-force check and full arm clearance. Confirm +2 to +5 Pa in the specified closed condition. Recheck deck flatness and torque marks. Stop on damage, loose contact or failed tests.

Next, record the measured results in the [enclosure build log](build-log.md). Leave sign-off to the owner.
