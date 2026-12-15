---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-elc-iob  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15      # YYYY-MM-DD
evidence: [platform/electronics/units/station-io-board/02-design/design.md, platform/electronics/units/station-io-board/02-design/bom.csv, platform/electronics/units/station-io-board/02-design/calcs/io_census.yaml, platform/electronics/units/station-io-board/02-design/calcs/iob_census.py, platform/electronics/units/station-io-board/02-design/calcs/iob_census_output.txt, platform/electronics/units/station-io-board/02-design/calcs/io_census.csv, platform/electronics/units/station-io-board/02-design/calcs/iob_calcs.py, platform/electronics/units/station-io-board/02-design/calcs/iob_calcs_output.txt, platform/electronics/units/station-io-board/02-design/cad/gen_kicad.py, platform/electronics/units/station-io-board/02-design/cad/kicad/iob_main.kicad_sch, platform/electronics/units/station-io-board/02-design/cad/kicad/iob_exp.kicad_sch, platform/electronics/units/station-io-board/02-design/cad/kicad/expected_nets.csv, platform/electronics/units/station-io-board/02-design/cad/iob_cad.py, platform/electronics/units/station-io-board/02-design/cad/iob_cad_output.txt, platform/electronics/units/station-io-board/02-design/cad/export/ELC-IOB.step, platform/electronics/units/station-io-board/02-design/cad/export/ELC-IOB.glb, platform/electronics/units/station-io-board/02-design/cad/jlc/IOB-M_bom_jlc.csv, platform/electronics/units/station-io-board/02-design/cad/jlc/IOB-X_bom_jlc.csv, platform/electronics/units/station-io-board/02-design/img/block_diagram.png, platform/electronics/units/station-io-board/02-design/img/safety_logic.png, platform/electronics/units/station-io-board/02-design/img/io_census.png, platform/electronics/units/station-io-board/02-design/img/assembly.png, platform/electronics/units/station-io-board/02-design/img/iob_main_board.png, platform/electronics/units/station-io-board/02-design/img/iob_expansion_board.png, platform/electronics/units/station-io-board/02-design/img/cell_context.png, 00-program/bom/cost-allocations.md]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · ELC-IOB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-50] ELC-IOB · design: gate`, then run
`python3 tools/unit.py advance ELC-IOB` in the same PR so `unit.yaml` moves to the next stage.

Design gate passed 2026-12-15 with open items for the design review: cost $300 vs $156 (Q11, owner), source
conflicts C1–C9 (Q1–Q9, Project Manager), the Phoenix fit (Q10) and the F42 second feed (Q12). The schematic is a
block-level skeleton generated from the census; transistor-level capture, ERC/DRC and the routed layout are 04-build
(design.md §15).
