# Interlock architecture, safety-function list and test matrix (SAF-HAZ-R03, R07)

## 1. Architecture
Three independent layers. A hazard is controlled by the **hardware** layer; the firmware and software
layers prevent nuisance trips and give the operator messages, and never stand in for the hardware layer.

```
                               HARDWARE SAFETY CHAIN (ELC-PWR)  — dual channel, manual reset
 E-stop (front) ─┐
 E-stop (wet side, proposed)┤   ┌──────────────────────┐   K1/K2  ── motion rail 24 V/600 W  (MCB-A/B, spin ESCs) ── STO-like, Cat 0
                            │   │                      │   K5 (delayed) ── arm supply: Cat 1, off after park (ADR-0019)
 Guard locks, front doors (SF-11): released only when K5 is off (arm parked, unpowered)
 Development-mode key switch (SF-14) ──► opens the WET PERMIT chain; arm limited to 250 mm/s + hold-to-run enabling button
 Door L, Door R (coded, PL d)┼──►│ safety relay #1      ├──────────── heater rail 24 V/480 W  (CTS-HOT, CUR-HOT)
 Wet-side door (coded, PL d) ┤   │ "MAIN" (SF-01..03)   │
 Heat/smoke detector (SF-13) ┘   └──────────────────────┘
                                          │ AND
 Extraction airflow switch (SF-05) ┐  ┌───▼──────────────────┐ K3/K4 ── WET valve rail (4 dispense valves, pot supply valve)
 Leak sensor 1, 2 (SF-06)          ├─►│ safety relay #2      │          pot VENT valve normally-open → de-energised = vented
 WET lid closed (SF-04)            ┘  │ "WET PERMIT"         │ ── also opens the heater rail (ignition removal, SF-05/06)
                                      └──────────────────────┘
 Per heater: PT100 → MAX31865 → MCU (control)  +  independent comparator / thermal cutoff → SSR enable (SF-08, DR-10)
 Spin: vacuum switch in series with ESC enable (SF-09); lid lock solenoid released only at 0 rpm + power off (SF-04)
 Safety-relay status contacts → IOB inputs → orchestrator (ELC-PWR-R05, ICD-06 safety-state message)

                               FIRMWARE (FW-IO, FW-MOT)
 FW-IO watchdog: heater + valve outputs off if host silent > 2 s (SF-10) · refuses spin without vacuum (FW-IO-R03)
 FW-MOT: enable input → output stages off ≤ 1 ms (FW-MOT-R05)

                               SOFTWARE (SW-ORC)
 Each recipe step lists its interlock preconditions (SW-ORC-R03); waste-level inhibit (SF-07); alarms in SW-UI
```

Status (03-review, 2026-12-14): the **WET PERMIT** output is in ELC-PWR-R03 since plan v1.1 (change log row 12).
SF-13 (heat/smoke detector on MAIN), the Cat 1 arm output, the front-door guard-lock release and the
development-mode key switch are in ELC-PWR-R03 / FRM-ENC-R02 / SYS-016 since plan v1.2 rows 12 and 14
(owner decision 36, ADR-0019). No safety function below is "proposed" any more.

## 2. Safety functions
PLr from the ISO 13849-1 risk graph (S severity, F frequency/exposure, P possibility of avoidance):
S1F1P1 = a, S1F1P2 / S1F2P1 = b, S1F2P2 / S2F1P1 = c, S2F1P2 / S2F2P1 = d, S2F2P2 = e.

| SF | Trigger | Sensor | Logic | Action | Response | S F P → PLr | Owner unit | Source requirement |
|---|---|---|---|---|---|---|---|---|
| SF-01 | e-stop pressed | 2-channel e-stop (front; wet-side one proposed to FRM-ENC) | safety relay MAIN | motion + heater + wet rails off, Cat 0; arm Cat 1 (controlled stop, then K5 off, ADR-0019); manual reset | ≤ 100 ms | S2 F1 P2 → **d** | ELC-PWR | SYS-016, ELC-PWR-R03/R04 |
| SF-02 | front door L or R opened (only possible once SF-11 has unlocked it, or in development mode) | coded non-contact switch per door | safety relay MAIN | motion + heater rails off; WET PERMIT off; in development mode the arm stays on at ≤ 250 mm/s under hold-to-run (SF-14) | ≤ 100 ms | S2 F2 P1 → **d** | FRM-ENC, ELC-PWR | SYS-016, FRM-ENC-R02 |
| SF-03 | wet-side chemical door opened | coded non-contact switch | MAIN + WET PERMIT | as SF-02 + pressure pot vented | ≤ 100 ms | S2 F2 P1 → **d** | FRM-ENC, ELC-PWR | SYS-016, FRM-ENC-R02 |
| SF-04 | spin lid opened (CTS, WET) / opening requested | lid switch + lock solenoid, ESC tach | IOB hardware AND | lid stays locked until 0 rpm and spin power off; lid open → ESC disabled, dispense off | lock: always; ESC off ≤ 100 ms | S2 F1 P1 → **c** | CTS-SPN, WET-BNC | CTS-SPN-R03, WET-BNC-R07 |
| SF-05 | extraction airflow lost | airflow / differential-pressure switch in the duct | WET PERMIT | wet valves off, pot vented, heaters off, alarm | ≤ 1 s (switch time constant, UNVERIFIED) | S2 F1 P1 → **c** | WET-EXH, ELC-PWR | SYS-016, WET-EXH-R02, WET-BNC-R07 |
| SF-06 | liquid in containment | 2 leak sensors (solvent and oxidiser compartments at least) | WET PERMIT | as SF-05 | ≤ 1 s | S2 F1 P1 → **c** | WET-EXH, ELC-IOB | WET-EXH-R03, WET-BNC-R07 |
| SF-07 | waste bottle full | level sensor per bottle | IOB + SW-ORC | dispense on that stream inhibited; alarm | next step | S1 F1 P1 → **a** | WET-EXH, SW-ORC | WET-EXH-R04, WET-BNC-R07 |
| SF-08 | heater over-temperature | independent sensor + comparator, plus thermal cutoff device | hardware, per channel | that heater's SSR enable off, latched | ≤ 1 s | S2 F1 P1 → **c** | ELC-IOB, CTS-HOT, CUR-HOT | DR-10, ELC-IOB-R02, CTS-HOT-R03, CUR-HOT-R01 |
| SF-09 | chuck vacuum lost / absent | vacuum switch | hardware in ESC enable + FW-IO-R03 | no spin start; spinning → ESC disabled | ≤ 100 ms | S1 F2 P1 → **b** | CTS-SPN, WET-BNC, ELC-IOB | CTS-SPN-R02, FW-IO-R03 |
| SF-10 | host silent > 2 s | FW-IO watchdog | firmware | heater + valve outputs off | ≤ 2.1 s | S1 F1 P1 → **a** | FW-IO | FW-IO-R04 |
| SF-11 | open request on a front door while the arm is powered | guard-locking door switch + request button | IOB + SW-ORC + MAIN (lock released by K5 off) | arm parks (Cat 1), arm power off, then door unlocks | park ≤ 5 s (UNVERIFIED) | S1 F2 P2 → **c** | FRM-ENC, ARM-INT, ELC-PWR | SYS-016 v1.2, FRM-ENC-R02, ADR-0019; FMEA M-01, M-03 |
| SF-12 | pressure pot over-pressure | mechanical relief valve set ≤ 0.7 bar(g) (ICD-07 §7.5) + normally-open vent valve | mechanical / de-energise-to-vent | relieves to the wet bowl/exhaust | passive | S2 F1 P1 → **c** | WET-BNC | WET-BNC-R02 (≤ 0.5 bar), ICD-07 §7.5 |
| SF-13 | heat or smoke in cell | heat/smoke detector with relay output, an ELC-PWR safety input | safety relay MAIN | all rails off, alarm, notify | ≤ 100 ms after detector trip | S2 F1 P2 → **d** for the chain; detector itself is the weak link (UNVERIFIED rating) | ELC-PWR, FRM-ENC | ELC-PWR-R03 v1.2; FMEA F-02, U-01 |
| SF-14 | development mode (arm with a front door open) | hardware key switch (2-channel) + SW-UI selection + 3-position hold-to-run enabling button | MAIN + WET PERMIT + ARM-INT speed limit | WET PERMIT forced off; arm only while the enabling button is held, ≤ 250 mm/s; release or panic position = stop; every use logged | stop ≤ 100 ms on release | S2 F1 P1 → **c** (WET PERMIT inhibit **d**, same chain as SF-02) | ELC-PWR, ARM-INT, SW-UI | SYS-016 v1.2, ADR-0019; FMEA M-02, SW-04 |

All 14 functions are plan requirements since the SAF-HAZ 03-review (2026-12-14).

## 3. Interlock test matrix (run at M3 and M5; results → `05-verification/results/`)
Equipment: 2-channel oscilloscope (or logic analyser) with 24 V-safe probes, stopwatch, anemometer,
manometer, DI water in a squeeze bottle, a thermocouple reader, a multimeter, an insulation/PE tester.
Every test starts from "cell idle, all permits green" unless noted. Each test runs 3 times; all 3 must pass.

| Test | SF | Procedure | Pass criterion | M3 | M5 |
|---|---|---|---|---|---|
| IT-01 | SF-01 | Run arm + stages + coater spin at 1000 rpm + hotplate on. Probe e-stop contact (CH1) and motion rail (CH2). Press e-stop. | motion rail < 2.4 V within 100 ms of CH1 edge; heater rail off; no restart on releasing e-stop until reset | ✓ | ✓ |
| IT-02 | SF-02 | Same set-up; open door L, then repeat for door R. Try to defeat the switch with a plain magnet. | as IT-01; plain magnet does not make the coded switch | ✓ | ✓ |
| IT-03 | SF-03 | Pressure pot at 0.5 bar, wet spin at 500 rpm. Open the wet-side door. | rails off ≤ 100 ms; pot pressure < 0.05 bar within 5 s (manometer) | ✓ | ✓ |
| IT-04 | SF-04 | Spin coater at 3000 rpm; press lid-open request; try to lift the lid by hand. Repeat for the wet processor. | lid stays locked until tach reads 0 and spin power is off; lid open → ESC will not start | ✓ | ✓ |
| IT-05 | SF-05 | Dispense step armed; block the extraction duct inlet (or switch the fan off). | wet valves and heaters off, pot vented, alarm on UI within 1 s of the switch changing state; face velocity ≥ 0.4 m/s re-measured with the anemometer when restored | ✓ | ✓ |
| IT-06 | SF-06 | Wet a leak sensor with 5 ml DI water (each sensor in turn). | as IT-05; reset impossible while wet | ✓ | ✓ |
| IT-07 | SF-07 | Raise a waste-bottle level float by hand. | dispense on that stream refused with a message; other streams unaffected | ✓ | ✓ |
| IT-08 | SF-08 | Per heater: disconnect the control PT100 path (or force the set-point above the limit in a test build) and heat. | heater power off at the cutoff ± 5 °C (CTS 180 °C, CUR 215 °C proposed), latched; thermocouple log attached | ✓ | ✓ |
| IT-09 | SF-09 | No wafer on chuck (vacuum absent): command spin. Then with wafer at 1000 rpm, bleed the vacuum. | spin refused; spinning ESC disabled ≤ 100 ms after vacuum switch opens | ✓ | ✓ |
| IT-10 | SF-10 | Heater at set-point, valve open; kill the host USB link. | outputs off ≤ 2.1 s after the last host message | ✓ | ✓ |
| IT-11 | SF-11 | Arm moving; press door-open request; pull door. Then press the e-stop with the arm extended. | door locked until arm parked and arm power off; unlock time logged; on e-stop the arm parks before K5 drops (Cat 1) | ✓ | ✓ |
| IT-12 | SF-12 | Pot isolated from valves; raise supply regulator until the relief lifts. | relief lifts at ≤ 0.7 bar; power-off → pot vented | ✓ | ✓ |
| IT-13 | SF-13 | Detector test button (or heat gun on the heat detector per its manual). | chain trips, all rails off | ✓ | ✓ |
| IT-14 | SF-14 | Without the key: select development mode on SW-UI. With the key: open a door, jog the arm with the enabling button held, release it, press it through to panic; measure TCP speed; try a dispense and a pot-pressurise step. | software alone cannot enter the mode; arm moves only while the button is held, ≤ 250 mm/s (camera or encoder log); stops ≤ 100 ms on release/panic; WET PERMIT stays off (no dispense, pot vented); the session is in the log | ✓ | ✓ |
| ET-01 | mains | PE continuity from inlet PE pin to deck, frame, every door panel hinge, each PSU chassis. | per IEC 60204-1 clause 18.2 (limit to confirm from the standard, UNVERIFIED) | ✓ | ✓ |
| ET-02 | mains | Insulation resistance, mains conductors to PE, 500 V DC. | ≥ 1 MΩ (IEC 60204-1 clause 18.3, UNVERIFIED until the standard is read) | ✓ | ✓ |
| ET-03 | DR-10 | Measure every voltage outside the power enclosure. | ≤ 24 V nominal | ✓ | ✓ |

Record per test: date, git SHA of firmware/software, tester, 3 readings, pass/fail, scope screenshots.
A failed test opens a Plane issue and blocks the gate (M3 or M5) until retested.
