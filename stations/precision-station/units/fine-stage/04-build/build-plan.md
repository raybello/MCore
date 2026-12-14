# PRS-FST · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| Order FST-BAS-M (v1.0 base frame) at JLCPCB CNC: owner uploads `jlcpcb/FST-BAS-M.step` + `jlcpcb/FST-BAS-M.pdf`, checks the quote per ORD-018 | jlcpcb (was mill-carvera; owner decision 2026-12-14, `bom-changes.csv`) | human (owner places ORD-018) | 0.5 | order by 2026-12-18 |
| Receive FST-BAS-M (≈ 2027-01-02, 15 d door to door, UNVERIFIED) and check it per `jlcpcb/FST-BAS-M.pdf` sheet 2: pedestal pads: motor rear caps sit flat (0.05 feeler); underside flatness ≤ 0.02 on a surface plate (else face on the Carvera or lap); log the result in `build-log.md` | inspection | human | 1 | FST-BAS-M delivered |

## Fab route change (2026-12-14)
FST-BAS-M moves from `mill-carvera` to `jlcpcb` (owner decision 2026-12-14, `00-program/bom/carvera-rev1.md` 6a: one
Carvera cannot carry the M1 batch; this part alone was 78 h of Carvera time). The build-stage BOM change is
`bom-changes.csv` (it replaces the `02-design/bom.csv` line; the PGM-BOM scripts read it). Order package:
`jlcpcb/` (README there). Order draft: `00-program/bom/orders/ORD-018-jlcpcb-cnc-large-aluminium.md`. Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM).
