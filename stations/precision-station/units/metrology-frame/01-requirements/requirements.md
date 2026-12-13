# PRS-MFR · Metrology frame: granite base + bridge — Requirements

Controlled copy for this unit (seeded from plan.md 6.1.1). R01–R08 are the plan.md targets, kept
unchanged. R09–R12 are derived requirements added in stage 01; each names its parent. Requirement IDs are
stable: never renumber, only add or mark `DELETED`.

Verification: **T** test, **A** analysis, **I** inspection, **D** demonstration.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-MFR-R01 | Granite surface plate | 300 × 300 × 50 mm, grade A (flatness ≤ 2.5 µm), black granite | I |
| PRS-MFR-R02 | Isolation | 4 sorbothane (or equivalent) feet, natural frequency 8–15 Hz with full load | T |
| PRS-MFR-R03 | Bridge | milled 6061 uprights + beam (each fits 300 × 200 × 130 Carvera envelope), clear span ≥ 160 mm, clear height adjustable 90–140 mm above granite | I |
| PRS-MFR-R04 | Bridge stiffness | ≤ 0.2 µm deflection at the tool tip for 0.5 N vertical tip load (FEA + test) | A, T |
| PRS-MFR-R05 | Attachment | bridge to granite via M6 inserts epoxied in diamond-drilled holes + 2 dowels; repeatable re-mount ≤ 10 µm | T |
| PRS-MFR-R06 | Thermal | loop symmetric about the optical axis; computed tip-to-wafer drift ≤ 1 µm / °C laterally | A |
| PRS-MFR-R07 | Deck interface | 3-point kinematic mount on the deck (ICD-01), total mass ≤ 25 kg | I |
| PRS-MFR-R08 | Modularity | stage adapter pattern accepts both 50 mm and 100 mm stroke stages of the same family (v1.1) without re-machining the granite | I |
| PRS-MFR-R09 | Bridge dynamics (parent SYS-014) | first natural frequency of the bridge with its payload (microscope ≤ 2.5 kg, dock + tool ≤ 0.75 kg) ≥ 200 Hz, by FEA; confirmed by tap test | A, T |
| PRS-MFR-R10 | Manufacturability (parent SYS-020, DR-08) | every made part on a legal route of `00-program/fab-routes.yaml` and inside its envelope; Carvera features ≤ 12.7 mm deep per setup (4 × 1/8" tool); two-sided parts carry dowel re-registration | I |
| PRS-MFR-R11 | Lateral retention (parent DR-03, SYS-021) | granite on its isolators is retained laterally by snubbers to ±1.0 mm of its nominal position relative to the kinematic mount (inside the ±1.5 mm arm capture of DR-03) | I |
| PRS-MFR-R12 | Interfaces to sibling units (parent SYS-021) | published mounting patterns, with datum and tolerance, for: stage base (PRS-CXY), microscope focus-rail mount (PRS-OPT), tool dock mount (PRS-DCK); optical axis is the XY datum of all three | I |

### Interpretation notes (no target is weakened)
* **R03 clear span.** The target is a minimum. The design will check the span against the fixed body
  length of a 100 mm stroke X stage (R08, v1.1); if that needs more than 160 mm, the larger span is used.
* **R04 scope.** "At the tool tip" is computed as the displacement of the bridge's dock and microscope mount
  faces, carried rigidly to the tool working point (rigid-body lever arm), plus granite bending between
  the bridge feet and the stage base. Compliance of the dock coupling and the tool body is allocated to
  PRS-DCK / PRS-T1S…T4N (their own stiffness requirements). Proposed to PGM-REQ for confirmation (Q2).
* **R06 scope.** "Per °C" is read as a uniform soak of the whole loop by 1 °C. The frame's share (granite,
  bridge, mounts up to the optical axis and the stage base datum) is computed here; the stage stack
  share (PRS-CXY, PRS-FST, PRS-CHK) is estimated and reported so the loop total can be checked. A
  left–right gradient case is also reported (SYS-013 allows ±0.5 °C in the zone).
* **R07 mass.** "Total mass" is read as the mass of this unit's own parts (granite, bridge, stage base,
  isolation, kinematic mount, fasteners). Payloads of sibling units (stages, fine stage, chuck,
  microscope, dock, tools) are listed separately in the design mass budget. Confirm with owner (Q3).
* **R02 load.** "Full load" = this unit's mass plus all sibling payloads mounted on the granite.

## Dependencies

| Depends on | What is needed | Needed by |
|---|---|---|
| PRS-CXY (MCORE-23) | stage family, base hole pattern and fixed-body length of the 50 mm and 100 mm stroke variants; stack height | stage base plate design (R08), clear span (R03) |
| PRS-FST (MCORE-24), PRS-CHK (MCORE-25) | stack heights → wafer plane height above granite; payload masses | clear height setting (R03), isolator load (R02) |
| PRS-OPT (MCORE-26) | focus-rail mount pattern, microscope mass and centre of gravity, objective diameter | deck-plate pattern + window (R12), frequency (R09) |
| PRS-DCK (MCORE-27) | dock mounting pattern and position relative to the optical axis; dock + tool mass | tie-plate pattern (R12), stiffness load case (R04) |
| FRM-BAS (MCORE-46) | deck grid (M6 / 25 mm), deck flatness ≤ 0.3 mm, PRS footprint x 620–1000, y 300–850 | kinematic feet placement (R07) |
| FRM-ENC (MCORE-47) | precision-zone temperature stability ±0.5 °C | thermal case (R06) |
| PGM-REQ (MCORE-61) | ICD-01 station feet definition; ICD-02 dock definition; a home for the PRS internal patterns (Q1) | R07, R12 |

## Interfaces

| Interface | ICD | This unit provides | Counterpart |
|---|---|---|---|
| Station ↔ deck | ICD-01 | 3-point kinematic feet (cone / vee / flat) on the PRS footprint, mass ≤ 25 kg, keep-out x 620–1000, y 300–850 | FRM-BAS |
| Dock ↔ bridge | ICD-02 (dock side owned by PRS-DCK) | dock mounting face on the bridge with M6 pattern, datum = optical axis | PRS-DCK |
| Microscope ↔ bridge | none yet — proposed ICD-08 (Q1) | focus-rail mounting face and objective window | PRS-OPT |
| Stage ↔ granite | none yet — proposed ICD-08 (Q1) | stage base plate on granite, pattern centred on the optical axis | PRS-CXY |
| Utilities | ICD-07 | none (passive unit); cable/vacuum routing clearance only | FRM-BAS, PRS-FST |

## Open questions

Raised as Plane Intake items on 2026-12-13: Q1 → MCORE-66, Q2 and Q3 → MCORE-67, Q4 → MCORE-68.

| # | Question | Recommendation | Blocks |
|---|---|---|---|
| Q1 | Where are the PRS-internal mechanical patterns (stage base, microscope mount, dock mount) controlled? No ICD covers them. | Add **ICD-08 · Precision station internal interfaces** under PGM-REQ; PRS-MFR drafts it from its design. | R12 freeze |
| Q2 | Confirm R04 scope: frame-only contribution with dock and tool compliance allocated to their units. | Accept; add dock/tool stiffness rows to PRS-DCK and tool units. | R04 sign-off |
| Q3 | Confirm R07 "total mass ≤ 25 kg" means this unit's own parts, not the loaded station. | Accept; the loaded station (≈ 32 kg est.) then needs its own ICD-01 mass limit. | R07 sign-off |
| Q4 | Stage family for PRS-CXY not chosen: fixed-body length of the 100 mm variant is unknown. | Design for ≤ 210 mm body length and clear span 220 mm; re-check when PRS-CXY selects. | R03/R08 confirmation |
