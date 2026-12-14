# PRS-T1S · Stylus specification and RFQ text

Status: **RFQ draft, approved for sending** (owner design review 2026-12-14, Q1). The owner sends it (AGENTS.md 5: quote
requests are owner actions). It replaces ORD-010 / LL-11 (Gesswein CP2), which is **cancelled** in the master BOM and the
order file.

## Why the ORD-010 part does not fit
ORD-010 LL-11 is the Gesswein "Diamond Cone Points CP2 90°". Gesswein files the CP family under *dressers*, and the
family page gives the points as **2 in long × 3/8 in diameter**
([Gesswein diamond cone points](https://www.gesswein.com/products/diamond-cone-points)). The tip radius is not stated
(ORD-010 already flags this). A 9.5 mm shank cannot sit under the objective in the R04 envelope, blocks the view
(design calcs I: even a Ø1 mm shank hides the first 0.6–0.8 mm), and at ≈ 28 g of steel (Ø9.5 × 51 mm) it would sag the 105 N/m flexure by 2.6 mm, past
the 1.5 mm stop, with a ≈ 10 Hz mode (calcs B, C scaling). **Owner decision 2026-12-14: LL-11 is not bought.**

## Specification (what the cartridge is designed for)
| Item | Value | Source |
|---|---|---|
| Material | single-crystal natural or synthetic diamond, brazed or set in a steel shank | plan.md 6.1.7 |
| Geometry | cone 90° included ± 5°, spherical tip radius **2 µm (qty 2) and 5 µm (qty 2)** ± 1 µm | plan.md 6.1.7, R06 |
| Shank | **Ø0.5 mm preferred**, Ø1.0 mm acceptable, h7, cylindrical, 8–12 mm long; diamond-to-shank concentric ≤ 20 µm | R04 view (calcs I), cartridge bore |
| Mass | ≤ 0.3 g each | calcs C (moving mass budget) |
| Certificate | tip radius per piece (SEM or optical profile), cone angle | R06/R07 traceability |
| Quantity | 4 (2 × R 2 µm, 2 × R 5 µm) | R07 life: ≈ 24–63 TV-1 wafers per 3 styli (calcs J) |

Candidate suppliers (custom indenter/stylus makers, **not quoted, availability UNVERIFIED**): Micro Star Technologies
(US), Gilmore Diamond Tools (US), Synton-MDP (CH). Fallback: Zeiss 90°/5 µm diamond roughness stylus (ORD-010
alternative, $224 listing) mounted on an adapter cartridge; its arm geometry must be checked against R04 first.

## RFQ text (owner to send)
> Subject: RFQ — conical diamond styli, 90°, 2 µm and 5 µm tip radius, small cylindrical shank
>
> We need 4 conical diamond styli for force-controlled scribing of a 1.3 µm photoresist film on silicon wafers
> (loads 1–100 mN, sliding at 0.5–5 mm/s):
> * 2 pcs: 90° ± 5° included cone, 2 µm ± 1 µm tip radius
> * 2 pcs: 90° ± 5° included cone, 5 µm ± 1 µm tip radius
> * Shank: cylindrical Ø0.5 mm h7 (or Ø1.0 mm h7 if 0.5 mm is not possible), 8–12 mm long, diamond concentric
>   to the shank within 20 µm; mass ≤ 0.3 g each
> * Please include a tip-radius measurement (SEM image or profile) for each piece.
>
> Please quote unit price, lead time, and any minimum order, and say which shank diameters you can make.
