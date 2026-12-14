# CTS-SPN · Spin coater — Requirements

Plane: [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN). Gate M2. Controlled copy of plan.md 6.4.1
(v1.2, 2026-12-14). R01–R06 are word for word as plan v1.2; R07–R19 are added by this unit and refine, never relax,
the plan targets. Verification: T test, A analysis, I inspection, D demonstration.

Context that changes this unit (2026-12-14):
* **CTS-HOT is dropped** (owner decision on ARM-INT Q5, [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) review): CUR-HOT
  ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)) does the soft bake and the cure. Recorded as owner decision 38,
  ADR-0021 and plan v1.2 change-log row 31 (PGM-REQ PR #49, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)):
  the coater is the only unit in the CTS zone and the zone mass budget is 5 kg (ICD-01 1.3).
* The arm reaches the coater only with the wafer centre at **x ≥ 510** (ARM-INT design §3, PR #34, merged).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| CTS-SPN-R01 | Speed | 300–6000 rpm, ±1 % regulation, ramps to 3000 rpm/s, programmable multi-step | T |
| CTS-SPN-R02 | Chuck | Ø 60 mm vacuum chuck (DR-04), runout ≤ 0.05 mm, vacuum interlock (no spin without vacuum) | T |
| CTS-SPN-R03 | Bowl | PP bowl with drain and exhaust port; lid interlocked; no splash outside bowl | T |
| CTS-SPN-R04 | Dispense | resist by pneumatic syringe valve onto wafer centre, 1–3 ml ±5 %; EBR solvent (PGMEA-based edge-bead remover, ICD-07 V10; counts toward the SAF-HAZ-R05 1 L solvent limit) nozzle at edge | T |
| CTS-SPN-R05 | Uniformity | S1813-class film 1.3 µm ±3 % across Ø 70 mm | T |
| CTS-SPN-R06 | Motor | sensored BLDC + ESC with tach feedback to IOB | I |
| CTS-SPN-R07 | Wafer hand-off | wafer centre at deck x ≥ 510 (ARM-INT); ICD-03: seat ≥ 8 mm proud of every structure inside the paddle footprint, tines ≥ 2 mm above structure at release, approach height A and insertion heading stated and checked with the ARM-INT pose study (all ARM-INT acceptance rules or a recorded deviation); lid fully clear of the paddle and the wafer (≥ 10 mm) at approach | A, D |
| CTS-SPN-R08 | Orientation | the spindle stops at the load angle ±15° after every run (index), so the wafer flat never lies over the paddle root pad (ICD-03 3.2) | T |
| CTS-SPN-R09 | Lid | lid closed during every dispense and spin; locked until the **spindle** reads 0 rpm and the drive is disabled (SAF-HAZ SF-04, PLr c); lid open removes the drive enable and the dispense valve power in hardware; fails closed and locked on loss of power or air; closing force ≤ 75 N | T |
| CTS-SPN-R10 | Vacuum interlock and trip | hardware vacuum switch in series with the drive enable (SF-09); after a trip or a power loss the chuck stays on vacuum (V8 hold-on-de-energise + check valve) for ≥ 2 × the coast-down time (SAF-HAZ M-10) | T |
| CTS-SPN-R11 | Vapour and exhaust | bowl exhausted to the WET-EXH extraction at ≥ 15 m³/h whenever solvent can be present; exhaust ≤ 25 % LEL of PGMEA at 3 × the modelled evaporation rate (WET-EXH-R06 rule); resist and EBR dispense only with the WET PERMIT (extraction proven, SAF-HAZ-R05) **and** the lid closed | A, T |
| CTS-SPN-R12 | Chemicals and containment | wetted parts per DR-05; resist reservoir ≤ 30 ml, EBR ≤ 50 ml (SAF-HAZ-R05 inventory), waste ≤ 60 ml with near-full level switch (SF-07); every reservoir and the waste bottle in secondary containment ≥ 110 % of its contents (SYS-017); waste kept in the solvent stream, no water or etchant in this bowl | I |
| CTS-SPN-R13 | Light | no emitter below 500 nm in the unit (DR-11): IR sensors only, opaque lid, amber (UV-blocking) resist reservoir | I |
| CTS-SPN-R14 | Envelope, mount and mass | inside the CTS zone x 330–620, y 650–850 and in front of the 40 mm band (y ≤ 810), ≤ 200 mm above the deck **including the raised lid**; ICD-01 type P mount (3 pads, L1/L2 pins, ≤ 4 × M6); ≤ 5 kg (ICD-01 CTS allocation, ADR-0021) | I |
| CTS-SPN-R15 | Utilities and power | ICD-07: one utility block with switched lines from the under-deck manifold (vacuum V8, air V9/V10/V20); 24 V only on the unit (DR-10); peak ≤ 60 W from the 24 V motion rail (ELC-PWR-R06) | T |
| CTS-SPN-R16 | Rotating-part safety | a wafer breaking at 6000 rpm stays inside the bowl + lid (IEC/UL 61010-1 7.7); belt and pulleys guarded (7.3); hold-down safety factor ≥ 3 against the off-centre load at 6000 rpm | A, T |
| CTS-SPN-R17 | Compliance | IEC/UL 61010-1 (with -2-081, ADR-0020 path): SELV only, fire enclosure for the drive electronics (9.3), surface temperatures (10.1), spillage (11.3), mechanical hazards (7.3, 7.7) — each item with its evidence in design.md 9 | A, I |
| CTS-SPN-R18 | Cycle time | ≤ 120 s per wafer from arm arrival to arm departure with the default recipe | D |
| CTS-SPN-R19 | Control interface | ICD-06 `spin/0` resource (rpm, ramp, state, `E_NOVAC`) extended with lid, index and dispense steps; recipe = list of (rpm, ramp, time, dispense) steps owned by PRC-RCP | T |

## Dependencies
| Unit / document | What CTS-SPN needs | Status |
|---|---|---|
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | hand-off at (535, 728, 125), heading 68°, 60 mm retreat turned 4° toward +X then lift; path-checked ≥ 20 mm (PM review Q1) | design merged (PR #34, allocation (510, 775, 120)); re-checked in `02-design/calcs/cts_arm_check.py` |
| ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)) | tine tips at y ≤ +30 in Fp (sets the 60 mm retreat) | allocation, Q1 |
| ICD-03 | seat, release depth, approach A = 20 for CTS | proposal to PGM-REQ, Q7 |
| ICD-07 | V8 (hold-on-de-energise + check valve), V9/V10 on the WET valve rail, new V20 lid valve, exhaust branch | PGM-REQ, Q4, Q6 |
| ICD-06 | `spin/0` lid, index and dispense steps | PGM-REQ, Q6 |
| ICD-01 | wall gap 5 mm instead of 30 mm at the back; second pass-through for the Ø32 exhaust | PGM-REQ / FRM-BAS, Q3 |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | spin PWM + tach (R03), zero-speed hardware AND for the lock, lock output, lid/level/vacuum inputs, analog S7 | requirements |
| FW-IO ([MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/)) | closed-loop rpm on the spindle tach, index stop, refuses spin without vacuum (FW-IO-R03) | requirements |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | 24 V motion rail for the driver; WET valve rail for V9/V10 | design |
| WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)), FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) | 15 m³/h branch; cell air balance | Q4 |
| SAF-HAZ ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) | SF-04, SF-09, M-05, M-06, M-10; solvent inventory (EBR 50 ml) | design passed review |
| CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)), WIO-PAL ([MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)), SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | soft bake after coat; re-prealign after the bake; vibration rule | Q2, Q5 |
| PRC-RCP ([MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/)) | recipe and the R05 spin curve | default recipe in design 7 |

## Open questions
All are listed with a recommended answer in `02-design/design.md` §11 and in the PR. None blocks the design gate;
none needs a purchase or a supplier contact now.
