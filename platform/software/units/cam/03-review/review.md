# SW-CAM · Design review

| Field | Value |
|---|---|
| Design commit | PR on branch MCORE-56-sw-cam-design (the PR head commit at review) |
| Reviewers | |
| Date | |
| Outcome | open (owner signs `GATE.md`) |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|

## Agent pre-review (agent:claude-sw-cam, 2026-12-14): items for the reviewer to decide

These are not review findings. Each one is an open question from `02-design/design.md` section 8 with the
recommended answer; design questions go to the Project Manager, none needs a purchase.

| # | Item | Severity (H/M/L) | Proposed resolution | Commit |
|---|---|---|---|---|
| P1 | Scribe moves by the fine stage in 4.8 mm tiles, not by the coarse stage (Q1) | H | Accept tiles: coarse repeat 5 µm cannot place 6 passes of one channel within fractions of a µm (calcs C, D) | |
| P2 | Seam offset meets R07 (≤ 1.0 µm 3σ) only if SW-ORC reads back the coarse encoder after each tile move and offsets the tile (0.82 vs 1.02 µm) (Q7) | M | Make it an SW-ORC requirement (intake to SW-ORC, MCORE-54) | |
| P3 | ICD-05 "metal-free" fiducial keep-outs contradict scribed fiducials (Q2) | M | PGM-REQ PR: "feature-free"; SW-CAM generates the crosses | |
| P4 | ICD-05 R6 power width 200 µm vs plan.md 500 µm (Q3) | M | PGM-REQ PR: 500 µm, ≤ 1 mm necks into DFT pads when R03 passes | |
| P5 | Placement-field centre (0, +11) mm in Fw (Q4) | L | Confirm; state it in ICD-03 / ICD-08 | |
| P6 | `M101` must fold the force-loop Δz into the commanded pose (Q5) | M | FW-MOT confirms or SW-CAM lifts relative to `M50` | |
| P7 | KiCad round-rect pads come as aperture macros (Q6) | L | Support the `RoundRect` macro in 04-build | |
| P8 | Fine-stage residual over ±2.4 mm (0.5 µm 3σ assumed) drives the seam and gap budgets | M | Measure in the M1 histograms and on TV-0 seams; reduce `tile_um` if it is worse | |
