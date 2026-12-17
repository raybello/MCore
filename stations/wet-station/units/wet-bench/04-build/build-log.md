# WET-BNC · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-15 | agent:claude-pgm-bom | WET-R03 moved mill-carvera → **jlcpcb** (owner decision, PM item 25; ORD-018, [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/)); order version of the CTS-SPN M03 drawing in `jlcpcb/` | **Deviation:** bearing seats Ø19 H7 open to the ends (design STEP had closed pockets, not machinable), 4 × Ø3.4 flange holes on PCD 50 added → WET-W02 needs 4 × M3 tapped on PCD 50 | `bom-changes.csv`, `jlcpcb/WET-R03.pdf` |
| 2026-12-15 | agent:claude-pgm-bom | Reused CTS drive follows the CTS change (PR #71): W02 regenerated with 4 × M3 tapped on PCD 50 and the Ø14 bore, R04 floor 1 mm, spacer sleeves WET-C25 and 4 housing screws in `bnc_cad.py`; WET-R03 package = the CTS M03 design STEP | M3 screw heads 0.82 mm under the pod cover (checked) | `verification/spindle_stack_output.txt`, `img/spindle_stack_section.png` |
| 2026-12-16 | agent:claude-cts-layout | **Hand-off heading 166° → 169°** (PM-approved, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)): the real ARM-WEE neck kept 2.32 mm from the WET-EXH shutter (rule 3); 3.57 mm, other 21.9 / 20, jm 14.9° at 169°; seat unchanged | teach only | `img/retaught_wet_bnc_heading.png` |
