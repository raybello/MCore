# FRM-BAS · Base and frame — Requirements

Seeded from plan.md 7.1.1 on scaffold; this file is now the controlled copy for this unit.
Coordinates follow plan.md 3.1: origin = front-left corner of the deck top surface, X → right (0–1000),
Y → back (0–850), Z ↑ from the bench top. All dimensions mm.

## Requirements

R01–R06 are the plan.md targets (R04 as revised in plan.md v1.1, 2026-12-14: the 90 kg cell cap moved to system
level as SYS-024 = 130 kg, plan.md change log row 3; raised to 170 kg by plan.md v1.2 change log row 7, owner decision
34, ADR-0017; R05 lists no compressor since ADR-0017), unchanged in substance; the "Clarification" column records how this
unit interprets them (no target is weakened). R07–R16 are derived requirements, each traced to its parent (R15 and R16
added at the 03-review, 2026-12-14, from SYS gap G-10 and ICD-07 §7.5).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-BAS-R01 | Footprint | 850 × 1000 mm outer (Y × X), 2020 slot-6 extrusion perimeter + cross members every ≤ 250 mm (centre-to-centre of deck-supporting members, measured along X) | I |
| FRM-BAS-R02 | Deck | 2 × 6.35 mm 6061 plates 500 × 850 mm (SendCutSend; within sheet limits), M6 tapped (or clearance + captive nut) on a 25 mm grid, datum corner at (0, 0) = front-left of plate 1 | I |
| FRM-BAS-R03 | Flatness | deck top flat to ≤ 0.3 mm (peak-to-valley over the whole 1000 × 850 deck) after levelling (feet + shims) | T |
| FRM-BAS-R04 | Feet (parent SYS-024) | 12 shimmed metal feet through-bolted to the metal top, rated for the SYS-024 cell mass (complete cell incl. enclosure and empty bottles ≤ 170 kg, ADR-0017) with factor ≥ 2; the frame carries that 170 kg load case within R10. FRM-BAS own mass allocation ≤ 34 kg, see R12 | I |
| FRM-BAS-R05 | Under-deck | ≥ 120 mm clear service height between bench top and the underside of the deck-support grid, for DIN rail, PC, vacuum pump, air inlet and filter (compressor off the cell, ADR-0017), PSUs, waste bottles in containment | I |
| FRM-BAS-R06 | Arm pedestal | arm base pedestal tied into the extrusion frame directly below the arm (bolted through the deck into frame members, no load path through deck bending alone) | I |
| FRM-BAS-R07 | Deck height (parent SYS-001) | deck top ≤ 200 mm above bench, so that ≥ 900 mm of the 1100 mm height budget remains for FRM-ENC | I |
| FRM-BAS-R08 | Grid accuracy (parent SYS-021, ICD-01) | grid hole true position within ±0.25 mm of nominal relative to the datum within one plate; grid offset across the plate seam ≤ ±0.5 mm | I |
| FRM-BAS-R09 | Station zones and pass-throughs (parent SYS-021, ICD-01, ICD-07) | deck laid out with the station zones of plan.md 3.1; ≥ 1 cable/utility pass-through (≥ 80 × 40 mm) per station zone, clear of under-deck members | I |
| FRM-BAS-R10 | Stiffness (parent SYS-021, DR-03) | adding or removing any one station changes deck height at any point of the support grid by ≤ 0.30 mm (≤ 20 % of the ±1.5 mm DR-03 arm capture range), so a station swap needs no re-levelling; static deflection of the support grid under the full load case ≤ 1.0 mm (removed by shimming under R03) | A |
| FRM-BAS-R11 | Arm mount (parent R06, ARM-INT) | pedestal accepts the reBot B601-DM base (4 × M4 on a 64 × 64 mm square); pedestal-to-frame joint carries ≥ 2 × the worst-case static overturning moment of arm + 1.5 kg payload at full reach without joint separation | A |
| FRM-BAS-R12 | Own mass (parent R04) | FRM-BAS assembly (frame, deck, pedestal, feet, fasteners) ≤ 34 kg | A |
| FRM-BAS-R13 | Enclosure interface (parent FRM-ENC-R01) | 40 mm perimeter band of the deck reserved for the FRM-ENC cage, with M6 attachment points into the perimeter members at ≤ 200 mm pitch | I |
| FRM-BAS-R14 | Rules (parent SYS-020, DR-09) | every made part on a legal route in `00-program/fab-routes.yaml`; metric fasteners M2–M6 only; no adhesives in serviceable joints | I |
| FRM-BAS-R15 | Vacuum-pump isolation (parent SYS-014, gap G-10) | the cell vacuum pump stands on the bench in its reserved under-deck zone (R16), never on the frame or the deck, on ≥ 4 elastomer isolation mounts whose loaded natural frequency is ≤ 0.4 × the pump's lowest running frequency (transmissibility ≤ 0.19); its noise is FRM-ENC's (SYS-023, gap G-15) | I, A |
| FRM-BAS-R16 | Under-deck reservations (parent R05, ICD-07 §7.5, SAF-HAZ FMEA E-04) | bench zones under the deck reserved and kept clear of legs, brackets and electronics: waste containment under the WET zone (no electronics), vacuum pump, and the compressed-air inlet group (push-in inlet, lockout shut-off valve, 5 µm filter, S2, regulator); each ≤ 125 mm high (R05 with the feet fully down) | I |

## Interfaces

| Interface | ICD / owner | What FRM-BAS provides | What FRM-BAS needs |
|---|---|---|---|
| Station ↔ deck | ICD-01 (PGM-REQ, MCORE-61) | M6 grid at 25 mm pitch from datum (0, 0), zone layout, pass-through per zone, max deck load per zone (R10 load case) | per-station mass and foot positions (ICD-01 "max mass per station") |
| Utilities under deck | ICD-07 (PGM-REQ) | pass-throughs, ≥ 120 mm service height, members with open T-slots for DIN rail / manifold mounting | exhaust duct route (Ø100 mm) — through deck or through enclosure panel |
| Arm base ↔ pedestal | ICD-01 (arm is a station) / ARM-INT (MCORE-32) | pedestal at arm centre (480, 400), 4 × M4 on 64 × 64 mm | confirmation of thread size and screw length from the delivered arm |
| Frame ↔ enclosure | ICD-10 (proposed in plan.md 8; not yet drafted; FRM-ENC, MCORE-47) | 40 mm perimeter band, M6 clearance holes into perimeter T-slots | enclosure cage mass and attachment pitch; ICD-10 drafting requested from PGM-REQ (see open question 5) |
| Under-deck equipment | ELC-PWR (MCORE-48), WET-EXH (MCORE-41) | mounting slots on all members, floor area per zone | equipment heights (must fit R05) |

## Dependencies

| Unit / item | Why |
|---|---|
| PGM-REQ (MCORE-61) | ICD-01 and ICD-07 definitions; zone layout of plan.md 3.1; mass allocation per station |
| ARM-INT (MCORE-32) | arm base mounting pattern and position (480, 400); pedestal height for reach |
| FRM-ENC (MCORE-47) | enclosure cage sits on the 40 mm perimeter band |
| PRS-MFR (MCORE-22) | heaviest station (granite 300 × 300 × 50 + bridge): load case for R10 |
| WET-EXH (MCORE-41) | containment and waste bottles under the WET zone; exhaust route |
| ELC-PWR (MCORE-48) | under-deck DIN rail, PSUs, PC placement |

## Sources

* reBot B601-DM mass ≈ 4.7 kg, payload 1.5 kg, reach 767 mm, G-clamp mounting: https://www.seeedstudio.com/reBot-Arm-B601-DM-Bundle.html
* B601-DM base hole pattern (4 holes on ±32 mm square, Ø4.5–4.6 clearance, Ø7.5 counterbore from below): extracted from `hardware/reBot_B601_DM/3D_Printed_Parts/01_BASE_Plate.step` and `01_BASE_Link.step` in https://github.com/Seeed-Projects/reBot-DevArm at commit `2bbcc50b4dd7b50034763d08308458d7446b12e4` (method: `02-design/calcs/`, arm pedestal section).
* Levelling foot base Elesa LS.A-40-8.5-AS (code 340229): D 40 mm, NBR 70 Shore A no-slip disk, h3 20 mm, max limit static load 7000 N, 23 g: Elesa-Ganter datasheet "BASE LS.A - LV.A - LV.F - LV.FO" (4/2026), https://www.elesa-ganter.com/siteassets/PDF/EN/BASE%20LS.A%20-%20LV.A%20-%20LV.F%20-%20LV.FO.pdf (read 2026-12-14).
* Vibration isolation, single-degree-of-freedom transmissibility T = 1 / (r² − 1) for r = f / f_n > √2 (undamped): r = 2.5 gives T = 0.19 (R15).
* SendCutSend 6061-T6 0.250": laser cut ±0.005"; tapping offered M3–M10 at .250", M6 × 1.0 hole Ø5.16 mm; tapping part size 1 × 1.5" to 36 × 46"; countersinking only up to 14 × 46": https://sendcutsend.com/materials/6061-aluminum/ , https://sendcutsend.com/services/tapping/ , https://sendcutsend.com/materials/processing-min-max/ (read 2026-12-13).

## Open questions

Questions 1–5 are raised as Plane Intake items: MCORE-74 (Q1, Q2), MCORE-75 (Q3, Q4), MCORE-76 (Q5). Q6 is a cost decision for the owner, asked in the PR. The design (02-design) proceeds on the stated assumptions; each is a single parameter in `02-design/cad/layout.py`.

1. **Plate seam vs. layout (PGM-REQ / ICD-01).** The 500 + 500 mm split puts the seam at X = 500, 20 mm from the arm centre (480, 400), and through the CTS zone (X 330–620). Design handles it: the seam sits on a 4040 member and the pedestal bridges it. Should ICD-01 move the arm to X = 500? Recommendation: keep it at 480 and accept the seam.
2. **WIO zone extent (ICD-01).** **Closed at 03-review:** plan.md 3.1 gives WIO x 0–330 (v1.1 change log row 22); ICD-01 §1.3 corrected from 0–300 to 0–330.
3. **Mass budget (R04).** FRM-BAS alone is ≈ 33 kg (6.35 mm deck = 14 kg of it). **Resolved by plan.md v1.1:** the cap is now SYS-024 = 130 kg at system level, so ≈ 97 kg remains for all stations, the arm, the enclosure and under-deck equipment. **Raised to 170 kg by owner decision 34 (ADR-0017, 2026-12-14)**: ≈ 137 kg remains. The cell roll-up is kept by PGM-REQ in `00-program/requirements/calcs/mass_rollup.py` (gap G-18); the per-station allocation in ICD-01 is still PGM-REQ's.
4. **Service height (R05).** **Decided at 03-review:** 139.8 mm nominal is kept (the compressor is off the cell, ADR-0017); the reserved zones of R16 are ≤ 125 mm high. Owners of ELC-PWR, WET-EXH and utilities confirm their heights against them; leg length is a single parameter in the CAD.
5. **Frame ↔ enclosure ICD.** plan.md section 8 numbers it **ICD-10** (proposed, v1.1 change log row 23; ICD-08 is the PRS stack). Not drafted yet: drafting is requested from PGM-REQ (perimeter band, M6 pitch, sealing of the deck for FFU over-pressure, exhaust route).
6. **Full-grid tapping cost.** **Decided at 03-review:** cut Ø5.0 tap-drill holes and tap per station (R02 "clearance + captive nut" is not needed: a hand-tapped Ø5.0 hole is a standard M6 thread), unless the SendCutSend quote shows tapping all ~1 040 holes adds < ≈ $250; then the tapped variant (Ø5.16) is ordered.
