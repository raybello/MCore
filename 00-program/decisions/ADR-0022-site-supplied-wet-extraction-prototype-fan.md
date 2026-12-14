# ADR-0022 · Wet extraction is site-supplied to an MCore interface spec; low-cost prototype fan

* Status: accepted (owner decision 2026-12-14, WET-EXH design review Q3)
* Date: 2026-12-14
* Plane: [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) (WET-EXH), [MCORE-145](https://plane.raybello.com/voltpak/browse/MCORE-145/) (cancelled), PR [#50](https://github.com/raybello/MCore/pull/50)

## Context
plan.md WET-EXH-R02 asks for an "inline fan ≥ 120 m³/h, brushless with the motor outside the vapour stream, Ø 100 mm
duct to outdoors; airflow switch in the hardware safety chain (WET PERMIT)". The WET-EXH design needs 148 m³/h at
146 Pa (calc C). The only fan found that meets R02 as written is the Plastec P15SS4P033: a PP blower with its motor
outside the scroll, $1,499.

A search for a cheaper fan (PR #50 comment 7711119482) found nothing that meets all four of the owner's conditions for
a motor in the air stream: ≤ 25 % LEL at the fan, a sealed motor, chemically resistant wetted parts, and no static risk.
The radon fans (Fantech Rn2EC, RadonAway RP145) have polycarbonate housings. The Vents TT PRO EC has a PP housing but
is only IPX4, with no pressure data. The AC Infinity Cloudline PRO S4 is IP44, and its plastic is not stated.

Lab buyers usually have house exhaust or their own fume fan, and the fan sits at the building end of the duct, not in
the cell.

## Decision
1. **Product:** the buyer supplies the extraction fan or house exhaust system, and MCore specifies it.
   WET-EXH-R02 becomes a site interface requirement (ICD-07). The safety chain stays in the cell, unchanged: the
   airflow-switch orifice, WET PERMIT, the 30 s purge, the 100 m³/h trip, the ≤ 25 % LEL basis and the fail-safe
   switch. The site extraction must provide:
   * **≥ 148 m³/h with ≥ 95 Pa suction at the cell outlet flange** (Ø110 PP-HT, downstream of the airflow-switch orifice;
     91 Pa needed with an end-of-life filter, calc N), plus its own duct losses. The reference install (4 m DN100,
     3 elbows, terminal) totals 147 Pa at 148 m³/h.
   * A motor with no brushes or commutator (EC or induction), sealed to at least IP54, located at the discharge end.
     Any positive-pressure duct downstream of the fan must be sealed and run outdoors.
   * Wetted parts resistant to acetone, IPA, PGMEA and iodine/NOx traces (PP, PE, PVDF, PTFE, stainless steel or
     coated steel), with a chemical-resistance reference.
   * Metal duct parts and any metal fan housing bonded to protective earth; no ungrounded conductive parts in the
     air stream.
   * Worst-case vapour at the fan is ≤ 22.4 % LEL by design (calc E, at the trip flow), so the fan sees no flammable
     atmosphere in any modelled case.
2. **Prototype (owner-accepted risk):** an AC Infinity Cloudline PRO S4 ($89.99, EC motor in the air stream, IP44,
   205 cfm / 223 Pa) at the discharge end, set to about 0.91 speed for 148 m³/h (calc C). It is a program cost, not a
   product-cell cost. Mitigations:
   * (a) Identify the housing and impeller plastic on receipt (manufacturer data or moulding marks) and record it.
   * (b) Acetone coupon test of a housing sample, or an inspection after the first 50 solvent cycles.
   * (c) Quarterly inspection for crazing or softening; replace on any sign.
   * (d) The 22.4 % LEL worst case and the airflow-proven WET PERMIT stay unchanged.
   SAF-HAZ tracks (a)–(c) as follow-up items.
3. **Brushed (commutator) motors stay forbidden** in any extraction fan.

## Consequences
* plan.md WET-EXH-R02 is relaxed from "inline fan … motor outside the vapour stream" to a site interface with the
  conditions above (PGM-REQ updates plan.md and ICD-07; the install guide (GTM-DOC) carries the spec). This is a
  relaxation, recorded here per plan.md section 14.
* Product BOM: the fan leaves the cell cost (it was never in the master-BOM roll-up). The program buys one Cloudline
  PRO S4 for the prototype.
* Risk: a site fan that does not meet the interface shows up as a WET PERMIT that will not close. The airflow switch
  proves flow, whatever fan is used. Fan material compatibility is the buyer's responsibility, documented in the install
  guide and the SDS/SOP notes.
* Rejected: the Plastec P15SS4P033 ($1,499; meets R02 as written); the Fantech Rn2EC ($346; polycarbonate housing);
  a quote request for a PP EC fan (supplier contact, unknown price and delay).
