# ADR-0017 · Cell mass cap 170 kg with hybrid enclosure panels and the compressor off the cell

* Status: accepted (owner decision 34, 2026-12-14: scenario (c) of the mass-reduction study). Recorded by agent:claude-pgm-req; the owner's merge of this PR confirms the record.
* Date: 2026-12-14
* Plane: MCORE-61 (PGM-REQ), MCORE-63 (PGM-RSK), MCORE-46 (FRM-BAS), MCORE-47 (FRM-ENC)
* Related: SYS-024, SYS-014, SYS-022; FRM-BAS-R04, R05, R10; FRM-ENC-R01, R03; ICD-01 §1.3; ICD-07 §7.1, §7.5; ELC-PWR-R06; gap G-19
* Numbers: `00-program/requirements/calcs/mass_reduction_study.md` (the study, against the v1.1 baseline) and `00-program/requirements/calcs/mass_rollup.md` (the roll-up with this decision applied); FRM-BAS `02-design/calcs/results.md` C4b, C9

## Context
SYS-024 capped the complete cell (enclosure and empty bottles included) at 130 kg (owner decision 12, plan.md v1.1).
The PGM-REQ roll-up (gap G-19) gave **160.6–199.8 kg**, over the cap even at the low end. The mass-reduction study
priced every lever line by line and summed three scenarios (high column, which the verdicts use):

| Scenario | What it does | Low (kg) | High (kg) | Cap it needs (high + 5 %, kg) | Feet needed, R04 worst foot × 2 (kg) |
|---|---|---|---|---|---|
| (a) Meet 130 kg | every option: hybrid panels, enclosure 150 mm lower, thinner deck plates (reopens FRM-BAS), ~30 % tighter station allocations for six undesigned stations, whole utility pack off the cell | 124.5 | 137.0 | 145 | 91 |
| (b) Keep every requirement | design-to-mass caps and part selection only, 4 mm solid PC panels | 155.9 | 175.0 | 185 | 116 |
| (c) (b) + panels + compressor off the cell | (b), with hybrid panels (FRM-ENC-R01) instead of 4 mm solid, and the compressor moved off the cell (ICD-07) | 143.0 | 158.1 | 170 | 106 |

(a) still misses 130 kg by 7.0 kg on the high column even with every option, and it cuts allocations for stations
that have no design, reopens a passed FRM-BAS design and depends on an arm envelope nobody has sized. Holding 130 kg
would be a standing failure rather than a target. (b) keeps every requirement but needs 185 kg.

## Decision
Scenario **(c)**:
1. **SYS-024 ≤ 170 kg** (was 130 kg): 158.1 kg high + 5 % growth margin, rounded up to 5 kg.
2. **FRM-ENC-R01 panels:** 4 mm solid polycarbonate on the two front doors and the wet-side door window (viewing
   areas, SendCutSend); 6 mm two-wall polycarbonate on the other walls and the top, bought cut to size (COTS), flutes
   sealed; amber film (DR-11) on every panel that passes room light. 9.9 kg against 19.9–29.8 kg for 4–6 mm solid.
3. **Compressor off the cell** (ICD-07): compressed air comes from outside the cell (shop air, or the customer's
   compressor on the floor) at **5.0 bar(g)** at the cell inlet, the pressure already set by owner decision 15. On
   board stay the inlet shut-off, the 5 µm point-of-use filter, the supply sensor S2, the header and valves, and the
   PRS dispense precision regulator. A clean, dry, oil-free 5 bar(g) air supply becomes a site requirement of the kit.
4. **Design-to-mass caps** from the study become the allocations of the owning units (each confirms in its 02-design):
   FFU ≤ 3.5 kg (FRM-ENC, ENC-5), arm riser ≤ 0.8 kg (ARM-INT, ARM-1), WET-EXH ≤ 7 kg (WEX-1), ELC-PWR PSU line
   ≤ 5 kg (ELC-1), orchestrator PC ≤ 1 kg (ELC-2), FRM-BAS corner brackets ≤ 25 g each (BAS-2), PRS-MFR books the ICD-08
   stack without the stage base plate (MFR-1).
5. **FRM-BAS-R04 feet:** rated for 170 kg with factor ≥ 2. FRM-BAS C9 gives 53.1 kg on the worst foot at 170 kg, so
   ≥ 106.2 kg per foot; the feet are uprated from ≥ 100 kg to **≥ 150 kg** static each (factor 2.83; factor 2 holds up
   to a 240 kg cell).

Alternatives rejected: (a) and (b) above; keeping 130 kg with no change (a standing failure).

## Consequences
* The roll-up with this decision applied is **144.9–161.7 kg vs 170 kg: PASS** (margin 8.3 kg on the high column).
  It equals scenario (c) except MFR-1 and BAS-2 (−1.7 and −1.9 kg), which appear when PRS-MFR and FRM-BAS change their
  design files. 40 kg of the total are ICD-01 budgets of stations with no design yet, so the margin depends on them.
* FRM-BAS C4b re-run at 170 kg: stations stay at their allocations and the extra 49.2 kg is non-station mass; worst
  static deflection 0.645 mm (≤ 1.0), worst station-removal change 0.256 mm (≤ 0.30, unchanged: in the linear model it
  depends only on the removed station's mass). R10 still passes; the PRS mass limit stays 35.1 kg.
* No compressor under the granite: the largest under-deck vibration source for SYS-014 and a noise source leave the
  cell, and ELC-PWR-R06 (1.5 kW) gains margin. Kit customers without house air buy a small compressor that sits off
  the bench; the kit documentation states the air supply (SAF-HAZ, GTM).
* Two-wall sheet is translucent, not clear: the precision zone is watched through the doors only.
* Cost: the study estimates −$60 to −$190 for the panels and −$150 to −$300 for the compressor (planning
  assumptions, UNVERIFIED). plan.md section 9 keeps its utilities line at $300–600 until PGM-BOM re-prices it.
* The study is kept unchanged as the record of this decision (130 kg cap, v1.1 baseline, ≥ 100 kg feet of the time).

## Amendment note 1 · ELC-PWR cap 5 → 10 kg (owner decision, 2026-12-14)
* Plane: [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/) (ELC-PWR), design review PR #54, question Q1; owner action [MCORE-167](https://plane.raybello.com/voltpak/browse/MCORE-167/).
* The study ELC-1 cap (5 kg) covered PSUs, inlet/filter, the safety relay, the e-stop, DIN rail and terminals. It did
  not count a mains enclosure, the six safety contactors or the operator devices. The ELC-PWR design comes to 9.48 kg
  at review, and 9.50 kg after the Project Manager's Q3 decision (second SF-13 detector + input expansion, +0.37 kg) and
  the move of the heater SSR and bimetal to CUR-HOT (−0.35 kg); the PSUs
  alone are 3.3 kg.
* **Decision (owner):** accept the ELC-PWR design for the prototype. The ELC-PWR design-to-mass cap becomes **10 kg**.
  ELC-PWR is the first item of the gate MV cost-down study (00-program/gates/MV.md).
* Effect on SYS-024: the cell roll-up (`00-program/requirements/calcs/mass_rollup.py`) now reads the ELC-PWR design
  mass; see `mass_rollup.md` for the new total against 170 kg. SYS-024 itself is unchanged.
