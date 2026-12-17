# PRS-T4N · Placement nozzle tool (vacuum + theta) — Design

Plane: [MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/) (PRS-T4N). Gate: M4 (visual mock-up freeze MV).
Author: `agent:gemini-prs-t4n`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`PRS-T4N-R01`…`PRS-T4N-R11`).
Shared parameters: [t4n_params.py](calcs/t4n_params.py).
Calculations: [t4n_calcs.py](calcs/t4n_calcs.py) → [t4n_calcs_output.txt](calcs/t4n_calcs_output.txt) (section letters in brackets, e.g. `[A]`).
Parametric CAD & BRep checks: [t4n_cad.py](cad/t4n_cad.py) → [t4n_cad_output.txt](cad/t4n_cad_output.txt) `[CAD]`.

## 1. Concept & coordinate frames

`PRS-T4N` is a dual-interface **vacuum pick-and-place nozzle tool with closed-loop θ rotation**. The arm (`ARM-INT` + `ARM-ATC`) picks a component (0402 passive, SOIC-8 IC, or bare Si die) from a feeder using vacuum through `ARM-ATC` `U1`, presents it to the up-looking camera (`FDR-UPC`), and docks the entire tool into `PRS-DCK` rev B while maintaining continuous zero-drop vacuum transfer. Once docked and released by the arm, `PRS-CXY` + `PRS-FST` position the wafer pad site beneath the nozzle axis (`22.0 mm` toward `−Y` from optical axis `OA`), `PRS-T4N` rotates θ to align the component (`±0.035°` RSS), `PRS-FST` lifts the wafer into compliant Z-spring contact (Hall-sensed at `0.30 mm`), and `V4` off + `V5` gentle blow-off deposit the component onto the dispensed epoxy dot.

* **Local export frame `Fm`** (ADR-0018, matching `ARM-ATC` and `ARM-RCK` slot 4): origin at interface T on the `ATC-TP` tool-plate axis, `+Z` up toward the arm master, `+Y` toward the dock ball-circle centre `C = Fm (0, +60, -9.5)` and optical axis `OA = Fm (0, +120, -49.5)`.
* **Docked PRS station frame `Fz`**: `x_Fz = x_Fm`, `y_Fz = y_Fm - 120.0`, `z_Fz = z_Fm + 49.5`. When docked in `PRS-DCK` rev B, the vertical Juki 50x nozzle tip lands at **`Fz (0, -22.0, 0.0)`** (`22.0 mm` toward `−Y` from `OA` on wafer focal plane `H_w`, `PRS-T4N-R07`).
* **Parked in `ARM-RCK` slot 4**: `position: [310.0, 440.0, 306.18]`, `rotation: [0, 0, -45]` (plate top at deck `z = 120.0 mm`).

```
 Side view (YZ, docked frame Fz, mm; OA = (0,0,0) on wafer focal plane)
                                                  ┌──── T4N-ENC (MT6835) ──┐ z=79.1 (<83 OPT-BODY)
                                                  │  NEMA 8 hollow-shaft   │ z=46.5..74.5 (8 mm clear of obj)
                                                  │  20x20x28 at y=-35.0   │
  z=49.5  ┌──── ATC-TP Ø50 ────┐   ┌──[U1/U2]──T4N-BPL 56×56×6──┐          │           ┌───────────┐
  z=45.5  │   RCK-M05 collar   │   │  (CV1-3)     │  T4N-MNT    │          │           │  PRS-OPT  │
  z=39.5  └─┬────────────────┬─┘   └─●──[PAD12]──[MAG]──────────●          │           │  Ø34 obj  │
            └── T4N-ADB ─────┴─────┘                      │ │ Ø5/3 shaft   │           └─────┬─────┘ z=34.0
                (clears RCK yoke                          │ │ (y=-35.0)    │  [ROT UNION]    │ 6.5 mm docked
                 & DCK-BAR)                               │ │   1:1 GT2    │   z=27.5        │ 2.0 mm lifted
  z=24.5                                                  └─┼───[16T]═══[16T]─┐ T4N-ARM      │
  z=12.0                                                    └──[HALL]───┴──┬──┘ (y=-22.0)    │
  z=0.0  ──────────────────────────────────────────────────────────────────▼─────── OA (0,0) ┴─ wafer
          y = -120 (ATC-TP)           y = -60 (dock C)   y = -35        y = -22     y = 0
```

### Architecture highlights
1. **Why 1:1 GT2-offset hollow-shaft NEMA 8 (solving the `PRS-OPT` geometric conflict):** At `y_Fz = -22.0 mm` (`PRS-T4N-R07`), the committed `PRS-OPT` objective (`Ø34 mm`, `y = [-17.0, +17.0]`, `z ≥ 34.0 mm`) sits only `5.0 mm` from the nozzle axis. A coaxial `20 × 20 × 28 mm` NEMA 8 motor + Juki nozzle (`z ≈ 12..44 mm`) would physically intersect the objective by `5 mm × 10 mm`. Mounting the hollow-shaft NEMA 8 (`20 × 20 × 28 mm`, `60 g`, `8HS15-0604S-H5` class) **above `T4N-BPL` at `Fz (0, -35.0, 46.5..74.5)`** with a continuous hollow `Ø5/Ø3 mm` stainless shaft driving a **1:1 preloaded Gates PowerGrip GT2 belt** (`2 × 16T` pulleys, `13.0 mm` centre distance) keeps the entire nozzle spindle + rotary vacuum union at `y = -22.0 mm` strictly **below `z = 27.5 mm`** (`6.5 mm` clear of objective docked, `2.0 mm` clear at `+4.5 mm` slide-in lift), puts the `MT6835` directly on the motor top shaft (`FW-MOT` `D4` direct commutation), and clears `PRS-OPT` objective by `8.0 mm` Y and `OPT-BODY` by `3.0 mm` Y / `3.94 mm` Z.
2. **Zero-extra-pin Hall Z-contact sensing (`DRV5032FB` + `74LVC1G126` on `SIG3`):** All 12 pins of `ICD-02` §2.4 are already assigned. A `DRV5032FB` Hall switch (`B_op = 6.9 mT`, high stray-field immunity) sensing an axial `Ø3 × 1.5 mm` N52 magnet on the Juki nozzle collar trips at `0.30 mm` Z compression (`≤ 0.4 mm`) and is gated onto `SIG3` (`MISO`) via a `74LVC1G126` tri-state buffer wired to `OE = θ_CS`. During MT6835 SPI transfers (`θ_CS = LOW`), the buffer is Hi-Z; between SPI frames (`θ_CS = HIGH`), MT6835 MISO is Hi-Z and `MCB-B` reads the contact switch directly on `SIG3` — zero extra pins, zero `ICD-02` change.
3. **Passive zero-drop vacuum hand-off & coordinated `U2` blow-off (`PRS-T3D` Q1):** Three passive inline `10 kPa`-cracking micro check valves (`CV1`: nozzle → `ATC-TP U1`; `CV2`: nozzle → `PRS-DCK U1`; `CV3`: `PRS-DCK U2` → nozzle) allow seamless vacuum transfer from `ARM-ATC` to `PRS-DCK` without dropping the picked component, while `CV1` automatically caps `V5` blow-off (`+50 kPa(g)`) to a gentle **`+14 kPa(g)`** at the nozzle tip (preventing bare die/0402 displacement on wet epoxy). At the stationary PRS utility block, `PRS-DCK` `U1` is **100 % dedicated to `PRS-T4N` vacuum (`V4`)** and `V5` (3/2 NC) chains cleanly in series with `PRS-T3D`'s `V2`/`V3` on `U2` (`V3 → V2 → V5 → U2`) with zero cross-talk and fail-safe atmospheric venting.
4. **Standard ICD-02 / `PRS-DCK` rev B + `ATC-TP` + `RCK-M05` interfaces:** `T4N-BPL` (`56 × 56 × 6 mm` milled 6061-T6, 3 × Ø6 balls, N52 Ø12 × 2 magnet, `T4N-PAD12` 10 kΩ 1% code 4, `U1`/`U2` Ø1.5/M5 ports), BRep-proven `T4N-ADB` adapter bracket, and unmodified `ARM-RCK` `RCK-M05` collar.

### Visuals
* [t4n_iso.png](img/t4n_iso.png) — Isometric & orthographic views of `PRS-T4N` operational assembly.
* [t4n_underside.png](img/t4n_underside.png) — Underside & side views showing 3× Ø6 balls, N52 magnet, `T4N-PAD12`, `U1`/`U2` ports, `RCK-M05` collar, `T4N-HALL`, GT2 belt drive, and Juki nozzle tip.
* [t4n_docked_prs.png](img/t4n_docked_prs.png) — `PRS-T4N` docked on `PRS-DCK` rev B under `PRS-OPT` objective (showing 6.5 mm docked / 2.0 mm lifted objective clearance and 8.0 mm Y motor clearance).
* [t4n_rack_slot4.png](img/t4n_rack_slot4.png) — `PRS-T4N` parked in `ARM-RCK` slot 4 `(310, 440)`, deck `z = 120`, yaw `-45°`.

## 2. Requirement-by-requirement verification

### PRS-T4N-R01 Nozzle & θ actuator — meets (I) `[C, F]`
Uses standard quick-change **Juki 503 (`0.4 mm` ID) / 504 (`0.6 mm` ID) / 505 (`0.8 mm` ID)** vacuum nozzles (`T4N-NOZ`) in a hollow Ø5 quick-change holder (`T4N-C01`), driven 1:1 by a **hollow-shaft NEMA 8 stepper** (`T4N-M01`, `8HS15-0604S-H5` class, `0.60 A/phase ≤ 0.60 A` `ELC-MCB-R03`, `50` pole pairs) with an **`MT6835` 21-bit magnetic angle encoder** (`T4N-ENC`) mounted directly over the top shaft magnet (`Ø6 × 2.5 mm` diametric) and connected to `MCB-B` via `ICD-02` §2.4 `SIG1–SIG3` + `θ_CS` through the `MCB-B` `74LVC125` tool-port buffer (`[MCORE-125]`).

### PRS-T4N-R02 θ range, resolution & accuracy — meets by analysis (T in 05) `[C]`
* **Range:** Continuous `±180°` (unrestricted 360° via rotary vacuum union).
* **Resolution:** `MT6835` 21-bit encoder gives **`0.000172°`** (`≤ 0.01°`, `58×` margin).
* **Accuracy:** Calibrated `MT6835` INL (`±0.020°`) + preloaded `6 mm` Gates PowerGrip GT2 belt (`EA = 1800 N`, elastic windup `0.0120°` under `1.50 mN·m` conservative seal/bearing drag + `0.015°` mesh repeatability) + `0.010°` servo steady-state error → **RSS accuracy `±0.0350°`** (`≤ ±0.05°`).
* **Torque margin:** `180°` move in `0.25 s` (`α = 201.1 rad/s²`, total inertia `0.60 × 10⁻⁷ kg·m²`) requires `0.012 mN·m` acceleration + `1.50 mN·m` drag = **`1.512 mN·m`** vs `12.0 mN·m` dynamic / `16.0 mN·m` holding torque → **`7.9×` dynamic / `10.7×` holding safety factor**.

### PRS-T4N-R03 Z compliance & Hall contact sense — meets by analysis (T in 05) `[D]`
* **Z compliance & die safety:** Integrated Juki 50x spring provides **`4.0 mm` stroke** (`3–5 mm`), `F_0 = 0.25 N`, `k = 0.18 N/mm` → placement force **`0.25–0.97 N`** across `0–4.0 mm` (`0.10–1.00 N` target). At `0.50 N` on a `5 × 5 × 0.5 mm` bare Si die (Juki 505 tip area `1.04 mm²`), compressive stress is **`0.48 MPa`** vs `150 MPa` Si fracture strength (**`311×` safety factor**).
* **Hall contact sense:** `DRV5032FB` (`B_op = 6.9 mT`, `B_rp = 4.5 mT`) at `6.50 mm` nominal gap to the `Ø3 × 1.5 mm` N52 collar magnet reads `6.11 mT` (`OPEN`) at `0.00 mm`, `6.62 mT` (`OPEN`) at `0.20 mm`, and trips at **`0.30 mm` (`6.90 mT`, `CONTACT`, `≤ 0.4 mm`)**. Multiplexed onto `SIG3` via `74LVC1G126` (`OE = θ_CS`) with zero extra pins.

### PRS-T4N-R04 Vacuum, blow-off & part-present sense — meets by analysis (T in 05) `[A, B]`
* **Pick force & SF `[A]`:** At `-70 kPa(g)` header minus `10 kPa` `CV1`/`CV2` cracking drop = **`-60.0 kPa(g)`** at the nozzle tip:
  * Juki 503 (`0.40 mm` ID) on `0.6 mg` 0402: `F_vac = 7.54 mN` → **`640.5×` SF at `2 g`**.
  * Juki 504 (`0.60 mm` ID) on `80 mg` SOIC-8: `F_vac = 16.96 mN` → **`10.8×` SF at `2 g`**.
  * Juki 505 (`0.80 mm` ID) on `29.1 mg` bare Si die: `F_vac = 30.16 mN` → **`52.8×` SF at `2 g`**.
* **Part-present sensing (`S4`, `ELC-IOB` `M.AIP.04`, 1 kHz) `[B]`:** With `Ø0.40 mm` upstream restrictor on the pump side of `V4` and low-dead-volume `0.55 mL` branch (`180 mm` of `3 mm OD / 1.5 mm ID` PU tube):
  * Evacuation `τ_evac = 33.8 ms` → **75 % pick-confirm time = `46.9 ms`** (`≤ 50 ms`).
  * Open vs. sealed discrimination: **`35.0 kPa`** (503), **`58.5 kPa`** (504), **`65.9 kPa`** (505) — all `≥ 30 kPa`.
* **Blow-off release (`V5`) `[A, B]`:** `+50 kPa(g)` supply capped at `+14 kPa(g)` by `CV1` delivers gentle `1.76–7.04 mN` release force with `τ_blow = 3.8 ms` (`3τ = 11.3 ms ≤ 50 ms`).

### PRS-T4N-R05 Dual interfaces, mass & CG — meets (I, A) `[F, CAD]`
* Carries `ATC-TP` at `Fz (0, -120, 49.5)`, `RCK-M05` + `RCK-C03` steel target, and `56 × 56 × 6 mm` `T4N-BPL` at `C = Fz (0, -60, 40)` with `3 × Ø6` balls, N52 `Ø12 × 2` magnet, `T4N-PAD12` (`10.0 kΩ 1%` code 4, `V_ID = 1.650 V` `[1.633–1.667 V]`, `+0.281 V` above code 3/4 midpoint and `-0.293 V` below code 4/5 midpoint `[F]`), `U1`/`U2` `Ø1.5 mm` ports, and no 20-pin pads.
* **Exact operational mass `[CAD]`:** **`238.51 g`** (`≤ 250 g`, **`11.5 g` margin**; combined with `ARM-ATC` master `≤ 350 g` = **`588.5 g ≤ 600 g`**, `ARM-INT-R08`).
* **Operational CG in `Fm` `[CAD]`:** **`(+0.95, +52.97, -4.51) mm`** (`y_Fm = 52.97 mm ≤ 65.0 mm`, **`12.0 mm` margin**).

### PRS-T4N-R06 Offset calibration — meets by design (T in 05)
`PRS-DCK` rev B re-seats `T4N-BPL` to `≤ 1 µm` (3σ); after each docking, `SW-VIS` + `PRS-FST` + `PRS-CXY` measure the nozzle-to-OA offset to `≤ 2 µm` via test touch on the calibration target (`ICD-02` §2.6/2.9).

### PRS-T4N-R07 Nozzle offset & optical clearance — meets (I, A) `[G, CAD]`
* Vertical Juki nozzle axis at **`Fz (0, -22.0)`** (`22.0 mm` exact nominal, within `22.0 ± 0.5 mm`).
* **Clearances `[G, CAD]`:** Spindle rotary union top (`z = 27.5 mm`) clears `PRS-OPT` objective (`z = 34.0 mm`) by **`6.50 mm` docked** and **`2.00 mm` at `+4.5 mm` lift** (`≥ 2.0 mm`); NEMA 8 motor clears objective by **`8.00 mm` Y** and `OPT-BODY` by **`3.00 mm` Y / `3.94 mm` Z**; spindle housing clears `NA 0.28` ray cone by **`7.35 mm`**; drive 16T pulley clears `DCK-BAR` by **`1.20 mm`**. Exact BRep collision against `prs_opt_assembly.step`: **`0 hits`** docked and lifted.

### PRS-T4N-R08 Rack parking & strict twin clearance — meets (A, I) `[CAD]`
Exact OpenCascade BRep collision checks `[CAD]`:
* `PRS-DCK` rev B: **`0` unexpected hits** seated (1 intended `conn12` pogo hit), lifted `+4.5 mm`, mid-slide `x = -17`, and entry `x = -34`.
* `ARM-RCK` slot 4 `(310, 440, deck z = 120)` yaw `-45°`: **`0` hits** seated, `+5 mm` lift, and `+30 mm` lift.
* `SW-ORC` strict twin (`test_twin.py` 10/10, `e2e-smoke` PASS, `tv1` PASS): verified with **0 collisions** on updated `transits.json` geometry hash `ad43d457180796ab`.

### PRS-T4N-R09 Dock preload & structural stiffness — meets by analysis (T in 05) `[E]`
At worst-case low dock magnet (`18.90 N` net) with `238.51 g` tool (`2.34 N`), max `1.00 N` placement contact, and `1.0 bar(g)` `U2` blow-off uplift (`0.61 N`): `ICD-02` conservative ratio is **`4.79×`** (`≥ 3.0×`), minimum ball reaction is **`5.53 N`** (`R_1 = 8.58 N`, `R_2 = R_3 = 5.53 N`), and exact ball-unloading safety factor is **`4.56×`** (`≥ 3.0×`). Lateral deflection of `T4N-ARM` under `0.20 N` touch load is **`0.0015 µm`** (`≤ 2.0 µm`).

### PRS-T4N-R10 Wafer component keep-out & retract — meets (A, I) `[G]`
Outside the vertical Juki nozzle tip, the lowest tool feature is `T4N-HALL` (`z = 10.5 mm`) and `T4N-ARM` spindle housing (`z = 12.0 mm`), clearing the wafer by `≥ 10.5 mm` and `1.5 mm` placed components by **`≥ 9.0 mm`**. At `PRS-FST` Z retract, tip clears wafer by `≥ 3.0 mm`.

### PRS-T4N-R11 Safety, electrical & design rules — meets (I) `[F]`
Off-tool 24 V DC SELV valves (`V4`/`V5`), `0.60 A/phase` stepper coils, `23.1 mA` `+5 V → 3.3 V` on-tool logic (`≤ 200 mA`, `8.7×` margin, IEC/UL 61010-1, `DR-10`); tool rails energised only on `SEATED`; fail-safe atmospheric vent on `V4`/`V5` de-energise (`SAF-HAZ`); removable PETG tip guard cap (`T4N-CAP`, `0.84 g`, `print-ad5m`); metrology-loop structure in milled 6061-T6 (`DR-01`, `mill-carvera`), `T4N-PAD12` & `T4N-ENC` strictly on `jlcpcb` (zero FR4 on Carvera), metric A2 fasteners (`DR-09`), no light emission (`DR-11`).

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

All four structural 6061-T6 parts fit inside the Carvera Air envelope (`300 × 200 × 130 mm`) and route to `mill-carvera`. `T4N-PAD12` and `T4N-ENC` are FR4 and **strictly routed to `jlcpcb`** (zero fiberglass on Carvera); `T4N-CAP` is printed on `print-ad5m`.

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `T4N-BPL` | 6061-T6, `59 × 59 × 7.5` | 2 setups (top/bottom), `2 × Ø2` dowel holes (`DR-08`) | `3 × Ø5.98` ball press holes: drill `5.8` + hand-ream `5.98`; `U1/U2` flats `≥ 0.8 µm Ra` (light polish); `U1/U2` M5×0.8 hand-tapped | 1.52 h |
| `T4N-ADB` | 6061-T6, `51 × 60 × 12.0` | 2 setups (top/bottom), `2 × M3` holes (`DR-08`) | `30 × 30` M3 bolt pattern `±0.05 mm` (within Carvera `±0.005 mm` repeatability) | 2.41 h |
| `T4N-ARM` | 6061-T6, `32 × 27 × 29.0` | 2 setups (top/bottom bearing seats + side belt window), `2 × Ø2` dowels | `Ø10.00 H7` `MR105ZZ` bearing seats: drill `9.8` + hand-ream `10.00 H7`; `13.0 ± 0.03 mm` centre distance | 1.89 h |
| `T4N-MNT` | 6061-T6, `29 × 24.5 × 33.5` | 2 setups (base/motor recess + encoder standoffs) | NEMA 8 `Ø16` pilot & `16 × 16` M2 pattern `±0.05 mm` | 1.95 h |

*(Total `PRS-T4N` Carvera time = **7.77 h** (`7.8 h` rounded in `carvera_rev1.py`, P11 M4 queue).)*

## 4. Cost against allocation (AGENTS.md §4a)

* **Unit BOM cost:** **`$174.56`** (`bom.csv`, 18 lines, 0 unpriced) vs **allocation `$175.00`** (`00-program/bom/cost-allocations.md`, target-scaled `$92.00`) — **`$0.44` under allocation**.
* **Price basis of major lines:**
  * `T4N-M01` (hollow-shaft NEMA 8 `8HS15-0604S-H5` class): **`$45.99`** (`26 %` of BOM; `LISTING` oyostepper.com per `cost-allocations.md`).
  * `T4N-NOZ` (`3 ×` Juki 503/504/505 nozzles): **`$38.07`** (`22 %`; `LISTING` eBay `$12.69/ea` per `cost-allocations.md`).
  * `T4N-V04` (`2 ×` Airtac `3V1-06` 3/2 valves) + `T4N-C03` (`S4` analog vacuum sensor + `Ø0.40` orifice) + `T4N-C04` (`CV1–CV3` + fittings/tube): **`$30.50`** (`ESTIMATE`/`ASSUMPTION`).
  * `T4N-ENC` (`MT6835` + `DRV5032FB` + `74LVC1G126` PCB) + `T4N-PAD12`: **`$18.50`** (`JLCPCB`/`DigiKey`).
  * `T4N-STK` + `T4N-C07` (`6061-T6` stock + `RCK-M05` share + steel target): **`$16.30`**.
  * Remaining mechanical/COTS (`T4N-C01` Juki holder/rotary union `$7.00`, `T4N-C02` GT2 kit `$8.00`, `T4N-C05` balls/magnets `$5.90`, `T4N-C06` fasteners/harness `$3.50`, `T4N-CAP` `$0.80`): **`$25.20`**.
* **MV cost-down levers (open question Q4):** Because the 1:1 GT2 architecture already uses a separate hollow nozzle spindle, swapping the hollow-shaft NEMA 8 (`$45.99`) to a standard dual-shaft NEMA 8 (`$14.50`, **`-$31.49`**), direct-sourcing Juki 50x nozzles (`$4.50/ea`, **`-$24.57`**), batching JLCPCB PCBs (`-$6.50`), bulk `S4`/valves (`-$10.00`), and shared 6061 offcut (`-$5.00`) brings MV BOM down from `$174.56` to **`~$97.00`** (or **`~$88.00`** if 2 nozzles 503+505 are baseline, meeting the `$92` target-scaled allocation for `SYS-022`).

## 5. Open design questions (for 03-review)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | `θ_CS`-multiplexed Hall Z-contact sense on `SIG3` (`MISO`) | All 12 pins of `ICD-02` §2.4 are assigned. Gating `DRV5032FB` (`B_op = 6.9 mT`, `0.30 mm` trip) onto `SIG3` via `74LVC1G126` (`OE = θ_CS`) adds `$1.10` and zero new pins, keeping MT6835 SPI 100 % clean (`θ_CS = LOW`) while letting `MCB-B` read contact between SPI frames (`θ_CS = HIGH`). | Approve `DRV5032FB` + `74LVC1G126` mux on `SIG3` (zero `ICD-02` change; document in `FW-MOT` T13). |
| Q2 | Passive 3-check-valve vacuum hand-off & series `V5` on `U2` (`PRS-T3D` Q1) | `CV1`/`CV2`/`CV3` (`10 kPa` cracking) enable zero-drop vacuum transfer during `ARM-ATC` → `PRS-DCK` hand-off and self-cap `V5` blow-off to `+14 kPa(g)` (protecting bare die/0402). At the stationary PRS block, `U1` stays 100 % dedicated to `V4` (`PRS-T4N`), and `V5` (3/2 NC) chains in series with `PRS-T3D`'s `V2`/`V3` on `U2` (`V3 → V2 → V5 → U2`) with fail-safe atmospheric vent. | Approve passive `CV1`–`CV3` manifold on `PRS-T4N` and series `V3 → V2 → V5 → U2` on the PRS utility block (closes `MCORE-30` Q1). |
| Q3 | 1:1 GT2-offset hollow-shaft NEMA 8 (clearing `PRS-OPT` objective) | A coaxial `20 × 20 × 28 mm` NEMA 8 at `y = -22.0 mm` collides with the committed `Ø34 mm` `PRS-OPT` objective (`y = -17.0, z ≥ 34.0`) by `5 × 10 mm`. Offsetting the hollow-shaft NEMA 8 + `MT6835` above `T4N-BPL` (`y = -35.0 mm`) with a 1:1 Gates GT2 belt keeps the nozzle spindle `≤ z = 27.5 mm` (`6.5 mm` docked / `2.0 mm` lifted clearance) and holds `±0.035°` RSS θ accuracy (`≤ ±0.05°`) with direct motor-shaft commutation (`FW-MOT` D4). | Approve 1:1 GT2-offset hollow-shaft NEMA 8 architecture (`0` BRep collisions vs `PRS-OPT`, `PRS-DCK`, `ARM-RCK`). |
| Q4 | MV cost-down levers (`$174.56` rev-1 vs `$92` target-scaled) | Rev-1 BOM is `$174.56` (`$0.44` under `$175` allocation), carrying hollow-shaft NEMA 8 (`$45.99`) and 3 × eBay Juki nozzles (`$38.07`). | Keep rev-1 baseline (`$174.56 ≤ $175.00`); qualify dual-shaft NEMA 8 (`$14.50`) + direct Juki nozzles (`$4.50/ea`) for MV cost-down to `~$97` (`~$88` with 2 baseline nozzles). |
