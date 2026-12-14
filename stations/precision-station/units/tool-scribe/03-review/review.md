# PRS-T1S · Design review

| Field | Value |
|---|---|
| Design commit | dc531a4 (PR #21) |
| Reviewers | raybello (owner); agent pre-review by agent:claude-prs-t1s |
| Date | 2026-12-14 (owner approval); pre-review 2026-12-13 |
| Outcome | **Approved.** The owner approved the design on 2026-12-14 ("they all look good", Orca item comment) and delegated the answers to the open questions to the Project Manager. The answers below are recorded as owner decisions. |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | ORD-010 LL-11 (Gesswein CP2 90°) is a 3/8 in × 2 in dresser point: it cannot fit the tool or the R04 envelope, and its tip radius is unknown. The design needs a custom Ø0.5 (or Ø1.0) mm shank, 90°, R 2 / 5 µm stylus (`02-design/stylus-spec.md`). | H | **Do not buy LL-11.** ORD-010 set to `cancelled` (superseded by the RFQ); master BOM LL-11 now carries the RFQ styli at the same $412 placeholder; cost roll-up updated. `stylus-spec.md` stays as the RFQ; sending it is an owner action in Plane (non-blocking for this gate). | this PR |
| 2 | Only 1 bare Si wafer is left for the trials. The plan fits on it with 4 strip/recoat cycles, but has no spare (`02-design/scribe-trials.md`). | M | **Buy 2 more bare wafers** by 2027-01-25: CAD 45.99 = USD 32.00 each, **about USD 64** (corrected from the earlier $92). Owner purchase MCORE-103, non-blocking. | this PR |
| 3 | A vertical stylus on the optical axis hides its own contact point; the line is visible from 0.4–0.6 mm (Ø0.5 shank) behind the tip, and the cartridge arm blocks 34–59 % of the pupil (calcs I). The tip position comes from a touch mark (R14). | M | **Accepted:** vertical stylus, tip position from a touch mark (R14). No ADR needed; R04 unchanged. | this PR |
| 4 | Dock geometry is proposed by this unit: ball plane H_w + 40 mm, ball-circle centre 60 mm on −Y, dock rotated 180°, ≥ 16 mm column opening (design.md 1). | M | **Accepted as the PRS-DCK starting point**; recorded as an input to PRS-DCK (MCORE-27) through Plane Intake MCORE-104. PRS-DCK may still refine it with this unit. | this PR |
| 5 | FW-MOT interface items: 4.44 kHz samples, ratio Bz/Bx with a 3rd-order calibration, loop bandwidth ≤ 10 Hz (flexure mode 31 Hz), tare before touchdown, Z travel after contact ≤ 1.2 mm (design.md 4). | M | Passed to FW-MOT / PGM-REQ via Plane Intake MCORE-105. | — |
| 6 | Assumptions to confirm on the built tool: resist hardness 0.2–0.4 GPa, drag ratio ≤ 0.5, flexure-mode Q (Cu damper reserved if Q > 10), cartridge magnet pull at the gap. | L | Measured in the bare-Si trials and the 05 tests. | — |
| 7 | A 1 mg balance is in the BOM for the force calibration (C-BAL). | L | **Assume none is on hand:** C-BAL stays in the BOM and is an owner purchase item in Plane. | this PR |
