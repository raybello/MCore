# SW-VIS · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-sw-vis | B1: package copied from `02-design/skeleton/` to `src/` (v0.1.0); `code-units` CI job (ruff + pytest + coverage ≥ 80 %) for every code package, closes design-review P4/Q4 | The skeleton is **copied**, not moved: `02-design/` is the approved, frozen design record and `02-design/calcs/vis_calcs.py` imports it | `src/`, `.github/workflows/code-units.yml` |
| 2026-12-14 | agent:claude-sw-vis | R07: Basler driver behind the `Camera` protocol (`open_camera` from `config/cameras.yaml`, Mono12p, frame rate, ROI rounded to camera increments, hardware trigger, `TimeStamp` tick as a parameter); tested against a fake pypylon; `config/cameras.yaml` with the proposed ICD-06 6.4 values | The ICD-06 6.4 edit itself stays a PGM-REQ PR (Q6) | `src/src/mcore_vision/pylon.py`, `src/tests/test_pylon.py`, `src/config/cameras.yaml` |

## Open build items
* **B4** camera bring-up on ORD-005 receipt (human runs): open by serial; confirm the feature names in `pylon.py`; Mono12p at full frame (≈ 50 fps expected) and at 512 × 512 (75 fps); `TimeStamp` tick (1 ns expected); fill the serial in `config/cameras.yaml`.
* **B2/B3** R-f root cause and the M1 procedures: next build PR.
* **B5** micrometer certificate format at ORD-012 receipt: per-line values go into `MicrometerCertificate.corrections_um`.
* **B6** time `locate_cross` on the N100 cell PC (R13).
* **B7** vernier readout and scribe defects (R05): need TV-0 images (M2) and the SW-CAM vernier geometry.
* **B8** up-camera part pose (R06): FDR-UPC, M4.

The 04-build gate stays open until B4–B8 are done.
