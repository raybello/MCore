# WET-BNC · Design review

| Field | Value |
|---|---|
| Unit | WET-BNC, Plane: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC) |
| Design commit | the commit of this PR that passes the 02-design gate (see the PR) |
| Reviewers | Project Manager under owner delegation (design questions Q2–Q11); owner (cost, Q1); gate signed by a human in `00-program/people.yaml` |
| Agent pre-review | agent:claude-wet-bnc, 2026-12-14. **This is not an approval.** |
| Date | open |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | BOM $2,015 per cell vs the $900 allocation (+$1,115); the MV target $600 assumed the coater + $150 and did not count air-operated valves or 4 drain valves | H | Owner question Q1 with levers to ≈ $1,540; allocations.py MV row updated | this PR |
| P2 | The ICD-03 approach A = 40 puts the wafer into the raised lid skirt | H | A = 25 with a 65 mm lid stroke; ICD-03 change Q6 | this PR |
| P12 | Full-cycle check (owner request): with A = 20 and the CTS 55 mm stroke, the 143 mm straight entry through the shutter opening passes 19.2 mm from the closed CTS lid (rule 20) | H | **Fixed:** A = 25 + 65 mm stroke (same cylinder family): whole path incl. the entry scores 0.08, 42.1 mm to the CTS lid, joint margin 10.8°, skirt 16.9 mm; full-cycle GIF with exact BRepExtrema distances shows 0 red / 0 amber frames (`cad/bnc_cycle_gif.py`, `img/cycle.gif`, `img/cycle_clearance.png`) | this PR |
| P3 | A moving drain spout over 4 funnels passes over other funnels while it moves: no funnel order keeps oxidiser and solvent apart | H | Replaced by 4 NC drain valves + decoder + pneumatic dispense gating + AQX/SLV latches; 0 failing sequences of 1.74 M (calcs E1) | this PR |
| P4 | Acetone spin-off can take the bowl stub to ~76 % LEL for ≤ 10 s (duct ≤ 10 %) | M | Vapour space with no ignition source; recipe rule and SAF-HAZ confirmation Q10; PID check at M3 | this PR |
| P5 | Air-equilibrated DI water (1.25 MΩ·cm) barely exceeds the 1.2 trip | M | R20 + polishing cartridge; supply self-check before every run | this PR |
| P6 | The reused CTS drive plate does not fit the WET floor tray at any motor angle | M | W02 = the CTS M02 drawing with a trimmed outline; motor at −118°; turret 3.7/6.2 mm to the tray walls | this PR |
| P7 | The unit cannot bolt to the deck without piercing the WET-EXH floor tray; drains and supplies must cross the tray floor | M | Q2 (stand in the tray, ICD-01 deviation), Q3 (raised bulkhead pedestal, WET-EXH) | this PR |
| P8 | Rectangular pressurised supply bottles would yield at the relief pressure | M | Round PP bottles (Q4) | this PR |
| P9 | The bowl is 35 h of Carvera time and makes the M3 Carvera load 11 d late | M | Q7: tube-stock bowl (~6 h) | this PR |
| P10 | CTS-SPN calcs B10 divides the spindle torque by the pulley ratio (should multiply: motor torque = 2 × spindle torque) | M | Not a WET-BNC item: intake on CTS-SPN; corrected the coater still passes (≈ 1.8×); WET uses the correct formula (2.2× at 3000 rpm) | intake |
| P11 | Unverified bought-part data: air-operated valve response, BLD-305S low speed, DI cartridge, PP–iodine compatibility, rinse mixing volume | L | 04-build open items OI-1…OI-5; margins in D2 (3σ ≤ ±8.9 %) and F1 | this PR |

## Decisions
Open: the Project Manager answers Q2–Q11 (design.md §12), the owner answers Q1, and a human signs `GATE.md`.
