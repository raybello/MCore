# WET-EXH · Extraction and containment — Design

Plane: [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) (WET-EXH). Requirements: `../01-requirements/requirements.md`.
Calcs: `calcs/exh_calcs.py` → `calcs/exh_calcs_output.txt` ("calc X" below). Parameters: `calcs/exh_params.py`.
CAD: `cad/exh_cad.py` → `cad/export/WET-EXH.step` + `.glb` (ADR-0018; unit frame = bench frame, placement [0, 0, 0]).
FMEA: `fmea.md`. BOM: `bom.csv`. Images: `img/`.

![WET-EXH cutaway with context](img/cutaway_context.png)

*Cutaway (roof, front wall, cabinet top and door hidden): HDPE sub-enclosure x 42–285, y 552–808, 400 mm high;
exhaust plenum low on the left with the Ø110 spigot through the wet-side panel; arm shutter on the cell side of the
arm-side wall; under-deck chemical cabinet with three segregated drawers (orange = oxidiser, brown = iodide,
blue = solvent). Context, not WET-EXH parts: WET-BNC bowl envelope Ø157 (blue), wafer and paddle at the ARM-INT
hand-off, the deck section, the left panel and the site duct with the airflow switch.*

## 1. Concept and why
| Decision | Chosen | Rejected and why |
|---|---|---|
| Fan position | **Off the cell, at the discharge end** of the site duct (wall or window terminal) | In the cell: a fan in the cell pushes the duct downstream of it above room pressure, so a duct leak inside the building would push vapour out; it also costs 1.5–2.5 kg of the 7 kg cap and its noise sits at 1 m from the cell (FRM-ENC-R09). At the discharge end the whole duct is under suction |
| Fan type (R02, ADR-0022) | **Site-supplied** to the interface spec of §15 (calc N); **prototype: AC Infinity Cloudline PRO S4** (EC in the air stream, IP44, $89.99), owner-accepted risk | Plastec P15SS4P033 PP blower ($1,499, meets the old R02 as written): rejected on cost by the owner; Fantech Rn2EC ($346): polycarbonate housing; EC fans with the motor in the stream are allowed only under the ADR-0022 conditions |
| Containment of the arm opening (R01) | **Pneumatic shutter** in the arm-side wall, open only for a hand-off | No shutter: a 150 × 100 mm opening into a sub-enclosure 5 Pa below the cell carries ≥ 60 m³/h out of the cell at all times; the FFU (32–97 m³/h) cannot hold the cell positive and R01's 5 Pa is not reachable (calc B2) |
| Bottles | **Under-deck chemical cabinet** (FRM-BAS-R16 WASTE zone), 3 segregated drawers, extracted by its own branch | In the sub-enclosure: the floor (245 × 243 mm) is taken by the bowl (calc A4); bottles there would leave no room for segregated containment |
| Vapour pickup | **Low slot** (z 62–87 above the deck) along a plenum on the left wall, plus a Ø50 port for the WET-BNC bowl exhaust | High pickup: acetone vapour is 2.0× heavier than air (MW 58 vs 29), it collects at the floor |
| Airflow proof (R02, R08) | **Orifice plate (Ø80 in DN100) + Dwyer 1910-00 diaphragm switch** across it, outside the cell | Static-pressure switch on the duct: a blocked inlet raises the suction and reads as "OK". Thermal flow switch: electronics in the duct, needs an IS barrier. The orifice reads flow², fails safe in every direction (calc D5) |
| Leak sensing (R13) | **Optical point sensors** (prism, PVDF/PTFE body), 1 per compartment | Conductive probes and rope: blind to acetone and IPA |

## 2. Layout (bench frame, mm; deck top z 186.18)
| Item | Position | Source |
|---|---|---|
| Sub-enclosure outer | x 42–285, y 552–808, deck to deck + 400 | ICD-01 §1.3, R07 (PM decision option (a)); placements envelope |
| Arm-side wall | HDPE 6.35, outer face **x = 285.0** (was 300.0), top **400.0** above the deck | R07, calc M |
| Arm opening | y 587–737, z 135–235 above the deck (150 × 100) | calc B1, `cad/handoff_clearance.txt` |
| Shutter + cylinder | x 285–304 (cell side; was 300–319), travel 120 mm down to open, cylinder top 312 above the deck | calc I3, M |
| Left collar frame | x 42–48.35, aperture y 572–788, z 20–380, EPDM gasket on the FRM-ENC sealing face x = 40 | ICD-10 §10.5; Q4 |
| Exhaust plenum | x 48–110 (was 118), y 565–800, z 10–160 above the deck; slot y 580–780, z 62–87; bowl port Ø50 at (y 690, z 120) | calc C |
| Spigot | DN100 PP-HT, OD 110, centre y 730, z 85 above the deck (bench z 271.2), to x = 2 | ICD-10 §10.4 |
| Floor tray | x 112–277, y 560–800, 60 high (one-piece PP) | calc G3 |
| Make-up grille (FRM-ENC part) | wet-side panel, y 580–780, z 200–380 above the deck (200 × 180 gross, 50 % free, ISO coarse pad) | calc B2, R05 |
| Chemical cabinet | x 25–325, y 560–805, bench z 0–125; door on the left face with a 100 × 30 vent; Ø50 branch at (y 780, z 100) | FRM-BAS-R16; calc G |
| Bowl (WET-BNC allocation) | outer Ø ≤ 157 at the hand-off **(195, 690)** (was 210): 5.2 mm to the wall inner face x 278.65, 6.5 mm to the plenum x 110 | calc A4 |

Cell context (`img/cell_context.png`, `python3 tools/assemble_cell.py`): WET-EXH loads from its STEP with 0 new
warnings (the only warning is the existing ARM-RCK ↔ CUR-HOT overlap).

![Assembly, closed](img/assembly.png)

## 3. Air design (R01, R02, R05) — calc B2, C
The network (fan curve, duct and fittings, orifice, plenum slot, grille with filter, opening or shutter leakage,
cell with FFU and leakage) is solved for shutter closed/open × FFU low/nominal/high × filter clean/dirty:

| Result | Value | Requirement |
|---|---|---|
| Total extraction (cell spigot + cabinet branch) | **145–151 m³/h** in every state (operating point ≈ 148 m³/h at 146 Pa) | R02 ≥ 120 → **met**, margin 23 % |
| Sub-enclosure below the cell, shutter closed | **12.7–24.8 Pa** | R01 ≥ 5 Pa → **met** (2.5× at the worst state) |
| Face velocity, shutter open | **1.37–1.70 m/s** inward | R01 ≥ 0.4 m/s → **met** (3.4×) |
| Grille share with the shutter closed | 92 % of the sub-enclosure flow; the full extraction passes the grille at 31 Pa with a dirty filter, fan reserve 56 Pa | R05 → **met** |
| Cell pressure while the shutter is open | −2.2 Pa (FFU low) … **+0.2 Pa (FFU high)** | allocation: FFU high during each hand-off (§10) |
| Duct velocity | 4.9 m/s in DN100 (ID 103.6) | ICD-07 (4.2 m/s at 120 m³/h) |
| Loss budget at 148 m³/h | grille 14 · slot + spigot 44 · orifice 26 · site duct 4 m + 3 elbows + terminal 62 = 146 Pa | fan curve 145 Pa |

Sensitivity: with the fan curve 25 % weaker than modelled the flow is 124 m³/h, still ≥ 120; at 50 % it is 101 m³/h
and the airflow switch trips (calc B2.7). A 4-in PVC blast gate sets the commissioning flow (calc B2.8). The fan curve
shape is UNVERIFIED (parabola through the catalogue end points); the M3 commissioning measures the real point.

## 4. Airflow proving and WET PERMIT (R02, R08, R09) — calc D, F
* **Sensor:** Ø80 mm sharp-edged orifice plate (HDPE 3.18 disc between two DN110 PP-HT sleeves, β = 0.77) in the riser
  just outside the wet-side panel, **downstream of the wye** where the cabinet branch joins, so it measures the total
  flow. Taps 1 D upstream and ½ D downstream (ISO 5167-2 D and D/2 taps) to a Dwyer **1910-00** (17–37 Pa range) on the
  outside of the left panel. Δp = 31.7 Pa at 100 m³/h, 69 Pa at the operating point.
* **Setpoint:** falling trip at **100 m³/h** (31.7 Pa). The SAF-HAZ worst-case spill needs ≥ 90 m³/h for ≤ 25 % LEL
  (calc E3), so the trip is 11 % above the limit flow; the switch remakes at ≈ 115 m³/h, below the 145 m³/h minimum
  operating flow (no chatter).
* **Wiring:** normally-open contact, closed = flow proven, in the WET PERMIT input loop (ELC-PWR-R03, ICD-09 §9.9), status
  `airflow` to the IOB (ICD-09 §9.6). Wire break or switch failure opens the loop (fail-safe). 24 V at ≥ 10 mA wetting
  current (silver contacts; gold-contact variant preferred, UNVERIFIED availability).
* **Purge (R09):** WET PERMIT returns only after `airflow` has been closed continuously for **30 s** (on-delay timer in
  the WET PERMIT input, ELC-PWR allocation). At the trip flow the sub-enclosure gets 30 volume changes and the cabinet
  58 in 30 s (calc F); R09 asks ≥ 5.
* **Proof test:** SW-ORC switches the fan off for 10 s at every start-up and expects `airflow` and `wet_permit` to drop
  (FMEA F-EXH-08). It detects a stuck switch, the one latent failure. IT-05 (SAF-HAZ) repeats it with a blocked duct at
  M3 and M5.
* **Monitoring (not a safety function):** Sensirion SDP810-125Pa on the IOB I²C expansion, outside the cell next to the airflow switch (moved off the arm-side wall, calc M),
  logs cell − sub-enclosure Δp (R01 evidence, SYS-019) and warns below 8 Pa.

## 5. Solvent vapour and LEL margin (R06, R12) — calc E
EPA RMP pool-evaporation model × 3 (the SAF-HAZ calc 3 basis: 30 °C room plus local air speed), acetone (LEL 2.5 %)
and IPA (2.0 %):

| Case | Pool | Flow | % LEL | Limit 25 % |
|---|---|---|---|---|
| Acetone, SAF-HAZ basis (whole WET footprint 0.099 m²), in the duct | 0.377 g/s | 148 m³/h operating | **15.2** | met, 1.6× margin |
| same, at the airflow-switch trip | | 100 m³/h | **22.4** | met (worst case) |
| Acetone, whole sub-enclosure floor (0.060 m²), inside the sub-enclosure at trip | 0.23 g/s | 76 m³/h | 17.1 | met |
| Acetone, floor tray (0.041 m²), inside the sub-enclosure at trip | 0.157 g/s | 76 m³/h | 11.8 | met |
| Acetone, cabinet solvent drawer (0.022 m²) at trip | 0.084 g/s | 24 m³/h | 21.2 | met (R12) |
| IPA, SAF-HAZ basis, at trip | 0.071 g/s | 100 m³/h | 5.1 | met |
| Normal process: 5 ml acetone puddle in 60 s | 0.066 g/s | 148 m³/h | 2.7 | met |

**LEL margin:** at the operating flow the worst modelled spill reaches 15.2 % LEL in the exhaust, **6.6× below the
LEL**; at the lowest flow at which WET PERMIT can exist it reaches 22.4 %, **4.5× below the LEL**. Normal processing is
at 2.7 % LEL (37× below). Without extraction the margin is gone (SAF-HAZ calc 3: 8.7 % v/v in the whole cell), which
is why WET PERMIT, not dilution, is the protection, and why nothing in the vapour spaces can ignite (§7).

The one combination outside the 25 % line is the SAF-HAZ 0.099 m² pool **inside** the sub-enclosure at the trip flow
(28 %): that pool is larger than the sub-enclosure floor (0.060 m²) and cannot exist there; the duct value for it is 22.4 %.

## 6. Containment, segregation and waste (R03, R04, R11, R13) — calc G
* **Cabinet drawers:** three one-piece moulded PP trays, inner 280 × 66 / 66 / 79 × 92 mm, side by side in the cabinet
  (229 of 239 mm). Each holds the stream's supply and waste bottles: oxidiser (250 + 500 ml), iodide (250 + 500 ml),
  solvent (2 × 250 + 237 ml waste jar). Free volume 846 / 846 / 1076 ml vs ≥ 825 / 825 / 811 ml → **≥ 110 % per compartment**. The
  drawers slide out through the cabinet door; bottles are never lifted over a tray wall inside the cabinet.
* **Bottles:** low-form HDPE, ≤ 95 mm tall (bottle + 20 mm cap fitting plus the 2.5 mm drawer floor fits the 118.6 mm inner height), rectangular so
  they fit the drawer width (500 ml: 62 × 100 mm), caps colour-coded per stream (orange, brown, blue) with **keyed
  fittings** per stream, GHS labels per SDS (SAF-HAZ-R11). **Solvent waste (owner decision 2026-12-21, PR #114):** a round
  237 ml (8 oz) natural HDPE wide-mouth jar, 70-400 neck, Berlin Packaging PLD-06536 ($0.99), Ø 73.4 × 77.5 mm (fits the
  79 mm solvent tray), with a Wheaton 239244 PP 70-400 cap with a PTFE-faced liner ($3.33 each in a pack of 48); HDPE and
  PP are rated for acetone, IPA and PGMEA at room temperature (Thermo Nalgene chemical resistance guide). Its float (SF-07)
  sits at the 200 ml level: one 10-wafer run puts 100 ml in it (SAF-HAZ calc 1), and the operator empties it at the end
  of every run (SOP S2). Waste caps carry the drain inlet, a vent to the cabinet
  (extracted) and the level float.
* **Floor tray** (sub-enclosure): one-piece PP 165 × 240 × 60 under the bowl; 976 ml free ≥ 275 ml (one 250 ml
  supply bottle pumped in by a burst line before the pot vents).
* **Total:** 3743 ml of containment for the 2317 ml of liquid in the cell (162 %). The aqueous stream is outside the
  cell (WET-EXH-R17, PM decision Q2): inside, no segregated 2.2 L compartment fits anywhere in the WET zone (calc G5).
* **Aqueous station (R17):** on the bench next to the wet-side panel (outside the cell outline, site space), a one-piece
  PP tray ≥ 4.4 L (110 % of 2 × 2 L) holds a 2 L PP DI-water bottle and a 2 L PP rinse-waste bottle (a 2 L waste bottle
  holds ≈ 20 wafers of rinse at ≈ 100 ml per wafer, ASSUMED, PRC-RCP confirms). Two PVDF bulkhead unions for 1/4 in
  PFA tube in the wet-side panel at y 600 and 630, 40 mm above the deck (inside the collar aperture, so the tubes enter
  the sub-enclosure directly); a PP float switch in the rinse-waste cap to an ELC-IOB input (full → rinse inhibited).
  The DI bottle is pressurised by WET-BNC's pot line or fed by gravity/pump (WET-BNC decides).
* **Drains:** WET-BNC's drain diverter lines (one per stream, PTFE/PFA) pass the deck pass-through at (150, 575) and the
  HDPE cover FRM-BAS-P05 (holes added here), then a gland in the cabinet top, into the stream's waste cap. No shared
  drain path (R11).
* **Leak sensing:** channel L1 = 1 optical sensor in the floor-tray corner; channel L2 = 3 optical sensors, one per drawer
  at its low end (drawers sit 1° tilted toward the door). Each channel is wired fail-safe into WET PERMIT (SAF-HAZ SF-06,
  ICD-09 `leak_1`, `leak_2`). Trip ≤ 10 ml (prism wets at ~2 mm depth in the corner pocket; UNVERIFIED until IT-06).
* **Level:** 1 PP float switch (reed, 24 V, ≤ 2 mA) per hazardous waste bottle → IOB (SF-07).

## 7. Ignition sources and electrical (R10) — calc L
Nothing powered inside the sub-enclosure, plenum or cabinet except the 4 leak sensors and 3 float switches:
24 V, current-limited ≤ 25 mA, sealed IP67/IP68, no hot surface. Stored energy in their wiring is ≈ 0.09 µJ against
the 1.15 mJ minimum ignition energy of acetone (10⁴×). Fan, airflow switch, Δp transmitter, shutter valve and cylinder
are outside the vapour spaces. The fan's AC never enters the cell: it runs from a room outlet through a 24 V-triggered,
UL-listed outlet relay driven by an IOB output (DR-10: ≤ 24 V outside the power enclosure).

## 8. Strength, stiffness and safety margins — calc I
| Item | Load | Result | Margin |
|---|---|---|---|
| Arm-side wall HDPE 6.35, 256 × 400 | 157 Pa (inlet blocked, fan shut-off) | 0.29 mm, 0.13 MPa | 46× on 6 MPa allowable (creep basis) |
| Back wall HDPE 3.18, 245 × 400 | 157 Pa | 2.0 mm, 0.49 MPa | 12× |
| Roof HDPE 3.18 | 157 Pa; self weight + 1 kg | 0.96 mm; 1.2 mm | 22×; 18× |
| Cabinet top HDPE 3.18 | 157 Pa | 1.4 mm, 0.36 MPa | 17× |
| Shutter actuator Ø10 at 2 bar | 15.7 N open, 13.2 N close | vs 140 N ISO/TS 15066 hand quasi-static limit | 9× |
| Shutter vs suction | 25 Pa × 150 cm² = 0.37 N | ≪ 13 N actuator force | 35× |
| Spigot | ≤ 20 N site duct load (install guide) | 2 × M5 with 316 backing washers in 6.35 HDPE | ≫ 20 N |
| Cabinet floor | 2.9 kg liquid | on the bench, no bending | — |

Allowable 6 MPa = 25 % of the 23 MPa HDPE yield, with the 800 MPa long-term creep modulus (Matweb HDPE sheet data).

## 9. Compliance (IEC/UL 61010-1, SAF-HAZ-R04)
| Clause (61010-1 ed. 3.1) | How WET-EXH meets it | Evidence |
|---|---|---|
| 7 mechanical hazards (moving parts) | shutter force ≤ 16 N, edge inside the interlocked cell; front doors locked while the arm runs (ADR-0019) | calc I3 |
| 9 fire: limited-energy circuits, fire enclosure | only 24 V ≤ 25 mA sensors inside HB-class HDPE/PP; no fire enclosure needed for limited-energy circuits (9.4) | calc L |
| 11.2–11.3 fluids: cleaning, spillage, overflow | segregated ≥ 110 % containment per stream, overflow inhibited by level switches, leak sensors stop wet power | calc G, SF-06, SF-07 |
| 13.1 poisonous and injurious gases | extraction ≥ 120 m³/h proven in hardware; face velocity inward at every opening; duct below room pressure | calc B, D |
| 13.2 explosion and implosion | ≤ 25 % LEL with extraction proven; no ignition sources in the vapour spaces; purge before re-enable | calc E, F, L |
| 16 / 17 risk assessment | rows in `fmea.md` merged into SAF-HAZ `fmea.md` | `fmea.md` |
| 5 marking | GHS labels per bottle, ISO 7010 W021 (flammable) and W016 (toxic) on the wet door | SAF-HAZ-R11 |

The fan is a site item (ADR-0022), listed by its own maker (the prototype Cloudline is ETL/UL listed per the maker, UNVERIFIED); the installation guide (GTM-DOC) carries the §15 interface spec.

## 10. Operation (sequence, interface to SW-ORC and FW-IO)
1. Cell on → IOB switches the fan relay on → `airflow` closes → 30 s → WET PERMIT may close (with lid, leaks, key).
2. Daily proof test at start-up (§4).
3. Hand-off: SW-ORC sets the FFU high → opens the shutter (valve V20) → waits for `shutter_open` → arm enters, places
   or picks, retreats → shutter closes → `shutter_closed` → FFU back to its set point. ≤ 20 s.
4. No dispense with the shutter open (SW-ORC interlock; the hardware WET PERMIT does not include the shutter because an
   open shutter keeps inward face velocity, calc B2).
5. Airflow loss → WET PERMIT drops ≤ 1 s → pot vents, wet valves and heaters off → alarm; re-enable only after 30 s of
   proven airflow and an operator reset.
6. Waste full → that stream's dispense inhibited (SF-07); operator swaps the bottle in its drawer (SOP, SAF-HAZ).

## 11. Requirement traceability
| Req | How met | Status |
|---|---|---|
| WET-EXH-R01 | sub-enclosure + shutter; 12.7 Pa min closed, 1.37 m/s min open (calc B2) | met by analysis; T at M3 |
| WET-EXH-R02 | site interface ≥ 148 m³/h at ≥ 95 Pa at the outlet flange (calc N); prototype Cloudline PRO S4 at speed 0.91 → 145–151 m³/h (calc B2); orifice + 1910-00 switch in WET PERMIT | met by analysis (ADR-0022); T at M3 |
| WET-EXH-R03 | 3 drawers + floor tray, 3743 ml for 2317 ml in the cell (162 %); 2 leak channels | met; I, T |
| WET-EXH-R04 | 3 hazardous waste bottles in segregated drawers, float level switches, GHS labels, coloured keyed caps | met |
| WET-EXH-R05 | grille 200 × 180 in the wet-side panel, carries 92 % of the sub flow; full flow at 31 Pa dirty | met by analysis (grille is FRM-ENC's part) |
| WET-EXH-R06 | 15.2 % LEL operating, 22.4 % at trip (calc E) | met; T at M3 |
| WET-EXH-R07 | wall outer face x 285.0, mechanism ≤ 304.0, top 400.0 (CAD check); CTS-SPN path 24.9 mm to the wall, 21.3 mm to the mechanism (calc M, rule 20) | met |
| WET-EXH-R08 | trip 100 m³/h ≥ 90 m³/h limit flow; NO contact fail-safe; daily proof test | met |
| WET-EXH-R09 | 30 s on-delay; ≥ 30 volume changes | met (ELC-PWR implements) |
| WET-EXH-R10 | only sealed 24 V ≤ 25 mA sensors inside; everything else outside | met |
| WET-EXH-R11 | one drawer, drain path and cap key per stream | met |
| WET-EXH-R12 | cabinet branch 35 m³/h; 21.2 % LEL at trip | met |
| WET-EXH-R13 | optical sensors, 2 channels | met by design; T (IT-06) |
| WET-EXH-R14 | HDPE, PP, PP-HT, PVDF/PTFE sensors, A2 fasteners outside the liquid path | met |
| WET-EXH-R15 | 6.13 kg in the cell (calc J); fan off the cell (−60 W on the cell budget); ≤ 45 dBA allocation | met by analysis; noise T at M3 |
| WET-EXH-R16 | pneumatic shutter, 2 reed sensors, 16 N, outside the vapour space (x 285–304) | met |
| WET-EXH-R17 | bench-side PP tray ≥ 4.4 L with 2 × 2 L bottles, 2 PVDF bulkheads, rinse-waste float switch (§6) | met by design |

## 12. Open questions (each with a recommendation)
Decisions 2026-12-14 (Project Manager under owner delegation; `03-review/review.md`): **Q2 aqueous stream outside the
cell (R17), Q4 accepted, Q6 accepted (ELC-IOB expansion board).** **Q1 corrected and Q5 changed** by the PM's option (a)
after the merged CTS-SPN path study: wall x ≤ 285, mechanism x 285–304, hand-off (195, 690), bowl Ø ≤ 157 (§14). Q3 is
decided by the owner (ADR-0022, §15).

| # | Question | Recommendation | To |
|---|---|---|---|
| Q1 | The shutter and its cylinder sit on the cell side of the arm-side wall at x 300–319 (inside the WET zone, ≤ 312 mm above the deck). R07 limits the **wall**; is the mechanism allowed there? It takes 19 mm of the 155 mm ARM-INT wall clearance | **Yes**: the arm keeps ≥ 136 mm (ARM-INT-R02 needs ≥ 20); ARM-INT re-runs its pose check with the shutter box at its next CAD update | PM |
| Q2 | The aqueous stream (DI supply 1 L, rinse waste 1 L) does not fit in segregated containment in the WET zone. Where does it go? | **Outside the cell**: two 2 L PP bottles in a PP tray on the bench next to the wet side, connected through a bulkhead in the wet-side panel; in-cell liquid drops 4480 → 2480 ml. Alternative: halve both to 500 ml (5 wafers between empties) | PM (WET-BNC, SAF-HAZ inventory) |
| Q3 | Fan cost ($1,499 Plastec) | **Owner decision 2026-12-14 (ADR-0022):** buyers supply their extraction to an MCore spec (§15); the prototype uses an AC Infinity Cloudline PRO S4 (~$90) with owner-accepted risk | owner (decided) |
| Q4 | ICD-10 §10.5 makes the cell panels the sub-enclosure's outer left and back walls. This design adds its own back wall and seals a collar to the left panel. FRM-ENC must give a flat sealing face at x = 40 around y 552–808, z deck–deck + 400 (the cage rail is not flat there) | **Accept**: own back wall (+0.3 kg) keeps acetone vapour off the 6 mm two-wall PC; FRM-ENC adds an HDPE sealing frame on the cage | PM (FRM-ENC, PGM-REQ ICD-10 change) |
| Q5 | The bowl outer diameter is limited to 157 mm by the arm-side wall at x ≤ 300 around the ARM-INT hand-off (210, 690) | **Accept** for WET-BNC (Ø100 wafer + 28 mm splash gap per side); if WET-BNC needs more, move the hand-off to x ≤ 195 (ARM-INT re-check) rather than the wall | PM (WET-BNC, ARM-INT) |
| Q6 | The extraction adds one valve output (shutter V20) and 5 inputs (2 shutter, 3 level) to ELC-IOB, already short (ICD-07 G-17, ICD-09 09-3) | **Take them on the ELC-IOB expansion board** recommended in ICD-07 §7.5 | PM (ELC-IOB) |

## 13. Allocations to other units
| To | Allocation |
|---|---|
| WET-BNC | bowl Ø ≤ 157 at (195, 690); bowl exhaust Ø50 hose to the plenum port, ≤ 30 m³/h; supply bottles in the cabinet drawers (≤ 95 mm tall); drains one per stream through the pass-through; pot relief to the bowl |
| ELC-PWR | WET PERMIT inputs `airflow` (NO contact), `leak_1`, `leak_2`; 30 s on-delay before WET PERMIT returns |
| ELC-IOB | on the expansion board (Q6): inputs `shutter_open`, `shutter_closed`, `level_OX/IOD/SOL`, `level_AQ` (R17); output V20; also `airflow`, `leak_1/2` status, output `fan_run`, I²C SDP810 |
| FRM-ENC | 2 × Ø22 bulkhead holes for the aqueous lines at (y 600 / 630, deck + 40) (R17); wet-side door with the 200 × 180 grille (50 % free, ISO coarse pad holder), Ø112 and Ø52 holes at (y 730, bench z 271) and (y 780, bench z 100), sealing face at x = 40; skirt opening for the cabinet door x = 25, y 564–801, bench z 2–121; FFU high on request (SW-ORC); noise allocation ≤ 45 dBA |
| SW-ORC | §10 sequence; daily proof test; no dispense with the shutter open |
| GTM-DOC | install guide: duct ≤ 4 m and ≤ 3 elbows to the outlet, fan at the discharge end ≥ 3 m from the cell, room outlet for the fan, outlet away from air intakes |

## 14. Arm-side wall at x ≤ 285 (PM decision option (a), 2026-12-14) — calc M
The CTS-SPN hand-off merged in PR #51 retreats 60 mm along heading 68° turned 4° toward +X. Re-run with this unit's real
bodies (`calcs/wet_arm_check.py`, the PR #51 path study with the ARM-INT model on main, 2 mm steps, continuous IK):

| Geometry | Arm to WET wall | Arm to shutter mechanism | Rule 20 mm |
|---|---|---|---|
| Before: wall x 300, mechanism x 300–319 | 20.5 mm | **7.5 mm** (retreat 30 mm) | fail |
| After: wall x 285, mechanism x 285–304 | **24.9 mm** (retreat 60 mm) | **21.3 mm** (retreat 32 mm) | **pass** (path score 0.04) |

The earlier Q1 answer ("≥ 136 mm") was measured only on the WET hand-off, not on the coater retreat; it is corrected.

* WET hand-off moved to **(195, 690, 150)**: ARM-INT end points pass (score 0.06; joint margin 17.4°, 29.9 mm to its own
  station, 47.2 mm to the mechanism). ARM-INT's straight 130 mm retreat from there has joint margin 10.6° but passes
  **18.8 mm** from the CTS lid (at 210 it fails on joint margin 9.5°): re-teaching it is an ARM-INT build-stage item.
* The paddle still crosses the wall plane at y 662.5, so the opening (y 587–737, z 135–235) and its 22–23 mm side
  clearance are unchanged (`cad/handoff_clearance.txt`).
* Air (calc B2, C, D): unchanged. The network does not depend on the 5 % smaller volume: 145–151 m³/h, cell − sub
  ≥ 12.7 Pa, face velocity ≥ 1.37 m/s, switch trip 100 m³/h. LEL (calc E): worst 15.2 % operating, 22.4 % at trip
  (unchanged; the floor pool is smaller). Purge (calc F): ≥ 32 volume changes in 30 s.
* Containment (calc G): drawers unchanged; floor tray 165 × 240 × 60 = 976 ml (≥ 275); total 3677 ml = 148 % (3743 ml = 162 % since the 237 ml solvent waste jar, 2026-12-21).
* The Δp transmitter left the arm-side wall (it sat at x 300–318) and is now outside the cell next to the airflow switch.
* Mass 6.13 kg (calc J).

![before/after, top](img/wall285_diff_top.png)

## 15. Site-supplied extraction (ADR-0022, owner decision 2026-12-14) — calc N
**For the user documentation (install guide, GTM-DOC) and ICD-07.** Interface point: the downstream flange of the
cell's orifice holder, on the outside of the wet-side panel (Ø110 PP-HT socket). MCore supplies everything upstream:
sub-enclosure, plenum, spigot, cabinet branch and wye, orifice and airflow switch. The buyer supplies everything
downstream: duct, fan or house exhaust, and outlet.

| Item | Requirement |
|---|---|
| Flow and suction | ≥ **148 m³/h** with ≥ **95 Pa** suction at the interface (91 Pa needed with an end-of-life filter, calc N1), plus the site duct losses; the reference install (4 m DN100, 3 elbows, terminal with backdraft damper) needs 147 Pa in total at 148 m³/h |
| Adjustment | speed control or a blast gate so the commissioning flow can be set to 145–151 m³/h (WET PERMIT trips below 100 m³/h) |
| Motor | brushless (EC) or induction, **no brushes or commutator**; sealed ≥ IP54 (the prototype's IP44 is an owner-accepted exception) |
| Location | at the discharge end, so the duct inside the building is under suction; any positive-pressure duct after the fan is sealed and runs outdoors; outlet away from air intakes |
| Materials | wetted parts resistant to acetone, IPA, PGMEA, iodine and NOx traces: PP, PE, PVDF, PTFE, stainless or epoxy-coated steel; not ABS, PC or PVC housings (chemical-resistance chart: Cole-Parmer chemical compatibility database) |
| Static | metal duct and housings bonded to protective earth; no ungrounded conductive parts in the air stream |
| Vapour at the fan | ≤ 22.4 % LEL worst case (calc E/N4); normal process 2.7 % LEL |
| Power | the fan runs from its own room outlet, switched by the cell's 24 V outlet relay (or always on); no AC through the cell |
| Unchanged in the cell | airflow switch (orifice + 1910-00, trip 100 m³/h), WET PERMIT, 30 s purge, daily proof test, LEL limits |

**Prototype fan (owner-accepted risk):** AC Infinity Cloudline PRO S4 ($89.99): EC motor, IP44, 205 cfm free air,
223 Pa max, 28 dBA. At speed 0.91 it gives 145–151 m³/h on this system; at full speed it has 183 Pa at 148 m³/h, a
37 Pa reserve (calc C4). Its housing and impeller plastic is not published. Mitigations, also in the build plan and the
SAF-HAZ follow-up items:
* Identify the plastic on receipt and record it.
* Run an acetone coupon test on a housing sample, or inspect after the first 50 solvent cycles.
* Inspect quarterly for crazing or softening, and replace on any sign.
* The 22.4 % LEL worst case and the hardware WET PERMIT are unchanged.
