# PRS-T3D · Dispense tool (time-pressure, conductive epoxy) — Design

Plane: [MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/) (PRS-T3D). Gate: M4 (visual mock-up freeze MV).
Author: `agent:gemini-prs-t3d`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`PRS-T3D-R01`…`PRS-T3D-R11`).
Shared parameters: [t3d_params.py](calcs/t3d_params.py).
Calculations: [t3d_calcs.py](calcs/t3d_calcs.py) → [t3d_calcs_output.txt](calcs/t3d_calcs_output.txt) (section letters in brackets, e.g. `[A]`).
Parametric CAD & BRep checks: [t3d_cad.py](cad/t3d_cad.py) → [t3d_cad_output.txt](cad/t3d_cad_output.txt) `[CAD]`.

## 1. Concept & coordinate frames

`PRS-T3D` is a fixed-dock **time-pressure conductive epoxy dispense tool** that deposits `Ø 100–300 µm` silver-epoxy dots (EPO-TEK H20E class) onto thin-film Au pads while the wafer is positioned beneath the stationary needle tip by `PRS-CXY` + `PRS-FST` under live microscope (`PRS-OPT`) view.

* **Local export frame `Fm`** (ADR-0018, matching `ARM-ATC` and `ARM-RCK` slot 3): origin at interface T on the `ATC-TP` tool-plate axis, `+Z` up toward the arm master, `+Y` toward the dock ball-circle centre `C = Fm (0, +60, -9.5)` and optical axis `OA = Fm (0, +120, -49.5)`.
* **Docked PRS station frame `Fz`**: `x_Fz = x_Fm`, `y_Fz = y_Fm - 120.0`, `z_Fz = z_Fm + 49.5`. When docked in `PRS-DCK` rev B, the vertical 32 G blunt needle exit lands at `OA = Fz (0, 0, 0)` on the wafer focal plane `H_w`.
* **Parked in `ARM-RCK` slot 3** (Layout E, ADR-0023): `position: [485.0, 675.0, 306.18]`, `rotation: [0, 0, -120]` (plate top at deck `z = 120.0 mm`).

```
 Side view (YZ, docked frame Fz, mm; OA = (0,0,0) on wafer focal plane)
                                    [AIRCAP] ← 4 mm PU jumper from U2 (M5 elbow)
                                     ╲  30° tilted 3 cc PP syringe (Ø11.1 x 73 mm)
                                      ╲  (clears OPT-BODY by 27.0 mm, objective by 7.7 / 5.1 mm)
  z=49.5  ┌──── ATC-TP Ø50 ────┐       ╲                                      ┌───────────┐
  z=45.5  │   RCK-M05 collar   │  ┌───────T3D-BPL 56×56×6──[U2]─┐             │  PRS-OPT  │
  z=39.5  └─┬────────────────┬─┘  └─●───[PAD12]──[MAG]──(notch)─●             └─────┬─────┘ z=34.0
            └── T3D-ADB ─────┴──────┘                     │╲ T3D-ARM + CLM          │ 7.7 mm docked
                (clears RCK yoke                          │ ╲ (thumbscrew)          │ 5.1 mm lifted
                 & DCK-BAR)                               │  ╲ [LUER HUB]           │
  z=8.9                                                   └───●── finger ──┐        │
  z=6.0                                                                    └───┐    │ 6.0 mm vert
  z=0.0  ──────────────────────────────────────────────────────────────────────▼─── wafer ── OA (0,0)
          y = -120 (ATC-TP)           y = -60 (dock C)    y = -35  y = -15    y = 0
```

### Architecture highlights
1. **Standard ICD-02 / PRS-DCK rev B ball plate (`T3D-BPL`, milled 6061-T6):** 56 × 56 × 6 mm, 3 × Ø6.000 mm 52100 G10 balls on Ø40 mm, N52 Ø12 × 2 mm preload magnet target, flush 12-pin ID pad PCB (`T3D-PAD12`, 4.7 kΩ 1% code 3), flat U1 seal boss, and `U2` Ø1.5 mm through-bore tapped `M5 × 0.8` on top for a compact 90° push-in 4 mm swivel elbow (`T3D-C03`). A rear `13 × 8.5 mm` U-notch (`y = -40.5..-32.0`) clears the 30°-tilted 3 cc syringe while staying clear of `DCK-BAR` (`y = -41.5`) and all three kinematic balls.
2. **Non-interfering ICD-04 + `RCK-M05` adapter bracket (`T3D-ADB`, milled 6061-T6):** reuses the exact BRep-proven `T2P-ADB` geometry bolting underneath `RCK-M05` (`4 × M3` into `ATC-TP`), fitting inside `ARM-RCK` yoke bore (`r = 31 mm`) and joining `T3D-BPL` between `DCK-BAR`'s front lead-in posts.
3. **Quick-release 30°-tilted syringe cradle (`T3D-ARM` + `T3D-CLM`, milled 6061-T6):** twin cheeks bolt to `T3D-BPL` underside at `Fz y = -38.5..-32.0` (`3.0 mm` behind `DCK-BAR`), holding a `30°` X-symmetric V-cradle with an axial Luer-shoulder stop lip (`±0.15 mm` axial syringe registration), a 1-thumbscrew C-clamp bridge (`T3D-CLM`) for `< 45 s` syringe swaps, and a slender needle-support finger reaching `y = -6.0 mm` to stiffen and register the bent 32 G stainless cannula.
4. **Off-tool series `V2` + `V3` pneumatic circuit (`ICD-07` §7.5, zero valves on tool):** `V2` (3/2 NC dispense pressure pulse, `0–4 bar(g)` from precision regulator `IR1000` in utilities A11) and `V3` (3/2 NC suck-back vacuum, `-8 kPa(g)` nominal throttled from `-70 kPa(g)` header via inline needle-bleed `T3D-C01`) sit in series on the stationary PRS utility block (Port 3 EXH of `V2` → Port 2 COM of `V3`) and drive `PRS-DCK` `U2` directly. When both valves de-energise (idle or E-stop), the syringe headspace vents automatically to atmosphere (`SAF-HAZ`). `U1` remains a flat seal boss on `T3D-BPL`, dedicated cleanly to `PRS-T4N` nozzle vacuum with zero cross-talk.

### Visuals
* [t3d_iso.png](img/t3d_iso.png) — Isometric & orthographic views of `PRS-T3D` operational assembly.
* [t3d_underside.png](img/t3d_underside.png) — Underside view showing 3× Ø6 balls, N52 magnet, `T3D-PAD12`, `U2` Ø1.5 port, `U1` flat boss, `RCK-M05` collar, and bent 32 G needle.
* [t3d_docked_prs.png](img/t3d_docked_prs.png) — `PRS-T3D` docked on `PRS-DCK` rev B under `PRS-OPT` objective (showing 7.7 mm docked / 5.1 mm lifted objective clearance).
* [t3d_rack_slot3.png](img/t3d_rack_slot3.png) — `PRS-T3D` parked in `ARM-RCK` slot 3 `(485, 675)`, deck `z = 120`, yaw `-120°` beside `RCK-M04` purge cup (Layout E, ADR-0023).

## 2. Requirement-by-requirement verification

### PRS-T3D-R01 Method — meets (I) `[A, B]`
Uses a standard disposable **3 cc Nordson EFD / Optimum PP Luer-lock syringe barrel** (`Ø11.1 × 73 mm`) with wiper piston, a **1.0 in (25.4 mm) COTS stainless blunt dispensing needle** (nominal **32 G**, `ID 0.108 mm`, `OD 0.235 mm`; compatible with 30–34 G) bent cleanly to `15.3 mm` angled + `6.0 mm` vertical tip, `0–4 bar(g)` regulated air (`IR1000` in utilities A11, switched by `V2`), and `-8 kPa(g)` nominal anti-drool suck-back vacuum (throttled from `-70 kPa(g)` header by `T3D-C01`, switched by `V3`).

### PRS-T3D-R02 Dot size & repeatability — meets by analysis (T in 05) `[A, B]`
* **Power-law dispense model `[A]`:** EPO-TEK H20E silver epoxy (`ρ = 2.60 g/cm³`, shear-thinning power-law `K = 8.5 Pa·s^n`, `n = 0.72`, yield stress `τ_y = 15 Pa`) through the `25.3 mm` 32 G cannula (`ID 0.108 mm`):
  * At `2.5 bar(g)`: `Q = 12.49 nL/s` (`γ̇_w = 110.8 s⁻¹`), giving `15.3 ms` for `Ø 100 µm` (`0.19 nL`), **`122.1 ms` for `Ø 200 µm` (`1.53 nL`)**, and `412.0 ms` for `Ø 300 µm` (`5.15 nL`).
  * At `3.5 bar(g)`: `Q = 20.40 nL/s`, giving `74.7 ms` (`Ø 200 µm`) and `252.2 ms` (`Ø 300 µm`). Using a 30 G needle (`ID 0.159 mm`) at `1.5–2.5 bar(g)` covers `200–300 µm` dots in `22–155 ms`, while 34 G (`ID 0.082 mm`) covers `100 µm` dots in `32–53 ms`.
* **Volume CV budget `[A]`:** `IR1000` repeatability (`1.11 %`) + `SMC V114` valve jitter (`1.67 %`) + fill-level RC shift (`2.50 %`) + 1 h temperature/pot-life drift (`4.00 %`) → **RSS volume CV = `5.12 %`** (`≤ 10.0 %` target).
* **Anti-drool suck-back `[B]`:** Hydrostatic paste head in the 30°-tilted 3 cc syringe is `1.61 kPa`; yield-stress plug resistance in the 32 G cannula is `14.04 kPa`. Nominal **`-8.0 kPa(g)`** suck-back (`-2..-20 kPa(g)` adjustable) cleanly overcomes hydrostatic head and viscoelastic recoil without approaching the `-24.0 kPa` air-ingestion bound.

### PRS-T3D-R03 Position & optical visibility — meets (I, A; T in 05) `[F, CAD]`
* **In-view needle tip `[F]`:** Bent 32 G needle tip sits at `OA = Fz (0, 0, 0)` with **`6.00 mm` vertical tip leg** (`≥ 5.0 mm`, `ICD-02` §2.3), supported at `y = -6.0 mm` by `T3D-ARM`'s V-groove finger so swapped syringes/needles repeat within `±0.15 mm` (`≤ 0.3 mm` OA capture window before camera WP calibration to `≤ 1 µm`, yielding `< ±10 µm` dot placement with `PRS-CXY` + `SW-VIS`).
* **Optical cone & objective clearance `[F, CAD]`:** Luer hub exits at `Fz (0, -15.0, 8.88)` — **`8.66 mm` clear** of the `NA 0.28` ray cone (`r = 2.59 mm`). Syringe barrel clears the `Ø34 mm` `PRS-OPT` objective by **`7.70 mm` docked** and **`5.10 mm` during the `+4.5 mm` slide-in lift** (`≥ 2.0 mm`), and clears `OPT-BODY` (`z ≥ 83, y = -22`) by **`26.97 mm`**. Exact BRep collision with `prs_opt_assembly.step`: **`0 hits`** docked and lifted `[CAD]`.

### PRS-T3D-R04 Pot life handling & cleanability — meets by design (D in 05)
* **Swap time `< 60 s` (`≤ 3 min`):** Operator twists off `T3D-C02` air cap, loosens 1 knurled M3 thumbscrew on `T3D-CLM`, lifts out the spent 3 cc syringe + bent needle, drops a fresh pre-bent disposable syringe onto the V-cradle stop lip, tightens thumbscrew, and re-clips air cap (`~30–45 s`).
* **Zero reusable wetted parts:** Every wetted component (3 cc PP syringe, wiper piston, Luer-lock stainless needle) is disposable; exterior 6061-T6 is wipe-cleanable with IPA/acetone.
* **Purge-to-waste station:** `ARM-RCK` base plate C carries `RCK-M04` / `RCK-C09` (10 ml PP purge cup) directly adjacent to slot 3; `SW-ORC` tracks the 4 h H20E pot-life timer and purge count.

### PRS-T3D-R05 Utilities & pneumatic control — meets (I, A; T in 05) `[B]`
`V2` (`ELC-IOB` `M.DOLS.04`) and `V3` (`ELC-IOB` `M.DOLS.05`) are 24 V 3/2 exhausting solenoid valves (`T3D-V02`) mounted in series on the stationary PRS utility block and routed via `300 mm` of 4 mm OD PU tube (`T3D-C04`) to `PRS-DCK` `U2` (`rel (21, -11)`), through `T3D-BPL`'s `Ø1.5 mm` face-seal bore and `M5` 90° elbow (`T3D-C03`), and via a `70 mm` 4 mm PU jumper to `T3D-C02`. Total dead volume is **`3.42 mL`** (`1.82 mL` tube + `1.50 mL` headspace + `0.10 mL` gallery), giving **`τ_fill = 6.1 ms`** (`< 10 ms`) and **`τ_vent = 11.9 ms`** for crisp square dispense pulses. De-energising `V2` and `V3` vents the syringe headspace to atmosphere.

### PRS-T3D-R06 Dock interface (`PRS-DCK` rev B) — meets (I, A) `[E, F, CAD]`
* Ball plate `T3D-BPL` (`56 × 56 × 6 mm`), `3 × Ø6.000 mm` balls on `Ø40 mm`, N52 `Ø12 × 2 mm` magnet target at `C`, `T3D-PAD12` at `rel (-18, -3)` with **`4.7 kΩ 1%` ID resistor** (`V_ID = 1.055 V` [`1.041–1.070 V`], `+0.216 V` above code 2/3 midpoint `0.825 V` and `-0.283 V` below code 3/4 midpoint `1.353 V` `[E]`), `U1` flat seal boss, `U2` `Ø1.5 mm` bore + `≥ 0.8 µm Ra` seal flat, no 20-pin pads.
* Syringe barrel clears `DCK-BAR` (`y = -41.5`) by **`2.86 mm`** at post top (`z = 41.5`) `[F]`.
* **Exact OpenCascade BRep collision checks `[CAD]`:** Seated (`0` unexpected hits; 1 intended `conn12` pogo hit), lifted `+4.5 mm` (`0` hits), mid-slide `x = -17` (`0` hits), entry `x = -34` (`0` hits).

### PRS-T3D-R07 Arm changer & rack interface — meets (I, A) `[CAD]`
Carries standard `ATC-TP` at `Fz (0, -120, 49.5)` and unmodified `ARM-RCK` Class-D collar `RCK-M05` + `RCK-C03` Ø10 × 2 mm steel target. Exact BRep collision checks against `ARM-RCK.step` at slot 3 `(485, 675, 120)` yaw `-120°` (Layout E, ADR-0023): **`0 hits`** seated, `+5 mm` lift, and `+30 mm` lift `[CAD]`. Verified on the **`SW-ORC` strict twin** (`test_twin.py` 10/10 passed; `e2e-smoke` 15/15 and `tv1` 39/39 completed with **0 collisions** and updated `transits.json` geometry hash `75261918d8999a0d`).

### PRS-T3D-R08 Mass & CG — meets (I, A) `[CAD]`
Exact operational mass (including 3 cc syringe filled with 1.5 cc H20E paste `6.70 g`, `ATC-TP`, `RCK-M05`, `RCK-C03`, `T3D-PAD12`, balls, magnet, elbow/tube, and `5.0 g` fastener allowance; excluding `1.63 g` `T3D-CAP`): **`166.33 g`** (`≤ 250 g`, **`83.7 g` margin**). Combined with `ARM-ATC` master (`≤ 350 g`): **`516.3 g`** (`≤ 600 g`, `ARM-INT-R08`). Operational CG in `Fm`: **`(+0.93, +37.38, -7.02) mm`** (`y_Fm = 37.38 mm ≤ 65.0 mm` `ARM-RCK` R08 tipping ceiling).

### PRS-T3D-R09 Dock preload & structural stiffness — meets by analysis (T in 05) `[C, D]`
* **Preload & unloading margin `[C]`:** At worst-case low dock magnet (`24.1 N` − `5.2 N` constant 12-pin + seal forces = `18.90 N` net) and worst-case `4.0 bar(g)` `U2` air uplift (`2.43 N`) + tool weight (`1.72 N`) + contact (`0.10 N`): `3 × (1.72 + 0.10 + 2.43) = 12.73 N ≤ 18.90 N`, minimum ball reaction is **`5.60 N`**, and the exact **ball-unloading safety factor is `3.84×`** (`≥ 3.0×`).
* **Stiffness `[D]`:** `T3D-ARM` deflection under `0.10 N` is **`0.0011 µm`**. Supported by the `T3D-ARM` V-groove finger (`6.0 mm` unsupported span), the 32 G stainless cannula deflects **`0.078 µm`** under epoxy meniscus tension (`0.030 mN`) and **`0.78 µm`** under a `10×` conservative `0.30 mN` drag load (`≤ 5.0 µm`).

### PRS-T3D-R10 Wafer component keep-out & retract — meets (A, I) `[F]`
Outside the `6.00 mm` vertical needle tip at `OA`, the lowest tool feature is the `T3D-ARM` needle-support finger at `z = 6.80 mm` (`y = -6.0 mm`) and the Luer hub exit at `z = 8.88 mm` (`y = -15.0 mm`), clearing the wafer (`≥ 1.0 mm`) and `1.5 mm` placed components by **`≥ 5.3 mm`**. At `PRS-FST` Z retract (`≥ 3 mm`), the needle tip clears the wafer by `≥ 3.0 mm`.

### PRS-T3D-R11 Safety, chemical/sharps & design rules — meets (I)
* **IEC/UL 61010-1 & `DR-10`:** Off-tool 24 V DC SELV valve coils (`T3D-V02`); tool carries only the passive 4.7 kΩ ID resistor (zero hazardous voltage).
* **Fail-safe vent (`SAF-HAZ`):** De-energising `V2`/`V3` on E-stop or power loss vents the syringe headspace to atmosphere through the 3/2 exhaust ports, preventing unintended epoxy extrusion.
* **Sharps/drying guard:** Removable PETG cap `T3D-CAP` (`print-ad5m`, `1.63 g`) shields the blunt needle tip during manual handling.
* **Design rules:** `DR-01` metrology loop all milled 6061-T6 (`mill-carvera`); `T3D-PAD12` on `jlcpcb` (zero FR4/fiberglass on Carvera); `DR-09` metric A2 fasteners; `DR-11` no light emission.

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

All four structural 6061-T6 parts fit well inside the Carvera Air envelope (`300 × 200 × 130 mm`) and are routed to `mill-carvera`. `T3D-PAD12` is FR4 and **strictly routed to `jlcpcb`** (zero fiberglass on Carvera); `T3D-CAP` is printed on `print-ad5m` (not in metrology loop).

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `T3D-BPL` | 6061-T6, `59 × 59 × 7.5` | 2 setups (top/bottom), `2 × Ø2` dowel holes (`DR-08`) | `3 × Ø5.98` ball press holes: drill `5.8` + hand-ream `5.98`; `U1/U2` flats `≥ 0.8 µm Ra` (light polish); `U2` M5×0.8 hand-tapped | 1.45 h |
| `T3D-ADB` | 6061-T6, `51 × 60 × 12.0` | 2 setups (top/bottom), `2 × M3` holes (`DR-08`) | `30 × 30` M3 bolt pattern `±0.05 mm` (within Carvera `±0.005 mm` repeatability) | 2.41 h |
| `T3D-ARM` | 6061-T6, `32 × 42.1 × 43.7` | 2 setups (side profile + `30°` V-cradle bore on printed wedge) | `2 × Ø2 H7` dowel holes: drill `1.9` + hand-ream `2.00 H7`; V-cradle bore `±0.05 mm` | 3.72 h |
| `T3D-CLM` | 6061-T6, `28 × 14.5 × 13.9` | 1 setup (profile + `Ø11.2` saddle + M3/Ø2 cross-holes) | Non-critical clamp saddle `±0.1 mm` | 0.68 h |

*(Total `PRS-T3D` Carvera time = **8.26 h** (`8.3 h` rounded in `carvera_rev1.py`, P10 M4 queue).)*

## 4. Cost against allocation (AGENTS.md §4a)

* **Unit BOM cost:** **`$89.80`** (`bom.csv`, 16 lines, 0 unpriced) vs **allocation `$90.00`** (`00-program/bom/cost-allocations.md`, target-scaled `$47.00`) — **`$0.20` under allocation**.
* **Price basis of major lines:**
  * `T3D-V02` (2 × 3/2 NC 24 V exhausting solenoid valves, `SMC V114-5G / Airtac 3V1-06` class): **`$40.00`** (`45 %` of unit BOM; `ESTIMATE` matching `CTS-V09` `$20/ea`).
  * `T3D-STK` + `T3D-C08` (6061-T6 stock + `RCK-M05` collar stock share + steel target): **`$19.30`** (`ASSUMPTION`, offcut/plate class).
  * Pneumatic fittings/adapter (`T3D-C01` inline vacuum bleed `$6.50`, `T3D-C02` 3 cc air cap `$6.00`, `T3D-C03` M5 elbows `$3.60`, `T3D-C04` PU tube `$1.20`): **`$17.30`**.
  * Remaining COTS + PCB (`T3D-PAD12` `$4.00`, balls `$2.40`, N52 magnet `$2.50`, fasteners/thumbscrew `$3.50`, PETG cap `$0.80`): **`$13.20`**.
  * *(Precision regulator `IR1000` is already in cell utilities A11; disposable 3 cc syringes & 32 G blunt needles are program consumables.)*
* **MV cost-down lever (open question Q2):** Qualifying Airtac `3V1-06` / generic 24 V 3/2 solenoid valves (`$8/ea`, `-$24.00`), generic 3 cc air adapter (`$2.00`, `-$4.00`), generic fittings/bleed (`-$5.00`), shared 6061 bar offcut (`-$6.00`), and batched JLCPCB ID pad (`-$2.50`) reduces unit BOM from `$89.80` to **`~$48.30`** (matching the `$47.00` target-scaled allocation for `SYS-022`).

## 5. Open design questions (for 03-review)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | Series `V2`+`V3` on `U2` vs. separate `U1`/`U2` on tool | Putting `V2` (3/2 pressure pulse) and `V3` (3/2 suck-back) in series on the stationary PRS utility block into `U2` eliminates any on-tool valve, keeps `T3D` mass at `166.3 g`, gives `6.1 ms` rise time, and leaves `U1` dedicated to `PRS-T4N` nozzle vacuum (`V4`) with zero cross-talk. Requires confirming `PRS-T4N` blow-off (`V5`) shares `U2` cleanly via check/isolation valve at the PRS block. | Accept series `V2`+`V3` on `U2` with `U1` as a flat seal boss on `T3D-BPL`; confirm `U2` manifold tee with `PRS-T4N` during `PRS-T4N` design (`MCORE-31`). |
| Q2 | Valve sourcing & MV cost-down | `T3D-V02` at `$20/ea` (`$40`) puts rev-1 BOM at `$89.80` vs `$90` allocation (`$47` target-scaled). | Keep `$20/ea` SMC/Airtac baseline for rev-1; qualify `$8/ea` Airtac `3V1-06` + generic fittings for MV cost-down to `~$48.30`. |
| Q3 | Pre-bent 1.0 in 32 G stainless needle vs. commercial 45°/90° tip | Bending a standard 1.0 in 32 G stainless blunt needle in a simple 3D-printed bending jig gives exact `15.3 mm` angled + `6.0 mm` vertical geometry at `$0.25/tip` with zero reusable wetted parts, registered on `T3D-ARM`'s V-groove finger. | Keep 1.0 in bent 32 G needle + printed bending jig (designed in `04-build`) and verify bend repeatability (`≤ ±0.15 mm`) and `CV ≤ 10 %` on H20E in `05-verification`. |
| Q4 | Manual inline needle-bleed (`T3D-C01`) vs. dedicated vacuum regulator | A `$6.50` inline needle-bleed (`T3D-C01`) throttles the `-70 kPa(g)` header to `-8 kPa(g)` for `V3` suck-back; a precision vacuum regulator (`SMC IRV10`, `~$45`) would push the unit over its `$90` allocation. | Keep inline needle-bleed `T3D-C01` tuned at commissioning with a vacuum gauge (`-8 ± 2 kPa`); upgrade to `IRV10` only if `05-verification` shows sensitivity to header vacuum ripple. |
