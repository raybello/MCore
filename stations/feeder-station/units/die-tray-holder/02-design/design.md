# FDR-TRY · Die / waffle tray holder — Design

Plane: [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) (FDR-TRY). Gate: M4 (visual mock-up freeze MV).
Author: `agent:gemini-fdr-try`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`FDR-TRY-R01`…`FDR-TRY-R07`).
Shared parameters: [try_params.py](calcs/try_params.py).
Calculations: [try_calcs.py](calcs/try_calcs.py) → [try_calcs_output.txt](calcs/try_calcs_output.txt) (section letters in brackets, e.g. `[A]`).
Parametric CAD & BRep checks: [try_cad.py](cad/try_cad.py) → [try_cad_output.txt](cad/try_cad_output.txt) `[CAD]`.

## 1. Concept & coordinate frames

`FDR-TRY` is a **passive 3-bay kinematic die-tray and Gel-Pak holder** milled in one piece from **6061-T6 aluminium (`TRY-PLT`, `175 × 130 × 12 mm`)** on the Carvera Air (`mill-carvera`), mounted in the Feeder (`FDR`) station zone (`x 620–1000, y 0–300`). It simultaneously holds **2 × 2-inch (`50.8 × 50.8 mm`) waffle packs** (Bays 1 & 2) and **1 × 2-inch Gel-Pak (`GP-2` / `AD-2`, `54.0 × 54.0 mm` open base)** (Bay 3, configurable to `50.8 × 50.8 mm` via a removable `1.6 mm` ESD-PETG-CF L-shim `TRY-SHM`).

Each bay registers its tray against **two orthogonal finish-milled datum walls** (with `R1.6 mm` dogbone corner reliefs for 1/8-inch Carvera tooling) and holds it seated with a **low-profile compliant ESD-PETG-CF spring clip (`TRY-CLP`)** applying `3.79 N` diagonal corner preload while keeping its top at `z = 15.5 mm` above the deck (`≤ 2.5 mm` above the waffle pack top, `≤ 0.4 mm` above the Gel-Pak rim). Two flush-mounted **Ø1.50 mm matte black-oxide vision fiducials** (`F1`, `F2`) milled in the same Carvera setup as the pocket datum walls provide a `160.56 mm` diagonal baseline for `SW-VIS` affine tray registration.

* **Local export frame `Fu`** (ADR-0018): origin at the base-plate centre on the deck top surface = bench **`[712.5, 230.0, 186.18]`**, `rotation: [0, 0, 0]`, `+X` right, `+Y` back, `+Z` up.
* **Deck footprint:** **`x = 625.0..800.0 mm`** (`175.0 mm` wide `≤ 300 mm` Carvera X), **`y = 165.0..295.0 mm`** (`130.0 mm` deep `≤ 200 mm` Carvera Y), **`z_deck = 0.0..15.45 mm`** (`bench z = 186.18..201.63 mm`, `134.5 mm` below the `150 mm` `ICD-01` §1.3 FDR height cap).
* **3-bay layout in `Fu` / deck coordinates:**
  * **Bay 1 (Waffle Pack #1):** `Fu X=[-63.0, -11.4], Y=[+5.0, +56.6]` (`51.6 × 51.6 mm`, floor `z = 9.0 mm`, die pick `z = 11.0 mm`, deck centre `(675.3, 260.8)`). Datum walls `-X / +Y`.
  * **Bay 2 (Waffle Pack #2):** `Fu X=[+11.4, +63.0], Y=[+5.0, +56.6]` (`51.6 × 51.6 mm`, floor `z = 9.0 mm`, die pick `z = 11.0 mm`, deck centre `(749.7, 260.8)`). Datum walls `+X / +Y`.
  * **Bay 3 (Gel-Pak `GP-2` / `AD-2`):** `Fu X=[-63.0, -8.2], Y=[-58.8, -4.0]` (`54.8 × 54.8 mm`, floor `z = 7.5 mm`, die pick `z = 11.5 mm`, deck centre `(676.9, 198.6)`). Datum walls `-X / -Y`; snap-in `1.6 mm` `TRY-SHM` converts to `51.6 × 51.6 mm`.

```
 Top view (XY, local frame Fu, mm; +Y = back toward ARM-WEE/PRS, -Y = front toward FDR-TAP)
  y_Fu=+65 (y_D=295)
   ┌──────────────────────────────────────────────────────────────┐
   │ (●) F1 (-75,+53)                                             │
   │  ○ M6#1  ┌───────────────┐  ○ M6#2  ┌───────────────┐  ⊂⊃ L2 │
   │  (-75,   │     BAY 1     │ (0,+32.5)│     BAY 2     │ (+75,  │
   │   +32.5) │ 2-in Waffle 1 │          │ 2-in Waffle 2 │  +32.5)│
   │          │  50.8 x 50.8  │ [CLP-1]  │  50.8 x 50.8  │        │
   │          └───────────────┘          └───────────────┘        │
   │                                       [CLP-2]                │
   │          ┌────────────────┐                                  │
   │          │     BAY 3      │ [CLP-3]               (●) F2     │
   │  ◎ L1    │ 2-in Gel-Pak   │                      (+68,-20)   │
   │  (-75,   │  54.0 x 54.0   │      ○ M6#3            ○ M6#4    │
   │   -42.5) │ (+ L-shim opt) │     (+25,-42.5)       (+75,-42.5)│
   │          └────────────────┘                                  │
   └──────────────────────────────────────────────────────────────┘
  y_Fu=-65 (y_D=165)                                          x_Fu=+87.5 (x_D=800)
  x_Fu=-87.5 (x_D=625)
```

### Visuals
* [fdr_try_iso.png](img/fdr_try_iso.png) — Multi-view assembly render of `FDR-TRY` with 2× 2-inch waffle packs + 1× open Gel-Pak seated, compliant ESD-PETG-CF clips, and vision fiducials.
* [fdr_try_top_datums.png](img/fdr_try_top_datums.png) — Top, isometric, and underside views of Carvera-milled `TRY-PLT` showing milled datum pockets, dogbone corner reliefs, fiducial bores, flush M6 counterbores, and underside Type P Z pads.
* [fdr_try_fdr_zone.png](img/fdr_try_fdr_zone.png) — `FDR-TRY` mounted in the FDR zone showing clearances to `FDR-TAP` (`15.0 mm`), `FDR-UPC` (`30.0 mm`), `CTS-SPN` (`20.0 mm`), `ARM-WEE` (`15.0 mm`), and `FRM-ENC` (`135 / 170 mm`).
* [fdr_try_cell_context.png](img/fdr_try_cell_context.png) — Full cell context (`tools/assemble_cell.py`) with `FDR-TRY` real CAD in the FDR zone.

## 2. Requirement-by-requirement verification

### FDR-TRY-R01 Tray capacity & pocket datum repeatability — meets (I, A; T in 05) `[A, B, CAD]`
* Simultaneously seats **2 × 2-inch (`50.8 × 50.8 mm`) waffle packs** (Bays 1–2, `3.0 mm` pocket depth, top `z = 13.0 mm`) and **1 × 2-inch Gel-Pak (`GP-2`/`AD-2`, `54.0 × 54.0 mm` open base)** (Bay 3, `4.5 mm` pocket depth, rim `z = 15.1 mm`, gel die pick `z = 11.5 mm`; removable `1.6 mm` ESD-PETG-CF `TRY-SHM` converts Bay 3 to `50.8 × 50.8 mm`).
* **Repeatability RSS (3σ) `[B]`:** Carvera milled datum wall accuracy (`±0.015 mm`) + tray edge seating against datum stop (`±0.050 mm`) + `5 °C` differential thermal drift (`±0.011 mm`) + `ICD-01` Type P `Ø8 H7/g6` deck re-seat (`±0.015 mm`) → **`±0.055 mm` per axis (`±0.078 mm` 2D radial)** — well inside the `±0.100 mm` requirement and `±0.150 mm` bare-die pick window.

### FDR-TRY-R02 Precision vision fiducials & `SW-VIS` registration — meets (I, A) `[B]`
* Two flush-mounted `Ø1.50 mm` matte black-oxide hardened steel dowel inlays (`TRY-FID-F1`, `TRY-FID-F2`) press-fit into `Ø4.0 mm` bright machined 6061-T6 surrounds at **`Fu (-75.0, +53.0)`** (`deck (637.5, 283.0)`) and **`Fu (+68.0, -20.0)`** (`deck (780.5, 210.0)`).
* **Baseline:** **`160.56 mm`** (`≥ 110 mm`). Combined with `±0.015 mm` `SW-VIS` sub-pixel centroiding (`0.132 mrad` → `±0.011 mm` at `85 mm` worst-case lever) and `±0.005 mm` same-setup Carvera fiducial-to-datum repeatability → **`±0.019 mm` (3σ) registration error** (`≤ ±0.030 mm`). Purely passive (`DR-11` compliant).

### FDR-TRY-R03 Tray retention & operator access — meets (A; D in 05) `[C]`
* Three low-profile compliant ESD-PETG-CF spring clips (`TRY-CLP`, cantilever `L = 18.0 mm, b = 6.0 mm, h = 1.6 mm`, `E = 4.5 GPa`, `k = 4.74 N/mm`) preloaded `0.80 mm` diagonally at `45°` apply **`3.79 N` diagonal seating force** (`2.68 N` per datum wall):
  * **`12.6×` SF** against `0.30 N` `PRS-T4N` nozzle touch/drag;
  * **`7.6×` SF** (`≥ 5.0×`) against `0.50 N` Gel-Pak membrane peel pull;
  * Peak bending stress `26.7 MPa` nominal (**`2.06×` SF** vs `55 MPa` yield) and `46.7 MPa` at `1.4 mm` operator swap push-back (`1.18×` SF).
* Clip top stays at **`z = 15.5 mm`** (`+2.5 mm` above waffle packs, `+0.4 mm` above Gel-Pak rim — `≤ +3.5 mm`), keeping Juki 503/504/505 nozzles clear of every outer die pocket and allowing single-hand tray swap in `< 10 s` through the front door (`FRM-ENC-R06`).

### FDR-TRY-R04 Envelope, layout & strict-twin clearances — meets (A, I) `[A, CAD]`
Exact BRep bounding box: bench **`X = [625.00, 800.00], Y = [165.00, 295.00], Z = [186.18, 201.63] mm`**:
* `CTS-SPN` Layout E (`max x = 605.0`): **`20.0 mm`** (`≥ 20 mm`).
* `FDR-TAP` (`max y = 150.0`): **`15.0 mm`** (`≥ 10 mm`).
* `FDR-UPC` (`min x = 830.0`): **`30.0 mm`** (`≥ 20 mm`).
* `ARM-WEE` parked (`min y = 310.0`): **`15.0 mm`** (`≥ 15 mm`, plus `FDR-TRY` top `15.5 mm` sits below `ARM-WEE` `z_deck = 30..201 mm`).
* `FRM-ENC` front door (`y = 30.0`) / right wall (`x = 970.0`): **`135.0 mm` / `170.0 mm`** (`≥ 30 mm`, zero wall deviations).
* Height above deck: **`15.45 mm`** (`134.5 mm` margin below `150 mm` `ICD-01` §1.3 cap).
* Pairwise BRep hits: **`0`**; `FDR-TRY.glb` = **`113.8 KB` (`4,468 faces`)** (`< 200 KB`, `< 5,000 faces`); `SW-ORC` strict twin (`test_twin` 10/10, `e2e-smoke`, `tv1`) passes with **0 collisions** on updated `transits.json` hash `784aa9df13cab6fb`.

### FDR-TRY-R05 Deck mounting, mass & serviceability — meets (I, A) `[A, CAD]`
* `ICD-01` §1.4 **Type P** kinematic mount on exact 25 mm grid holes: `L1` Ø8 H7 hole at `G(25, 7) = (637.5, 187.5)`, `L2` Ø8 H7 slot along `26.57°` at `G(31, 10) = (787.5, 262.5)` (**`167.71 mm` span** `≥ 150 mm`), `4 × M6` flush-counterbored SHCS clamps at `G(25,10)`, `G(28,10)`, `G(29,7)`, `G(31,7)` (all outside the 3 pockets with `≥ 5.9 mm` solid aluminum wall, accessible without removing trays), and 3 coplanar Ø18 mm Z pads (`1.0 mm` proud) enclosing the tray centroid.
* Fully passive (zero harness); exact mass `[CAD]`: **`626.4 g` unloaded** / **`676.4 g` loaded with 3 trays** (`≤ 800 g`, within `6.0 kg` FDR zone budget alongside `FDR-TAP` `1.398 kg`).

### FDR-TRY-R06 `ARM-INT` + `PRS-T4N` reachability — meets by analysis (D in 05) `[D]`
Exact B601-DM IK (200 mm riser) carrying `PRS-T4N` (`98.0 mm` radial nozzle tip offset, `49.5 mm` below interface T) verified across all **17 targets** (4 outer die corners inset `5 mm` + bay centre for all 3 bays, plus both fiducials `F1`, `F2`) at both pick Z and `+30 mm` vertical approach:
* **17/17 PASS** with **`151.8–192.0 mm`** arm-link clearance to `FRM-ENC` inner walls (`≥ 30 mm`, `ARM-INT-R02`) and **`31.2–31.6°`** joint soft-limit margin (`≥ 15°`).

### FDR-TRY-R07 Fabrication routes, ESD grounding & cost — meets (I, A; T in 05) `[E, F]`
* `mill-carvera`: `TRY-PLT` (6061-T6, `175 × 130 × 12 mm`, zero FR4/fiberglass on Carvera).
* `print-ad5m`: `TRY-CLP` (×3) & `TRY-SHM` (×1) in ESD-dissipative PETG-CF (`10⁶–10⁹ Ω/sq`, ANSI/ESD S20.20).
* `cots`: `TRY-STK` (6061-T6 plate offcut) & `TRY-HDW` (A2 metric fasteners `DR-09`, Type P pins, black-oxide fiducial dowels).
* **ESD / PE bonding `[E]`:** Bare 6061-T6 plate (`0.007 mΩ`) + 3 parallel bolted Type P contact pads (`1.67 mΩ`) + `FRM-BAS` deck PE path (`20.0 mΩ`) = **`0.0217 Ω`** (`4.6×` margin inside `≤ 0.100 Ω`, IEC/UL 61010-1 cl. 6.5.2).

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

One part number routes to `mill-carvera`, fitting well inside the `300 × 200 × 130 mm` Carvera Air bed. `TRY-CLP` and `TRY-SHM` stay on `print-ad5m` per the `plan.md` §5.1 cost rule (compliant springs, not in metrology loop, not hot, not wetted).

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `TRY-PLT` (×1) | 6061-T6, `178 × 133 × 13.5` | 2 setups (top pockets/dogbones/fiducials/M3 taps, bottom 3× Type P Z pads), re-registered on `L1`/`L2` (`DR-08`) | `L1`/`L2` Ø8 H7: drill undersize + hand-ream; `Ø1.50` fiducials drilled/reamed in same setup as datum walls (`±0.005 mm` repeat); 3 Z pads face-skimmed coplanar `≤ 0.05 mm` | 6.68 h |

*(Total `FDR-TRY` Carvera time = **6.68 h** (`6.7 h` rounded in `carvera_rev1.py`, P13 M4 queue).)*

## 4. Cost against allocation (AGENTS.md §4a)

* **Unit BOM cost:** **`$14.40`** (`bom.csv`, 5 lines, 0 unpriced) vs **allocation `$15.00`** (`00-program/bom/cost-allocations.md`, target-scaled `$8.00`) — **`$0.60` under allocation**.
* **Price basis of lines:**
  * `TRY-STK` (`6061-T6` `180 × 135 × 12.7 mm` offcut plate, covers `TRY-PLT` with `unit_cost_usd = 0.00`): **`$8.00`** (`56 %`, ASSUMPTION offcut class).
  * `TRY-HDW` (2× `Ø8 g6` Type P pins, 4× `M6×16` SHCS, 3× `M3×8` SHCS, 2× `Ø1.5×6` black-oxide fiducial dowels): **`$5.00`** (`35 %`, ESTIMATE).
  * `TRY-CLP` (×3 ESD-PETG-CF clips, `$0.90`) + `TRY-SHM` (×1 ESD-PETG-CF L-shim, `$0.50`): **`$1.40`** (`10 %`).
* **MV cost-down levers (open question Q4):** Milling `TRY-PLT` from an `ORD-017` `6061` deck remnant (`-$8.00`) and sourcing fasteners/dowels from the shared cell A2 pack (`-$2.00`) lowers MV BOM to **`$4.40`** (`$3.60` below the `$8.00` target-scaled allocation).

## 5. Open design questions (for 03-review)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | Base plate footprint (`175 × 130 mm` at `x 625–800, y 165–295`) vs placeholder (`160 × 130 mm` at `x 640–800`) | Extending `15 mm` in `-X` puts `L1` `G(25,7)` and `L2` `G(31,10)` on exact 25 mm grid holes with **`167.71 mm ≥ 150 mm`** Type P span while keeping `20.0 mm` to `CTS-SPN`, `15.0 mm` to `FDR-TAP`, `30.0 mm` to `FDR-UPC`, `15.0 mm` to `ARM-WEE`, and `135/170 mm` to `FRM-ENC` (0 deviations). | Approve `175 × 130 × 12 mm` Carvera-milled 6061-T6 `TRY-PLT` at bench `[712.5, 230.0, 186.18]`. |
| Q2 | Bay 3 Gel-Pak sizing (`54.8 × 54.8 mm` + removable `1.6 mm` L-shim `TRY-SHM`) | Standard 2-inch Gel-Pak `GP-2`/`AD-2` boxes are `54.0 × 54.0 mm` (larger than `50.8 × 50.8 mm` waffle packs / Gel-Trays). A `54.8 × 54.8 mm` pocket with snap-in ESD-PETG-CF `TRY-SHM` supports both formats with zero extra plate area. | Approve `54.8 × 54.8 mm` Bay 3 + removable `1.6 mm` ESD-PETG-CF L-shim (`TRY-SHM`). |
| Q3 | Fiducial inlay (`Ø1.50 mm` black-oxide dowel in bright machined 6061 ring) | Press-fit black-oxide dowels milled in the same Carvera setup as the pocket datum walls give `±0.019 mm` registration over `160.56 mm` baseline, high `SW-VIS` contrast, and zero adhesive drift or extra PCB cost. | Approve flush `Ø1.50 mm` black-oxide steel dowels at `F1 (-75, +53)` and `F2 (+68, -20)` (`Fu`). |
| Q4 | MV cost-down levers (`$14.40` rev-1 vs `$8.00` target-scaled) | Rev-1 BOM is `$14.40` (`$0.60` under `$15.00` allocation) assuming bought `6061` offcut (`$8.00`) and standalone hardware kit (`$5.00`). | Approve rev-1 BOM `$14.40 ≤ $15.00` and carry `ORD-017` deck remnant (`-$8.00`) + shared hardware pack (`-$2.00`) → `$4.40` into the MV cost-down study. |
