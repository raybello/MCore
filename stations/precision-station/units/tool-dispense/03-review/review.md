# PRS-T3D · Dispense tool (time-pressure, conductive epoxy) — Design Review

Plane: [MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/) (PRS-T3D).
Gate: `03-review` (human / PM gate — **passed** by PM under owner delegation, `raybello`, 2026-12-17).
Submitted by: `agent:gemini-prs-t3d`, 2026-12-17.
Reviewed design: [design.md](../02-design/design.md), [bom.csv](../02-design/bom.csv), [t3d_calcs_output.txt](../02-design/calcs/t3d_calcs_output.txt), [t3d_cad_output.txt](../02-design/cad/t3d_cad_output.txt).

## 1. Pre-review summary (key verified numbers)

| Metric | Target | Design value | Status |
|---|---|---|---|
| Operational mass (incl. 1.5 cc H20E, `ATC-TP`, `RCK-M05`) | ≤ 250 g (≤ 600 g w/ master) | **166.33 g** (516.3 g w/ master) | MET (`83.7 g` margin) |
| Operational CG (`Fm`) | `y_Fm ≤ 65 mm` | `(+0.93, +37.38, -7.02) mm` | MET |
| Dispense flow (H20E, 32G × 25.3 mm, 2.5 bar) | Ø 100–300 µm dots, CV ≤ 10 % | `12.49 nL/s` (`122 ms` for Ø200 µm), **RSS CV 5.12 %** | MET |
| Anti-drool suck-back (`V3`) | Prevents drool, no air ingestion | **`-8.0 kPa(g)`** (head `1.61 kPa`, ingestion `-24.0 kPa`) | MET |
| Pneumatic rise time (`V2`+`V3` series on `U2`) | Crisp pulse (`< 10 ms`) | **`τ_fill = 6.1 ms`** (`3.42 mL` dead vol) | MET |
| Dock unloading margin (`PRS-DCK` rev B, 4 bar on `U2`) | ≥ 3.0× | **`3.84×`** (`R_min = 5.60 N`) | MET |
| `PRS-OPT` objective clearance (docked / +4.5 mm lift) | ≥ 2.0 mm | **7.70 mm / 5.10 mm** (`0` BRep hits) | MET |
| `OPT-BODY` / `DCK-BAR` / `ARM-RCK` slot 3 clearance | 0 collisions | **`26.97 mm` / `2.86 mm` / `0` BRep hits** | MET |
| `SW-ORC` strict twin (`test_twin`, `e2e-smoke`, `tv1`) | 0 collisions, lean GLB `< 350 KB` | **10/10, 15/15, 39/39 PASS**; `PRS-T3D.glb` **235 KB** (9,664 faces) | MET |
| Unit BOM cost vs allocation (`cost-allocations.md`) | ≤ $90.00 ($47 target-scaled) | **`$89.80`** (`$0.20` under; MV lever → `~$48.30`) | MET |
| Carvera Air rev-1 milling time (4 × 6061 parts, P10) | Carvera-first, 0 FR4 on Carvera | **8.26 h** (`8.3 h` rounded; `T3D-PAD12` on `jlcpcb`) | MET |

## 2. Design review questions (for PM decision)

| # | Topic | Question / Trade-off | Recommendation | PM decision |
|---|---|---|---|---|
| Q1 | Series `V2`+`V3` on `U2` vs. dual-port `U1`+`U2` on tool | Putting `V2` (3/2 pressure pulse) and `V3` (3/2 suck-back) in series on the stationary PRS utility block into `U2` avoids any on-tool valve, keeps mass at `166.3 g` and rise time at `6.1 ms`, and leaves `U1` dedicated to `PRS-T4N` nozzle vacuum (`V4`) with zero cross-talk. | Accept series `V2`+`V3` on `U2` with `U1` as a flat seal boss on `T3D-BPL`; confirm `U2` tee with `PRS-T4N` blow-off (`V5`) during `MCORE-31`. | **Approved (2026-12-17, PM):** Series `V2`+`V3` on `U2` with `U1` flat seal boss; confirm `U2` tee with `PRS-T4N` blow-off (`V5`) during `MCORE-31`. |
| Q2 | Valve sourcing & MV cost-down | `T3D-V02` at `$20/ea` (`$40`) puts rev-1 BOM at `$89.80` vs `$90` allocation (`$47` target-scaled). | Keep `$20/ea` SMC/Airtac baseline for rev-1; qualify `$8/ea` Airtac `3V1-06` + generic fittings for MV cost-down to `~$48.30`. | **Approved (2026-12-17, PM):** Keep `$20/ea` SMC/Airtac rev-1 baseline (`$89.80 <= $90.00`); document Airtac `3V1-06` (`$8/ea`) + generic fittings as MV cost-down lever (`~$48.30`). |
| Q3 | Pre-bent 1.0 in 32 G needle + printed jig | Bending a standard 1.0 in 32 G stainless blunt needle in a printed jig gives exact `15.3 mm` angled + `6.0 mm` vertical tip at `$0.25/tip` with zero reusable wetted parts, registered on `T3D-ARM`'s V-groove finger. | Keep 1.0 in bent 32 G needle + printed bending jig (designed in `04-build`) and verify bend repeatability (`≤ ±0.15 mm`) and `CV ≤ 10 %` on H20E in `05-verification`. | **Approved (2026-12-17, PM):** Keep 1.0 in bent 32 G needle + printed bending jig (`04-build`); verify `≤ ±0.15 mm` bend repeatability and `CV ≤ 10 %` on H20E in `05-verification`. |
| Q4 | Inline needle-bleed (`T3D-C01`) vs. vacuum regulator | `$6.50` inline needle-bleed throttles `-70 kPa(g)` header to `-8 kPa(g)` for `V3` suck-back; a precision vacuum regulator (`SMC IRV10`, `~$45`) would exceed the `$90` allocation. | Keep inline needle-bleed `T3D-C01` tuned at commissioning (`-8 ± 2 kPa`); upgrade to `IRV10` only if `05-verification` shows sensitivity to header vacuum ripple. | **Approved (2026-12-17, PM):** Keep inline needle-bleed `T3D-C01` tuned at commissioning (`-8 ± 2 kPa`); upgrade to `SMC IRV10` only if `05-verification` shows header ripple sensitivity. |

## 3. Pre-review checklist & findings

| # | Finding / Check | Severity | Resolution |
|---|---|---|---|
| 1 | Unsupported 15.3 mm 32 G cannula would deflect excessively under minor drag/handling loads | Medium | Resolved in `02-design`: added slender `T3D-ARM` V-groove needle-support finger reaching `y = -6.0 mm` (`6.0 mm` unsupported span → `0.078 µm` nominal / `0.78 µm` 10× drag deflection, `≤ 5 µm`). |
| 2 | `PRS-T3D.glb` mesh hygiene for `SW-ORC` twin CI speed | High | Resolved in `02-design`: modelled bent needle as 4-sided planar prisms and PU air jumper as 8-sided polygonal segments → `PRS-T3D.glb = 235 KB` (9,664 faces); `e2e-smoke` + `tv1` complete in `3m38s`. |
| 3 | Carvera-first & no-FR4 compliance (`AGENTS.md` §3b) | Info | Verified: 4 structural 6061-T6 parts (`T3D-BPL`, `T3D-ADB`, `T3D-ARM`, `T3D-CLM`) on `mill-carvera` (`8.26 h`, `unit_cost_usd = 0.00` with stock in `T3D-STK`), `T3D-PAD12` on `jlcpcb`, `T3D-CAP` on `print-ad5m`. |
