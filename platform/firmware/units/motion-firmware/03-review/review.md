# FW-MOT · Design review

| Field | Value |
|---|---|
| Design commit | 22e67f7 (branch MCORE-52-motion-firmware-design) |
| Reviewers | raybello (owner); answers to Q1–Q6 given by the Project Manager on the owner's delegation |
| Date | 2026-12-14 (approval; answers first given 2026-12-13) |

What to review: `02-design/design.md` (decisions D1–D7, §4.1 M-code table, §5 per-requirement compliance),
`02-design/fork-plan.md`, `02-design/calcs/fw_mot_calcs.out.md`, `02-design/calcs/upstream_build_check.md`,
`02-design/ci/`, `02-design/skeleton/mcore/` (interface headers; the three without Pico SDK dependencies pass
`clang++ -fsyntax-only` against upstream `src/`).

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) Coarse axes use a dual loop (open-loop field + linear-encoder integral loop) instead of upstream commutation from the encoder, because the ballscrew sits between motor and encoder (calc C3); this is the main departure from upstream | H | **Owner 2026-12-13: dual loop accepted (Q2).** | |
| A2 | (agent pre-review) Rev A boards have no enable input; R05 on Rev A needs an opto adapter on Pico GPIO26 (Q1) | M | **Owner 2026-12-13: use an opto adapter on Pico GPIO26 for Rev A (Q1).** Adapter hardware requested from ELC-MCB via Intake | |
| A3 | (agent pre-review) v4 net names on J5 are swapped relative to RP2350 hardware I²C0 (GPIO16 = SDA) (F2) | M | firmware uses SDA = GPIO16; harness note; ELC-MCB Intake for Rev B net names | |
| A4 | (agent pre-review) Workspace transform does not exist upstream (F1); PRS-FST R15 assumed it | L | implemented as R13; PRS-FST informed | |
| A5 | (agent pre-review) M100–M128 and the `!F` timing wording need an ICD-06 change (Q3, F5) | M | **Owner 2026-12-13: M100–M128 and the `!F` wording go into ICD-06 (Q3).** PGM-REQ PR opened (see PR #14 comments) | |
| A6 | (agent pre-review) Board A motion-controller ISR 2 → 4 kHz for the force loop is the only upstream timing change (Q5) | L | **Owner 2026-12-13: 4 kHz accepted (Q5).** | |
| A7 | (agent pre-review) CI workflow file sits in `.github/workflows/`, outside the unit folder (Q6) | L | **Owner 2026-12-13: add the workflow to CI (Q6).** Installed with the first build PR, when `04-build/src` exists for it to build | |
| A8 | (agent pre-review) Loop-time, TB6612, TMAG5273 and backlash numbers are estimates (UNVERIFIED list in design §8) | M | measured in build tasks T3/T6/T10/T12 before 05-verification | |

Fork method (Q4): **owner 2026-12-13: vendored copy per fork-plan.md.**

Agent pre-review by agent:claude-fw-mot on 2026-12-13; owner answers to Q1–Q6 recorded the same day.

## Review outcome (2026-12-14)
The owner approved the design ("they all look good") and delegated the open questions to the Project Manager, who
confirmed the answers below. No finding remains open; A4 and A8 need no decision (A8 is closed by measurements in
build tasks T3/T6/T10/T12).

| Q | Answer | Applied in |
|---|---|---|
| Q1 | Meet R05 on Rev A with the small opto adapter on Pico GPIO26 | requirements.md Q1; ELC-MCB adapter request (Intake MCORE-101); ICD-06 §6.2 (PR #17) |
| Q2 | Dual loop accepted | design.md D3, §3.2 |
| Q3 | M100–M128 table and the `!F` wording ("queued ≤ 1 ms, at host ≤ 2 ms") accepted | ICD-06 §6.2 (PR #17) |
| Q4 | Vendored copy | fork-plan.md §2 |
| Q5 | Board A motion-controller ISR 2 → 4 kHz accepted | design.md §3.4, fork-plan.md §3 |
| Q6 | Add `.github/workflows/firmware-ci.yml` in the build PR | fork-plan.md §3 step 2; `02-design/ci/firmware-ci.yml` | The owner fills reviewers and resolutions and passes
03-review/GATE.md (human-only gate).
