---
gate: 01-requirements
status: passed
approved_by: agent:gemini-fdr-upc
date: 2026-12-17
evidence:
  - stations/feeder-station/units/up-camera/01-requirements/requirements.md
  - 00-program/interfaces/ICD-01-station-deck.md
  - 00-program/interfaces/ICD-06-device-protocols.md
  - 00-program/interfaces/ICD-07-utilities.md
  - 00-program/bom/cost-allocations.md
---
# Gate 01-requirements · FDR-UPC

Plane: [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) (FDR-UPC).

## Exit criteria verification
- Every requirement (`FDR-UPC-R01`…`FDR-UPC-R08`) has a unique ID, measurable target, source trace (`plan.md`, `00-program/requirements/`, `ICD-01`, `ICD-06`, `ICD-07`, `ICD-10`, `ARM-INT`, `PRS-T4N`, `SW-VIS`, `ELC-IOB`, `FDR-TAP`, `FDR-TRY`, `FRM-BAS`, `FRM-ENC`, `DR-11`, IEC/UL 61010-1 / ESD), and verification method (T/A/I/D).
- All four `plan.md` §6.7.3 seeded requirements (`R01`–`R04`) are preserved without weakening (including `±3.0 µm, ±0.05° (3σ)` pose accuracy, `≤ 5.0 µm/px`, `FOV ≥ 5 × 4 mm`, amber ring + side light, and replaceable cover glass).
- All cross-unit interfaces reference their ICDs (`ICD-01`, `ICD-06`, `ICD-07`, `ICD-10`) and neighbouring unit envelopes (`FDR-TAP`, `FDR-TRY`, `ARM-WEE`, `FRM-ENC`).
- Open design trade-offs (Q1–Q4) are explicitly listed for resolution in `02-design` and PM confirmation in `03-review`.
- `python3 tools/gate_check.py FDR-UPC` passes with 0 violations before advancing to `design`.
