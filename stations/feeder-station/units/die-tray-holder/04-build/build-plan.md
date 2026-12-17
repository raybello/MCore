# FDR-TRY · Build plan (rev 1, M4)

Plane: [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) (FDR-TRY).

## 1. Fabrication & Procurement Summary
1. **Carvera Air (`mill-carvera`, 6061-T6, P13 M4 queue — 6.68 h total, 0 FR4):**
   - `TRY-PLT` (`02-design/cad/TRY-PLT.step`, `6.68 h`, Q1/Q2/Q3): 6061-T6 `175 × 130 × 12 mm`, 2 setups re-registered on `L1`/`L2` (`DR-08`). Setup 1 (top): finish-mill all 3 tray pockets (`2 × 51.6 mm` waffle + `1 × 54.8 mm` Gel-Pak) with `R1.6 mm` dogbone corner reliefs, drill/ream `2 × Ø1.50 mm` fiducial bores in the same setup as datum walls (`±0.005 mm` repeat), mill `4 × M6` flush counterbores (`Ø11.0 × 6.2 mm`), drill/tap `3 × M3` clip anchor holes. Setup 2 (bottom): face-skim `3 × Ø18 mm` Type P Z contact pads (`1.0 mm` proud, coplanar `≤ 0.05 mm`); drill undersize + hand-ream `L1` Ø8 H7 hole and `L2` Ø8 H7 slot (`26.57°`).
2. **AD5M Print (`print-ad5m`, ESD-PETG-CF):**
   - `TRY-CLP` (`02-design/cad/TRY-CLP.step`, qty 3): ESD-dissipative PETG-CF low-profile compliant corner-seating spring clips (`0.4 mm` nozzle, `0.2 mm` layers, 100% infill on leaf spring, `DR-07`).
   - `TRY-SHM` (`02-design/cad/TRY-SHM.step`, qty 1, Q2): ESD-dissipative PETG-CF removable `1.6 mm` L-shim converting Bay 3 (`54.8 mm`) to `51.6 mm` 2-in waffle pack / Gel-Tray format.
3. **COTS (`orders/*.md` stay `draft` until M4 build release):**
   - `TRY-STK`: 6061-T6 plate offcut `180 × 135 × 12.7 mm` (MV lever Q4: `ORD-017` deck remnant).
   - `TRY-HDW`: `2 × ICD-01 Ø8 g6` M6 locating pins, `4 × M6×16` A2 SHCS, `3 × M3×8` A2 SHCS, `2 × Ø1.5×6` black-oxide hardened steel fiducial dowels (`DR-09`, Q3).

## 2. Build & Bring-up Checks (feed into 05-verification)
- Verify `TRY-PLT` Type P mount on `FRM-BAS` grid (`L1 G(25,7) = (637.5, 187.5)`, `L2 G(31,10) = (787.5, 262.5)`, `167.71 mm` span, `4 × M6`), PE continuity `≤ 0.1 Ω` (IEC 61010-1 cl. 6.5.2, design `0.0217 Ω`), and clearances (`CTS-SPN 20 mm`, `FDR-TAP 15 mm`, `FDR-UPC 30 mm`, `ARM-WEE 15 mm`, `FRM-ENC 135/170 mm`).
- Press-fit `TRY-FID-F1` and `TRY-FID-F2` flush to `z = 12.0 mm` and verify `SW-VIS` contrast and affine registration (`≤ ±0.030 mm` 3σ, design `±0.019 mm`).
- Measure tray reload repeatability across 10 cycles per bay (`≤ ±0.100 mm` 3σ, design `±0.055 mm`/axis), verify clip retention force (`≥ 2.5 N`, design `3.79 N`) and single-hand tray swap (`≤ 30 s`), and confirm unobstructed vertical pickup with `ARM-INT` + `PRS-T4N` across all 3 bays.
