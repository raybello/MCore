# FRM-ENC · Enclosure, doors, interlocks, fan filter — Requirements

Plane: [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC). Gate M3. plan.md 7.1.2 (v1.2).

Seeded from plan.md on scaffold and refreshed 2026-12-14 by agent:claude-frm-enc to plan.md v1.2. R02 (guard
locking, ADR-0019), R03 (wet make-up air excluded from the FFU balance, WET-EXH-R05), R08 (thermal partition, gap G-09)
and R09 (noise, gap G-15) were added to plan.md after the scaffold. R01–R06, R08 and R09 keep the plan.md targets word
for word. R07 was reserved by plan.md v1.2 (change log row 22) for the gap G-01 protrusion rule; this unit writes it.
R10–R19 are derived requirements from ICD-10 (draft), ADR-0017, ADR-0019, ADR-0022, the SAF-HAZ FMEA and interlock
specification, ARM-INT-R02/R16 and the WET-EXH allocations. Notes clarify how a target is read and measured but never
change it. IDs are never renumbered.

## Concept
A 2020 aluminium cage stands on the 40 mm perimeter band of the FRM-BAS deck (ICD-10 §10.2) and carries polycarbonate
panels inside the 1000 × 850 mm footprint up to ≤ 1100 mm above the bench. Two front doors with guard locking and a
wet-side chemical door give access. A HEPA H13 fan filter unit in the roof supplies the cell and keeps it a few pascals
above the room; the wet sub-enclosure (WET-EXH) draws its make-up air from the room. Sensors log temperature and
humidity, amber light keeps resist steps safe, and the enclosure keeps the precision zone thermally quiet and the cell
under the noise limit.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-ENC-R01 | Envelope | 2020 cage to ≤ 1100 mm above bench; panels: 4 mm solid polycarbonate on the 2 front doors and the wet-side door window (SendCutSend), 5 mm clear solid PC on fixed fields and roof with 1 mm packing, existing 4.5 mm fragment shields retained, 6 mm two-wall skirt only; amber-tinted film on viewing areas and on every panel that passes room light (DR-11) | I |
| FRM-ENC-R02 | Doors | 2 front doors + 1 wet-side chemical access door, coded non-contact safety switches (PL d class); front doors with guard locking (locked until the arm is parked, ADR-0019) | T |
| FRM-ENC-R03 | Air | top HEPA H13 fan filter unit (~300 × 300 mm), 0.1–0.3 m/s downflow, +2–5 Pa vs room; the wet sub-enclosure takes its make-up air from the room (WET-EXH-R05) and is excluded from the FFU balance | T |
| FRM-ENC-R04 | Environment | 3 temperature + 1 humidity sensors logged; alarm if precision zone > ±0.5 °C | T |
| FRM-ENC-R05 | Light | amber LED strip lighting, dimmable | I |
| FRM-ENC-R06 | Service | every station reachable with doors open; panels removable without tools in ≤ 2 min | D |
| FRM-ENC-R07 | Protrusions (gap G-01) | nothing of the cell (enclosure, skirt, handles, hinges, switches, FFU) beyond the 1000 × 850 mm footprint or above 1100 mm, with the deck at its nominal height **and** with the feet fully up (+10 mm, FRM-BAS C2), except the declared items: the WET-EXH Ø110 exhaust spigot and duct and its Ø50 cabinet branch (ICD-10 §10.4), the WET-EXH-R17 aqueous lines, and the mains/air/data entries at the right side panel (ICD-07). Door swing is not a protrusion, but its swept area is declared for the install guide | I |
| FRM-ENC-R08 | Thermal partition | partition between the PRS zone and the CUR hotplate, the PSUs and the PC, sized by a heat-load analysis so the precision zone meets SYS-013 (side-to-side change at the fine stage ≤ 0.89 K / 10 min, PRS-FST calcs §F; ICD-10 §10.7) | A, T |
| FRM-ENC-R09 | Noise | SYS-023 ≤ 60 dBA at 1 m during processing: dBA allocated to the FFU, the extraction fan and the vacuum pump (under-deck zone x 345–485, y 600–800, FRM-BAS-R15/R16); under-deck skirt or lining if needed (ICD-10 §10.6); sound-level test at M3 | A, T |
| FRM-ENC-R10 | Arm clearance | with the real enclosure parts (cage, panels, roof, FFU, hood, door hardware, sensors, lights) in the ARM-INT pose study: arm links and tool ≥ 30 mm from the enclosure inner faces and roof and ≥ 20 mm from every other enclosure part, along every hand-off path (approach, hand-off, release, retreat; 2–4 mm steps, continuous IK), for every target in ARM-INT `scene.py` with the station designs on main. Roof inner face ≥ 686 mm above the deck over the arm working volume (ICD-10 §10.1) and ≥ the ARM-INT allocation of 794 mm wherever the arm reaches (ARM-INT-R02 note) | A |
| FRM-ENC-R11 | Mass | Complete cage ≤39.4 kg including keys, packers, doors, wiring, PE and FFU (≤3.5 kg). M3 38.75 plus 0.65 kg assembly allowance. Reason recorded as “owner decision 2026-12-25: clear walls, heavier accepted”. Base R12 remains 32 kg and SYS-024 remains 170 kg. | A, I |
| FRM-ENC-R12 | Fragment barrier (SAF-HAZ M-06) | every panel in a direct line from a spinning chuck (CTS-SPN, WET-BNC) to the operator side (front, wet side) is ≥ 4 mm solid polycarbonate and stops a wafer fragment thrown at the maximum spin speed with a factor ≥ 2 on energy (second barrier behind the bowl and locked lid, SF-04) | A |
| FRM-ENC-R13 | Flammability (SAF-HAZ F-03) | panels and partition parts have a UL 94 rating at their actual wall thickness (two-wall included) of HB or better; no heater surface within 30 mm of a panel (DR-06); metal (non-combustible) parts over the hotplate; IEC/UL 61010-1 clause 9 mapping in design.md | I, A |
| FRM-ENC-R14 | Strength (IEC/UL 61010-1 cl. 8) | panels, doors and their fixings withstand the clause 8.2.1 static test (30 N, Ø12 mm rod) and the clause 8.2.2 impact (5 J) without opening a gap ≥ the test finger or losing guard function; guard-locking holding force ≥ 1000 N (EN ISO 14119 hinged guard) and ≥ 2 × the arm's push force; roof members carry the FFU with ≤ 1 mm sag | A, T |
| FRM-ENC-R15 | Safety-function timing | door opening is detected and signalled to the ELC-PWR MAIN relay within the SAF-HAZ allocation (switch ≤ 30 ms of the 100 ms SF-02/SF-03 budget), **or** the door stays locked until every hazard it guards is already off (the allocation then does not apply to that door); guard-lock release only on the hardware "arm power off" state (SF-11, ADR-0019); manual emergency release from inside is not needed (no whole-body access) but an auxiliary release with a tool exists on every locked door | T, A |
| FRM-ENC-R16 | Wet interfaces (WET-EXH allocations, ICD-10 §10.4/10.5) | a flat sealing face at **x = 40** around y 552–808, z deck…deck + 400 for the WET-EXH collar gasket; the 200 × 180 mm make-up grille (y 580–780, z 200–380 above the deck, 50 % free, ISO coarse pad holder) on the wet side; Ø112 hole at (y 730, bench z 271) for the Ø110 spigot; 2 × Ø22 bulkhead holes at (y 600 / 630, deck + 40) (WET-EXH-R17); skirt opening for the chemical cabinet door x = 25, y 564–801, bench z 2–121 and a Ø52 hole at (y 780, bench z 100); the FFU can be commanded to high during a WET hand-off (≤ 20 s) | I |
| FRM-ENC-R17 | Electrical | everything on the enclosure is ≤ 24 V DC (DR-10): FFU fans, lights, sensors, door switches; every conductive cage part and every door bonded to PE with ≤ 0.1 Ω (IEC 61010-1 6.5.2; SAF-HAZ E-02, ET-01); FFU speed, lights and sensors on ELC-IOB (ICD-06, ICD-09) | T, I |
| FRM-ENC-R18 | Air-balance robustness | the FFU closed loop holds +2–5 Pa at the set point with the cell leakage up to 2 × the design estimate and the WET shutter closed; with the shutter open (WET hand-off) the cell does not fall below −1 Pa for more than the hand-off time (R03; risk R14) | A, T |
| FRM-ENC-R19 | Cost | the enclosure BOM is stated against the plan.md section 9 "Frame + enclosure" allocation ($900–1600, shared with FRM-BAS) and any overrun is flagged to the owner before ordering | A |
| FRM-ENC-R20 | Lateral restraint | Under the FRM-STD S9 200 N quasistatic load at each upper corner in either horizontal axis, each horizontal displacement and change of wall diagonal ≤0.80 mm relative to the deck. Reserve 0.20 mm for initial lateral alignment within the ±1 mm [PSENmlock mini limit](https://www.pilz.com/download/open/PSEN_mlm_1_ba_1_12_12_2_1005801-EN-05.pdf). Check vertical offset separately ≤0.25 mm. No release, permanent set, door contact or loss of the pressure seal. Test with doors open and closed. | A, T |

### Notes and clarifications (do not change the targets above)
* **R01**: "4 mm" solid PC: SendCutSend stocks polycarbonate at 0.177 in (4.5 mm) as its nearest thickness ≥ 4 mm
  (design.md §8); 4.5 mm meets "4 mm" as a minimum. The amber film is needed on the clear solid panels and on the
  clear panels, which pass diffuse room light.
* **R02**: the plan asks for guard locking on the front doors only. The wet-side door uses a coded non-contact switch;
  R15 sets its timing.
* **R03**: "+2–5 Pa" is read at the FFU set point with the doors closed and the WET shutter closed (ICD-10 §10.8);
  "0.1–0.3 m/s" is the range the FFU can run in (face velocity at the filter). The FFU speed is closed-loop on the
  cell Δp (design §4), so the downflow is whatever holds the set point inside that range.
* **R08**: "partition" is read as whatever physical separation the heat-load analysis shows is needed; design §6 shows
  why a full-height wall at the PRS zone edge (x = 620) is not possible (the arm crosses it at z 223–674 mm above the
  deck over y 197–498) and what is used instead.
* **R10**: the 30 mm (walls) / 20 mm (other bodies) / 10 mm (own station) rules are ARM-INT `study.py` (CLR_WALL,
  CLR_OTHER, CLR_OWN) and the Project Manager rule of the CTS-SPN review (whole path, not only end points).
* **R11**: the current 39.4 kg allocation includes the panel fasteners and electrical jumpers. Check the complete assembly on a scale.
* **R12**: the wafer fragment is half a 100 mm wafer (4.8 g) at the tip speed of the fastest chuck.

## Dependencies
| On | What | Where |
|---|---|---|
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | 40 mm band, 38 Ø6.6 band holes at 20 mm inset over the 2020 top slots, deck top 186.18, under-deck zones, frame rails for the skirt | ICD-10 §10.2, §10.6; FRM-BAS design R13, R16 |
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | pose study model and targets; wall/roof allocations (40 mm, 794 mm); park pose; Cat 1 stop and K5 state for guard locking | ARM-INT-R02, R12, R16; `02-design/calcs` |
| WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)) | collar, grille, spigot, bulkheads, cabinet door, ≤ 45 dBA allocation, FFU high during the hand-off | WET-EXH design §2, §13; ADR-0022 |
| CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)) | hotplate position (140, 458), heat output, lid envelope | CUR-HOT design; `cur_thermal_output.txt` |
| CTS-SPN ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)), WET-BNC ([MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)) | spin speeds and bowl positions (fragment barrier) | CTS-SPN design; ICD-01 |
| PRS-MFR ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)), PRS-FST ([MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/)) | PRS height 719 above the deck; 0.89 K / 10 min allowance | ICD-08 8.9-5; PRS-FST calcs §F |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)), ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | safety relay inputs, guard-lock release, PE bonding point, FFU/light/sensor I/O | ICD-09; ADR-0019 |
| SAF-HAZ ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) | SF-02, SF-03, SF-11, SF-13; FMEA M-01, M-06, F-03, E-02; compliance path | `interlocks.md`, `fmea.md` |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-10 (draft, owner signs with this unit's 03-review); plan.md fold-in of R07 and R10–R19 | `00-program/interfaces/ICD-10-frame-enclosure.md` |

## Open questions
Answered in 02-design (design.md §13) with a recommendation each; the decisions are recorded in 03-review.
1. **Mass (ADR-0017).** Two-wall sheet mass (1.3 kg/m²) and wet-door window area (0.3 m²) were UNVERIFIED in the
   roll-up: confirmed or replaced in design §9.
2. **R08 partition form** (full wall impossible at the arm crossing): design §6.
3. **R02/R15 switch timing and cost**: design §5, §11.
