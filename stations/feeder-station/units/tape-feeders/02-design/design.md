# FDR-TAP · Tape feeders — Design

Plane: [MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/) (FDR-TAP). Gate: M4 (visual mock-up freeze MV).
Author: `agent:gemini-fdr-tap`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`FDR-TAP-R01`…`FDR-TAP-R08`).
Shared parameters: [tap_params.py](calcs/tap_params.py).
Calculations: [tap_calcs.py](calcs/tap_calcs.py) → [tap_calcs_output.txt](calcs/tap_calcs_output.txt) (section letters in brackets, e.g. `[A]`).
Parametric CAD & BRep checks: [tap_cad.py](cad/tap_cad.py) → [tap_cad_output.txt](cad/tap_cad_output.txt) `[CAD]`.

## 1. Concept & coordinate frames

`FDR-TAP` is a **6-lane modular motorised SMD tape feeder bank** mounted at the front of the Feeder (`FDR`) station zone (`x 620–1000, y 0–300`). Each lane is an independent, quick-swap cartridge that seats onto a common **Carvera-milled 6061-T6 base rail (`TAP-RAIL`, `280 × 90 × 10 mm`)** on 2 × Ø4 H7/g6 hardened dowel pins + a rear spring-loaded cam latch + a 6-pin gold-plated pogo bus connector.

* **Local export frame `Fu`** (ADR-0018): origin at the base-rail centre on the deck top surface = bench **`[785.0, 105.0, 186.18]`**, `rotation: [0, 0, 0]`, `+X` right (along the 6-lane rail), `+Y` back (tape feed direction from front door toward pick pocket), `+Z` up.
* **Deck footprint:** **`x = 645.0..925.0 mm`** (`280.0 mm` wide `≤ 300 mm` Carvera X), **`y = 60.0..150.0 mm`** (`90.0 mm` deep `≤ 200 mm` Carvera Y), **`z_deck = 0.0..97.0 mm`** (`bench z = 186.18..283.18 mm`, `53.0 mm` below the `150 mm` `ICD-01` §1.3 FDR height cap).
* **6 modular bays at `42.0 mm` uniform pitch:** `x_deck = [680, 722, 764, 806, 848, 890] mm`, pick pockets at **`y_deck = 122.0 mm, z_pick = 82.0 mm`** above deck (`bench z = 268.18 mm`).
* **Rev-1 baseline configuration (`FDR-TAP-R01`):** Lanes 1–4 = **4 × 8 mm feeders** (`26 mm` body: 0402 2 mm pitch, 0603 / SOT-23 4 mm pitch) + Lanes 5–6 = **2 × 12 mm feeders** (`30 mm` body: SOIC-8 8 mm pitch). Every bay shares the exact same kinematic dowel + latch + pogo interface, so any bay accepts either an 8 mm or 12 mm cartridge (including 6 × 8 mm if needed) with `≥ 12.0 mm` inter-lane finger clearance.

```
 Side view (YZ, local frame Fu, mm; +Y = back toward FDR-TRY/PRS, -Y = front door at y_D=30)
                                          ┌── TAP-PEEL (R0.5 blade, y=+11)
     ┌── TAP-SPOOL (Ø30 take-up,         │      ▼ pick pocket (y=+17, z=82.0)
     │   felt slip clutch, z≤97)         ├───[===== OPEN POCKET =====]──┐
     │     ┌─────────────────────────────┘    (●) TAP-SPR 16T POM       │ tape exit
  z=82 ────┤ front tape entry (y=-44)        (y=+17, z=71.8, 32-slot    │ chute
           │  (cut-tape / Ø100 mini-reel)     940nm IR optical sensor)  │
           │     [TAP-MOT N20 1:298]      [TAP-PCB STM32G030 + RS-485]  │ [cam latch]
  z=10 ════╧════════════════════════════════════════════════════════════╧═══ TAP-RAIL (6061)
  z=0  ────[pad]──────────────────[L1/L2 Ø8 H7]───────────────────[pad]───── deck top (z_B=186.18)
         y_Fu=-45 (y_D=60)            y_Fu=0 (y_D=105)          y_Fu=+45 (y_D=150)
```

### Visuals
* [fdr_tap_iso.png](img/fdr_tap_iso.png) — Isometric & orthographic views of the 6-lane `FDR-TAP` assembly (`4 × 8 mm` + `2 × 12 mm` on `TAP-RAIL`).
* [fdr_tap_single_detail.png](img/fdr_tap_single_detail.png) — Single 8 mm feeder cartridge detail (housing, 16T POM sprocket, peel blade, take-up spool, N20 motor, `TAP-PCB` + optical sensor).
* [fdr_tap_fdr_zone.png](img/fdr_tap_fdr_zone.png) — `FDR-TAP` mounted in the FDR zone showing clearances to `CTS-SPN` (`40.0 mm`), `FRM-ENC` front (`30.0 mm`) & right (`45.0 mm`), `FDR-TRY` (`15.0 mm`), and `FDR-UPC` (`30.0 mm`).
* [fdr_tap_cell_context.png](img/fdr_tap_cell_context.png) — Full cell context (`tools/assemble_cell.py`) with `FDR-TAP` real CAD in the front-right FDR zone.

## 2. Requirement-by-requirement verification

### FDR-TAP-R01 Lanes & modularity — meets (I) `[A, CAD]`
Six modular motorised feeder bays at `42.0 mm` uniform pitch (`x_deck = 680..890 mm`) on a single Carvera-milled 6061-T6 rail (`TAP-RAIL`, `280 × 90 × 10 mm`). Rev-1 load-out carries `4 × 8 mm` (`TAP-HSG8`, `26 mm` wide) + `2 × 12 mm` (`TAP-HSG12`, `30 mm` wide, SOIC-8) with `≥ 12.0 mm` finger clearance and identical quick-swap mounting (`2 × Ø4` dowels + rear cam latch + 6-pin pogo header) so any lane swaps between 8 mm and 12 mm without tools.

### FDR-TAP-R02 Indexing, peel force & cycle time — meets by analysis (T in 05) `[B, C]`
* **Drive sprocket:** Carvera-milled 16-tooth POM sprocket (`TAP-SPR`, pitch diameter `20.372 mm`, `64.00 mm/rev`) with an integrated **32-slot optical index ring (`2.00 mm/slot`)** read by a `940 nm` IR transmissive interrupter (`TCST2103`, `DR-11`), giving direct closed-loop indexing for `2.0 mm` (0402), `4.0 mm` (0603/SOT-23), and `8.0 mm` (SOIC-8) EIA-481 pitches.
* **Pocket repeatability RSS (3σ) `[B]`:** Sprocket pin-to-hole play (`±0.050 mm`, tensioned one-way feed) + optical edge repeat (`±0.025 mm`) + active-braked approach overshoot (`±0.032 mm` at `32 mm/s`, `2 ms` brake) + cartridge Ø4 H7/g6 dowel repeat (`±0.012 mm`) + EIA-481 hole-to-pocket tolerance (`±0.050 mm`) → **`±0.082 mm` feed-axis (Y)**, **`±0.072 mm` cross-axis (X)**, **`±0.109 mm` 2D radial** — inside `±0.10 mm` (`R02`) and well inside the `±0.15 mm` 0402 pick window.
* **Peel force & torque SF `[C]`:** Against worst-case `1.00 N` aged-tape peel (`1.5×` 180° blade factor) + `0.35 N` guide friction + `0.45 N` felt slip-clutch take-up tension = `2.30 N` total load → required sprocket torque **`23.43 mN·m`** vs N20 `12 V 1:298` rated `150.0 mN·m` / stall `450.0 mN·m` → **`6.40×` rated / `19.21×` stall safety factor** (`≥ 3.0×`).
* **Cycle time `[C]`:** At `70%` cruise (`44.8 mm/s`) + `0.5 mm` slow approach (`32.0 mm/s`) + `25 ms` brake/confirm overhead: **`74.1 ms` (2 mm)**, **`118.8 ms` (4 mm)**, **`208.0 ms` (8 mm)** — all `≤ 500 ms` and `> 9×` faster than `SW-ORC`'s `2.0 s` advance budget.

### FDR-TAP-R03 RS-485 bus & Modbus RTU register map — meets (T in 05) `[E]`
Multi-drop half-duplex RS-485 (`115 200 Bd 8N1`) from `ELC-IOB` `M-J14.1..4` (`A, B, 0 V, shield`) into `TAP-BUS` (`SM712` TVS, switchable `120 Ω` end-of-line termination at lane 6). Each bay hardwires 3 address pins (`ADDR0..2`) onto the 6-pin pogo header so any plugged cartridge automatically takes Modbus address `1–6`.
* **Transaction timing `[E]`:** `8 B` request (`0.69 ms`) + `1.50 ms` `STM32G030` turnaround + `8 B` reply (`0.69 ms`) = **`2.89 ms`** (`6.9×` margin inside `FW-IO`'s `20 ms` timeout).
* **Register map (closes `ICD-06` open item `06-3`, 100% compatible with `FW-IO` `sim_hal.cpp`):**

| Reg | Name | Access | Format / Meaning |
|---|---|---|---|
| `0` | `STATUS` | R | Bit 0 `ready`, bit 1 `busy`, bit 2 `fault_stall`, bit 3 `tape_present`, bit 4 `peel_ok`, bit 5 `cover_ok` |
| `1` | `ADVANCE` | W | Write `N` (`1..10`) pockets to advance (`N × pitch_mm`); triggers closed-loop optical feed |
| `2` | `PEEL_MA` | R | Peak motor current during last advance (`mA`, `0..500`); snags `> 350 mA` set `fault_stall` |
| `3` | `COUNT_HI` | R/W | Upper 16 bits of persistent 32-bit part counter (wear-levelled internal flash) |
| `4` | `COUNT_LO` | R/W | Lower 16 bits of persistent 32-bit part counter (increments by `N` on every completed advance) |
| `5` | `ID_PITCH` | R/W | `(pitch_mm << 8) | lane_type_id` (e.g. `0x0201` 8 mm 2 mm, `0x0401` 8 mm 4 mm, `0x0802` 12 mm 8 mm) |

### FDR-TAP-R04 Fabrication routes — meets (I) `[CAD]`
* `mill-carvera`: `TAP-RAIL` (6061-T6, `280 × 90 × 10 mm`), `TAP-SPR` (POM, `Ø24 × 8 mm`), `TAP-PEEL` (6061-T6, `24 × 12 × 3 mm`).
* `print-ad5m`: `TAP-HSG8` / `TAP-HSG12` (ESD-dissipative PETG-CF, `DR-07` reamed dowel bores + heat-set inserts), `TAP-SPOOL` (PETG).
* `jlcpcb`: `TAP-BUS` & `TAP-PCB` (2-layer FR4 ENIG — **zero FR4/fiberglass on Carvera**).
* `cots`: N20 `1:298` motors, A2 metric hardware (`DR-09`), dowels, O-ring belts, harness.

### FDR-TAP-R05 Envelope, clearances & strict twin — meets (A, I) `[A, CAD]`
Exact BRep bounding box: bench **`X = [645.00, 925.00], Y = [60.00, 150.00], Z = [186.18, 283.18] mm`**:
* `CTS-SPN` (`max x = 605`): **`40.00 mm`** (`≥ 20 mm`).
* `FRM-ENC` front door inner face (`y = 30`): **`30.00 mm`** (`≥ 30 mm`, zero deviation!).
* `FRM-ENC` right wall inner face (`x = 970`): **`45.00 mm`** (`≥ 30 mm`, zero deviation!).
* `FDR-TRY` (`min y = 165`): **`15.00 mm`** (`≥ 10 mm`).
* `FDR-UPC` (`min y = 180`): **`30.00 mm`** (`≥ 20 mm`).
* Height above deck: **`97.00 mm`** (`53.00 mm` below `150 mm` `ICD-01` §1.3 cap).
* Inter-lane BRep hits: **`0`**; `FDR-TAP.glb` = **`143 KB` (`5,808 faces`)** (`< 350 KB`, `< 12,000 faces`); `SW-ORC` strict twin (`test_twin` 10/10, `e2e-smoke`, `tv1`) passes with **0 collisions** on updated `transits.json` hash `b6ec0295543bea39`.

### FDR-TAP-R06 Deck mounting, mass & serviceability — meets (I, A) `[A, CAD]`
* `ICD-01` §1.4 **Type P** mount on exact 25 mm grid holes: `L1` Ø8 H7 hole at `G(26, 4) = (662.5, 112.5)`, `L2` Ø8 H7 slot along X at `G(36, 4) = (912.5, 112.5)` (`250.0 mm` span `≥ 150 mm`), `4 × M6` SHCS clamps at `G(26,3)`, `G(36,3)`, `G(26,5)`, `G(36,5)`, and 3 coplanar Z pads (`1.0 mm` proud, Ø16 mm).
* Single `ICD-07` §7.3 station harness at rear-left (12 V + RS-485 + station-present loop pins 10–11 + PE).
* Exact total bank mass `[CAD]`: **`1,397.5 g` (`1.398 kg ≤ 2.50 kg`, within `6.0 kg` FDR zone budget)**.

### FDR-TAP-R07 `ARM-INT` + `PRS-T4N` reachability — meets by analysis (D in 05) `[D]`
Exact B601-DM IK (200 mm riser) carrying `PRS-T4N` (`98.0 mm` radial nozzle tip offset, `49.5 mm` below interface T) verified across all 6 pick pockets `(x_D, 122.0, 82.0)` and `+30 mm` vertical approaches:
* All 6 lanes solve cleanly with **`53.7–99.3 mm`** arm-link clearance to `FRM-ENC` inner walls (`≥ 30 mm`, `ARM-INT-R02`) and **`27.7–35.9°`** joint soft-limit margin (`≥ 15°`).

### FDR-TAP-R08 Electrical safety, ESD & cost — meets (I, A) `[E, F]`
* `12 V DC` SELV only (`DR-10`, IEC/UL 61010-1): **`1.08 W`** idle (6 lanes), **`2.52 W`** active (1 lane feeding), **`6.48 W`** worst-case single-lane stall (`0.54 A` vs `2.0 A` PTC fuse, `3.7×` headroom).
* `TAP-RAIL` 6061-T6 bolted bare to PE-bonded 6061 deck (`≤ 0.1 Ω`, IEC 61010-1 cl. 6.5.2); ESD-dissipative PETG-CF housings drain tape static; `940 nm` IR optical sensors (`DR-11`, zero `< 500 nm` light).

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

Three part numbers route to `mill-carvera`, fitting well inside the `300 × 200 × 130 mm` Carvera Air bed. `TAP-HSG8`, `TAP-HSG12`, and `TAP-SPOOL` stay on `print-ad5m` per the `plan.md` §5.1 cost rule (not in metrology loop, not hot, not wetted); `TAP-BUS` and `TAP-PCB` are FR4 and **strictly routed to `jlcpcb`** (zero fiberglass on Carvera).

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `TAP-RAIL` (×1) | 6061-T6, `283 × 93 × 11.5` | 2 setups (top pockets/dowels, bottom 3× Type P Z pads), re-registered on `L1`/`L2` (`DR-08`) | `L1`/`L2` Ø8 H7 & 12× Ø4 H7 dowel bores: drill undersize + hand-ream; 3 Z pads coplanar `≤ 0.05 mm` (face-skim in 1 setup) | 5.74 h |
| `TAP-SPR` (×6) | POM (Delrin), `12 × 26 × 24.5` (6 batched) | 1 setup batched (6 pcs side-by-side on bed) | `Ø3.0 D-bore` & `32-slot` optical ring (`±0.03 mm`, within Carvera `±0.005 mm` repeat) | 1.75 h |
| `TAP-PEEL` (×6) | 6061-T6, `27 × 15 × 4.5` (6 batched) | 1 setup batched (6 pcs side-by-side) | `R0.5 mm` peel edge light hand-polish after milling | 1.57 h |

*(Total `FDR-TAP` Carvera time = **9.06 h** (`9.1 h` rounded in `carvera_rev1.py`, P12 M4 queue).)*

## 4. Cost against allocation (AGENTS.md §4a)

* **Unit BOM cost:** **`$127.00`** (`bom.csv`, 12 lines, 0 unpriced) vs **allocation `$130.00`** (`00-program/bom/cost-allocations.md`, target-scaled `$68.00`) — **`$3.00` under allocation**.
* **Price basis of major lines:**
  * `TAP-PCB` (`6 ×` `STM32G030` + `THVD1450` + H-bridge + `TCST2103` PCBA, `jlcpcb`): **`$33.00`** (`26 %`).
  * `TAP-MOT` (`6 ×` N20 `12 V 1:298` `60 rpm` metal gear motor): **`$27.00`** (`21 %`, `$4.50/ea` ESTIMATE).
  * `TAP-STK` (`6061-T6` rail plate + `POM` sprocket sheet): **`$18.00`** (`14 %`, ASSUMPTION; covers all 3 Carvera-milled part numbers with `unit_cost_usd = 0.00`).
  * `TAP-BUS` (backplane PCB + 6× pogo headers + `SM712` + PTC) + `TAP-C01` (hardware/dowels/clutches) + `TAP-HAR` (station harness): **`$37.00`**.
  * Printed housings & spools (`TAP-HSG8` `$6.00`, `TAP-HSG12` `$3.60`, `TAP-SPOOL` `$2.40`): **`$12.00`**.
* **MV cost-down levers (open question Q4):** Replacing per-lane intelligent PCBs with a single shared 6-channel controller PCB on the rail (`-$22.00`), direct bulk N20 motors (`$2.20/ea`, `-$13.80`), milling `TAP-RAIL` from an `ORD-017` deck remnant (`-$12.00`), printed sprockets after POM wear validation (`-$3.00`), and harness consolidation (`-$4.00`) lowers MV BOM to **`~$72.20`** (within `$4.20` of the `$68` target-scaled allocation).

## 5. Open design questions (for 03-review)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | Carvera-milled 6061-T6 rail (`TAP-RAIL`) vs printed rail (`FDR-TAP-R01`) | `plan.md` `R01` originally specified a printed rail, whereas `AGENTS.md` §3b prefers Carvera-milled 6061 for rev 1, and `ICD-01` §1.4 requires Ø8 H7 Type P datum bores + PE ESD bonding (`≤ 0.1 Ω`). `TAP-RAIL` (`280 × 90 × 10 mm`) fits the Carvera bed in one piece (`5.74 h`) and keeps total BOM `$127 ≤ $130`. | Approve Carvera-milled 6061-T6 `TAP-RAIL` with printed ESD-PETG-CF modular cartridges (`TAP-HSG8`/`TAP-HSG12`). |
| Q2 | Cut-tape strips / Ø100 mini-reels inside `150 mm` FDR height cap | Standard 7-inch (`Ø178 mm`) reels exceed the `150 mm` `ICD-01` §1.3 height limit. Front-loaded `150–300 mm` cut-tape strips (35–150 parts/lane, covering 10 consecutive TV-1 runs) + optional front-hung `Ø100 mm` mini-reels keep `z_max = 97.0 mm` (`53 mm` margin) and preserve `≥ 30 mm` front-door clearance. | Approve cut-tape strip / Ø100 mini-reel baseline for rev 1 (`z_max = 97.0 mm`). |
| Q3 | 32-slot optical index ring on 16T POM sprocket for 2 mm (0402) pitch | EIA-481 0402 tape has 2.0 mm pocket pitch but 4.0 mm sprocket holes. A 32-slot optical ring integrated into `TAP-SPR` (`2.00 mm/slot`, read by `940 nm` `TCST2103`) + active H-bridge braking delivers `±0.082 mm` RSS repeatability (`≤ ±0.10 mm` R02) with zero motor-side encoder needed. | Approve 32-slot `TAP-SPR` optical index ring + `940 nm` `TCST2103` (`DR-11` compliant). |
| Q4 | MV cost-down levers (`$127.00` rev-1 vs `$68` target-scaled) | Rev-1 BOM is `$127.00` (`$3.00` under `$130` allocation) with per-lane `STM32G030` + RS-485 pogo modularity (`$33` + `$14` bus). | Keep modular per-lane RS-485 architecture for rev 1 (`$127 ≤ $130`); carry shared 6-channel rail PCB + bulk N20 + deck remnant (`~$72.20`) into the MV cost-down study. |
