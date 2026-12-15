# WIO-PAL · Design review

| | |
|---|---|
| Unit | WIO-PAL, Plane [MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/) |
| Reviewed | `02-design/` at the PR head (requirements R01–R15, design.md, calcs, CAD, BOM) |
| Reviewer | Project Manager under owner delegation: round 1 on 2026-12-14, Q5 fix checked and accepted on 2026-12-14; `GATE.md` signed `raybello` (as PR #54) |
| Agent pre-review | agent:claude-wio, 2026-12-14 (below); not an approval |


## Agent pre-review (findings the reviewer should check first)

| # | Finding | Severity | Resolution / question |
|---|---|---|---|
| P1 | Position moved from the ARM-WEE proposal (240, 120) to (255, 120), heading −70 | design change | Q6: 25 mm wafer-to-wafer to the carrier instead of 10; arm score 0.20 |
| P2 | Flat accuracy 0.185° of ±0.2° rests on an assumed 0.10° MT6835 INL | thin margin | measured in 05; fallback self-calibration + LUT on the reference wafer |
| P3 | Orientation chain to PRS: direct 0.47° of 0.5 (assumed arm yaw ±0.135°); via CUR 0.74° worst | thin / routing | Q10: SW-ORC routes every flat-critical PRS visit straight from the prealigner |
| P4 | R05 90 mm retreat fails (CUR lid 14.3 mm); 70 mm used | requirement change | Q8 |
| P5 | MCB-C uses GPIO28/ADC2 and the axis-3 pins of a v4 board | interface | Q7: ELC-MCB confirms; fallback: own Pico 2 carrier board |
| P6 | Fork tail passes ~5 mm above the WIO-CAS nest pedestal on the retreat (same station) | thin margin | rule ≥ 3 met; the pedestal corner can be chamfered in build if the teach shows less |
| P7 | Cost $192 vs $140 | owner | Q11 |
| P8 | Bearing bores Ø22 H7 coaxial and chuck flatness ≤ 0.01 beyond the Carvera | process | hand reamer / lapping (design §12); fallback JLCPCB CNC for the housing |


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
| R1-Q5 | design to SEMI M1 100 ± 0.5 mm | major | **Done.** Edge window ±2.43 / ±2.48 mm at 99.5 / 100.5 (R10 ±2.0); Monte Carlo with Ø ±0.5: centre 38 µm, flat 0.18°, radius ~1 µm (the cross-check for the WIO-CAS feed-forward); CAD sweeps at 99.5 / 100.5: no contact, 1.00 mm (set-down frame), 4.84 mm to WIO-CAS | 200d7e2 |
| R1-Q6–Q8 | approved as recommended | — | position (255, 120), heading −70; MCB-C (ELC-MCB intake [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)); 70 mm retreat (PGM-REQ [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/)) | 200d7e2 |
| R1-Q9/Q10 | approved | — | ICD-06 paths in [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/); routing rule in SW-ORC [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/) | 200d7e2 |
| R1-Q11 | cost $192 vs $140 | owner | **Owner: accepted for rev 1**; levers are MV-study candidates (S6 into the ELC-IOB budget −$18, offcut 6061 −$25) | 200d7e2 |

**Result:** the design review passed on 2026-12-14. The Project Manager signed under owner delegation (`GATE.md` approved_by raybello; evidence: PR #66, this review.md, [MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)). The unit advances to build.
