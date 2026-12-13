# ELC-MCB · Motion controller boards — Requirements

Seeded from plan.md section 7.2.2 on scaffold. This file is now the controlled copy for this unit.
Rows R01–R05 are the plan.md targets, kept unchanged. Rows R06–R14 are derived requirements added in
S01 (2026-12-13) so that every interface and constraint the design must meet is testable. Nothing in
plan.md is weakened.

Baseline facts used below come from the upstream repository
`/Users/raybello/Github/MicroManipulatorStepper` (github.com/0x23/MicroManipulatorStepper, commit
`552f7736`, MIT licence), referred to as "v4" (hardware v4.0, control board PCB v1.3).

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-MCB-R01 | Baseline | MicroManipulatorStepper v4 PCB (Pico 2/RP2350, 3 × TB6612, 3 × MT6835 on shared SPI) — order 2 now (M0) | I |
| ELC-MCB-R02 | Board A | fine stage, unchanged electrically | T |
| ELC-MCB-R03 | Board B | coarse X, coarse Y (NEMA 11, ≤ 0.6 A) and θ (NEMA 8) with 3 MT6835 linear/rotary encoders | T |
| ELC-MCB-R04 | Rev B (v1.0) | 24 V input + local buck, enable input from the safety chain, fault output, isolated USB, I²C header for the scribe Hall sensor | T |
| ELC-MCB-R05 | PWM jitter | output timing jitter ≤ 10 ns (keep TB6612; never DRV8833-class charge-pump drivers) | T |
| ELC-MCB-R06 | Motor supply (Rev A) | VM within the TB6612 operating range 2.5–13.5 V (15 V abs. max, Toshiba TB6612FNG datasheet); Board A at 5–6 V as upstream README; Board B at ≤ 12 V | T |
| ELC-MCB-R07 | Phase current | RMS phase current ≤ motor rating on every axis: Board B X/Y ≤ 0.6 A, θ ≤ NEMA 8 rating; TB6612 ≤ 1.2 A avg per channel; set by firmware amplitude cap from measured coil R (calc in 02-design/calcs) | T, A |
| ELC-MCB-R08 | Encoder bus | 3 × MT6835 on one SPI bus (SCK GPIO2, MOSI GPIO3, MISO GPIO0, CS GPIO20/21/22) via 8-pin JST-PH J4; zero CRC errors in 10⁶ consecutive reads per encoder with the production cable lengths | T |
| ELC-MCB-R09 | Host interface | USB full-speed CDC to the cell PC carrying the G-code/M-code set defined in ICD-06 | T |
| ELC-MCB-R10 | Safety (Rev A and Rev B) | motor power (VM) taken only from the safety-gated motion rail of ELC-PWR, so e-stop/door removes motor power ≤ 100 ms (SYS-016, ELC-PWR-R04); the board never back-feeds VM from USB (v4 D1/D2 diode kept) | T |
| ELC-MCB-R11 | θ axis wiring | θ motor (4 wires) and θ encoder reach Board B through the tool connector defined in ICD-02 / ICD-04; pin budget closed in the ICD before Rev B layout | I |
| ELC-MCB-R12 | Mechanical | each board mounts on 6 × M2.5 holes (v4 pattern 3.5/33.5/59.5 × 3.5/81.5 mm on a 64 × 85 mm board) to a printed tray with ≥ 5 mm standoffs; cable strain relief on motor, encoder and power leads | I |
| ELC-MCB-R13 | Fabrication | PCBs in KiCad 9, fabricated (and SMT-assembled where parts allow) by JLCPCB; bom.csv rows on legal fab routes (plan.md 5.1) | I |
| ELC-MCB-R14 | Bring-up | a written bring-up test plan per board (power, USB enumeration, each motor, each encoder, enable/fault) before 05-verification | I |

## Dependencies

| Depends on | What this unit needs from it | Interface |
|---|---|---|
| ELC-PWR (MCORE-48) | safety-gated 24 V motion rail; for Rev A a 24 V → 12 V and 24 V → 6 V conversion behind the safety relay; safety-OK signal for the Rev B enable input; a place to report the Rev B fault output | no ICD yet — proposed ICD-08 "power and safety signals" (see open question Q5) |
| FW-MOT (MCORE-52) | firmware for Board A (upstream) and Board B (Cartesian model, linear encoders); Rev B must keep the v4 GPIO map so firmware is unchanged | ICD-06 |
| PRS-FST (MCORE-24) | fine-stage motors (3 × NEMA 17 ≤ 38 mm body, upstream) and its encoder board | upstream EncoderBoard pin-out |
| PRS-CXY (MCORE-23) | NEMA 11 motor coil resistance/current and the linear magnet-array MT6835 placement and cable length | ICD-06 (axis naming), this file R07/R08 |
| PRS-T4N (nozzle tool) | NEMA 8 θ motor rating and shaft MT6835 | ICD-02, ICD-04 |
| PRS-T1S (scribe tool) | scribe-force Hall sensor (TMAG5273 class, I²C) for the force loop of FW-MOT-R04 | ICD-02 (SIG pins), R04 I²C header |
| PRS-DCK, ARM-ATC | spring-pin connector pin-out carrying θ motor/encoder and Hall I²C | ICD-02, ICD-04 |
| SW-ORC (MCORE-54) | host drivers speaking ICD-06 over USB-CDC | ICD-06 |
| FRM-BAS | under-deck electronics area where the boards and tray mount | ICD-01 (mounting grid) |

## Interfaces (ICD references)

* **ICD-06 Device protocols** — G-code/M-code set for MCB-A/B (R09). This unit adds nothing beyond the upstream command set; FW-MOT owns additions.
* **ICD-02 Tool ↔ PRS dock / rack** and **ICD-04 Arm tool changer** — the 8-pin connector (+24 V, +5 V, GND, ID, SIG1–SIG4) must carry the θ motor and θ encoder (R11) and the scribe Hall sensor I²C (R04). See Q1.
* **ICD-01 Station ↔ deck** — board tray mounts in the under-deck electronics bay on the M6 / 25 mm grid (R12).
* **Power and safety signals** — no ICD exists yet; proposed as ICD-08 (Q5).

## Open questions

Plane Intake could not be reached from the agent session (plane-mcp host unreachable on 2026-12-13);
each question below is to be filed as an Intake item by the coordinator, and is repeated in the PR.

| # | Question | Options | Recommendation | Blocks |
|---|---|---|---|---|
| Q1 | The θ axis needs 4 motor wires + 6 MT6835 SPI wires (3V3, GND, SCK, MOSI, MISO, CS) but ICD-02 gives a tool only SIG1–SIG4 plus +24 V/+5 V/GND/ID. The scribe Hall sensor also needs 2 I²C lines. | (a) grow ICD-02/04 to 12 pins (4 motor, SCK/MISO/MOSI/CS, SDA/SCL, +5 V, GND, ID, +24 V spare); (b) a small MCU on the tool that serialises the encoder onto 2 SIG lines; (c) θ open loop (NEMA 8 1.8°, 16 µstep = 0.11°, meets SYS-007 ±0.5° only if no missed steps) | (a): cheapest and keeps one firmware; PGM-REQ change to ICD-02/04 | Rev B layout, R11 |
| Q2 | NEMA 11 coil resistance of the 50 mm stages is unknown until LL-02 arrives. | measure on receipt; or pick a 12 V vs 6 V VM for Board B now | measure, then set VM and firmware amplitude cap with `02-design/calcs/motor_current.py` | Board B bring-up |
| Q3 | "Assembled" Rev A: JLCPCB stocks the passives and connectors but not the SparkFun-style TB6612 breakouts or the 5 V buck module. | (a) JLC PCB + SMT/THT for stocked parts, modules hand-fitted by owner on sockets; (b) bare PCB, owner solders everything; (c) consign modules to JLC | (a), see 02-design/long-lead-order-draft.md | M0 order |
| Q4 | Isolated USB on Rev B with a Pico 2 module needs D+/D− from the module's underside test pads. | (a) chip-down RP2350A + flash (fully JLC-assembled, isolator inline); (b) keep module, wire test pads; (c) external USB isolator dongle | (a) for Rev B; (c) as interim for Rev A if ground loops show up | Rev B schematic |
| Q5 | No ICD defines the 24 V rail, the safety-OK signal level and the fault return between ELC-PWR, ELC-MCB and ELC-IOB. | new ICD-08 owned by PGM-REQ; or define inside ELC-PWR | new ICD-08 (PGM-REQ, MCORE-61) | Rev B enable/fault design |
