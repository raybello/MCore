# Build guide · 2020 frame and enclosure

Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS) · Plane: [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC)

Build the support grid on the finished [cell stand](../../cell-stand/02-design/build-guide.md), level it under load, then add the cage. All coordinates are millimetres from the front left of the deck, X right, Y back, Z up from the tabletop. Drawing B uses the stand origin instead.

![The 2020 frame with the two front doors closed and the filter above the precision station](img/frame.png)

**Build the first joint and screen it before cutting the batch.** Use the [joint limits](../../base-frame/04-build/calcs/qualification.md) and [support model](../../base-frame/04-build/calcs/retrofit.md). No powered operation until the safety tests pass. Allow two people for handling, about a day for the base and two days for the cage and checks, plus milling, sealing and electrical commissioning. These are planning allowances for a first build.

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
| P07 | Keyed 6 mm angle with paired long slot nuts | 56 | 196.00 | Canadian extrusion distributor |
| C01 | 2020 slot 6 front and rear | 2 | 159.99 | Owner stock |
| C02 | 2020 slot 6 six Y rails incl. x135 | 6 | 0.00 | Owner stock |
| C03 | 2020 slot 6 arm ties | 2 | 0.00 | Owner stock |
| C04 | 2020 slot 6 legs | 12 | 0.00 | Owner stock |
| C06 | Temporary M6 slide nut | 38 | 28.50 | Canadian extrusion distributor |
| C07 | Deck hold-down bridge with M5 slot hardware | 36 | 100.80 | Canadian extrusion distributor |
| C08 | M6x8 socket head cap screw A2-70 ISO 4762 | 36 | 7.56 | generic |
| C09 | M6x12 button head screw A2-70 ISO 7380 | 38 | 10.64 | generic |
| C10 | M6 × 45 through bolt, pad and nut | 4 | 16.80 | Fastenal Ottawa |
| C11 | M6 washer A2 ISO 7089 | 42 | 5.88 | generic |
| C12 | M4 socket head cap screw A2-70 (arm base to pedestal) | 4 | 1.12 | generic |
| C13 | M5 × 20 low button with 8 mm fitted grip | 12 | 25.20 | Fastenal Ottawa |
| C14 | Slotted shims incl 0.03/0.05/0.10/0.25/0.50 mm | 1 | 25.20 | generic |
| C15 | Vacuum pump isolation mount, M6 stud, elastomer | 4 | 22.40 | generic |
| C16 | M6 washer for foot or spare | 12 | 2.52 | Fastenal Ottawa |
| PE | Bonding leads, lugs, serrated washers and hardware | 1 | 70.00 | Electrical distributor Ottawa |
| P08 | Skirt infill set from ENC C05 offcuts | 1 | 0.00 | C05 offcuts |
| C17 | Offset locating bush, individual bore | 12 | 72.00 | Ottawa machine shop |

<!-- END BASE -->

## 2 · Base cuts and machining

![Ten 1 m bars with the paired 790 mm rails and 130 mm legs and one arm tie on each of bars 9 and 10](img/base-cuts.png)

1. Verify the ten existing bars against the section gauge in the qualification record. The separately bought cage profile has a different centre bore. Check straightness, end squareness and actual blade loss on scrap. Both 1000 rails need factory-square ends at finished length. Stop if either is short or needs trimming. The diagram allows 3 mm **per cut**, no facing allowance. All joints butt to the end face. No hidden connector length.
2. Leave bars 1 and 2 whole. From each of 3–8 cut one 790 and one 130. Cut one 230 and three 130 from each of 9 and 10. Keep the two 368 remnants for coupons. Total finished 8760, saw loss 60, offcuts 1180.
3. Match the twelve legs within 0.1 and rails within 0.2 per the C01–04 cutting tolerances. Break edges and clean every slot. Confirm the core takes an M5 × 0.8 thread. Drill Ø4.2 where required and tap the lower end of each leg for 14 mm of full thread. Reject a broken-through core. No horizontal end taps.
4. Mill the [P04 foot](../../base-frame/04-build/mill/foot2020.step) from 6061-T6. Use 18 × 18 × 29 finished blanks. Machine the side window 14 wide and 12 high, R1 in the corners, leaving a 9 sole and 8 cap. Work from both faces with a 3.175 rougher, finish the corners in shallow passes with adequate tool reach. Drill Ø8.5 on centre through the sole and Ø5.10 through the cap. Keep faces parallel to 0.05, deburr and try one complete joint before repeating.

### Prepare the metal top

![Plate machining drawing from the bench front left, 12 anchors and a dedicated earth stud](img/metal-top.png)

Order S18 from the [stand shopping list](../../cell-stand/02-design/shopping_list.md) using the [1:1 DXF](../../cell-stand/02-design/cad/metal-top.dxf). Check 1400 × 840 × 2, 6061-T6, the left exhaust opening and the 13 through holes. Coordinate tolerance ±0.10 per axis. The front edge is at the bottom of the drawing.

![Upward bolts in the metal face plate over the plywood backing](img/plate.png)

Install per step 12 of the stand guide, including the retrofit if already built. Confirm twelve upward M6 × 20 bolts and one PE terminal on the left wing. Check twelve Ø20 × 30 deep aluminium inserts sit flush above 5 mm of uncut backing. Capture the heads before bonding the plate. Use smooth Ø6 shanks through the shoe, thread only above the bush. Bed the shank in the 6.6 plate clearance with keyed metal-filled bedding so radial play is ≤0.025. Verify the head is trapped against rotation. Verify flatness ≤0.30 peak-to-valley over the supported surface. Never tap the thin face sheet.

## 3 · Assemble the base

### Step 1 · Square the grid

![Front and rear rails, six Y members and two short arm ties before the deck goes on](img/grid.png)

Lay the two 1000 rails upside down on a flat reference with centrelines at Y 20 and 830. Slide in the captured slot nuts before closing any end. Butt the six 790s between them at X 20, 135, 250, 500, 750 and 980. Fit the two 230s at Y 400 between X 250 and 750, one each side of the seam rail. Fit paired P07 keyed 6 mm angles at all 16 ends. Slide the 36 mm load bars in first. Seat the indexing teeth in the slot and use the supplied anti-slide dogs. Use the clear inner faces at the four corners. Offset the angle toes along the rail to keep the mounting holes accessible. Keep the deck face flush.

**Check** both outside diagonals against √(1000² + 850²) = 1312.44. Adjust until they agree within 0.5 (assembly target). For the P07 M5 retainers set 0.25 N·m in opposing pairs. Verify 200–350 N clamp on the torque coupon. Use mechanical locking tabs. Reject any shift under the 200 N push. Mark each fastener and check again.

### Step 2 · Add legs and feet

![Machined leg foot with central M6 clearance and access through the side](img/foot.png)

From the window fit the low M5 × 20 shoulder screw through the 8 cap. Engage ≥10 mm of full thread after the lead-in. Drive through the lower bore to 0.8 N·m. Keep the window accessible for a thin 10 mm spanner. Check that the head stands ≤2.75 proud and clears the M6 tip by ≥0.5 at the final shim height.

![Twelve legs meet the lower face of the grid without offset brackets](img/pads.png)

Seat each leg square against its rail. Fit two keyed P07 angles per leg at 0.25 N·m. Orient the toes away from the service openings. Both legs of each angle need positive stops against sliding along the channel. The twelve centres below are in the deck frame. Only the occupied intersections of the four rows are drilled. The bench coordinates add 294 to X and subtract 6 from Y. Every bolt is coaxial with the leg above it.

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

1. Use full-load ISO 3506-2 A2-70 M6 nuts 5 mm high with ≥4 mm effective engagement and 1 mm washers. Number the legs as above. With help lower the unloaded grid squarely onto the twelve bolts. Start with 0.83 of stainless shim at each sole (29 foot + 130 leg + 20 grid + 6.35 deck + 0.83 = 186.18). Use the Ø8.5 float to centre the 2020, without levering a bolt against its hole. Fit a Ø12 × 1.6 washer and full M6 × 1 A2 nut through each window. At nominal shim, 20 − 2 − 0.83 − 6 − 1.6 = 9.57 of thread remains, enough for a 5 mm nut and two clear pitches.
2. Set 1, 2 and 3 to the datum plane. Bring 4 into contact. With the nuts loose, slide full-bearing shim packs under the other eight feet until a 0.05 feeler just refuses entry. Watch an independent dial indicator above each leg. Stop if the rail rises. Repeat until no corner rocks. Maintain full bearing and clearance at the ends of the bolts.
3. After dry alignment, measure the bolt offset at each sole. Have C17 bored to that offset, Ø8.50 outside, Ø6.05 inside, 8.9 long. Limit offset to 0.60, mark position and orientation, lift off and fit from underneath. Check both shoulder fits for a total of ≤0.15 side movement under reversal. Refit with the numbered shims. Snug in order 1, 3, 2, 4, 7, 9, 6, 10, 8, 5, 11, 12. Make three passes at 0.4, 0.8 and 1.2 N·m using a calibrated thin crowfoot at right angles. These are conditional assembly settings from the engineering record. Check torque access on a coupon before making the batch. Mark the nuts, sweep the grid again, and re-shim if tightening changed the plane. No nut should pull a gap closed.
4. Verify the 12 contacts, unchanged deck datum, all conduit paths and access to the disconnect. The [foot-by-foot screen](../../base-frame/04-build/calcs/support-screen.md) requires every leg. Never omit one to clear a cable.

### Step 4 · Fit the deck and arm pedestal

![Two deck halves meeting on X 500 and the pedestal spanning the short ties](img/deck.png)

Use only the candidate [left](../../base-frame/04-build/sendcutsend/deck_plate_1_2020.dxf) and [right](../../base-frame/04-build/sendcutsend/deck_plate_2_2020.dxf) drawings after approval. The older rev B slots conflict with X 135. Keep all 38 Ø6.6 perimeter holes open. Tap the selected Ø5 grid and hold-down holes M6 × 1 with the square guide. Protect the underside. Fit 35 offset bridges (one spare) with M5 slot hardware and M6 × 8 deck screws from below. Check every tip stays below the working face. Fit the temporary M6 perimeter screws and washers. Fix the pedestal at (425,400), (550,400), (500,350), (500,450) with four M6 × 45 through bolts. Transfer the holes through the two arm ties and seam rail with a perpendicular Ø6.6 jig before installing the stations. Leave the deck pattern alone. Put a 22 × 16 × 6 aluminium bridge across each lower slot with 22 along the rail. Fit the nut underneath, confirm ≥5 mm effective engagement and tighten in diagonal pairs to 1.8 N·m. The four base fasteners for the arm are M4.

Sweep the seam, station seats and perimeter against a common reference. Shim at support lines with clean stainless stock. **Check** deck top Z 186.18 nominal, peak-to-valley ≤0.30 after levelling, step across the seam checked, all eight service slots clear. Repeat at working load and after removing and replacing the precision station. Record the height map and the change at every point.

## 4 · Cage materials and cuts

Set aside **21 additional 1 m bars**. Use Bosch 3842992888/L or certified equivalent at ≤0.44 kg/m. Weigh the complete cage including leads and retainers before installation, maximum 39.4 kg. Cut 20 and leave one spare whole. The two front door frames use separate thin-wall square tube.

<!-- CAGE BOM -->

| ID | Part | Qty | CAD line | Source |
|---|---|---:|---:|---|
| C01 | Bosch slot 6 2020 including one spare | 21 | 504.00 | Bosch Rexroth Canada |
| C02 | Square tube 20 x 20 x 1.5 mm 6063, cut (2 door frames, 4.65 m) | 1 | 39.20 | local metal supplier |
| C03 | Cast 2020 corner brackets + M5 T-nuts + screws | 60 | 50.40 | Misumi or generic |
| C04 | M5 captive band set with spreading bars | 38 | 106.40 | Fastenal Ottawa |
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
| C05 | 6 mm two-wall PC skirt only | 1 | 43.40 | Palram dealer |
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
| C21 | Clear hard-coated solid PC walls and roof with perimeter packers | 1 | 630.00 | Ottawa plastics distributor |
| C22 | Panel carrier, keyed studs, end stops and clips | 1 | 245.00 | Canadian extrusion distributor |

<!-- END CAGE -->

![Twenty work bars, eight equal posts and the two mixed short-piece bars](img/cage-cuts.png)

Cut 1–4 to 980, 5–10 to 790 and 11–18 to 750.82. Bar 19 gives 600 and 305. Bar 20 gives 305 and two 256. At 3 mm kerf the 23 pieces use 16388.56, the cuts use 69 and the remnants total 3542.44. A post remnant is too short for a 256. End brackets consume no length.

## 5 · Assemble the enclosure

### Step 5 · Seal and bolt the lower ring

![Four 2020 bottom rails centred on the deck hole lines](img/ring.png)

Dry-fit two 980s between X 10 and 990 and two 790s between Y 30 and 820. Transfer the deck holes with BAS-J01 and a punch. On each long rail use X 20, 100, 200, 300, 400, 470, 530, 600, 700, 800, 900 and 980. On each short rail use Y 100 through 700 in steps of 100. Drill Ø6.6 through the channel floor on centre, deburr both faces, clean and verify on the actual deck. Keep the original holes.

Remove temporary hardware. Preload the C04 captive M5 sets into both facing slots before closing the corners. Each uses two 36 × 10 × 3.5 hard-anodised 7075 load bars. Centre the lower bar over the deck hole. At the four cage ends, where there is only 10 to the end, put the upper hole 10 from the end of the bar. Use a flush countersunk M5 drive in the clearance top bar and reach it through the transfer bore. Trim for ≥2.5 mm effective thread in the lower tapped bar with no contact at the slot floors. Fit a close sleeve at the deck hole for shear. Fit continuous closed-cell EPDM, tighten to 0.18 N·m (144–240 N clamp) and engage the locking tabs. **Check** 12 + 12 + 7 + 7 fasteners, 3 compressed gasket, lower rail top Z 209.18, no bottomed screws, lifted corners or gaps.

### Step 6 · Fit posts, roof rectangle and filter rails

![Eight uprights including the wet-side jambs and four rails around the filter aperture](img/posts.png)

Clamp temporary diagonals while the cage is open. Install the four corner posts, front centre X 500, rear X 360 and right jambs Y 542 and 818. Fit the upper rectangle to match the base. Use C03 M5 angles. Feed the indexed C22 carriers into outward slots before closing the ends. Capture each carrier between end stops and engage its positive register at every key. Place the two extra 790s at X 47.5 and 372.5 and the 305s at Y 412.5 and 737.5. Add the rear 600 between X 370 and 970 at Z centre 496.18. Place the two 256 wet rails between Y 552 and 808 at Z centres 341.18 and 596.18.

**Check** posts plumb, opposite diagonals equal on each face, top surface Z 980, clear filter aperture 305 square. Keep braces until racking restraint is verified.

### Step 7 · Close the fixed panels

![Clear 5 mm walls and roof with blue edges marking the cuts and openings. The lower skirt remains fluted.](img/walls.png)

Dry-fit the C21 clear solid walls and roof. Check 5 mm nominal, ≥4.9 measured. Pack behind each rail with 15 × 1 clear PC strips so the outside faces stay on the drawing. Keep the filter, pressure port, relief vent and E-stop cutouts clear. Leave the hard coat outside. Retain the transparent amber filter. Require the [material checks](../../base-frame/04-build/calcs/qualification.md) including UL 94 HB or better at the supplied gauge. Keep the wet shield and extraction in place. Keep solvents off PC, especially holes and edges. Use mild soap and water. Reject crazing, haze or cracking. Before chemical service expose a stressed offcut with the actual film and edge detail to the intended vapour and cleaner cycle. Reject any damage or loss of visibility.

| Panel | Carrier lines on the outside face | Maximum key pitch |
|---|---|---|
| Left | Y 20 and 830, lower and upper ring centres | 70 |
| Right front | Y 20 and 542, both rings, clear the E-stop | 70 |
| Rear | X 20, 360 and 980, both rings and the intermediate member at Z 496.18 | 70 |
| Roof | Ring centre lines and around the 305 filter frame | 70 |
| Door leaves | M4 captive rivnuts on the door tubes with a fastener at each corner | 70 |

Lay out equal bays, first and last key ≤35 from the end. Use a 10 mm edge distance minimum. Use 10 × 2 carriers with matched Ø3 locating dogs at each shoulder. Match-drill the slot floor using a depth stop for 1.5 engagement, clean out chips and install the indexing dogs before seating the panel. At a butt seam fit the shared split cap with staggered ears on the two panels, ≥10 each side. Pack the 4.5 solid sheet at the rear rail with a rigid 1.5 spacer. Match-fit Ø8 tapered shoulders with spring preload and ≤0.004 mm reversal play verified with a micron indicator. Use spring catches to draw the keys home. Check ≤0.020 mm slip at each loaded edge at 86 N per key. The catches retain the sheet against peeling. The keys carry shear. Keep projections inside the footprint. Release catches by hand with power isolated and the temporary supports in place. Verify each removable wall comes off within two minutes.

Fit the solid fragment barriers and wet sealing frame on the right per the panel drawings. Seal the skirt flutes, fit EPDM and panel clips, and close unused deck holes and seam from below with C17. Keep grommets around live cable paths. Fit amber film, skirt and edge guards. Clip the four 20-high infills from the C05 offcuts between the skirt and the shallower rails, two 992 long front and rear and two 830 long on the sides. Inspect for gaps all the way around. Do not leave a finger path into the service space.

**Check** panels cannot dislodge, chemical containment stays separate, no exposed burrs, and the inlet, isolator, exhaust and relief paths remain accessible. After every structural panel is engaged, slacken the temporary braces so they cannot carry the test load. Keep a catch in place and use a remote force gauge. Stop on any movement beyond the limits below.

### Step 8 · Hang and interlock the doors

![Both front guard locks above the opening and the right-side chemical access door](img/doors.png)

Assemble the 20 × 20 × 1.5 tube frames with four ENC-G01 gussets per door. Fit M4 rivnuts using the insert maker’s hole gauge. Attach the 767 × 472 solid panels with M4 × 10 hardware. Fit two hinges per front door at Z centres 331.2 and 838. Locate the two PSENmlock bodies on the fixed upper rail at X 365–484.5 and 515.5–635, Z 920–960. Fit the actuators on the moving frames using the manufacturer’s gap gauge. Keep stops independent of sensors.

Fit the right-side hinges at Y 828, Z 386.2 and 556.2. Align the coded wet switch at Y 515–545, Z 446.2–516.2. Provide strain relief and a flexible bond across each hinge line.

![Front door travel through 105 degrees](../02-design/img/door_swing.gif)

![Wet access door travel and side clearance](../02-design/img/wet_door_swing.gif)

Mount the lock at the Pilz 6.3 mm nominal separation. Set initial lateral and closing offsets ≤0.20 and vertical ≤0.15. Keep the lock clear of all structural loads. **Check** full travel by hand with power isolated. No cable pulls taut, latch carries door weight or actuator touches the sensor body. Check tool release access. Do not bypass either safety channel.

### Step 9 · Fit the filter and finish bonding

![Filter plenum and guarded intake over the left precision zone](img/frame.png)

Seat the H13 filter on its gasket, fit plenum, fans, intake guard and G4 pad. Add the cure hood, relief flap, sensors and amber light channels. Route only the specified ≤24 V DC circuits outside the power box. **Check** guard top Z 1082, filter sag ≤1, fans inaccessible and all service panels removable without disturbing stations.

## 6 · Final inspection and test record

Before energising, log serials, loads and readings. Repeat the following checks after transport or a change to a structural joint.

* With an independent indicator across the joint, cycle each of the twelve complete seats on its actual substrate three times from contact to 250 N after bedding. Local increment ≤0.025 mm. Reject creep, lost contact or bush motion. With stations installed check static ≤0.75 mm and PRS removal ≤0.22 mm at every support line. Verify the base weighs ≤32 kg and complete cell ≤170 kg.
* Weigh each assembly on calibrated scales. Add measurement uncertainty to each reading. Include fasteners, cured seals, leads and labels. For the cage allow 150 g extra hardware, 150 g seals, 200 g cable and bonds, 50 g labels and 99 g uncertainty above the 38.751 kg bound. Require 38.0–39.4 kg for the tipping and load cases. Check the stand separately per the bench guide, ≤110 kg excluding ballast and cell. With empty bottles and tools installed aim for ≤169 kg before drawing on the 1 kg reserve. Record any draw and reject above 170 kg.
* Before energising, verify at least 30 mm to the moving arm. With independent supports for the test load, apply the Ø12 probe at 30 N then a separate 200 N lean at panel centres and beside openings. Require inward travel below 30 mm, edge draw-in ≤0.10 mm, no hazardous contact or residual shift. Recheck after unloading. Keep temporary restraint during partial builds until the weighed cage and ballast are installed.
* At each upper corner apply 200 N separately in ±X and ±Y with doors open, then closed. Measure against the deck. Limit each horizontal shift and wall diagonal change to 0.80 mm. No permanent set, loose latch or opening. Check lock offsets under load ≤1 mm lateral and closing, ≤0.25 vertical. Confirm free travel and normal latch operation afterwards. Refit temporary supports before removing any structural panel.
* Move only with all locating bushes seated, doors secured, services isolated, ballast and retention in place. Use the stand guide and push at the lower rail. Limit horizontal acceleration to 0.2 g. Never lift by the cage. Use a rated platform lift under the stripped base with at least 64 kg payload capacity (twice R12). For a lift strip off stations and guards and support all twelve seats on a tray.

1. Isolate and prove dead. Fit a dedicated green/yellow 2.5 mm² copper lead from the plate PE stud to the power enclosure PE star and an independent strap from that stud to the frame. Use tinned copper crimp rings, M5 locking hardware and external-tooth star washers. Use 6 mm² flexible braid at every moving or removable guard, with a captive first-make last-break PE connection on removable sheets. Prepare bare metal under the ring terminals and use a serrated washer and locking nut. Never rely on the twelve foot bolts. From the ELC-PWR PE stud bond each deck half, every extrusion including short ties, legs, filter rails, each metal carrier, every metal panel, door tube, hinge, lid, guard, hood and exposed bracket. Use dedicated lugs, serrated washers at prepared conductive seats and flexible straps on removable or moving parts. Anodising and hinges cannot serve as the return path.
2. Have the qualified tester zero the leads and perform ET-01 from the inlet PE pin to each part with a calibrated bond tester under the applicable IEC/UL 61010-1 §6.5.2 procedure. For the plug-connected cell apply the greater of 25 A or twice rated input current for 60 s per §6.5.2.4 after confirming the applicable supply configuration and edition. Record instrument, test current, duration, locations and resistance. Repeat with doors open and closed. **Reject any reading above 0.10 Ω** per ELC-PWR-R17. A continuity buzzer alone cannot qualify the bond.
3. Keep operation inhibited until ET-02/03 and the [safety test matrix](../../../../safety/units/hazard-analysis/02-design/interlocks.md) pass. Verify the front locks retain until hardware confirms arm power off and guarded hazards are safe. Verify the wet switch signals within 30 ms and the required stop within 100 ms. Test restart inhibition, emergency stops, exhaust and containment. Log each result.
4. Require the R14 guard tests (30 N with Ø12 probe and 5 J impact) without hazardous access, release, cracking or loss of interlock function, the interlock holding-force check and full arm clearance. Confirm +2 to +5 Pa in the specified closed condition. Recheck deck flatness and torque marks. Stop on damage, loose contact or failed tests.

Next, record the measured results in the [enclosure build log](build-log.md). Leave sign-off to the owner.
