# ADR-0010 · Buy wafers pre-coated (Cr 10 nm / Au 200 nm on thermal oxide); no deposition in the cell

* Status: accepted (owner, 2026-12-13, MCORE-92) — records plan 1.3, 1.4 and owner decision 2 (plan 14)
* Date: 2026-12-13
* Plane: MCORE-63
* Related: SYS-002, SW-CAM-R03; risks R5, R20, R22

## Context
Metal deposition (sputter/evaporation) needs vacuum hardware far outside the cell's cost and size
(plan 1.4 non-goal). Pre-coated Si/SiO₂/Cr/Au wafers are sold by wafer suppliers as a standard or
semi-custom product.

## Decision
The cell consumes bought 100 mm Si wafers, 500–550 µm, 0.5–1 µm thermal SiO₂, Cr 10 nm adhesion +
Au 200 nm. The film stack is fixed for v1.0.

## Consequences
* Electrical: Au 200 nm is **0.12–0.15 Ω/sq** (thin-film resistivity 2.4–3.0e-8 Ω·m assumed vs
  2.21e-8 bulk; calcs C6). A 20 µm × 20 mm signal trace is 150 Ω; a 200 µm × 20 mm power trace is
  15 Ω. For TV-1 at an assumed 20 mA / 5 V, a 200 µm supply + return pair over 20 mm drops 0.6 V =
  12 % of supply, more than the 5 % SW-CAM-R03 limit — power traces need ≥ 500 µm or shorter runs
  (risk R5). The 10 nm Cr layer (≥ 13 Ω/sq) adds nothing useful in parallel.
* Supply: one vendor and lead time gate M2 (risk R22); the program needs more than the 25 wafers in
  plan 9 (37 by calcs C13, risk R20).
* Every delivered lot should get a 4-point sheet-resistance check and an adhesion tape test (owner,
  on receipt) before use.
