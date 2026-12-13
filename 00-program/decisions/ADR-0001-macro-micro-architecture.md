# ADR-0001 · Macro/micro architecture

* Status: proposed (accept at M0)
* Date: 2026-12-13
* Plane: MCORE-63

## Context
The reBot arm (±0.1–0.2 mm) cannot reach micron accuracy: 1 µm at 600 mm reach is ~0.3 arcsec per joint, and thermal growth of a 600 mm aluminium arm is ~14 µm/°C.

## Decision
The arm only transports wafers and tools. All micron work is done in the precision station: fixed tool, wafer moved by coarse XY + fine stage on granite, referenced by microscope vision. Arm hand-offs use passive lead-ins and kinematic docks.

## Consequences
Precision budget lives in a 300 mm granite loop; the arm can be a low-cost educational arm; every hand-off needs a capture design.
