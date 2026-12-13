# ADR-0002 · MVP field limited to 50 × 50 mm

* Status: proposed (accept at M0)
* Date: 2026-12-13
* Plane: MCORE-63

## Context
The owner chose 2 × 50 mm ballscrew stages. A 4-inch wafer needs ~100 mm travel for full coverage; the placement nozzle sits 22 mm off the optical axis.

## Decision
MVP patterning field = central 50 × 50 mm; placement field = 28 × 50 mm. Stage adapters accept 100 mm stroke stages of the same family for v1.1.

## Consequences
Test vehicles fit 20 × 20 mm; one circuit per wafer in MVP.
