# SW-VIS · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-sw-vis | B1: package copied from `02-design/skeleton/` to `src/` (v0.1.0); `code-units` CI job (ruff + pytest + coverage ≥ 80 %) for every code package, closes design-review P4/Q4 | The skeleton is **copied**, not moved: `02-design/` is the approved, frozen design record and `02-design/calcs/vis_calcs.py` imports it | `src/`, `.github/workflows/code-units.yml` |
| 2026-12-14 | agent:claude-sw-vis | R07: Basler driver behind the `Camera` protocol (`open_camera` from `config/cameras.yaml`, Mono12p, frame rate, ROI rounded to camera increments, hardware trigger, `TimeStamp` tick as a parameter); tested against a fake pypylon; `config/cameras.yaml` with the proposed ICD-06 6.4 values | The ICD-06 6.4 edit itself stays a PGM-REQ PR (Q6) | `src/src/mcore_vision/pylon.py`, `src/tests/test_pylon.py`, `src/config/cameras.yaml` |
| 2026-12-14 | agent:claude-sw-vis | B2 / R-f: root cause of the 1.5× Monte Carlo factor found. It was the sampling error of a 16-location standard deviation with one seed (seed 5 → 0.295 mrad); 3000 locations give the analytic 0.197 mrad (ratio 0.998); the image chain adds 0.004 mrad | None to the plan: factor 1.0, 10 locations would do, the 25-location plan stays (expected 0.032 mrad k = 2 instead of 0.047) | `calcs/rf_rotation_mc_results.md`, `img/rf_rotation_mc.png` |
| 2026-12-14 | agent:claude-sw-vis | B3: M1 procedures: pixel scale over 25 micrometer sections with certificate model and per-line corrections; rotation over 25 grid locations with the model check; calibration file; tracking noise (30 × 25-frame means); registration on the 4 ICD-05 global fiducials with acquisition search and local F1/F2 re-acquire; flatness map 7 × 7 with plane removal and 0/120/240° runout separation (decision 33, PRS-OPT-R16); 60 min drift log with CSV + PNG; `m1` CLI. All run end to end on the simulator | Flatness map time is 1.2 min per map, not the 0.6 min of PRS-OPT review_checks R3, which left out the 30 ms Z settle per plane (no requirement on map time). Registration adds a spiral acquisition search: the 0.5° prealign error moves a global fiducial by up to 297 µm | `calcs/build_evidence_results.md`, `img/*.png`, `src/tests/` |
| 2026-12-21 | agent:claude-pgm-req (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | Gap gauge length confirmed ≥ 50 µm from the code (PRC-RCP Q10, [MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/)): `metrology.gap()` averages over the ROI rows; design R05 states the rows per magnification and the caller rule. No code change; a guard (`min_gauge_um`) in `gap()` is a possible later SW-VIS change | yes: `02-design/design.md` R05 text added after the gate | `02-design/design.md`, `04-build/src/src/mcore_vision/metrology.py` |

## Open build items
* **B4** camera bring-up on ORD-005 receipt (human runs): open by serial; confirm the feature names in `pylon.py`; Mono12p at full frame (≈ 50 fps expected) and at 512 × 512 (75 fps); `TimeStamp` tick (1 ns expected); fill the serial in `config/cameras.yaml`.
* **B5** micrometer certificate format at ORD-012 receipt: per-line values go into `MicrometerCertificate.corrections_um`.
* **B6** time `locate_cross` on the N100 cell PC (R13).
* **B7** vernier readout and scribe defects (R05): need TV-0 images (M2) and the SW-CAM vernier geometry.
* **B8** up-camera part pose (R06): FDR-UPC, M4.

The 04-build gate stays open until B4–B8 are done.
