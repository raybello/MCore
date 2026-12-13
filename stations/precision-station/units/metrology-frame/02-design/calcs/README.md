# PRS-MFR calcs

All numbers come from `params.py` (one place, each constant with its source or marked UNVERIFIED).
Each script regenerates its `*_results.md`; do not edit the results by hand.

| Script | Requirement | Result file | Headline |
|---|---|---|---|
| `bridge_fea.py` | R04 stiffness, R09 frequency | `bridge_fea_results.md` | tip δ ≤ 0.008 µm for 0.5 N (×26 margin); f1 ≥ 223 Hz nominal joints |
| `thermal_drift.py` | R06 thermal | `thermal_drift_results.md` | frame 0.010 µm/°C lateral; listed loop terms 0.66 µm/°C |
| `budgets.py` | R07 mass, R02 isolators, R11 snubbers, R05 re-mount | `budgets_results.md` | 24.30 kg (≤ 25); 7.4 kg/isolator; ±1.0 mm; ≤ 2 µm with bias procedure |
| `../cad/frame.py` | R03, R08, R10, R12 geometry | `../cad/step/parts_report.md` | every made part inside its route envelope; no interferences at 90 and 140 mm |

Run (Python 3.12+, numpy):

    python3 bridge_fea.py && python3 thermal_drift.py && python3 budgets.py

`bridge_fea.py` self-checks its beam element against closed-form results (simply supported beam deflection,
cantilever first frequency) before it runs the bridge model, and stops if either is off by > 0.5 %.

## FEA model and its limits
* 3D Euler–Bernoulli frame elements, consistent mass; massless rigid links condensed out exactly (Guyan).
* Box beam = twin 12.7 × 63.5 webs + 9.525 deck and tie flanges, treated as a closed section; the Ø50
  window halves the torsion constant over the central 60 mm. "Bolted box 0.5×" rows halve all box
  properties to cover bolted-flange slip/shear lag.
* Column base = 6-dof spring from two foot angles: angle-leg bending in series with the bolts
  (K_BOLT = 1e8 N/m per M6 into an epoxied insert, less than half the bolt's own 2.3e8 N/m). "Foot joint
  0.1×" rows show what happens if the insert/epoxy/granite joint is ten times softer than assumed: f1
  then falls to 92–110 Hz. This joint is the main uncertainty of R09; it is measured by tap test
  (05-verification) and has a fallback (design.md 9, risk 1).
* Not modelled: dock and tool compliance (allocated to PRS-DCK / tools, requirement Q2), shear
  deformation (not computed; the ×26 static margin covers even a doubling of δ).
