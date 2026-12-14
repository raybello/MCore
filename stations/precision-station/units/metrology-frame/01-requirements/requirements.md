# PRS-MFR · Metrology frame: granite base + bridge — Requirements

Controlled copy for this unit, **rev. B to plan.md v1.2** (6.1.1; v1.1 changes 6, 8, 25, 26; v1.2 change 7 /
ADR-0017 item MFR-1). R01–R08 are the plan.md targets word for word. R09–R12 are derived requirements; each
names its parent. Requirement IDs are stable: never renumber, only add or mark `DELETED`.

Verification: **T** test, **A** analysis, **I** inspection, **D** demonstration.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-MFR-R01 | Granite surface plate | 12 × 12 × 2 in (304.8 × 304.8 × 50.8 mm), grade A (flatness ≤ 2.5 µm), black granite | I |
| PRS-MFR-R02 | Isolation | 4 sorbothane (or equivalent) feet, natural frequency 8–15 Hz with full load | T |
| PRS-MFR-R03 | Bridge | 6061 uprights + beam; beam and other bridge parts milled on the Carvera (each fits 300 × 200 × 130); the ≈ 394 mm columns made by JLCPCB CNC or SendCutSend, whichever quotes cheaper (owner decision 22), clear span ≥ 160 mm, clear height under the beam adjustable 260–310 mm above granite (≥ wafer surface + 30 mm, ICD-08); microscope face and dock face per ICD-08 | I |
| PRS-MFR-R04 | Bridge stiffness | ≤ 0.2 µm deflection at the tool tip for 0.5 N vertical tip load (FEA + test) | A, T |
| PRS-MFR-R05 | Attachment | bridge to granite via M6 inserts epoxied in diamond-drilled holes + 2 dowels; repeatable re-mount ≤ 10 µm | T |
| PRS-MFR-R06 | Thermal | loop symmetric about the optical axis; computed tip-to-wafer drift ≤ 1 µm / °C laterally | A |
| PRS-MFR-R07 | Deck interface | 3-point kinematic mount on the deck (ICD-01), total mass ≤ 30 kg (owner decision 23; ≈ 26.7 kg estimated with the raised bridge, calc D7) | I |
| PRS-MFR-R08 | Modularity | stage adapter pattern accepts both 50 mm and 100 mm stroke stages of the same family (v1.1) without re-machining the granite | I |
| PRS-MFR-R09 | Bridge dynamics (parent SYS-014) | first natural frequency of the bridge with its payload (PRS-OPT microscope on the face, PRS-DCK dock + heaviest tool on the columns) ≥ 200 Hz, by FEA at every clear-height setting; confirmed by tap test | A, T |
| PRS-MFR-R10 | Manufacturability (parent SYS-020, DR-08) | every made part on a legal route of `00-program/fab-routes.yaml` and inside its envelope; Carvera features ≤ 12.7 mm deep per setup (4 × 1/8" tool); two-sided Carvera parts carry dowel or stock-face re-registration | I |
| PRS-MFR-R11 | Lateral retention (parent DR-03, SYS-021) | granite on its isolators is retained laterally by snubbers to ±1.0 mm of its nominal position relative to the kinematic mount (inside the ±1.5 mm arm capture of DR-03) | I |
| PRS-MFR-R12 | Interfaces to sibling units (parent SYS-021) | the granite carries the PRS-CXY base-plate pattern of ICD-08 8.3; the bridge carries the PRS-OPT face of ICD-08 8.6 and the PRS-DCK bar mounting on the column front faces (PRS-DCK design, approved 2026-12-14) with a Ø64 mm corridor above the dock centre kept free of bridge parts; the bridge's Y fixed point and Y thermal centre lie in Y = 0 (ICD-08 8.6); the optical axis is the XY datum of all of them | I |

### Interpretation notes (no target is weakened)
* **R01 / R08 / MFR-1.** The v1.0 stage base plate (MFR-107) is deleted: the PRS-CXY base plate sits on the granite
  (ICD-08 8.3, ADR-0017 item MFR-1). R08 is met by that plate: it carries holes for both stage lengths, and a new
  one is one part; the granite inserts never change.
* **R03 column length.** "≈ 394 mm" is the plan's estimate (calc D7, two bolt rows). The design uses 440 mm to
  fit a third bolt row for R09 (design.md 2.2); the route rule of decision 22 is unchanged.
* **R03 span.** Kept at 210 mm (≥ 160). PRS-CXY stage geometry is pending the owner's call to PBC (ORD-002,
  owner decision 21): the 210 mm span takes a ≤ 200 mm fixed body of a 100 mm-stroke X stage (flagged assumption).
* **R04 scope.** "At the tool tip" is the bridge deflection only: the displacement of the dock mounting faces
  on the columns, carried rigidly to the tool working point. Dock and tool compliance belong to PRS-DCK
  (its R11) and the tool units. (Q2 of v1.0, MCORE-67; scope confirmed in the redesign brief of 2026-12-14.)
* **R06 scope.** "Per °C" is a uniform soak of the loop by 1 °C. The 40 mm offset of the PRS-OPT face behind the
  axis (ICD-08 8.6) is included. Gradients are reported for SYS-013.
* **R07 mass.** "Total mass" is the mass of this unit alone (owner decision 23; v1.0 Q3, MCORE-67). The loaded
  station (this unit + PRS-CXY, FST, CHK, OPT, DCK and the docked tool) is limited separately to ≤ 35 kg in
  ICD-01 §1.3, under the 35.1 kg FRM-BAS C4b limit.
* **R02 load.** "Full load" = the sprung part of this unit plus every sibling payload on the granite, with the
  heaviest tool docked.

## Dependencies

| Depends on | What is needed | Status |
|---|---|---|
| PRS-CXY ([MCORE-23](https://plane.raybello.com/voltpak/browse/MCORE-23/)) | base-plate pattern on the granite (ICD-08 8.3); stage family, mass and body length | pattern in ICD-08; stage mass and geometry wait on the PBC call (ORD-002) |
| PRS-FST ([MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/)), PRS-CHK ([MCORE-25](https://plane.raybello.com/voltpak/browse/MCORE-25/)) | stack heights → H_w = 240.0 (ICD-08 8.2); masses 1.43 kg, 0.09 kg; FST envelope Ø170 | published |
| PRS-OPT ([MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/)) | face position and pattern (ICD-08 8.6), mass 1.25 kg and CG | published (PR #5) |
| PRS-DCK ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)) | dock bar on the column front faces, bolt positions, Ø64 corridor, mass 0.417 kg | approved 2026-12-14 (PR #28) |
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | deck grid, PRS footprint, C4b station limit 35.1 kg, deck height | published |
| FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) | precision-zone ±0.5 °C; enclosure height vs the PRS height (SYS-001) | open (ICD-08 8.9-5) |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-01 loaded-station limit; ICD-08 | ICD-08 exists; ICD-01 limit added with this revision |

## Interfaces

| Interface | ICD | This unit provides | Counterpart |
|---|---|---|---|
| Station ↔ deck | ICD-01 | 3-point kinematic feet (cone / vee / flat) on the PRS footprint; unit ≤ 30 kg, loaded station ≤ 35 kg | FRM-BAS |
| Granite ↔ PRS-CXY base plate | ICD-08 8.3 | 4 M6 inserts and 2 pins (round on the axis, diamond at (0, +100)) | PRS-CXY |
| Bridge ↔ microscope | ICD-08 8.6 | vertical face facing −Y at y = +40.0, ≥ 90 × 120 mm, 4 × M6 on 50 × 80 + 2 × Ø4 H7 | PRS-OPT |
| Bridge ↔ dock | ICD-08 8.7 (being updated to the PR #28 bar, [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/)), ICD-02 | 2 × M6 per column front face at x = ±117.7, z = H_w + 18 / + 30; Ø64 corridor above C free | PRS-DCK |
| Utilities | ICD-07 | none (passive unit); cable and vacuum lines pass between the columns | FRM-BAS, PRS-FST |

## Open questions

| # | Question | Status |
|---|---|---|
| Q1 | Where are the PRS-internal patterns controlled? | **Closed:** ICD-08 (PGM-REQ, [MCORE-66](https://plane.raybello.com/voltpak/browse/MCORE-66/)). |
| Q2 | R04 scope | **Closed:** bridge deflection only (note above, [MCORE-67](https://plane.raybello.com/voltpak/browse/MCORE-67/)). |
| Q3 | R07 meaning | **Closed:** unit alone, ≤ 30 kg (owner decision 23); loaded station ≤ 35 kg in ICD-01 ([MCORE-67](https://plane.raybello.com/voltpak/browse/MCORE-67/)). |
| Q4 | 100 mm-stage body length | **Open, flagged assumption:** span kept at 210 mm; PBC geometry pending the owner's call ([MCORE-68](https://plane.raybello.com/voltpak/browse/MCORE-68/), ORD-002). |

Design-stage questions for the owner are in `../03-review/review.md`.
