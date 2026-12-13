# PRS-OPT · Microscope, camera and illumination — Requirements

Controlled copy for this unit (seeded from plan.md 6.1.5 on scaffold, refined 2026-12-13 in MCORE-26).
R01–R08 are the plan.md targets, unchanged. R09–R15 are added; they derive from plan.md section 5
(DR-01, DR-10, DR-11), SYS-013/SYS-014, ICD-02 and ICD-06. Verification: **T** test, **A** analysis,
**I** inspection, **D** demonstration.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-OPT-R01 | Objective | infinity-corrected Plan Apo 10×, NA ≥ 0.28, WD ≥ 33 mm (Mitutoyo-compatible M26 thread) | I |
| PRS-OPT-R02 | Tube lens / camera | 200 mm tube lens; global-shutter USB3 mono camera, ≥ 5 MP, 3.45 µm pixels (→ 0.345 µm/px, FOV ≈ 0.85 × 0.7 mm), ≥ 30 fps | I |
| PRS-OPT-R03 | Resolution | resolves 1.4 µm line pairs (USAF 1951 group 8 element 6 class) | T |
| PRS-OPT-R04 | Illumination | coaxial in-line illuminator, 590 nm amber LED, constant-current, PWM-free (DR-11) | I |
| PRS-OPT-R05 | Focus | manual coarse rail ≥ 25 mm on the bridge + fine Z autofocus via fine stage; autofocus repeat ≤ 1 µm | T |
| PRS-OPT-R06 | Calibration | pixel scale and camera-to-stage rotation calibrated to ≤ 0.05 % and ≤ 0.05 mrad | T |
| PRS-OPT-R07 | Tracking noise | static fiducial position noise ≤ 20 nm RMS (sub-pixel) | T |
| PRS-OPT-R08 | Clearance | objective front ≥ 25 mm above wafer leaves room for tool bodies and the arm paddle (2 mm + wafer + 5 mm) | I |
| PRS-OPT-R09 | Camera interface (ICD-06) | USB3 Vision / GenICam camera with a Linux SDK usable from Python 3.12; Mono8 and Mono12; ROI; exposure settable 0.1–100 ms; hardware trigger input; one USB3 port of the cell PC | I |
| PRS-OPT-R10 | Spectrum (DR-11) | illumination emits < 1 % of its optical power below 500 nm | A, T |
| PRS-OPT-R11 | Bridge interface | the unit mounts to the bridge front face with 4 × M6 and 2 × Ø4 dowels on one milled back plate; re-mount repeat ≤ 50 µm (coarse; the camera calibration absorbs the rest) | I |
| PRS-OPT-R12 | Mass on the bridge | total ≤ 1.5 kg incl. back plate (input to PRS-MFR-R04 stiffness/modal analysis) — rev. B | I |
| PRS-OPT-R13 | Heat in the precision zone | ≤ 2.0 W dissipated in the optics body and illuminator (camera heat reported separately to SYS-013); LED driven continuously (no on/off cycling) to keep the thermal state constant (SYS-013) | A |
| PRS-OPT-R14 | Optical-axis squareness | optical axis perpendicular to the stage XY plane within ≤ 2 mrad (focus change across the FOV ≤ 2.2 µm, < ½ depth of field) | T |
| PRS-OPT-R15 | Tool keep-out (ICD-02) | below 83 mm above the focal plane the unit occupies only the objective barrel (Ø ≤ 34 mm, coaxial); the 22 mm nozzle offset and the side-entry in-view tools are not obstructed | I |

Notes on the plan.md targets (kept, with interpretation recorded):
* **R03** — "1.4 µm line pairs" and "USAF group 8 element 6" are not the same feature size: G8E6 is
  456.1 lp/mm = 2.19 µm period (1.10 µm lines), while a 1.4 µm period is G9E4 (724 lp/mm). This unit
  verifies **both**: G8E6 must be resolved with ≥ 30 % contrast, and G9E4 (1.38 µm period) must be
  resolved (≥ 10 % contrast). The second needs the illumination to fill ≥ 80 % of the objective pupil
  (calc `02-design/calcs/optics_results.md` §2, §6). Raised as open question Q1.
* **R02** — "≥ 30 fps" is met at full frame; a faster sensor is preferred for tracking/vibration
  measurement (SYS-014 asks for 30 fps, 60 s).

## Interfaces

| Interface | Counterpart | Reference | What this unit needs / provides |
|---|---|---|---|
| Optics body ↔ bridge front face | PRS-MFR | intra-station; proposed new ICD-08 "PRS bridge ↔ microscope/dock" (see Q4) | 4 × M6 tapped (50 × 80 mm pattern) + 2 × Ø4 H7 dowel holes in a flat face ≥ 90 × 120 mm; optical axis 40 mm in front of that face (design value) |
| Tool envelope and working point | PRS-DCK, PRS-T1S…T4N | ICD-02 | objective barrel Ø ≤ 34 mm below 83 mm; in-view tools' working point within 0.3 mm of the optical axis; nozzle at 22 mm |
| Camera configuration | SW-VIS, SW-ORC | ICD-06 "camera configuration" | camera model, pixel format, ROI, exposure, trigger, serial number → calibration file |
| LED current | ELC-IOB (or local driver) | ICD-06 (JSON-lines `set` for LED current) | 24 V in (DR-10), constant current 0–1.0 A, analog (not PWM) set-point |
| Wafer hand-off clearance | ARM-WEE | ICD-03 | free height under the objective ≥ 25 mm (paddle 2 mm + wafer + 5 mm margin) |
| Power | ELC-PWR | ICD-07 / ELC-PWR | 24 V ≤ 0.5 A for the LED driver; camera powered by USB3 |

## Dependencies

| Depends on | For | Needed by |
|---|---|---|
| PRS-MFR (MCORE-22) | bridge front-face pattern and height, stiffness with this unit's mass (R11, R12) | 02-design (interface), 04-build (mounting) |
| PRS-FST (MCORE-24) | Z travel ≥ 6 mm for autofocus and 50 nm steps (R05, R07) | 05-verification |
| PRS-CXY (MCORE-23) | stage moves for rotation calibration (R06) | 05-verification |
| PRS-CHK (MCORE-25) | chuck fiducials used for calibration and tracking (R06, R07) | 05-verification |
| SW-VIS (MCORE-55) | calibration, tracking and autofocus algorithms (R05–R07) | 05-verification |
| ELC-IOB (MCORE-50) / ELC-PWR (MCORE-48) | 24 V supply and LED set-point (R04) | 04-build |
| PRS-DCK (MCORE-27), PRS-T4N (MCORE-31) | tool envelopes respect R15 | 02-design of those units |

## Open questions (each has a recommended default so design can proceed)

| # | Question | Default used in design | Status |
|---|---|---|---|
| Q1 | R03: is the target 2.19 µm period (G8E6) or 1.4 µm period (G9E4)? | verify both (above); design for G9E4 by filling the pupil | to owner via PR; Plane intake to be filed |
| Q2 | Who drives the LED: ELC-IOB channel or a local COTS constant-current module? | local Mean Well LDD-H class module on 24 V, analog DIM from ELC-IOB | Plane intake to be filed (cross-unit, ELC-IOB) |
| Q3 | Height of the wafer surface above the granite (sum of PRS-CXY + PRS-FST + PRS-CHK stack) is not yet designed | stack expressed relative to the focal plane; bridge face position given as a formula | Plane intake to be filed (PRS-MFR / PRS-CXY) |
| Q4 | No ICD covers bridge ↔ microscope/dock; add ICD-08 under PGM-REQ? | interface recorded in this table and in `02-design/design.md` | proposed in PR "Proposed plan.md changes" |
| Q5 | Pixel-scale calibration to 0.05 % needs a reference grid with ≤ 0.2 µm cumulative pitch error over 1 mm; source not yet identified | specify the grid in design; UNVERIFIED until a certificate is found | open, tracked in design UNVERIFIED list |

## Change log

| Rev | Date | Change | Why |
|---|---|---|---|
| A | 2026-12-13 | R09–R15 added; interfaces, dependencies, open questions | 01-requirements gate |
| B | 2026-12-13 | R12 1.0 → 1.5 kg; R13 scoped to body + illuminator; axis offset 37 → 40 mm | 02-design mass budget (`02-design/calcs/mass_heat.md`) gives 1.25 kg with a metal-only upper train (needed by calcs §5 tilt sensitivity). R12/R13 are unit-derived, not plan.md targets; no plan.md target changed. Owner to confirm at design review. |
