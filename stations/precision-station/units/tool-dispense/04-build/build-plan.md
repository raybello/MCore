# PRS-T3D · Build plan (rev 1, M4)

Plane: [MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/) (PRS-T3D).

## 1. Fabrication & Procurement Summary
1. **Carvera Air (`mill-carvera`, 6061-T6, P10 M4 queue — 8.26 h total):**
   - `T3D-BPL` (`02-design/cad/T3D-BPL.step`, `1.45 h`): 2 setups re-registered on `2 × Ø2` dowels; drill `5.8 mm` + hand-ream `5.98 mm` for `3 × Ø6.000` G10 balls; hand-tap `U2` `M5 × 0.8`; light polish `U1`/`U2` seal flats (`≥ 0.8 µm Ra`).
   - `T3D-ADB` (`02-design/cad/T3D-ADB.step`, `2.41 h`): 2 setups re-registered on `2 × M3` holes; mates under unmodified `RCK-M05` rack collar (`4 × M3` on 30 mm square).
   - `T3D-ARM` (`02-design/cad/T3D-ARM.step`, `3.72 h`): 2 setups (side profile + `30°` V-cradle bore on printed wedge); drill `1.9 mm` + hand-ream `2.00 H7` for `T3D-BPL` dowels; verify needle V-groove finger alignment.
   - `T3D-CLM` (`02-design/cad/T3D-CLM.step`, `0.68 h`): 1 setup (profile + `Ø11.2` saddle bore + `M3` thumbscrew / `Ø2` locating pin holes).
2. **JLCPCB (`jlcpcb`, FR4 ENIG — ZERO fiberglass on Carvera):**
   - `T3D-PAD12` (2-layer ENIG, `18 × 8 × 1.6 mm`, pin 2 GND + pin 5 `4.7 kΩ 1%` ID resistor, code 3, `V_ID = 1.055 V`).
3. **AD5M Print (`print-ad5m`, PETG):**
   - `T3D-CAP` (`02-design/cad/T3D-CAP.step`, qty 2): removable needle guard & anti-drying cap for manual handling.
   - **Q3 Needle Bending Jig (`print-ad5m`, PETG):** simple 2-part printed bending anvil to form standard 1.0 in 32G blunt stainless needles cleanly to `15.3 mm` angled + `6.0 mm` vertical tip within `≤ ±0.15 mm` repeatability.
4. **COTS & Pneumatic Utilities (`orders/*.md` stay `draft` until M4 build release):**
   - `T3D-V02` (`2 ×` 3/2 NC 24 V exhausting solenoid valves, `SMC V114-5G / Airtac 3V1-06` class, series on PRS utility block into `U2`, wired to `ELC-IOB` `M-J5.4`/`M-J5.5`), `T3D-C01` inline needle-bleed vacuum throttle, `T3D-C02` 3 cc twist-lock air adapter cap, `T3D-C03` M5 90° push-in elbows, `T3D-C04` 4 mm PU tube, `T3D-C05`..`T3D-C08`, `T3D-STK`.
   - Precision regulator `IR1000` is carried in cell utilities A11; disposable 3 cc PP syringes, wiper pistons, and 30–34 G blunt needles are program consumables.

## 2. Build & Bring-up Checks (feed into 05-verification)
- Dry-fit `T3D-BPL` + `T3D-ADB` + `RCK-M05` + `ATC-TP` on `PRS-DCK` rev B and `ARM-RCK` slot 3; verify `V_ID = 1.055 ± 0.015 V` and `U2` face-seal leak decay `≤ 2 kPa / 10 s` at `-70 kPa` (`ICD-02` §3).
- Tune `T3D-C01` inline needle-bleed to `-8 ± 2 kPa(g)` with a vacuum gauge (`Q4`); verify fail-safe atmospheric vent when `V2`/`V3` de-energise.
- Form 5 bent 32G needles on the Q3 printed bending jig; verify tip repeatability `≤ ±0.15 mm` in `PRS-OPT`, `< 60 s` syringe swap (`PRS-T3D-R04`), and `Ø 100–300 µm` H20E dot volume `CV ≤ 10 %` across ≥ 20 consecutive dots (`PRS-T3D-R02`).
