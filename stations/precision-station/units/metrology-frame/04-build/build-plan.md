# PRS-MFR · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| Order MFR-108 (bridge plate) at JLCPCB CNC: owner uploads `jlcpcb/MFR-108.step` + `jlcpcb/MFR-108.pdf`, checks the quote per ORD-018 | jlcpcb (was mill-carvera; owner decision 2026-12-14, `bom-changes.csv`) | human (owner places ORD-018) | 0.5 | order by 2026-12-18 |
| Receive MFR-108 (≈ 2027-01-02, 15 d door to door, UNVERIFIED) and check it per `jlcpcb/MFR-108.pdf` sheet 2: pad and flange faces flat and parallel ≤ 0.05; Ø4 h6 pins fit the two H7 dowel holes; it goes on the PRS bench rig first; log the result in `build-log.md` | inspection | human | 1 | MFR-108 delivered |

## Entry conditions (design review 2026-12-14, `../03-review/review.md`)
1. **Hard condition:** no bridge column (MFR-101, master BOM LL-21) is ordered before PRS-FST confirms its X half-width
   ≤ 78 mm and ICD-08 8.4 records it ([MCORE-121](https://plane.raybello.com/voltpak/browse/MCORE-121/)).
2. Column route from the quotes of [MCORE-119](https://plane.raybello.com/voltpak/browse/MCORE-119/): JLCPCB unless
   SendCutSend CNC is cheaper (then PGM-REQ adds that route to `00-program/fab-routes.yaml` first).
3. Granite (ORD-006) only after the McMaster insert answer of [MCORE-120](https://plane.raybello.com/voltpak/browse/MCORE-120/).
4. Sorbothane calculator run for 0510120-70-10 at 18.1 lb, 4 mounts: accept if f_n is 8–15 Hz, otherwise decide by the
   tap test.
5. ~~PRS-OPT confirms the face pattern placement (single change in `../02-design/calcs/params.py`).~~ **Done** (PR #34): ICD-08 8.6 pattern centre changed to H_w + 120 and dowels to (0, H_w + 70) / (0, H_w + 167) per PRS-OPT review 2026-12-14.
6. On receipt: weigh the PBC stages (loaded-station margin 0.26 kg to 35 kg).

## Verification hooks carried from the review
* R09: tap test at the clear-height setting used; inboard foot brackets plus an ADR only if f1 < 200 Hz.

## Fab route change (2026-12-14)
MFR-108 moves from `mill-carvera` to `jlcpcb` (owner decision 2026-12-14, `00-program/bom/carvera-rev1.md` 6a: one
Carvera cannot carry the M1 batch; this part alone was 21 h of Carvera time). The build-stage BOM change is
`bom-changes.csv` (it replaces the `02-design/bom.csv` line; the PGM-BOM scripts read it). Order package:
`jlcpcb/` (README there). Order draft: `00-program/bom/orders/ORD-018-jlcpcb-cnc-large-aluminium.md`. Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM).
