# PRC-TVY · Test vehicles and yield — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.5.2 PRC-TVY · Test vehicles and yield — MCORE-59
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRC-TVY-R01 | TV-0 | process coupon: combs and serpentines at 40/30/20/15/10 µm, line-width ladder, overlay verniers, Kelvin structures incl. a Kelvin joint structure per bonded terminal (split force/sense pads, for PRC-RCP-R05 joint resistance) and 1 × 1 mm etch-rate windows (for PRC-RCP-R03) | I |
| PRC-TVY-R02 | TV-1 | functional: 555-class LED blinker on 20/20 µm wiring, 0402 R/C, SOIC-8, 0603 LED, DFT pad array; fits 20 × 20 mm | D |
| PRC-TVY-R03 | TV-2 | 10/10 µm fan-out to a 0.4 mm pitch WLCSP placed face-down on epoxy | D |
| PRC-TVY-R04 | Yield | automatic yield report per run and trend chart over runs | T |

## Dependencies
* PRC-RCP ([MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/)) design Q5, accepted by the PM review
  2026-12-21 and folded into R01 by the PGM-REQ catch-up of 2026-12-21
  ([MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/)): the D7 joint-resistance test needs a Kelvin
  joint (force and sense pads split at each terminal, so the pad and trace resistance drop out) and the D4 etch-rate
  test needs open 1 × 1 mm Au windows on TV-0.

## Open questions
