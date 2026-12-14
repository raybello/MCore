---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-elc-mcb   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/electronics/units/motion-controllers/02-design/design.md
  - platform/electronics/units/motion-controllers/02-design/bom.csv
  - platform/electronics/units/motion-controllers/02-design/long-lead-order-draft.md
  - platform/electronics/units/motion-controllers/02-design/calcs/v4_extract.py
  - platform/electronics/units/motion-controllers/02-design/calcs/v4_board_facts.md
  - platform/electronics/units/motion-controllers/02-design/calcs/motor_current.py
  - platform/electronics/units/motion-controllers/02-design/calcs/motor_current.out.txt
  - platform/electronics/units/motion-controllers/02-design/calcs/pwm_jitter.md
  - platform/electronics/units/motion-controllers/02-design/calcs/i2c_hall_timing.md
  - platform/electronics/units/motion-controllers/02-design/calcs/revb_power_io.md
  - platform/electronics/units/motion-controllers/02-design/cad/mcb_tray.py
  - platform/electronics/units/motion-controllers/02-design/cad/mcb_tray.step
  - platform/electronics/units/motion-controllers/02-design/cad/v4-jlcpcb/
  - platform/electronics/units/motion-controllers/02-design/cad/v4-kicad/
---
# Gate 02-design · ELC-MCB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-49] ELC-MCB · design: gate`, then run
`python3 tools/unit.py advance ELC-MCB` in the same PR so `unit.yaml` moves to the next stage.

Scope note (agent): Rev A (v4, R01-R03) is fully defined and orderable. Rev B (R04) is specified to block
level with part choices and calcs; schematic capture and layout are follow-on design work after the owner's
review decides Q1/Q4/Q5. The reviewer may send the unit back to design if a captured Rev B schematic is
required before review.

## Revision after the gate
* 2026-12-14 (design review, [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)): design.md "Changes since the 02-design gate" M1–M11; `calcs/motor_current.py`
  re-run (fine-stage factor 0.4, D3 check); `calcs/revb_power_io.md` §6 VM sensing and §7 tool-port buffer;
  `calcs/v4_extract.py` fills the 3 missing LCSC numbers (BOM CSV regenerated); `long-lead-order-draft.md` retired in
  favour of `00-program/bom/orders/ORD-009`. No KiCad, gerber or tray geometry changed. The gate stays passed;
  decisions in `03-review/review.md`.

