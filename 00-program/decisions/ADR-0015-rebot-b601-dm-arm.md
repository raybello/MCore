# ADR-0015 · reBot B601-DM as the cell arm

* Status: accepted (owner decision 1, plan 14, 2026-12-13) — recorded here for traceability
* Date: 2026-12-13
* Plane: MCORE-63
* Related: plan 6.2, ARM-INT-R01…R08, ELC-PWR-R02; ADR-0001; risks R1, R29

## Context
The arm moves wafers (~10 g, calcs C15) and tools (≤ 250 g, PRS-DCK-R07; ≤ 0.6 kg with changer,
ARM-INT-R08) between stations within a 480 mm work radius (plan 3.1). Per plan 6.2 the B601-DM is
6 DOF + gripper, 1.5 kg payload, 767 mm reach, ±0.2 mm repeatability, 24 V, Python SDK / ROS 2; the
B601-RS variant was rejected because it does not run on the cell's 24 V bus. (Vendor datasheet not
attached — UNVERIFIED until PGM-BOM adds it.)

## Decision
Use the reBot B601-DM, powered from the 24 V motion rail, mounted on a milled riser at (480, 400).

## Consequences
* Payload margin: 0.6 kg is 40 % of 1.5 kg rated (ARM-INT-R08).
* Every station hand-off point must be inside the 480 mm work radius from (480, 400); the station
  centres are 350–453 mm away, but the WIO front-left, WET back-left and PRS back-right corners are
  625–688 mm away (calcs C3), so hand-off points must sit on the arm side of each footprint (risk R29).
* Single source and lead time are on the critical path to M3 (risk R1). M1/M2 must not depend on it.
* Arm power is in the safety chain (ARM-INT-R05); its 24 V draw is part of the power budget (risk R15).
