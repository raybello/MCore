# FDR-TAP · Build plan (rev 1, M4)

Plane: [MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/) (FDR-TAP).

## 1. Fabrication & Procurement Summary
1. **Carvera Air (`mill-carvera`, 6061-T6 + POM, P12 M4 queue — 9.06 h total):**
   - `TAP-RAIL` (`02-design/cad/TAP-RAIL.step`, `5.74 h`, Q1): 6061-T6 `280 × 90 × 10 mm`, 2 setups re-registered on `L1`/`L2` (`DR-08`); drill undersize + hand-ream `L1` Ø8 H7 hole, `L2` Ø8 H7 slot, and `12 × Ø4 H7` bay dowel holes; face-skim `3 × Ø16` Type P contact pads (`1.0 mm` proud, coplanar `≤ 0.05 mm`).
   - `TAP-SPR` (`02-design/cad/TAP-SPR.step`, `1.75 h`, Q3): POM Delrin, 1 batched setup (6 pcs side-by-side on bed), 16T sprocket (`Ø20.372 mm` pitch) + integrated 32-slot optical index ring (`2.00 mm/slot`) + `Ø3.0` D-bore.
   - `TAP-PEEL` (`02-design/cad/TAP-PEEL.step`, `1.57 h`): 6061-T6, 1 batched setup (6 pcs side-by-side); light hand-polish on `R0.5 mm` 180° peel edge.
2. **AD5M Print (`print-ad5m`, ESD-PETG-CF / PETG):**
   - `TAP-HSG8` (`02-design/cad/TAP-HSG8.step`, qty 4, Q1/Q2): ESD-dissipative PETG-CF 8 mm housings; `0.4 mm` nozzle, `0.2 mm` layers, 40% gyroid infill; ream `Ø4 H7` dowel bores (`DR-07`) and install M2/M3 heat-set inserts.
   - `TAP-HSG12` (`02-design/cad/TAP-HSG12.step`, qty 2, Q1/Q2): ESD-dissipative PETG-CF 12 mm SOIC-8 housings; identical rail dowel/latch/pogo interface.
   - `TAP-SPOOL` (`02-design/cad/TAP-SPOOL.step`, qty 6): PETG cover-tape take-up spools + felt slip-clutch hubs.
3. **JLCPCB (`jlcpcb`, FR4 ENIG — ZERO fiberglass on Carvera):**
   - `TAP-BUS` (2-layer FR4 ENIG, `270 × 22 × 1.6 mm`, 6 × 6-pin pogo headers with hardwired `ADDR0..2` bay pins, `SM712` TVS, switchable `120 Ω` EOL resistor, `2 A` PTC fuse, `ICD-07` §7.3 station connector).
   - `TAP-PCB` (qty 6, 2-layer FR4 ENIG, `48 × 20 × 1.6 mm`, `STM32G030F6P6` + `THVD1450DR` RS-485 + `DRV8871`/`RZ7899` H-bridge + `940 nm` `TCST2103` optical interrupter per Q3).
4. **COTS (`orders/*.md` stay `draft` until M4 build release):**
   - `TAP-MOT` (`6 ×` N20 `12 V` `1:298` `60 rpm` metal gear motor), `TAP-STK` (`6061-T6` + `POM` stock), `TAP-C01` (hardware kit: `12 × Ø4×12` dowels, `6 ×` latch springs, `6 ×` O-ring belts + felt washers, `2 × ICD-01 Ø8 g6` pins, `4 × M6` SHCS, M2/M3 A2 screws & inserts), `TAP-HAR` (`1.5 m` shielded twisted-pair RS-485 + `12 V` harness to `ELC-IOB` `M-J14.1..4` + station-present loop).

## 2. Build & Bring-up Checks (feed into 05-verification)
- Verify `TAP-RAIL` Type P mount on `FRM-BAS` grid (`L1 (662.5, 112.5)`, `L2 (912.5, 112.5)`, `4 × M6`), PE continuity `≤ 0.1 Ω` (IEC 61010-1 cl. 6.5.2), and clearances (`CTS-SPN 40 mm`, `FRM-ENC` front `30 mm` / right `45 mm`, `FDR-TRY 15 mm`, `FDR-UPC 30 mm`).
- Verify RS-485 Modbus RTU (`115 200 Bd 8N1`, addresses `1–6` auto-assigned on swap, `≤ 5 ms` turnaround vs `FW-IO` `20 ms` timeout, persistent 32-bit part count across power cycles).
- Measure pocket repeatability across 30 advances per lane on 8 mm (0402 2 mm, 0603 4 mm) and 12 mm (SOIC-8 8 mm) cut-tape strips (`≤ ±0.10 mm` 3σ), cover-tape peel tension (`0.45 N` slip clutch), cycle time (`≤ 500 ms`), and vertical pickup with `ARM-INT` + `PRS-T4N`.
