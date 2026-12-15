# FRM-STD · Cell stand (owner-built mobile wood bench on levelling casters) — Requirements

Plane: [MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/) (FRM-STD). Gate M3 (the stand is needed
before the cell frame is assembled at S06). plan.md 7.1.3 (row 50).

Source: owner requirements of 2026-12-15 (Project Manager dispatch to agent:claude-frm-std). The stand is **site
equipment**: SYS-001 measures the cell from the bench top, and `gtm/docs/site-requirements.md` §1 asks the buyer for a
level, rigid bench rated for the full cell mass. This unit designs that bench for the owner's prototype cell.

## Concept
A mobile workbench built by the owner with hand tools from Ottawa-store wood: a two-layer 3/4 in plywood top on a
2x6 / 2x4 SPF frame, glued plywood shear walls on the back and both sides, and four levelling casters whose screw-down
pads lift the wheels off the floor when parked. The cell's four feet stand in shallow pockets in the top, directly over
the front and back beams.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-STD-R01 | Top and footprint | the whole stand fits the owner's floor space **1400 (X) × 840 (Y) mm** in plan (owner direction 2026-12-15): top, feet, foot blocks, casters at any swivel angle, ballast and shelf contents; 3/4 in plywood top (two glued layers) 1400 × 840; the 840 mm back is a hard wall: the cell's back face is flush with the stand back and the cell front overhangs the stand front by 5.5 mm (owner decision 2026-12-15); the 404.5 mm of spare width is split between the WET side (cabinet drawers and door, exhaust, aqueous tray; WET-EXH-R17, FRM-ENC-R16, ICD-10 §10.4) and the right-side entries (ICD-07); owner-built from Ottawa-store SPF lumber and spruce plywood | I |
| FRM-STD-R02 | Height | top surface 762 ± 15 mm above the floor (about 30 in; cell deck ≈ 948 mm, enclosure top ≤ 1862 mm) | I |
| FRM-STD-R03 | Load path and location | a beam or post directly under each of the 4 cell feet (FRM-BAS legs at X 250 / 750, Y 20 / 830); a locating stop at each foot so the cell cannot walk or be pushed off | I |
| FRM-STD-R04 | Strength | design load = cell 170 kg (SYS-024) + 50 kg on the top outside the cell + a 100 kg person on any corner; every member and joint ≥ 2 × the design-load effect (CSA O86 specified strengths / NDS yield-limit values) | A |
| FRM-STD-R05 | Deflection | beams under the cell feet ≤ 1 mm under the cell; top and beams ≤ L/360 under the design load | A, T |
| FRM-STD-R06 | Dynamics | lowest natural frequency of the stand with the cell as a rigid 170 kg mass ≥ 18 Hz (1.5 × the 12 Hz top of the PRS isolator band; arm motion content ≤ 10 Hz, ARM-INT R03 ≥ 100 ms ramps), shown with factor ≥ 1.25 (≥ 22.5 Hz) on stiffnesses with a published source (PM, design review round 1) | A, T |
| FRM-STD-R07 | Racking and joints | glued and screwed plywood shear panels on 3 sides; bolted leg-to-beam joints (carriage bolts or lags); no joint relies on screws in withdrawal alone | I |
| FRM-STD-R08 | Casters and levelling | 4 casters that roll and, when parked, stand on 4 screw-down levelling feet with the wheels off the floor (no rocking, racking, sway or creep); every foot keeps ≥ 20 kg reaction in every design-load corner case (PM, design review round 1); each foot rated ≥ 2 × its share of the design load, each wheel ≥ 2 × its share of the rolling load | I, A |
| FRM-STD-R09 | Stability | complete cell on the stand: no tipping under a 200 N horizontal push at the enclosure top in any direction, parked and rolling, factor ≥ 1.5 on the overturning moment, static tip angle ≥ 10° (IEC 61010-1 cl. 7.3); threshold and slope limits for moving stated in the build guide | A |
| FRM-STD-R10 | Clearances | the stand blocks none of: the two front doors (105°), the wet-side door, the WET cabinet drawers, the Ø110 exhaust duct and branch (ICD-10 §10.4), the right-side mains / air / data entries (ICD-07) | I |
| FRM-STD-R11 | Spills | top sealed on every face and edge (oil-based polyurethane, 3 coats); no lip, groove or hole under the cell where liquid can pool | I |
| FRM-STD-R12 | Build guide | a numbered, illustrated build guide (cut list with cutting diagrams, shopping list with store / SKU / CAD price / link, tool list, a dimensioned drawing of every part, exploded and finished picture per step, levelling and cell placement, safety) in the repo and as a Plane page | I |
| FRM-STD-R13 | Mass | stand ≤ 110 kg (two people can tip it on its side for maintenance) | A, I |
| FRM-STD-R14 | Cost | bought parts stated in CAD with tax; the stand is site equipment (the bench, `gtm/docs/site-requirements.md` §1), costed as program equipment, not in the SYS-022 cell cost | A |

Notes (read with the targets, never change them):
* R03: "directly under" = the foot centre lies within the bearing width of the beam or post below it.
* R04: "design-load effect" uses unfactored loads; capacity = CSA O86 specified strength (no resistance factor) or the
  NDS yield-limit load of a fastener. The owner's factor 2 is applied to that capacity.
* R06: the rubber of the cell's own feet (FRM-BAS levelling feet) is not part of this unit; the tap test measures the stand
  with the cell frame on it.
* R08: the rolling load excludes the person and the 50 kg (nobody rides or loads a moving bench).
* R09: the factor uses the lightest complete cell (mass roll-up low value) and ignores the stand's friction.

## Dependencies
* FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)): foot positions and type (LEG_XY,
  Elesa LS.A-40 in the design, Ganter GN 343.2-25 Ø25 on the sourcing list), C9 foot loads and centre of mass, the ±10 mm foot adjustment.
* FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)): door swing, skirt 3 mm above the bench,
  protrusions (R07), enclosure height 1100 mm.
* WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)): cabinet door and drawers on the left,
  bench-side aqueous tray (R17), Ø110 spigot and Ø52 branch (ICD-10 §10.4).
* ICD-07 (side entries on the right), ICD-10 (protrusions, skirt), SYS-024 and the mass roll-up (PGM-REQ,
  [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)).
* ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)): arm motion content (R03 ramps, §G).

## Open questions
Answered in 02-design (`design.md`, questions table).
