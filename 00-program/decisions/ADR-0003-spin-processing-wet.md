# ADR-0003 · Single-wafer spin processing instead of dip tanks

* Status: accepted (owner, 2026-12-14)
* Date: 2026-12-13 (revised 2026-12-13, MCORE-63 review)
* Plane: MCORE-63
* Related: WET-BNC-R01…R07, WET-EXH-R01…R04, SAF-HAZ-R05, DR-05; risks R13, R14, R25

## Context
Dip tanks for a 100 mm wafer need ~0.5–1 L per bath (four baths: Au etch, Cr etch, strip, rinse), an
arm or holder that enters the liquid and containment sized for litres (SYS-017 ≥ 110 %). Bath
chemistry also ages between runs. Industry single-wafer tools dispense a puddle and spin it off.

## Decision
Etch, rinse, strip and dry happen as puddle/spray on a spinning wafer in a chemical-resistant spin
processor (WET-BNC), reusing the spin-coater architecture (CTS-SPN) in DR-05 materials. Puddle volume
3–5 ml per step (WET-BNC-R02); a 4 ml puddle on a 100 mm wafer (78.5 cm²) is ~0.5 mm deep.

## Consequences
* Millilitres per wafer, fresh chemistry every wafer, arm stays dry, smaller containment.
* Needs chemical-resistant valves, a drain diverter per chemistry and segregated waste (WET-EXH-R04).
* **Solvent hazard moves into a small volume.** A 5 ml acetone puddle makes 1.65 L of vapour; in a
  closed 330 × 300 × 400–600 mm wet zone that is **2.8–4.2 % v/v, above the 2.5 % LEL** (calcs C10).
  With ≥ 120 m³/h extraction running it dilutes to 0.08 %. Therefore: solvent dispense is permitted
  only with airflow proven (WET-BNC-R07 already requires it), and the spin motor/ESC under the bowl
  must be outside the vapour space or sealed (SAF-HAZ-R05). Tracked as risk R13.
* The extraction flow (≥ 120 m³/h) exceeds the FFU supply (32–97 m³/h), which affects the whole-cell
  air balance (risk R14).
* Etch-end detection (WET-BNC-R05) relies on camera reflectance in a wet, spinning bowl; timed etch
  (±5 %) is the fallback.
