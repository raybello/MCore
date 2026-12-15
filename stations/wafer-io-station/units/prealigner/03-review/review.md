# WIO-PAL · Design review

| | |
|---|---|
| Unit | WIO-PAL, Plane [MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/) |
| Reviewed | `02-design/` at the PR head (requirements R01–R15, design.md, calcs, CAD, BOM) |
| Reviewer | **open: the Project Manager (owner delegation) or the owner signs `GATE.md`** |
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

## Findings (reviewer)

| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| | | | | |
