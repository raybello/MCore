# WET-EXH calculations

`exh_calcs.py` (Python 3 stdlib) reads `exh_params.py` and writes `exh_calcs_output.txt`
(`python3 exh_calcs.py > exh_calcs_output.txt`). `../cad/exh_cad.py` reads the same parameters.

| Calc | Content | Requirement | Result |
|---|---|---|---|
| A | geometry, volumes, bowl Ø allowed by the wall | R07 | wall x 285, roof 400: met; bowl ≤ Ø157 at (195, 690) |
| B1 | arm opening from the ARM-INT hand-off | R07, R16 | 150 × 100 mm, 22 mm clear each side (`../cad/handoff_clearance.txt`) |
| B2 | air network, 12 states (shutter, FFU, filter) | R01, R02, R05 | ≥ 145 m³/h; ≥ 12.7 Pa closed; ≥ 1.37 m/s open |
| C | duct velocity and loss budget, fan point | R02 | 148 m³/h at 146 Pa, 4.9 m/s |
| D | orifice + switch setpoint | R02, R08 | trip 100 m³/h = 31.7 Pa (Dwyer 1910-00 range) |
| E | vapour vs 25 % LEL | R06, R12 | 15.2 % operating, 22.4 % at trip (worst) |
| F | purge | R09 | ≥ 30 volume changes in 30 s |
| G | containment per compartment | R03, R11 | 846 / 846 / 1010 ml ≥ 110 %; aqueous stream: Q2 |
| I | strength (Roark 11.4, HDPE creep modulus), shutter force | R16, 61010-1 cl. 7 | ≥ 12× on stress; 16 N |
| J | mass in the cell | R15 | 6.13 kg ≤ 7 kg |
| N | site extraction interface (ADR-0022) | R02 | ≥ 148 m³/h at ≥ 95 Pa at the outlet flange; prototype Cloudline PRO S4 at 0.91 speed |
| M | arm clearance along the CTS-SPN hand-off path (`wet_arm_check.py` → `wet_arm_check_output.txt`) | R07 | wall 24.9 mm, mechanism 21.3 mm (≥ 20); before 7.5 mm |
| K | power, noise | R15 | no AC on the cell; ≤ 45 dBA allocation |
| L | ignition energy in the vapour spaces | R10 | 0.09 µJ vs 1.15 mJ MIE |

## Sources
* Prototype fan (ADR-0022): AC Infinity Cloudline PRO S4, 205 cfm, 223 Pa max static, IP44, EC, $89.99
  (https://acinfinity.com/hydroponics-growers/cloudline-pro-s4-quiet-inline-duct-fan-system-with-speed-controller-4-inch/);
  curve shape ASSUMED parabolic, fan laws for the speed setting. Reference (rejected on cost): Plastec 15 spec sheet https://cdn.shopify.com/s/files/1/0312/1912/2316/files/PLASTEC15-new-spec.pdf (P15SS4P033:
  310 cfm max, 0.63 in wg max, 1720 rpm, 17.69 lb); listing $1,499.00 at
  https://hvacdirect.com/plastec-15-series-forward-curve-blower-capacitor-run-5-9-333-hp-250-cfm-pla15ss4p.html (2026-12-14).
  The curve between the end points is ASSUMED parabolic (UNVERIFIED); sensitivity in B2.7.
* Airflow switch: Dwyer 1910 series, 1910-00 range 0.07–0.15 in wc, deadband ≈ 0.04 in wc (Grieve/Dwyer installation
  bulletin, UNVERIFIED for this model) https://www.dwyeromega.com/en-us/compact-low-differential-pressure-switch-0-07-20-inh2o-ul-ce-csa-fm/Series-1900/p/1910-0
* Orifice relation and pressure-loss approximation: ISO 5167-2. Duct fittings: ASHRAE Fundamentals, typical loss
  coefficients. Friction: Swamee–Jain explicit form of Colebrook.
* Evaporation: EPA RMP Offsite Consequence Analysis Guidance (EPA 550-B-99-009) pool model, as SAF-HAZ calc 3, × 3.
  Acetone and IPA properties: NIOSH Pocket Guide (npgd0004, npgd0359). Acetone MIE 1.15 mJ: NFPA 77 Annex table
  (UNVERIFIED edition).
* Plate formulas: Roark's Formulas for Stress and Strain, table 11.4 case 1a (simply supported, uniform load).
  HDPE: yield ≈ 23 MPa, long-term creep modulus ≈ 800 MPa (Matweb HDPE sheet, generic).
* Hand pinch limit: ISO/TS 15066 Annex A, hand/finger quasi-static 140 N.

## Limits of the models
* B2 treats the FFU as a fixed flow and the cell leakage as one orifice anchored at +3.5 Pa (FRM-ENC-R03 mid-range).
  FRM-ENC's leakage budget (ICD-10 10-1) replaces it; the 12 states bracket it.
* E uses perfect mixing; near a pool the concentration exceeds the LEL whatever the flow is. That is why R10 keeps
  every ignition source out of the vapour spaces and WET PERMIT, not dilution, is the protection.
