# FRM-ENC · Enclosure, doors, interlocks, fan filter — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.1.2 FRM-ENC · Enclosure, doors, interlocks, fan filter — MCORE-47
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-ENC-R01 | Envelope | 2020/4040 cage to ≤ 1100 mm above bench; panels: 4 mm solid polycarbonate on the 2 front doors and the wet-side door window (SendCutSend), 6 mm two-wall polycarbonate on the other walls and the top, bought cut to size, flutes sealed (ADR-0017); amber-tinted film on viewing areas and on every panel that passes room light (DR-11) | I |
| FRM-ENC-R02 | Doors | 2 front doors + 1 wet-side chemical access door, coded non-contact safety switches (PL d class) | T |
| FRM-ENC-R03 | Air | top HEPA H13 fan filter unit (~300 × 300 mm), 0.1–0.3 m/s downflow, +2–5 Pa vs room | T |
| FRM-ENC-R04 | Environment | 3 temperature + 1 humidity sensors logged; alarm if precision zone > ±0.5 °C | T |
| FRM-ENC-R05 | Light | amber LED strip lighting, dimmable | I |
| FRM-ENC-R06 | Service | every station reachable with doors open; panels removable without tools in ≤ 2 min | D |

## Dependencies

## Open questions
1. **Mass (ADR-0017, 2026-12-14).** The cell roll-up books FRM-ENC at 23.8 kg high: panels 9.9 kg (hybrid R01,
   `00-program/requirements/calcs/mass_rollup.md` A-3), cage 8.4 kg, FFU ≤ 3.5 kg (design-to-mass cap, R03 still met
   by test), hardware 2.0 kg. Two-wall sheet mass (1.3 kg/m²) and the wet-door window area (0.3 m²) are UNVERIFIED
   assumptions to confirm in 02-design.
