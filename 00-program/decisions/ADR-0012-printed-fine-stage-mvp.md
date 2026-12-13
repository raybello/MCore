# ADR-0012 · Printed PETG fine stage for MVP, milled for v1.0 (DR-01 exception)

* Status: accepted (owner, 2026-12-13, MCORE-92) — records the exception in DR-01 and PRS-FST-R07/R08
* Date: 2026-12-13
* Plane: MCORE-63
* Related: PRS-FST-R01…R10, DR-01, SYS-013; risks R3, R30

## Context
DR-01 allows only metal, granite or ceramic in the metrology loop. The upstream v4 Open
Micro-Manipulator is printed and is the fastest route to a working fine stage for M1. PETG has a CTE
of ~60–70e-6/K (UNVERIFIED; filament datasheets vary) vs 23e-6/K for 6061 and creeps under preload.

## Decision
MVP (M1–M4) uses the v4 design printed in PETG (not PLA) with upstream ball joints and preload bands
(PRS-FST-R07). The v1.0 build mills the base and rotor arms in 6061 with Si₃N₄ bearings
(PRS-FST-R08), built S06–S10 and swapped in before the M5 freeze.

## Consequences
* M1 does not wait for milled parts; the precision station can be calibrated in S02–S03.
* Thermal drift is compensated by vision on wafer fiducials and a 60 min warm-up (PRS-FST-R06);
  the printed stage is the most likely cause if SYS-013 drift fails (risk R3).
* The swap to the milled stage lands during S09–S10 when reliability data is being collected;
  everything measured before the swap must be re-run after it (risk R30).
