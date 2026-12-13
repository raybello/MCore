# SAF-HAZ · Hazard analysis, SOPs, compliance — Design

SAF-HAZ is a documentation unit. Its "design" is the **safety design of the cell**: the hazard analysis, the
interlock architecture that other units build, the chemical containment and segregation rules, the SOPs and
PPE, and the compliance path. It makes no parts; `bom.csv` is the operator safety kit. `cad/` is empty by
design (see `cad/README.md`).

| File | Content | Requirements |
|---|---|---|
| `fmea.md` / `fmea.csv` (built by `calcs/fmea_build.py`) | 43-row cell FMEA | R01, R06 |
| `interlocks.md` | 3-layer architecture, 13 safety functions with PLr, test matrix IT-01…IT-13, ET-01…ET-03 | R03, R07 |
| `sds-library.md` | chemical register, SDS links, waste streams, labelling | R02, R08, R11 |
| `ppe.md` | PPE per task | R02 |
| `sops.md` | loading, waste, spill, first aid, commissioning | R02 |
| `compliance-path.md` | EU/US rules, kit vs finished machine, recommendation, draft ADR, labels | R04, R11 |
| `calcs/safety_calcs.py`, `calcs/README.md` | inventory, containment, vapour, ignition margin, timing, waste metal | R05, R07–R10 |
| `bom.csv` | operator safety kit (15 COTS lines) | R02 |

## Concept and alternatives considered
* **Risk method.** Chosen: IEC 60812-style FMEA with S/O/D and an explicit HIGH rule, because plan.md asks for an
  FMEA and the same table feeds the ISO 12100 risk assessment needed for a CE file. Rejected: a qualitative
  hazard list only (cannot show that each high risk is mitigated).
* **Where interlocks live.** Chosen: hardware safety relays own every hazard (two relays: MAIN and WET PERMIT),
  with firmware and software above them for messages and nuisance-trip avoidance. Rejected: software-only
  interlocks in SW-ORC (WET-BNC-R07 could be read that way): a software fault would then be able to dispense
  with the lid open or extraction off (FMEA SW-01).
* **Solvent fire.** Chosen: limit inventory (≤ 1 L incl. waste), dilute with extraction (≤ 25 % LEL), and keep
  ignition sources out of the wet zone. Rejected: ATEX-rated equipment in the wet zone (cost, not needed if the
  zone has no electrical ignition sources).
* **Compliance.** Chosen: US research-and-development kit first, designed to IEC/UL 61010 family; EU after a CE
  file. Rejected for v1.0: NRTL-listed finished machine (cost and lead time before M6), and EU sale on a
  "research use" claim (no legal basis for a series product).

## Chosen design
1. Two-relay safety chain (interlocks.md §1): MAIN (e-stops, 3 doors, heat/smoke) removes motion, heater and wet
   power; WET PERMIT (extraction airflow, leak sensors, wet lid) removes wet-valve power, vents the pressure pot
   (normally-open vent valve) and opens the heater rail.
2. Spin chucks: lid guard locking until 0 rpm, vacuum switch in the ESC enable.
3. Heaters: independent comparator + thermal cutoff per heater; cutoff ≥ 100 °C below the lowest auto-ignition
   temperature in the cell.
4. Chemistry: four segregated streams (iodide, oxidiser, solvent, aqueous) with separate drain outlets, keyed
   connectors, separate containment compartments each ≥ 110 % of its liquid.
5. Operation: commissioning interlock test before any chemistry; no unattended chemistry before M5 sign-off.

## Requirement compliance

### SAF-HAZ-R01 · Hazard analysis
`fmea.md`: 43 rows covering motion and pinch (M-01…M-08), heat (T-01…T-04), chemicals incl. iodide etch,
ceric ammonium nitrate, acetone, IPA, resist and epoxy (C-01…C-12), fire (F-01…F-05), electrical (E-01…E-04),
pressure (P-01, P-02), sharps/handling (S-01…S-03), software and operation (SW-01…SW-03, U-01, U-02).
36 rows are HIGH before mitigation, **0 after**; every HIGH row's mitigation is a design measure (SF-xx, a design
rule, or a requirement on a hardware unit). The ratings depend on four *proposed* measures (SF-11, SF-13, Cat 1
arm stop, EC fan) being adopted by the owning units; `fmea.md` lists which rows go back to HIGH if they are not.

### SAF-HAZ-R02 · SDS & SOPs
* SDS library: `sds-library.md`, one row per plan.md chemical (KI/I₂ gold etch, ceric ammonium nitrate Cr etch,
  acetone, IPA, S1813-class resist, H20E epoxy) plus DI water and optional N₂, each with an SDS link.
* SOPs: `sops.md` S1 chemical loading, S2 waste, S3 spill, S4 first aid, S5 commissioning.
* PPE list: `ppe.md`; kit items in `bom.csv` SAF-01…SAF-14.

### SAF-HAZ-R03 · Interlock verification
`interlocks.md` §3: 13 interlock tests (one per safety function, IT-01…IT-13) and 3 electrical tests
(ET-01…ET-03) with procedure, pass criterion and M3/M5 columns. Each runs 3 times. Results go to
`05-verification/results/` at M3 and M5.

### SAF-HAZ-R04 · Compliance path
`compliance-path.md`: Machinery Regulation (EU) 2023/1230 applies from 2027-01-20, before launch; the EU research
exclusion does not cover a series product; US listing is the employer's duty under OSHA 1910.303(a). Options A
(research-use kit) and B (finished machine) compared; recommendation: US kit first to IEC/UL 61010-1 + -2-081 +
-2-010, no chemicals shipped, EU after a CE file. Draft ADR text included for PGM-RSK to file; labelling list in §4.

### SAF-HAZ-R05 · Solvent safety
* Quantity: acetone 250 ml + IPA 250 ml + EBR 50 ml (assumed acetone) + solvent waste 400 ml = **950 ml ≤ 1 L**
  including waste (calc 1). Per-wafer use 27 ml (assumed, PRC-RCP to confirm) → waste bottle lasts 14 wafers,
  enough for the 10-run SYS-012 campaign.
* No ignition sources in the wet sub-enclosure: heaters (CTS-HOT, CUR-HOT) sit outside it per the plan.md 3.1
  layout; inside it only intrinsically low-energy items are allowed (valve coils on the 12 V wet rail de-energised
  by WET PERMIT, leak and level sensors, the ESC/BLDC of WET-BNC). Open items: the WET-BNC spin motor and the
  extraction fan motor (open question 5) must be brushless and outside the vapour stream or sealed — requirement
  passed to WET-BNC/WET-EXH via Plane Intake.

### SAF-HAZ-R06 · Risk method
Scales and the HIGH rule (RPN ≥ 100, or S ≥ 9 with O ≥ 3) are in `fmea.md`; class is computed by
`calcs/fmea_build.py`, so a rating change cannot leave a stale class. Post-mitigation HIGH count is 0.

### SAF-HAZ-R07 · Safety-function specification
`interlocks.md` §2 lists SF-01…SF-13 with trigger, sensor, logic, action, response and PLr from the ISO 13849-1
risk graph (PLr d for e-stop and doors, matching FRM-ENC-R02). Response budget for SYS-016 functions
(calc 5): door switch 30 ms + safety relay 50 ms + driver enable 1 ms + rail drop-out 15 ms = **96 ms ≤ 100 ms**,
4 ms margin. The allocations become requirements on FRM-ENC (switch) and ELC-PWR (relay, rail); IT-01…IT-03
measure the real value.

### SAF-HAZ-R08 · Chemical segregation
`sds-library.md` waste-stream table and calc 2: four liquid streams, each with its own bottle, drain outlet and
containment compartment; keyed connectors so a line can only connect to its own stream. Compartment volumes ≥
110 % of the liquid in them: iodide ≥ 826 ml, oxidiser ≥ 826 ml, solvent ≥ 1045 ml, aqueous ≥ 2200 ml, resist ≥ 33 ml;
total ≥ 4928 ml (SYS-017). If all compartments share the 330 × 300 mm wet footprint, the walls must be ≥ 50 mm
high before subdivision (calc 2); WET-EXH owns the tray geometry.

### SAF-HAZ-R09 · Solvent vapour
Calc 3 (EPA RMP pool-evaporation model, spill spread over the whole 0.099 m² wet tray, 0.4 m/s air speed,
20 °C, perfect mixing into 120 m³/h): acetone **6.2 % LEL**, IPA 1.4 % LEL; at 3× the evaporation rate acetone is
18.6 % LEL — all ≤ 25 %. Without extraction a 250 ml acetone spill gives 82 L of vapour, 8.7 % vol if spread over
the whole cell (above the 2.5 % LEL), which is why extraction loss trips SF-05 and ignition sources are excluded (R05).
The EPA coefficient transcription is UNVERIFIED (see calc header).

### SAF-HAZ-R10 · Hot surfaces vs ignition
Calc 4: lowest auto-ignition temperature in the cell is PGMEA (S1813 solvent) at 315 °C (lowest published
value); acetone 465 °C, IPA 399 °C. CTS-HOT cutoff 180 °C → 135 °C margin, PASS. **CUR-HOT cutoff 220 °C → 95 °C
margin, FAIL**; SAF-HAZ allocates a **215 °C cutoff to CUR-HOT** (still 15 °C above its 200 °C rating) → 100 °C,
PASS. This needs a CUR-HOT-R01 change through PGM-REQ (listed in the PR as a proposed plan.md change).

### SAF-HAZ-R11 · Labelling
GHS labels for every supply and waste bottle (`sds-library.md`), ISO 7010 signs and the rating plate
(`compliance-path.md` §4), FCC Class A statement if that route is taken. Label stock in `bom.csv` SAF-11, SAF-12.

## Interfaces (ICD references)
* **ICD-01**: the WET station footprint (x 0–330, y 550–850) is the ignition-source-free zone; no heaters or
  electronics under or inside it (FMEA F-01, E-04).
* **ICD-06**: needs a safety-state message (which relay is open, which input tripped, reset state) and fault
  codes for SF-01…SF-13 (ELC-PWR-R05). Requested from PGM-REQ.
* **ICD-07**: exhaust Ø 100 mm with an airflow switch; pressure pot ≤ 0.5 bar with relief ≤ 0.7 bar (assumed
  value) and a normally-open vent; vacuum −70 kPa as the spin-permit signal. Requested from PGM-REQ.

## Fabrication routes and why (cheapest legal route per part)
All 15 BOM lines are `cots`: PPE, spill kit, extinguisher, labels and signs are commodity items, and no route in
`00-program/fab-routes.yaml` can make PPE or certified safety items. Prices are UNVERIFIED estimates (≈ $460 for
the kit) for PGM-BOM to replace with quotes. Safety hardware inside the cell (switches, relays, sensors) is on the
BOMs of FRM-ENC, ELC-PWR, ELC-IOB and WET-EXH, not here.

## Risks and open questions
* **Proposed changes to other units** (need the owner via PGM-REQ, MCORE-61): WET PERMIT relay and wet-valve rail
  (ELC-PWR-R03), heat/smoke detector SF-13, front-door guard locking SF-11, Cat 1 stop for the arm, CUR-HOT cutoff
  215 °C, EC extraction fan outside the airstream, EBR solvent identity, ICD-06/07 additions.
* **UNVERIFIED items:** B601-DM joint brakes; EPA evaporation coefficient; S1813 carrier solvent; response times of
  the not-yet-chosen switch and relay; ISO 7010 codes; IEC 60204-1 test limits (ET-01/ET-02); ANSI Z358.1 figures;
  BOM prices; Sigma SDS links (bot-blocked); GHS H-codes for the Transene TFA and H20E sheets; FCC Class A applicability;
  kit-form status under 2023/1230.
* **Owner decisions at 03-review:** accept the compliance recommendation (ADR), accept the residual risks listed in
  `fmea.md`, and decide whether MCore ships chemicals (recommendation: no).
