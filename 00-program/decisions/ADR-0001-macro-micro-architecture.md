# ADR-0001 · Macro/micro architecture

* Status: accepted (owner, 2026-12-14)
* Date: 2026-12-13 (revised 2026-12-13, MCORE-63 review)
* Plane: MCORE-63
* Related: plan.md 1.2, DR-01, DR-02, DR-03; ADR-0011, ADR-0015

## Context
The reBot B601-DM is specified at ±0.2 mm repeatability (plan.md 1.2 and 6.2; vendor datasheet UNVERIFIED,
PGM-BOM to attach it). The cell needs ±15 µm placement (SYS-007), ±5 µm registration (SYS-006) and
±2 µm gap control (SYS-005). Two numbers show the arm cannot close that gap (calcs C1):
* 1 µm at a 600 mm lever arm is a joint angle error of **0.34 arcsec**; hobby-class joint encoders and
  gearboxes are orders of magnitude coarser.
* A 600 mm aluminium link grows **13.9 µm per °C** (CTE 23.1e-6/K), so even a perfect arm drifts
  out of tolerance with ±0.5 °C of cell temperature (SYS-013).

## Decision
1. The arm only transports wafers and tools. All micron work is done in the precision station (PRS):
   the tool is fixed, the wafer moves on coarse XY + fine stage on a granite plate, and position is
   referenced to the wafer's own fiducials through the microscope.
2. Every arm hand-off has passive lead-ins with ≥ ±1.5 mm / ±2° capture (DR-03), i.e. ≥ 7.5× the
   arm's ±0.2 mm repeatability, and ends on an exactly constrained kinematic interface (DR-02).
3. Precision is budgeted in three layers: coarse stage ≤ 5 µm repeatable (PRS-CXY-R04), fine stage
   ≤ 0.5 µm with vision (PRS-FST-R03), metrology ≤ 20 nm RMS fiducial noise (PRS-OPT-R07). Vision
   resolution: 0.345 µm/px, FOV 0.84 × 0.71 mm, Rayleigh limit 1.29 µm at NA 0.28 / 590 nm (calcs C4).

## Consequences
* The precision budget lives in a ~300 mm granite loop (DR-01), not in the 767 mm arm.
* The arm can be a low-cost 24 V educational arm (ADR-0015); arm faults cost throughput, not accuracy.
* Every hand-off needs a capture design and a taught pose (ARM-INT-R04).
* Tool working points must be re-measured after every docking (plan 6.1), which adds a vision step
  per tool change to the cycle time (SYS-010).
* Positions under the microscope are only known within the 0.84 × 0.71 mm FOV; any target outside it
  needs a coarse move plus a fiducial search.
