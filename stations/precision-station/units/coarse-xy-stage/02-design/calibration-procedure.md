# PRS-CXY · Glass-scale calibration of the linear magnet encoders

Design-stage procedure (PRS-CXY-R05, R04, R08, R11). It is executed by the owner at build/verification;
FW-MOT (FW-MOT-R03) provides the LUT storage and SW-VIS the line finder. Numbers trace to
`calcs/encoder_field_results.md` (EF) and `calcs/cxy_budgets_results.md` (BU).

## What is calibrated and why
The encoder reads a 6 mm-period field. Its raw error vs. true position is 54 µm p-p for an ideal strip
(EF §2, gap 1.0 mm) plus ≈ 90–110 µm p-p from magnet placement and strength scatter (EF §4), plus the chip's
own ±8.3 µm INL (EF §6) and the repeatable pitch/yaw Abbe error at the wafer plane (up to ±7.9 µm, BU §3).
All of these are static and repeatable, so one look-up table (LUT) per axis, measured **at the wafer plane
through the microscope**, removes them together. The table step is 0.1 mm, which leaves 0.24 µm p-p
interpolation residual (EF §5) and matches the 0.1 mm graduations of the glass scale.

## Equipment
| Item | Spec | Source |
|---|---|---|
| Glass stage micrometer | 50 mm long, 0.1 mm divisions, chrome on soda-lime/quartz, calibration certificate ≤ ±1 µm (k = 2) over 50 mm | COTS, owner to buy (Q5); certificate value UNVERIFIED until bought |
| Microscope + camera | PRS-OPT, calibrated pixel scale and rotation (PRS-OPT-R06) | PRS-OPT |
| Line finder | SW-VIS: sub-pixel centre of the graduation line nearest the image centre (≤ 20 nm rms, PRS-OPT-R07) | SW-VIS |
| Thermometer | 0.1 °C resolution at the granite, logged | ELC-IOB / any logger |
| Feeler gauges | 0.85 / 0.90 / 0.95 / 1.00 / 1.05 mm | COTS |

## Step 0 — preconditions (every time)
1. Cell closed, FFU on, ≥ 60 min warm-up (SYS-013); granite temperature logged; record T₀.
2. Sensor gap checked with feeler gauges: 0.95 mm slides with light drag, 1.00 mm does not enter
   (R07 tuned nominal 0.95 mm, owner decision 2026-12-13; band 0.85–1.05 mm). **Any sensor or strip re-mount invalidates the LUT** (0.1 mm gap change shifts the
   error curve by 29 µm p-p, EF §2) → full recalibration.
3. Read the MT6835 status register at both travel ends and mid-travel: WEAKFIELD bit must be 0 (R11).
4. Set MT6835 HYST to its minimum and BW to the value used in service (datasheet §§ HYST, BW registers).
5. Home both axes (R08): hard stop at low current → back off 0.5 mm → encoder period index fixed.

## Step 1 — static noise check (R11, R04 input)
Hold position, servo on, read 1 000 encoder samples at 1 kHz at 3 positions. Pass: rms ≤ 50 nm
(datasheet-based expectation 25 nm, EF §6; the factor 2 covers the weaker 41 mT field). Store the result.

## Step 2 — place and align the scale (per axis)
1. Lay the glass scale on the chuck (vacuum off; hold with two dots of removable wax or the chuck vacuum if
   the scale is ≥ 1 mm thick and covers the seal), graduations up, long axis along the axis under test.
2. Focus with the fine stage Z on the graduations (this is the wafer plane ± the scale-vs-wafer thickness
   difference; record both thicknesses: the Abbe term changes by pitch × Δz, < 0.05 µm for Δz < 1 mm).
3. Drive the axis to the first and the last graduation; read both line positions in the image across the
   travel direction. Rotate the scale until the cross-travel difference is ≤ 25 µm over 50 mm (0.5 mrad).
   Residual cosine error ≤ 0.01 µm (BU §3.2). Record the residual angle.
4. Put the other axis at its centre position (calibration is along the line through the optical axis; the
   2D check in step 5 measures how much the other axis position matters).

## Step 3 — LUT measurement (per axis)
For k = 0 … 500 (graduation k at nominal 0.1·k mm):
1. Command the axis so graduation k is nearest the image centre (open-loop on the existing table is fine;
   the camera measures the residual).
2. Wait for settle (R06, ≤ 300 ms) + 200 ms; take 10 frames; SW-VIS returns the line centre offset `d_k`
   from the optical axis (pixel scale from PRS-OPT-R06; |d_k| < 50 µm so a 0.05 % scale error is < 25 nm).
3. Record the encoder reading `e_k` (unwrapped, 10-sample mean), temperature, direction of approach.
4. True position of the optical axis on the scale: `x_k = 0.1·k mm − d_k` (+ certificate correction for
   graduation k, if the certificate lists per-line errors).
Run the sweep forward (k ascending), then backward (descending), three times each (6 passes, ≈ 3 000
points, ≈ 30 min per axis).

## Step 4 — build and load the table
1. For each k: `x_k(e)` = mean over the 6 passes; hysteresis_k = mean(forward) − mean(backward).
2. Pass criteria for the data set: per-point scatter (3σ over the 6 passes) ≤ 1.5 µm; |hysteresis_k| ≤ 1 µm.
   Larger values point to mechanical play (sensor bracket, strip holder) → fix and repeat from step 0.
3. LUT = (e_k, x_k) pairs, 501 entries per axis, linear interpolation, stored with T₀, date, scale serial,
   gap reading and firmware version through the FW-MOT calibration M-code (FW-MOT-R03, ICD-06).
4. Temperature compensation (optional v1.0): x(T) = x(T₀)·(1 − 23.6e-6·(T − T₀)) for the 6061 strip
   (BU §3.2); in a ±0.5 °C cell this term is ≤ 0.6 µm and may be left off.

## Step 5 — verification (feeds 05-verification)
1. **R05 accuracy:** with the new LUT, drive to 101 positions at 0.5 mm spacing offset by 0.05 mm from the
   calibration points (so the test is between LUT knots), measure with the camera on the scale. Pass:
   all |error| ≤ 3 µm.
2. **Cross-axis (2D) check:** repeat 11 points of the X calibration line with Y at −25, 0, +25 mm (and vice
   versa). If the line shifts by more than 1 µm between Y positions, add a 2D correction (3 × 3 grid,
   bilinear) — this is the "cross-axis coupling" entry in BU §3.2.
3. **R04 repeatability:** 100 bidirectional moves to 5 random positions, camera on a fixed graduation;
   pass 3σ ≤ 5 µm.
4. **R08 home:** 20 homing cycles, camera on a fixed graduation; pass range ≤ 2 µm.

## Re-calibration triggers
Sensor or strip re-mount; stage replaced; gap check fails; R05 spot check (5 points, monthly) shows > 2 µm.
