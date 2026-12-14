# SW-VIS · Design review

| Field | Value |
|---|---|
| Design commit | |
| Reviewers | |
| Date | |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|

## Agent pre-review (agent:claude-sw-vis, 2026-12-13): items for the owner to decide at review

These are not review findings. Each one is an open question from `02-design/design.md` that the reviewer should
settle.

| # | Item | Severity (H/M/L) | Proposed resolution | Commit |
|---|---|---|---|---|
| P1 | R02 averaging window and the M1 tracking target (20 nm vs the 0.1 µm in plan.md 1.2) (Q1) | M | Keep 20 nm on means of ≤ 25 frames | |
| P2 | Rule "re-acquire a local fiducial after the last coarse move" must be enforced by SW-ORC (Q2, G-04) | M | Intake to SW-ORC | |
| P3 | Stage-micrometer certificate format (Q3) | L | Check at ORD-012 receipt | |
| P4 | CI has no pytest/ruff job for code units (Q4) | M | Intake to PGM-REQ | |
| P5 | The 1.5× Monte Carlo factor in calcs §3 is unexplained (R-f) | L | Find the root cause in 04-build; the plan already uses 25 locations | |
| P6 | ICD-06 §6.4 camera values (Q6) | L | PGM-REQ PR after the camera arrives (serial number) | |
| P7 | Certified line-width standard for R05 bias (Q7) | L | Not bought; 10× vs 20× cross-check | |
