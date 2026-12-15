# WET-BNC · Spin-etch processor — Requirements

Plane: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC). Gate M3. Controlled copy of plan.md 6.5.1
(v1.2, 2026-12-14, change-log row 47). R01–R09 are word for word as plan v1.2 except R02 and R03, reworded by the PM decisions Q8 and Q11
(PR #67 review round 1, 2026-12-15; plan.md follows through PGM-REQ); R10–R22 are added by this unit and refine, never
relax, the plan targets and the ICD/SAF-HAZ allocations they cite. Verification: T test, A analysis,
I inspection, D demonstration.

Context that shapes this unit (2026-12-14):
* **ADR-0003:** the wet steps are puddle + spray on a spinning wafer, reusing the spin coater. The CTS-SPN design
  (Plane: [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN), merged PR #51) is the reference: its drive, spindle,
  lid actuator and lid lock logic are reused; only the bowl, chuck and wetted parts change (DR-05). MV cost-down
  lever 4 (`00-program/bom/cost-allocations.md`): design to $600 against the $900 allocation.
* **WET-EXH** (Plane: [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) (WET-EXH), merged PR #50) built the sub-enclosure (arm-side
  wall x ≤ 285, shutter V22), the exhaust plenum with the Ø50 bowl port, the floor tray and the under-deck cabinet with
  the segregated drawers; it allocates R09 (Plane: [MCORE-146](https://plane.raybello.com/voltpak/browse/MCORE-146/) (WET-BNC), closed into plan row 47).
* **Nothing powered in the vapour spaces** except sealed ≤ 24 V sensors (WET-EXH-R10), solvent only with airflow
  proven in the hardware WET PERMIT chain (SAF-HAZ F-01 / risk R13: ≤ 25 % LEL, no ignition source, 30 s purge).
* **Arm:** ARM-WEE (Plane: [MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/) (ARM-WEE), PR #61) proposes the WET path heading 166°,
  release, 60 mm retreat, lift; the ICD-03 path rule (Plane: [MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/) (ARM-INT)) applies.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WET-BNC-R01 | Chemistries | Au etch (KI/I₂, e.g. Transene TFA), Cr etch (ceric ammonium nitrate), resist strip (acetone then IPA), DI water | I |
| WET-BNC-R02 | Delivery | 4 dispense lines from sealed bottles via chemical-resistant valves (air-operated, their 24 V solenoid pilots outside the vapour space; PM decision Q8) + pressure-pot (N₂/air ≤ 0.5 bar); puddle volume 3–5 ml ±10 % | T |
| WET-BNC-R03 | Spin | 0–3000 rpm, PP/PTFE chuck Ø 60 mm, PVDF/PP bowl (PP only where the solvent stream reaches: acetone attacks PVDF; PM decision Q11); drain diverter routes each chemistry to its waste bottle | T |
| WET-BNC-R04 | Rinse / dry | DI spray rinse to ≥ 1 MΩ·cm effluent (conductivity cell in drain), N₂/air knife spin-dry | T |
| WET-BNC-R05 | Etch control | etch-end detected by camera reflectance (Au → Cr colour change) or timed ±5 % | T |
| WET-BNC-R06 | Materials | all wetted parts per DR-05 | I |
| WET-BNC-R07 | Interlocks | no dispense unless lid closed, extraction airflow proven (hardware WET PERMIT, ELC-PWR-R03), leak sensor dry, waste bottle not full; after airflow loss, ≥ 30 s purge before spin motor or dispense re-enable (calc D5) | T |
| WET-BNC-R08 | Ignition sources | spin motor and ESC outside the bowl/exhaust vapour space or in a sealed housing; no heater in the wet sub-enclosure (a closed 5 ml acetone puddle exceeds the LEL, PR #1 C10) | I |
| WET-BNC-R09 | WET-EXH interfaces | bowl outer Ø ≤ 157 mm centred on the arm hand-off **(195, 690)**; bowl exhaust Ø50 hose to the WET-EXH plenum port at (118, 690, deck + 120), ≤ 30 m³/h (plenum suction ≈ 20–50 Pa); supply bottles (oxidiser, iodide, acetone, IPA, 250 ml each) in the under-deck cabinet drawers with their waste bottles, low-form ≤ 95 mm tall, keyed and colour-coded caps, one drain line per stream through the pass-through (150, 575); nothing powered inside the sub-enclosure except sealed ≤ 24 V sensors (WET-EXH-R10); DI supply and rinse waste outside the cell (WET-EXH-R17) (v1.2 row 47) | I |
| WET-BNC-R10 | Wafer hand-off | seat (195, 690), Z_s = deck + 150 (WET-EXH option (a)); ICD-03: Ø60 seat ≥ 8 mm proud of every structure inside the paddle footprint ±1.5 mm, approach height A and heading stated; the whole approach–release–retreat–lift path checked with the ARM-INT model and the designed ARM-WEE fork: arm ≥ 20 mm from other stations, ≥ 10 mm from its own, ≥ 30 mm from the walls, joint margin ≥ 10°, σ_min ≥ 0.10 (ICD-03 3.4 path rule); fork and wafer ≥ 3 mm from the shutter opening edge and ≥ 10 mm from the raised lid | A, D |
| WET-BNC-R11 | Lid | lid closed during every dispense and spin; locked until the **spindle** reads 0 rpm and the drive is disabled (SAF-HAZ SF-04, PLr c); lid open removes the drive enable and the dispense pilot air in hardware; fails closed and locked on loss of power or air; closing force ≤ 75 N | T |
| WET-BNC-R12 | Vacuum interlock and trip | hardware vacuum switch in series with the drive enable (SF-09); after a trip or power loss the chuck stays on vacuum ≥ 2 × the coast-down time (SAF-HAZ M-10) | T |
| WET-BNC-R13 | Chemical segregation in hardware (SAF-HAZ-R08) | oxidiser (ceric ammonium nitrate) and solvent (acetone, IPA) never share a drain line, waste bottle or containment compartment, and neither meets the iodide stream there; enforced by hardware, not software alone: (a) a chemistry can be dispensed only while its own drain is open, (b) only one drain can be open, (c) after an oxidiser or iodide step no solvent drain or dispense until a rinse has proven ≥ 1 MΩ·cm, and after a solvent step no oxidiser or iodide until a timed DI flush; all states fail safe (power-up = rinse required) | T, A |
| WET-BNC-R14 | Vapour | bowl exhausted to the WET-EXH plenum at 15–30 m³/h at the WET-EXH operating point; acetone at the **bowl stub ≤ 25 % LEL in every case the hardware allows** (worst puddle, rpm, bowl flow and a 30 °C room), with the limits that make it so enforced in hardware (solvent rpm cap, dispense limiter, bowl-flow proof); the WET-EXH duct ≤ 25 % LEL at the bounding case; solvent dispense only with WET PERMIT, lid closed and bowl flow proven (PM review round 1, Q10 not accepted) | A, T |
| WET-BNC-R15 | Containment and leaks | every liquid-carrying part of the unit inside WET-EXH containment (floor tray, drawers) without piercing it below its spill level; a leak inside the sub-enclosure is bounded by the floor tray's ≥ 110 % of the largest bottle that can feed it (250 ml); bowl high-level sensor stops dispense; liquid can never reach the exhaust stub or the drive pod | I, T |
| WET-BNC-R16 | Rotating-part safety | a wafer breaking at 3000 rpm stays inside the bowl and closed lid (IEC/UL 61010-1 7.7); wafer hold-down safety factor ≥ 3 against a 1.5 mm off-centre wafer at 3000 rpm; chuck and wafer burst safety factor ≥ 10; belt guarded (7.3) | A, T |
| WET-BNC-R17 | Compliance | IEC/UL 61010-1 + 61010-2-010/-2-081 per ADR-0020: SELV only on the unit, no ignition source in the vapour spaces, moving parts, expelled parts, spillage, poisonous gases — each clause with its evidence in design.md | A, I |
| WET-BNC-R18 | Envelope, mount and mass | inside the WET-EXH sub-enclosure (bowl outer Ø ≤ 157 at the hand-off; everything inside x 110–278.65 and the floor tray x 112–277, y 560–800, ≤ 400 above the deck with the lid raised); mounted in the floor tray without holes below its spill level, located against DR-02 features, ≤ 4 fasteners, replaceable in ≤ 30 min (SYS-021); ≤ 5 kg (ICD-01 WET-BNC allocation) | I, D |
| WET-BNC-R19 | Utilities and power | ICD-07: chuck vacuum V11, dispense V12–V15 (+ DI), knife V16, drains V17/V18 (+ 2), pot pressure S9, all valve coils under the deck on the WET valve rail (WET PERMIT) except the lid and chuck valves; 24 V only on the unit (DR-10); peak ≤ 60 W from the 24 V motion rail | T |
| WET-BNC-R20 | Rinse water | DI at the nozzle ≥ 5 MΩ·cm so the R04 effluent end-point is reachable (air-equilibrated water is ≈ 1.25 MΩ·cm); conductivity cell temperature-compensated to 25 °C, reading in a flooded section of the aqueous drain | T |
| WET-BNC-R21 | Cycle time | Au etch + Cr etch + strip + rinses + dry for TV-1 with the default recipe ≤ 12 min per wafer from arm arrival to departure | D |
| WET-BNC-R22 | Control interface | ICD-06 `wet/0` resources (rpm, lid, index, dispense, drain, rinse to end-point, dry) on the `spin/0` model of CTS-SPN; recipe steps owned by PRC-RCP; every interlock refusal reported (`E_INTERLOCK`, `E_NOVAC`, `E_NOTCLEAN`) | T |

## Dependencies
| Unit / document | What WET-BNC needs | Status |
|---|---|---|
| WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)) | sub-enclosure, plenum port Ø50 at (110, 690, deck + 120), floor tray, drawers, waste bottles with level switches, leak sensors L1/L2, aqueous station outside the cell | build (PR #50) |
| CTS-SPN ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) | reused drive, spindle, vacuum seal, tach/index, lid cylinder and lid arm; lock logic (SF-04) | build (PR #51) |
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)), ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)) | arm model, designed fork, WET path (heading 166°, 60 mm retreat) | ARM-INT build; ARM-WEE build (PR #61) |
| ICD-03 | seat, release depth, A for WET (40 → 20 proposed here) | PGM-REQ |
| ICD-07 / ICD-09 | valve map (per-stream pot valves, drain valves, DI valve, lid valve, lock valve), WET valve rail, WET PERMIT (SF-05, SF-06, SF-12) | PGM-REQ |
| ICD-06 | `wet/0` resources | PGM-REQ |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)), ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | WET valve rail, 24 V motion rail, valve outputs on the expansion board, hardware zero-speed AND, drain decoder, segregation latches, conductivity input | ELC-PWR design; ELC-IOB requirements |
| FW-IO ([MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/)), SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)), PRC-RCP ([MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/)) | speed loop on the spindle tach, sequencing, recipe | requirements |
| SAF-HAZ ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) | SF-04, SF-05, SF-06, SF-07, SF-09, SF-12, M-05, M-06, M-10, F-01; R05, R08, R09 | design passed review |
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | WET pass-through (150, 575); harness grommet for the drive pod | review |

## Open questions
All are listed with a recommended answer in `02-design/design.md` §12 and in the PR. None blocks the design gate;
none needs a purchase or a supplier contact now. The cost over the allocation is an owner question (AGENTS.md 4a).
