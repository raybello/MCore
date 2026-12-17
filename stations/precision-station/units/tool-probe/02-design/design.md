# PRS-T2P · Probe tool (16-needle probe card) — Design

Plane: [MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/) (PRS-T2P). Gate: M4 (visual mock-up freeze MV).
Author: `agent:gemini-prs-t2p`, 2026-12-17.
Requirements: [requirements.md](../01-requirements/requirements.md) (`PRS-T2P-R01`…`PRS-T2P-R12`).
Shared parameters: [t2p_params.py](calcs/t2p_params.py).
Calculations: [t2p_calcs.py](calcs/t2p_calcs.py) → [t2p_calcs_output.txt](calcs/t2p_calcs_output.txt) (section letters in brackets, e.g. `[A]`).
Parametric CAD & BRep checks: [t2p_cad.py](cad/t2p_cad.py) → [t2p_cad_output.txt](cad/t2p_cad_output.txt) `[CAD]`.

## 1. Concept & coordinate frames

`PRS-T2P` is a fixed-dock **16-needle cantilever probe tool** that contacts the standard `ICD-05` 2 × 8 DFT pad array (`300 × 300 µm` pitch, `150 × 150 µm` Au pads) when the wafer is positioned beneath it by `PRS-CXY` + `PRS-FST`.

* **Local export frame `Fm`** (ADR-0018, matching `ARM-ATC` and `ARM-RCK` slot 2): origin at interface T on the `ATC-TP` tool-plate axis, `+Z` up toward the arm master, `+Y` toward the dock ball-circle centre `C = Fm (0, +60, -9.5)` and optical axis `OA = Fm (0, +120, -49.5)`.
* **Docked PRS station frame `Fz`**: `x_Fz = x_Fm`, `y_Fz = y_Fm - 120.0`, `z_Fz = z_Fm + 49.5`. When docked in `PRS-DCK` rev B, the 16-needle array centroid lands at `OA = Fz (0, 0, 0)` on the wafer focal plane `H_w`.
* **Parked in `ARM-RCK` slot 2**: `position: [290.0, 310.0, 306.18]`, `rotation: [0, 0, -90]` (plate top at deck `z = 120.0 mm`).

```
 Side view (YZ, docked frame Fz, mm; OA = (0,0,0) on wafer focal plane)
                                                                       objective Ø34, front z = 34.0
  z=49.5  ┌──── ATC-TP Ø50 ────┐                                              ┌───────────┐
  z=45.5  │   RCK-M05 collar   │  ┌─────── T2P-BPL 56×56×6 ───────┐          │  PRS-OPT  │
  z=39.5  └─┬────────────────┬─┘  └─●────[PAD12]──[MAG]──[PAD20]─●┘          └─────┬─────┘ z=34.0
            └── T2P-ADB ─────┴──────┘   (protrudes 1.2 mm)  │ T2P-ARM              │ ≥ 18 mm clear
                (clears RCK yoke                            │ column (y -38..-32)  │ even at +4.5 mm
                 & DCK-BAR)                                 └───────┐              │ rev-B lift
  z=18.0                                                            └─── spine ──┐ │
  z=6.0                                                                  13° PCB ┴─┤
  z=2.8                                                                     EPX ───┴── 16 W needles
  z=0.0  ─────────────────────────────────────────────────────────────────────── wafer ──▼▼── OA (0,0)
          y = -120 (ATC-TP)           y = -60 (dock C)      y = -35      y = -6.5     y = 0
```

### Architecture highlights
1. **Standard ICD-02 / PRS-DCK rev B ball plate (`T2P-BPL`, milled 6061-T6):** 56 × 56 × 6 mm, 3 × Ø6.000 mm 52100 G10 balls on Ø40 mm, N52 Ø12 × 2 mm preload magnet target, flush 12-pin ID pad PCB (`T2P-PAD12`, 2.2 kΩ 1% code 2), protruding 20-pin probe pad PCB (`T2P-PAD20`, 1.20 mm proud of `BPL_Z0` to compress the dock's 20-pin spring pins by 0.70 mm), and flat U1/U2 seal areas.
2. **Non-interfering ICD-04 + `RCK-M05` adapter bracket (`T2P-ADB`, milled 6061-T6):** bolts underneath the unmodified `ARM-RCK` Class-D collar `RCK-M05` (`4 × M3` on the 30 mm square into `ATC-TP`), stays inside the `r = 31 mm` rack yoke bore (`y_Fm ≤ 18.5`, 1.5 mm in front of `DCK-BAR`), rises around the outside of `RCK-M05`'s Ø48 disc, and joins `T2P-BPL` via a central 14 mm tongue passing cleanly between `DCK-BAR`'s front lead-in posts (`x = ±8..±16`).
3. **Rear-mounted carrier arm (`T2P-ARM`, milled 6061-T6):** column at `Fz y = -38..-32` (3.5 mm behind `DCK-BAR` rev B back edge `y = -41.5`) so the tool slides in from `-X` with `+4.5 mm` lift (`PRS-DCK` rev B side slide-in) with zero collision; carries a stiff spine and a `13°` tilted probe-card cradle with `2 × M2.5` screws and `2 × Ø2 mm` alignment dowels for `< 5 min` probe-card replacement.
4. **Replaceable 16-needle cantilever probe card (`T2P-PCB`, 4-layer FR4 ENIG on `jlcpcb`):** carries 16 tapered Ø0.25 mm tungsten needles (`2 × 8` at `300 × 300 µm` pitch, `L_free = 7.5 mm`, `h_tip = 0.90 mm`, `13°` tilt) potted in a high-resistivity epoxy ridge (`T2P-EPX`), active driven guard rings around column 8 high-Z lines (`P7/P8/P15/P16`), and a low-profile 20-pin 0.5 mm FFC ZIF connector (`T2P-FFC`) routing cleanly up `T2P-ARM` to `T2P-PAD20`.

### Visuals
* [t2p_iso.png](img/t2p_iso.png) — Isometric & orthographic views of `PRS-T2P` operational assembly.
* [t2p_underside.png](img/t2p_underside.png) — Underside view showing 16-needle array, `T2P-PCB`, `T2P-PAD20` (protruding 1.20 mm), `T2P-PAD12`, N52 target, and `RCK-M05` collar.
* [t2p_docked_prs.png](img/t2p_docked_prs.png) — `PRS-T2P` docked on `PRS-DCK` rev B under `PRS-OPT` objective (showing 22.5 mm docked / 18.0 mm lifted clearance).
* [t2p_rack_slot2.png](img/t2p_rack_slot2.png) — `PRS-T2P` parked in `ARM-RCK` slot 2 `(290, 310)`, deck `z = 120`, yaw `-90°`.

## 2. Requirement-by-requirement verification

### PRS-T2P-R01 Needles — meets (I) `[A, CAD]`
16 tapered tungsten needles (`Ø0.25 mm` shank, `4.5 mm` uniform + `3.0 mm` conical taper to `Ø0.080 mm` at the bend, `0.90 mm` vertical tip stub tapering to `≤ 10 µm` tip radius), arranged in `2 × 8` at **300 µm X pitch and 300 µm Y row pitch** (closing `ICD-05` open item `05-1`). Row B is tiered `+0.45 mm` above Row A at the epoxy support ridge and fans out from `0.30 mm` pitch at the tips to `1.25 mm` pitch at the PCB solder pads. At `1.0 mm` back from the tips, needle diameter is `137 µm`, leaving **`163 µm` air gap** between adjacent needles on the 300 µm X pitch `[A]`.

### PRS-T2P-R02 Planarity / alignment — meets by design (T in 05) `[A, B]`
All 16 needle tips are assembled on a planarization/alignment jig (glass optical flat + microscope) before curing the low-shrinkage epoxy ridge (`T2P-EPX`), then fine-trimmed to within `±10 µm` Z coplanarity and `±10 µm` XY. At `±10 µm` Z planarity, individual needle forces span `20.8–31.2 mN` (all well above the ~15 mN Au contact-breaking threshold and well below yield) `[A]`.

### PRS-T2P-R03 Contact & scrub — meets by analysis (T in 05) `[A, B]`
* **Touchdown force & scrub `[A]`:** Exact integrated tapered Euler-Bernoulli cantilever stiffness `k_z = 0.520 N/mm` (`519.6 mN/mm`). At `50 µm` vertical over-travel, nominal force is **`26.0 mN/needle`** (`20.8–31.2 mN` across `±10 µm` planarity). Horizontal scrub is `11.5 µm` (tilt) + `13.8 µm` (tip rotation `0.877°`) = **`25.3 µm` nominal** (`30.4 µm` worst-case at `+10 µm` planarity), comfortably below the **`≤ 40 µm`** limit (closing `ICD-05` open item `05-2`).
* **Pad margin `[B]`:** Half pad `75 µm` − `10 µm` XY − `5 µm` registration − `10 µm` tip radius = `50.0 µm` available → **`24.7 µm` nominal pad margin** (`19.6 µm` worst-case `≥ 10 µm`).
* **Contact resistance `[B]`:** At conservative minimum force (`20.8 mN`, Au hardness `0.7 GPa`), Holm contact radius `a = 3.07 µm` → constriction `6.5 mΩ` + 200 nm Au film spreading `61.0 mΩ` + W needle bulk `43.8 mΩ` + 30 mm PCB trace `59.0 mΩ` + 50 mm FFC `81.9 mΩ` + dock spring pin + clean-Au film allowance `100.0 mΩ` = **`0.352 Ω` total** (`< 1.0 Ω` target; 4-wire Kelvin pairs per `ICD-05` §5.3 remove trace/FFC/pogo resistance for precision R measurements).

### PRS-T2P-R04 Wiring & guarding — meets by analysis (T in 05) `[E]`
All 20 probe-connector lines (`16` needles + `2` active guards `GUARD_A`/`GUARD_B` + `2` `GND/SHIELD`) route from `T2P-PCB` via a 50 mm 20-pin 0.5 mm-pitch polyimide FFC (`T2P-FFC`) to `T2P-PAD20` (`7.6 × 28.0 × 1.6 mm`, ENIG pads protruding `1.20 mm` below `T2P-BPL` underside at `rel (+12, -12)` to compress `PRS-DCK`'s 20-pin spring pins by `0.70 mm`).
* **Pinout & active guarding `[E]`:** On `T2P-PCB` (4-layer FR4 ENIG, `jlcpcb`), high-Z isolation lines (`P7`, `P15` and guard-capable column 8 `P8`, `P16` per `ICD-05` §5.3 R5) are enclosed on top, bottom, and inner layers by driven guard rings (`GUARD_A`, `GUARD_B`) and separated on `T2P-FFC` by alternating guard/shield conductors.
* **Leakage budget `[E]`:** Unguarded humid FR4 at `10 V` would leak `~0.50 nA` (consuming the entire `ELC-TMB` budget). With `ELC-TMB` unity-gain driven guard (`|ΔV_guard| ≤ 2 mV`), total probe-card + FFC + spring-pin leakage drops to **`0.32 pA` nominal (`3.2 pA = 0.0032 nA` with 10× contamination margin)**, `> 60×` below the `0.20 nA` probe-card budget and well inside the `0.50 nA` system budget for `1 GΩ ±10 %` isolation tests (`SYS-009`).

### PRS-T2P-R05 Visibility & optical clearance — meets (I, A) `[F, CAD]`
* **Live optical view `[F]`:** `T2P-PCB` sits at `13°` tilt with its front edge at `Fz y = -6.5 mm` (`z = 2.8 mm`). The `PRS-OPT` NA `0.28` ray cone (`16.26°` half-angle) has radius `1.28 mm` at `z = 4.4 mm`, leaving **`5.22 mm` clearance** from the optical axis cone and **`4.82 mm` clearance** from the `F1/F2` local-fiducial cones (`±1.5, ∓0.4 mm`) → **100 % unobstructed** view of the needle tips and fiducials.
* **Objective barrel clearance `[F, CAD]`:** Highest tool feature under the `Ø34 mm` objective barrel (`z = 34.0 mm` front) is `z = 11.5 mm` → **`22.5 mm` docked clearance** and **`18.0 mm` clearance during the `+4.5 mm` `PRS-DCK` rev B slide-in lift** (`≥ 2.0 mm` required). BRep intersection with the `Ø36, z ≥ 32 mm` keep-out cylinder is **`0.000 mm³`** docked and lifted `[CAD]`.

### PRS-T2P-R06 Wear & serviceability — meets by analysis (T in 05) `[A]`
At `50 µm` over-travel, peak tungsten bending stress is **`123.7 MPa`** (`SF = 12.1×` vs `1500 MPa` drawn W yield); even at `100 µm` (`2×` over-travel overload) stress is `247.5 MPa` (`SF = 6.1×`), strictly elastic with effectively infinite fatigue life (`>> 5 000` touchdowns). Replacing a worn probe card requires flipping one 20-pin ZIF latch and removing `2 × M2.5` screws (`< 2 min` mechanical swap, re-registered on `2 × Ø2 mm` dowels, followed by camera WP calibration).

### PRS-T2P-R07 Dock interface (PRS-DCK rev B) — meets (I, A) `[E, CAD]`
* Ball plate `T2P-BPL` (`56 × 56 × 6 mm`), `3 × Ø6.000 mm` balls on `Ø40 mm` at `270°/30°/150°` (`z = 40.000`), N52 `Ø12 × 2 mm` magnet target at `C`, `T2P-PAD12` at `rel (-18, -3)` with `2.2 kΩ 1%` ID resistor (`V_ID = 0.595 V` [`0.585–0.605 V`], well centred between code 1/2 midpoint `0.448 V` and code 2/3 midpoint `0.825 V` `[E]`), `T2P-PAD20` protruding `1.20 mm` at `rel (+12, -12)`, and flat U1/U2 seal areas at `rel (21, -3)` and `rel (21, -11)`.
* **Exact OpenCascade BRep collision checks `[CAD]`:**
  * Seated on `PRS-DCK_revB_assembly.step`: **0 unexpected hits** (only intended spring-pin compression on `conn12` and `conn20`).
  * Lifted `+4.5 mm`, mid-slide (`x = -17, z = +4.5`), and entry (`x = -34, z = +4.5`): **0 hits**.

### PRS-T2P-R08 Arm changer & rack interface — meets (I, A) `[CAD]`
Carries standard `ATC-TP` at `Fz (0, -120, 49.5)` (preserving the `≥ 28 mm` B601-DM wrist clearance to `PRS-OPT`) and unmodified `ARM-RCK` Class-D collar `RCK-M05` + `RCK-C03` Ø10 × 2 mm steel target. Exact BRep collision checks against `ARM-RCK.step` at slot 2 `(290, 310, 120)` yaw `-90°`: **0 hits seated, at `+5 mm` lift, and at `+30 mm` lift** `[CAD]`.

### PRS-T2P-R09 Mass & CG — meets (I, A) `[G, CAD]`
Exact BRep operational mass (including `ATC-TP`, `RCK-M05`, `RCK-C03`, PCBs, balls, magnet, needles, and `6.0 g` fastener allowance; excluding `1.70 g` `T2P-CAP`): **`150.77 g`** (`≤ 250 g`, `99.2 g` margin). Combined with `ARM-ATC` master (`≤ 350 g`): **`500.8 g`** (`≤ 600 g`, `ARM-INT-R08`). Operational CG in `Fm`: **`(+0.08, +34.49, -10.80) mm`** (`y_Fm = 34.49 mm ≤ 65.0 mm` `ARM-RCK` R08 tipping ceiling).

### PRS-T2P-R10 Touchdown force & structural stiffness — meets by analysis (T in 05) `[A, C, D]`
* **Touchdown force (closing `ICD-02` 02-4) `[A, C]`:** Total 16-needle vertical force at `50 µm` over-travel is **`0.416 N`** (`0.499 N` worst-case `+10 µm` planarity), **`3.8×` below** the `1.60 N` `PRS-DCK` budget. At worst-case low dock magnet (`24.1 N` − `11.2 N` constant spring/seal forces = `12.90 N` net), `3 × (W + F_tot) = 5.69 N ≤ 12.90 N`, minimum ball reaction is `3.02 N`, and the **ball-unloading safety factor is `9.7×`** (`≥ 3.0×`). Load is `0.42 N` vs `> 5 N` `PRS-FST` holding capacity.
* **Structural stiffness `[D]`:** Under full worst-case 16-needle load (`0.499 N`), tool body vertical deflection is **`1.11 µm`** (`0.58 µm` column + `0.03 µm` spine + `0.49 µm` FR4 PCB, `≤ 5.0 µm` target; `1.62 µm` incl. `PRS-DCK` = `3.2 %` of `50 µm` over-travel). Lateral deflection (`µ = 0.3`) is **`0.26 µm` body / `0.52 µm` incl. dock** (`≤ 2.0 µm` target).

### PRS-T2P-R11 Wafer component keep-out — meets (A, I) `[F]`
Closing `ICD-05` open item `05-3`: at `13°` tilt with `h_tip = 0.90 mm`, needle height at the `-Y` keep-out boundary (`y = -3.0 mm`) is **`1.56 mm`** (clearing `1.50 mm` tall SOIC-8/SOT-23/0603/0402 parts by `+0.06 mm`), `T2P-EPX` is at `z = 2.40 mm` (`y = -7.3 mm`, `+0.90 mm` clearance), and `T2P-PCB` front edge is at `z = 2.80 mm` (`y = -6.5 mm`, `+1.30 mm` clearance). On `+Y`, `+X`, and `-X` beyond the needle tips there is zero hardware below `z = 11 mm`, so the `1.0 mm` keep-out is met with wide margin. (Note: if taller components `> 1.5 mm` are placed near `-Y`, `ICD-05` §5.4 keep-out can be widened to `4.0 mm` where needles reach `z = 1.79 mm`; flagged in review Q2.)

### PRS-T2P-R12 Safety, ESD & design rules — meets (I)
* **IEC/UL 61010-1 & `DR-10`:** Maximum voltage on any line is `±10 V` (`ELC-TMB-R01`, SELV, non-hazardous live).
* **ESD bonding:** `T2P-PAD20` `GND/SHIELD` pins (19–20) bond directly to `T2P-BPL` via a plated mounting hole and M2 screw, tying the 6061-T6 chassis to the `ELC-TMB` reference ground so no floating metal approaches thin-film Au DUTs.
* **Sharps protection:** Removable PETG cap `T2P-CAP` (`print-ad5m`, `1.70 g`) clips over `T2P-PCB` front edge to guard all 16 sharp tungsten needles during manual handling.
* **Design rules:** `DR-01` metrology loop all milled 6061-T6; `DR-08` 1/8 in tool radii & dowel re-registration; `DR-09` metric A2 fasteners only; `DR-11` no light emission; zero fiberglass/FR4 on Carvera.

## 3. Carvera-milled parts (rev 1, AGENTS.md §3b)

All three structural 6061-T6 parts fit well inside the Carvera Air envelope (`300 × 200 × 130 mm`) and are routed to `mill-carvera` to avoid external CNC lead times. All three PCBs (`T2P-PCB`, `T2P-PAD20`, `T2P-PAD12`) are FR4 and **strictly routed to `jlcpcb`** (zero fiberglass on Carvera). `T2P-CAP` is printed on `print-ad5m` (not in metrology loop).

| Part | Material & stock (mm) | Setups & re-registration | Critical tolerances & Carvera fallback | Est. machine time |
|---|---|---|---|---|
| `T2P-BPL` | 6061-T6, `59 × 59 × 7.5` | 2 setups (top/bottom), `2 × Ø2` dowel holes (`DR-08`) | `3 × Ø5.98` ball press holes: drill `5.8` + hand-ream `5.98` (fallback: hand reamer); U1/U2 flats `≥ 0.8 µm Ra` (light polish) | 1.42 h |
| `T2P-ADB` | 6061-T6, `51 × 60 × 12.0` | 2 setups (top/bottom), `2 × M3` holes (`DR-08`) | `30 × 30` M3 bolt pattern `±0.05 mm` (within Carvera `±0.005 mm` repeatability) | 2.41 h |
| `T2P-ARM` | 6061-T6, `31 × 25.2 × 34.1` | 2 setups (side profile + `13°` cradle face on printed wedge) | `2 × Ø2 H7` probe-card dowel holes: drill `1.9` + hand-ream `2.00 H7`; `13° ± 0.5°` angle non-critical (tips planarized on jig) | 1.82 h |

*(Total `PRS-T2P` Carvera time = **5.65 h** (`5.7 h` rounded in `carvera_rev1.py`, P9 M4 queue).)*

## 4. Cost against allocation (AGENTS.md §4a)

* **Unit BOM cost:** **`$249.60`** (`bom.csv`, 16 lines, 0 unpriced) vs **allocation `$250.00`** (`00-program/bom/cost-allocations.md`, target-scaled `$131.00`) — **`$0.40` under allocation**.
* **Price basis of major lines:**
  * `T2P-C01` (2 × Fine Science Tools `10130-10`, 20 tungsten needles Ø0.25 mm): **`$195.00`** (78 % of unit BOM; `LISTING` price, `finescience.com`).
  * `T2P-PCB` + `T2P-PAD20` + `T2P-PAD12` (3 JLCPCB ENIG PCBs): **`$17.00`** (`ASSUMPTION`, batched with PRS/ELC orders).
  * `T2P-STK` + `T2P-C08` (6061-T6 stock + `RCK-M05` collar stock share + steel target): **`$19.30`** (`ASSUMPTION`, offcut/plate class).
  * Remaining COTS (balls, N52 magnet, ZIFs, FFC, epoxy, fasteners, PETG cap): **`$18.30`**.
* **MV cost-down lever (open question Q1):** Replacing retail FST `10130-10` packs (`$9.75/needle`) with bulk semiconductor cantilever tungsten probe needles (Signatone SE-T / Wentworth / Accuprobe class, Ø0.25 × 38 mm, 5 µm tip, `$2.50–$4.00/needle` in qty 25–50) reduces `T2P-C01` from `$195` to **`$60–$80`**, cutting unit cost to **`$115–$135`** (meeting the `$131` target-scaled allocation for `SYS-022`).

## 5. Open design questions (for 03-review)

| # | Topic | Question / Trade-off | Recommendation |
|---|---|---|---|
| Q1 | Needle sourcing & MV cost-down | Retail FST `10130-10` (`$195` for 20 needles) puts BOM at `$249.60` vs `$250` allocation (`$131` target-scaled). | Keep FST `10130-10` as rev-1 prototype baseline (fast US stock, 7-day lead); qualify bulk semiconductor tungsten needles (`$2.50–$4/ea`) for the MV cost-down to `$115–$135`. |
| Q2 | `-Y` component keep-out margin (`ICD-05` 05-3) | At `y = -3.0 mm`, needles sit at `z = 1.56 mm` (`+0.06 mm` over a `1.5 mm` SOIC-8). | Accept `3.0 mm` keep-out for 0402/0603/SOT-23 (`≤ 1.1 mm` tall) or widen `ICD-05` §5.4 `-Y` keep-out to `4.0 mm` (`z = 1.79 mm`, `+0.29 mm` margin) for SOIC-8; raise `PGM-REQ` intake if `4.0 mm` is preferred. |
| Q3 | 20-pin FFC vs micro-coax harness | 50 mm polyimide FFC with alternating guard pins gives `3.2 pA` guarded leakage and `< 2 min` ZIF swaps; micro-coax would be bulkier and require soldering. | Keep 20-pin 0.5 mm FFC + ZIF connectors; verify guarded leakage `< 0.2 nA` on first article in `05-verification`. |
| Q4 | Manual needle-planarization jig | Achieving `±10 µm` Z/XY coplanarity on 16 hand-potted needles requires a simple glass-flat + microscope assembly fixture in `04-build`. | Design and 3D-print/mill a low-cost alignment comb + glass-flat fixture during `04-build` (reuses `PRS-OPT` microscope for live inspection during potting). |
