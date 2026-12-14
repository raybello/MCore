# FW-MOT · Design review

| Field | Value |
|---|---|
| Design commit | 22e67f7 (branch MCORE-52-motion-firmware-design) |
| Reviewers | |
| Date | |

What to review: `02-design/design.md` (decisions D1–D7, §4.1 M-code table, §5 per-requirement compliance),
`02-design/fork-plan.md`, `02-design/calcs/fw_mot_calcs.out.md`, `02-design/calcs/upstream_build_check.md`,
`02-design/ci/`, `02-design/skeleton/mcore/` (interface headers; the three without Pico SDK dependencies pass
`clang++ -fsyntax-only` against upstream `src/`).

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) Coarse axes use a dual loop (open-loop field + linear-encoder integral loop) instead of upstream commutation from the encoder, because the ballscrew sits between motor and encoder (calc C3); this is the main departure from upstream | H | owner accepts D3 (Q2) or asks for the single-loop variant with a preloaded nut | |
| A2 | (agent pre-review) Rev A boards have no enable input; R05 on Rev A needs an opto adapter on Pico GPIO26 (Q1) | M | owner picks adapter (recommended) or Rev-B-only test; ELC-MCB Intake | |
| A3 | (agent pre-review) v4 net names on J5 are swapped relative to RP2350 hardware I²C0 (GPIO16 = SDA) (F2) | M | firmware uses SDA = GPIO16; harness note; ELC-MCB Intake for Rev B net names | |
| A4 | (agent pre-review) Workspace transform does not exist upstream (F1); PRS-FST R15 assumed it | L | implemented as R13; PRS-FST informed | |
| A5 | (agent pre-review) M100–M128 and the `!F` timing wording need an ICD-06 change (Q3, F5) | M | separate PGM-REQ PR after this review | |
| A6 | (agent pre-review) Board A motion-controller ISR 2 → 4 kHz for the force loop is the only upstream timing change (Q5) | L | accept; covered by the R01 replay test | |
| A7 | (agent pre-review) CI workflow file sits in `.github/workflows/`, outside the unit folder (Q6) | L | owner OK to add it in the build PR | |
| A8 | (agent pre-review) Loop-time, TB6612, TMAG5273 and backlash numbers are estimates (UNVERIFIED list in design §8) | M | measured in build tasks T3/T6/T10/T12 before 05-verification | |

Agent pre-review by agent:claude-fw-mot on 2026-12-13. The owner fills reviewers and resolutions and passes
03-review/GATE.md (human-only gate).
