# Architecture decision records

Owner: PGM-RSK (MCORE-63). Template: `ADR-template.md`. Supporting numbers: `calcs/`.
An ADR is changed only by a superseding ADR once accepted. Gate M0 requires ADR-0001…0015 accepted
(plan.md section 10.2; 0007…0015 added by Proposed plan change P1). All 15 are accepted (`00-program/gates/M0.md` row 4, 2026-12-23).

| ADR | Title | Status |
|---|---|---|
| 0001 | Macro/micro architecture | accepted 2026-12-14 |
| 0002 | MVP field limited to 50 × 50 mm | accepted 2026-12-14 |
| 0003 | Single-wafer spin processing instead of dip tanks | accepted 2026-12-14 |
| 0004 | Reuse the Open Micro-Manipulator controller for the coarse stage | accepted 2026-12-14 |
| 0005 | Probe card on a standard DFT pad array | accepted 2026-12-14 |
| 0006 | Silver epoxy only for MVP attach | accepted 2026-12-14 |
| 0007 | MCore is open source | accepted (owner) |
| 0008 | Pattern by scribing a resist mask (isolation routing), then wet etch | accepted 2026-12-13 |
| 0009 | S1813-class positive resist as scribe mask | accepted 2026-12-13 |
| 0010 | Buy wafers pre-coated; no deposition in the cell | accepted 2026-12-13 |
| 0011 | Offset nozzle tool docked in the precision station | accepted 2026-12-13 |
| 0012 | Printed PETG fine stage for MVP, milled for v1.0 | accepted 2026-12-13 |
| 0013 | Linear magnet-array encoders on the coarse stage | accepted 2026-12-13 |
| 0014 | One cell PC with USB controllers; safety in hardware | accepted 2026-12-13 |
| 0015 | reBot B601-DM as the cell arm | accepted (owner) |
| 0016 | PRS chuck locates the wafer edge only; flat angle from the prealigner | accepted (owner decision 2026-12-13, PR #15) |
| 0017 | Cell mass cap 170 kg with hybrid enclosure panels and the compressor off the cell | accepted (owner decision 34, 2026-12-14) |
| 0018 | CAD conventions (mm, Z up, bench frame, per-unit STEP + GLB exports, placements and materials files) and the automatic cell assembly | accepted (owner decision 35, 2026-12-14) |
| 0019 | Arm Cat 1 stop, front-door guard locking, key-switched development mode (SYS-016) | accepted (owner decision 36, 2026-12-14, SAF-HAZ review) |
| 0020 | Compliance path for v1.0 sales (US R&D kit to IEC/UL 61010, no chemicals shipped) | proposed (SAF-HAZ review 2026-12-14; owner to accept, [MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/)) |
| 0021 | One hotplate: CUR-HOT does soft bake and cure; CTS-HOT dropped | accepted (owner decision 38, 2026-12-14, ARM-INT design review Q5) |
| 0022 | Wet extraction is site-supplied to an MCore interface spec (WET-EXH-R02 relaxed); low-cost prototype fan with owner-accepted risk | accepted (owner decision 2026-12-14, WET-EXH review Q3, PR #50) |
| 0023 | CTS-SPN to the front strip (seat (528, 140), heading −22°); ARM-RCK plate C (slot 3 + accessory block) to the vacated CTS zone, so the CTS hand-off passes the strict SW-ORC twin (F9 / F11) | accepted (owner item 25, 2026-12-16; F3 by PM decision (a); [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)) |
| 0024 | Swap WET-EXH, WET-BNC, and CUR-HOT (plus enclosure wet vents/exhaust) from left to top-right/right, and move PRS rigidly (rot +90°) to top-left for direct right-side room venting | accepted (owner request 2026-12-17, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)) |
| 0025 | Adopt NVIDIA Isaac Sim 5.x + Isaac Lab on RBPC (RTX 5070 Ti) for PhysX 5 wafer-on-fork physics, RTX camera simulation, and CMDP RL arm motion control behind the authoritative `mcore_twin_native` safety shield | accepted 2026-12-18 (PM under owner delegation; Phases 0–2 merged in PRs #99–#101, [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)) |

Decisions deliberately **not** recorded here because another unit owns them: pricing (plan 11 → GTM-BIZ ADR). The
compliance path (SAF-HAZ-R04) is ADR-0020, filed from the SAF-HAZ analysis.
