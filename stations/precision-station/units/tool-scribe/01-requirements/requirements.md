# PRS-T1S · Scribe tool (force-controlled diamond tip) — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 6.1.7 PRS-T1S · Scribe tool — MCORE-28
Diamond conical stylus (90°, tip radius 2–5 µm) on a parallel-blade flexure. Deflection is read by a
3D Hall sensor (TMAG5273 class) facing a magnet on the moving block → force = k·δ. The fine stage Z
closes the force loop (firmware FW-MOT). The tool only needs to cut **resist** (1.2–1.5 µm S1813-class)
cleanly down to the metal; the etch does the rest.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T1S-R01 | Force range / resolution | 1–100 mN / ≤ 0.5 mN | T |
| PRS-T1S-R02 | Force regulation while scribing at 0.5–5 mm/s | ±10 % of set-point | T |
| PRS-T1S-R03 | Flexure | stiffness 50–200 N/m vertical; lateral stiffness ≥ 50 × vertical; blades COTS 0.1 mm 301 SS shim clamped in milled blocks | A, T |
| PRS-T1S-R04 | Geometry | last 5 mm of stylus vertical; tip within 0.3 mm of optical axis; body clear of the objective | I |
| PRS-T1S-R05 | Line quality | resist fully cleared to metal over 100 % of a 1 m test path; edge roughness ≤ 1 µm RMS | T |
| PRS-T1S-R06 | Line width | 3–8 µm at nominal force (characterised vs. force in PRC-RCP) | T |
| PRS-T1S-R07 | Tip life | ≥ 50 m of scribing before width grows > 20 %; tip swap ≤ 5 min with re-calibration | T |
| PRS-T1S-R08 | Overload | mechanical stop protects the tip at 300 mN | T |
| PRS-T1S-R09 | Mass | ≤ 120 g | I |

## Dependencies

## Open questions
