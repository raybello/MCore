# PRS-T4N · Build plan (rev 1, M4)

Plane: [MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/) (PRS-T4N).

## 1. Fabrication & Procurement Summary
1. **Carvera Air (`mill-carvera`, 6061-T6, P11 M4 queue — 7.77 h total):**
   - `T4N-BPL` (`02-design/cad/T4N-BPL.step`, `1.52 h`): 2 setups re-registered on `2 × Ø2` dowels; drill `5.8 mm` + hand-ream `5.98 mm` for `3 × Ø6.000` G10 balls; hand-tap `U1`/`U2` `M5 × 0.8`; light polish `U1`/`U2` seal flats (`≥ 0.8 µm Ra`); drill `Ø7.5 mm` shaft pass-through at `Fz (0, -35.0)`.
   - `T4N-ADB` (`02-design/cad/T4N-ADB.step`, `2.41 h`): 2 setups re-registered on `2 × M3` holes; mates under unmodified `RCK-M05` rack collar (`4 × M3` on 30 mm square).
   - `T4N-ARM` (`02-design/cad/T4N-ARM.step`, `1.89 h`): 2 setups (top/bottom bearing seats + open GT2 belt window); drill `9.8 mm` + hand-ream `10.00 H7` for `3 × MR105ZZ` bearings (`13.0 ± 0.03 mm` centre distance); drill `1.9 mm` + hand-ream `2.00 H7` dowel holes.
   - `T4N-MNT` (`02-design/cad/T4N-MNT.step`, `1.95 h`): 2 setups (base flange + `Ø16` NEMA 8 pilot + twin `T4N-ENC` PCB standoffs).
2. **JLCPCB (`jlcpcb`, FR4 ENIG — ZERO fiberglass on Carvera):**
   - `T4N-PAD12` (2-layer ENIG, `18 × 8 × 1.6 mm`, pin 5 `10.0 kΩ 1%` ID resistor code 4 `V_ID = 1.650 V`, pins 1–12 flex breakout).
   - `T4N-ENC` (2-layer ENIG, `25 × 18 × 1.6 mm`, `MT6835` 21-bit SPI encoder + `3.3 V` LDO + `DRV5032FB` Hall micro-tail + `74LVC1G126` `θ_CS`-gated mux onto `SIG3` per Q1).
3. **AD5M Print (`print-ad5m`, PETG):**
   - `T4N-CAP` (`02-design/cad/T4N-CAP.step`, qty 2): removable Juki nozzle tip guard cap for manual handling.
4. **COTS & Pneumatic Utilities (`orders/*.md` stay `draft` until M4 build release):**
   - `T4N-M01` hollow-shaft NEMA 8 (`8HS15-0604S-H5` class, `20 × 20 × 28 mm`, `0.6 A/phase`), `T4N-NOZ` (`3 ×` Juki 503/504/505 nozzles), `T4N-C01` hollow Juki holder + compact PTFE rotary union, `T4N-C02` 1:1 Gates GT2 drive kit (`2 × 16T` pulleys, `60-2GT-6` belt, `3 × MR105ZZ`, `Ø5/Ø3` 304 tube shaft, eccentric idler), `T4N-C03` `S4` analog vacuum sensor + `Ø0.40 mm` upstream restrictor, `T4N-V04` (`2 ×` 24 V 3/2 NC solenoid valves `V4`/`V5`, Airtac `3V1-06` class; `V5` chained in series with `PRS-T3D` `V2`/`V3` on `U2` per Q2), `T4N-C04` (`3 ×` `10 kPa` inline micro check valves `CV1`–`CV3` + M5 elbows + `3 mm OD / 1.5 mm ID` PU tube), `T4N-C05`..`T4N-C07`, `T4N-STK`.

## 2. Build & Bring-up Checks (feed into 05-verification)
- Dry-fit `T4N-BPL` + `T4N-ADB` + `RCK-M05` + `ATC-TP` on `PRS-DCK` rev B and `ARM-RCK` slot 4; verify `V_ID = 1.650 ± 0.017 V` (code 4), `U1`/`U2` face-seal leak decay `≤ 2 kPa / 10 s` at `-70 kPa`, and operational mass `≤ 250 g`.
- Verify `MT6835` SPI read (`θ_CS = LOW`) and `DRV5032FB` Hall contact read on `SIG3` (`θ_CS = HIGH`, trip at `0.30 ± 0.10 mm` Z compression, Q1); provide θ homing & encoder parameters to `FW-MOT` T13.
- Verify preloaded 1:1 GT2 θ accuracy `±0.05°` across `±180°`, zero-drop `ARM-ATC → PRS-DCK` vacuum hand-off via `CV1`–`CV3` (`Q2`), `S4` pick-confirm `≤ 50 ms` (`≥ 30 kPa` margin across 503/504/505), and gentle `+14 kPa` blow-off release (`≤ 50 ms`) on 0402, SOIC-8, and `5 × 5 mm` bare Si die.
