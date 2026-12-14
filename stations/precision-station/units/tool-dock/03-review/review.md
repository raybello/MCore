# PRS-DCK · Design review

Plane: [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) (PRS-DCK).

| Field | Value |
|---|---|
| Design commit | 8b5656c |
| Reviewers | agent pre-review by agent:claude-prs-dck (2026-12-14); owner review pending |
| Date | 2026-12-14 (pre-review) |
| Outcome | **Open.** Waiting for the owner's review. Q1–Q9 (design.md 8) go to the Project Manager. |

Agent pre-review findings. "Resolution" is the proposal; the reviewer decides.

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | The ICD-08 8.7 dock face (downward face on the bridge in front of the axis) would sit directly over the docked tool and block the arm tool changer, which comes down vertically onto the ICD-04 plate. | H | Dock is a bar on the column front faces, below the ball plane (design 1). ICD-08 8.7 change and the free corridor go to PGM-REQ / PRS-MFR (Q1, intake). | 8b5656c |
| P2 | With spring-pin and seal forces counted, ICD-02's 20 ± 2 N is below the 23.4 N the probe tool needs. | H | Set point 25.6 ± 1.5 N, spring forces subtracted from the magnet pull, release 24.4 N ≤ 25 N (calcs C, D). ICD-02 update (Q3, intake). | 8b5656c |
| P3 | Dropping a tool 0.3 mm onto the pins (magnet snap) gives 5.5 GPa contact pressure: the pins brinell and R02 is lost. | H | Latched descent ≤ 2 mm/s; the changer unlatches only on SEATED (R15, calcs F). Interface rule for ARM-INT / ARM-ATC / SW-ORC (Q6). | 8b5656c |
| P4 | PRS-T1S draws its pad PCB at rel (0, −20), on top of ball 1. | M | Pad field at rel (−18, −3); T1S also needs an N52 target and seal flats (Q7, intake to PRS-T1S). | 8b5656c |
| P5 | The Hall sensor alone cannot see a 50 µm mis-seat (0.12 mT vs 0.9 mT threshold). | M | Hall for EMPTY / SEATED / gross, WP check after every docking for ≥ 7.5 µm (calcs G, Q4). | 8b5656c |
| P6 | A per-ball lead-in cone captures only 0.82 mm. | M | Lead-in posts on a standard 56 × 56 tool ball plate (calcs A, I; Q5). | 8b5656c |
| P7 | The arm must pull up to 24.4 N at the dock; the B601-DM rated payload is 1.5 kg. | M | ARM-INT checks the pose; the default release is a 3° rock (22.9 N); a dock-side lever is the fallback (Q6). | — |
| P8 | Probe tipping margin is 3.0 with the UNVERIFIED 0.10 N/needle. | L | PRS-T2P measures the needle force (ICD-02 02-4, Q9). | — |
| P9 | Spring-pin force (≤ 0.30 N/pin) and seal force (0.83 N) are a spec and an estimate. | L | Chosen part checked against the spec in 04-build; seal force measured on the gauge. | — |
| P10 | R11: the coupling alone gives 0.30 µm vertical at the WP for 0.5 N because the WP is 60 mm outside the ball circle. | L | Dock allocation set to 0.6 / 0.3 µm (R11); total 0.51 / 0.26 µm (calcs L). | 8b5656c |
