# ARM-RCK · Design review

| Field | Value |
|---|---|
| Unit | ARM-RCK, Plane: [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) (ARM-RCK) |
| Design reviewed | `02-design/` at 0d5515e (agent design gate) |
| Reviewers | Project Manager under owner delegation (design questions Q1–Q6); owner (Q7 cost). Not yet reviewed |
| Agent pre-review | agent:claude-arm-rck, 2026-12-14 (findings P1–P10 below). It is not an approval |
| Date | 2026-12-14 |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution proposed | Commit |
|---|---|---|---|---|
| P1 | The ICD-01 §1.3 slot list does not hold docking tools with the ICD-04 §4.7 60 mm bracket: envelopes overlap by up to 6.8 mm (arm check B) | H | New 5-slot layout (design Q2), arm-checked | 0d5515e |
| P2 | At plate z 200 every reachable docking slot sits inside the arm's swept paths to WIO, CUR and the feeders (median −10 mm, best +7 mm against 20) | H | Docking plates at z 120, within ARM-INT's 120 mm rack allocation (Q1): other paths ≥ 30.1 mm | 0d5515e |
| P3 | A plate-only seat cannot hold a docking tool: the master envelopes the plate, and the tool's CG is 45–65 mm off the plate axis | H | Rack collar standard in Fm (class D vees 15/165/270°, 2.0 mm deep) + magnet hold-down (Q3) | 0d5515e |
| P4 | The ARM-WEE fork bay at (275, 225) is inside the CUR (−9.4 mm) and WIO paths and takes the room of two docking cradles | H | Fork moved to (440, 580), yaw −120; it only has to clear the docking-tool paths (≥ 127 mm) (Q2b); closes MCORE-187 | 0d5515e |
| P5 | With 10 mm between parked envelopes only 3 docking tools fit with the PR #66 WIO bodies | M | 5 mm between parked envelopes and for the carried tool on the vertical pick path; arm links keep 10, stations 20 (Q2c); measured in 05 | 0d5515e |
| P6 | Fork capture 1.20 mm with ARM-WEE's 1.2 mm vees (DR-03 asks 1.5) | M | ARM-WEE cuts 2.0 mm vees + 1.5 mm tab chamfers (Q4, MCORE-203) | 0d5515e |
| P7 | Magnet pull is a model (5.3 N); tipping factor × 1.71 if 30 % low | M | Force-gauge check and shims in 04 (OI-2); Ø10 × 5 fallback | 0d5515e |
| P8 | Thin margins: slot 3 joint margin 11.4°, keep-out cleared by 2.2 mm, PEEK contact × 1.37 | L | Accepted with tests in 05; listed in design.md §8 | 0d5515e |
| P9 | Small base plates have L1–L2 56–135 mm apart (ICD-01 §1.4 asks ≥ 150) | L | Accept (≤ 0.03 mm at the vees, Q6) | 0d5515e |
| P10 | BOM $274 against the $90 allocation | M | Owner question Q7, levers in design.md §9 | 0d5515e |

## Decisions

Pending: the Project Manager answers Q1–Q6 and the owner answers Q7 (design.md §11). The owner decision already
taken (5 tools, the spare removed, 2026-12-14) is applied in this PR ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)).
