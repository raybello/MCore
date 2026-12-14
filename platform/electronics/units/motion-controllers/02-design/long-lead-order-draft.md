---
order: ELC-MCB-LL-10
route: jlcpcb (+ cots kit)
status: draft          # retired 2026-12-14: superseded by 00-program/bom/orders/ORD-009 (only the owner changes order status)
prepared_by: agent:claude-elc-mcb
date: 2026-12-13
retired: 2026-12-14
superseded_by: 00-program/bom/orders/ORD-009-jlcpcb-fine-stage-pcbs.md
master_bom_line: 00-program/bom/master-bom.csv LL-10
---
# RETIRED · duplicate draft of the v4 board order

**Do not order from this file.** At the design review (2026-12-14, [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/),
decision M5) the two drafts for the same JLC boards were merged into one:
**`00-program/bom/orders/ORD-009-jlcpcb-fine-stage-pcbs.md`** — control board × 5 with partial PCBA on 2, encoder splitter × 5,
ball-joint plate × 15, one cart. Everything this draft held is there: gerber paths and SHA-256, JLC settings, the
three LCSC numbers that were blank (J5 C131334, C1–C3 C1579331, J1–J3 C5116483), the "do not place" list, the cost
estimate and the owner procedure after delivery.

The owner-bought COTS kit (Pico 2, TB6612 breakouts, 5 V buck, C4–C6, R1/R2, mating connectors, DDR-30G-12 and
DDR-15G-5) stays in `bom.csv` (rows A-*). The owner action to place the order and check the CPL preview is
[MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/).

The file is kept (not deleted) because the 02-design gate cites it as evidence.
