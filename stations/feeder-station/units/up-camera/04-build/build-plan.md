# FDR-UPC · Build plan (rev 1, M4)

Plane: [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) (FDR-UPC).

## 1. Fabrication & Procurement Summary
1. **Carvera Air (`mill-carvera`, 6061-T6, P14 M4 queue — 8.56 h total, 0 FR4):**
   - `UPC-BAS` (`02-design/cad/UPC-BAS.step`, `2.57 h`, Q1): 6061-T6 `100 × 85 × 12 mm`, 2 setups re-registered on `L1`/`L2` (`DR-08`). Setup 1 (top): flush-counterbore `2 × M6` clamp holes at `G(36,8)` & `G(34,10)` and perimeter chamfer. Setup 2 (bottom): face-skim `3 × Ø14 mm` Type P Z contact pads (`1.0 mm` proud, coplanar `≤ 0.05 mm`), counterbore `4 × M3` bottom-entry housing bolts, drill undersize + hand-ream `L1` Ø8 H7 hole at `G(34,8)` and `L2` Ø8 H7 slot at `G(36,10)` (`45°`, `70.71 mm` span).
   - `UPC-HSG` (`02-design/cad/UPC-HSG.step`, `5.99 h`): 6061-T6 `52 × 52 × 44 mm` chamfered octagonal camera cradle & thermal housing, 2 setups re-registered on stock faces (`DR-08`). Setup 1 (top): bore lens aperture & octagonal exterior chamfers. Setup 2 (bottom): mill `38.8 × 38.8 mm` camera pocket (`±0.10 mm`), `-X` USB3 cable relief slot, and drill/tap `4 × M3` bottom mounting holes.
2. **AD5M Print (`print-ad5m`, matte-black ESD-PETG-CF):**
   - `UPC-HOD` (`02-design/cad/UPC-HOD.step`, qty 1): ESD-dissipative matte-black PETG-CF stray-light baffle & dual-zone LED hood (`Ø78 × 34 mm`, `0.4 mm` nozzle, `0.2 mm` layers, `DR-07`).
   - `UPC-BEZ` (`02-design/cad/UPC-BEZ.step`, qty 1): ESD-dissipative matte-black PETG-CF quick-swap cover-glass bezel (`Ø78 × 8 mm`, retains `Ø50 × 2.0 mm` AR cover glass + O-ring via `3 × M3` screws for `≤ 60 s` swap).
3. **JLCPCB (`jlcpcb`, 2-layer FR4 ENIG + SMT PCBA — zero FR4/fiberglass on Carvera):**
   - `UPC-LED` (qty 1, `$12.00`): `Ø68 OD / Ø38 ID × 1.6 mm` dual-zone `590 nm` amber LED ring PCBA (`20 ×` 60° BF + `20 ×` 20° DF SMD 2835, `4 × 68 Ω` 0.5 W ballast, 4-pin header, `102.9 mA @ 24 V = 2.47 W`/zone via `ELC-IOB` `X.DOLS.20/21`, Q3).
4. **COTS (`orders/*.md` stay `draft` until M4 build release):**
   - `UPC-CAM` (`$199.99`, Q2): Arducam 1.58 MP IMX296 monochrome global-shutter USB3 camera (`1456 × 1088`, `3.45 µm`, C/CS-mount, `60 fps`; MV lever Q4: OEM module `-$100`).
   - `UPC-LNS` (`$52.00`, Q2): `25 mm` f/2.8–f/16 5 MP 2/3" low-distortion C-mount lens + `17.5 mm` C-mount extension tube kit (`M = 0.70×`; MV lever Q4: volume lens `-$17`).
   - `UPC-GLS` (`$5.00`): Replaceable `Ø50 × 2.0 mm` B270 broadband AR-coated optical cover glass (`R < 0.5%` @ 590 nm) + `Ø48 × 1.5 mm` silicone O-ring.
   - `UPC-STK` (`$7.50`): 6061-T6 stock pack (`105 × 90 × 12.7 mm` plate + `56 × 56 × 50.8 mm` block; MV lever Q4: `ORD-017` deck remnant `-$7.50`).
   - `UPC-HDW` (`$6.50`): `2 × Ø8 g6` M6 Type P pins, `2 × M6×16` + `4 × M4×12` + `3 × M3×8` A2 SHCS (`DR-09`), right-angle USB3 cable (`1.5 m`), 4-core 24 V LED harness.

## 2. Build & Bring-up Checks (feed into 05-verification)
- Verify compact Type P mount on `FRM-BAS` deck (`L1 G(34,8) = (862.5, 212.5)`, `L2 G(36,10) = (912.5, 262.5)`, `70.71 mm` span, `2 × M6` flush), PE continuity `≤ 0.100 Ω` (IEC 61010-1 cl. 6.5.2, design `0.0267 Ω`), and post-`MCORE-257` clearances (`FDR-TRY 37.5 mm`, `FDR-TAP 45.0 mm`, `FRM-ENC right 32.5 mm`, `CUR-HOT` actuator `58.0 mm`, `ARM-WEE` slot 5 `40.0 mm` Y / `132.5 mm` X).
- Verify optical calibration target at `z_deck = 140.0 mm` (`WD = 42.0 mm`): pixel scale `≤ 5.0 µm/px` (design `4.929 µm/px`), `FOV ≥ 5.0 × 4.0 mm` (design `7.18 × 5.36 mm`), `DOF ≥ ±0.15 mm` (design `±0.192 mm` at `f/8`).
- Verify `ELC-IOB` `X.DOLS.20` (BF ring) & `X.DOLS.21` (DF side ring) `1 kHz` PWM control, `590 nm` spectrum (zero `< 500 nm`, `DR-11`), global-shutter exposure `≤ 2.0 ms` (design `1.31 ms`), and housing temperature `≤ 45 °C` (`DR-06`, design `39.4 °C` peak).
- Run `SW-VIS-R01` 3-θ nozzle-axis circle calibration with `ARM-INT + PRS-T4N` (verify `≤ ±3.0 µm` XY / `≤ ±0.050°` θ 3σ repeatability) and time a cover-glass swap (`≤ 60 s`, no focus shift).
