# ELC-PWR · Power and safety chain — Requirements

Plane: [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/) (ELC-PWR). Gate M3. plan.md 7.2.1 (v1.2).
This file is the controlled copy for this unit. R01–R07 are plan.md v1.2 word for word (the scaffold copy predated
v1.1/v1.2: C20 inlet, 500 W heater rail, SF-13, Cat 1 arm output, guard locking, development mode, WET PERMIT, R06, R07).
R08–R22 are derived here from ICD-09 (draft), SAF-HAZ `02-design/interlocks.md` (SF-01…SF-14, IT-01…IT-14, ET-01…ET-03),
ADR-0019, ADR-0021, ADR-0022, DR-10 and SAF-HAZ-R04 (IEC/UL 61010-1). No plan.md target is weakened.

## Requirements

#### 7.2.1 ELC-PWR · Power and safety chain — MCORE-48 (plan.md v1.2)
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-PWR-R01 | Inlet | IEC C20 (16 A) inlet, fused, switched, EMI filter, PE bonded to frame and deck (1.5 kW at 100 VAC ≈ 15.8 A > C14's 10 A, calc D3) | I, T |
| ELC-PWR-R02 | Rails | 24 V / 600 W (motion, arm), 24 V / 500 W (heaters: CUR-HOT 250 W + 250 W reserve; one hotplate since ADR-0021), 12 V / 100 W (fans, valves), 5 V / 50 W (logic); sum 1250 W DC | T |
| ELC-PWR-R03 | Safety relay | dual-channel safety relay: e-stop (front) + door switches + heat/smoke detector (SAF-HAZ SF-13) → removes motor and heater power (STO-like), manual reset; arm power on a delayed (Cat 1) output after a controlled stop; front-door guard locking released only with the arm parked and its power off; development-mode key switch (ADR-0019) inhibits WET PERMIT; second WET PERMIT output: extraction airflow proven + e-stop/doors OK → enables the wet valve rail and closes the pressure-pot vent (normally-open vent) | T |
| ELC-PWR-R04 | Response | power removed ≤ 100 ms after door open or e-stop | T |
| ELC-PWR-R05 | Status | safety state readable by IOB and orchestrator | T |
| ELC-PWR-R06 | Power budget | documented peak AC input ≤ 1.5 kW (SYS-018) including AC loads (vacuum pump, FFU, fan, PC; no compressor on the cell, ADR-0017; calc D3: plausible peak 1156 W, margin 344 W); one hotplate since ADR-0021 (CUR-HOT ≤ 250 W; plausible peak 878 W, ADR-0021 H6); mean draw ≤ 1.44 kW (80 % of a 15 A / 120 V branch) | A, T |
| ELC-PWR-R07 | Development-mode hardware | key switch (2-channel, key removable only in AUTO) and 3-position 2-channel enabling device are ELC-PWR hardware and in its BOM, wired per ICD-09 §9.8 (ARM-INT keeps the specification); arm branch on a delayed (≤ 0.5 s) output with its own fuse (ICD-09 §9.5) | I, T |

#### Derived requirements (this unit)
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-PWR-R08 | Performance level (parent R03, SAF-HAZ SF table, ISO 13849-1) | every safety function implemented by ELC-PWR reaches its SAF-HAZ PLr: SF-01, SF-02, SF-03, SF-13 and the SF-14 WET PERMIT inhibit **PL d**; SF-05, SF-06, SF-11, SF-14 hold-to-run **PL c**; architecture, MTTFd, DC and CCF stated per function with a PFHd calc | A |
| ELC-PWR-R09 | SAFETY-OK source (ICD-09 §9.3, open item 09-6) | 24 V high = run; switched with MAIN; fed from an unswitched 24 V; sources **≥ 32 mA** (4 consumers × 8 mA) at 20–28 V with short-circuit protection that does not drop the other consumers; off ≤ the R04 budget | T |
| ELC-PWR-R10 | FAULT and status inputs (ICD-09 §9.4, §9.6) | all ICD-09 §9.6 status contacts provided potential-free or as 24 V signals, each ≤ 10 mA, readable by ELC-IOB 24 V isolated inputs; FAULT returns of MCB-A, MCB-B and the arm driver terminated on the ELC-PWR terminal strip toward the IOB; connector pin-outs defined (ICD-09 open item 09-1) | I, T |
| ELC-PWR-R11 | Arm Cat 1 output (ICD-09 §9.5, ADR-0019) | on any MAIN trip: ARM STOP asserted ≤ 20 ms; K5 opens **≥ the arm's worst controlled-stop time + 100 ms** and **≤ 0.5 s** after the trigger, independently of software; arm branch fuse rated for the arm's 240 W peak (10 A) and coordinated with the 24 V PSU; K5 auxiliary contact = `arm_power` | T, A |
| ELC-PWR-R12 | Guard locking (SF-11, FRM-ENC-R02) | front-door lock solenoids powered only when K5 is open (power-to-unlock) **and** the IOB requests unlock; lock-monitoring contacts in MAIN; locks stay locked through a loss of ELC-PWR control power | T |
| ELC-PWR-R13 | Development mode (SF-14, ADR-0019, decision 36) | key in DEV and enabling device in position 2 (both channels) are both needed to keep K5 closed with a front door open; stages, spin and heaters stay off with a door open in either mode; key NC contact in series with the WET PERMIT chain; enabling release or panic position stops the arm ≤ 100 ms (stop command) and removes arm power ≤ 0.5 s; mode entry needs the key; `key_dev_mode` and `enable_device` reported for the SW-ORC log | T |
| ELC-PWR-R14 | WET PERMIT (SF-03, SF-05, SF-06, ADR-0022, WET-EXH-R08/R09) | WET PERMIT = MAIN ok AND airflow switch made (WET-EXH Ø80 orifice + Dwyer 1910-00 class, NO contact closes on flow) AND leak 1, leak 2 dry AND WET lid closed AND wet-side door closed AND key not in DEV; **30 s on-delay** (purge) before it closes; opens ≤ 1 s after airflow or leak loss; its loss de-energises the wet valve rail (pot vent normally-open → vents) and opens the heater rail; separate manual reset | T |
| ELC-PWR-R15 | Heater power (DR-10, SF-08, CUR-HOT-R01/R06) | heater rail through a DC SSR per channel driven by the IOB; an **independent hardware over-temperature cutoff at 215 °C** per heater channel (sensor separate from the control PT100) that opens a contactor in the heater rail and latches until a manual reset; heater rail off on MAIN or WET PERMIT loss | T |
| ELC-PWR-R16 | E-stops (SF-01, IEC 60204-1 10.7, ISO 13850) | front e-stop on the ELC-PWR operator panel and a wet-side e-stop, each 2-channel NC with positive opening, red on yellow; within the 850 × 1000 cell footprint except the actuator head; manual reset separate from the e-stop | I, T |
| ELC-PWR-R17 | Mains safety (SAF-HAZ-R04, IEC/UL 61010-1) | every mains part in one earthed metal power enclosure; clearance and creepage for basic and reinforced insulation at 300 V working, overvoltage category II, pollution degree 2 met with margin (61010-1 Tables K.2/K.3 values, quoted in the calc); PE continuity ≤ 0.1 Ω inlet → any accessible conductive part (61010-1 6.5.2, ET-01); protective conductor current ≤ 3.5 mA (cord-connected equipment, 61010-1 6.3); insulation ≥ 1 MΩ at 500 V DC (ET-02); only ≤ 24 V outside the enclosure (DR-10, ET-03) | T, A |
| ELC-PWR-R18 | Overcurrent protection | every conductor protected by a fuse or breaker rated ≤ its ampacity; branch fuses selective against the inlet breaker; each PSU output branch fused so a short on one load leaves the safety controller and the other rails up | A, T |
| ELC-PWR-R19 | Thermal | inside the power enclosure ≤ 50 °C at 30 °C room with every PSU at its plausible-peak load, so every PSU, contactor and the safety controller runs inside its rated ambient without derating below its load; enclosure outer surface ≤ 45 °C where touchable (61010-1 10.1); PSU heat kept out of the PRS zone (FRM-ENC-R08) | A, T |
| ELC-PWR-R20 | Space, mass, cost (FRM-BAS-R05/R16, SYS-024, SYS-022) | power enclosure stands on the bench under the deck, ≤ 120 mm high (clear 129.8 mm with feet down), outside the R16 reserved zones and the leg brackets, x < 500 (thermal partition side); unit mass ≤ 10 kg (ADR-0017 design-to-mass cap ELC-1 as amended by owner decision Q1, 2026-12-14; was 5 kg; PGM-REQ `mass_rollup.py`); unit cost ≤ the owner-accepted prototype cost (Q1: ≈ $2,705 + the PM Q3 SF-13 additions), ELC-PWR first in the MV cost-down study (was ≤ $800) | I, A |
| ELC-PWR-R21 | Arm interface clearance (ARM-INT-R02, study rule) | every ELC-PWR body inside the cell (SF-13 detector, cable entries) ≥ 20 mm from the arm links on every ARM-INT hand-off, approach and retreat path, and outside the park pose by ≥ 79 mm; any body inside the arm's free-jog reach gets a driver keep-out box | A |
| ELC-PWR-R22 | Restart and reset (IEC 60204-1 9.2.5.4, ISO 13849-1 5.2.2) | no automatic restart after any trip: MAIN and WET PERMIT each need a manual reset (falling edge, monitored), outside the hazard zone with a view of it; power return after a mains dropout leaves MAIN open | T |

## Dependencies and interfaces
| Unit / ICD | What ELC-PWR needs or gives | Where |
|---|---|---|
| ICD-09 (PGM-REQ, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | all power and safety signals; TBD-ELC-PWR items are set by this design and returned in a PGM-REQ intake | `00-program/interfaces/ICD-09-power-safety-signals.md` |
| ELC-MCB ([MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)) | motion rail 20–28 V, MCB-B ≤ 0.66 A, MCB-A ≤ 0.27 A; SAFETY-OK ≤ 8 mA per board; FAULT open collector | ICD-09 §9.2–9.4 |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | reads §9.6 status (≥ 19 inputs, open item 09-3); drives the heater SSRs; requests guard unlock; ARM STOP to the driver | ICD-09 §9.5, §9.6, ELC-IOB-R02, R05 |
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | arm 24 V branch (240 W peak, 150 W moving, 60 W holding); controlled stop ≤ 175 ms at 250 mm/s (2 m/s²), ≤ 300 ms with a wafer (1 m/s²); park; ARM STOP; key/enabling specification | ARM-INT design §6, ICD-09 §9.5, §9.8 |
| FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) | 3 coded door switches (PL d), 2 front guard locks (power-to-unlock), SF-13 detector mounting, e-stop mounting on the wet side | FRM-ENC-R02, ICD-09 §9.7 |
| WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)) | `airflow` NO contact (Dwyer 1910-00), 2 leak channels, 30 s purge | WET-EXH-R08, R09, ADR-0022 |
| WET-BNC ([MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)), CTS-SPN ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) | wet valve rail (V9/V10, wet valves, pot vent), lid-closed contact; spin ESCs on the motion rail | CTS-SPN-R15, ICD-07 §7.5 |
| CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)) | 2 × 24 V cartridge heaters ≤ 250 W; mounting pocket for the 215 °C cutoff sensor | CUR-HOT-R01, R06 |
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | under-deck space 129.8 mm min, R16 zones, PE bond points on the frame and deck | FRM-BAS-R05, R16 |
| SAF-HAZ ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) | PLr per SF, IT-01…IT-14, ET-01…ET-03 | `interlocks.md` |

## Open questions
| # | Question | Resolution |
|---|---|---|
| RQ1 | The scaffold copy of R01–R05 predated plan v1.1/v1.2. | Replaced by plan v1.2 R01–R07 word for word. |
| RQ2 | ICD-09 §9.1 puts the WET valve rail on the 12 V PSU, but every wet/coat valve in the merged designs is 24 V (CTS-SPN bom V9/V10, ELC-IOB-R04). | Design: WET valve rail = 24 V from the control PSU through K3/K4; 12 V stays for fans. ICD-09 change in the PGM-REQ intake raised with the design PR. |
| RQ3 | ICD-09 §9.6 lists 16 status inputs; with 3 FAULT returns the IOB needs ≥ 19 (open item 09-3). | ELC-IOB's; this design reduces the count it needs (design.md §7) and keeps 09-3 open with ELC-IOB. |
| RQ4 | R20: the mass cap is ADR-0017's (ELC-1, 5 kg); the cost cap was this unit's own allocation ($800). | Owner decision Q1 (2026-12-14, design review PR #54): cap 10 kg (ADR-0017 amendment note), the design cost accepted for the prototype, cost-down at gate MV. Checked in 02-design calcs L, M. |
