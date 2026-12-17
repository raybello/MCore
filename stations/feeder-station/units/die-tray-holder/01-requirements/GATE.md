---
gate: 01-requirements
status: passed
approved_by: agent:gemini-fdr-try
date: 2026-12-17
evidence:
  - stations/feeder-station/units/die-tray-holder/01-requirements/requirements.md
---
# Gate 01-requirements · FDR-TRY

Plane: [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) (FDR-TRY).

Exit criteria checked:
- Every requirement (`FDR-TRY-R01`…`FDR-TRY-R07`) has a unique ID, measurable target, source trace (`plan.md`, `00-program/requirements/`, `ICD-01`, `ICD-10`, `ARM-INT`, `PRS-T4N`, `FDR-TAP`, `FDR-UPC`, `SW-VIS`, `FRM-BAS`, `FRM-ENC`, IEC/UL 61010-1 / ESD), and verification method (T/A/I/D).
- All interfaces reference controlled ICDs (`ICD-01`, `ICD-10`) and neighbouring unit designs (`FDR-TAP`, `CTS-SPN` Layout E, `ARM-WEE`, `PRS-T4N`).
- Four open questions are recorded and carried into `02-design` for resolution in `03-review`.
