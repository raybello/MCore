# WIO-CAS · Design review

| | |
|---|---|
| Unit | WIO-CAS, Plane [MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/) |
| Reviewed | `02-design/` at the PR head (requirements R01–R14, design.md, calcs, CAD, BOM) |
| Reviewer | Project Manager under owner delegation: round 1 on 2026-12-14, Q5 fix checked and accepted on 2026-12-14; `GATE.md` signed `raybello` (as PR #54) |
| Agent pre-review | agent:claude-wio, 2026-12-14 (below); not an approval |

## Agent pre-review (findings the reviewer should check first)

| # | Finding | Severity | Resolution / question |
|---|---|---|---|
| P1 | R01 (standard 25-slot PP cassette) cannot be met with the DR-04 fork; the design is a custom 5-slot carrier | major (requirement change) | Q1: change R01 through PGM-REQ; option (b) second narrow fork kept for v1.1 |
| P2 | WIO zone exceeded: carrier front y 178.7 (zone ≤ 150), top deck + 253.5 (≤ 200) | major (ICD-01) | Q2: extend the zone to y ≤ 185 / ≤ 260 high over the carrier; neighbours pass (wio_arm_check N) |
| P3 | R03 mapping by a touch check with S5, no reflective sensor; double wafers not detected | minor | Q3: accept, or add per-shelf sensors (+$35) |
| P4 | First-pick location budget ±0.34 of ±0.40 (wafer diameter dominates) | thin margin | Q5: order 100 ± 0.2 mm wafers; measured in 05 (25 loads) |
| P5 | Slot 1 path 22.5 mm from the CUR lid, joint margin 16.4° | thin margin | heading −105 spare (22.0 mm); keep the CUR lid closed during WIO moves (the scene already has it closed) |
| P6 | The first CAD sweep put a returned wafer on a stop pin with the DR-03 +1.5 mm error (0.75 mm back-off) | fixed in design | back-off 2.0 mm (cas_params.PLACE_BACKOFF), retreat margin 6.65 mm |
| P7 | Cost $94 vs $60 | owner | Q11 |
| P8 | H7 holes (posts, L1/L2) and spacer length ±0.02 are tighter than the Carvera holds | process | hand reamer and micrometer check (design §10) |


## Review round 1 (Project Manager, PR #66 comment 7721667514, 2026-12-14)

Q1–Q4 and Q6–Q10 are approved as recommended. Q5 is not accepted as written (design to SEMI M1 ± 0.5 mm). Q11 is the
owner's, and the owner accepted it for rev 1. The thin margins are accepted for design, to be measured in 05: flat
0.015° (INL), orientation chain 0.47 of 0.5°, and the slot-1 path at 22.5 mm with the CUR lid closed during WIO moves.
The reviewer checked the Q5 fix and accepted it (round 2, below).

## Findings (reviewer)

| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| PM-R1 | Round 1 Q5 (design to SEMI M1 100 ± 0.5 mm) | major | **Fixed at 200d7e2, accepted.** The fix uses the lot-diameter feed-forward (CoC or one bench measurement, ±0.1 mm). The prealigner R cross-check stops the run after the first wafer. The 99.5 / 100.5 mm sweeps pass with no contact even without the feed-forward, so a wrong lot diameter can at most mark the edge band on one wafer | 200d7e2 |
| PM-R2 | Q1–Q10 | — | Decided in round 1 (approved as recommended, Q5 as above); follow-ups in PGM-REQ [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/), SW-ORC [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/), ELC-MCB [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/) | 200d7e2 |
| PM-R3 | Q11 cost | owner | Owner-accepted for rev 1; levers in the MV study (`cost-allocations.md`) | 200d7e2 |
| R1-Q5 | Q5 not accepted: design to SEMI M1 100 ± 0.5 mm; at ±0.5 the R07 budget about the nominal pose is ±0.47 > ±0.40 | major | **Fixed in design.** Stop geometry cannot help (the size term ≥ 0.25 for any stop angle; a front reference lies in the paddle sweep). Change: lot-diameter feed-forward, with `wafer_d_mm` required in the run, the pick pose moved by seat_shift(R_lot), and the prealigner cross-checking R. Result: ±0.22 worst about the size-corrected pose; pad band ≥ 0.18 mm and slot ≥ 0.26 mm for 99.5–100.5. R07 reworded (the prealigner is downstream of every first pick). CAD sweeps at 99.5 / 100.5: worst 0.73 / 0.33 mm exact, no contact (calcs F, design §4.3, §5) | 200d7e2 |
| R1-Q1–Q4 | approved as recommended; Q3 limitation recorded: no double-wafer detection (one wafer per shelf) | — | PGM-REQ intake [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/) | 200d7e2 |
| R1-Q9/Q10 + thin margins | approved; slot-1 path 22.5 mm needs the CUR lid closed during WIO moves | — | SW-ORC intake [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/): flat-critical PRS visits from WIO-PAL, first pick to WIO-PAL, CUR-lid-closed interlock, lot-diameter feed-forward, touch check, carrier interlocks | 200d7e2 |
| R1-Q11 | cost $94 vs $60 | owner | **Owner: accepted for rev 1**; levers are MV-study candidates in `cost-allocations.md` (offcut 6061 −$25 to −$40, ESD PEEK offcut −$12) | 200d7e2 |

**Result:** the design review passed on 2026-12-14. The Project Manager signed under owner delegation (`GATE.md` approved_by raybello; evidence: PR #66, this review.md, [MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/)). The unit advances to build.

## Post-review change: slot 1 pick exit rises 10 mm (2026-12-16, PM-approved, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

With the real ARM-WEE fork in the SW-ORC twin (F3, layout E placement PR) the slot 1 pick exit (125 mm at Z_s + 2 with
the wafer, SW-ORC F2) took the fork neck to **11.3 mm** from the closed CUR-HOT lid pan (rule 20). Seat, heading,
entry, release depth and the 90 mm place retreat are unchanged. The pick exit from slot 1 now rises 10 mm, to the slot 2
exit height, between 70 and 125 mm out (the wafer is out of the slot by then), then lifts 50 mm.

| Pick exit, slot 1 | Fork → CUR lid (20) | Wafer → carrier (3) | Result |
|---|---|---|---|
| straight 90–110 mm (ICD retreat) | 16.6–20.8 | −0.8 to −0.1 (top plate on the lift) | FAIL |
| straight 125 mm (before) | 11.3 | 14.9 | FAIL |
| **125 mm, rising 10 mm from 70 mm (taught)** | **20.6** | **14.9** | **pass** |

Slots 2–5 unchanged and pass; slot 5 now also passes (F2 came from the ARM-INT neck allocation). Intake [MCORE-255](https://plane.raybello.com/voltpak/browse/MCORE-255/)
(WIO-CAS, ARM-WEE), closed by this PR. Render: `04-build/img/retaught_wio_cas_slot1.png`.
