# PRS-T1S · Design review

| Field | Value |
|---|---|
| Design commit | 431fbb1 |
| Reviewers | owner (pending); agent pre-review by agent:claude-prs-t1s |
| Date | pre-review 2026-12-13 |

Agent pre-review: the items the owner should decide or check. The owner fills the resolutions and passes
`GATE.md` (human gate).

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | ORD-010 LL-11 (Gesswein CP2 90°) is a 3/8 in × 2 in dresser point: it cannot fit the tool or the R04 envelope, and its tip radius is unknown. The design needs a custom Ø0.5 (or Ø1.0) mm shank, 90°, R 2 / 5 µm stylus (`02-design/stylus-spec.md`). | H | Owner: cancel LL-11 and send the RFQ in stylus-spec.md (recommended), or choose the Zeiss fallback | |
| 2 | Only 1 bare Si wafer is left for the trials. The plan fits on it with 4 strip/recoat cycles, but has no spare (`02-design/scribe-trials.md`). | M | Owner: buy 2 more bare wafers (≈ $92) by 2027-01-25 (recommended) or accept the risk | |
| 3 | A vertical stylus on the optical axis hides its own contact point; the line is visible from 0.4–0.6 mm (Ø0.5 shank) behind the tip, and the cartridge arm blocks 34–59 % of the pupil (calcs I). The tip position comes from a touch mark (R14). | M | Owner: accept the view limits, or ask for a tilted-stylus variant (needs a change to R04 and an ADR) | |
| 4 | Dock geometry is proposed by this unit: ball plane H_w + 40 mm, ball-circle centre 60 mm on −Y, dock rotated 180°, ≥ 16 mm column opening (design.md 1). | M | PRS-DCK to accept or change (Plane Intake) | |
| 5 | FW-MOT interface items: 4.44 kHz samples, ratio Bz/Bx with a 3rd-order calibration, loop bandwidth ≤ 10 Hz (flexure mode 31 Hz), tare before touchdown, Z travel after contact ≤ 1.2 mm (design.md 4). | M | FW-MOT / PGM-REQ via Plane Intake | |
| 6 | Assumptions to confirm on the built tool: resist hardness 0.2–0.4 GPa, drag ratio ≤ 0.5, flexure-mode Q (Cu damper reserved if Q > 10), cartridge magnet pull at the gap. | L | Measured in the bare-Si trials and the 05 tests | |
| 7 | A 1 mg balance is in the BOM for the force calibration (C-BAL). | L | Owner: confirm whether one is already available | |
