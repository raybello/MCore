# PRS-T2P · Build plan (rev 1, M4)

Plane: [MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/) (PRS-T2P).

## 1. Fabrication & Procurement Summary
1. **Carvera Air (`mill-carvera`, 6061-T6, P9 M4 queue — 5.65 h total):**
   - `T2P-BPL` (`02-design/cad/T2P-BPL.step`, `1.42 h`): 2 setups re-registered on `2 × Ø2` dowels; drill `5.8 mm` + hand-ream `5.98 mm` for `3 × Ø6.000` G10 balls; light polish U1/U2 seal flats (`≥ 0.8 µm Ra`).
   - `T2P-ADB` (`02-design/cad/T2P-ADB.step`, `2.41 h`): 2 setups re-registered on `2 × M3` holes; mates under unmodified `RCK-M05` rack collar (`4 × M3` on 30 mm square).
   - `T2P-ARM` (`02-design/cad/T2P-ARM.step`, `1.82 h`): 2 setups (side profile + `13°` cradle face on printed wedge); drill `1.9 mm` + hand-ream `2.00 H7` for probe-card alignment dowels.
2. **JLCPCB (`jlcpcb`, FR4 ENIG — ZERO fiberglass on Carvera):**
   - `T2P-PCB` (4-layer ENIG, `28 × 26 × 1.6 mm`, active guard rings + soldermask openings around `P7/P8/P15/P16`, 20-pin ZIF).
   - `T2P-PAD20` (2-layer ENIG, `7.6 × 28 × 1.6 mm`, protruding `1.20 mm` below `T2P-BPL` underside, 20-pin ZIF, chassis GND bond hole).
   - `T2P-PAD12` (2-layer ENIG, `18 × 8 × 1.6 mm`, pin 2 GND + pin 5 `2.2 kΩ 1%` ID resistor, code 2).
3. **AD5M Print (`print-ad5m`, PETG):**
   - `T2P-CAP` (`02-design/cad/T2P-CAP.step`, qty 2): removable sharps guard cap for manual handling.
4. **COTS & Q4 Planarization Fixture:**
   - Order draft for `T2P-C01` (`2 × FST 10130-10`, 20 tungsten needles), `T2P-C02`..`T2P-C08`, `T2P-STK` stays `draft` until M4 build release.
   - **Q4 Needle Planarization Fixture (`~<$15` program equipment):** printed PETG 16-slot alignment comb + glass optical-flat/slide shim stage inspected live under `PRS-OPT` during `T2P-EPX` epoxy potting to hold all 16 needle tips within `±10 µm` Z and `±10 µm` XY (`PRS-T2P-R02`).

## 2. Build & Bring-up Checks (feed into 05-verification)
- Dry-fit `T2P-BPL` + `T2P-ADB` + `RCK-M05` + `ATC-TP` on `PRS-DCK` rev B and `ARM-RCK` slot 2; verify `V_ID = 0.595 ± 0.015 V` and `0.70 mm` compression on 20-pin spring pins.
- Pot 16 needles on Q4 planarization jig; verify coplanarity `±10 µm` under `PRS-OPT`, scrub `≤ 40 µm` at `50 µm` over-travel on sacrificial Au pad, and first-article active-guarded leakage `< 0.2 nA` at `10 V` (`Q3`).
