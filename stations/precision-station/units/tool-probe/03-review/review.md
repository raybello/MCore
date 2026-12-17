# PRS-T2P · Probe tool (16-needle probe card) — Design Review Package

Plane: [MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/) (PRS-T2P). Gate: M4 (visual mock-up freeze MV).
Prepared by: `agent:gemini-prs-t2p`, 2026-12-17.
Status: **PASSED (PM Design Review approved under owner delegation, 2026-12-17)** — advancing to `04-build`.

## 1. Review package summary

| Item | Result | Requirement / Target | Status |
|---|---|---|---|
| Operational mass (excl. `T2P-CAP`) | **150.77 g** (500.8 g w/ `ARM-ATC` master) | ≤ 250 g (`PRS-T2P-R09`), ≤ 600 g (`ARM-INT-R08`) | MET |
| Operational CG (`Fm`) | **(+0.08, +34.49, −10.80) mm** | `y_Fm ≤ 65.0 mm` (`ARM-RCK` R08) | MET |
| Needle force @ 50 µm OT | **26.0 mN/needle**, **0.416 N total** (`0.499 N` worst `+10 µm`) | ≤ 1.60 N (`PRS-T2P-R10`, closes `ICD-02` 02-4) | MET |
| Scrub length @ 50 µm OT | **25.3 µm nominal** (`30.4 µm` worst `+10 µm`) | ≤ 40 µm (`PRS-T2P-R03`, closes `ICD-05` 05-2) | MET |
| Contact resistance (2-wire) | **0.352 Ω** (`20.8 mN` min force, Au `0.7 GPa`) | < 1.0 Ω (`PRS-T2P-R03`) | MET |
| Dock unloading margin | **9.7×** at min magnet (`24.1 N` − `11.2 N` const) | ≥ 3.0× (`PRS-DCK-R03`, `PRS-T2P-R10`) | MET |
| Tool body stiffness | **1.11 µm** vertical (`1.62 µm` w/ dock), **0.26 µm** lateral (`0.52 µm` w/ dock) | ≤ 5.0 µm vert / ≤ 2.0 µm lat (`PRS-T2P-R10`) | MET |
| Active-guarded leakage @ 10 V | **3.2 pA** (`0.0032 nA` w/ 10× margin) | ≤ 0.20 nA probe budget / ≤ 0.50 nA system (`PRS-T2P-R04`) | MET |
| Optical & objective clearance | **5.22 mm** to OA cone, **22.5 mm** docked / **18.0 mm** lifted (`+4.5 mm`) | ≥ 2.0 mm (`PRS-T2P-R05`) | MET |
| BRep collision checks | **0 unexpected hits** on `PRS-DCK` rev B (seated + slide-in), `PRS-OPT`, `ARM-RCK` slot 2 | Zero collision (`PRS-T2P-R07`, `R08`) | MET |
| BOM cost vs allocation | **`$249.60`** (0 unpriced) vs **`$250.00`** allocation (`$131` target-scaled) | ≤ `$250.00` (`AGENTS.md` §4a) | MET |
| Carvera Air rev-1 time | **5.65 h** (`T2P-BPL` 1.42 h, `T2P-ADB` 2.41 h, `T2P-ARM` 1.82 h; zero FR4 on Carvera) | `mill-carvera` envelope & material rules (`AGENTS.md` §3b) | MET |

## 2. Design Review Questions (for PM / Owner decision)

| # | Question | Options / Trade-off | Recommendation | Decision |
|---|---|---|---|---|
| Q1 | **Needle sourcing & MV cost-down:** Retail Fine Science Tools `10130-10` (`$195.00` for 20 needles = 78 % of BOM) lands at `$249.60` vs `$250.00` allocation, above the `$131` target-scaled MV target. | (a) Keep FST `10130-10` for rev-1 build (fast US stock) and qualify bulk semiconductor cantilever needles (`$2.50–$4/ea`, Signatone/Wentworth class) for MV cost-down to `$115–$135`. (b) Switch to bulk semiconductor needles now (2–3 wk RFQ lead). | **(a)** — keeps M4 build de-risked while documenting a `$115–$135` MV cost-down lever. | **Approved (a)** (PM under owner delegation, 2026-12-17) |
| Q2 | **`-Y` component keep-out (`ICD-05` 05-3):** At `y = -3.0 mm` (`ICD-05` §5.4 proposal), the 13°-tilted needles sit at `z = 1.56 mm`, giving `+0.06 mm` vertical clearance above a `1.5 mm` tall SOIC-8 (vs `+0.46 mm` over 0402/0603/SOT-23 `≤ 1.1 mm`). | (a) Keep `3.0 mm` keep-out for passives/SOT-23 and note `4.0 mm` (`z = 1.79 mm`, `+0.29 mm` clearance) for `1.5 mm` SOIC-8 packages in `ICD-05` §5.4. (b) Raise `h_tip` to `1.1 mm` (increases worst-case scrub from `30.4 µm` to `34.0 µm`, still `≤ 40 µm`). | **(a)** — keeps scrub margin highest (`19.6 µm` worst-case pad margin) and closes `ICD-05` 05-3 cleanly via `PGM-REQ`. | **Approved (a)** (PM under owner delegation, 2026-12-17; PGM-REQ fold-in note for `ICD-05` §5.4) |
| Q3 | **20-pin FFC + ZIF interconnect:** Routing the 20 probe lines via a 50 mm 0.5 mm-pitch polyimide FFC + ZIF connectors gives `< 2 min` swap time and `3.2 pA` guarded leakage (with alternating guard pins), vs soldered micro-coax harness. | (a) Approve 20-pin FFC + ZIF with first-article leakage verification (`< 0.2 nA` at `10 V`) in `05-verification`. (b) Require micro-coax for column 8 guard lines. | **(a)** — FFC + ZIF is light (`< 1 g`), cheap (`$4.40`), and meets leakage by `> 60×` with active guarding. | **Approved (a)** (PM under owner delegation, 2026-12-17; `< 0.2 nA` @ 10 V first-article check mandatory in `05-verification`) |
| Q4 | **Needle planarization fixture in `04-build`:** Hand-potting 16 needles to `±10 µm` Z/XY requires a simple alignment comb + optical-flat jig inspected live under `PRS-OPT`. | Approve adding a low-cost printed/milled planarization fixture to `04-build` (program equipment, `~<$15`). | **Approve** — essential to reliably hit `PRS-T2P-R02` (`±10 µm`) during assembly. | **Approved** (PM under owner delegation, 2026-12-17; tracked in `04-build/build-plan.md`) |

## 3. Agent pre-review findings

| # | Area | Finding | Severity | Resolution |
|---|---|---|---|---|
| F1 | Needle scrub (`ICD-05` 05-2) | Initial sizing (`Ø0.040 mm` at bend, `h_tip = 1.1 mm`, `12°`) gave `43.8 µm` scrub (`> 40 µm` limit) due to tip-end rotation. | Major | Resolved in `t2p_params.py`: stiffened bend diameter to `Ø0.080 mm` (taper to `≤ 10 µm` along `0.90 mm` vertical stub), `13°` tilt → scrub dropped to `25.3 µm` nominal (`30.4 µm` worst-case `≤ 40 µm`), `26.0 mN/needle` (`0.416 N` total). |
| F2 | `T2P-ADB` clearance to `RCK-M05` & `PRS-DCK` | Naive straight strap from `ATC-TP` to `T2P-BPL` collided with `RCK-M05` Ø48 disc or `DCK-BAR` top (`z = 36.70`). | Major | Resolved in `t2p_cad.py`: `T2P-ADB` lower pad sits under `RCK-M05` inside the `r = 31 mm` rack yoke bore (`y_Fm ≤ 18.5`, 1.5 mm in front of `DCK-BAR`), rises around `RCK-M05` at `x = ±(19..24)`, and passes between `DCK-BAR` front posts (`x = ±8..±16`) via a 14 mm tongue. Verified 0.000 mm³ BRep collision seated, lifted, and in rack slot 2. |
| F3 | Program BOM roll-up (`allocations.py`) | Blank `unit_cost_usd` on Carvera parts flagged by `allocations.py`. | Minor | Set `unit_cost_usd = 0.00` on `T2P-BPL`/`T2P-ADB`/`T2P-ARM` (material costed in `T2P-STK`); `allocations.py`, `rollup.py`, and `carvera_rev1.py` run with 0 warnings. |
