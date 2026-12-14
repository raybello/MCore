# ADR-0020 · Compliance path for v1.0 sales

* Status: proposed (filed by the Project Manager at the SAF-HAZ design review, 2026-12-14); the owner accepts it later
  ([MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/))
* Date: 2026-12-14
* Plane: [MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/) (SAF-HAZ), [MCORE-63](https://plane.raybello.com/voltpak/browse/MCORE-63/) (PGM-RSK), Intake [MCORE-73](https://plane.raybello.com/voltpak/browse/MCORE-73/)
* Related: SAF-HAZ-R04, R11; plan.md section 11 and owner decision 14 (US R&D kit to IEC/UL 61010-1, no chemicals
  shipped); `platform/safety/units/hazard-analysis/02-design/compliance-path.md` (analysis and sources)

## Context
MCore is machinery (arm, spin chucks, heaters, wet chemistry). "Research use only" has no legal meaning for
machinery; the EU research exclusion does not cover series products; Machinery Regulation (EU) 2023/1230 applies
from 2027-01-20, before launch. In the US, listing is an employer requirement (OSHA 1910.303), not a pre-market one.
The cell is a 100–240 VAC, ≤ 1.5 kW (SYS-018) mains device. See `compliance-path.md`.

## Decision
v1.0 is sold as a research and development kit in the US only, designed to IEC/UL 61010-1 + 61010-2-081 +
61010-2-010, built from listed sub-assemblies, shipped with risk assessment, SOPs and a mandatory commissioning
interlock test. No chemicals are shipped. EU sales wait for a CE technical file under 2023/1230 (target v1.1).
An NRTL-listed assembled cell is reconsidered 6 months after launch. The rating plate states 100–240 VAC,
50/60 Hz, ≤ 1.5 kW (SYS-018).

## Consequences
Lowest launch cost and schedule risk; some customers will need a site field evaluation; EU revenue deferred;
SW-ORC must enforce the commissioning record; GTM-DOC ships the safety documents in the kit; the arm stop,
guard-locking and development-mode design of ADR-0019 is part of the technical file.
