# ICD-10 · Frame ↔ enclosure

| | |
|---|---|
| Status | **DRAFT** (PGM-REQ, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)), first draft 2026-12-14. Owner signs with the FRM-ENC 03-review. |
| Sides | Frame and deck: FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/), in 04-build). Enclosure cage, panels, doors, FFU: FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/), at requirements). Wet sub-enclosure and exhaust: WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)) |
| Satisfies | SYS-001, SYS-015, SYS-016, SYS-023, SYS-024; FRM-BAS-R01, R07, R13, R15, R16; FRM-ENC-R01…R09; WET-EXH-R01, R02, R05; ARM-INT-R02 |
| Sources | FRM-BAS `02-design/design.md` R07, R09, R13, R15, R16 and `cad/layout.py` (PR #37); intake [MCORE-76](https://plane.raybello.com/voltpak/browse/MCORE-76/); ARM-INT design §9 (PR #34: roof height at the arm); ADR-0017 (panels); ADR-0019 (guard locking); system-requirements G-01, G-09, G-15 |

Bench frame of plan.md 3.1 (ADR-0018): origin front-left on the bench top, X right, Y back, Z up; deck top z 186.2.

## 10.1 Envelope (SYS-001)
| Item | Value | Source |
|---|---|---|
| Footprint | the whole cell, enclosure included, inside **x 0…1000, y 0…850**; the frame itself is 1000 × 850 (feet brackets inside since the FRM-BAS 03-review, [MCORE-127](https://plane.raybello.com/voltpak/browse/MCORE-127/)) | SYS-001; FRM-BAS-R01 |
| Height | enclosure top incl. FFU ≤ **1100** above the bench; deck top 186.2 (196.2 with the feet fully up) leaves ≥ 904 mm | SYS-001; FRM-BAS-R07, C2 |
| Protrusions | nothing beyond the 1000 × 850 outline except the Ø100 exhaust duct, which is declared (gap G-01: FRM-ENC adds the requirement) | G-01 |
| Inner faces | stations stay ≥ 30 mm inside the enclosure inner faces (ICD-01 §1.5) | ICD-01 |
| Roof at the arm | roof inner face **≥ 686 mm above the deck** (872 bench) over the arm working volume: 656 mm highest arm point over all hand-offs + 30 mm (ARM-INT-R02) | ARM-INT design §9 (PR #34); UNVERIFIED until ARM-INT 03-review |
| PRS height | camera top + cable ≈ 720 mm above the deck (ICD-01 §1.3), 906 bench, under the FFU | ICD-01 §1.3; ICD-08 8.9-5 |

## 10.2 Cage attachment: the perimeter band (FRM-BAS-R13)
| Item | Value | Source |
|---|---|---|
| Band | **40 mm** wide along all four deck edges, reserved for the cage; no station hardware in it | FRM-BAS-R13; placements.yaml `band` |
| Holes | **38 × Ø6.6** through the band at **20 mm inset**, about every 100 mm (≤ 200 mm), over the top slot of the perimeter 4040 rails; none at the plate seam line x = 500 | FRM-BAS design R13 |
| Fastening | M6 A2 (DR-09) cage bolts through the cage bottom rail, the band hole and into a T-nut in the 4040 top slot, so cage, deck and frame clamp together. Until the cage exists, FRM-BAS fits M6 button screws there | FRM-BAS design R13 |
| Cage bottom rail | 2020 or 4040 (FRM-ENC-R01), ≤ 40 mm wide so it stays in the band | FRM-ENC-R01 |
| Loads | cage + panels + FFU + doors ≈ 23.8 kg high (mass roll-up), carried by the perimeter rails; FRM-BAS C4b already books it on the perimeter | `00-program/requirements/calcs/mass_rollup.md`; FRM-BAS C4b |
| Seal | a closed-cell foam or EPDM gasket strip under the cage bottom rail on the band (≤ 3 mm compressed), so the band joint does not leak (§10.3) | proposal, TBD-FRM-ENC |

## 10.3 Sealing for +2–5 Pa (FRM-ENC-R03) — answer to MCORE-76 Q1
The FFU keeps the cell **+2–5 Pa** above the room; the wet sub-enclosure is excluded from that balance (FRM-ENC-R03,
WET-EXH-R05). The deck is the floor of the pressurised volume, so every opening in it is closed:
* **Plate seam** (x = 500): a 0.2 mm PTFE or aluminium tape over the seam on the deck top, or a foam strip on the seam
  member under it (FRM-BAS chooses; the seam is already supported by the seam member).
* **Pass-throughs** (one 80 × 40 mm per zone, FRM-BAS R09): the TPU grommet (FRM-BAS print part) with a split
  membrane; an unused pass-through gets a blank cover. Cable and tube count per grommet TBD per station.
* **Unused grid holes** are open M6 taps in a 6.35 mm plate. Leakage estimate: open area ≈ 1360 × 20 mm² ≈ 0.027 m²
  (Ø5.0 holes, ICD-01 §1.2). With every hole open the FFU cannot hold +2 Pa (UNVERIFIED: check against the FFU
  curve in FRM-ENC 02-design). Rule: **holes not used by a station are plugged** (snap-in plugs or tape) or the deck
  underside is closed by a sheet; FRM-ENC sizes the leakage budget and picks the method.
* **Doors**: compressible gasket on the frames; guard-locking switches on the front doors (FRM-ENC-R02, ADR-0019).

## 10.4 Exhaust route — answer to MCORE-76 Q2
* **Proposed (owner signs with this ICD):** the Ø100 mm wet exhaust (WET-EXH-R02) leaves **through the wet-side (left, x = 0) enclosure panel above the deck**,
  not through the deck. Reasons: no electronics and no ignition source under the WET zone (SAF-HAZ FMEA E-04, FRM-BAS
  R16: the WET under-deck zone is waste containment only); the duct stays in the negative-pressure wet volume up to the
  wall, so a duct leak draws air in rather than pushing vapour out; the deck stays one flat sealed floor (§10.3).
* Duct spigot on the left panel, inside y 550–850 and above the deck, position TBD-WET-EXH; the airflow switch sits in
  the duct (SAF-HAZ SF-05). The spigot and duct are the only declared protrusion (G-01).
* The wet make-up air grille (WET-EXH-R05) is also on the wet-side panel; the grille is FRM-ENC's, sized by WET-EXH.

## 10.5 Wet sub-enclosure ↔ cell enclosure
* WET-EXH builds the sub-enclosure inside the WET zone (x 0–330, y 550–850). Its outer walls on the left (x = 0) and
  back (y = 850) are the cell enclosure panels; its **arm-side wall is at x ≤ 300 and ≤ 400 mm above the deck**
  (ICD-01 §1.3, ARM-INT Q4), with the arm access opening in it (ICD-07 §7.4).
* The sub-enclosure stays ≥ 5 Pa below the cell (WET-EXH-R01). Its joint to the cell panels is sealed with the same
  gasket as §10.2.

## 10.6 Under-deck zone and noise (SYS-023, gap G-15) — FRM-ENC-R09
* Under-deck reservations on the bench (FRM-BAS R16): WASTE x 25–325, y 560–805; **VAC PUMP x 345–485, y 600–800**;
  AIR x 800–975, y 620–820; each ≤ 125 mm high. The pump stands on ≥ 4 elastomer mounts on the bench (FRM-BAS-R15,
  vibration; gap G-10).
* Noise is FRM-ENC's: SYS-023 ≤ 60 dBA at 1 m during processing, allocated by FRM-ENC-R09 to the FFU, the extraction
  fan and the vacuum pump. FRM-ENC decides whether the under-deck zone needs a **skirt** (panels on the frame legs
  below the deck, inside the footprint) or an absorbing lining around the pump; if it adds a skirt, it bolts to the
  outer T-slots of the frame legs and perimeter rails and keeps the AIR inlet (right side) and cable entries open.
* Sound-level test at M3 (FRM-ENC-R09).

## 10.7 Thermal partition (SYS-013, gap G-09) — FRM-ENC-R08
FRM-ENC-R08 adds a thermal partition between the PRS zone (x 620–1000, y 300–850) and the CTS/CUR hotplates, the PSUs
and the PC, with a heat-load analysis. Any partition wall stands on the deck between zones and is fixed to the cage
roof rail, not to a station; it respects the arm corridor and the ICD-01 keep-outs. Its position is TBD-FRM-ENC.

## 10.8 Verification
| Item | Method |
|---|---|
| Footprint and height | I: tape and height gauge on the assembled cell (FRM-ENC 05) |
| Band bolts | I: all 38 positions fitted, torque per FRM-BAS |
| +2–5 Pa | T: micromanometer, cell vs room, doors closed, FFU at the set point (FRM-ENC-R03) |
| Exhaust | T: anemometer at the duct (WET-EXH-R02) |
| Noise | T: sound-level meter at 1 m on 4 sides during a run (FRM-ENC-R09, M3) |

## 10.9 Open items
| # | Item | Owner |
|---|---|---|
| 10-1 | Grid-hole leakage budget and plugging method vs the FFU curve | FRM-ENC |
| 10-2 | Seam sealing method (tape on top vs strip under) | FRM-BAS |
| 10-3 | Duct spigot position on the left panel; grille size | WET-EXH, FRM-ENC |
| 10-4 | Under-deck skirt or lining (noise) | FRM-ENC |
| 10-5 | Roof height at the arm after the ARM-INT 03-review | ARM-INT, FRM-ENC |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-14 | First draft from FRM-BAS design (PR #37), intake [MCORE-76](https://plane.raybello.com/voltpak/browse/MCORE-76/), [MCORE-132](https://plane.raybello.com/voltpak/browse/MCORE-132/), [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/), ARM-INT design §9 (PR #34) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
