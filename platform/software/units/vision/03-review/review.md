# SW-VIS · Design review

| Field | Value |
|---|---|
| Design commit | 25ceed2 (PR #22, branch MCORE-55-vision-design, rebased on main 3af551d) |
| Reviewers | raybello (owner); answers to the open questions delegated by the owner to the Project Manager |
| Date | 2026-12-14 |
| Outcome | **Approved** (owner, 2026-12-14: "they all look good") |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| F1 (Q1, P1) | Tracking target: 20 nm vs the 0.1 µm in plan.md 1.2 | M | Confirmed: 20 nm RMS on means of ≤ 25 frames (R02); 0.1 µm is the SYS-014 vibration limit. Notes made consistent in requirements.md; the plan.md 1.2 wording fix follows in a PGM-REQ (MCORE-61) PR | this PR |
| F2 (Q3, P3) | Stage-micrometer certificate format | L | Keep the ±1 µm (k = 2) per-line assumption; check the certificate at ORD-012 receipt (04-build open item) | this PR |
| F3 (Q5) | "4 indexed chuck positions" in the Plane item | L | Confirmed: registration on the 4 ICD-05 §5.5 global fiducials; the indexed-chuck wording is dropped (requirements.md, Plane MCORE-55 description) | this PR |
| F4 (Q7, P7) | Certified line-width standard for R05 bias | L | Not bought; bias cross-checked by measuring the same line with the 10× and the 20× objective | this PR |
| F5 (R-f, P5) | The 1.5× Monte Carlo factor in calcs §3 is unexplained | L | Carried to 04-build as an open item: find the root cause before the M1 rotation calibration; the 25-location plan stays | this PR |
| F6 (P2, P4, P6) | Cross-unit items: SW-ORC re-acquire rule (G-04), CI pytest/ruff job, ICD-06 §6.4 values | L | Accepted as filed Plane intake items; not part of this unit | — |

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
