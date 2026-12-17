# FDR-TAP · Tape feeders — Design Review

Plane: [MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/) (FDR-TAP).
Gate: `03-review` (human / PM gate — **passed** by PM under owner delegation, `raybello`, 2026-12-17).
Submitted by: `agent:gemini-fdr-tap`, 2026-12-17.
Reviewed design: [design.md](../02-design/design.md), [bom.csv](../02-design/bom.csv), [tap_calcs_output.txt](../02-design/calcs/tap_calcs_output.txt), [tap_cad_output.txt](../02-design/cad/tap_cad_output.txt).

## 1. Pre-review summary (key verified numbers)

| Metric | Target | Design value | Status |
|---|---|---|---|
| 6-lane modular configuration (`FDR-TAP-R01`) | `4 × 8 mm` + `2 × 12 mm` (SOIC-8), common rail | `4 × 8 mm` (`26 mm`) + `2 × 12 mm` (`30 mm`) at `42 mm` uniform bay pitch (`≥ 12 mm` finger gap) | MET |
| Deck footprint & height (`ICD-01` §1.3) | `x 620–1000, y 0–300`, `z ≤ 150 mm` | `x 645–925` (`280 mm`), `y 60–150` (`90 mm`), `z = 97.0 mm` (`53 mm` height margin) | MET |
| Station & enclosure clearances (`ICD-01` §1.5) | `≥ 20 mm` CTS, `≥ 30 mm` walls, `≥ 10 mm` TRY, `≥ 20 mm` UPC | `CTS-SPN 40.0 mm`, `FRM-ENC front 30.0 mm / right 45.0 mm` (0 deviations), `FDR-TRY 15.0 mm`, `FDR-UPC 30.0 mm` | MET |
| Pick-pocket repeatability RSS (3σ, `R02`) | `≤ ±0.10 mm` (vs `±0.15 mm` 0402 window) | **`±0.082 mm` Y / `±0.072 mm` X** (`±0.109 mm` 2D; 32-slot optical ring = `2.00 mm/slot`) | MET |
| Peel force & N20 torque SF (`1.0 N` worst peel) | `≥ 3.0×` | **`6.40×` rated / `19.21×` stall** (`23.43 mN·m` req vs `150/450 mN·m` N20 `1:298`) | MET |
| Feed cycle time (`2 / 4 / 8 mm` pitch) | `≤ 500 ms` (well inside `SW-ORC` `2.0 s` slot) | **`74.1 ms` / `118.8 ms` / `208.0 ms`** | MET |
| `ARM-INT` + `PRS-T4N` reachability (all 6 lanes) | `≥ 30 mm` wall clr, `≥ 15°` joint margin | **`53.7–99.3 mm` wall clr**, **`27.7–35.9°` joint margin** across all 6 pick + approach poses | MET |
| RS-485 bus & Modbus RTU (`ICD-06` §6.6, `R03`) | `115 200 Bd`, addr `1–6`, `≤ 20 ms` `FW-IO` timeout | **`2.89 ms`** transaction (`6.9×` margin); bay-pinned `ADDR0..2`; matches `FW-IO` `sim_hal.cpp` | MET |
| Electrical & ESD (`DR-10`, `DR-11`, IEC 61010-1) | `≤ 24 V` SELV, PE `≤ 0.1 Ω`, no `< 500 nm` light | **`12 V DC`** (`1.08 W` idle / `2.52 W` active / `6.48 W` stall, `2 A` PTC), PE-bonded 6061 rail, `940 nm` IR | MET |
| Total bank mass (`ICD-01` §1.3 FDR `≤ 6.0 kg`) | `≤ 2.50 kg` | **`1,397.5 g` (`1.398 kg`)** | MET |
| CAD mesh hygiene & `SW-ORC` strict twin | GLB `< 350 KB` / `< 12k` faces, `0` collisions | **`FDR-TAP.glb` 143 KB (`5,808 faces`)**, `0` BRep hits, `test_twin` 10/10 PASS (hash `b6ec0295543bea39`) | MET |
| Unit BOM cost vs allocation (`cost-allocations.md`) | `≤ $130.00` (`$68` target-scaled) | **`$127.00`** (`$3.00` under; MV lever `~$72.20`) | MET |
| Carvera Air rev-1 milling time (3 part nos., P12) | Carvera-first, 0 FR4 on Carvera | **`9.06 h`** (`9.1 h` rounded; `TAP-BUS`/`TAP-PCB` strictly on `jlcpcb`) | MET |

## 2. Design review questions (for PM decision)

| # | Topic | Question / Trade-off | Recommendation | PM decision |
|---|---|---|---|---|
| Q1 | Carvera-milled 6061-T6 rail (`TAP-RAIL`) vs printed rail (`FDR-TAP-R01`) | `plan.md` `R01` originally said "common printed rail", whereas `AGENTS.md` §3b prefers Carvera-milled 6061 for rev 1, and `ICD-01` §1.4 requires Ø8 H7 Type P datum bores + PE ESD bonding (`≤ 0.1 Ω`). `TAP-RAIL` (`280 × 90 × 10 mm`) fits the Carvera bed in one piece (`5.74 h`) and keeps total BOM `$127 ≤ $130`. | Approve Carvera-milled 6061-T6 `TAP-RAIL` with printed ESD-PETG-CF modular cartridges (`TAP-HSG8`/`TAP-HSG12`). | **Approved (2026-12-17, PM):** `280 × 90 × 10 mm` 6061-T6 `TAP-RAIL` with Ø8 H7 Type P bores and PE ESD bonding, paired with printed ESD-PETG-CF modular cartridges (`TAP-HSG8`/`TAP-HSG12`). |
| Q2 | Cut-tape strips / Ø100 mini-reels inside `150 mm` FDR height cap | Standard 7-inch (`Ø178 mm`) reels exceed the `150 mm` `ICD-01` §1.3 height limit. Front-loaded `150–300 mm` cut-tape strips (35–150 parts/lane, covering 10 consecutive TV-1 runs) + optional front-hung `Ø100 mm` mini-reels keep `z_max = 97.0 mm` (`53 mm` margin) and preserve `≥ 30 mm` front-door clearance. | Approve cut-tape strip / Ø100 mini-reel baseline for rev 1 (`z_max = 97.0 mm`). | **Approved (2026-12-17, PM):** Front-loaded `150–300 mm` cut-tape strips + optional front-hung `Ø100 mm` mini-reels (`z_max = 97.0 mm`, `≥ 30 mm` front-door clearance). |
| Q3 | 32-slot optical index ring on 16T POM sprocket for 2 mm (0402) pitch | EIA-481 0402 tape has 2.0 mm pocket pitch but 4.0 mm sprocket holes. A 32-slot optical ring integrated into `TAP-SPR` (`2.00 mm/slot`, read by `940 nm` `TCST2103`) + active H-bridge braking delivers `±0.082 mm` RSS repeatability (`≤ ±0.10 mm` R02) with zero motor-side encoder needed. | Approve 32-slot `TAP-SPR` optical index ring + `940 nm` `TCST2103` (`DR-11` compliant). | **Approved (2026-12-17, PM):** `2.00 mm/slot` 32-slot optical ring on 16T POM sprocket with `940 nm` `TCST2103` (`DR-11` compliant) + active H-bridge braking. |
| Q4 | MV cost-down levers (`$127.00` rev-1 vs `$68` target-scaled) | Rev-1 BOM is `$127.00` (`$3.00` under `$130` allocation) with per-lane `STM32G030` + RS-485 pogo modularity (`$33` + `$14` bus). | Keep modular per-lane RS-485 architecture for rev 1 (`$127 ≤ $130`); carry shared 6-channel rail PCB + bulk N20 + deck remnant (`~$72.20`) into the MV cost-down study. | **Approved (2026-12-17, PM):** Keep modular per-lane RS-485 architecture for rev 1 (`$127 ≤ $130` allocation) and carry shared 6-channel rail PCB + bulk N20 + deck remnant (`~$72.20`) into the MV cost-down study. |

## 3. Pre-review checklist & findings

| # | Finding / Check | Severity | Resolution |
|---|---|---|---|
| 1 | Placeholder `FDR-TAP` envelope (`x 640–958, y 42–150`) sat only `12 mm` from `FRM-ENC` front/right inner faces | Medium | Resolved in `02-design`: sized `TAP-RAIL` to `280 × 90 mm` at bench `[785, 105]` (`x 645–925, y 60–150`), giving **`30.0 mm` front** and **`45.0 mm` right** clearance (`0` enclosure wall deviations) AND single-piece Carvera Air machinability (`280 ≤ 300 mm`). |
| 2 | `test_twin.py::test_geometry_sources` asserted `src["FDR-TAP"] == "envelope"` | Low | Updated `test_twin.py` line 18 to `assert src["FDR-TAP"] == "glb" and src["FDR-TRY"] == "envelope"`; `test_twin.py` passes **10/10** with `FDR-TAP.glb` (`143 KB`, `5,808 faces`). |
| 3 | Carvera-first & no-FR4 compliance (`AGENTS.md` §3b) | Info | Verified: `TAP-RAIL` (6061), `TAP-SPR` (POM), and `TAP-PEEL` (6061) on `mill-carvera` (`9.06 h`, `unit_cost_usd = 0.00` with stock in `TAP-STK`); `TAP-BUS` & `TAP-PCB` strictly on `jlcpcb`; `TAP-HSG8`/`TAP-HSG12`/`TAP-SPOOL` on `print-ad5m`. |
