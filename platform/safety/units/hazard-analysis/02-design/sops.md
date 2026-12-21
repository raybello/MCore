# SOPs, draft 1 (SAF-HAZ-R02)

Drafts for review at 03-review. They are written for the operator of a built cell; GTM-DOC copies them
into the manual at M5. Quantities and bottle sizes are from `calcs/safety_calcs.py`; PPE from `ppe.md`;
SDS links from `sds-library.md`.

**Site prerequisites (the customer must have these before the first chemical is loaded):**
* An eyewash and drench facility within quick reach wherever corrosives are used (OSHA 29 CFR 1910.151(c));
  ANSI Z358.1 sets ~10 s travel and 15 min flushing (figures to be confirmed against the standard, UNVERIFIED).
  The squeeze-bottle eyewash in the cell kit only bridges the walk to it.
* An outdoor exhaust route for the Ø 100 mm duct (WET-EXH-R02), a flammable-liquids cabinet for stock
  bottles, and a hazardous-waste pick-up arrangement.
* A chemical hygiene plan if the site is a US workplace laboratory (OSHA 29 CFR 1910.1450); these SOPs feed it.

---

## S1 · Chemical loading (supply bottles)
Frequency: acetone every ~40 wafers, IPA every ~60 wafers (250 ml bottles, PRC-RCP recipe use), etchants per campaign
(calc 1).

0. **Solvent refill rule (SAF-HAZ-R05, PRC-RCP Q11, added 2026-12-21):** whenever you refill a solvent supply (acetone,
   IPA or EBR), first empty **both** solvent wastes with S2: the WET solvent waste jar (237 ml) and the CTS spin-off waste
   (60 ml). With everything full the cell holds 847 ml (≤ 1 L); the rule keeps it at ≤ 580 ml (calc 1).
1. On SW-UI select **Service → Chemical loading**. The orchestrator finishes or pauses the current step, stops
   wet spin, closes all dispense valves and **vents the pressure pot** (SF-12). Wait for "Pot vented, 0.0 bar".
2. Check the extraction indicator is green (SF-05). Do not continue if it is red.
3. Put on the PPE for the chemical (ppe.md): goggles + face shield + nitrile (etchants) or butyl (acetone).
4. Open the wet-side chemical door. The safety chain drops motion, heater and wet-valve power (SF-03); this is normal.
5. Read the label of the new bottle aloud against the line tag: product, stream colour, connector key.
   The connector only fits its own stream (C-11). **Never force a connector.**
6. Swap the bottle within the bottle's compartment. Keep the bottle upright inside the tray at all times.
   Recap the old bottle immediately.
7. Wipe drips with a dry wipe. Oxidiser (Cr etch) wipes: rinse in DI water before putting them in the solid-waste bin (F-05).
8. Close the door; press reset outside the cell; on SW-UI confirm "bottle changed" (records lot number for SYS-019).
9. Run **Prime line** for that line (dispenses into the bowl, drains to the right waste stream).

## S2 · Waste removal
Trigger: **the end of every 10-wafer run** (empty the WET solvent waste jar and the CTS waste: a run fills about
100 ml of the 237 ml jar and 25 ml of the 60 ml CTS bottle, calc 1), an SF-07 level alarm (the solvent jar float sits at
200 ml), SW-UI waste estimate ≥ 80 %, or a solvent refill (S1 step 0).

1. Steps 1–4 of S1.
2. Cap the full waste bottle **before** lifting it from its compartment. Fit an empty bottle of the same stream
   (same colour, same connector key). Never pour one waste stream into another (R08, C-03).
3. Carry the capped bottle in a secondary carrier to the site's waste store. Label: GHS label for the stream
   (sds-library.md) + date + "MCore cell #, waste".
4. Record the change on SW-UI. Waste goes to the site's hazardous-waste contractor; the iodide stream
   contains ≤ 30 mg Au per wafer (calc 6) and may be sent for recovery.

## S3 · Spill response
**Inside containment (leak sensor tripped, SF-06):** the cell has already stopped wet chemistry, vented the pot
and switched heaters off. Leave extraction running.
1. PPE per ppe.md "spill response". Identify the stream from the compartment colour.
2. Solvent: let extraction run ≥ 15 min first (a 250 ml acetone spill evaporates in ~26 min at the modelled
   rate, calc 3); then absorb the rest with solvent pads. Oxidiser: absorb with **inert** (non-combustible)
   absorbent or neutralising pads from the acid kit, never paper. Iodide: absorb with universal pads.
3. Bag absorbent per stream, label, treat as that stream's waste. Dry the sensor; reset is refused while wet.

**Outside containment or > 250 ml:**
1. Stop: press the e-stop. Warn people nearby. For solvent: remove ignition sources only if safe, do not
   switch room lights or equipment on/off near the vapour.
2. Leave the room if the spill is larger than you can absorb with the kit or you feel dizzy (H336). Call site emergency/EHS.
3. Small spills (≤ 250 ml): PPE, contain with spill-kit socks, absorb as above, ventilate.

**Broken wafer:** wait for 0 rpm (lid stays locked until then, SF-04). Lift fragments with tweezers into the sharps
box; rinse the bowl with the **Bowl rinse** program before reaching in.

## S4 · First aid (per the SDS section 4 of each chemical; read the SDS for the bottle you have)
| Exposure | Etchants (C1 iodide, C2 Cr/CAN + nitric) | Solvents (C3 acetone, C4 IPA, C5 resist) | Epoxy (C6 H20E) |
|---|---|---|---|
| Eyes | flush at the eyewash ≥ 15 min, holding lids open; get medical help (C2: risk of serious eye damage) | flush ≥ 15 min; medical help if irritation persists | flush ≥ 15 min; medical help |
| Skin | remove contaminated clothing, rinse ≥ 15 min; C2 burns → medical help | wash with soap and water | wash with soap and water; do not use solvents on skin; rash → medical help (sensitiser) |
| Inhaled | fresh air; medical help if breathing is difficult (iodine / NOx) | fresh air; rest; medical help if dizziness persists | — |
| Swallowed | rinse mouth, do not induce vomiting, medical help, take the SDS | rinse mouth, do not induce vomiting, medical help | medical help |

Fire: acetone/IPA → CO₂, dry chemical or alcohol-resistant foam (acetone SDS section 5). Ceric ammonium nitrate is an
oxidiser: one SDS advises water and **not** dry chemical or foam ([Spectrum SDS](https://www.spectrumchemical.com/MSDS/C1198_AGHS.pdf)).
A cell-side CO₂ extinguisher (bom.csv) covers electrical and solvent fires; leave an oxidiser fire to the fire service.

## S5 · Before the first run of a built or re-built cell (commissioning)
Run the full interlock test matrix (`interlocks.md` IT-01…IT-14, ET-01…ET-03) and record results; SW-ORC refuses
chemistry recipes until a passed commissioning record exists (FMEA U-02).

## S6 · Compressed air: connect, isolate, lockout/tagout (added at 03-review, 2026-12-14)
The cell has no compressor (ADR-0017): the site supplies clean, dry, oil-free **5.0 bar(g)** air at the inlet
(ICD-07 §7.1). The lockable inlet shut-off valve (ICD-07 §7.5, under the deck at the right rear, FRM-BAS-R16) is the
energy-isolation point; it vents the cell side when closed. Calc 7.

**Connect (commissioning or after a move)**
1. Cell mains off. Site line: regulator set to 5.0 bar(g), filter/dryer in place (site's equipment).
2. Close the cell inlet shut-off. Push the site hose fully into the inlet fitting; tug-test it.
3. Open the site valve, then the cell inlet shut-off slowly. Check S2 reads 5.0 ± 0.2 bar(g) on SW-UI and listen
   for leaks; soap-test any fitting you touched.
4. Power the cell; the pot stays vented until the WET PERMIT is green.

**Isolate for service (lockout/tagout: before opening any pneumatic line, the pressure pot, a chuck line or a valve)**
1. SW-UI **Service → Isolate air**: the orchestrator stops, vents the pot (SF-12) and closes the valves.
2. Press the e-stop. Close the cell inlet shut-off; fit **your own padlock and tag** (name, date, reason). Close the
   site valve too if the hose itself is serviced.
3. Verify zero energy: S2 reads 0.0 bar(g); pot gauge 0.0; open the PRS block bleed (or command V2 open in test mode)
   and hear nothing.
4. Wear goggles while opening lines (residual liquid in the wet lines: PPE per ppe.md for that stream).
5. Restore: only the person whose lock is on removes it; reverse the steps; run S1 step 9 (prime) for any wet line
   that was opened, and IT-12 if the pot or its relief was touched.

## S7 · Moving and lifting the cell or a station (added at 03-review, 2026-12-14)
Calc 8 (NIOSH load constant 23 kg per person).
1. **Never lift the complete cell** (up to 170 kg, SYS-024). Empty all bottles and waste first (S2), disconnect air
   (S6) and mains.
2. Remove the stations: the PRS station (30 kg unit, 34.74 kg loaded) is a **two-person lift** by the granite, never by
   the bridge or the microscope; other stations are one-person lifts (≤ 12 kg, ICD-01 §1.3).
3. Frame + enclosure (about 56 kg): **three people**, or a lift table / pallet jack under the frame rails; lift by the
   4040 rails, not by the panels or doors.
4. While stations are out, do not lean on or load the deck overhang outside the feet (250 mm each side in X): the
   empty cell tips at about 463 N (≈ 47 kg) on the edge (FRM-BAS C9).
5. Re-level on the feet after a move (FRM-BAS-R03) and run the commissioning check S5 before chemistry.
