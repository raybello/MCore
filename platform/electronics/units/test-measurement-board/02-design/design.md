# ELC-TMB · Test and measurement board — Design (Rev A)

Plane: [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) (ELC-TMB). Gate: M4 (design pulled forward for visual mock-up gate MV, owner decision 35).
Author: `agent:gemini-elc-tmb`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`ELC-TMB-R01`…`ELC-TMB-R14`).
Shared parameters: [tmb_params.py](calcs/tmb_params.py).
Calculations: [tmb_calcs.py](calcs/tmb_calcs.py) → [tmb_calcs_output.txt](calcs/tmb_calcs_output.txt) (sections `[A]`–`[G]`).
Parametric CAD & BRep checks: [tmb_cad.py](cad/tmb_cad.py) → [tmb_cad_output.txt](cad/tmb_cad_output.txt) `[CAD]`.
BOM: [bom.csv](bom.csv) (cost vs allocation in §4).

## 1. Concept & architecture

`ELC-TMB` is the cell's precision **SMU-lite + 16 × 4 low-leakage reed-relay matrix** that drives the `PRS-T2P` 16-needle cantilever probe card (`ICD-05` 2 × 8 DFT pad array) through the `PRS-DCK` 20-pin probe connector (`ICD-02 §2.4`). It performs 4-wire Kelvin resistance (`0.1 Ω–10 MΩ ±1 %`), 2-wire resistance & diode forward-voltage (`Vf`), and `10 V` high-resistance isolation (`10 MΩ–1 GΩ ±10 %`) tests under `SW-ORC` control (`ICD-06 §6.3`, `devices/tmb.py`).

```
  24 V (ELC-PWR PS3) ──[1A-T Fuse, P-FET, SMBJ33A]──┬──► Iso DC-DC +/-15 V ──► Low-Noise LDOs (+/-13.5..15 V)
                                                    └──► Iso DC-DC +5 V   ──► 70x Reed Coils + RP2350B Logic
  USB-CDC (Cell PC)  ──[ISOUSB111 2.5 kVrms]───────────► RP2350B MCU (ICD-06 §6.3 JSON-lines, 2 s watchdog)
                                                            │
      ┌─────────────────────────────────────────────────────┼───────────────────────────────┐
      ▼ SPI0 (16-bit)                                       ▼ SPI1 (24-bit)                 ▼ SPI2 (74HC595 + TPL7407L)
  [DAC80501 16-bit]                                   [AD7124-8 24-bit ADC]            [9x 74HC595 + Coil Drivers]
      │                                                 │              │                    │ (Hardware OE ← Watchdog)
      ▼                                                 │              │                    ▼
  [OPA192 + BD139/140 SMU Stage] ──[4x Shunts]──────────┘              │            [16x4 Reed Matrix (64x SIP-4)]
   +/-10 V, 116 mA HW clamp        10R/100R/10k/1M                     │             + 4x Self-Test Ref Relays
      │                                                                │             + 2x Col-8 Guard Relays
      ├──► FH, FL (Force buses) ───────────────────────────────────────┼────────────► 16 Needles (P1..P16)
      ├──► 2x OPA140 Unity-Gain Active Guard Drivers (|dV| <= 0.5 mV) ─┼────────────► GUARD_A, GUARD_B (+ P8/P16)
      └──► SH, SL (OPA140 JFET Sense Buffer, I_bias <= 10 pA) ─────────┘            ► 2x GND/SHIELD → PRS-T2P chassis
```

### Architecture choices
1. **Single 4-layer FR4 ENIG PCB (`TMB-PCB`, `170 × 124 × 1.6 mm`, `jlcpcb`):** Right half (`86 × 104 mm`) houses the `16 × 4` reed-relay matrix (`64 ×` SIP-4 relays, `21.5 × 6.5 mm` pitch) with continuous top/bottom/inner driven guard rings around every high-Z bus and relay pad (solder-mask relieved on high-Z guard islands to prevent flux/humidity leakage). Left half houses the RF-shielded SMU / `AD7124-8` / `OPA140` analog front-end (`TMB-SMU-SHIELD`), `6 ×` auxiliary relays (`4 ×` self-test + `2 ×` column-8 guard), isolated `±15 V` / `5 V` DC-DC modules, `ISOUSB111` USB isolator, and `RP2350B` MCU. Leaving a `12 mm` rear shelf on `TMB-BAS` keeps the M4 PE ground stud (`(22, 134)`) completely clear of the PCB.
2. **Faraday enclosure (`184 × 140 × 44.35 mm`):** Carvera-milled `6061-T6` base plate (`TMB-BAS`, 1/4 in, 1 setup) + SendCutSend `5052-H32` 1.5 mm bent U-cover (`TMB-COV`, open front/rear for connector access and natural convection), PE-bonded via an M4 stud at `0.018 Ω` (`≤ 0.10 Ω`).
3. **Under-deck placement (post-`MCORE-257`):** Bench `position: [555.0, 55.0, 0.0]` (`x = 555..739, y = 55..195, z = 0..44.35 mm`) — right in the front-center `ELC` bay between `ELC-IOB` (`18 mm` clear) and `ELC-MCB` (`33 mm` clear), completely out of `ELC-PWR`'s hot `+X` exhaust plume (`63 mm` clear) and `365 mm` clear of the `WET-EXH` under-deck waste cabinet.

### Visuals
* [tmb_iso_open.png](img/tmb_iso_open.png) — Isometric & orthographic views with Faraday cover removed showing the 64-relay `16 × 4` matrix, 6 aux relays, SMU RF/guard shield can, isolated DC-DCs, RP2350B + USB isolator, rear 20-pin probe port, front USB-B + 24 V terminals, and PE stud.
* [tmb_assembly.png](img/tmb_assembly.png) — Complete shielded assembly (`184 × 140 × 44.35 mm`, `818.2 g`) with `5052-H32` Faraday U-cover.
* [tmb_cell_context.png](img/tmb_cell_context.png) — Under-deck cell placement context post-`MCORE-257` showing clearances to `ELC-IOB`, `ELC-MCB`, `ELC-PWR`, `FRM-BAS`, `FRM-ENC`, and `WET-EXH`.

## 2. Requirement-by-requirement verification

### ELC-TMB-R01 Source-measure (SMU-lite) — meets by analysis (T in 05) `[A]`
* `DAC80501` (16-bit, `2.500 V` `2 ppm/°C` internal ref) + bipolar `OPA192` level-shifter drives `±10.000 V` at **`0.3052 mV/LSB`** (uncalibrated worst-case error `±5.43 mV = 0.054 %` at `10 V`; 1-point trim against `AD7124-8` brings it to `< 0.01 %`).
* Output stage (`OPA192` + `BD139/BD140` class-AB follower + `OPA2192` programmable compliance loop) operates from `±15.0 V` rails, giving **`+3.15 V` headroom** at `+10 V, 100 mA` (`11.85 V` required incl. `1.0 V` shunt, `0.15 V` relay, and `0.70 V` pass-stage drop).
* Four software-selectable current ranges (`1 µA`, `100 µA`, `10 mA`, `100 mA`) use `0.1 % / 25 ppm/°C` shunts (`1.00 MΩ`, `10.0 kΩ`, `100.0 Ω`, `10.0 Ω` → `1.000 V` full-scale each).
* Independent hardware Vbe current clamp caps output current at **`116.0 mA`** (`≤ 120 mA`), protecting `PRS-T2P` `Ø0.25 mm` tungsten needles and thin-film Au DUTs even under firmware hang.

### ELC-TMB-R02 Measurement accuracy — meets by analysis (T in 05) `[B]`
* `AD7124-8` 24-bit sigma-delta ADC at `20 SPS` (simultaneous 50/60 Hz rejection; `0.45 µV` RMS at `PGA = 1`, `0.10 µV` RMS at `PGA = 16`).
* **4-wire Kelvin R (`0.1 Ω–10 MΩ`):** Offset-compensated current-reversal (`+I / −I`) cancels reed-relay thermal EMF (`1–5 µV`) and op-amp `V_os`. Worst-case total error (shunt `0.1 %` + ADC gain `0.02 %` + INL `0.0015 %` + divider `0.1 %` where `V > 2.5 V` + `3σ` noise + worst-case leakage): **`0.122 %–0.240 %`** across all 9 decades (**`4×–8×` margin** inside `±1.0 %`).
* **High-R isolation (`10 MΩ–1 GΩ` at `10 V`):** Measured in 2-wire guarded mode (`SH` disconnected to halve open-relay count, `GUARD_A`/`GUARD_B` + column-8 `P8`/`P16` driven). Worst-case error is **`0.406 %`** at `100 MΩ` and **`2.065 %`** at `1 GΩ` (**`4.8×` margin** inside `±10.0 %` per `SYS-009` / `G-06`).
* **Diode `Vf` (`test/vf`):** Forces programmed forward current (`fi`, e.g. `1 mA`) and reads 4-wire `V_sense` directly via `AD7124-8` (`±0.15 %`).

### ELC-TMB-R03 Switching matrix & leakage — meets by analysis (T in 05) `[C]`
* `64 ×` SIP-4 reed relays (`Littelfuse HE3621A0510`, alt `Standex-Meder SIL05-1A72-71L` / `Coto 9007-05-00`, `5 V / 500 Ω` coil, `≤ 0.15 Ω` contact, `≥ 1 TΩ` min / `10 TΩ` typ insulation resistance) form a full `16 × 4` non-blocking matrix (`P1`–`P16` × `FH`, `FL`, `SH`, `SL`), plus `2 ×` relays switching column 8 (`P8`, `P16`) to `GUARD_A`/`GUARD_B` (`ICD-05 §5.3 R5`).
* **Leakage budget at `10 V` `[C]`:**
  * 15 open reed relays on `FH` bus (`SH` disconnected during `test/iso`): `0.1500 nA` WC (`1 TΩ` min) / `0.0150 nA` typ (`10 TΩ` typ).
  * `OPA140` JFET-input sense buffer bias: `0.0100 nA` WC (`10 pA` max) / `0.0005 nA` typ (`0.5 pA`).
  * Guarded 4-layer FR4 PCB (`|ΔV_guard| ≤ 0.50 mV`, 10× humid contamination): `0.0005 nA` WC / `0.00001 nA` typ.
  * 20-pin shielded connector & guarded harness: `0.0200 nA` WC / `0.0020 nA` typ.
  * **`ELC-TMB` subtotal:** **`0.1805 nA` WC** (`0.0175 nA` typ) vs `0.30 nA` budget (**`1.66×` margin**).
  * **Total system (`ELC-TMB` + `PRS-T2P` `0.0032 nA` contaminated):** **`0.1837 nA` WC** (`0.0178 nA` typ) vs `0.50 nA` `SYS-009` limit (**`2.72×` margin**).

### ELC-TMB-R04 Self-test — meets by design (T in 05) `[F]`
* `4 ×` on-board precision reference resistors (`10.0 Ω`, `10.0 kΩ`, `10.0 MΩ` `0.1 %`, and `100 MΩ` `0.5 %`) switch onto the `FH/FL/SH/SL` Kelvin buses via `4 ×` dedicated SIP-4 reed relays (`TMB-RLY-AUX`). Running `selftest/run` exercises all 4 current ranges, 4-wire Kelvin accuracy, and open-bus `10 V` leakage zero check daily without needing a wafer or docked probe card.

### ELC-TMB-R05 Probe-dock 20-pin interface & active guard — meets (I, A) `[C]`
* Rear metal-shell 20-pin probe connector (`TMB-CONN-PROBE`, DB25/Micro-D class carrying 16 needles `P1`–`P16` + `GUARD_A` + `GUARD_B` + `2 × GND/SHIELD`) mates via a `1.5 m` low-leakage PTFE/FEP shielded harness (`1.34 m` routed path `[G]`) to the `PRS-DCK` 20-pin spring-pin strip (`ICD-02 §2.4`).
* Two `OPA140` unity-gain buffers drive `GUARD_A` and `GUARD_B` to within `|ΔV_guard| ≤ 0.50 mV` of `FH`/`SH` (`4×` tighter than the `≤ 2.0 mV` `PRS-T2P-R04` requirement), guarding `P7/P15/P8/P16` all the way to the `T2P-PCB` needle pads.

### ELC-TMB-R06 Host protocol & MCU — meets by design (T in 05)
* `RP2350B` MCU (shared SDK/toolchain with `ELC-IOB` and `ELC-MCB`) communicates over `ISOUSB111`-isolated USB-CDC (`/dev/mcore/tmb`, unique serial).
* Implements 100 % of `ICD-06 §6.3` TMB JSON-lines and `SW-ORC` `devices/tmb.py`: `hello` (`{"fw":…,"schema":1,"device":"tmb","serial":…}`), `ping`, `smu/mode` (`fv|fi|off`), `smu/level`, `smu/compliance`, `smu/range` (`1uA|100uA|10mA|100mA`), `smu/measure` (`{"v":…,"i":…,"t_ms":…}`), `matrix/connect` (`needle 1..16`, `bus FH|FL|SH|SL|G`), `matrix/clear`, `test/r4w`, `test/r2w`, `test/iso`, `test/vf` (returning value + `pass` against `limits`), and `selftest/run`.
* Hardware window watchdog (`2.0 s` host silence) de-asserts `74HC595` `OE` and SMU enable, opening all 70 reed relays and forcing SMU `off`.

### ELC-TMB-R07 Power supply & protection — meets by analysis (T in 05) `[D]`
* Fed from `ELC-PWR` unswitched `24 V` control rail (`PS3`, `20.4–28.8 V`; `60 W` headroom remaining on `150 W` `PS3`).
* Input protection: `1.0 A T` 5×20 fuse (`≤ 3.47 A` IEC 61010-1 §9.4 limited-energy ceiling), P-FET reverse-polarity protection, `SMBJ33A` TVS.
* Power draw: **`2.31 W` nominal** (`0.096 A` @ `24 V`, 6 active relays + 20 mA test) / **`4.06 W` worst-case** (`0.199 A` @ `20.4 V`, 10 active relays + `100 mA` into `0 V` short).

### ELC-TMB-R08 Electrical safety, isolation & ESD — meets (A, I) `[A, D]`
* Strictly SELV (`±10 V` probe port, `24 V` DC input; IEC/UL 61010-1, `DR-10`).
* `2.5 kVrms` galvanic isolation across `ISOUSB111` (USB) and isolated `±15 V` / `5 V` DC-DC converters eliminates PC-to-wafer ground loops.
* `±8 kV` contact ESD protection on USB/24 V ports (`USBLC6-2` / `SMBJ33A`); probe-port needles are isolated behind open `1 TΩ` reed relays when idle, with low-leakage clamp diodes (`< 2 pA`, `BAV199`) on the SMU bus behind the relays.

### ELC-TMB-R09 Faraday shielding & PE ground bond — meets (I, A) `[E, CAD]`
* `TMB-BAS` (bare `6061-T6`) + `TMB-COV` (bare `5052-H32`, bonded via `4 × M3` + serrated lock washers) + internal `TMB-SMU-SHIELD` can over the high-Z SMU core.
* Rear-left M4 PE ground stud bonded to the cell PE star point via `0.60 m` 16 AWG Cu wire: total bond resistance **`0.0179 Ω`** (**`5.6×` margin** below `0.100 Ω`).

### ELC-TMB-R10 Thermal rise & relay drift — meets by analysis (T in 05) `[D]`
* Worst-case continuous dissipation (`4.06 W`, 10 active relays + `100 mA` continuous into short) across the `545.0 cm²` aluminium enclosure (`h = 10 W/(m²·K)` still-air conservative): **`+7.45 K`** → **`42.5 °C`** at `35 °C` under-deck ambient (**`2.5 K` margin** below `45 °C` target, `17.5 K` below `DR-06` `60 °C`).

### ELC-TMB-R11 Under-deck placement & routing — meets (I, A) `[G, CAD]`
* Bench envelope `[555.0, 55.0, 0.0]` to `[739.0, 195.0, 44.35] mm` (replaces the **final `"no CAD"` placeholder** in `placements.yaml`).
* Verified clearances `[G]`: **`18.0 mm`** to `ELC-IOB`, **`33.0 mm`** to `ELC-MCB`, **`63.25 mm`** to `ELC-PWR`, **`15.0 mm`** to `FRM-BAS` leg 1 / foot bracket, **`95.45 mm`** below `FRM-BAS` grid underside, **`45.0 mm`** to `FRM-ENC` front skirt, **`365.0 mm`** to `WET-EXH` under-deck waste cabinet, **`553.76 mm`** to `AIR` zone.
* `tools/assemble_cell.py`: **0 warnings / 0 collisions for `ELC-TMB`**.
* Shielded 20-pin probe harness exits `+Y` rear edge, runs through the `x = 520` corridor above `ELC-PWR` to the Top-Left `PRS` deck pass-through `(320, 500)` (`ICD-01 §1.8`), and up to `PRS-DCK` (`1.34 m` total).

### ELC-TMB-R12 Fabrication routes — meets (I)
* `TMB-PCB` / `TMB-PCBA` (FR4 ENIG): strictly `jlcpcb` (**zero fiberglass/FR4/G10 on Carvera**).
* `TMB-BAS` (`6061-T6`, `184 × 140 × 6.35 mm`): `mill-carvera`.
* `TMB-COV` (`5052-H32`, `184 × 140 × 38 mm` bent U-cover): `sendcutsend`.

### ELC-TMB-R13 & R14 Cost, CAD & digital twin — meets (I, A, T) `[CAD]`
* Lean GLB export: `ELC-TMB.glb` = **`82.7 KB`**, **`2,552 faces`** (`< 200 KB` and `< 6,000 faces` limits); `SW-ORC` `test_twin.py` passes `10/10`.
* Cost vs `$200` allocation analysed in §4 and open question `Q1`.

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

`TMB-BAS` fits well inside the Carvera Air envelope (`300 × 200 × 130 mm`) and is routed to `mill-carvera` (P9 M4 electrical test queue alongside `PRS-T2P`). `TMB-PCB` / `TMB-PCBA` are FR4 and **strictly routed to `jlcpcb`** (zero fiberglass on Carvera). `TMB-COV` is a 1.5 mm `5052-H32` sheet part with two `90°` bends and stays on `sendcutsend` (matching `ELC-IOB` `IOB-S01`).

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `TMB-BAS` | 6061-T6, `187 × 143 × 6.35` (1/4 in plate blank, `TMB-STK`) | 1 setup (top face: `4 × Ø4.4` bench holes, `4 × M3` standoff pilots, `1 × M4` PE stud pilot, edge chamfer) | Hole positions `±0.10 mm` (well within Carvera `±0.005 mm` repeatability; hand-tap M3 & M4) | `0.52 h` (31 min) |

## 4. Cost against allocation (AGENTS.md §4a)

* **Unit BOM cost:** **`$234.50`** (`bom.csv`, 9 lines, 0 unpriced; `$234` rounded in `cost-allocations.md`) vs **allocation `$200.00`** (`00-program/bom/cost-allocations.md`, target-scaled `$105.00`) — **`+$34.50` (+17.3 %) over allocation** (raised as Open Question `Q1` below).
* **Price basis of major lines:**
  * `TMB-RLY` (`70 ×` Littelfuse `HE3621A0510` 5 V 500 Ω SIP-4 reed relays, `≥ 1 TΩ` IR): **`$101.50`** (`43.3 %` of unit BOM; `ESTIMATE` DigiKey/Mouser qty-100 listing `$1.45/ea`).
  * `TMB-PCB` + `TMB-PCBA` (4-layer ENIG 170 × 124 mm + SMT BOM + amortized JLC setup): **`$76.50`** (`32.6 %`; `ESTIMATE`).
  * `TMB-STK` + `TMB-COV` + `TMB-SHD` + `TMB-HDW` (6061 base stock, SendCutSend 5052 U-cover, RF can, fasteners/PE): **`$38.00`** (`16.2 %`; `ESTIMATE`).
  * `TMB-CONN` (20-pin shielded probe connector + 1.5 m PTFE/FEP shielded harness + USB-B + 24 V terminal): **`$18.50`** (`7.9 %`; `ESTIMATE`).
* **MV cost-down levers (Open Question Q1):**
  1. **Bulk reed-relay sourcing:** LCSC / Standex-Meder / Coto qty-100+ SIP-4 `5 V 500 Ω` reed relays (`1 TΩ` min IR) at `$0.75–$0.95/ea` cut `TMB-RLY` from `$101.50` to `$52.50–$66.50` (**`-$35` to `-$49`** → brings unit BOM to **`$185.50–$199.50`**, under the `$200` allocation!).
  2. **Printed Faraday cover option (Q4):** Replacing `TMB-COV` (`$16` SendCutSend) with `print-ad5m` ESD-PETG-CF + grounded copper foil tape (`~$4`) saves **`-$12`** (`$173.50–$187.50`).
  3. **Rev-2 matrix optimization (for `$105` target-scaled MV):** If `ICD-05` restricts `FH/FL` to Row A (`P1`–`P8`) and `SH/SL` to Row B (`P9`–`P16`), the relay count halves from `64` to `32` (`-$46`), bringing unit BOM to **`~$128`**.

## 5. Open design questions (for 03-review)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | Cost vs `$200` allocation (`+$34.50`) & reed-relay sourcing | DigiKey qty-100 `HE3621A0510` (`$1.45/ea` × 70 = `$101.50`) puts BOM at `$234.50` vs `$200.00` allocation (`$105.00` target-scaled). | Approve rev-1 baseline at `$234.50` with LCSC/Standex bulk reed-relay qualification (`$0.75–$0.95/ea`) in `04-build` to bring BOM under `$200` (`$185.50–$199.50`); defer Row-A/Row-B 32-relay matrix reduction to rev-2 MV cost-down. |
| Q2 | `ELC-PWR` `24 V` power feed tap (`PS3`) | `ELC-TMB` draws `2.31 W` nominal / `4.06 W` worst-case (`0.20 A`) from unswitched `24 V` `PS3` (`60 W` headroom available), but `pwr_params.py` has no dedicated TMB fuse yet. | Assign a dedicated `2 A ATO` fuse `F49` on `ELC-PWR` `PS3` (or share `F42` spare terminal with `ELC-IOB`, since `ELC-TMB` carries its own on-board `1.0 A T` limited-energy fuse); log `PGM-REQ` / `ELC-PWR` intake. |
| Q3 | `1.5 m` shielded probe harness (`ELC-TMB` ↔ `PRS-DCK`) | 20-core shielded PTFE/FEP twisted-pair bundle (with `GUARD_A`/`GUARD_B` flanking `P7/P15/P8/P16`) costs `~$12` and gives `≤ 20 pA` guarded leakage; 20× micro-coax is bulkier and `~$60`. | Keep 20-core shielded PTFE/FEP harness with active-guard flanking pairs; verify `< 0.50 nA` system leakage at `10 V` on first article in `05-verification`. |
| Q4 | Faraday cover route (`TMB-COV`) | `sendcutsend` 1.5 mm `5052-H32` bent U-cover (`$16`) gives solid continuous metal shielding and easy `≤ 0.1 Ω` PE bonding; `print-ad5m` ESD-PETG-CF + copper tape (`$4`) saves `$12` and 7-day lead. | Keep `5052-H32` `sendcutsend` U-cover for rev-1 EMI immunity next to `ELC-PWR`/`ELC-IOB` (board brings up uncovered on `TMB-BAS` so cover never blocks bring-up). |
