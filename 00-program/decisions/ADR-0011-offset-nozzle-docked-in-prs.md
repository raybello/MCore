# ADR-0011 · Place parts with an offset nozzle tool docked in the precision station

* Status: accepted (owner, 2026-12-13, MCORE-92) — records plan 6.1 (tool geometry) and 6.1.10
* Date: 2026-12-13
* Plane: MCORE-63
* Related: SYS-003, SYS-007, PRS-T4N-R01…R06, FDR-UPC-R03, ICD-02, ICD-04; ADR-0001, ADR-0002

## Context
Placement needs ±15 µm (SYS-007). The arm is ±200 µm (ADR-0001), so it cannot place directly. A
nozzle on the optical axis would block the objective (Mitutoyo 10× body Ø ~34 mm, UNVERIFIED against
the datasheet). In-view tools fit only because their working point is a thin stylus/needle entering
from the side.

## Decision
The arm picks a part with the nozzle tool, shows it to the up-camera (FDR-UPC, ±3 µm / ±0.05°), then
docks the whole tool in the PRS dock. The nozzle axis is **22 mm** from the optical axis (objective
radius + clearance). The stage brings the pad site under the nozzle using the calibrated offset
(measured to ≤ 2 µm after every docking, PRS-T4N-R06) and the fine stage lifts the wafer into the part.

## Consequences
* Placement field 28 × 50 mm, off-centre by 11 mm (ADR-0002, calcs C2).
* The 22 mm offset is a blind move: the camera cannot see the placement. Accuracy depends on the
  offset calibration, dock repeatability (≤ 1 µm, PRS-DCK-R02), stage accuracy over 22 mm
  (±3 µm, PRS-CXY-R05) and up-camera pose (±3 µm). Root-sum-square ≈ 4.8 µm, inside ±15 µm.
* One tool swap per part (arm → feeder → up-camera → dock → place → undock) dominates placement
  cycle time; TV-1 has few parts, so acceptable for MVP.
* Removing the offset (v1.1+) needs a different optical layout, not just longer stages.
