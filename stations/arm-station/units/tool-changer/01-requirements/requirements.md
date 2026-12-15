# ARM-ATC · Automatic tool changer — Requirements

| | |
|---|---|
| Unit | ARM-ATC, Plane: [MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/) (ARM-ATC), gate M3 |
| Source | plan.md v1.2 6.2.2 (R01–R07, controlled copy below, unchanged), refined here with R08–R16 |
| Interfaces | ICD-04 (arm flange ↔ changer ↔ tools), ICD-02 §2.2–2.10 (dock preload, 12-pin pin-out, ports, tool ID, docking rules, plate offset), ICD-01 §1.3 (rack zone), ICD-06 (IOB resources), ICD-07 (arm utility block), ICD-09 (24 V rails) |
| Inputs | ARM-INT design (PR #34: B601-DM, 200 mm riser, flange Ø34.8 with 6 × M3 on Ø27, wrist ~90 mm off the flange axis, Cat 1 stop, release pull ≤ 24.4 N at the dock with a 3° rock, changer allocation Ø60 × 35 mm); PRS-DCK design (PR #28: Maxwell vees, N52 preload 25.6 N, lead-in posts, 56 × 56 ball plate); CUR-HOT design (PR #53: rack slots 4 → (355, 225), 5 → (275, 225)); plan.md 6.2 (B601-DM 1.5 kg rated) |
| Author | agent:claude-arm-atc, 2026-12-14 |

Verification: T test, A analysis, I inspection, D demonstration. "Tool" = scribe (PRS-T1S), probe (PRS-T2P), dispense
(PRS-T3D), nozzle (PRS-T4N), wafer fork (ARM-WEE). The spare tool is removed (owner decision 2026-12-14, [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)).

## Requirements from plan.md 6.2.2 (targets unchanged)

| ID | Requirement | Target | Interface | Ver. |
|---|---|---|---|---|
| ARM-ATC-R01 | Coupling | 3 locating pins + bayonet latch driven by a small servo (a self-locking worm gearmotor with Hall end sensing is accepted as the servo, PM review Q1, 2026-12-14); holds 0.6 kg at 2 g with safety factor 3 (≥ 35.3 N plus the internal spring-pin and seal forces) | ICD-04 §4.3 | T |
| ARM-ATC-R02 | Repeatability | tool-to-flange ≤ 0.05 mm, measured at the tool-plate centre (interface T); rotation about the changer axis ≤ 0.6 mrad (PM review Q2, 2026-12-14) | ICD-04 §4.3, §5 | T |
| ARM-ATC-R03 | Pass-through | 12 spring pins (θ motor, θ encoder, contact sensor, vacuum sensor, ID; owner decision 2026-12-13) with the ICD-02 §2.4 pin-out on the same pin numbers + 2 pneumatic ports (U1 vacuum, U2 air) | ICD-04 §4.4, §4.5; ICD-02 §2.4, §2.5 | T |
| ARM-ATC-R04 | Tool ID | 1-wire EEPROM or resistor ID in each tool plate; resistor codes of ICD-02 §2.7 read on the arm side | ICD-02 §2.7 | T |
| ARM-ATC-R05 | Fail-safe | latch holds the tool on loss of power | ICD-04 §4.3 | T |
| ARM-ATC-R06 | Cycle life | ≥ 20 000 couple/decouple cycles | ICD-04 §4.3 | A |
| ARM-ATC-R07 | Envelope | master ≤ Ø60 mm over its bottom 40 mm (PRS dock corridor) | ICD-02 §2.9 rule 7, §2.10; ICD-04 §4.3 | I |

## Refinements added by this unit (no plan target weakened)

| ID | Requirement | Target | Source / interface | Ver. |
|---|---|---|---|---|
| ARM-ATC-R08 | Dock release | with the changer latched, the tool stays seated on the master (no gap at the pads) while the arm pulls a docked tool off the PRS dock: the 3° rock (0.17 N·m at the wrist) is **mandatory for every dock release** and is held with factor ≥ 1.5; a straight lift (24.4 N at C) is not permitted (PM review Q6, 2026-12-14) | ICD-02 §2.2, §2.9 rule 6, §2.10 | A, T |
| ARM-ATC-R09 | Mass | master incl. adapter ≤ 350 g; master + heaviest tool (250 g) ≤ 0.6 kg | ICD-04 §4.3; ARM-INT-R08 | I |
| ARM-ATC-R10 | Stack height | flange-face centre → interface T ≤ 35 mm along the master axis (ARM-INT allocation) | ARM-INT model (`arm_model.ATC`) | A, I |
| ARM-ATC-R11 | Arm reach and clearance | every couple / decouple path at the 5 rack cradles (owner decision 2026-12-14: no spare tool) and the PRS dock (approach, couple, rock, lift with the tool) meets the ARM-INT rules: arm links, master and carried tool ≥ 20 mm from other stations, ≥ 10 mm from the station served, joint margin ≥ 10° (no waiver, PM review Q7), ≥ 30 mm from the walls, along the whole path in 2 mm steps | ARM-INT study rules; CTS-SPN review Q1 rule | A |
| ARM-ATC-R12 | Latch state and time | LOCKED and OPEN sensed independently of the drive; OPEN → LOCKED ≤ 2 s; a stroke that does not reach its sensor within 3 s is a fault (`ARM_E11`) | ICD-06 §6.5 (new fault code) | T |
| ARM-ATC-R13 | Capture | ±1.5 mm radial and ±2° about the axis between the master and a tool plate before any part binds (DR-03) | DR-03; ICD-04 §4.3 | A, T |
| ARM-ATC-R14 | Tool plate standard | one tool plate for every tool: Ø50 disc with 3 bayonet lugs to Ø56, 4 mm 6061, 3 radial slots, 3 lapped pads, 12-pad flush PCB, 2 seal flats, ID resistor, 4 × M3 on a 30 mm square to the tool; tool parts below the plate stay inside Ø49 down to 7.0 mm under interface T | ICD-04 §4.3 (proposal to fix the TBD), ICD-02 §2.3 | I |
| ARM-ATC-R15 | Electrical safety | ≤ 24 V DC everywhere (DR-10); tool rails (pins 1 and 3) on the arm energised only when LOCKED and the ID is valid; changer supply fused ≤ 0.75 A at 5 V | DR-10; ICD-02 §2.9 rule 3; ICD-09 | I, T |
| ARM-ATC-R16 | Unlatch interlock | OPEN is commanded only with the arm at a taught rack or dock hand-off pose **and** the receiving dock reporting SEATED or the rack cradle reporting PRESENT | ICD-02 §2.9 rule 2; SW-ORC-R08 | T |
| ARM-ATC-R17 | Fabrication (rev 1) | every made part milled on the owner's Carvera Air (route mill-carvera, envelope 300 × 200 × 130 mm, 6061 / POM / PEEK, 1/8 in shank tools, pockets ≤ 4 × tool diameter); PCBs JLCPCB, the rest COTS | owner rule 2026-12-14 (PM review); plan.md 5.1 | I |

## Dependencies

| On | What ARM-ATC needs | Status |
|---|---|---|
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | interface F (flange, UNVERIFIED until the delivered arm is measured), changer cable bundle (C05/C06), poses, `couple_tool` / `release_tool` | design passed (PR #34) |
| PRS-DCK ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)) | dock preload and release forces, SEATED signal | design passed (PR #28) |
| ARM-RCK ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)) | 5 cradles with a PRESENT signal (positions and heights: ARM-RCK design Q1, Q2) | not designed |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | 1 analog input (ID), 2 digital inputs (LOCKED, OPEN), 2 digital outputs (motor IN1/IN2), 5 V 0.75 A branch | requested (design Q4) |
| Tool units (PRS-T1S/T2P/T3D/T4N, ARM-WEE) | mount the ARM-ATC tool plate per R14 | ICD-04 change (design Q5) |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-04 §4.3/4.4 updates, ICD-06 fault code, plan.md 6.2.2 R08–R16 copy | design Q1–Q6 |

## Open questions

None block the requirements gate. The design questions (Q1–Q7) are in `02-design/design.md` §11 with recommendations.
