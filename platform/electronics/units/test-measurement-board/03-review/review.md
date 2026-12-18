# ELC-TMB · Test and measurement board — Design Review (Stage 03)

Plane: [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) (ELC-TMB). Gate: M4 (visual mock-up freeze MV).
Package prepared by: `agent:gemini-elc-tmb`, 2026-12-17.
Reviewer: **Project Manager (under owner delegation)**, 2026-12-17 (`03-review/GATE.md` passed).

## 1. Summary of reviewed design package

* **Requirements (`01-requirements/requirements.md`):** `ELC-TMB-R01`…`R04` (`plan.md` v1.2, `SYS-009` / `G-06`) + derived `R05`…`R14` traced to `ICD-01`/`02`/`05`/`06`/`07`, `PRS-T2P`, `PRS-DCK`, `ELC-PWR`, `SW-ORC` `devices/tmb.py`, `ADR-0018`, `ADR-0024` (`MCORE-257`), and IEC/UL 61010-1. Gate `01-requirements` passed (`0` violations).
* **Electrical & Analog (`02-design/calcs/tmb_calcs_output.txt`):**
  * **SMU-lite:** `±10.000 V` (`DAC80501` `0.3052 mV/LSB`, uncalibrated `±0.054 %`), 4 current ranges (`1 µA / 100 µA / 10 mA / 100 mA`), `+3.15 V` headroom on `±15 V` rails, hardware current clamp `116.0 mA ≤ 120 mA`.
  * **4-wire Kelvin R (`0.1 Ω–10 MΩ`):** `0.122 %–0.240 %` worst-case total error (`4×–8×` margin inside `±1.0 %`) with offset-compensated `±I` reversal and `AD7124-8` `20 SPS` 50/60 Hz rejection.
  * **High-R isolation (`100 MΩ–1 GΩ` @ `10 V`):** `0.406 %` at `100 MΩ`, **`2.065 %`** at `1 GΩ` (`4.8×` margin inside `±10.0 %`).
  * **Leakage budget @ `10 V`:** `ELC-TMB` **`0.1805 nA` WC** (`0.0175 nA` typ) vs `0.30 nA` budget (`1.66×` margin); total system incl. `PRS-T2P` **`0.1837 nA` WC** (`0.0178 nA` typ) vs `0.50 nA` `SYS-009` limit (`2.72×` margin).
  * **Power, thermal & PE:** `2.31 W` nominal / `4.06 W` worst-case on `24 V` (`0.199 A` max @ `20.4 V`, `1.0 A T` limited-energy fuse), **`+7.45 K`** rise → **`42.5 °C`** at `35 °C` ambient (`≤ 45 °C` target, `≤ 60 °C` `DR-06`), PE bond **`0.0179 Ω`** (`5.6×` margin inside `≤ 0.100 Ω`).
* **Mechanical, CAD & Under-deck Placement (`02-design/cad/tmb_cad_output.txt`):**
  * Replaces the **final `"no CAD"` placeholder** in `00-program/layout/placements.yaml` (`29/30` in-cell units now real CAD; `0` warnings for `ELC-TMB`).
  * `184 × 140 × 44.35 mm`, `818.2 g` (`0.818 kg`), bench `position: [555.0, 55.0, 0.0]`, `0.000000 mm³` internal BRep interference.
  * Under-deck clearances post-`MCORE-257`: `18.0 mm` to `ELC-IOB`, `33.0 mm` to `ELC-MCB`, `63.25 mm` to `ELC-PWR`, `15.0 mm` to `FRM-BAS` leg 1, `95.45 mm` below `FRM-BAS` grid, `45.0 mm` to `FRM-ENC` skirt, `365.0 mm` to `WET-EXH` waste cabinet, `553.76 mm` to `AIR` zone, `1.34 m` harness route to Top-Left `PRS` pass-through `(320, 500)`.
  * Lean GLB export: `ELC-TMB.glb` = **`82.9 KB`**, **`2,552 faces`** (`< 200 KB`, `< 6,000 faces`); `SW-ORC` `test_twin.py` passes `10/10`.
* **Manufacturing & Cost (`02-design/bom.csv`):**
  * Zero fiberglass/FR4 on Carvera (`TMB-PCB` / `TMB-PCBA` strictly `jlcpcb`); `TMB-BAS` 6061-T6 on `mill-carvera` (`1` setup, **`0.52 h`**, P9 M4 queue); `TMB-COV` 5052-H32 bent U-cover on `sendcutsend`.
  * Unit BOM **`$234.50`** (`$234` rounded in `cost-allocations.md`) vs **`$200.00`** allocation (`+$34.50` / +17.3 %; `$105.00` target-scaled).

## 2. Design Review Questions (for PM decision to pass 03-review)

| # | Topic | Question / Trade-off | Recommendation | PM Decision |
|---|---|---|---|---|
| **Q1** | Cost vs `$200` allocation (`+$34.50`) & reed-relay sourcing | 70 × DigiKey `HE3621A0510` (`$1.45/ea = $101.50`) puts BOM at `$234.50` vs `$200.00` allocation (`$105.00` target-scaled). | Approve rev-1 baseline at `$234.50`; qualify bulk LCSC/Standex `1 TΩ` SIP-4 reed relays (`$0.75–$0.95/ea`, saving `$35–$49` → `$185.50–$199.50`) in `04-build`; defer 32-relay Row-A/Row-B matrix reduction (`~$128`) to rev-2 MV cost-down. | **Approved (2026-12-17, PM under owner cost delegation):** rev-1 baseline approved at `$234.50` (`+$34.50`); carry bulk LCSC/Standex reed relays (`$185.50–$199.50`) and rev-2 32-relay matrix (`~$128`) into MV cost-down study. |
| **Q2** | `ELC-PWR` `24 V` power feed tap (`PS3`) | `ELC-TMB` draws `2.31 W` nom / `4.06 W` max (`0.20 A`) from unswitched `24 V` `PS3` (`60 W` headroom), but `pwr_params.py` has no dedicated TMB fuse yet. | Assign dedicated `2 A ATO` fuse `F49` on `ELC-PWR` `PS3` (or share `F42` spare terminal; `ELC-TMB` has its own on-board `1.0 A T` limited-energy fuse); log `PGM-REQ` / `ELC-PWR` intake. | **Approved (2026-12-17, PM):** assign dedicated `2 A ATO` fuse `F49` on `ELC-PWR` `PS3` (with `ELC-TMB` on-board `1.0 A T` limited-energy fuse; note for `ELC-PWR`/`PGM-REQ`). |
| **Q3** | `1.5 m` shielded probe harness (`ELC-TMB` ↔ `PRS-DCK`) | 20-core shielded PTFE/FEP twisted-pair bundle with flanking `GUARD_A`/`GUARD_B` (`~$12`, `≤ 20 pA` guarded leakage) vs 20× micro-coax (`~$60`, bulky). | Keep 20-core shielded PTFE/FEP harness with active-guard flanking pairs; verify `< 0.50 nA` system leakage at `10 V` on first article in `05-verification`. | **Approved (2026-12-17, PM):** keep 20-core shielded PTFE/FEP harness with flanking `GUARD_A`/`GUARD_B` pairs; verify `< 0.50 nA` system leakage @ `10 V` in `05-verification`. |
| **Q4** | Faraday cover route (`TMB-COV`) | `sendcutsend` 1.5 mm `5052-H32` bent U-cover (`$16`) gives solid continuous metal shielding & easy `≤ 0.1 Ω` PE bonding vs `print-ad5m` ESD-PETG-CF + copper tape (`$4`). | Keep `5052-H32` `sendcutsend` U-cover for rev-1 EMI immunity next to `ELC-PWR`/`ELC-IOB` (board brings up uncovered on `TMB-BAS`). | **Approved (2026-12-17, PM):** keep `1.5 mm` `5052-H32` `TMB-COV` (`$16`) for EMI immunity and `≤ 0.1 Ω` PE bonding next to `ELC-PWR`/`ELC-IOB`. |

## 3. Agent pre-review checklist

| Check | Result |
|---|---|
| `tools/gate_check.py ELC-TMB` | PASS (`0` violations) |
| Full `tools/gate_check.py` | PASS (`0` violations) |
| `tools/assemble_cell.py` | PASS (`29/30` CAD, `0` warnings for `ELC-TMB`, `0` placeholders remaining) |
| `SW-ORC` `pytest tests/test_twin.py` | PASS (`10/10`) |
| `tools/build_docs.py` (`mkdocs build --strict`) | PASS |
| Zero fiberglass/FR4 on Carvera (`AGENTS.md §3b`) | PASS (`TMB-PCB`/`TMB-PCBA` strictly `jlcpcb`) |
| `03-review/GATE.md` signed by `raybello` (PM under owner delegation) | PASS (2026-12-17) |
