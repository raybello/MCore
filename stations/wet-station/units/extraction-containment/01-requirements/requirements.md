# WET-EXH · Extraction and containment — Requirements

Plane: [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) (WET-EXH). Gate M2 (usable). plan.md 6.5.2 (v1.2).

Seeded from plan.md on scaffold and refreshed 2026-12-14 by agent:claude-wet-exh to plan.md v1.2: R02 (brushless fan,
motor outside the vapour stream, airflow switch in the hardware WET PERMIT chain), R05 (make-up air from the room),
R06 (≤ 25 % LEL) and R07 (arm-side wall, ARM-INT Q4) were added to plan.md after the scaffold. R01–R07 keep the
plan.md targets word for word. R08–R16 are derived requirements; notes clarify how a target is read and measured but
never change it. IDs are never renumbered.

## Concept
The WET zone (bench x 0–330, y 550–850) gets a sealed HDPE sub-enclosure around the WET-BNC spin-etch processor. It is
held below the cell pressure by an extraction fan at the discharge end of a Ø100 duct that leaves through the
wet-side (left) panel. Make-up air comes from the room through a filtered grille in that panel, not from the HEPA fan
filter unit. A shutter in the arm-side wall opens only for a wafer hand-off. An airflow switch on a flow-measuring
orifice proves the extraction to the hardware WET PERMIT relay (ELC-PWR-R03). Chemical bottles stand in segregated,
extracted containment under the deck.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WET-EXH-R01 | Sub-enclosure | wet zone enclosed, kept ≥ 5 Pa below the cell; face velocity ≥ 0.4 m/s at the access opening | T |
| WET-EXH-R02 | Extraction (site interface, ADR-0022) | the buyer's extraction fan or house exhaust delivers ≥ 148 m³/h with ≥ 95 Pa suction at the cell outlet flange (Ø110, downstream of the airflow-switch orifice) plus its own duct losses; motor brushless or induction (no brushes), sealed ≥ IP54 (prototype: IP44 accepted by the owner), at the discharge end; wetted parts resistant to acetone, IPA, PGMEA and iodine/NOx traces; metal duct parts bonded to PE; Ø 100 mm duct to outdoors. The airflow switch in the hardware safety chain (WET PERMIT), the 30 s purge and the LEL limits stay in the cell (R06, R08, R09). Was (plan.md): "inline fan ≥ 120 m³/h, brushless with the motor outside the vapour stream" | T, A |
| WET-EXH-R03 | Containment | PP or welded-PP tray ≥ 110 % of all liquid stored in the cell; 2 leak sensors | I, T |
| WET-EXH-R04 | Waste | segregated waste bottles (iodide etch, Cr etch, solvent), level sensing, labelled per SDS | I |
| WET-EXH-R05 | Make-up air | the wet sub-enclosure draws its make-up air from the room through its own filtered grille on the wet side panel, not from the HEPA FFU (owner decision 2026-12-13); grille sized for ≥ the extraction flow | T |
| WET-EXH-R06 | Vapour | with extraction running, solvent vapour in the exhaust ≤ 25 % LEL at the worst-case evaporation rate (acetone 18.6 % LEL, PR #4 calc §3) | A, T |
| WET-EXH-R07 | Arm-side wall | the sub-enclosure wall facing the arm at **x ≤ 285** (plan.md: x ≤ 300, tightened) and ≤ 400 mm above the deck for y 550–850, with the arm access opening in it; the shutter mechanism within x 285–304; arm ≥ 20 mm from both along the CTS-SPN hand-off path (Project Manager decision 2026-12-14, option (a); ICD-01 §1.3, ICD-10 §10.5) | I, A |
| WET-EXH-R08 | Airflow proving | the airflow switch opens (WET PERMIT off) at a duct flow ≥ the lowest flow that still meets R06 for the SAF-HAZ worst-case spill, and before the flow falls below 100 m³/h; fail-safe (contact closed = flow proven, open on wire break); response ≤ 1 s (SAF-HAZ SF-05); proof-tested daily by switching the fan off | T |
| WET-EXH-R09 | Purge | WET PERMIT returns only after airflow has been proven continuously for ≥ 30 s (WET-BNC-R07, plan.md calc D5); the purge gives ≥ 5 volume changes of every extracted space | A, T |
| WET-EXH-R10 | Ignition sources | no motor, heater, relay contact or unsealed electronics inside the sub-enclosure, the exhaust plenum or the chemical cabinet; sensors inside them are sealed (IP67 or better), on ≤ 24 V current-limited (≤ 25 mA) circuits; fan, airflow switch, pressure transmitter, shutter valve and actuator outside the vapour spaces (SAF-HAZ-R05, WET-BNC-R08 rule applied to this unit) | I, A |
| WET-EXH-R11 | Segregation | the oxidiser (CAN/HNO₃), iodide (KI/I₂) and solvent streams never share a bottle, drain path, containment compartment or leak path (SAF-HAZ-R08); each containment compartment ≥ 110 % of the liquid stored in it | I |
| WET-EXH-R12 | Containment extraction | every space that holds solvent (bottles or waste) is extracted, so that the worst single-bottle solvent spill in it stays ≤ 25 % LEL at the airflow-switch trip flow | A, T |
| WET-EXH-R13 | Leak detection | leak sensors detect water, acids and the solvents (acetone, IPA; conductivity-based sensing is not allowed); ≤ 10 ml in a compartment trips WET PERMIT within ≤ 1 s (SAF-HAZ SF-06); 2 safety channels (sub-enclosure, cabinet) wired fail-safe | T |
| WET-EXH-R14 | Materials | every wetted or vapour-exposed part in HDPE, PP, PVDF, PTFE, PEEK or 316 SS (DR-05); fasteners A2 (DR-09) outside the liquid path | I |
| WET-EXH-R15 | Mass, power, noise | in-cell mass ≤ 7 kg (ADR-0017 design-to-mass cap); no AC load on the cell inlet; extraction noise at the cell ≤ 45 dBA at 1 m (allocation inside SYS-023 / FRM-ENC-R09) | I, A, T |
| WET-EXH-R17 | Aqueous stream | DI water supply and aqueous rinse waste are stored **outside the cell** in a bench-side PP tray next to the wet-side panel, ≥ 110 % of their volume, connected through a bulkhead in the wet-side panel; rinse waste level-sensed (full inhibits rinse) (Project Manager decision 2026-12-14, Q2) | I, T |
| WET-EXH-R16 | Shutter | the arm access opening is closed by a shutter during every wet process step and opened only for a hand-off (≤ 20 s); position sensed open and closed; closing force ≤ 50 N; shutter and actuator outside the vapour space | T |

### Notes and clarifications (do not change the targets above)
* **R01** — "≥ 5 Pa below the cell" is measured with the arm shutter closed (process state) by a differential
  manometer between the cell and the sub-enclosure. "Face velocity ≥ 0.4 m/s" is measured with the shutter open
  (hand-off state) as the mean of a 3 × 3 anemometer traverse over the opening. With a 150 × 100 mm opening, no
  shutter and a +2–5 Pa cell, the opening would carry 60–90 m³/h from the cell all the time, more than the FFU can
  supply at its low setting (design calc B2); that is why R16 exists.
* **R02** — Changed by ADR-0022 (owner decision 2026-12-14): extraction is site-supplied to the interface of calc N.
  Brushed (commutator) motors are forbidden. ≥ 148 m³/h is the total flow (sub-enclosure plus cabinet branch), measured
  at the M3 commissioning with a hot-wire traverse; it gives 145–151 m³/h over the 12 states of calc B2, ≥ 120 m³/h
  always. The worst-case vapour at the fan is ≤ 22.4 % LEL (calc E/N4). Prototype: AC Infinity Cloudline PRO S4 (EC,
  IP44) with the owner-accepted mitigations of ADR-0022 (material identification, acetone coupon or 50-cycle inspection,
  quarterly inspection).
* **R03** — "All liquid stored in the cell" is the SAF-HAZ inventory (calc 1–2) less the aqueous stream, which R17 keeps outside the cell (PM decision Q2): 2480 ml including the CTS resist and EBR. The CTS resist syringe and EBR
  (80 ml) are held by CTS-SPN at the coat station; WET-EXH counts them in the total. "PP tray": the trays are one-piece
  moulded PP (no seams); the sub-enclosure and cabinet are HDPE (same DR-05 class). The two leak sensors are two
  safety channels (R13), each with one or more sensing points.
* **R04** — Three hazardous waste streams in the cell; the aqueous rinse stream is outside the cell (R17, PM decision Q2). Level sensing: one
  float switch per hazardous waste bottle, "full" at ≤ 85 % of the bottle volume, to an ELC-IOB input (SF-07, dispense
  on that stream inhibited). Labels: GHS label per SDS on every bottle (SAF-HAZ-R11) and a coloured cap per stream.
* **R05** — "Sized for ≥ the extraction flow": the grille passes the full extraction flow with a filter at end of life
  while the fan still has pressure reserve (calc B2.6); with the shutter closed ≥ 90 % of the sub-enclosure flow comes
  through the grille.
* **R06** — "In the exhaust" = mixed concentration in the duct at the spigot; checked at the operating flow and at
  the airflow-switch trip flow (the lowest flow at which WET PERMIT can be on), for acetone and IPA, with the SAF-HAZ
  evaporation model (EPA RMP pool model × 3). Verified by a PID/LEL meter on a 50 ml acetone spill test at M3.
* **R07** — The wall's outer face at x ≤ 285 and its top ≤ 400 mm above the deck; the shutter mechanism on the cell side
  of the wall at x 285–304, ≤ 312 mm above the deck. Tightened from plan.md's x ≤ 300 (not weakened) because the merged
  CTS-SPN hand-off retreat (PR #51) passes 7.5 mm from a mechanism at x 300–319 (rule 20 mm); at x 285–304 it keeps
  21.3 mm (calc M). The WET hand-off moves to (195, 690) so the bowl keeps Ø ≤ 157 mm. plan.md R07 and ICD-01/ICD-03
  follow in the PGM-REQ intake.

## Dependencies and interfaces
| Unit / document | What WET-EXH needs or gives | ICD |
|---|---|---|
| WET-BNC ([MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)) | bowl outer Ø ≤ 157 mm at the hand-off (195, 690); bowl exhaust Ø50 into the plenum port; supply bottles in the cabinet drawers; drains through the deck pass-through (150, 575) into the waste bottles; pressure pot vents to the bowl/exhaust | ICD-07 §7.4, §7.5 |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | `airflow` contact and 2 leak channels into WET PERMIT; 30 s on-delay before WET PERMIT returns (R09) | ICD-09 §9.6, §9.9 |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | inputs: airflow, leak 1, leak 2 (status), 3 level switches, shutter open/closed; outputs: fan relay, shutter valve; I²C for the dp transmitter (outside the cell, next to the airflow switch) | ICD-06, ICD-09 §9.6 |
| FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) | wet-side panel: door, make-up grille 200 × 180 mm (sized here), Ø110 spigot and Ø50 branch holes, sealing face at x = 40; under-deck skirt opening for the cabinet drawer door; FFU high during WET hand-offs | ICD-10 §10.4, §10.5 |
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | WASTE zone x 25–325, y 560–805, ≤ 125 mm on the bench; pass-through cover FRM-BAS-P05 (drain and sensor holes added here) | ICD-01 §1.6, ICD-10 §10.6 |
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | WET hand-off pose moved to **(195, 690, 150)** (was 210), heading ≈ 164.5°, approach +40 mm; shutter reported open before the paddle enters; ARM-INT re-teaches the WET retreat (≥ 20 mm to the CTS lid, ≥ 10° joint margin; build-stage intake) | ICD-03 |
| SAF-HAZ ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) | SF-05, SF-06, SF-07; FMEA rows F-01, C-05, C-06, C-07, C-10, E-04; IT-05, IT-06 | — |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | shutter sequence, FFU high during hand-off, daily airflow proof test, no dispense with the shutter open | ICD-06 |

## Open questions
Recorded in `02-design/design.md` section 12 and in the PR (Q1–Q6). Q1, Q2, Q4, Q5, Q6 decided by the Project Manager
on 2026-12-14 (`03-review/review.md`); Q3 decided by the owner on 2026-12-14 (ADR-0022).
