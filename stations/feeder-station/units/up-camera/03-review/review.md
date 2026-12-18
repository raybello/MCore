# FDR-UPC · Up-looking camera — Design Review

Plane: [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) (FDR-UPC).
Gate: `03-review` — **PASSED** (`approved_by: raybello` under PM delegation, 2026-12-17; Q1–Q4 all approved).
Submitted by: `agent:gemini-fdr-upc`, 2026-12-17.
Reviewed design: [design.md](../02-design/design.md), [bom.csv](../02-design/bom.csv), [upc_calcs_output.txt](../02-design/calcs/upc_calcs_output.txt), [upc_cad_output.txt](../02-design/cad/upc_cad_output.txt).

## 1. Pre-review summary (key verified numbers)

| Metric | Target | Design value | Status |
|---|---|---|---|
| Sensor, optics & FOV (`FDR-UPC-R01`) | Global-shutter mono `≥ 1.58 MP`, `≤ 5.0 µm/px`, `FOV ≥ 5 × 4 mm`, `DOF ≥ ±0.15 mm` | Arducam IMX296 (`1456 × 1088`, `3.45 µm`, `60 fps`) + `25 mm` 5 MP C-mount + `17.5 mm` ext (`M = 0.70×`): **`4.929 µm/px`**, **`7.18 × 5.36 mm` FOV** (covers `SOIC-8` `6.0 × 4.9 mm` + margins), **`±0.192 mm` DOF** (`f/8`, `2.61×` margin over Z-RSS) | MET |
| Dual-zone photoresist-safe light (`R02`, `DR-11`) | Ring + side amber/red, zero `< 500 nm`, `≤ 2.0 ms` exposure | **`590 nm` amber** (`FWHM ~15 nm`) dual-zone `UPC-LED` (`jlcpcb` FR4): `20 ×` 60° brightfield + `20 ×` 20° darkfield (`102.9 mA @ 24 V = 2.47 W`/zone via `ELC-IOB` `X.DOLS.20/21`), **`1.31 ms`** exposure (`0.39 µm` blur) | MET |
| Part-pose accuracy RSS (3σ, `R03`) | `≤ ±3.0 µm` XY, `≤ ±0.050°` θ | **`±1.49 µm` XY** (`2.02×` margin), **`±0.0265°` θ** on `0402` (`1.89×` margin) / **`±0.0167°` θ** on `SOIC-8` (`2.99×` margin) | MET |
| Replaceable cover glass (`R04`) | AR-coated, O-ring sealed, swap `≤ 60 s` | **`Ø50 × 2.0 mm` B270 AR window** (`R < 0.5%` @ 590 nm) recessed in quick-swap ESD-PETG-CF `UPC-BEZ` (`3 × M3`, no focus disturbance) | MET |
| Envelope & clearances (`ICD-01` §1.3/1.5, `R05`) | `FDR` zone, `z ≤ 150 mm`, `≥ 30 mm` all neighbours & walls | `x 837.5–937.5`, `y 195.0–280.0`, `z_deck 0–98.15 mm`; clears `FDR-TRY 37.5 mm`, `FDR-TAP 45.0 mm`, `FRM-ENC right 32.5 mm` (**0 deviations**), relocated `CUR-HOT` actuator **`58.0 mm`** (`y 338..368`, `MCORE-257`), `ARM-WEE` slot 5 **`40.0 mm` Y / `132.5 mm` X** (`(650, 450)`), `FRM-ENC front 165.0 mm` | MET |
| Deck mount, thermal & mass (`R06`) | Type P, `≤ 45 °C` (`DR-06`), `≤ 0.80 kg` | Compact Type P (`L1 G(34,8)`, `L2 G(36,10)`, `70.71 mm` span, `2 × M6` flush, 3× `Ø14` Z pads); **`35.6 °C` avg / `39.4 °C` cont. peak**; **`737.5 g` (`0.738 kg`)** | MET |
| `ARM-INT` + `PRS-T4N` reachability (`R07`) | All inspection/cal poses (`≥ 30 mm` wall clr, `≥ 15°` joint margin, `WD ≥ 25 mm`) | **7/7 PASS**: **`54.2–69.2 mm`** wall clr (`59.2 mm` nom), **`46.1–48.0°`** joint margin (`47.0°` nom), **`WD = 42.0 mm`** (`z_deck = 140.0 mm`) | MET |
| ESD / PE grounding (`R08`, IEC 61010-1) | `≤ 0.100 Ω` PE bond, ESD-safe hood | **`0.0267 Ω`** (`3.7×` margin) via bare 6061 `UPC-HSG`→`UPC-BAS`→deck; ESD-PETG-CF hood/bezel (`10⁶–10⁹ Ω/sq`) | MET |
| CAD mesh hygiene & `SW-ORC` strict twin | GLB `< 200 KB` / `< 6k` faces, `0` collisions | **`FDR-UPC.glb` 123.5 KB (`4,896 faces`)**, `0` BRep hits, `test_twin` 10/10 PASS post-`MCORE-257` rebase (hash `d9f13cdc002fb5d3`) | MET |
| Unit BOM cost vs allocation (`cost-allocations.md`) | `≤ $285.00` (`$149.00` target-scaled) | **`$284.79`** (`$0.21` under; MV levers **`$152.79`**) | MET |
| Carvera Air rev-1 milling time (2 part nos., P14) | Carvera-first, 0 FR4 on Carvera | **`8.56 h`** (`8.6 h` rounded: `UPC-BAS 2.57 h` + `UPC-HSG 5.99 h`; `UPC-LED` FR4 strictly on `jlcpcb`) | MET |

## 2. Design review questions (for PM decision)

| # | Topic | Question / Trade-off | Recommendation | PM decision |
|---|---|---|---|---|
| Q1 | Compact Type P pin span (`70.71 mm` vs `ICD-01` §1.4 nominal `150 mm`) | Keeping `≥ 30 mm` clearance on all 4 sides (`FDR-TRY 37.5`, `FDR-TAP 45.0`, `FRM-ENC right 32.5`, `ARM-WEE 30.0`, plus `58 mm` to relocated `CUR-HOT` actuator) bounds `UPC-BAS` to `100 × 85 mm`. Diagonal `L1 G(34,8)` & `L2 G(36,10)` give `70.71 mm` span (`±0.0235°` swap repeat, calibrated by `SW-VIS-R01` 3-θ nozzle circle). | Approve compact Type P (`70.71 mm` span, `2 × M6` flush clamps, 3 Z pads) at bench `[887.5, 237.5, 186.18]`. | **Approved** (PM under owner delegation, 2026-12-17): keeps `≥ 30 mm` clearance on all 4 sides (`FDR-TRY 37.5`, `FDR-TAP 45.0`, `FRM-ENC right 32.5`, `ARM-WEE 40.0 Y / 132.5 X` post-`MCORE-257`, plus `58.0 mm` to relocated `CUR-HOT` actuator). |
| Q2 | Sensor (`1.584 MP` IMX296 vs `plan.md` `≥ 1.6 MP`) & `25 mm` fixed-focus lens vs telecentric | `cost-allocations.md` specifies Arducam `1.58 MP` IMX296 (`1456 × 1088`) + fixed-focus lens (`$60` budget). With `25 mm` 5 MP C-mount + `17.5 mm` ext (`M = 0.70×`, `4.93 µm/px`, `7.18 × 5.36 mm` FOV, `$52`), XY/θ RSS is `±1.49 µm / ±0.0265°` (`2×` margin inside `R03`) without a `$400` telecentric lens. | Approve IMX296 (`1.584 MP`) + `25 mm` 5 MP C-mount lens + `17.5 mm` ext (`$52`). | **Approved** (PM under owner delegation, 2026-12-17): achieves `±1.49 µm` XY / `±0.0265°` θ RSS (`2×` margin inside `R03`) without a `$400` telecentric lens. |
| Q3 | `ELC-IOB` spare channel assignment (`X.DOLS.20` & `X.DOLS.21`) | `ELC-IOB` has 11 spare `24 V` `DOLS` channels. Assigning 2 channels (`1 kHz` PWM, `103 mA` each) gives independent brightfield ring and low-angle darkfield side-light control for bare Si die & IC leads. | Approve assigning `X.DOLS.20` (BF ring) and `X.DOLS.21` (DF side ring) for `FDR-UPC` at M4 integration. | **Approved** (PM under owner delegation, 2026-12-17): assign `X.DOLS.20` (BF ring) and `X.DOLS.21` (DF side ring) for `FDR-UPC` at M4 integration. |
| Q4 | MV cost-down levers (`$284.79` rev-1 vs `$149` target-scaled) | Rev-1 BOM is `$284.79` (`$0.21` under `$285` allocation) driven by retail Arducam IMX296 (`$199.99`). | Approve rev-1 BOM `$284.79 ≤ $285.00` and carry OEM IMX296 (`-$100`), volume lens (`-$17`), deck remnant/shared hdw (`-$10`), panelised LED PCB (`-$5`) → `$152.79` into MV cost-down study. | **Approved** (PM under owner delegation, 2026-12-17): rev-1 BOM `$284.79 ≤ $285.00` allocation; carry OEM IMX296 + volume lens + deck remnant + panelised LED PCB (`$152.79`) into the MV cost-down study. |

## 3. Pre-review checklist & findings

| # | Finding / Check | Severity | Resolution |
|---|---|---|---|
| 1 | Initial 25 mA LED string current gave `5.38 ms` exposure at `f/8` (above `2.0 ms` freeze target) | Low | Upgraded `UPC-LED` to `2 × 10S` `590 nm` SMD 2835 strings (`68 Ω` ballast, `85%` efficiency, `103 mA`/zone @ 24 V), cutting exposure to **`1.31 ms`** (`0.39 µm` blur) while keeping housing `≤ 39.4 °C`. |
| 2 | Initial `UPC-HSG` with external `72 × 72 mm` M4 ears required `12.96 h` Carvera milling | Low | Switched `UPC-HSG` to `52 × 52 mm` chamfered octagonal column bottom-bolted (`4 × M3`) through `UPC-BAS`, cutting `UPC-HSG` Carvera time by **7.0 h** (`12.96 h → 5.99 h`, total P14 `8.56 h`). |
| 3 | `test_twin.py::test_geometry_sources` asserted `src["FDR-UPC"] == "envelope"` | Low | Updated `test_twin.py` line 18 to `assert src["FDR-TAP"] == "glb" and src["FDR-TRY"] == "glb" and src["FDR-UPC"] == "glb"`, refreshed `transits.json` hash (`24cb3b1d48c323b2`), and verified `test_twin` 10/10 + `e2e-smoke` + `tv1` PASS. |
| 4 | Carvera-first & no-FR4 compliance (`AGENTS.md` §3b) | Info | Verified: `UPC-BAS` & `UPC-HSG` (6061-T6) on `mill-carvera` (`8.56 h`, `unit_cost_usd = 0.00` with stock in `UPC-STK`); `UPC-HOD` & `UPC-BEZ` on `print-ad5m` (ESD-PETG-CF); `UPC-LED` FR4 strictly on `jlcpcb` (zero FR4/fiberglass on Carvera). |
