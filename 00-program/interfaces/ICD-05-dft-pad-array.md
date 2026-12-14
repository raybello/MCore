# ICD-05 · Design-for-test pad array

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Wafer layout: SW-CAM (MCORE-56) KiCad template, PRC-TVY test vehicles. Probe card: PRS-T2P (MCORE-29). Switching: ELC-TMB (MCORE-51). Vision: SW-VIS |
| Satisfies | SYS-003, SYS-008, SYS-009; PRS-T2P-R01…R05; ELC-TMB-R03; SW-CAM-R01, R04; SW-VIS-R03; ADR-0005 |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` section C6 |

## 5. Definition

### 5.1 Pad array geometry
| Item | Value | Source |
|---|---|---|
| Pads | 2 rows × 8 columns = 16 pads | ADR-0005, PRS-T2P-R01 |
| Pad size | 150 × 150 µm, square, Au (the wafer film) | plan.md 6.1.8, SYS-008 |
| Pitch | 300 µm in X (column) and 300 µm in Y (row), proposal for Y | PRS-T2P-R01 states 300 µm along the row; the row spacing is TBD-PRS-T2P (cantilever card geometry) |
| Array outline | 2250 × 450 µm (pad edges) | C6 |
| Array origin Fa | centre of the outline. +X along the rows from pad 1 toward pad 8; +Y from row A toward row B | this ICD |
| Clearance | no other metal within 50 µm of any pad. Isolation gaps ≥ 20 µm (SYS-004) are allowed between the pads' own traces | proposal |
| Orientation in Fw | rows parallel to wafer X (ICD-03 §3.1) at 0°; 180° is allowed if the design flags it | proposal; card rotation is not motorised for the probe |

```
 Pad numbering (top view, wafer frame orientation 0°)          scale: 1 char ≈ 75 µm
         +Y
          ▲     F2 ✚                                                 
          │   row B  [9] [10] [11] [12] [13] [14] [15] [16]   ← sense side of Kelvin pairs
          │                         Fa ┼                          300 µm row pitch (proposal)
          │   row A  [1] [2]  [3]  [4]  [5]  [6]  [7]  [8]    ← force side
          │   ◣ pin-1 mark                                     F1 ✚
          └────────────────────────────────────────────► +X
   column pitch 300 µm, pad 150 × 150 µm
```

### 5.2 Orientation mark and local fiducials
| Item | Value |
|---|---|
| Pin-1 mark | an L-shaped metal mark, 100 µm legs, 20 µm wide, 75 µm outside pad 1's outer corner (−X, −Y) |
| Local fiducials F1, F2 | crosses 100 µm arm length, 20 µm line, centred at Fa + (+1500, −400) µm and Fa + (−1500, +400) µm. They are diagonally opposite so that rotation is measurable. Each lies within one FOV (0.85 × 0.7 mm, PRS-OPT-R02) of the nearest array end. |
| Why local fiducials | the array (2.25 mm) is wider than the FOV (0.85 mm) (C6). SW-VIS locates F1 and F2 to ≤ 1 µm (SW-VIS-R03) and computes the array pose before touchdown. |
| Keep-out | 200 µm **feature-free** square around each fiducial centre: no other copper feature and no other scribing in it. Under isolation routing (ADR-0008) a fiducial is a scribed cross in unbroken metal, so the square is metal with only the cross scribed in it, not metal-free. SW-CAM generates the crosses from these positions (SW-CAM design review Q2, [MCORE-154](https://plane.raybello.com/voltpak/browse/MCORE-154/)) |

### 5.3 Net-to-pad assignment rules (SW-CAM DRC enforces these)
| Rule | Assignment |
|---|---|
| R1 Ground | pad 1 (force) + pad 9 (sense) = GND. Always. |
| R2 Supply | pad 2 (force) + pad 10 (sense) = main supply rail (VDD). Unused → leave unconnected. |
| R3 Kelvin pairs | column n is a force/sense pair: pad n (row A) = force, pad n+8 (row B) = sense. Use it for 4-wire R (ELC-TMB-R02). |
| R4 Signals | columns 3–7: signals or Kelvin pairs. Single-ended signals use row A first. |
| R5 Guard | column 8 (pads 8 and 16) are the guard-capable needles (PRS-T2P-R04: guard on 2 lines). For > 10 MΩ isolation tests, the net under test goes on 7 or 15 and the guard on 8/16. |
| R6 Power trace | every pad carrying supply current connects through a trace **≥ 500 µm** wide (plan.md SW-CAM-R01, calc D2: 200 µm gives a 12 % drop at TV-1 current). A neck ≤ 1 mm long, narrower than 500 µm, into a 150 µm DFT pad is allowed when the SW-CAM-R03 drop check passes on that net (SW-CAM `P-NECK` warning; below the R03 limit `P-MIN` error). Was ≥ 200 µm (SW-CAM design review Q3, [MCORE-154](https://plane.raybello.com/voltpak/browse/MCORE-154/)) |
| R7 Pad map file | SW-CAM exports `dft_map.yaml`: pad → net, role (force/sense/guard), expected test (continuity, isolation, R, Vf, functional) for SW-ORC/ELC-TMB (SW-CAM-R04) |

### 5.4 Placement on the wafer
| Item | Value | Source |
|---|---|---|
| Allowed region | anywhere inside the 50 × 50 mm patterning field. The probe is an in-view tool (ICD-02 §2.6), so the 28 × 50 mm placement-field limit does not apply. | SYS-003 |
| Component keep-out | no placed part within 3.0 mm of the array outline on the needle-entry side of the card (−Y in Fa), and within 1.0 mm elsewhere (proposal; card body height at 10–15° tilt). | TBD-PRS-T2P |
| Multiple arrays | allowed; each has its own F1/F2 and a distinct ID in `dft_map.yaml` | |

### 5.5 Wafer global fiducials (registration, SYS-006)
| Item | Value |
|---|---|
| Number / position | 4 crosses at (±24.0, ±24.0) mm in Fw (ICD-03 §3.1), i.e. inside the field corners. Reachable with the 50 mm coarse stroke plus ±3 mm fine stroke. |
| Shape | cross 200 µm arm length, 20 µm line, plus a vernier pair for overlay readout (SW-VIS-R05, PRC-TVY-R01) |
| Keep-out | 1.0 × 1.0 mm **feature-free** square around each (no other copper feature or scribing; the cross is scribed in unbroken metal, ADR-0008), excluded from the usable field |
| Process | scribed in the first pattern step (bare-wafer scan uses the chuck fiducials PRS-CHK-R05 + wafer edge) |

### 5.6 Touchdown budget (SYS-008)
Half pad width 75 µm − needle XY error 10 µm (PRS-T2P-R02) − registration 5 µm (SYS-006) − tip radius 10 µm
= **50 µm** per side left for scrub and margin (C6). The scrub length at 50 µm over-travel (PRS-T2P-R03) must
therefore be ≤ 40 µm (10 µm margin, proposal). Scrub length is **UNVERIFIED**, TBD-PRS-T2P (measure the scrub mark length on Au).

## 6. Verification
| Item | Method |
|---|---|
| Geometry | I: TV-0/TV-1 layout DRC in SW-CAM; microscope measurement of pad size ±2 µm |
| Fiducial detection | T: SW-VIS locates F1/F2 ≤ 1 µm on TV-0 |
| First-touch contact | T: 100 touchdowns, 100 % contact (SYS-008, PRS-T2P-R03) |

## 7. Open items
| # | Item | Owner |
|---|---|---|
| 05-1 | Row pitch (Y) of the needle array | PRS-T2P |
| 05-2 | Scrub length at 50 µm over-travel | PRS-T2P |
| 05-3 | Component keep-out vs card body | PRS-T2P, SW-CAM |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-14 | §5.2, §5.5 fiducial keep-outs "metal-free" → "feature-free" (scribed crosses in unbroken metal, ADR-0008); §5.3 R6 power trace 200 → **500 µm** (plan.md SW-CAM-R01), ≤ 1 mm necks into DFT pads when the R03 drop check passes. SW-CAM design review Q2, Q3 (PR #52), [MCORE-154](https://plane.raybello.com/voltpak/browse/MCORE-154/) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-13 | First full draft: geometry, numbering, fiducials, net rules, budget | agent:claude-pgm-req (MCORE-61) |
