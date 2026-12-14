# FRM-BAS · Base and frame — Design

Stage 02 design for MCORE-46. Every dimension lives in one parametric file, [`cad/layout.py`](cad/layout.py).
[`cad/build.py`](cad/build.py) generates the cut DXFs, the STEP models and the preview from it, and
[`calcs/calcs.py`](calcs/calcs.py) generates [`calcs/results.md`](calcs/results.md) (sections C1–C10). To change
the design, edit a parameter and re-run both scripts:

```
pip install ezdxf cadquery matplotlib       # build.py only; calcs.py is stdlib
cd cad && python3 build.py && cd ../calcs && python3 calcs.py
```

![deck layout](cad/deck_layout.png)

## Concept and alternatives considered

| Option | For | Against | Verdict |
|---|---|---|---|
| **A. Single-level 4040 support grid on 4 short legs** | lightest (13.8 kg of extrusion); the bench is the under-deck floor; few joints | under-deck equipment sits on the bench, not in a tray | **chosen** |
| B. Two-level frame (bottom ring + posts + top grid) with a floor pan | transportable as one unit; floor pan for under-deck gear | about 10 kg more (bottom ring + pans), out of the SYS-024 cell cap (170 kg since ADR-0017), whose margin is small (C3, PGM-REQ mass roll-up) | rejected for v1.0 (could be a v1.1 option) |
| C. Legs at the four corners | simple | rails span 960 mm between legs; inset legs cut the bending by about 16× (span 500 + 250 mm overhangs) | rejected |
| D. Deck hold-down with countersunk screws from the top | flush, conventional | SendCutSend countersinks only parts ≤ 14 × 46 in at 0.250" (C8); hand countersinking ~70 holes is extra physical work | rejected; hold-downs come from below instead |
| E. Clearance grid + captive nuts (allowed by R02) | no tapping cost | nuts under a deck that lies on members are inaccessible over members; more parts | kept as the cost fallback (owner question 6) |

## Chosen design

* **Support grid (top plane), all 4040 slot 8.** It has a front and back rail (1000 mm), two side rails (770 mm), and
  Y-direction members at X = 250, 500 (under the plate seam), 750 and 865 (770 mm each). Two 210 mm arm members at
  Y = 400 form a "+" under the arm with the seam member. Joints are butt joints with 2 cast corner brackets each, all
  on side or bottom faces so the top plane stays clear for the deck.
* **Legs and feet.** 4 legs of 4040 × 110 mm under the front and back rails at X = 250 and 750. Each leg stands on a
  bent 5052 foot bracket (M6 tapped) carrying an M6-stud levelling foot. M6 keeps the design inside DR-09; the
  extrusion's Ø6.8 centre bore would otherwise need an M8 foot. The foot stud enters the leg centre bore.
* **Deck.** Two 6061-T6 plates, 500 × 850 × 6.35 mm, from SendCutSend:
  * 1 007 grid holes M6 tapped at 25 mm pitch, measured from the datum at the front-left corner of plate 1. The grid
    runs inside the 40 mm perimeter band, skips the seam line, and drops holes under the pedestal or too close to
    other features (109 positions removed, min web 7.3 mm, `cad/feature_report.md`).
  * 36 M6 tapped hold-down holes, 40 mm either side of each interior member.
  * 38 Ø6.6 perimeter holes for the band.
  * 8 pass-throughs, 80 × 40 mm, one per zone.
  * the pedestal features, and Ø4 datum / orientation marks.

  That makes 1 043 taps in total (493 on plate 1, 550 on plate 2).
* **Hold-down.** Interior: a cast bracket on the member side face carries an M6 × 10 screw from below into the deck's
  tapped hold-down hole, so nothing protrudes above the deck. Perimeter: an M6 button screw through the band hole into
  a T-nut in the rail's top slot. FRM-ENC later replaces these with its cage bolts (R13). Stainless shims go under the
  deck at hold-down points for levelling (R03).
* **Arm pedestal.** 6061 plate 170 × 150 × 6.35 mm (SendCutSend), centred on the arm (480, 400), bridging the plate
  seam. The arm's 4 × M4 screws (64 mm square) go up through the pedestal from below; their heads sit in Ø9 reliefs
  in the deck. 4 × M6 × 20 go through pedestal and deck into T-nuts:
  * 2 in the seam member at (500, 350) and (500, 450), through half-hole notches cut in both plates;
  * 2 in the arm members at (425, 400) and (550, 400).

  The load path is arm → pedestal → deck sandwich → 4040 "+" → rails → legs (R06).

### Station zones on the deck (plan.md 3.1, 25 mm grid)

| Zone | Rectangle(s) X × Y (mm) | Pass-through centre (80 × 40 obround) | Members under the zone |
|---|---|---|---|
| WET | 0–330 × 550–850 | (150, 575), HDPE cover plate (DR-05) | side_left, ymem_250 |
| CTS | 330–620 × 650–850 | (400, 675) | ymem_500 (seam) |
| PRS | 620–1000 × 300–850 | (680, 500) | ymem_750, ymem_865, side_right, arm_right end |
| CUR | 0–250 × 300–550 | (125, 325) | side_left, ymem_250 |
| RCK | 0–250 × 150–300 | (125, 200) | side_left, ymem_250 |
| WIO | 0–330 × 0–150 (X extent assumed, MCORE-74) | (150, 100) | rail_front, ymem_250 |
| FDR | 620–1000 × 0–300 | (680, 250) | ymem_750, ymem_865, side_right |
| ARM | 330–620 × 0–150, 250–620 × 150–550, 330–620 × 550–650 | (350, 580) | "+" at (500, 400), pedestal |

Drafts: [`cad/deck_plate_1.dxf`](cad/deck_plate_1.dxf) and [`cad/deck_plate_2.dxf`](cad/deck_plate_2.dxf) are
SendCutSend cut files in plate-local coordinates, mm, cut geometry only. [`cad/deck_layout.dxf`](cad/deck_layout.dxf)
is the review drawing, with layers PLATES, HOLES, SLOTS, ZONES, MEMBERS, LEGS and PEDESTAL. STEP files are in
`cad/step/`: both decks, the pedestal, the foot bracket and `frm_bas_assembly.step`. In the assembly, extrusions are
simplified to 40 × 40 bars.

## Requirement compliance

### FRM-BAS-R01 · Footprint
Outer 1000 × 850 mm. The 4040 perimeter has members at X = 20, 250, 500, 750, 865 and 980, so the largest spacing is
250 mm ≤ 250 (C1). **Met.**

### FRM-BAS-R02 · Deck
2 × 6061-T6, 6.35 mm, 500 × 850 mm, from SendCutSend. 500 × 850 fits the 1118 × 762 route envelope and the
36 × 46 in tapping limit (C8). The grid is M6 tapped (Ø5.16 laser hole as specified by SendCutSend) at 25 mm, with the
datum at the front-left of plate 1 marked by a Ø4 hole at (10, 10). **Met**; tapping cost is open (owner question 6,
fallback allowed by R02).

### FRM-BAS-R03 · Flatness ≤ 0.3 mm after levelling
By design:
* The static frame sag under the full load case is ≤ 0.364 mm (C4).
* Feet set the global plane (±10 mm adjustment).
* Stainless shims at the 36 hold-down points take out local errors.

Plate as-received flatness and extrusion straightness are **UNVERIFIED** (not stated by SendCutSend; extrusion
tolerance follows DIN EN 12020-2). Both get measured on receipt. Verification is a test: a 1 m straightedge with feeler
gauges, or a dial indicator on a 25 mm grid map. The procedure goes in 05-verification. **Met by design; to verify by
test.**

### FRM-BAS-R04 · Feet rated for the SYS-024 cell mass (≤ 170 kg), factor ≥ 2
Revised 2026-12-14 for plan.md v1.1: the v1.0 90 kg cap moved to system level as SYS-024 = 130 kg (change log row 3,
owner decision 12). Revised again 2026-12-14 for plan.md v1.2: SYS-024 = 170 kg (change log row 7, owner decision 34,
ADR-0017). 4 M6 levelling feet with rubber pads, each rated ≥ 150 kg (bom.csv FRM-BAS-C13, uprated from ≥ 100 kg; to
confirm on part selection). C9 scales every station and enclosure allocation so the cell is exactly 170 kg (this
governs: with the extra mass at the deck centre instead, the worst foot carries 49.2 kg): the most loaded foot then
carries 53.1 kg, so R04 needs ≥ 106.2 kg per foot; 150 kg gives a factor of 2.83 (margin 1.41 on the need; factor 2
holds up to a 240 kg cell). C4b re-runs the grillage at 170 kg with the stations at their allocations and the other
49.2 kg as non-station load on the perimeter or over the deck, plus a bounding case with every allocation × 1.561:
static deflection ≤ 0.645 mm (≤ 1.0) and the worst station-removal change 0.256 mm (≤ 0.30, R10), both pass.
FRM-BAS mass is 33.1 kg (C3). The cell total against SYS-024 is PGM-REQ's roll-up
(`00-program/requirements/calcs/mass_rollup.py`, gap G-18), not this unit's. **Met by analysis; feet rating to
confirm by inspection of the chosen part.**

### FRM-BAS-R05 · Under-deck ≥ 120 mm
Clear height between the bench and the underside of the grid: 25 (foot) + 4.83 (bracket) + 110 (leg) = 139.8 mm
nominal and 129.8 mm with the feet fully down (C2). Under-deck parts mount on the open T-slots of every member
(DIN rail, PSU, PC brackets, air inlet and filter) or stand on the bench (vacuum pump, waste bottles in containment under the WET zone,
which has no leg). **Met** (owners' equipment heights to be confirmed, MCORE-75).

### FRM-BAS-R06 · Arm pedestal tied into the frame
The pedestal bolts through the deck into T-nuts in the seam member and both arm cross members directly below the arm.
That "+" frames into ymem_250 and ymem_750 and through them to the rails and legs. **Met** (C6).

### FRM-BAS-R07 · Deck top ≤ 200 mm
186.2 mm nominal and 196.2 mm with the feet fully up (C2), which leaves ≥ 904 mm for FRM-ENC under SYS-001. **Met.**

### FRM-BAS-R08 · Grid accuracy
Within a plate the error is ±0.127 mm (laser tolerance; that it applies to position is UNVERIFIED). Across the seam it
is ±0.45 mm in X and ±0.35 mm in Y, given the assembly procedure: plates butted, gap ≤ 0.2 mm checked with feelers,
front edges on a straightedge (C7). **Met by design; to verify by inspection.**

### FRM-BAS-R09 · Zones and pass-throughs
8 zones laid out per plan.md 3.1 (table above). Each zone has one 80 × 40 mm pass-through, at least 15 mm clear of
every member flange (checked in the layout PNG; the slot positions are parameters). **Met.**

### FRM-BAS-R10 · Stiffness
The grillage FE (C4) brackets the joints between rigid and pinned and ignores the deck's stiffness:
* static ≤ 0.364 mm (limit 1.0);
* the largest change when one station is removed is 0.256 mm, for PRS at 30 kg (limit 0.30).

The ymem_865 member was added because, without it, the change was 0.313 mm. **Met** with the placeholder allocations.
At the SYS-024 cap of 170 kg (C4b, ADR-0017) the stations stay at their allocations, because ICD-01 §1.3 and
PRS-MFR-R07 cap them; the other 49.2 kg is enclosure, under-deck equipment and wiring, placed on the perimeter
(0.645 mm static) or over the deck (0.489 mm). A bounding case that scales every allocation × 1.561 gives 0.541 mm but
would put 46.8 kg on the PRS, which R07 forbids, so it counts for static deflection only. The worst removal change stays
0.256 mm: still **met**. (At 130 kg the v1.1 C4b scaled every allocation × 1.105: 0.397 and 0.283 mm.) The removal
change is linear in the removed station's mass, so the loaded PRS station (PRS-MFR plus its payloads) may weigh up to
35.1 kg before the 0.30 mm limit is reached (C4a); the PGM-REQ mass roll-up checks the PRS station against that figure. Re-run when ICD-01 fixes station masses.

### FRM-BAS-R11 · Arm mount
The B601-DM base pattern of 4 holes on a 64 × 64 mm square was measured from Seeed's STEP files (C10). At a design
moment of 57.6 N·m (2 × static):
* the M6 bolt tension increment is 578 N, below the 1.5 kN preload, so the joint stays closed;
* preload + increment is 2.08 kN, under the 2.5 kN T-nut groove limit;
* the load per M4 screw is 225 N against 3.95 kN yield (C6).

**Met.** The arm screw thread and length are UNVERIFIED until the arm arrives.

### FRM-BAS-R12 · Own mass ≤ 34 kg
33.1 kg (C3), including 3.8 kg of brackets estimated at 0.05 kg each (UNVERIFIED). **Met** with 0.9 kg margin. The
biggest lever is deck thickness: 4.75 mm would save 3.5 kg but needs an ADR against R02.

### FRM-BAS-R13 · Enclosure interface
The 40 mm band carries no grid holes. 38 Ø6.6 holes at 20 mm inset, about every 100 mm (≤ 200), line up with the
perimeter rail top slot so cage bolts clamp deck and frame together. There is no ICD yet; ICD-08 is proposed in
MCORE-76. **Met** (interface to be ratified).

### FRM-BAS-R14 · Routes and rules
Every made part is on a route in `fab-routes.yaml` and fits its envelope (bom.csv, C8):
* SendCutSend: decks, pedestal, foot brackets, HDPE cover;
* AD5M in TPU: grommets. These are dry and at ambient temperature, so DR-05 and DR-06 do not apply;
* COTS: extrusion and hardware.

Fasteners are M4 and M6 only, in A2 (DR-09). There are no adhesives. The pass-through grommets and the cover plate
close the deck for FFU over-pressure. **Met.**

## Interfaces (ICD references)

* **ICD-01 · Station ↔ deck.** This design supplies:
  * the grid definition: datum (0, 0), 25 mm pitch, M6 tapped, inside the band;
  * zone rectangles, pass-through positions, and the deck load capacity behind R10.

  It recommends that ICD-01 tell stations:
  * put feet within 60 mm of a member line for < 0.1 mm settle, or use a base plate (C5);
  * use slotted holes on one side when straddling the seam (C7);
  * limit preload on deck taps to 2.5 kN (about 3 N·m).

  Member lines are X = 20, 250, 500, 750, 865 and 980; Y = 20, 830; and Y = 400 between X 250 and 750.
* **ICD-07 · Utilities.** Pass-throughs as above. Under-deck mounting uses the slot-8 T-slots on every member. Ø100
  exhaust: route open (MCORE-76).
* **Arm (ARM-INT).** Pedestal at (480, 400), M4 on a 64 mm square, arm base plane at deck top + 6.35 mm = Z 192.5 mm
  nominal.
* **FRM-ENC.** Perimeter band per R13; proposed ICD-08.

## Fabrication routes and why (cheapest legal route per part)

| Part | Route | Why this route |
|---|---|---|
| Deck plates | SendCutSend 6061 0.250" | required by R02; too big for the Carvera (300 × 200); flat sheet with laser holes and tapping is the cheapest way to get 1 000+ accurately placed holes |
| Arm pedestal | SendCutSend 6061 0.250" | ships in the same order as the decks (no extra shipping); laser holes need no machine time. Milling on the Carvera would need 12.7 mm stock and an hour of owner time for no functional gain, because the deck provides the screw-head counterbore |
| Foot brackets | SendCutSend 5052, bent | a bent tapped sheet is cheaper than a milled block and lets a DR-09-compliant M6 foot sit on the leg axis |
| WET cover | SendCutSend HDPE | wetted-safe material (DR-05), same order |
| Grommets | AD5M, TPU | cost rule: print what can be printed (dry, ambient) |
| Extrusion, brackets, hardware, feet, shims | COTS | standard parts. Supplier is chosen on price at order time; cut-to-length avoids owner sawing |

Quoted prices are not yet available. SendCutSend and extrusion quotes need the owner's account; the master BOM line
LL-14 already covers "extrusion + brackets" as an approved long-lead. Lead times on the BOM are production days from
SendCutSend's pages, excluding shipping.

## Risks and open questions

| # | Item | Owner / where | Status |
|---|---|---|---|
| 1 | Seam at X = 500 near the arm and through CTS | PGM-REQ, MCORE-74 | designed around; ICD-01 note proposed |
| 2 | WIO X extent assumed 0–330 | PGM-REQ, MCORE-74 | assumption |
| 3 | Cell mass: v1.0 90 kg cap vs ~121 kg allocation total | PGM-REQ, MCORE-75 | closed by plan.md v1.1 (SYS-024 = 130 kg, now 170 kg by ADR-0017); cell roll-up in `00-program/requirements/calcs/mass_rollup.py` |
| 4 | 120 mm service height vs vacuum pump and bottle heights (compressor off the cell, ADR-0017) | ELC-PWR / WET-EXH, MCORE-75 | open (leg length is one parameter) |
| 5 | No frame ↔ enclosure ICD; deck sealing; exhaust route | FRM-ENC, MCORE-76 | proposed ICD-08 |
| 6 | Cost of ~1 043 taps at SendCutSend vs cut-only Ø5.0 + hand tapping per station | owner | question in PR |
| 7 | B601-DM screw thread and length; arm CoG radius (0.38 m assumed) | ARM-INT, on arm delivery | UNVERIFIED |
| 8 | Cast bracket hole offset (40 mm assumed); levelling foot part and height; 0.190" 5052 availability | at order time | UNVERIFIED, one parameter each |
| 9 | Plate as-received flatness; laser tolerance as positional tolerance | on receipt (04-build inspection) | UNVERIFIED |
| 10 | PGM-REQ cell roll-up gave 160.6–199.8 kg, over SYS-024 = 130 kg (G-19) | owner (SYS-024), PGM-REQ | closed 2026-12-14: ADR-0017 raised SYS-024 to 170 kg (roll-up 144.9–161.7 kg); feet uprated to ≥ 150 kg, C4b/C9 re-run at 170 kg (`SYSTEM_MASS_CAP`), all pass. ADR-0017 also asks this unit for ≤ 25 g corner brackets (study BAS-2, −1.9 kg) when the bracket part is chosen |

## Sources

* SendCutSend 6061 (thicknesses, ±0.005" laser, lead time): https://sendcutsend.com/materials/6061-aluminum/ — tapping (M6 hole 5.16 mm, 3×D depth, spacing rule): https://sendcutsend.com/services/tapping/ — processing limits (tapping 36 × 46 in, countersink 14 × 46 in at 0.250" 6061): https://sendcutsend.com/materials/processing-min-max/ (all read 2026-12-13).
* 4040 slot-8 extrusion: item "Profile 8 40x40 light" 0.0.026.33 (1.74 kg/m, I 9.00 cm⁴, It 1.36 cm⁴, Ø6.8 bore, groove extraction 2500 N) and RS 7613335 (1.85 kg/m, I 9.81 cm⁴): https://static.mercateo.com/ff/6996b3ad28464d939bc17e037ed63c99/pdf/7613335_eng_tds.pdf , https://docs.rs-online.com/6c2f/A700000016010640.pdf .
* 6061-T6 properties (E 68.9 GPa, G 26 GPa, yield 276 MPa, shear 207 MPa, 2.70 g/cc): https://asm.matweb.com/search/SpecificMaterial.asp?bassnum=MA6061t6 . 5052-H32 density 2.68 g/cc: https://asm.matweb.com/search/SpecificMaterial.asp?bassnum=MA5052H32 .
* reBot B601-DM (4.7 kg, 1.5 kg payload, 767 mm reach, G-clamp mount): https://www.seeedstudio.com/reBot-Arm-B601-DM-Bundle.html ; base geometry: https://github.com/Seeed-Projects/reBot-DevArm (commit 2bbcc50, `hardware/reBot_B601_DM/`).
* A2-70 yield 450 MPa: ISO 3506-1. M4 stress area 8.78 mm²: ISO 898-1 table.
