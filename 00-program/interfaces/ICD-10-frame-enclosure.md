# ICD-10 · Frame ↔ enclosure

| | |
|---|---|
| Status | **DRAFT** (PGM-REQ, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)), first draft 2026-12-14; **as-designed values** of FRM-ENC (PR #56) and WET-EXH (PR #50) folded in 2026-12-14 ([MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/), [MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/)). Owner signs at M0 / MV. |
| Sides | Frame and deck: FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/), in 04-build). Enclosure cage, panels, doors, FFU: FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/), in 04-build). Wet sub-enclosure and exhaust: WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/), in 04-build) |
| Satisfies | SYS-001, SYS-015, SYS-016, SYS-023, SYS-024; FRM-BAS-R01, R07, R13, R15, R16; FRM-ENC-R01…R09; WET-EXH-R01, R02, R05; ARM-INT-R02 |
| Sources | FRM-BAS `02-design/design.md` R07, R09, R13, R15, R16 and `cad/layout.py` (PR #37); intake [MCORE-76](https://plane.raybello.com/voltpak/browse/MCORE-76/); ARM-INT design §9 (PR #34: roof height at the arm); ADR-0017 (panels); ADR-0019 (guard locking); system-requirements G-01, G-09, G-15 |

Bench frame of plan.md 3.1 (ADR-0018): origin front-left on the bench top, X right, Y back, Z up; deck top z 186.2.

## 10.1 Envelope (SYS-001)
| Item | Value | Source |
|---|---|---|
| Footprint | the whole cell, enclosure included, inside **x 0…1000, y 0…850**; the frame itself is 1000 × 850 (feet brackets inside since the FRM-BAS 03-review, [MCORE-127](https://plane.raybello.com/voltpak/browse/MCORE-127/)) | SYS-001; FRM-BAS-R01 |
| Height | enclosure top incl. FFU ≤ **1100** above the bench; deck top 186.2 (196.2 with the feet fully up) leaves ≥ 904 mm | SYS-001; FRM-BAS-R07, C2 |
| Protrusions | nothing beyond the 1000 × 850 outline or above 1100 mm (nominal deck and feet fully up) except the declared items: the WET-EXH Ø110 exhaust spigot and duct and its Ø50 cabinet branch (§10.4), the WET-EXH-R17 aqueous lines, the mains/air/data entries on the right side. Door swing is declared for the install guide. As designed: bounding box x 0.5–996, y 0.5–846, z ≤ 1082 (1092 feet up) | **FRM-ENC-R07** (gap G-01 closed); FRM-ENC design §2, calc G |
| Inner faces | **as designed: x 30 / 970, y 30 / 820**; stations stay ≥ 30 mm inside them (ICD-01 §1.5, with the CTS and CUR deviations listed there). These replace the ARM-INT allocation 40 / 960 / 40 / 810 | FRM-ENC design §2; ICD-01 §1.5 |
| Arm clearance | the 30 mm from the inner faces and the roof applies to the **executed arm** (owner decision 2026-12-21, wording clarification, [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)): the planner keeps the commanded path at 30 mm plus the measured tracking displacement (SW-ORC design §8.3 and Q18, ADR-0025); the number is unchanged | owner 2026-12-21; SW-ORC design |
| Roof at the arm | roof inner face **793.8 mm above the deck** (panel underside z 980 bench), replacing the ARM-INT allocation of 794 (0.2 mm under it, covered by the 30 mm rule: arm ≥ 48.4 mm from wall/roof in FRM-ENC calc R); ≥ 686 needed (656 highest arm point + 30) | FRM-ENC design §2, §12, calc R; ARM-INT design §9 |
| CUR canopy keep-out | 5052 canopy **x 780–940, y 420–550, from deck + 640** to the roof, Ø100 relief vent + backdraft flap at (860, 485) (ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/); mirrored from x 60–220) | FRM-ENC design §2, §6; ADR-0024 |
| FFU | own-build H13 305 × 305 × 69 over Top-Left PRS (filter x 57.5–362.5, y 422.5–727.5, centre (210, 575); ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)), 2 × 120 mm 24 V fans, closed loop on an SDP810 cell Δp at +3.5 Pa; top at z 1082 | FRM-ENC design §2, §4; ADR-0024 |
| PRS height | camera top + cable ≈ 720 mm above the deck (ICD-01 §1.3), 906 bench, under the FFU | ICD-01 §1.3; ICD-08 8.9-5 |

## 10.2 Cage attachment: the perimeter band (FRM-BAS-R13)

Revision for owner decision 2026-12-25: 2020-only base. No change to hole coordinates, deck datum, sealing plane or cage.
| Item | Value | Source |
|---|---|---|
| Band | **40 mm** wide along all four deck edges, reserved for the cage; no station hardware in it | FRM-BAS-R13; placements.yaml `band` |
| Holes | **38 × Ø6.6** through the band at **20 mm inset**, about every 100 mm (≤ 200 mm), over the top slot of the perimeter 2020 rails; none at the plate seam line x = 500 | FRM-BAS design R13 |
| Fastening | M5 A2 (BD-03, DR-09) cage bolts through the cage bottom rail, the band hole and into a T-nut in the 2020 slot 6, so cage, deck and frame clamp together. Until the cage exists, FRM-BAS fits M6 button screws there | FRM-BAS design R13 |
| Cage bottom rail | 2020 (FRM-ENC-R01), ≤ 40 mm wide so it stays in the band | FRM-ENC-R01 |
| Loads | enclosure **25.84 kg** (design; allocation **26.0 kg**, FRM-ENC-R11, Project Manager Q1; was 23.8 kg), carried by the perimeter rails; FRM-BAS C4b already books the non-station mass on the perimeter | `00-program/requirements/calcs/mass_rollup.md`; FRM-ENC calc M3; FRM-BAS C4b |
| Seal | closed-cell EPDM foam strip under the cage bottom rail on the band (3 mm compressed); cage rails x/y 10–30 from each deck edge, bottom rails z 189.2–209.2 | FRM-ENC design §2, §3.1 |
| Bolts | the 38 band bolts become the cage bolts: M5 captive band sets with 36 mm load bars in both slots (BD-03 revision, trim to measured engagement). Coupon-test fit and extraction before assembly. Retain M6-capable deck points for temporary attachment | FRM-ENC design §3.1 |

## 10.3 Sealing for +2–5 Pa (FRM-ENC-R03) — answer to MCORE-76 Q1
The FFU keeps the cell **+2–5 Pa** above the room; the wet sub-enclosure is excluded from that balance (FRM-ENC-R03,
WET-EXH-R05). The deck is the floor of the pressurised volume, so every opening in it is closed:
* **Plate seam** (x = 500): **aluminium tape on the deck top** (open item 10-2 option (a), FRM-ENC design §3.2).
* **Pass-throughs** (one 80 × 40 mm per zone, FRM-BAS R09): the TPU grommet (FRM-BAS print part) with a split
  membrane; an unused pass-through gets a blank cover. Cable and tube count per grommet TBD per station.
* **Unused grid holes** are open M6 taps in a 6.35 mm plate. Leakage estimate: open area ≈ 1360 × 20 mm² ≈ 0.027 m²
  (Ø5.0 holes, ICD-01 §1.2). With every hole open the FFU cannot hold +2 Pa. **As designed (open item 10-1 closed):**
  the open Ø5 holes would leak 142 m³/h at 3.5 Pa (calc A4), more than the FFU's 100 m³/h at 0.3 m/s, so they are
  closed by **50 mm aluminium foil tape on the deck underside** along the hole rows (≈ 30 m; a station bolt pierces
  it), fitted at FRM-BAS assembly. Total leakage budget 33.8 cm² effective (17.9 m³/h at +3.5 Pa; FRM-ENC calc A3);
  the FFU loop holds ≥ +2 Pa up to 4.55 × that estimate (FRM-ENC-R18).
* **Second pass-through** for the CTS coater exhaust, Ø40 at (515, 778) (ICD-01 §1.6): grommet around the hose.
* **Doors**: compressible gasket on the frames; guard-locking switches on the front doors (FRM-ENC-R02, ADR-0019).

## 10.4 Exhaust route — answer to MCORE-76 Q2
* **Decided (WET-EXH and FRM-ENC designs; mirrored to Right wall by ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)):** the wet exhaust (WET-EXH-R02) leaves **through the wet-side (right, x = 1000) enclosure panel above the deck** directly toward the room window,
  not through the deck. Reasons: no electronics and no ignition source under the WET zone (SAF-HAZ FMEA E-04, FRM-BAS
  R16: the WET under-deck zone `x 675–975, y 560–805` is waste containment only); the duct stays in the negative-pressure wet volume up to the
  wall, so a duct leak draws air in rather than pushing vapour out; the deck stays one flat sealed floor (§10.3).
* **As designed** (WET-EXH design §2, §13; FRM-ENC design §2, §3.3; FRM-ENC-R16; ADR-0024):
  * DN110 spigot through a **Ø112 hole at (y 730, bench z 271.2)** in the fixed lower right wet panel; cabinet branch through
    a **Ø52 hole at (y 780, bench z 100)** in the right skirt. Both protrude (declared, FRM-ENC-R07). The Ø80 orifice
    and the airflow switch (SAF-HAZ SF-05) sit outside the right panel at the cell outlet flange; downstream of it the duct
    and fan are **site-supplied** (ADR-0022, ICD-07 §7.1).
  * **Make-up grille** in the right wet-side door: y 580–780, deck + 200…380 (200 × 180 gross, ≥ 50 % free), holder for an
    ISO coarse pad (WET-EXH-R05).
  * 2 × Ø22 bulkhead holes at (y 600 / 630, deck + 40) in the right panel for the aqueous lines to the bench-side tray (WET-EXH-R17).
  * Wet-side door 4.5 mm PC on the right wall y 542–818, deck + 155…410, hinged at y 820; coded magnetic safety switch Pilz PSEN ma1.4p
    (no lock, SF-03; FRM-ENC Q4). Wet-side e-stop box (ELC-PWR) in the **right cage band x 960–1000, y 470–530**.
  * Extraction fan off the cell: noise allocation for the site fan ≤ 45 dBA at 1 m (FRM-ENC-R09); −60 W on the cell
    power budget (ICD-07 §7.6).

## 10.5 Wet sub-enclosure ↔ cell enclosure
* WET-EXH builds the sub-enclosure inside the Top-Right WET zone (ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)): **x 715–958, y 552–808, roof 400 above the deck,
  with its own back wall**. Its **arm-side wall is at x ≥ 715** and
  ≤ 400 mm above the deck, with the arm access opening and its **shutter** (mechanism x 696–715, ≤ 312 above the deck).
* Its right **collar** is sealed by a gasket to a **flat sealing face at x = 960** that FRM-ENC provides: HDPE 9.53 mm
  sealing frame x 960.0–969.53, y 532–828, deck…deck + 420, aperture y 572–788, deck + 20…380.
* Under the deck, the **right skirt opening** for the extracted chemical-cabinet drawer door is at x = 996, y 564–801, bench
  z 2–121 (cabinet x 675–975, y 560–805, z 0–125 in the FRM-BAS WASTE zone); air/mains/data moves to the **left skirt** (`y 680–760`).
* The sub-enclosure stays ≥ 5 Pa below the cell (WET-EXH-R01; ≥ 12.7 Pa as designed with the shutter closed). The FFU
  goes to high during each WET hand-off (ICD-07 §7.4).

## 10.6 Under-deck zone and noise (SYS-023, gap G-15) — FRM-ENC-R09
* Under-deck reservations on the bench (FRM-BAS R16): WASTE x 25–325, y 560–805; **VAC PUMP x 345–485, y 600–800**;
  AIR x 800–975, y 620–820; each ≤ 125 mm high. The pump stands on ≥ 4 elastomer mounts on the bench (FRM-BAS-R15,
  vibration; gap G-10).
* Noise is FRM-ENC's: SYS-023 ≤ 60 dBA at 1 m during processing, allocated by FRM-ENC-R09 to the FFU, the extraction
  fan and the vacuum pump. **Decided (open item 10-4 closed): under-deck skirt** of 6 mm two-wall PC with louvres,
  planes x 4 / 996, y 4 / 846, bench z 3–139.8, clipped in the bottom slot of the perimeter rails; openings: WET
  cabinet door (left), air/mains/data (right, y 680–760), PSU intake louvre (front, x 70–230), outlet (back).
  Allocation 58.7 dBA ≤ 60 (margin 1.3 dB, thin, measured at M3); the vacuum pump must be **≤ 59 dBA at 1 m at the
  source** (FRM-ENC calc C).
* Sound-level test at M3 (FRM-ENC-R09).

## 10.7 Thermal partition (SYS-013, gap G-09) — FRM-ENC-R08
FRM-ENC-R08 adds a thermal partition between the PRS zone (x 620–1000, y 300–850) and the CUR hotplate, the PSUs
and the PC, with a heat-load analysis. **As designed:** no full-height wall (the arm crosses x 620 at z 223–674 over
y 197–498); instead the **CUR canopy + roof relief vent** (§10.1), the **sealed deck + vented skirt** for the PSUs and
PC, and the FFU over the PRS: 0.78 K ≤ 0.89 K worst case (margin 1.14, thin; measured at M3; fallback a 100 mm PC
downstand around the FFU opening). FRM-ENC design §6, calc B. Temperature sensors T1/T2 (TMP117) clip to the PRS-MFR
tray edges at (628 / 952, 640, deck + 110) (ICD-08 §8.8a, [MCORE-171](https://plane.raybello.com/voltpak/browse/MCORE-171/)). The PRS temperature follows the room
through the FFU: the **site requirement** room ≤ ±0.5 °C/h and no HVAC jet on the cell is in SYS-013 and
`gtm/docs/site-requirements.md` ([MCORE-172](https://plane.raybello.com/voltpak/browse/MCORE-172/)).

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
| 10-1 | Grid-hole leakage: **closed** (deck-underside foil tape, §10.3) | — |
| 10-2 | Seam sealing: **closed** (tape on top, option (a)) | — |
| 10-3 | Duct spigot and grille: **closed** (§10.4) | — |
| 10-4 | Skirt or lining: **closed** (skirt, §10.6) | — |
| 10-5 | Roof height at the arm: **closed** (793.8 mm, §10.1; ARM-INT re-runs its scene with the as-designed faces) | ARM-INT |
| 10-6 | Ø52 mm cabinet-branch duct must pass through the cabinet-door opening without fouling the door hinge or seal ([MCORE-241](https://plane.raybello.com/voltpak/browse/MCORE-241/)); FRM-STD to confirm clearance in build stage. | FRM-STD |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-21 | Wording clarification (owner-approved): §10.1 the 30 mm arm clearance applies to the executed arm (SW-ORC Q18, ADR-0025). No number changed | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)), for [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) |
| 2026-12-17 | ADR-0024 ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)): wet side, spigot, bulkheads, door, sealing frame, cabinet skirt opening, CUR canopy/vent, and ES2 mirrored to right wall (`x = 1000`); FFU mirrored to `(210, 575)` over Top-Left PRS; air/mains skirt opening to left wall (`x = 0`); enclosure mass unchanged (`25.84 kg`) | agent:gemini-mcore-257 ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)) |
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §10.9 open item 10-6 added (Ø52 cabinet branch through door opening, [MCORE-241](https://plane.raybello.com/voltpak/browse/MCORE-241/)). | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | As-designed values (FRM-ENC PR #56, WET-EXH PR #50): §10.1 protrusions (FRM-ENC-R07, G-01 closed), inner faces 30 / 970 / 30 / 820, roof 793.8, CUR canopy keep-out, FFU; §10.2 mass 25.84 / 26.0 kg, gasket, cage bolts; §10.3 deck-underside tape, seam tape on top, CTS pass-through; §10.4 Ø112 spigot, Ø52 branch, grille, bulkheads, wet door, site-supplied fan (ADR-0022); §10.5 sub-enclosure with its own back wall, arm-side wall x ≤ 285, sealing face at x = 40, skirt opening for the cabinet; §10.6 skirt; §10.7 canopy + vent partition, T1/T2 clips, site temperature; 10-1…10-5 closed ([MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/), [MCORE-156](https://plane.raybello.com/voltpak/browse/MCORE-156/), [MCORE-171](https://plane.raybello.com/voltpak/browse/MCORE-171/), [MCORE-172](https://plane.raybello.com/voltpak/browse/MCORE-172/), [MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | First draft from FRM-BAS design (PR #37), intake [MCORE-76](https://plane.raybello.com/voltpak/browse/MCORE-76/), [MCORE-132](https://plane.raybello.com/voltpak/browse/MCORE-132/), [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/), ARM-INT design §9 (PR #34) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
