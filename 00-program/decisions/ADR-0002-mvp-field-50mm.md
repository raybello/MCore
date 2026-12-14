# ADR-0002 · MVP field limited to 50 × 50 mm

* Status: accepted (owner, 2026-12-14)
* Date: 2026-12-13 (revised 2026-12-13, MCORE-63 review)
* Plane: MCORE-63
* Related: SYS-003, PRS-CXY-R01/R10, PRS-MFR-R08, PRS-CHK-R01; ADR-0011

## Context
The owner chose 2 × 50 mm ballscrew stages (PRS-CXY). Covering a 100 mm wafer from a fixed tool needs
≥ 100 mm travel per axis. The placement nozzle sits 22 mm off the optical axis (ADR-0011).

## Decision
* MVP patterning field = central **50 × 50 mm** (stage travel 50 mm, PRS-CXY-R01). Its corners lie at
  r = 35.4 mm, inside the Ø80 mm chuck seat (r = 40 mm), so every tool contact is over a supported
  area (calcs C2).
* MVP placement field = **28 × 50 mm**. Along the nozzle-offset axis the nozzle reaches wafer
  coordinates −3 … +47 mm; the intersection with the patterning field is −3 … +25 mm. The placement
  field is therefore **off-centre by 11 mm** toward the nozzle side, not centred (calcs C2; see
  Proposed plan.md change P3 for SYS-003 wording).
* Stage adapter pattern accepts 100 mm stroke stages of the same family for v1.1 (PRS-CXY-R10,
  PRS-MFR-R08) without re-machining the granite.

## Consequences
* With a 5 mm street, the patterning field holds **2 × 2 TV-0 coupons** of 20 × 20 mm and the
  placement field holds **1 × 2 TV-1 sites** (calcs C2) — so up to two TV-1 circuits per wafer,
  not one as first written. SW-CAM's design kit (SW-CAM-R01) must draw both fields, including the
  11 mm offset of the placement field.
* Fewer wafers are consumed per DOE than a one-site layout would need (see risk R20).
* The v1.1 full-wafer upgrade is a stage swap plus a 100 mm chuck support check; the Ø80 mm seat
  (DR-04) will not support the outer 10 mm ring and needs a re-assessment then.
