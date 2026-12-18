# FDR-UPC · Up-looking camera — Design

Plane: [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) (FDR-UPC). Gate: M4 (visual mock-up freeze MV).
Author: `agent:gemini-fdr-upc`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`FDR-UPC-R01`…`FDR-UPC-R08`).
Shared parameters: [upc_params.py](calcs/upc_params.py).
Calculations: [upc_calcs.py](calcs/upc_calcs.py) → [upc_calcs_output.txt](calcs/upc_calcs_output.txt) (section letters in brackets, e.g. `[A]`).
Parametric CAD & BRep checks: [upc_cad.py](cad/upc_cad.py) → [upc_cad_output.txt](cad/upc_cad_output.txt) `[CAD]`.

## 1. Concept & coordinate frames

`FDR-UPC` is a **compact upward-looking part-alignment vision station** mounted in the rear-right corner of the Feeder (`FDR`) station zone (`x 620–1000, y 0–300`, `ICD-01` §1.3). It pairs an **Arducam 1.58 MP IMX296 monochrome global-shutter USB3 camera** (`1456 × 1088`, `3.45 µm` pixels) with a **25 mm 5 MP low-distortion C-mount lens + 17.5 mm C-mount extension tube** (`M = 0.700×`), a **JLCPCB 2-layer FR4 dual-zone `590 nm` amber LED ring PCB** (60° brightfield + 20° low-angle darkfield, `DR-11` photoresist-safe), and a **replaceable `Ø50 × 2.0 mm` B270 AR-coated optical cover glass** retained in a quick-swap ESD-PETG-CF bezel.

* **Local export frame `Fu`** (ADR-0018): origin on the optical axis at the deck top surface = bench **`[887.5, 237.5, 186.18]`** (exact deck grid hole `G(35, 9)`), `rotation: [0, 0, 0]`, `+X` right, `+Y` back, `+Z` up.
* **Deck footprint:** **`x = 837.5..937.5 mm`** (`100.0 mm` wide `≤ 300 mm` Carvera X), **`y = 195.0..280.0 mm`** (`85.0 mm` deep `≤ 200 mm` Carvera Y), **`z_deck = 0.0..98.15 mm`** (`bench z = 186.18..284.33 mm`, inside the `100 mm` placeholder and `51.85 mm` below the `150 mm` `ICD-01` §1.3 FDR height cap).
* **Inspection focal plane:** **`z_deck = 140.0 mm`** (`bench z = 326.18 mm`), giving **`42.0 mm` working distance** above the recessed AR cover glass (`z_deck = 97.5 mm`).

### Visuals
* [fdr_upc_iso.png](img/fdr_upc_iso.png) — Isometric & orthographic views of the `FDR-UPC` assembly (`UPC-BAS`, `UPC-HSG`, `UPC-CAM`, `UPC-EXT`, `UPC-LNS`, `UPC-HOD`, `UPC-LED`, `UPC-BEZ`, `UPC-GLS`).
* [fdr_upc_cutaway.png](img/fdr_upc_cutaway.png) — Annotated XZ optical stack cutaway showing IMX296 sensor, `17.5 mm` extension, `25 mm f/8` lens, dual-zone `590 nm` amber LED rays (`60°` BF + `20°` DF), replaceable `Ø50` AR cover glass, `WD = 42.0 mm`, and `PRS-T4N` nozzle holding an `SOIC-8` at `z_deck = 140.0 mm`.
* [fdr_upc_fdr_zone.png](img/fdr_upc_fdr_zone.png) — FDR zone context showing all clearances (`≥ 30.0 mm` on all four sides, zero wall deviations) and `ARM-INT + PRS-T4N` inspection pose margins.
* [fdr_upc_cell_context.png](img/fdr_upc_cell_context.png) — Full cell context (`tools/assemble_cell.py`) with `FDR-UPC` real CAD completing the Feeder station (28/30 units from CAD).

## 2. Requirement-by-requirement verification

### FDR-UPC-R01 Imaging sensor, optics & FOV — meets (I, A; T in 05) `[B]`
* **Sensor:** Sony IMX296LLR monochrome global shutter CMOS in Arducam USB3 enclosure (`UPC-CAM`), `1456 × 1088` (`1.584 MP`, `cost-allocations.md` baseline; `plan.md` `≥ 1.6 MP` rounded — Q2), `3.45 µm` pixel pitch, `5.023 × 3.754 mm` active area, `60 fps` (`≥ 30 fps`, `ICD-06` §6.5).
* **Optics:** 25.0 mm f/2.8–f/16 5 MP 2/3" low-distortion C-mount lens (`< 0.1%` TV distortion) + `17.5 mm` C-mount extension tube (`10 + 5 + 2.5 mm`) → **`M = 0.700×`**.
* **Object pixel scale:** **`4.929 µm/px`** (`≤ 5.000 µm/px`, PASS).
* **Field of view (FOV):** **`7.176 × 5.362 mm`** (`≥ 5.0 × 4.0 mm` `R01`, PASS). Covers `0402` (`203 × 101 px`, `+3.09 / +2.43 mm` margin), `SOT-23` (`588 × 487 px`, `+2.14 / +1.48 mm`), `SOIC-8` lead-to-lead (`6.00 × 4.90 mm`, `1217 × 994 px`, `+0.588 / +0.231 mm` per side), and bare Si die up to `4 × 4 mm` (`812 × 812 px`, `+1.59 / +0.68 mm`).
* **Depth of field (`f/8`, `N_eff = 13.6`):** **`0.383 mm` (`±0.192 mm`)** for 2-pixel CoC (`6.90 µm`), giving **`2.61×` margin** over the `±0.073 mm` Z-uncertainty RSS (`±0.020 mm` arm Z repeat + `±0.050 mm` nozzle spring + `±0.050 mm` lead coplanarity).

### FDR-UPC-R02 Dual-zone photoresist-safe illumination — meets (I, A; T in 05) `[C]`
* **Spectrum (`DR-11`):** `590 nm` amber SMD 2835 LEDs (`FWHM ~15 nm`, zero `< 500 nm` emission; completely safe for S1813 photoresist).
* **Dual-zone `UPC-LED` PCBA (`jlcpcb`, 2-layer FR4 ENIG, `Ø68 OD / Ø38 ID`):**
  * **Zone 1 (Brightfield 60°):** `20 × 590 nm` LEDs (`2 × 10S` + `68 Ω` 0.5 W ballast, `85%` efficiency) → `102.9 mA @ 24 V = 2.47 W`, driven by `ELC-IOB` spare `X.DOLS.20` (`1 kHz` PWM).
  * **Zone 2 (Darkfield 20° grazing):** `20 × 590 nm` LEDs (identical `102.9 mA @ 24 V = 2.47 W`), driven by `ELC-IOB` spare `X.DOLS.21` (`1 kHz` PWM) for crisp bare Si die edges and gull-wing lead highlights.
  * Total draw (`205.9 mA` both zones at 100%) is `15×` below `ELC-IOB`'s `3.15 A` limited-energy SELV fuse (`DR-10`); average power at `15%` inspection duty cycle is **`0.74 W`**.
* **Global-shutter freeze:** Single-zone inspection irradiance `725.6 W/m²` → sensor `0.245 W/m²` → reaches `65%` full-well (`6,825 e⁻`) in **`1.31 ms`** (`≤ 2.00 ms`, PASS), limiting motion blur at `0.3 mm/s` settled arm velocity to **`0.39 µm < 0.50 µm`**.

### FDR-UPC-R03 Part-pose measurement accuracy — meets by analysis (T in 05) `[B]`
Error-budget RSS (3σ, part centroid & angle relative to calibrated `PRS-T4N` nozzle axis):
* Sub-pixel centroid noise (`0.15 px`): `±0.74 µm`
* Post-homography lens distortion residual (`SW-VIS-R01`, `0.15 px`): `±0.74 µm`
* Perspective shift (`0.30 mm` off-axis × `50 µm` Z repeat / `60.7 mm` `s_o`; symmetric scale cancels): `±0.25 µm`
* `SW-VIS-R01` 3-θ nozzle-axis circle calibration residual: `±0.90 µm`
* Differential 6061 thermal drift (`ΔT = 5 °C`): `±0.50 µm`
* **Total XY RSS (3σ):** **`±1.49 µm`** (`≤ ±3.00 µm` `R03`, **`2.02×` margin** — PASS).
* **Total θ RSS (3σ):** **`±0.0265°`** on worst-case `0402` (`1.0 mm` edge, **`1.89×` margin** inside `±0.050°`) and **`±0.0167°`** on `SOIC-8` (`6.0 mm` lead span, **`2.99×` margin** — PASS).

### FDR-UPC-R04 Cleanliness & replaceable cover glass — meets (I; D in 05) `[CAD]`
* Replaceable **`Ø50 × 2.0 mm` B270 broadband AR-coated optical window** (`UPC-GLS`, `R < 0.5%` at `590 nm`) recessed `0.5 mm` below the bezel rim (`z_deck = 97.5 mm`) and sealed on a `Ø48 × 1.5 mm` silicone O-ring inside the AD5M-printed ESD-PETG-CF **`UPC-BEZ`** bezel (`3 × M3` screws).
* Swaps in **`≤ 60 s`** from the top without touching the lens focus ring, camera body, or `SW-VIS` calibration.

### FDR-UPC-R05 Envelope, clearances & strict twin — meets (A, I) `[A, CAD]`
Exact BRep bounding box: bench **`X = [837.50, 937.50], Y = [195.00, 280.00], Z = [186.18, 284.33] mm`**:
* `FDR-TRY` (`max x = 800.0`): **`37.5 mm`** (`≥ 30.0 mm`).
* `FDR-TAP` (`max y = 150.0`): **`45.0 mm`** (`≥ 30.0 mm`).
* `FRM-ENC` right wall inner face (`x = 970.0`): **`32.5 mm`** (`≥ 30.0 mm`, zero wall deviation!).
* `ARM-WEE` parked in slot 5 (`min y = 310.0`): **`30.0 mm`** (`≥ 30.0 mm`).
* `FRM-ENC` front door inner face (`y = 30.0`): **`165.0 mm`** (`≥ 30.0 mm`).
* Height above deck: **`98.15 mm`** (`≤ 100 mm` placeholder, `51.85 mm` below `150 mm` FDR cap).
* Pairwise BRep collisions: **`0`**; `FDR-UPC.glb` = **`123.5 KB` (`4,896 faces`)** (`< 200 KB`, `< 6,000 faces`); `assemble_cell.py` reports **0 overlaps** involving `FDR-UPC` and **0 missing materials**.

### FDR-UPC-R06 Deck mounting, thermal, mass & serviceability — meets (I, A) `[A, C, CAD]`
* **Compact Type P mount (`ICD-01` §1.4, Q1):** `L1` Ø8 H7 hole at `G(34, 8) = (862.5, 212.5)`, `L2` Ø8 H7 slot along `45°` at `G(36, 10) = (912.5, 262.5)` (`70.71 mm` diagonal span, `±0.0235°` swap repeat re-calibrated by `SW-VIS-R01`), `2 × M6` flush-counterbored A2 SHCS at `G(36, 8)` & `G(34, 10)`, and 3 coplanar `Ø14 mm` Z pads (`1.0 mm` proud).
* **Thermal (`DR-06`):** `UPC-CAM` (`1.80 W`) sits directly on `UPC-BAS` inside `UPC-HSG` (`R_th ≈ 2.2 K/W` into the 6061 deck) → **`35.6 °C`** at `15%` LED duty (`2.54 W`) and **`39.4 °C`** worst-case 1-zone continuous (`4.27 W`) at `30 °C` ambient (`≤ 45 °C`, safe for printed ESD-PETG-CF hood).
* **Mass `[CAD]`:** **`737.5 g` (`0.738 kg ≤ 0.800 kg`)**; combined FDR zone mass `FDR-TAP 1.398 + FDR-TRY 0.676 + FDR-UPC 0.738 = 2.812 kg` (`≤ 6.00 kg` budget).

### FDR-UPC-R07 `ARM-INT` + `PRS-T4N` overhead reachability — meets by analysis (D in 05) `[D]`
Exact B601-DM IK (200 mm riser) carrying `PRS-T4N` (`98.0 mm` radial nozzle offset, `49.5 mm` below interface T) verified across all **7 inspection & calibration poses** (`OA-NOM`, `±5 mm` XY grid, `±5 mm` focus sweep, plus `+30 mm` vertical approach):
* **7/7 PASS**: **`54.2–69.2 mm`** arm-link clearance to `FRM-ENC` inner walls (`59.2 mm` nominal, `≥ 30 mm`) and **`46.1–48.0°`** joint soft-limit margin (`47.0°` nominal, `≥ 15°`).
* Nozzle-to-cover-glass working clearance: **`42.0 mm`** (`≥ 25.0 mm`).

### FDR-UPC-R08 Fabrication routes, ESD grounding & cost — meets (I, A; T in 05) `[E, F]`
* **ESD / PE bonding (`[E]`, IEC 61010-1 cl. 6.5.2):** Bare 6061-T6 `UPC-HSG` bottom-bolted (`4 × M3`) to `UPC-BAS` → 3 bare Type P pads + `2 × M6` into PE-bonded 6061 deck → **`0.0267 Ω`** (`≤ 0.100 Ω`, **`3.7×` margin**). `UPC-HOD` & `UPC-BEZ` are ESD-dissipative PETG-CF (`10⁶–10⁹ Ω/sq`, ANSI/ESD S20.20).
* **Cost against allocation (`AGENTS.md` §4a, `[F]`):**
  **BOM `$284.79` vs allocation `$285.00` (`cost-allocations.md`, `$0.21` under allocation — PASS).**
  * Price basis of major lines: `UPC-CAM` Arducam IMX296 USB3 `$199.99` (`arducam.com` PAGE baseline), `UPC-LNS` 25 mm 5 MP C-mount lens + 17.5 mm ext `$52.00` (ASSUMPTION), `UPC-LED` JLCPCB 2-layer FR4 ENIG PCBA `$12.00`, `UPC-STK` 6061 offcut pack `$7.50`, `UPC-HDW` pins/screws/cables `$6.50`, `UPC-GLS` Ø50 AR cover glass `$5.00`.
  * **MV cost-down levers (toward `$149` target-scaled share):** OEM/board-level IMX296 USB3 module (`-$100`), volume 25 mm C-mount lens (`-$17`), `ORD-017` deck remnant stock + shared cell fastener pack (`-$10`), panelised `UPC-LED` PCB (`-$5`) → **`$152.79`**.

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

Two part numbers route to `mill-carvera`, fitting well inside the `300 × 200 × 130 mm` Carvera Air bed (`P14` in `00-program/bom/calcs/carvera_rev1_results.md`). `UPC-HOD` and `UPC-BEZ` route to `print-ad5m` per `plan.md` §5.1 (not metrology loop, not hot `≤ 39.4 °C`, not wetted); **`UPC-LED` is FR4 and strictly routed to `jlcpcb` (zero FR4/fiberglass on Carvera)**.

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `UPC-BAS` (×1) | 6061-T6, `103.0 × 88.0 × 13.5` | 2 setups (top cbore/chamfer, bottom 3× Z pads + `L1`/`L2` + 4× M3 cbore), re-registered on `L1`/`L2` (`DR-08`) | `L1`/`L2` Ø8 H7 bores: drill undersize + hand-ream; 3 Z pads coplanar `≤ 0.05 mm` (face-skim in 1 setup) | `2.57 h` |
| `UPC-HSG` (×1) | 6061-T6, `55.0 × 55.0 × 45.5` | 2 setups (top lens bore & octagonal chamfer, bottom `38.8 × 38.8` camera pocket, 4× M3 taps & USB slot), re-registered on stock faces (`DR-08`) | Camera pocket `±0.10 mm` & bottom flatness `≤ 0.05 mm` (well within Carvera `±0.005 mm` repeat) | `5.99 h` |
| **Total (`P14`)** | — | — | — | **`8.56 h` (`8.6 h`)** |

## 4. Open questions for 03-review (PM decision)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | Compact Type P pin span (`70.71 mm` vs `ICD-01` §1.4 nominal `150 mm`) | Keeping `≥ 30 mm` clearance on all 4 sides (`FDR-TRY 37.5`, `FDR-TAP 45.0`, `FRM-ENC right 32.5`, `ARM-WEE 30.0`) bounds `UPC-BAS` to `100 × 85 mm`. Diagonal `L1 G(34,8)` & `L2 G(36,10)` give `70.71 mm` span (`±0.0235°` swap repeat, calibrated by `SW-VIS-R01`). | Approve compact Type P (`70.71 mm` span, `2 × M6` flush clamps, 3 Z pads) at bench `[887.5, 237.5, 186.18]`. |
| Q2 | Sensor (`1.584 MP` IMX296 vs `plan.md` `≥ 1.6 MP`) & `25 mm` fixed-focus lens vs telecentric | `cost-allocations.md` specifies Arducam `1.58 MP` IMX296 (`1456 × 1088`) + fixed-focus lens (`$60` budget). With `25 mm` 5 MP C-mount + `17.5 mm` ext (`M = 0.70×`, `4.93 µm/px`, `7.18 × 5.36 mm` FOV, `$52`), XY/θ RSS is `±1.49 µm / ±0.0265°` (`2×` margin inside `R03`) without a `$400` telecentric lens. | Approve IMX296 (`1.584 MP`) + `25 mm` 5 MP C-mount lens + `17.5 mm` ext (`$52`). |
| Q3 | `ELC-IOB` spare channels (`X.DOLS.20` & `X.DOLS.21`) | `ELC-IOB` has 11 spare `24 V` `DOLS` channels. Assigning 2 channels (`1 kHz` PWM, `103 mA` each) gives independent brightfield ring and low-angle darkfield control for bare Si die & IC leads. | Approve assigning `X.DOLS.20` (BF ring) and `X.DOLS.21` (DF side ring) for `FDR-UPC` at M4 integration. |
| Q4 | MV cost-down levers (`$284.79` rev-1 vs `$149` target-scaled) | Rev-1 BOM is `$284.79` (`$0.21` under `$285` allocation) driven by retail Arducam IMX296 (`$199.99`). | Approve rev-1 BOM `$284.79 ≤ $285.00` and carry OEM IMX296 (`-$100`), volume lens (`-$17`), deck remnant/shared hdw (`-$10`), panelised LED PCB (`-$5`) → `$152.79` into MV study. |
