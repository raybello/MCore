# SW-VIS · Build plan

Entered 04-build on 2026-12-14 after the owner approved the design review (03-review/review.md). SW-VIS is
software: there are no fab files and no orders. The camera (ORD-005) belongs to PRS-OPT and the stage micrometer
(ORD-012) to PRS-CXY.

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| B1 Move `02-design/skeleton/` to `src/` (package, tests, pyproject) and keep the 45 tests green | Python 3.12, uv, pytest, ruff | agent | 1 | — |
| B2 Find the root cause of the 1.5× Monte Carlo factor in the rotation calc (review F5 / R-f); update `02-design/calcs` numbers through a design note if it changes the 25-location plan | calcs + skeleton | agent | 4 | B1 |
| B3 M1 scripts: pixel scale + rotation calibration, tracking noise, 50 nm step plot, repeatability histograms, 60 min drift log, vibration (design.md "M1 evidence plan") | Python CLI on the `Stage` protocol | agent | 8 | B1, SW-ORC stage driver |
| B4 Pylon driver bring-up on the a2A2448-75umBAS: feature names, Mono12p fps, ROI fps, TimeStamp units (design UNVERIFIED list) | pypylon on the cell PC | human runs, agent writes the checklist | 2 | ORD-005 received |
| B5 Check the stage-micrometer certificate format: per-line values or cumulative ±1 µm (review F2 / Q3) | inspection | human | 0.5 | ORD-012 received |
| B6 Time `locate_cross` on the N100 cell PC (R13) | benchmark script | human runs | 0.5 | cell PC |
| B7 Vernier readout and scribe defect detection (R05), tuned on TV-0 images | Python | agent | 8 | M2 TV-0 images, SW-CAM vernier geometry |
| B8 Up-camera part pose (R06) | Python + OpenCV | agent | 12 | FDR-UPC (M4) |

## Open items carried from the design review
* **F5 / R-f:** 1.5× unexplained factor between the stage-mapping Monte Carlo and the analytic model (calcs §3). Resolve in B2 before the M1 rotation calibration.
* **F2 / Q3:** micrometer certificate format, checked at ORD-012 receipt (B5). The design keeps ±1 µm (k = 2) per line.
* **F1 / Q1:** plan.md 1.2 wording ("≤ 0.1 µm noise") to be aligned with R02 in a PGM-REQ (MCORE-61) PR.

## Status (2026-12-14)
* **B1** done (PR #40): package in `src/` (copied; the skeleton stays as the design record), `code-units` CI job.
* **B2 / R-f** done: the 1.5× factor was sampling error of a 16-location estimate; the model holds (ratio 0.998 over
  3000 locations). No change to the 25-location plan (`calcs/rf_rotation_mc_results.md`).
* **B3** done on the simulator: every M1 procedure runs end to end (`calcs/build_evidence_results.md`, `img/`);
  the step plot and vibration tools were already in the design package (`timeseries.py`). Bench runs at M1.
* **B4–B8** open (hardware, certificate, cell PC, TV-0 images, FDR-UPC).
