# SAF-HAZ · Hazard analysis, SOPs, compliance — Design

SAF-HAZ is a documentation unit. Its "design" is the **safety design of the cell**: the hazard analysis, the
interlock architecture that other units build, the chemical containment and segregation rules, the SOPs and
PPE, and the compliance path. It makes no parts; `bom.csv` is the operator safety kit. `cad/` is empty by
design (see `cad/README.md`).

| File | Content | Requirements |
|---|---|---|
| `fmea.md` / `fmea.csv` (built by `calcs/fmea_build.py`) | 49-row cell FMEA | R01, R06 |
| `interlocks.md` | 3-layer architecture, 14 safety functions with PLr, test matrix IT-01…IT-14, ET-01…ET-03 | R03, R07 |
| `sds-library.md` | chemical register, SDS links, waste streams, labelling | R02, R08, R11 |
| `ppe.md` | PPE per task | R02 |
| `sops.md` | loading, waste, spill, first aid, commissioning, air connect/isolate (lockout/tagout), moving and lifting | R02 |
| `compliance-path.md` | EU/US rules, kit vs finished machine, recommendation, labels; filed as ADR-0020 (proposed) | R04, R11 |
| `calcs/safety_calcs.py`, `calcs/README.md` | inventory, containment, vapour, ignition margin, timing, waste metal, stored pressure, lifting | R05, R07–R10 |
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

**03-review (2026-12-14, [MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)):** owner decisions 36
(arm Cat 1 stop, guard locking, key-switched development mode: ADR-0019, SYS-016) and 37 (M4 with an operator present;
no unattended chemistry before M5) and the Project Manager's decisions (SF-13 on ELC-PWR, EBR PGMEA-based, CUR-HOT
215 °C, pot relief ≤ 0.7 bar, compliance ADR-0020 filed) are applied; every safety function is now a plan requirement.
New rows for the 170 kg cell (S-04, S-05), the off-cell compressor and stored pressure (P-01, P-03; SOP S6), the PC
panels (M-06, F-03), the chuck vent behaviour of decision 31 (M-09, M-10) and development mode (SW-04, SF-14, IT-14).
Decisions in `03-review/review.md`.

## Chosen design
1. Two-relay safety chain (interlocks.md §1): MAIN (e-stops, 3 doors, heat/smoke) removes motion, heater and wet
   power (arm Cat 1 via a delayed output, ADR-0019); WET PERMIT (extraction airflow, leak sensors, wet lid) removes wet-valve power, vents the pressure pot
   (normally-open vent valve) and opens the heater rail.
2. Spin chucks: lid guard locking until 0 rpm, vacuum switch in the ESC enable.
3. Heaters: independent comparator + thermal cutoff per heater; cutoff ≥ 100 °C below the lowest auto-ignition
   temperature in the cell.
4. Chemistry: four segregated streams (iodide, oxidiser, solvent, aqueous) with separate drain outlets, keyed
   connectors, separate containment compartments each ≥ 110 % of its liquid.
5. Operation: commissioning interlock test before any chemistry; no unattended chemistry before M5 sign-off
   (M4 runs with an operator present, owner decision 37).
6. Arm: Cat 1 stop, front doors locked until the arm is parked (SF-11); development mode only with the hardware key
   switch, ≤ 250 mm/s, hold-to-run, logged, WET PERMIT off (SF-14). ADR-0019.

## Requirement compliance

### SAF-HAZ-R01 · Hazard analysis
`fmea.md`: 54 rows covering motion and pinch (M-01…M-12), heat (T-01…T-05), chemicals incl. iodide etch,
ceric ammonium nitrate, acetone, IPA, resist and epoxy (C-01…C-14), fire (F-01…F-05), electrical (E-01…E-04),
pressure (P-01…P-03), sharps/handling (S-01…S-05), software and operation (SW-01…SW-04, U-01, U-02).
43 rows are HIGH before mitigation, **0 after**; every HIGH row's mitigation is a design measure (SF-xx, a design
rule, or a requirement on a hardware unit). Rows M-11, M-12, T-05, C-13 and C-14 were added by the PGM-REQ catch-up of
2026-12-21 ([MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/),
[MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/),
[MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/) Q16, Isaac Sim P4 vacuum-loss data). Since the 03-review every one of those measures is a plan requirement
(SF-11 and the Cat 1 arm stop: SYS-016/ADR-0019; SF-13: ELC-PWR-R03; fan: WET-EXH-R02; 215 °C: CUR-HOT-R01);
`fmea.md` lists which rows return to HIGH if a unit does not build one.

### SAF-HAZ-R02 · SDS & SOPs
* SDS library: `sds-library.md`, one row per plan.md chemical (KI/I₂ gold etch, ceric ammonium nitrate Cr etch,
  acetone, IPA, S1813-class resist, H20E epoxy) plus DI water and optional N₂, each with an SDS link.
* SOPs: `sops.md` S1 chemical loading, S2 waste, S3 spill, S4 first aid, S5 commissioning, S6 compressed air
  connect/isolate with lockout/tagout (the compressor is off the cell, ADR-0017), S7 moving and lifting the cell.
* PPE list: `ppe.md`; kit items in `bom.csv` SAF-01…SAF-14.

### SAF-HAZ-R03 · Interlock verification
`interlocks.md` §3: 14 interlock tests (one per safety function, IT-01…IT-14) and 3 electrical tests
(ET-01…ET-03) with procedure, pass criterion and M3/M5 columns. Each runs 3 times. Results go to
`05-verification/results/` at M3 and M5.

### SAF-HAZ-R04 · Compliance path
`compliance-path.md`: Machinery Regulation (EU) 2023/1230 applies from 2027-01-20, before launch; the EU research
exclusion does not cover a series product; US listing is the employer's duty under OSHA 1910.303(a). Options A
(research-use kit) and B (finished machine) compared; recommendation: US kit first to IEC/UL 61010-1 + -2-081 +
-2-010, no chemicals shipped, EU after a CE file. Filed as ADR-0020 (proposed; the owner accepts it later,
[MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/)); rating plate ≤ 1.5 kW (SYS-018); labelling list in §4.

### SAF-HAZ-R05 · Solvent safety
* Quantity: acetone 250 ml + IPA 250 ml + EBR 50 ml (PGMEA-based, CTS-SPN-R04) + solvent waste jar 237 ml + CTS waste
  60 ml (EBR + resist spin-off, CTS-SPN-R12) = **847 ml ≤ 1 L with every bottle and both wastes full to the brim**, with
  no SOP rule needed (calc 1, 153 ml margin; 810 ml with the waste at its SF-07 float level of 200 ml). The solvent waste
  is a 237 ml HDPE jar (WET-EXH bom EXH-BOT-SW; owner decision 2026-12-21 on PR #114). A 10-wafer run puts 100 ml in it
  (PRC-RCP recipe: acetone 2 × 3 ml + IPA 4 ml per wafer) and 25 ml in the CTS waste; both are emptied at the end of
  every run (SOP S2). **Refill rule (SOP S1 step 0, PRC-RCP Q11, PGM-REQ catch-up 2026-12-21,
  [MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/)):** both solvent wastes are emptied at every solvent
  refill, so the waste only holds what was dispensed since and the cell never holds more than the supplies as loaded
  plus the 30 ml resist barrel: **580 ml** including waste (calc 1, 420 ml margin); it stays as a second line. The
  per-wafer use (WET 10 ml, CTS 2.5 ml) comes from the PRC-RCP recipe; the earlier 27 ml was an assumption.
* No ignition sources in the wet sub-enclosure: the heater (CUR-HOT, the one hotplate since ADR-0021) sits outside it per the plan.md 3.1
  layout; inside it only intrinsically low-energy items are allowed (valve coils on the 12 V wet rail de-energised
  by WET PERMIT, leak and level sensors, the ESC/BLDC of WET-BNC). The WET-BNC spin motor/ESC (WET-BNC-R08) and the
  extraction fan (WET-EXH-R02, brushless, motor outside the vapour stream) are plan requirements since v1.1.

### SAF-HAZ-R06 · Risk method
Scales and the HIGH rule (RPN ≥ 100, or S ≥ 9 with O ≥ 3) are in `fmea.md`; class is computed by
`calcs/fmea_build.py`, so a rating change cannot leave a stale class. Post-mitigation HIGH count is 0.

### SAF-HAZ-R07 · Safety-function specification
`interlocks.md` §2 lists SF-01…SF-14 with trigger, sensor, logic, action, response and PLr from the ISO 13849-1
risk graph (PLr d for e-stop and doors, matching FRM-ENC-R02). Response budget for SYS-016 functions
(calc 5): door switch 30 ms + safety relay 50 ms + driver enable 1 ms + rail drop-out 15 ms = **96 ms ≤ 100 ms**,
4 ms margin. The allocations become requirements on FRM-ENC (switch) and ELC-PWR (relay, rail); IT-01…IT-03
measure the real value.

### SAF-HAZ-R08 · Chemical segregation
`sds-library.md` waste-stream table and calc 2: four liquid streams, each with its own bottle, drain outlet and
containment compartment; keyed connectors so a line can only connect to its own stream. Compartment volumes ≥
110 % of the liquid in them: iodide ≥ 826 ml, oxidiser ≥ 826 ml, solvent ≥ 866 ml, aqueous ≥ 2200 ml, resist ≥ 33 ml,
CTS waste ≥ 66 ml (the CTS-SPN M11 PP cup holds 103 ml); total ≥ 4815 ml (SYS-017). If all compartments shared the
330 × 300 mm wet footprint, the walls would need ≥ 48.6 mm before subdivision (calc 2, conservative: the resist and
CTS-waste compartments sit on CTS-SPN); WET-EXH owns the tray geometry.

### SAF-HAZ-R09 · Solvent vapour
Calc 3 (EPA RMP pool-evaporation model, spill spread over the whole 0.099 m² wet tray, 0.4 m/s air speed,
20 °C, perfect mixing into 120 m³/h): acetone **6.2 % LEL**, IPA 1.4 % LEL; at 3× the evaporation rate acetone is
18.6 % LEL — all ≤ 25 %. Without extraction a 250 ml acetone spill gives 82 L of vapour, 8.7 % vol if spread over
the whole cell (above the 2.5 % LEL), which is why extraction loss trips SF-05 and ignition sources are excluded (R05).
The EPA coefficient transcription is UNVERIFIED (see calc header).

### SAF-HAZ-R10 · Hot surfaces vs ignition
Calc 4: lowest auto-ignition temperature in the cell is PGMEA (S1813 solvent) at 315 °C (lowest published
value; the PGMEA-based EBR solvent is the same compound); acetone 465 °C, IPA 399 °C. One hotplate since ADR-0021 (CTS-HOT and its 180 °C cutoff dropped). CUR-HOT cutoff **215 °C** (CUR-HOT-R01 v1.2, was 220 °C → 95 °C, FAIL) → 100 °C, **PASS**.

### SAF-HAZ-R11 · Labelling
GHS labels for every supply and waste bottle (`sds-library.md`), ISO 7010 signs and the rating plate
(`compliance-path.md` §4), FCC Class A statement if that route is taken. Label stock in `bom.csv` SAF-11, SAF-12.

## Interfaces (ICD references)
* **ICD-01**: the WET station footprint (x 0–330, y 550–850) is the ignition-source-free zone; no heaters or
  electronics under or inside it (FMEA F-01, E-04).
* **ICD-06**: needs a safety-state message (which relay is open, which input tripped, reset state) and fault
  codes for SF-01…SF-13 (ELC-PWR-R05). Requested from PGM-REQ.
* **ICD-07**: exhaust Ø 100 mm with an airflow switch; pressure pot ≤ 0.5 bar with relief ≤ 0.7 bar(g) and a
  normally-open vent (§7.5, 03-review); lockable inlet shut-off as the air isolation point (SOP S6); vacuum −70 kPa as
  the spin-permit signal; spin-chuck valves V8/V11 hold vacuum when de-energised (FMEA M-10; ICD-07 owner to record).

## Fabrication routes and why (cheapest legal route per part)
All 15 BOM lines are `cots`: PPE, spill kit, extinguisher, labels and signs are commodity items, and no route in
`00-program/fab-routes.yaml` can make PPE or certified safety items. Prices are UNVERIFIED estimates (≈ $460 for
the kit) for PGM-BOM to replace with quotes. Safety hardware inside the cell (switches, relays, sensors) is on the
BOMs of FRM-ENC, ELC-PWR, ELC-IOB and WET-EXH, not here.

## Risks and open questions
* **Decided at the 03-review (2026-12-14):** WET PERMIT, SF-13, SF-11 guard locking, the arm Cat 1 stop and
  development mode (SF-14), CUR-HOT 215 °C, EBR PGMEA-based, pot relief ≤ 0.7 bar, fan placement: all are plan
  requirements now (plan v1.1 row 12, v1.2 rows 12–16). Compliance ADR-0020 is proposed; the owner accepts it via
  [MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/).
* **Still open with other units:** ICD-06 safety-state message (PGM-REQ, ICD-09 draft [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/));
  V8/V11 hold-on-de-energise (CTS-SPN, WET-BNC); UL 94 rating of the two-wall PC at its wall thickness (FRM-ENC);
  relief-valve flow sizing (WET-BNC); wet-side e-stop (FRM-ENC).
* **UNVERIFIED items:** EPA evaporation coefficient; S1813 carrier solvent; response times of the not-yet-chosen
  switch and relay; Cat 1 park time (≤ 5 s allocated); ISO 7010 codes; IEC 60204-1 test limits (ET-01/ET-02);
  ANSI Z358.1 figures; BOM prices; Sigma SDS links (bot-blocked); GHS H-codes for the Transene TFA and H20E sheets;
  FCC Class A applicability; kit-form status under 2023/1230. The B601-DM brake question is settled: no brake in
  Seeed's or Damiao's documents (ADR-0019 sources).
