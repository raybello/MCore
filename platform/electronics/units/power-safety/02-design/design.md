# ELC-PWR · Power and safety chain — Design

Plane: [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/) (ELC-PWR). Gate M3. Requirements:
`../01-requirements/requirements.md` (R01–R07 plan.md v1.2, R08–R22 derived). Interface: ICD-09 (draft).
Calcs: `calcs/pwr_calcs_output.txt` (A–M), `calcs/pwr_arm_check_output.txt` (N). CAD: `cad/pwr_cad.py`
→ `cad/export/ELC-PWR.step` (+ `.glb`), report `cad/pwr_cad_output.txt`. Diagrams: `cad/diagrams.py` → `img/`.
Every number below is from those files; inputs and their sources are in `calcs/pwr_params.py`. "UNVERIFIED" marks a
value that waits for a datasheet or a measurement.

![enclosure](img/enclosure_open.png)
*Power enclosure (lid off) under the deck, x 40–495, y 215–545, 118 mm high, and the operator panel at the front-left.
Red/pink = mains compartment behind an earthed barrier; the rest is SELV.*

## 1. What this unit is, and the chosen concept

ELC-PWR takes mains in through one C20 inlet and makes five DC rails. It switches the hazardous ones through a
hardware safety chain, and it reports the chain's state to the IOB and the orchestrator. All of this is in one earthed
aluminium enclosure standing on the bench under the deck. The front-left operator panel carries the e-stop, the two
resets, the development-mode key and the enabling-device socket.

| Option for the safety logic | For | Against | Result |
|---|---|---|---|
| A. Discrete safety relays (PNOZ s4 ×2 MAIN/WET, s5 delayed for the arm, an enabling-device relay, timer for the 30 s purge) | each block is simple; no software | 4–5 relays at ~$300–450 each (Pilz e-shop/RS, search 2026-12-14); development-mode bypass and guard-lock logic need extra relays and cross-wiring; no diagnostics | rejected: same or higher cost, more wiring, harder to verify |
| **B. Configurable safety controller, Pilz PNOZmulti 2 m B0** (20 inputs + an 8-input expansion since PM Q3, 4 safety semiconductor outputs, PL e) driving contactor pairs with feedback | every function (MAIN, delayed ARM, WET PERMIT with 30 s on-delay, HEAT, key bypass, hold-to-run) is configuration; fewest relays; certified logic PFHd ~2.3e-9 (UNVERIFIED) | ~$760 (bundle EUR 712.19, Pilz e-shop); configurator file is a design artefact to keep under version control | **chosen** |
| C. Banner XS26-2E + XS2so + XS8si (Ethernet status) | Modbus status to the PC would cut IOB inputs | ~$2 000 at DigiKey (XS26-2E $1 256–1 307, each module $350–364, search 2026-12-14) | rejected: cost |

Contactors, not safety relays, switch the rails, because the loads are 8.6–10.4 A DC (calc A, B). Each safety output
drives two contactors in series with mirror-contact feedback (Cat 3). The arm is the exception that ADR-0019 makes: a
delayed output (Cat 1).

## 2. Architecture

![block diagram](img/block_diagram.png)

| Rail | Source | Switched by | Loads (plausible / worst W) | Fuses |
|---|---|---|---|---|
| Motion 24 V | PS1 Mean Well HRP-600-24 (648 W, PFC) | K1 + K2 (SO1, Cat 0) | MCB-A 6.4, MCB-B 15.8, CTS spin 60, WET spin 100 (allocation), tool port 24: 296 / 446 W incl. the arm | F11–F15 |
| Arm 24 V | PS1 (same bus, 4700 µF C1 ahead of K5) | K5A + K5B (SO2, Cat 1, 400 ms off-delay) | B601-DM 150 moving / 240 peak | F20 15 A |
| Heater 24 V | PS2 HRP-600-24 | K6 + K7 (SO4); the 2 bimetals and the DC SSR (IOB PWM) are on CUR-HOT (merged CUR-HOT design, PR #53) | CUR-HOT ≤ 250 W + 250 W reserve | F30, F31 15 A |
| WET valve 24 V | PS3 control | K3 + K4 force-guided (SO3 WET PERMIT) | wet valves, V9/V10, pot supply; pot vent normally open | F47 2 A |
| Control 24 V (unswitched) | PS3 HDR-150-24 | – | safety controller, coils, SAFETY-OK, sensors, door switches, guard locks, IOB, 24 V valves, PRS LED, fans: 84 / 93 W | F40–F46, F48 |
| 12 V | PS4 HDR-150-12 | – | cell PC 36 W (N100 mini PC on the rail instead of its brick), fans 20 W | F50, F51 |
| 5 V | PS5 MDR-60-5 | – | logic, USB hubs, 3 cameras: 30 / 40 W | F60 |
| AC outlets | inlet bus | – | vacuum pump 150 W (XS1) with its listed cord; XS2 spare (the FFU is 24 V DC, below) | F4, F5 |
| FFU 24 V (unswitched) | PS1, tap before K1/K2 (FRM-ENC design, PM decision Q11 on PR #56) | – | FRM-ENC FFU 2 × 120 mm fans: 14 W nominal, 56 W high with an end-of-life filter | F16 3 A |

The safety controller has its own PSU (PS3). A short or overload on the motion, arm or heater rail cannot drop it
(R18, calc B3). The WET valve rail is 24 V. ICD-09 §9.1 says 12 V, but every merged valve is 24 V (CTS-SPN bom V9/V10,
ELC-IOB-R04); this goes to the PGM-REQ intake.

## 3. Safety functions and logic (R03, R08, R11–R14, R22)

![safety wiring](img/safety_wiring.png)

Controller outputs (PNOZmulti configuration, kept under version control in 04-build):
* **SO1 MOTION, Cat 0.** ESTOP ∧ SF13 ∧ WETDOOR ∧ FRONT ∧ EDM1, latched by RESET MAIN. Drives K1 and K2.
  * SAFETY-OK comes from the K1 and K2 auxiliary NO contacts.
  * ARM STOP is the SO1 output tapped through a diode to an IOB input.
* **SO2 ARM, Cat 1.** ESTOP ∧ SF13 ∧ WETDOOR ∧ ARM_ON_REQ ∧ [FRONT ∨ (KEY_DEV ∧ ENABLE)] ∧ EDM2, latched by
  RESET MAIN, with a 400 ms off-delay. Drives K5A and K5B. The K5 auxiliary NC contacts feed the guard-lock solenoids.
* **SO3 WET PERMIT.** SO1 ∧ (AIRFLOW in series with the key NC) ∧ LEAKS ∧ LID ∧ ¬KEY_DEV ∧ EDM3. It needs 30 s of
  continuous airflow first, and is latched by RESET WET. Drives K3 and K4.
* **SO4 HEAT.** SO1 ∧ SO3 ∧ EDM4. Drives K6 and K7. The heater cutoff hardware is on CUR-HOT.

Inputs: 21 of 28 used. The 20-input base unit A1 has the 8-input expansion A2 (PNOZ m EF 8DI class), added for the second SF-13 channel (PM decision Q3); 7 inputs are spare. The full list is in `img/safety_wiring.png`:
* e-stops S1 + S2 chained;
* front doors B10 + B11 chained: coded guard-locking switches, OSSD = closed and locked;
* wet door B12;
* SF-13 on two channels, I6 + I20: B13 photoelectric smoke + B18 heat (57 °C fixed + rate-of-rise), with discrepancy monitoring (PM decision Q3);
* key S10 (2 ch);
* enabling device S11 (2 ch);
* airflow B14 in series with the key NC;
* leaks B15 + B16 and WET lid B17 in series;
* RESET MAIN, RESET WET;
* 4 × EDM;
* I19 ARM OFF request from the IOB.

| SF (SAF-HAZ) | Path | Cat | PFHd (calc I) | PL / PLr |
|---|---|---|---|---|
| SF-01 e-stop → motion + heaters | S1/S2 (DC 90 %, test pulses) → A1 → K1/K2, K6/K7 (DC 99 %, mirror contacts) | 3 | 8.2e-8 | **d** / d |
| SF-01 → arm (Cat 1) | same → SO2 (400 ms) → K5A/K5B | 3 | 8.2e-8 | **d** / d |
| SF-02 front door | coded guard-locking switch (PFHd 1.5e-9, FRM-ENC part) → A1 → K1/K2 | 3 | 3.4e-8 | **d+** / d |
| SF-03 wet door | as SF-02 → SO1–SO4 (pot vented through the normally-open vent) | 3 | 3.4e-8 | d / d |
| SF-05/06 airflow, leaks | single contacts → SO3/SO4; daily fan-off proof test (WET-EXH) | 2 | – | c / c |
| SF-08 heater over-temperature | IOB comparator 210 °C → SSR (ch 1) + a manual-reset bimetal in series with each heater (ch 2, diverse), both on CUR-HOT (CUR-HOT design) | 3-like | – | c / c |
| SF-11 guard locking | lock monitoring in the switch OSSD; lock power only through K5A NC + K5B NC + IOB request | 3 | – | d / c |
| SF-13 heat/smoke | B13 smoke (relay NC, I6) + B18 heat (mechanical NC, I20): two diverse detectors, 1oo2 with discrepancy monitoring, monthly test-button proof test → A1 → all outputs | 3 | 6.8e-8 | **d** / d (thin: smoke-detector MTTFd 50 y is an ASSUMPTION) |
| SF-14 hold-to-run | S11 2 ch (B10d 100 000) → SO2 → K5A/K5B | 3 | 1.0e-7 | d / c |
| SF-14 key → no WET PERMIT | S10 2 NO + NC in the airflow line → SO3 → K3/K4 | 3 | 8.2e-8 | d / d |

Basis: ISO 13849-1 B10d values (Table C.1 class, UNVERIFIED), 250 days × 16 h, contactor 25 cycles/day, MTTFd capped at
100 y, β = 2 %. Cat 3 with DCavg medium is held to PL d even where the PFHd would allow e (calc I).

**Development mode** (R13, ADR-0019):
* The key S10 is removable only in AUTO. In DEV it opens I11, so there is no WET PERMIT and no heat, in hardware.
* With a front door open, SO2 holds only while S11 is in position 2 on both channels. Stages, spin and heaters stay
  off in either mode, because SO1 needs FRONT.
* Releasing S11, or squeezing it to panic, runs the same Cat 1 stop: ARM STOP within 20 ms, K5 open within 0.5 s.
  ARM-INT §6.3 wrote Cat 0 here. The B601-DM has no brakes, so a Cat 0 drop next to the operator's hand is the larger
  hazard (ADR-0019, FMEA M-03): **Q2**.
* `key_dev_mode` (key 4th contact) and `enable_device` (S11 monitor contact) go to the IOB for the SW-ORC log.

**Door-open request** (SF-11):
1. S5 → IOB → SW-ORC: finish the step, park the arm.
2. The IOB drops I19 (ARM OFF request, the safe direction) and SO2 opens 400 ms later.
3. With K5A and K5B both open, their NC contacts close the lock supply and the IOB energises the locks (power-to-unlock).
   A loss of control power keeps the doors locked (R12).

**Restart** (R22): every output is latched until its reset button is pressed (falling edge, monitored). Mains return
does not restart anything. RESET MAIN and RESET WET are on the panel outside the cell, with a view in.

## 4. Stop timing (R04, R11)

![stop timing](img/stop_timing.png)

| Event (after the trigger) | Time | Limit | Calc |
|---|---|---|---|
| ARM STOP to the IOB (SO1 off) | ≤ 20 ms | ≤ 20 ms (R11) | C3 — thin: equals the controller response, UNVERIFIED |
| SAFETY-OK low at MCB → TB6612 STBY | 39.5 ms | – | C |
| heater rail off | 44 ms | ≤ 100 ms (R04) | C2 |
| motion rail < 2.4 V (1500 µF assumed, 10 Ω bleeder through K1 aux NC) | 79 ms | ≤ 100 ms (R04, IT-01) | C1 — margin 21 ms, thin |
| arm stopped from 250 mm/s (2 m/s², or 1 m/s² with a wafer) | 175 / 300 ms | – | D (ARM-INT §6.1) |
| K5A/K5B open | 403–448 ms | ≥ stop + 100 = 400 ms, ≤ 500 ms (ADR-0019) | D1, D2 — margin 52 ms |
| rail rise from the 0.54 J stop energy (PS1 output + C1 4700 µF) | +3.4 V → 27.4 V | ≤ 28 V (ARM-INT-R13) | D3 |

**Hold time vs the arm ramp, and a mains drop (PGM-REQ catch-up 2026-12-21,
[MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/)):** `00-program/requirements/calcs/arm_cat1_holdtime.py`
confirms D1 for a safety-relay trip: detection + ramp 175 / 300 ms vs K5 ≥ 403 ms (margin 228 / 103 ms), on the
condition that the Cat 1 ramp is constant deceleration (a reused 100 ms jerk ramp gives 366 / 400 ms and fails the
+100 ms rule). The arm stop runs in the ARM-INT driver over USB-CAN; FW-MOT (stage boards) is not in this path. On a
**mains drop** the controller (PS3, 12 ms hold-up at 115 VAC, UNVERIFIED) drops every output without the off-delay and
PS1 + the bus capacitors keep the arm powered ≤ 40 ms: no controlled stop (ICD-09 §9.5, SAF-HAZ M-11). Lever: a ≈ 0.5 F
24 V buffer on the arm rail and a mains-fail input that starts SO2's Cat 1 sequence; owner decision 2026-12-21: decided
at M5 from the IT-11 sag and hold-up data (`00-program/gates/M5.md`), no buffer in the rev-1 BOM.

Coil suppression is a varistor, not a diode: a diode would triple the 7–13 ms opening time (Siemens DC data, UNVERIFIED
multiplier).

## 5. Requirement by requirement

### ELC-PWR-R01 · Inlet
X0 is a Schurter EF12-class C20 module: 16 A inlet, line filter, 2-pole switch and a 16 A thermal circuit breaker, in
the left wall at x 40, reachable from the cell's left side under the deck. The coupler is the disconnecting device
(61010-1 6.11.3). PE: 2.5 mm² from the inlet to the enclosure PE stud, then a star to the frame, both deck plates, each
PSU, the barrier and the lid (4 mm² strap). Path 28 mΩ ≤ 0.1 Ω (calc G1). **Met by design; I, T (ET-01).**

### ELC-PWR-R02 · Rails
* PS1 and PS2: 648 W each (≥ 600 and ≥ 500 W).
* PS4: 150 W (≥ 100 W). PS5: 50 W (= 50 W).
* PS3: 150 W, an added control rail.

Worst-case loads are 69 %, 77 %, 62 %, 37 % and 80 % of rating (calc A1–A2). PS1 and PS2 must have active PFC:
without it two 600 W units draw 24 A at 100 V, over the 16 A inlet (calc A). **Met; T.**

### ELC-PWR-R03 · Safety relay
§3:
* dual channel throughout;
* e-stops, doors and SF-13 into MAIN (SO1, SO2, SO4);
* manual reset;
* arm on the delayed SO2;
* guard locks powered only through K5 NC;
* the key NC in the WET PERMIT input;
* WET PERMIT = airflow + e-stop/doors OK; it drives the wet valve rail and the normally-open pot vent.

**Met by design; T (IT-01…IT-14).**

### ELC-PWR-R04 · Response ≤ 100 ms
Motion rail 79 ms, heaters 44 ms (§4). The margin rests on the assumed 1500 µF of load capacitance; IT-01 measures it.
If the measured capacitance is higher, the bleeder drops to 6.8 Ω. **Met by analysis, thin; T.**

### ELC-PWR-R05 · Status
* Hardware to the IOB: `main_ok` (K1 aux), `wet_permit` (K3 aux), `arm_power` (K5A aux) and `heat_ok` (K6 aux).
* Device auxiliary contacts go straight to the IOB: e-stop 3rd contact, door and lock status outputs, key 4th contact,
  enabling monitor, detector Form C NO side, airflow switch NC side, leak sensors.
* The IOB publishes them in the ICD-06 safety-state message.

This is the ICD-09 §9.6 list of 16, plus the 3 FAULT returns and the enclosure thermostat. ELC-IOB open item 09-3
stays with ELC-IOB. **Met by design; T.**

### ELC-PWR-R06 · Power budget
* Bottom-up plausible peak: **983 W** (margin 517 W; was 1026 W with a 60 W AC FFU, now 24 V DC on PS1, FRM-ENC Q11).
* Worst simultaneous load: 1205 W.
* With the 250 W heater reserve also in use: 1482 W. Margin 18 W, thin: SW-ORC load management if the reserve is ever
  assigned.
* Mean ≈ 523 W ≤ 1440 W.
* PS1 (HRP-600-24, 648 W) carries the motion rail, the arm and the FFU tap: 310 W plausible / 502 W worst (78 %).
* Line current 15.1 A worst case at 100 V.

The plan D3 figure (878 W, top-down) left out the control rail, the spin drivers and the tool port. That is why the
bottom-up figure is 148 W higher (calc A). **Met; A now, T at M3.**

### ELC-PWR-R07 · Development-mode hardware
S10 key switch and S11 enabling device are in this BOM (C13, C14). They are wired per ICD-09 §9.8, with the arm branch
on SO2 (≤ 0.5 s) and its own fuse F20. **Met; I, T (IT-14).**

### ELC-PWR-R08 · Performance level
§3 table. Every function reaches its PLr.
* SF-13 has two diverse detectors (PM decision Q3, 2026-12-14): B13 photoelectric smoke and B18 fixed 57 °C + rate-of-rise heat. They sit on one 2-channel input (I6/I20) with discrepancy monitoring, and either one trips.
* The monthly test-button check of each detector is the proof test (SAF-HAZ SOP, logged).
* PFHd 6.8e-8, Cat 3, PL d (calc I). Basis: smoke-detector MTTFd 50 y (ASSUMPTION), heat detector 100 y, DC 60 %, β 2 %.
* Without the monthly test the PFHd is 5.1e-7, still in the PL d band, but the Cat 3 claim rests on the test.

**Met; A, T (IT-13 extended to each detector separately).**

### ELC-PWR-R09 · SAFETY-OK source ≥ 32 mA
* Path: PS3 → F41 0.5 A → K1 aux NO → K2 aux NO → 4 branches. Each branch has a 50 mA-hold PTC.
* Load 32 mA; the consumer sees ≥ 20.29 V at a 20.4 V supply.
* A shorted branch trips only its own PTC.
* The aux contacts run above their 17 V / 1 mA reliability minimum.

Calc E1–E4. **Met; T.**

### ELC-PWR-R10 · FAULT and status inputs
* The FAULT returns of MCB-A, MCB-B and the arm driver land on X3. Open collector, ≤ 30 V / 10 mA, pull-up on the IOB.
* All status signals are ≤ 10 mA.
* Pin-outs in §8 (closes ICD-09 open item 09-1 for the ELC-PWR side).

**Met; I, T.**

### ELC-PWR-R11 · Arm Cat 1 output
* ARM STOP ≤ 20 ms (thin).
* K5 opens at 403–448 ms: ≥ stop + 100 ms and ≤ 500 ms.
* F20 15 A ≥ the 10 A peak. The PS1 current limit forces 1.89–2.43 × the fuse rating, which clears an ATO in 0.15–5 s.
  Coordination with PS1's shutdown time is UNVERIFIED (thin, calc B1).
* `arm_power` = K5A aux NO.

**Met by analysis; T (IT-01, IT-11).**

### ELC-PWR-R12 · Guard locking
* The lock solenoids are power-to-unlock. Their supply runs PS3 → F43 → K5A NC → K5B NC → IOB unlock relay.
* Lock monitoring is inside the coded guard-locking switch OSSD (FRM-ENC part, PL d class).
* With control power lost, the doors stay locked.

**Met by design; T (IT-11).**

### ELC-PWR-R13 · Development mode
§3. The enabling release runs a Cat 1 stop, not Cat 0 (**Q2**). **Met by design; T (IT-14).**

### ELC-PWR-R14 · WET PERMIT
* Inputs: B14 airflow NO (WET-EXH Dwyer 1910-00 on the Ø80 orifice, closes on flow) in series with the key NC; leaks
  and lid; wet door; MAIN.
* 30 s on-delay as a PNOZ timer.
* It opens ≤ 20 ms after the contact opens; the switch's own time constant ≤ 1 s is WET-EXH's.
* Loss de-energises K3/K4 (the pot vents) and SO4 (heaters off).
* Separate RESET WET.

**Met by design; T (IT-03, IT-05, IT-06).**

### ELC-PWR-R15 · Heater power
* Heater path: PS2 → K6/K7 (SO4) → F30 → CUR-HOT.
  * The merged CUR-HOT design (PR #53) puts on the unit: 2 manual-reset bimetals (210 ± 5 °C) in series with the heaters,
    and the DC SSR driven by the IOB.
  * The first version of this design had its own SSR1 and a single bimetal in the K6/K7 coil line. Both are removed to
    avoid duplicating CUR-HOT (−$80, −0.35 kg).
* The bimetals' highest opening is 215 °C, 100 K below the 315 °C PGMEA auto-ignition temperature (calc J).
* Their lowest opening is 205 °C, 5 K above the 200 °C rating (thin, calc J3). CUR-HOT owns the placement.
* The IOB comparator is the second, diverse channel (ELC-IOB-R02).
* SO4 removes the heater rail on MAIN or WET PERMIT loss.

**Met by design; T (IT-08).**

### ELC-PWR-R16 · E-stops
* **S1** is on the operator panel face at y 45. Its 40 mm head reaches y 8, inside the footprint, about 75 mm above
  the bench under the deck edge.
* **S2** is in a yellow box in the right cage band (x 960–1000, y 470–530, deck + 300…370 mm; moved from y 490–550 to clear the FRM-ENC wet-door jamb post, PM decision Q9 on PR #56; mirrored from the left band x 0–40 with the wet side by MCORE-257, `calcs/pwr_params.py` ES2). Its head points to −Y (front),
  so nothing passes x = 1000. Mounting is an FRM-ENC allocation.
* Both are 2 NC positive-opening + 1 NO aux, red on yellow (ISO 13850). Resets are separate buttons.

**Met by design; I, T.**

### ELC-PWR-R17 · Mains safety (IEC/UL 61010-1)
§9. Summary:
* all mains parts in the earthed enclosure behind an earthed barrier;
* CAD spacing check: 0 violations, minimum 7.0 mm to earthed metal (≥ 6) and 11.0 mm to SELV (≥ 10), against
  61010-1 basic 1.5/3.2 mm and reinforced 3.0/6.4 mm (clearance/creepage);
* PE 28 mΩ;
* PE current 2.6 mA at 120 V, against the 3.5 mA limit of IEC 61010-1:2010+A1:2016 clause 6.3 (limit values for accessible current; the value used in calc H).
  * At 240 V it is **4.3 mA > 3.5 mA** once the pump and FFU are on the outlets (calc H).
  * PM decision Q4: accepted for the v1.0 US kit. The CE file gets an action item ([MCORE-169](https://plane.raybello.com/voltpak/browse/MCORE-169/), SAF-HAZ): measure it at 240 V, then mitigate in this order:
    1. feed the appliances from their own cords;
    2. a lower-leakage filter;
    3. if it stays > 3.5 mA, a protective-conductor-current warning marking (61010-1 5.2) and a reinforced or duplicate PE.
  * The clause numbers for step 3 are to be confirmed against the purchased standard text; the repo has no copy;
* only ≤ 24 V leaves the enclosure, except the two listed appliance cords (**Q5**).

**Met at 120 V (v1.0 US kit, PM decision Q4); 240 V tracked in the CE file action.**

### ELC-PWR-R18 · Overcurrent protection
25 fuses (calc B). Every fuse is ≤ its conductor's ampacity, and every load is ≤ 80 % of its fuse. AC branches are
10/10/6.3/4/2 A time-lag under the 16 A inlet breaker. The safety controller is on its own PSU. **Met; A, T.**

### ELC-PWR-R19 · Thermal
* Heat in the enclosure at plausible peak: 138 W.
* Natural convection alone would be +76 K, so two 24 V 60 mm fans exhaust through the right wall (50 % of the 25 m³/h
  free-air flow assumed). Inside: **46.5 °C at a 30 °C room** (≤ 50, margin 3.5 K, thin). Skin 44 °C (≤ 45).
* One fan failed: 63 °C. A 55 °C enclosure thermostat raises an IOB alarm; the PSUs keep their own over-temperature
  protection.
* The heat stays at x ≤ 495, away from the PRS zone (x ≥ 620; FRM-ENC-R08).

Calc F. **Met by analysis, thin; T at M3.**

### ELC-PWR-R20 · Space, mass, cost
* **Space: met.** The enclosure is 118 mm tall, 11.8 mm under the grid with the feet down. It is clear of WASTE (15),
  VAC (55), the legs and the IOB placeholder (15). It slides out to the left for service with 0 collisions against
  FRM-BAS (`img/service_slide.gif`).
* **Mass: 9.50 kg ≤ 10 kg.** The owner raised the cap from 5 to 10 kg (decision Q1, 2026-12-14; ADR-0017 amendment
  note 1). It was 9.48 kg at review; the second SF-13 detector and the input expansion add 0.37 kg; the SSR and bimetal, now
  CUR-HOT's, remove 0.35 kg. The margin is **0.50 kg, thin**.
* **Cost: ≈ $2 955.** The owner accepted ≈ $2 705 for the prototype (Q1). The PM Q3 fix adds $330 (the expansion
  ≈ $300 and the heat detector ≈ $30); moving the SSR and bimetal to CUR-HOT removes $80. ELC-PWR is first in the gate MV cost-down study (`00-program/gates/MV.md`).
  * Effect on the cell: plan.md 9 Electronics 3 445 – 3 985; one-cell projection $13 271 – $15 697 (with the CUR-HOT design BOMs of PR #53) against SYS-022
    $12 000 (`00-program/bom/cost-rollup.md`).

**Met under owner decision Q1.**

### ELC-PWR-R21 · Arm interface clearance
§7: on every path the smoke detector is ≥ 140.2 mm, the heat detector ≥ 88.6 mm and the wet-side e-stop ≥ 121.4 mm (re-run 2026-12-23 at the MCORE-257 mirrored positions and the ARM-INT seated park, [MCORE-277](https://plane.raybello.com/voltpak/browse/MCORE-277/); was 127.6 / 92.5 / 89.9 at the left-side positions). Seated park [−147.5, −80, −30, −8, −8, −90]°: 273 / 182 / 378 mm (≥ 79 mm). Both detectors are reachable in free jog, so they need keep-out boxes (intake [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/) to ARM-INT). **Met; A.**

### ELC-PWR-R22 · Restart and reset
§3: monitored manual resets and no restart after a mains return. **Met by design; T.**

## 6. Enclosure layout under the deck (R17, R19, R20)

![cell](img/cell_context.png)
*ELC-PWR in the assembled cell (`tools/assemble_cell.py`): enclosure and operator panel under the front-left deck,
wet-side e-stop on the right cage band (MCORE-257), the two SF-13 detectors under the roof. It adds no cell-report warning.*

| Zone (bench x × y) | Contents |
|---|---|
| Mains compartment x 41–136 | X0 inlet (left wall), F1–F5 DIN fuse holders, XL/XN/XPE terminals, XS1/XS2 C13 outlets (back wall), PE stud |
| Earthed barrier x 136–137 | 1 mm 5052, grommets for the PSU AC leads, perforated top band for airflow |
| Front-wall rail | A1 PNOZ m B0, K1, K2, K5A, K5B, K6, K7, X3 field terminals |
| Middle | PS1, PS2 standing (218 × 63.5 × 105) |
| Back-wall rail | PS3, PS4, PS5, K3, K4 (the SSR1 slot is free since the SSR moved to CUR-HOT) |
| Right | FB1/FB2 ATO fuse blocks, C1, R1, fans M1/M2 (exhaust), M20 cable glands on the back wall toward the deck pass-throughs |

The CAD report lists 0 interferences and 0 mains-spacing violations. Purchased parts are modelled as envelopes at
datasheet sizes; the internals are envelope-accurate, which gate MV allows for M4-class internals.

![service](img/service_slide.gif)
*Service: unplug, slide the enclosure out to the left (x 0 → −470 mm) on its feet, lift the lid. `render.py gif
--collide` against the FRM-BAS frame: 0 of 14 frames collide.*

![assembly](img/assembly.png)

## 7. Where ELC-PWR meets the arm (R21, calc N)

ELC-PWR has no arm hand-off. It meets the arm in three ways:
* two bodies inside the cell;
* the arm's power (K5, §4);
* the park pose behind the guard lock.

`calcs/pwr_arm_check.py` takes the ARM-INT pose study on main and walks every hand-off, approach, release and retreat
path in 2 mm steps (22 targets; CTS-HOT is deleted by ADR-0021).

| Body | Minimum over all paths | Where | Rule |
|---|---|---|---|
| SF-13 B13 smoke detector (Ø110 × 55, under the roof at (850, 330), z 739–794 above the deck; mirrored by MCORE-257) | **140.2 mm** | PRS dock approach | ≥ 20 mm: pass |
| SF-13 B18 heat detector (Ø85 × 45, under the roof at (725, 485), z 749–794; out of the FRM-ENC CUR canopy, PM decision Q10, mirrored by MCORE-257) | **88.6 mm** | PRS dock approach | ≥ 20 mm: pass |
| Wet-side e-stop box + head (x 960–1000, y 436–530, z 300–370; right cage band, MCORE-257) | **121.4 mm** | PRS chuck release | ≥ 20 mm: pass |
| Seated park [−147.5, −80, −30, −8, −8, −90]° (ARM-INT `calcs/data/park.json`, MCORE-240), smoke / heat / e-stop | 273 / 182 / 378 mm | – | ≥ 79 mm: pass |

* Highest arm point on any taught path: 685 mm above the deck, 54 mm below the lower detector.
* Every minimum is larger than the 43.8 mm Cat 1 stop distance with a wafer, so an e-stop anywhere on a taught path
  stops before an ELC-PWR body.
* In free jog (development mode) the flange can reach both detectors' height at their radii. The enclosure-wall keep-out
  does not cover them, because they hang 45–55 mm below the ceiling plane. **ARM-INT adds both detector boxes + 30 mm
  as a keep-out in `safety.py`** (intake). The e-stop is outside the right wall plane (x ≥ 960) and is already covered.
  Status 2026-12-23: the driver keep-out (ARM-INT `safety.py`, ICD-09 §9 "Arm keep-out", [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/))
  is not built yet and `ARM_E05` is never raised. Until then only the SW-ORC twin covers the detectors: every manual
  jog is a `move_joints` step validated on the twin, which loads `ELC-PWR.glb` (parts `det_SF13_B13_smoke`,
  `det_SF13_B18_heat`) as group ELC with a 20 mm rule (`config/twin.yaml`), not the 30 mm box.

![arm clearance](img/arm_clearance.png)

**Park pose re-check (2026-12-23, [MCORE-277](https://plane.raybello.com/voltpak/browse/MCORE-277/)).** The park
moved to the seated pose on the ARM-INT park cradle (MCORE-240); `pwr_arm_check.py` reads it from ARM-INT
`calcs/data/park.json`. `calcs/pwr_park_before_after.py` compares both poses on today's bodies: retired park
291 / 194 / 437 mm, seated park 273 / 182 / 378 mm (smoke / heat / e-stop), need ≥ 79 mm. The 79 mm is the
ARM-INT arm_calcs F2 park-to-stations figure, which is still stated for the retired park (ARM-INT item); the
smallest seated-park distance, 182 mm, is 2.3 × that figure and 9.1 × the 20 mm path rule.

![park before/after](../04-build/img/park_before_after.png)

## 8. ICD-09: the TBD-ELC-PWR items, now set (to PGM-REQ through the intake)

| ICD-09 item | Set to |
|---|---|
| §9.2 MCB power connector | Phoenix MSTB 2.5/2-STF-5.08 (12 A): pin 1 +24 V motion (after F11/F12), pin 2 0 V |
| §9.2 rail at the board | PS1 set to 24.5 V; drop at 0.66 A over 2 m AWG 18 = 0.06 V; 20–28 V met |
| §9.3 SAFETY-OK source | K1 aux NO + K2 aux NO in series from PS3 via F41 0.5 A; 4 branches × 50 mA PTC (≥ 32 mA, calc E) |
| §9.3 MCB safety I/O connector | Phoenix MC 1.5/4-STF-3.81: 1 SAFETY-OK +, 2 SAFETY-OK 0 V, 3 FAULT collector, 4 FAULT emitter |
| §9.5 arm fuse | F20 ATO 15 A after K5A/K5B, AWG 14; arm connector: MSTB 2.5/2 to the vendor's power lead (vendor plug UNVERIFIED) |
| §9.5 K5 | two contactors K5A/K5B on SO2, 400 ms off-delay: K5 open 403–448 ms |
| §9.5 ARM STOP | SO1 output tapped through a diode and 2.2 kΩ to an IOB isolated input (24 V = run, ≤ 10 mA) |
| §9.5 / R12 guard-lock supply | PS3 → F43 2 A → K5A NC → K5B NC → IOB unlock relay → lock coils (power-to-unlock) |
| §9.6 status | 4 contactor aux contacts + device aux contacts (§5 R05); IOB connector Phoenix MC 1.5/10-ST-3.81 × 2 |
| §9.7 / 09-4 SF-13 detectors (PM decision Q3) | B13: 4-wire 24 V photoelectric smoke detector with Form C (System Sensor 4WT-B class): NC to I6. B18: 57 °C + rate-of-rise heat detector, NC (to I20 on the EF 8DI). Each status also goes IOB |
| §9.8 key / enabling | S10 2 NO to I7/I8, NC in series with B14 on I11, 4th NO to the IOB; S11 2 ch to I9/I10, monitor to the IOB; M12 8-pin X10: 1-2 ch A, 3-4 ch B, 5-6 monitor, 7 24 V, 8 shield |
| §9.9 | 30 s on-delay in SO3; heater rail through SO4 = SO1 ∧ SO3 |
| 09-5 safety relay | Pilz PNOZmulti 2 m B0 (772100), PL e; PL d per function (calc I) |
| 09-6 | SAFETY-OK ≥ 32 mA: met (calc E); FAULT input ≤ 2 mA stays with ELC-IOB |
| new | WET valve rail is **24 V** (not 12 V); new **ARM OFF request** (IOB output → I19); enabling release = **Cat 1** (Q2) |

## 9. IEC/UL 61010-1 compliance map (R17; first sale as a US R&D kit, SAF-HAZ-R04)

| Clause (61010-1:2010+A1) | How it is met | Evidence |
|---|---|---|
| 6.5.2 protective bonding | PE star, 28 mΩ ≤ 0.1 Ω; bond straps on the lid and barrier | calc G1; ET-01 |
| 6.3 protective conductor / accessible current (3.5 mA limit used) | 2.6 mA at 120 V ≤ 3.5 (v1.0 US kit, PM Q4); 4.3 mA at 240 V with the outlets loaded → CE-file action [MCORE-169](https://plane.raybello.com/voltpak/browse/MCORE-169/): measure, mitigate, else 5.2 warning marking + reinforced/duplicate PE | calc H |
| 6.7 clearance and creepage (Annex K, OVC II, PD 2) | ≥ 6 mm to earth and ≥ 10 mm + earthed barrier to SELV against 1.5/3.2 and 3.0/6.4 mm | CAD spacing table; calc G (table values UNVERIFIED until the standard is read) |
| 6.11 disconnecting device | C20 appliance coupler + 2-pole switch on the inlet | R01 |
| 9 fire enclosure | all mains parts in a 1.0 mm aluminium enclosure; SELV circuits fused ≤ 7.5 A outside it | bom.csv P01–P03 |
| 9.6 overcurrent | inlet 16 A thermal breaker + branch fuses | calc B |
| 10 temperature limits | inside 46.5 °C, skin 44 °C | calc F |
| 5.1 marking | rating plate on the inlet face (100–240 V, 50/60 Hz, 1.5 kW / 16 A), PE symbol at the stud, fuse ratings at each holder | 04-build label sheet |
| 6.6 / 6.10 terminals and cords | listed inlet; listed appliance cords on the outlets | bom.csv C01, C19 |
| 14 components | certified PSUs (IEC 62368-1 / UL), contactors (IEC 60947-4-1), fuses (IEC 60127), PNOZ (EN ISO 13849, IEC 61508) | datasheets in 04-build |

## 10. Thin margins and failures (from calcs A–N)

| Item | Margin | Action |
|---|---|---|
| R06 worst load with the 250 W heater reserve | 22 W | the reserve has no load; if assigned, SW-ORC load management |
| R04 motion rail < 2.4 V | 21 ms (1500 µF assumed) | IT-01 measures it; bleeder 10 → 6.8 Ω if needed |
| R11 ARM STOP | 0 ms (= controller response, UNVERIFIED) | read the PNOZ m B0 reaction time; IT-11 |
| R11 K5 ≤ 500 ms | 52 ms | timer accuracy and contactor drop-out measured in IT-11 |
| B1 arm fuse vs PS1 limit | 1.89 × at the low limit | short-circuit test in 05 |
| R19 inside temperature | 3.5 K | fan flow UNVERIFIED; measure at M3 |
| J3 bimetal vs 200 °C plate | 5 K | CUR-HOT's (its design T8); nuisance-trip test |
| H1 PE current at 240 V | **fail** 4.3 mA | accepted for the US kit (PM Q4); CE-file action MCORE-169 |
| R08 SF-13 PL d | depends on the smoke-detector MTTFd 50 y ASSUMPTION and the monthly test | read the MTBF; IT-13 per detector |
| R20 mass | 0.50 kg under the 10 kg cap | MV cost-down study also covers mass |
| R20 cost | $2 955 = accepted $2 705 + $330 (Q3) − $80 (SSR, bimetal on CUR-HOT) | owner informed; MV cost-down study item 1 |
| A1 + A2 inputs | 21 of 28 used, 7 spare | – |

## 11. Changes requested from other units (separate PRs / intakes; owners review)

| To | Change |
|---|---|
| PGM-REQ: ICD-09 | §8 table: connectors, SAFETY-OK source, K5 timing, ARM STOP tap, WET valve rail 24 V, ARM OFF request, enabling release Cat 1, SF-13 detector type, guard-lock supply |
| PGM-REQ: ICD-07 / DR-10 | vacuum pump on a fused C13 outlet with its listed cord (Q5); FFU 24 V DC on PS1 (FRM-ENC Q11); PC on the 12 V rail (Q8) |
| ARM-INT | keep-out boxes for both SF-13 detectors in `safety.py` (MCORE-168); §6.3 enabling release → Cat 1 (Q2); ARM OFF request sequencing for SF-11 |
| FRM-ENC | SF-13 detector mounting under the roof: B13 at (850, 330), B18 at (725, 485) (FRM-ENC Q10, mirrored by MCORE-257); wet-side e-stop box in the right cage band (x 960–1000, y 470–530, deck + 300…370; FRM-ENC Q9, MCORE-257); FFU 24 V DC from the PS1 tap, F16 (FRM-ENC Q11); front doors: coded guard-locking switches, power-to-unlock, OSSD = closed AND locked, chainable |
| CUR-HOT | none: the merged CUR-HOT design already has 2 bimetals 210 ± 5 °C and the DC SSR on the unit (Q9 settled; intake MCORE-165 superseded) |
| ELC-IOB | inputs ARM STOP, `main_ok`, `wet_permit`, `arm_power`, `heat_ok`, enclosure thermostat; outputs ARM OFF request (I19), guard unlock relay, SSR1 PWM (24 V, ≤ 20 mA) |

## 12. Open questions and decisions (2026-12-14: owner Q1; Project Manager Q2–Q9 under owner delegation)

| # | Question | Recommendation | Decision |
|---|---|---|---|
| Q1 (owner: cost, ADR) | ELC-PWR is ≈ $2 705 and 9.48 kg, against a $800 allocation and the ADR-0017 5 kg cap. Safety logic ~$760; the contactors, a mains enclosure and the operator devices were never in the 5 kg line. | Accept, with an ADR-0017 amendment (ELC-PWR cap 10 kg; +4.5 kg on the roll-up, high end 161.7 → 166.2 kg ≤ 170) and plan.md 9 "Electronics" +$1 500. The cheaper option (discrete relays) costs the same and does less (§1). | **Owner: accepted** for the prototype; ELC-PWR cap 10 kg (ADR-0017 amendment note 1); plan.md 9 and the roll-ups updated; ELC-PWR first in the MV cost-down study |
| Q2 | Enabling-device release in development mode: Cat 0 (ARM-INT §6.3) or Cat 1? | **Cat 1** (ARM STOP now, power off ≤ 0.5 s): the brakeless arm must not fall next to a hand (ADR-0019, M-03). | **PM: accepted** (no brakes) |
| Q3 | SF-13 has PLr d, but one detector relay contact gives PL c. | Accept **PL c** for SF-13: fire detectors are not ISO 13849 devices, and the ignition sources already have SF-08 (PL c) and the 215 °C cutoff. Add a monthly test-button check (SAF-HAZ SOP). Alternative: a second fixed-temperature detector, which needs an input expansion. | **PM: not accepted.** SF-13 must reach PLr d: second, diverse detector (B18 heat) on a 2-channel input with discrepancy monitoring + monthly test; done, PL d (calc I) |
| Q4 | PE current 4.3 mA at 240 V with the pump and FFU on the outlets (2.6 mA at 120 V). | Accept for v1.0 (US kit at 120 V). For the CE file, measure (ET) and either feed the appliances from their own cords or label for permanent PE. | **PM: accepted** for the v1.0 US kit; CE-file action MCORE-169 (61010-1 6.3 limit, 5.2 marking) |
| Q5 | DR-10 says 24 V max outside the power enclosure; the vacuum pump and FFU are mains appliances. | DR-10 covers made parts and station wiring; listed appliances with listed cords on fused outlets are allowed. FRM-ENC may pick a 24 V EC FFU to remove one cord. | **PM: accepted** |
| Q6 | The heater rail drops with WET PERMIT (ICD-09 §9.9), so a soft bake needs the extraction running and there is no heat in development mode. | Keep: the PGMEA soft bake needs extraction anyway (SAF-HAZ-R05). | **PM: accepted** |
| Q7 | WET valve rail at 24 V instead of ICD-09's 12 V. | Yes (all valves are 24 V); ICD-09 fix in the intake. | **PM: accepted** |
| Q8 | Cell PC on the 12 V rail instead of its own mains brick. | Yes: one mains cord fewer, 36 W on PS4. | **PM: accepted** |
| Q9 | CUR-HOT-R01 says "215 °C hardware cutoff"; the design sets 210 ± 5 °C so the tolerance never passes 215. | Yes; CUR-HOT confirms its bake profile stays ≤ 200 °C at the pocket. | **PM: accepted** |

## 13. UNVERIFIED (each closes with a datasheet or a measurement)
* PSU sizes, efficiencies, leakage and current-limit behaviour (Mean Well HRP-600/HDR/MDR sheets not read in this
  session).
* PNOZ m B0: reaction time, output current, PFHd, timer accuracy, configurator licence.
* 3RT2016: DC-1 rating at 24 V, varistor drop-out factor, coil power.
* EF12: breaker type, leakage, outline. Detector ratings and MTBF. Enabling-device and key part
  numbers.
* 61010-1 Annex K table values; ISO 13849-1 B10d values.
* Load-side capacitance of the motion rail (1500 µF). Fan flow. WET spin power (allocation 100 W).

## 14. Verification approach (05)
* IT-01…IT-14 and ET-01…ET-03 (SAF-HAZ `interlocks.md`) with a 2-channel scope on the trigger, SO1, the motion rail,
  ARM STOP and K5.
* R06: power meter at the inlet over a TV-1 run: peak and mean.
* R19: thermocouples at the PSU intakes, the PNOZ and the lid at a 30 °C room (or 25 °C + 5 K offset).
* R18: 0.1 Ω short on F13 and F20 branches: fuse clears, PS3 stays up.
* R17: PE resistance, insulation 500 V DC, PE current at 120 V and 240 V.
* PNOZ configuration file checked against §3 by a second agent before IT-01.
