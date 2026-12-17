# FDR-TRY · Die / waffle tray holder — Design Review

Plane: [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) (FDR-TRY).
Gate: `03-review` (human / PM gate — **passed** by PM under owner delegation, `raybello`, 2026-12-17).
Submitted by: `agent:gemini-fdr-try`, 2026-12-17.
Reviewed design: [design.md](../02-design/design.md), [bom.csv](../02-design/bom.csv), [try_calcs_output.txt](../02-design/calcs/try_calcs_output.txt), [try_cad_output.txt](../02-design/cad/try_cad_output.txt).

## 1. Pre-review summary (key verified numbers)

| Metric | Target | Design value | Status |
|---|---|---|---|
| 3-bay tray capacity (`FDR-TRY-R01`) | `2 × 2-in` waffle packs (`50.8 mm`) + `1 × 2-in` Gel-Pak | `2 × 51.6 mm` waffle pockets + `1 × 54.8 mm` Gel-Pak `GP-2`/`AD-2` pocket (with snap-in `1.6 mm` ESD-PETG-CF L-shim for `50.8 mm` format) | MET |
| Pocket datum repeatability RSS (3σ, `R01`) | `≤ ±0.100 mm` | **`±0.055 mm` per axis** (`±0.078 mm` 2D radial; milled 2-wall corner datum + `R1.6 mm` dogbones) | MET |
| Vision fiducials & `SW-VIS` registration (`R02`) | 2 fiducials, `≥ 110 mm` baseline, `≤ ±0.030 mm` | **2 × flush `Ø1.50 mm` black-oxide dowels** in `Ø4.0 mm` bright 6061 rings (`160.56 mm` baseline, **`±0.019 mm` 3σ** registration) | MET |
| Compliant clip retention & nozzle clr (`R03`) | `≥ 2.5 N` (`≥ 5.0×` SF vs peel), top `≤ +3.5 mm` | **`3.79 N` diagonal preload** (`7.6×` SF vs `0.50 N` Gel-Pak peel, `12.6×` vs `0.30 N` nozzle drag; bending SF `2.06×`), clip top `z = 15.5 mm` (`+2.5 mm` waffle / `+0.4 mm` Gel-Pak) | MET |
| Deck footprint & height (`ICD-01` §1.3, `R04`) | `x 620–1000, y 0–300`, `z ≤ 150 mm` | `x 625–800` (`175 mm`), `y 165–295` (`130 mm`), `z = 15.45 mm` (`134.5 mm` height margin) | MET |
| Station & enclosure clearances (`ICD-01` §1.5) | `≥ 20 mm` CTS/UPC, `≥ 10 mm` TAP, `≥ 15 mm` WEE, `≥ 30 mm` walls | `CTS-SPN 20.0 mm`, `FDR-TAP 15.0 mm`, `FDR-UPC 30.0 mm`, `ARM-WEE 15.0 mm`, `FRM-ENC front 135.0 mm / right 170.0 mm` (0 deviations) | MET |
| Deck mount & mass (`ICD-01` §1.4, `R05`) | Type P (`L1–L2 ≥ 150 mm`, `≤ 4 × M6`), `≤ 0.80 kg` | `L1 G(25,7)` + `L2 G(31,10)` (**`167.71 mm` span**), `4 × M6` flush outside pockets, 3× `Ø18 mm` Z pads; **`626.4 g` unloaded / `676.4 g` loaded** | MET |
| `ARM-INT` + `PRS-T4N` reachability (`R06`) | All 17 targets (`≥ 30 mm` wall clr, `≥ 15°` joint margin) | **17/17 PASS**: **`151.8–192.0 mm` wall clr**, **`31.2–31.6°` joint margin** (pick Z + `+30 mm` approach) | MET |
| ESD / PE grounding (`R07`, IEC 61010-1 cl. 6.5.2) | `≤ 0.100 Ω` PE bond, ESD-dissipative clips | **`0.0217 Ω`** (`4.6×` margin) through 3 bare 6061 Type P pads; ESD-PETG-CF (`10⁶–10⁹ Ω/sq`) clips & shim | MET |
| CAD mesh hygiene & `SW-ORC` strict twin | GLB `< 200 KB` / `< 5k` faces, `0` collisions | **`FDR-TRY.glb` 113.8 KB (`4,468 faces`)**, `0` BRep hits, `test_twin` 10/10 + `e2e-smoke` + `tv1` PASS (hash `784aa9df13cab6fb`) | MET |
| Unit BOM cost vs allocation (`cost-allocations.md`) | `≤ $15.00` (`$8.00` target-scaled) | **`$14.40`** (`$0.60` under; MV lever **`$4.40`**) | MET |
| Carvera Air rev-1 milling time (1 part no., P13) | Carvera-first, 0 FR4 on Carvera | **`6.68 h`** (`6.7 h` rounded; `TRY-PLT` 6061-T6, 2 setups) | MET |

## 2. Design review questions (for PM decision)

| # | Topic | Question / Trade-off | Recommendation | PM decision |
|---|---|---|---|---|
| Q1 | Base plate footprint (`175 × 130 mm` at `x 625–800, y 165–295`) vs placeholder (`160 × 130 mm` at `x 640–800`) | Extending `15 mm` in `-X` puts `L1` `G(25,7)` and `L2` `G(31,10)` on exact 25 mm grid holes with **`167.71 mm ≥ 150 mm`** Type P span while keeping `20.0 mm` to `CTS-SPN`, `15.0 mm` to `FDR-TAP`, `30.0 mm` to `FDR-UPC`, `15.0 mm` to `ARM-WEE`, and `135/170 mm` to `FRM-ENC` (0 deviations). | Approve `175 × 130 × 12 mm` Carvera-milled 6061-T6 `TRY-PLT` at bench `[712.5, 230.0, 186.18]`. | **Approved (2026-12-17, PM):** `TRY-PLT` (`175 × 130 × 12 mm`) at bench `[712.5, 230.0, 186.18]` with `167.71 mm` Type P span and 0 wall deviations. |
| Q2 | Bay 3 Gel-Pak sizing (`54.8 × 54.8 mm` + removable `1.6 mm` L-shim `TRY-SHM`) | Standard 2-inch Gel-Pak `GP-2`/`AD-2` boxes are `54.0 × 54.0 mm` (larger than `50.8 × 50.8 mm` waffle packs / Gel-Trays). A `54.8 × 54.8 mm` pocket with snap-in ESD-PETG-CF `TRY-SHM` supports both formats with zero extra plate area. | Approve `54.8 × 54.8 mm` Bay 3 + removable `1.6 mm` ESD-PETG-CF L-shim (`TRY-SHM`). | **Approved (2026-12-17, PM):** `54.8 × 54.8 mm` Bay 3 + removable `1.6 mm` ESD-PETG-CF L-shim (`TRY-SHM`), covering both Gel-Pak `GP-2`/`AD-2` and 2-in waffle packs with zero extra footprint. |
| Q3 | Fiducial inlay (`Ø1.50 mm` black-oxide dowel in bright machined 6061 ring) | Press-fit black-oxide dowels milled in the same Carvera setup as the pocket datum walls give `±0.019 mm` registration over `160.56 mm` baseline, high `SW-VIS` contrast, and zero adhesive drift or extra PCB cost. | Approve flush `Ø1.50 mm` black-oxide steel dowels at `F1 (-75, +53)` and `F2 (+68, -20)` (`Fu`). | **Approved (2026-12-17, PM):** Flush `Ø1.50 mm` black-oxide dowel fiducials milled in the same Carvera setup as pocket datum walls (`±0.019 mm` registration). |
| Q4 | MV cost-down levers (`$14.40` rev-1 vs `$8.00` target-scaled) | Rev-1 BOM is `$14.40` (`$0.60` under `$15.00` allocation) assuming bought `6061` offcut (`$8.00`) and standalone hardware kit (`$5.00`). | Approve rev-1 BOM `$14.40 ≤ $15.00` and carry `ORD-017` deck remnant (`-$8.00`) + shared hardware pack (`-$2.00`) → `$4.40` into the MV cost-down study. | **Approved (2026-12-17, PM):** Rev-1 BOM `$14.40 ≤ $15.00` allocation; carry `ORD-017` deck remnant (`-$8.00`) + shared hardware pack (`-$2.00`) → `$4.40` into MV cost-down study. |

## 3. Pre-review checklist & findings

| # | Finding / Check | Severity | Resolution |
|---|---|---|---|
| 1 | Placeholder `FDR-TRY` envelope (`160 × 130 mm` at `x 640–800`) could not place `L1`/`L2` on 25 mm grid holes `≥ 150 mm` apart with `≥ 12 mm` edge distance | Low | Extended plate `15 mm` in `-X` (`175 × 130 mm`, `x 625–800`), giving `L1–L2 = 167.71 mm` (`≥ 150 mm`), `20.0 mm` clearance to `CTS-SPN`, and `30.0 mm` to `FDR-UPC` (Q1). |
| 2 | `test_twin.py::test_geometry_sources` asserted `src["FDR-TRY"] == "envelope"` | Low | Updated `test_twin.py` line 18 to `assert src["FDR-TAP"] == "glb" and src["FDR-TRY"] == "glb" and src["FDR-UPC"] == "envelope"`; `test_twin` 10/10 + `e2e-smoke` + `tv1` PASS with `FDR-TRY.glb` (`113.8 KB`, `4,468 faces`) and `transits.json` hash `784aa9df13cab6fb`. |
| 3 | Carvera-first & no-FR4 compliance (`AGENTS.md` §3b) | Info | Verified: `TRY-PLT` (6061-T6) on `mill-carvera` (`6.68 h`, `unit_cost_usd = 0.00` with stock in `TRY-STK`); `TRY-CLP` & `TRY-SHM` on `print-ad5m` (ESD-PETG-CF); zero FR4/fiberglass. |
