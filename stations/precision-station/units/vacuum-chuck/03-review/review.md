# PRS-CHK · Design review

| Field | Value |
|---|---|
| Design commit | 01ea650 (branch MCORE-25-vacuum-chuck, after rebase on main) |
| Reviewers | raybello (owner); Q1–Q8 answered by the owner 2026-12-13, approval 2026-12-14 ("they all look good") with follow-up questions delegated to the Project Manager |
| Date | 2026-12-14 (approval; answers given 2026-12-13) |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | (agent pre-review) R03 flat not located mechanically | M | **Owner 2026-12-13: accepted (Q3).** R03 reworded; ADR-0016 in PR #19 | cc8cc55 |
| P2 | (agent pre-review) R05 fiducials not reachable on the rim | L | **Owner 2026-12-13: accepted (Q4).** Seat-face fiducials | cc8cc55 |
| P3 | (agent pre-review) Edge locators in the ICD-03 r 40–56 annulus; paddle root bar TBD | M | **Owner 2026-12-13: footprint rule, root bar y ≤ −44 mm (Q1, Q2).** ICD-03 in PR #19 | PR #19 |
| P4 | (agent pre-review) Sensing and release need a restrictor and a 3/2 V1 | M | **Owner 2026-12-13: add to ICD-07 (Q8).** PR #19 | PR #19 |
| P5 | (agent pre-review) Hand-off under the objective, flat orientation | M | **Owner 2026-12-13: flat faces deck +Y; dock empty (Q5).** ICD-03 in PR #19 | PR #19 |
| P6 | (agent pre-review) Mass margin 1.3 g | L | Open: closes when the barb is weighed (04-build) | |
| P7 | (agent pre-review) Seat compliance vs PRS-FST budget | L | **Owner 2026-12-13: preload 8 N (Q6).** Lateral 0.027 µm | cc8cc55 |
| P8 | (agent pre-review) Lapping and flatness method | M | **Owner 2026-12-13: microscope autofocus map (Q7).** | cc8cc55 |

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

## Owner decisions on the pre-review (2026-12-13)

The owner answered Q1–Q8 on PR #15 on 2026-12-13. Recorded by agent:claude-prs-chk. These answers are not the
03-review gate approval, which stays with the owner in `GATE.md`.

| Pre-review | Question | Owner decision | Where applied |
|---|---|---|---|
| P1 | Q3 R03 flat location | Yes: edge-only location by 4 fixed PEEK locators; flat angle from the prealigner chain | requirements R03, design R03; plan.md 6.1.4 + ADR-0016 in the PGM-REQ PR |
| P2 | Q4 R05 "on the rim" | Yes: fiducials on the seat face within the coarse-stage reach | requirements R05, design R05; plan.md 6.1.4 in the PGM-REQ PR |
| P3 | Q1 ICD-03 "≥ 8 mm proud in r 40–56" | Yes: rule reads "outside the paddle footprint" | ICD-03 §3.3 in the PGM-REQ PR |
| P3 | Q2 paddle root bar | Yes: root bar at y ≤ −44 mm in Fp, binding on ARM-WEE | ICD-03 §3.2 in the PGM-REQ PR |
| P5 | Q5 flat orientation at PRS | Flat faces deck +Y; tool dock empty during a wafer hand-off | ICD-03 PRS row in the PGM-REQ PR; design R08 |
| P4 | Q8 ICD-07 restrictor and V1 | Yes: add to ICD-07 | ICD-07 §7.5 in the PGM-REQ PR |
| P7 | Q6 stiffness budget | Raise the preload to 8 N | calcs §E/§F (lateral 0.027 µm, 1220 MPa), design R06/R09, bom; ICD-08 8.5 in the PGM-REQ PR |
| P8 | Q7 flatness method | Microscope autofocus map, no optical flat | requirements R01 note, design R01 |
| P6 | Mass margin 1.3 g | No change requested | open; closes when the barb is weighed |

**Approval:** the owner approved the design on 2026-12-14. GATE.md was filled from that approval as instructed by the Project Manager.
