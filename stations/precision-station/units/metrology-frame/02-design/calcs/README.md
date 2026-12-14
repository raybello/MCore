# PRS-MFR calcs (design rev. B, plan v1.2)

All numbers come from `params.py` (one place, each constant with its source or marked UNVERIFIED / ASSUMPTION).
Each script regenerates its `*_results.md`; do not edit the results by hand.

| Script | Requirement | Result file | Headline |
|---|---|---|---|
| `bridge_fea.py` | R04 stiffness, R09 frequency | `bridge_fea_results.md` | bridge tip δ ≤ 0.0050 µm for 0.5 N (×40 margin); f1 196–210 Hz nominal joints (≥ 200 at 260–297.5, 196 at 310) |
| `thermal_drift.py` | R06 thermal | `thermal_drift_results.md` | frame 0.040 µm/°C incl. the 40 mm face offset; listed loop terms 0.70 µm/°C |
| `budgets.py` | R07 mass, loaded station, R02 isolators, R11, R05, SYS-001 height | `budgets_results.md` | unit 28.83 kg (≤ 30); loaded 34.73 kg (≤ 35); 18.1 lb/isolator → 0510120-70-10; PRS 719 mm above the deck |
| `../cad/frame.py` | R03, R08, R10, R12 geometry, clearances | `../cad/step/parts_report.md` | every made part inside its route envelope; dock corridor, OPT body, barrel, dock end blocks, wafer zone clear; PRS-FST Ø170 sweep flagged |

Run (Python 3.12+, numpy; CAD needs cadquery 2.8):

    python3 bridge_fea.py && python3 thermal_drift.py && python3 budgets.py
    cd ../cad && python3 frame.py

`bridge_fea.py` self-checks its beam element against closed-form results (simply supported beam deflection,
cantilever first frequency) before it runs the bridge model, and stops if either is off by > 0.5 %.

## FEA model and its limits
* 3D Euler–Bernoulli frame elements, consistent mass; massless rigid links condensed out exactly (Guyan).
* Columns with their lightening pockets as stepped sections; bridge plate as beam elements along X with the pad,
  end-flange and pocket sections.
* Column base = 6-dof spring: end-face contact (K_CONTACT × second moment of the 44.45 × 101.6 face) + foot angles
  + granite bolts. K_CONTACT = 1e12 N/m³ is half the soft end of Rivin's machined-joint range (UNVERIFIED).
  Rows "foot joint 0.1×" show f1 if the joint is ten times softer: 120–122 Hz.
* Plate ↔ column = 3 bolt rows per column, each a two-node spring (tangential = half the normal contact stiffness
  of the clamped face; normal contact). "Plate joint 0.1×" rows: 168–182 Hz.
* Microscope = rigid mass 1.25 kg at its CG with an estimated rotary inertia (tube train 300 mm tall, UNVERIFIED).
  Dock + tool = 0.67 kg lumped on the column front faces; the dock bar is not counted as a tie (conservative).
* Not modelled: dock and tool compliance (PRS-DCK R11 and the tool units; R04 scope), shear deformation, the
  granite on its isolators (≈ 8 Hz, far below the bridge modes).
