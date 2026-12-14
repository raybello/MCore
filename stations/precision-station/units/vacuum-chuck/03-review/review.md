# PRS-CHK · Design review

| Field | Value |
|---|---|
| Design commit | |
| Reviewers | |
| Date | |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|

## Agent pre-review (agent:claude-prs-chk, 2026-12-13): not an approval

These are the points for the owner to decide at the review. The resolutions are proposals; the owner fills in the
table above.

| # | Finding | Severity | Proposed resolution |
|---|---|---|---|
| P1 | R03 asks for the flat to be located. The design locates only the edge, with a 4-point PEEK cage; the flat angle comes from the WIO-PAL chain (±0.5°). | M | Accept and reword R03 (design.md R03), or ask for an active pusher, which adds a pneumatic line through the PRS-FST spiral (Q3) |
| P2 | R05 asks for fiducials "on the chuck rim". The rim is out of camera reach, so the fiducials are on the seat face at r 33. | L | Reword R05 in plan.md 6.1.4 (Q4) |
| P3 | The edge locators sit in the ICD-03 r 40–56 annulus, but outside the paddle footprint (CAD check 0 mm³). | M | ICD-03 rule changed to "outside the paddle footprint"; ARM-WEE root bar at y ≤ −44 (Q1, Q2) |
| P4 | Wafer-present sensing works only with a Ø 0.3 restrictor on the pump side of V1, and release ≤ 0.5 s needs V1 to be a 3/2 exhausting valve. | M | ICD-07 / ELC-IOB change through PGM-REQ (Q8) |
| P5 | Hand-off happens under the objective with the paddle entering from the front, so the dock must be empty and the flat faces deck +Y (ICD-03 says −Y, marked TBD). | M | SW-ORC sequencing rule; ICD-03 PRS row (Q5) |
| P6 | Mass margin is 1.3 g, and the barb mass is UNVERIFIED. | L | Lightening options listed in design.md R02 |
| P7 | The seat compliance (0.033 µm lateral at 100 mN) adds to PRS-FST's marginal MVP lateral stiffness. | L | Note at the PRS-FST review; 8 N preload option (Q6) |
| P8 | Lapping 6061 to ≤ 5 µm by hand; choosing a verification method. | M | Autofocus map first; optical flat only if needed (Q7); JLCPCB ground face as fallback |
