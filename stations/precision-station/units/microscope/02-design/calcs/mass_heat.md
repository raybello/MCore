# PRS-OPT · Mass and heat budget (R12, R13)

Made-part masses from `../cad/cad_report.md` (CadQuery volume × 2.70 g/cm³ for 6061, 1.27 g/cm³ for PETG).
COTS masses are estimates, **UNVERIFIED** — weigh each part on receipt (04-build receiving inspection).

| Item | Mass (g) | Source |
|---|---|---|
| OPT-BODY (6061) | 355 | cad_report.md |
| OPT-BP back plate (6061) | 265 | cad_report.md |
| OPT-BSI insert (PETG) | 20 | cad_report.md |
| Objective 378-803-3 | 220 | UNVERIFIED estimate |
| Camera a2A2448-75umBAS | 80 | UNVERIFIED estimate |
| Tube lens + SM1 tubes + adapter | 130 | UNVERIFIED estimate (2 × SM1L30, 2 × SM1L10, SM1A10, AC254) |
| LED M590L4 + collector + diffuser | 130 | UNVERIFIED estimate |
| Beamsplitter, fasteners, cable strain relief | 50 | UNVERIFIED estimate |
| **Total on the bridge** | **1 250** | ≤ 1 500 g (R12, rev. B) — 17 % margin |

Static effect: 12.3 N vertical on the bridge; a constant load produces a constant sag that the focus
and calibration absorb. What matters for PRS-MFR-R04 is the dynamic case: report this mass and its
centre of gravity (x 0, y −5, z ≈ 160 mm above the focal plane, i.e. 40 mm in front of the bridge face)
to PRS-MFR for the bridge modal/FEA model.

## Heat (R13)

| Source | Power (W) | Basis |
|---|---|---|
| LED at 0.30 A | 0.75 | I × Vf, Vf ≤ 2.5 V (M590L4 spec); calc `optics_results.md` §6 |
| LED driver (LDD-1000HS, η ≈ 90 %, UNVERIFIED) | 0.08 | 10 % of LED power; mount on the station I/O side, not on the bridge |
| Camera a2A2448-75umBAS | ≈ 3 | UNVERIFIED (Basler spec ≈ 3 W typ., USB-powered) |

The camera is the dominant source. It sits 316–346 mm above the focal plane at the top of the tube
train, i.e. ≥ 160 mm above the body and the objective; its heat rises away from the metrology loop.
R13 (≤ 2.0 W) applies to the heat dissipated **in the optics body / near the objective**: LED 0.75 W at
the +X port 50–100 mm from the axis. **Open item:** the camera adds ≈ 3 W to the enclosure; included in
SYS-013 budget by PRS-MFR / FRM-ENC (raised in PR). If the camera heat is shown to drive drift, fit
the camera with a 50 × 50 mm passive fin (costs ≈ 20 g) or reduce frame rate.
