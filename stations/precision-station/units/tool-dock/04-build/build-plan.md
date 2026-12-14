# PRS-DCK · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| Order DCK-BAR (dock bar) at JLCPCB CNC: owner uploads `jlcpcb/DCK-BAR.step` + `jlcpcb/DCK-BAR.pdf`, checks the quote per ORD-018 | jlcpcb (was mill-carvera; owner decision 2026-12-14, `bom-changes.csv`) | human (owner places ORD-018) | 0.5 | order by 2026-12-18 |
| Receive DCK-BAR (≈ 2027-01-02, 15 d door to door, UNVERIFIED) and check it per `jlcpcb/DCK-BAR.pdf` sheet 2: six Ø4 m6 pins press in by hand without shake (groove 4.00 −0.01); pad flatness ≤ 0.02; M2.5/M2/M5 threads; log the result in `build-log.md` | inspection | human | 1 | DCK-BAR delivered |

## Fab route change (2026-12-14)
DCK-BAR moves from `mill-carvera` to `jlcpcb` (owner decision 2026-12-14, `00-program/bom/carvera-rev1.md` 6a: one
Carvera cannot carry the M1 batch; this part alone was 38 h of Carvera time). The build-stage BOM change is
`bom-changes.csv` (it replaces the `02-design/bom.csv` line; the PGM-BOM scripts read it). Order package:
`jlcpcb/` (README there). Order draft: `00-program/bom/orders/ORD-018-jlcpcb-cnc-large-aluminium.md`. Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM).
