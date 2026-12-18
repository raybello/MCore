# ADR-0024 · Swap WET-EXH / WET-BNC / CUR-HOT (Top-Left → Top-Right) with PRS Station (Top-Right → Top-Left)

| | |
|---|---|
| Status | **accepted** (owner request 2026-12-17, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)) |
| Date | 2026-12-17 |
| Plane | [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/) (related: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) WET-BNC, [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) WET-EXH, [MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) CUR-HOT, [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) FRM-BAS, [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) FRM-ENC, [MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/) WET-EXH branch) |
| Supersedes | Zone X-side assignments of `plan.md` §3.1, `ICD-01` §1.3/§1.6, `ICD-03` §3.4, `ICD-10` §10.1/§10.4–10.7 (Layout E `CTS-SPN` front-strip placement of ADR-0023 is preserved) |

## Context
The owner's room venting window sits on the **right side** (`+X`) of the cell stand (`FRM-STD`). With `WET-EXH` in the top-left corner (`x = 0`), the wet exhaust duct had to drop through the left wing of the stand, run horizontally underneath the top behind the ballast, and exit out the right side. Swapping `WET-EXH`, `WET-BNC`, and `CUR-HOT` (plus enclosure wet vents, door, and exhaust bulkheads) from the left side to the **top-right / right side**, and moving the `PRS` station from top-right to the **top-left** corner, allows `WET-EXH` to vent directly out the right wall (`x = 998`) toward the window.

## Decision
1. **PRS station (`PRS-MFR`, `PRS-CXY`, `PRS-FST`, `PRS-CHK`, `PRS-OPT`, `PRS-DCK`, docked `PRS-T1S`)** moves rigidly to **Top-Left**:
   - `frames.PRS`: `[790, 640, 289.18] rot [0, 0, 0]` → **`[210, 650, 289.18] rot [0, 0, 90]`**.
   - Rotating the rigid assembly `+90°` about Z orients the bridge opening and `PRS-DCK` tool dock (`(330, 650, deck z 392)`) facing `+X` straight toward the arm at `(480, 400)`. Because the `ARM-WEE` fork has a `−30°` crank (`FORK_CRANK`), `rot = 0°` has no IK in Top-Left, whereas `rot = +90°` (`heading = 180°`, entering along bench `−X` = PRS local `+Y`) achieves **24.5°** joint margin on `PRS-CHK` (`retreat = 180 mm`, `20.9 mm` min other-station clearance) and **14.2°** on `PRS-DCK` (`yaw = −105°`).
   - **Zero geometric drift on all PRS parts**, including all `ORD-018` JLC CNC parts (`FST-BAS-M`, `DCK-BAR` rev B, `MFR-108`).
2. **`WET-EXH` and `WET-BNC`** mirror cleanly across `x = 500` to **Top-Right**:
   - `WET-EXH`: collar outer face `x = 958.0` (sealing to `FRM-ENC` right sealing face `x = 960.0`), arm-side wall `x = 715.0` (facing `−X`), shutter mechanism `x = 696.0..715.0`, `y = 552..808`, roof `deck + 400`, plenum `x = 890..951.65`, DN100 spigot exiting `+X` at `x = 998.0`, under-deck chemical cabinet `x = 675..975, y = 560..805, z = 0..125`.
   - `WET-BNC`: spindle `(805, 690, 186.18)`, exhaust stub `+X` into plenum (`x = 890`), conduit exit `−X` at `(715, 795, 80)`, connector box `x = 655..712, y = 785..808`, hand-off heading **`11°`**, `A = 25 mm`, `entry = 143 mm` (**30.0°** joint margin, **3.8 mm** shutter clearance, **30.3 mm** min other-station clearance). Zero drift on `ORD-018` `WET-R03` and reused `CTS-SPN` drive parts.
3. **`CUR-HOT`** mirrors to **Right-Middle** (south of `WET-EXH`, north of `FDR` zone `y ≤ 300`):
   - Wafer centre `(860, 458, 186.18)`, housing `x = 770..950, y = 368..548`, rotary actuator `x = 905..955, y = 338..368` (`15 mm` to right inner face `x = 970`, `4 mm` to `WET-EXH`, `43 mm` to `FDR-TRY`, `58 mm` to `FDR-UPC`).
   - Lid hinged on `+X` (`HINGE_X = +84`), opening `+85°` away from the arm (`twin.yaml` `rotate_y_deg: 85, hinge_side: max`).
   - Hand-off heading **`75°`** (`Z_S = 160 mm`, `A = 30 mm`, `retreat = 90 mm`), clearing the `ARM-INT` park cradle and all stations (**27.7°** joint margin, **42.7 mm** min other-station clearance).
4. **`ARM-RCK` slots 3, 4, 5** relocate cleanly on the 25 mm deck grid:
   - Slot 3 (`PRS-T3D`, z 120): `(485, 675)` → **`(435, 675)`**, yaw `−120°` (`−50 mm X` to clear `WET-BNC` entry; `40.0°` joint margin).
   - Slot 4 (`PRS-T4N`, z 120): `(310, 440)` → **`(170, 385)`**, yaw `−45°` (in vacated Left-Middle CUR zone, clears Top-Left `PRS` and `WIO`/`CTS` overhead paths; `47.0°` joint margin).
   - Slot 5 (`ARM-WEE` fork, z 200): `(720, 410)` yaw `−120°` → **`(650, 450)`** yaw **`180°`** (Right-Middle corridor clear of `CUR-HOT`, `WET-EXH`, `CTS-SPN` (`24.0 mm`), `FDR-TRY`, and all swept hand-offs; `16.9°` joint margin).
   - Slots 1 (`(170, 280)`) and 2 (`(290, 310)`) are unchanged. `WIO-CAS` pick exit is tuned from `125 mm` to **`115 mm`** so `link4` keeps `≥ 20.6 mm` from `PRS-MFR` across all 5 cassette slots.
5. **Enclosure, Frame, Electronics & Safety second-order updates**:
   - `FRM-ENC`: H13 FFU moves to `(210, 575)` over Top-Left `PRS`; CUR plume canopy (`x 780..940, y 420..550`) + Ø100 roof relief vent `(860, 485)` move over Right-Middle `CUR-HOT`; wet door, make-up grille, Ø112 spigot, 2 × Ø22 aqueous bulkheads, HDPE sealing frame (`x = 960.0..969.53`), and cabinet skirt opening move to the right wall (`x = 1000`); air/mains skirt opening moves to the left wall (`x = 0`); solid lower back panel mirrors to `x = 360..996`; T1/T2 PRS tray sensors mirror to `(48 / 372, 650)`. Enclosure mass stays **25.84 kg** (≤ 26.0 kg).
   - `ELC-PWR`: under-deck power enclosure stays at `x 40..495, y 215..545`; wet-side e-stop `ES2` moves to right cage band `x 960..1000, y 470..530`; SF-13 detectors `B13` smoke / `B18` heat mirror to `(850, 330)` and `(725, 485)`.
   - `FRM-BAS`: extra PRS 4040 beam mirrors from `ymem_865` to **`ymem_135`**; under-deck `WASTE` (`x 675..975, y 560..805`) and `AIR` (`x 25..200, y 620..820`) swap; deck pass-throughs update to WET `(850, 575)`, PRS `(320, 500)`, CUR `(875, 325)`, CTS `(400, 150)`, RCK `(325, 200)`, WIO `(325, 100)`.
   - `WET-EXH` + `CTS-SPN` branch ([MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/)): `CTS-SPN` Ø32 exhaust hose (`1.15 m` from `(578, 160)` to Top-Right `WET-EXH` spigot junction, `58.9 Pa` nominal / `26.9 Pa` trip suction vs cell) delivers `15.0 m³/h` nominal and `10.1 m³/h` at the `100 m³/h` trip → **3.04 m/s** bowl-gap inflow (`7.6×` over `0.4 m/s`) and **16.7% LEL** at 3× evaporation (`1.49×` margin to `25% LEL`).

## Consequences & Verification
- **Strict Digital Twin (`SW-ORC`):** `SIM_EXCLUSIONS = ()` (0 allowances), real `ARM-WEE` fork in the twin; all 26 hand-off and tool-change paths PASS (`14.2°–47.0°` joint margins, `≥ 20.6 mm` other-station clearances, `3.8 mm` WET shutter clearance), `transits.json` re-planned on the strict twin, `e2e-smoke` and `tv1` PASS, `twin-native` shadow mode **0 disagreements**.
- **Structural & Tipping (`FRM-BAS`, `FRM-STD`):** `FRM-BAS` worst foot `53.3 kg` (factor `13.4` on 714 kg Elesa base), left-edge tip force `1034 N`; `FRM-STD` natural frequency `23.4 Hz` (`≥ 22.5 Hz`), min parked foot reaction `33.5 kg` (`≥ 20 kg`), tipping factor `3.12` (`≥ 1.5`).
- **`ORD-018` & Cost:** **0 geometric drift** on all 7 `ORD-018` JLC CNC parts (`FST-BAS-M`, `DCK-BAR`, `MFR-108`, `WEE-M01`, `RCK-M05`, `WET-R03`, `ARM-INT-P05`). Net cell BOM cost delta: **$0** (mirrored hardware parts; +$6–12 longer right-side ES2/SF-13 sensor leads offset by shorter CTS-SPN exhaust hose and eliminated under-stand cross-duct).
