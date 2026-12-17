# PRS-T4N · Placement nozzle tool (vacuum + theta) — Design Review

Plane: [MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/) (PRS-T4N).
Gate: `03-review` (human / PM gate — **passed** by PM under owner delegation, `raybello`, 2026-12-17).
Submitted by: `agent:gemini-prs-t4n`, 2026-12-17.
Reviewed design: [design.md](../02-design/design.md), [bom.csv](../02-design/bom.csv), [t4n_calcs_output.txt](../02-design/calcs/t4n_calcs_output.txt), [t4n_cad_output.txt](../02-design/cad/t4n_cad_output.txt).

## 1. Pre-review summary (key verified numbers)

| Metric | Target | Design value | Status |
|---|---|---|---|
| Operational mass (incl. NEMA 8, `MT6835`, `ATC-TP`, `RCK-M05`, Juki nozzle) | ≤ 250 g (≤ 600 g w/ master) | **238.51 g** (588.5 g w/ master) | MET (`11.5 g` margin) |
| Operational CG (`Fm`) | `y_Fm ≤ 65 mm` | `(+0.95, +52.97, -4.51) mm` | MET (`12.0 mm` margin) |
| Nozzle offset from `OA` | `22.0 ± 0.5 mm` toward `−Y` | **`22.00 mm`** (`Fz (0, -22.0, 0)`) | MET |
| Vacuum pick force SF at `2 g` (`-60 kPa` tip) | `≥ 5×` (0402 / SOIC-8 / bare die) | **`640.5×` / `10.8×` / `52.8×`** | MET |
| Part-present sense (`S4`, `Ø0.40` orifice, `0.55 mL`) | `≤ 50 ms`, `≥ 30 kPa` margin | **`46.9 ms`** (`35.0–65.9 kPa` margin) | MET |
| Blow-off release (`V5` → `+14 kPa` self-capped) | `≤ 50 ms`, gentle on die | **`11.3 ms`** (`3τ`), `1.76–7.04 mN` | MET |
| θ resolution / accuracy / torque SF (`180°` in `0.25 s`) | `≤ 0.01°` / `±0.05°` / margin | **`0.000172°`** / **`±0.0350°`** / **`7.9×` dyn** | MET |
| Z-spring compliance & Hall contact (`DRV5032FB`) | `3–5 mm`, `0.1–1.0 N`, `≤ 0.4 mm` trip | **`4.0 mm`**, **`0.25–0.97 N`**, **`0.30 mm` trip** (`311×` Si die SF) | MET |
| Dock unloading margin (`PRS-DCK` rev B, `1 N` + `1 bar`) | `≥ 3.0×` | **`4.56×`** exact (`4.79×` ICD-02 ratio, `R_min = 5.53 N`) | MET |
| `PRS-OPT` objective clearance (docked / `+4.5 mm` lift) | `≥ 2.0 mm` | **`6.50 mm` / `2.00 mm`** (`8.00 mm` Y motor; `0` BRep hits) | MET |
| `OPT-BODY` / `DCK-BAR` / `ARM-RCK` slot 4 clearance | `0` collisions | **`3.0 mm Y / 3.94 mm Z` / `1.20 mm` / `0` BRep hits** | MET |
| `SW-ORC` strict twin (`test_twin`, `e2e-smoke`, `tv1`) | `0` collisions, GLB `< 350 KB` / `< 12k` faces | **`10/10` + E2E PASS**; `PRS-T4N.glb` **287 KB** (11,852 faces) | MET |
| Unit BOM cost vs allocation (`cost-allocations.md`) | `≤ $175.00` (`$92` target-scaled) | **`$174.56`** (`$0.44` under; MV lever `~$97` / `~$88`) | MET |
| Carvera Air rev-1 milling time (4 × 6061 parts, P11) | Carvera-first, 0 FR4 on Carvera | **`7.77 h`** (`7.8 h` rounded; `T4N-PAD12`/`T4N-ENC` on `jlcpcb`) | MET |

## 2. Design review questions (for PM decision)

| # | Topic | Question / Trade-off | Recommendation | PM decision |
|---|---|---|---|---|
| Q1 | `θ_CS`-multiplexed Hall Z-contact sense on `SIG3` (`MISO`) | All 12 pins of `ICD-02` §2.4 are assigned. Gating `DRV5032FB` (`B_op = 6.9 mT`, `0.30 mm` trip) onto `SIG3` via `74LVC1G126` (`OE = θ_CS`) adds `$1.10` and zero new pins, keeping MT6835 SPI clean (`θ_CS = LOW`) while letting `MCB-B` poll contact between SPI frames (`θ_CS = HIGH`). | Approve `DRV5032FB` + `74LVC1G126` mux on `SIG3` (zero `ICD-02` pinout change; document in `FW-MOT` T13). | **Approved (2026-12-17, PM):** `DRV5032FB` + `74LVC1G126` mux on `SIG3` (zero `ICD-02` pinout change; note for `FW-MOT` T13). |
| Q2 | Passive 3-check-valve vacuum hand-off & series `V5` on `U2` (`PRS-T3D` Q1) | `CV1`/`CV2`/`CV3` (`10 kPa` cracking) enable zero-drop vacuum transfer during `ARM-ATC` → `PRS-DCK` hand-off and self-cap `V5` blow-off to `+14 kPa(g)` (protecting bare die/0402). At the stationary PRS utility block, `U1` stays 100 % dedicated to `V4` (`PRS-T4N`), and `V5` (3/2 NC) chains in series with `PRS-T3D`'s `V2`/`V3` on `U2` (`V3 → V2 → V5 → U2`) with fail-safe atmospheric vent. | Approve passive `CV1`–`CV3` manifold on `PRS-T4N` and series `V3 → V2 → V5 → U2` on the PRS utility block (closes `MCORE-30` Q1). | **Approved (2026-12-17, PM):** Passive `CV1`–`CV3` manifold on `PRS-T4N` with `+14 kPa` self-capped blow-off, `U1` 100 % dedicated to `V4`, and series `V3 → V2 → V5 → U2` on PRS utility block (closes `MCORE-30` Q1). |
| Q3 | 1:1 GT2-offset hollow-shaft NEMA 8 (clearing `PRS-OPT` objective) | A coaxial `20 × 20 × 28 mm` NEMA 8 at `y = -22.0 mm` collides with the committed `Ø34 mm` `PRS-OPT` objective (`y = -17.0, z ≥ 34.0`) by `5 × 10 mm`. Offsetting the hollow-shaft NEMA 8 + `MT6835` above `T4N-BPL` (`y = -35.0 mm`) with a 1:1 Gates GT2 belt keeps the nozzle spindle `≤ z = 27.5 mm` (`6.5 mm` docked / `2.0 mm` lifted clearance) and holds `±0.035°` RSS θ accuracy (`≤ ±0.05°`) with direct motor-shaft commutation (`FW-MOT` D4). | Approve 1:1 GT2-offset hollow-shaft NEMA 8 architecture (`0` BRep collisions vs `PRS-OPT`, `PRS-DCK`, `ARM-RCK`). | **Approved (2026-12-17, PM):** 1:1 GT2-offset hollow-shaft NEMA 8 cleanly resolves `PRS-OPT` objective collision (`6.5/2.0 mm` Z, `8.0 mm` Y clear, `±0.035°` RSS θ accuracy, `0` BRep collisions). |
| Q4 | MV cost-down levers (`$174.56` rev-1 vs `$92` target-scaled) | Rev-1 BOM is `$174.56` (`$0.44` under `$175` allocation), carrying hollow-shaft NEMA 8 (`$45.99`) and 3 × eBay Juki nozzles (`$38.07`). | Keep rev-1 baseline (`$174.56 ≤ $175.00`); qualify dual-shaft NEMA 8 (`$14.50`) + direct Juki nozzles (`$4.50/ea`) for MV cost-down to `~$97` (`~$88` with 2 baseline nozzles). | **Approved (2026-12-17, PM):** Keep `$174.56` rev-1 baseline (`≤ $175.00` allocation) and document dual-shaft NEMA 8 + direct Juki nozzle sourcing (`~$97` / `~$88`) for the MV cost-down study. |

## 3. Pre-review checklist & findings

| # | Finding / Check | Severity | Resolution |
|---|---|---|---|
| 1 | Coaxial NEMA 8 at `y = -22.0 mm` physically intersects `PRS-OPT` `Ø34 mm` objective (`y = -17.0, z ≥ 34.0`) | High | Resolved in `02-design`: mounted hollow-shaft NEMA 8 + `MT6835` above `T4N-BPL` at `y = -35.0 mm` (`8.0 mm` Y clear) driving hollow Juki spindle at `y = -22.0 mm` (`z ≤ 27.5 mm`, `6.5 / 2.0 mm` Z clear) via preloaded 1:1 Gates GT2 belt (`±0.035°` RSS). |
| 2 | `Ø0.30 mm` upstream restrictor + `2.2 mL` tube gave `333 ms` pick-confirm time (`> 50 ms` `R04`) | High | Resolved in `02-design`: switched to `Ø0.40 mm` upstream restrictor + low-dead-volume `0.55 mL` branch (`3 mm OD / 1.5 mm ID` PU) → **`46.9 ms`** pick-confirm and **`≥ 35.0 kPa`** discrimination across 503/504/505 nozzles. |
| 3 | `PRS-T4N.glb` mesh hygiene for `SW-ORC` twin CI speed | High | Resolved in `02-design`: modelled Juki nozzle/rotary union as lean stacked cylinders, belt as 16-face prism, and PU jumpers as 8-sided polygonal segments → **`PRS-T4N.glb = 287 KB` (`11,852` faces)** (`< 350 KB`, `< 12,000` faces). |
| 4 | Carvera-first & no-FR4 compliance (`AGENTS.md` §3b) | Info | Verified: 4 structural 6061-T6 parts (`T4N-BPL`, `T4N-ADB`, `T4N-ARM`, `T4N-MNT`) on `mill-carvera` (`7.77 h`, `unit_cost_usd = 0.00` with stock in `T4N-STK`), `T4N-PAD12` & `T4N-ENC` strictly on `jlcpcb`, `T4N-CAP` on `print-ad5m`. |
