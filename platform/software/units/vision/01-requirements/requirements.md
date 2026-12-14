# SW-VIS · Vision and metrology — Requirements

Controlled copy for this unit (seeded from plan.md 7.4.2 on scaffold, refined 2026-12-13 in MCORE-55).
R01–R06 keep the plan.md targets word for word; the text after "Refined:" adds the numbers this unit is
held to, taken from the requirement that each one serves (cited). R07–R14 are added; they derive from
plan.md 1.2, 3.3, 7.4 and 10.2 (M1 evidence), SYS-006/013/014/019, PRS-OPT-R06/R07/R09, PRS-FST-R02/R03,
PRS-CXY-R05, PRS-DCK-R02, PRS-T4N-R06, FDR-UPC-R03, ICD-02, ICD-05, ICD-06 and system-requirements gap G-04.
No plan.md target is weakened. Verification: **T** test, **A** analysis, **I** inspection, **D** demonstration.

Camera (owner decision 2026-12-13, ORD-005): Basler ace 2 a2A2448-75umBAS, Sony IMX250 mono global shutter,
2448 × 2048, 3.45 µm pixels, USB3 Vision. Optics per PRS-OPT: 10× / f_TL 200 mm → 0.345 µm/px nominal,
FOV 0.845 × 0.707 mm (PRS-OPT `02-design/calcs/optics_results.md` §1).

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-VIS-R01 | Calibration | pixel scale, camera-stage rotation, tool working-point offsets, up-camera to arm/nozzle. Refined: pixel scale ≤ 0.05 % and camera-to-stage rotation ≤ 0.05 mrad (k = 2) (PRS-OPT-R06), from the 0.1 mm glass stage micrometer (owner decision 20) and stage moves; full 2 × 2 stage-to-camera matrix for the coarse and the fine stage separately; in-view tool working point located in the image to ≤ 1 µm (plan.md 6.1, ICD-02 §2.6, PRS-DCK-R02); nozzle offset stored and applied to ≤ 2 µm (PRS-T4N-R06); up-camera to nozzle ±3 µm, ±0.05° (FDR-UPC-R03) | T |
| SW-VIS-R02 | Tracking | sub-pixel fiducial location ≤ 20 nm noise on static target. Refined: ≤ 20 nm RMS per axis for the reported position of a static ICD-05 cross, reported position = mean of ≤ 25 frames (≤ 0.33 s at 75 fps), as assumed by PRS-OPT-R07 calcs §7; single-frame algorithm noise floor ≤ 5 nm RMS on synthetic images at the PRS-OPT photon budget; bias vs true sub-pixel position ≤ 10 nm p-p | T |
| SW-VIS-R03 | Registration | wafer fiducials found and transformed (x, y, θ, scale) to ≤ 1 µm. Refined: each fiducial (ICD-05 §5.2 F1/F2 crosses 100 µm, §5.5 global crosses 200 µm, PRS-CHK-R05 chuck fiducials) located to ≤ 1 µm (3σ) in stage coordinates; least-squares similarity fit over ≥ 2 (local) or 4 (global) fiducials, residual RMS reported; a registration error budget that closes SYS-006 (G-04) | T |
| SW-VIS-R04 | Autofocus | Z sweep + sharpness metric, ≤ 1 µm repeat, ≤ 5 s. Refined: 3σ over 30 runs from random starting offsets within ±30 µm; time from command to in-focus report on the cell PC | T |
| SW-VIS-R05 | Metrology | line width, gap, overlay vernier readout; defect detection on scribed lines. Refined: line width / gap of 10–200 µm lines, repeat ≤ 0.15 µm (1σ) and bias ≤ 0.5 µm (checked against the same line measured with the 20× inspection objective, MCORE-79, and no certified line-width standard, Q7 closed), so that SYS-005 (±2 µm 3σ) is measurable with a gauge share 6σ / 4 µm ≤ 25 %; vernier per ICD-05 §5.5; defects = opens/bridges/width excursions ≥ 2 µm along a scribed line | T |
| SW-VIS-R06 | Part pose | up-camera body/pad detection for 0402, SOT-23, SOIC-8, WLCSP. Refined: pose (x, y, θ) relative to the nozzle axis ±3 µm, ±0.05° (3σ) (FDR-UPC-R03) | T |
| SW-VIS-R07 | Camera interface (ICD-06 §6.4) | cameras opened by serial number via Basler pylon / GenICam (`pypylon`); configuration from `config/cameras.yaml`; Mono12 (Mono8 allowed for display), ROI, exposure, gain 0, free-run and hardware trigger; every frame carries frame id, device timestamp and host timestamp; a simulator with the same API renders synthetic frames for CI and for every other software unit | T |
| SW-VIS-R08 | Drift log (M1 evidence, SYS-013) | static fiducial logged ≥ 1 sample/s for ≥ 60 min (plus optional temperature channel), CSV + summary plot; reports peak-to-peak drift in every 10 min window; measurement contribution ≤ 0.1 µm per 10 min (10 % of the SYS-013 1 µm limit), excluding the calibration drift itself | T |
| SW-VIS-R09 | Vibration measurement (SYS-014) | tracks a static fiducial at ≥ 30 fps for 60 s and reports RMS displacement per axis; single-frame measurement noise ≤ 30 nm RMS so that the SYS-014 0.1 µm RMS limit is measured with ≤ 5 % noise inflation (√(0.1² + 0.03²) = 0.104) | T |
| SW-VIS-R10 | Step measurement (M1 evidence, PRS-FST-R02/R03) | step plot tool: commands a staircase of N steps through a supplied stage driver, measures each plateau; 50 nm steps resolved = plateau-to-plateau difference ≥ 5 × the plateau measurement σ (σ ≤ 10 nm); repeatability histograms (3σ) for PRS-FST-R03 and PRS-CXY-R04 | T |
| SW-VIS-R11 | Line finder for stage calibration (PRS-CXY calibration-procedure step 3) | sub-pixel centre of the 0.1 mm graduation line nearest the image centre, ≤ 20 nm RMS from 10 frames, returned with its graduation index offset | T |
| SW-VIS-R12 | Data record (SYS-019) | every measurement returns a record: values, uncertainty, calibration id, camera serial, exposure, timestamps, and the source image path (16-bit PNG); SW-ORC stores it in the run record | I |
| SW-VIS-R13 | Platform and timing | Python 3.12 library on the cell PC (N100-class, Ubuntu 24.04, plan.md 3.3); NumPy-only core (OpenCV allowed for detection); fiducial locate in a 512 × 512 ROI ≤ 50 ms per frame on the cell PC, so a 25-frame position is ≤ 1.5 s including capture | T |
| SW-VIS-R14 | Tests | unit tests on synthetic images for R01–R05, R08–R11 run without hardware (`pytest`, `ruff` clean); ≥ 80 % line coverage of the core package (same bar as SW-ORC-R07) | T |

Notes on the plan.md targets (kept, with interpretation recorded):
* **R02** — the plan.md target "≤ 20 nm noise on a static target" and PRS-OPT-R07 (≤ 20 nm RMS) are the same number.
  plan.md 1.2 lists "≤ 0.1 µm noise" for the metrology layer, and the M1 dispatch for this unit also quotes 0.1 µm.
  This file keeps the stricter 20 nm (never weaken) and reads 0.1 µm as the system-level vibration limit
  (SYS-014, R09). The averaging window (≤ 25 frames) is the interpretation used by the PRS-OPT design.
  **Confirmed at design review 2026-12-14 (Q1):** the tracking target is 20 nm RMS on means of ≤ 25 frames; 0.1 µm is
  the SYS-014 vibration limit, not a tracking target. Consistent wording: "tracking noise ≤ 20 nm (R02, PRS-OPT-R07);
  vibration ≤ 0.1 µm RMS (SYS-014)". plan.md 1.2 ("≤ 0.1 µm noise" in the Metrology row) should read
  "≤ 20 nm tracking noise (≤ 0.1 µm RMS vibration, SYS-014)"; that edit follows in a PGM-REQ (MCORE-61) PR.
* **R03** — "≤ 1 µm" is read as the 3σ fiducial location and fit residual, consistent with ICD-05 §6 ("locates F1/F2 ≤ 1 µm").
* **R04** — the ≤ 1 µm repeat includes the PRS-FST Z repeat (≤ 0.5 µm, PRS-FST-R03); SW-VIS's own share is the
  peak-fit noise (≈ 19 nm, PRS-OPT calcs §3).
* **R01 pixel scale** — PRS-OPT specified a ≤ 0.2 µm/mm reference grid (its Q5, unsourced). The owner bought a 0.1 mm
  stage micrometer with a ≤ ±1 µm certificate (decision 20). This unit meets 0.05 % with that micrometer by fitting many
  lines over many scale sections (design calcs §2). Design review 2026-12-14 (Q3): keep the ±1 µm (k = 2) per-line
  assumption and check the certificate format at ORD-012 receipt.
* **Registration fiducials** — registration uses the 4 global wafer fiducials of ICD-05 §5.5 (confirmed at design
  review 2026-12-14, Q5). There are no indexed chuck positions; the Plane item text is corrected.

## Interfaces

| Interface | Counterpart | Reference | What this unit needs / provides |
|---|---|---|---|
| Camera link and configuration | PRS-OPT (camera), FDR-UPC (up-camera) | ICD-06 §6.1, §6.4 | needs: USB3, udev role `/dev/mcore/cam-scope`, pylon SDK; provides: `config/cameras.yaml` fields for the Basler (serial, pixel format, exposure, ROI, trigger) and `calib/cam-scope.yaml` |
| Stage commands during calibration, tracking and autofocus | SW-ORC drivers → FW-MOT on MCB-A/B | ICD-06 §6.2 (G-code `G1`, `M50`, `M53`) | needs: move, wait-for-idle, read position; uses only an abstract `Stage` protocol so SW-ORC owns the driver |
| LED intensity | ELC-IOB | ICD-06 §6.3 | needs: constant LED set-point (PRS-OPT-R13); SW-VIS adjusts exposure, not LED current |
| Fiducial geometry | SW-CAM, PRC-TVY, PRS-CHK | ICD-05 §5.2, §5.5; PRS-CHK-R05 | cross sizes and positions in the wafer frame Fw |
| Tool working point / nozzle offset | PRS-DCK, PRS-T1S…T4N | ICD-02 §2.6 | WP measured in the image after each docking; nozzle offset from test touch stored in the calibration file |
| Run record | SW-ORC | ICD-06 §6.7, SYS-019 | measurement records + PNG paths (R12) |
| Frames to the UI | SW-UI | ICD-06 §6.7 `/cameras/{role}/frame` | latest frame provider |
| Wafer frame | ARM-WEE, WIO-PAL | ICD-03 §3.1 | Fw definition; flat within ±0.5° before registration (ICD-03 §5) |

## Dependencies

| Depends on | For | Needed by |
|---|---|---|
| PRS-OPT (MCORE-26) | camera, optics, illumination, photon budget (R02, R07) | 04-build (camera on the cell PC), 05-verification |
| PRS-FST (MCORE-24) | fine Z for autofocus, XY for fine-stage mapping and steps (R01, R04, R10) | 05-verification |
| PRS-CXY (MCORE-23) | coarse moves for calibration and registration (R01, R03, R11) | 05-verification |
| PRS-CHK (MCORE-25) | chuck fiducials (R01, R03) | 05-verification |
| FW-MOT (MCORE-52) / ELC-MCB (MCORE-49) | G-code motion and position read-back (ICD-06 §6.2) | 05-verification |
| SW-ORC (MCORE-54) | stage drivers, run record, re-acquire rule (G-04) | 04-build integration |
| Stage micrometer LL-13 / ORD-012 (owner) | pixel-scale reference (R01) | 05-verification |
| Camera LL-05 / ORD-005 (owner) | real frames (R07) | 04-build |

## Open questions (each has a default so design can proceed)

| # | Question | Default used in design | Status |
|---|---|---|---|
| Q1 | R02: is the 20 nm a single-frame or an averaged figure, and is the M1 tracking target 20 nm (plan.md 7.4.2, PRS-OPT-R07) or 0.1 µm (plan.md 1.2)? | 20 nm RMS on the mean of ≤ 25 frames; 0.1 µm is the SYS-014 vibration limit | **Closed 2026-12-14 (review): confirmed**; plan.md 1.2 wording fix in a PGM-REQ PR |
| Q2 | Who enforces "re-acquire a local fiducial after the last coarse move" (system-requirements G-04)? | SW-VIS provides `reacquire()` and the budget; SW-ORC enforces it in recipes | Plane intake (SW-ORC) |
| Q3 | Does the stage-micrometer certificate state per-line errors or only a cumulative ±1 µm? | design assumes ±1 µm (k = 2) per line, independent; per-line values are used as corrections when listed | **Closed 2026-12-14 (review): keep the assumption**; check the certificate at ORD-012 receipt (04-build) |
| Q4 | CI runs only `gate_check.py`; code units need a `pytest` + `ruff` job | tests run locally and in this PR's description; CI job proposed | Plane intake (PGM-REQ) |
| Q5 | Plane item mentions "4 indexed chuck positions"; no ICD defines chuck indexing | registration on the 4 ICD-05 global fiducials | **Closed 2026-12-14 (review): confirmed**; "4 indexed chuck positions" wording dropped |
| Q7 | R05 absolute width bias: buy a certified line-width standard (chrome on glass, 5–50 µm lines)? | no; cross-check 10× vs 20× (blur-independent edges agree only if unbiased) | **Closed 2026-12-14 (review): no standard; 10× vs 20× cross-check** |
| Q6 | ICD-06 §6.4 still has `sdk: TBD-PRS-OPT`, `trigger: TBD-SW-VIS` | proposed values in `02-design/design.md` §ICD-06; ICD edit goes in a separate PGM-REQ PR | Plane intake (PGM-REQ) |

## Change log

| Rev | Date | Change | Why |
|---|---|---|---|
| A | 2026-12-13 | R01–R06 refined with numeric targets from the requirements they serve; R07–R14 added; interfaces, dependencies, open questions | 01-requirements gate (MCORE-55) |
| B | 2026-12-13 | R05 repeat 0.2 → 0.15 µm (tighter); bias reference reworded (Q7 added) | 0.2 µm gave a 30 % gauge share, not the 25 % the row states (02-design calcs §6). Unit-derived number, no plan.md target changed. |
| C | 2026-12-14 | Q1, Q3, Q5, Q7 closed with the owner's design-review answers; R05 bias reference fixed to the 10×/20× cross-check | 03-review gate (owner approval 2026-12-14). No target changed. |
