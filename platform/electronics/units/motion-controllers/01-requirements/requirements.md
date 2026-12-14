# ELC-MCB · Motion controller boards — Requirements

Seeded from plan.md section 7.2.2 on scaffold. This file is now the controlled copy for this unit.
**v1.2** (2026-12-14, design review [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)): R07, R10, R11 updated, R15 added; matches plan.md v1.2 7.2.2.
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
| ELC-MCB-R07 | Phase current | RMS phase current ≤ motor rating on every axis: Board B X/Y ≤ 0.6 A, θ ≤ NEMA 8 rating; TB6612 ≤ 1.2 A avg per channel; set by firmware amplitude cap from measured coil R (calc in 02-design/calcs); Board A fine stage runs at the fixed amplitude 0.4 (PRS-FST, FW-MOT-R18) | T, A |
| ELC-MCB-R08 | Encoder bus | 3 × MT6835 on one SPI bus (SCK GPIO2, MOSI GPIO3, MISO GPIO0, CS GPIO20/21/22) via 8-pin JST-PH J4; zero CRC errors in 10⁶ consecutive reads per encoder with the production cable lengths | T |
| ELC-MCB-R09 | Host interface | USB full-speed CDC to the cell PC carrying the G-code/M-code set defined in ICD-06 | T |
| ELC-MCB-R10 | Safety (Rev A and Rev B) | motor power (VM) taken only from the safety-gated motion rail of ELC-PWR (interface in ICD-09, to be drafted by PGM-REQ), so e-stop/door removes motor power ≤ 100 ms (SYS-016, ELC-PWR-R04); the board never back-feeds VM from USB (v4 D1/D2 diode kept) | T |
| ELC-MCB-R11 | Tool-port wiring | 12-pin tool connector per ICD-02 2.4: θ motor (pins 9–12) and θ MT6835 (SIG1–SIG3 + CS) to Board B; scribe Hall I²C (SIG1/SIG2) to Board A J5 (v4 label swap: sensor SDA on the pin labelled SCL); Board B drives the tool SPI lines only through a buffer enabled with the nozzle tool attached; pin budget (CS) closed in the ICD before Rev B layout | I, T |
| ELC-MCB-R12 | Mechanical | each board mounts on 6 × M2.5 holes (v4 pattern 3.5/33.5/59.5 × 3.5/81.5 mm on a 64 × 85 mm board) to a printed tray with ≥ 5 mm standoffs; cable strain relief on motor, encoder and power leads | I |
| ELC-MCB-R13 | Fabrication | PCBs in KiCad 9, fabricated (and SMT-assembled where parts allow) by JLCPCB; bom.csv rows on legal fab routes (plan.md 5.1) | I |
| ELC-MCB-R14 | Bring-up | a written bring-up test plan per board (power, USB enumeration, each motor, each encoder, enable/fault) before 05-verification | I |
| ELC-MCB-R15 | VM sensing (Rev B) | VM measured on an ADC input; ICD-06 fault 50 "VM undervoltage" raised when VM < 80 % of nominal for ≥ 1 ms (9.6 V on MCB-B, 4.8 V on MCB-A) | T |

## Dependencies

| Depends on | What this unit needs from it | Interface |
|---|---|---|
| ELC-PWR (MCORE-48) | safety-gated 24 V motion rail; for Rev A a 24 V → 12 V and 24 V → 6 V conversion behind the safety relay; safety-OK signal for the Rev B enable input; a place to report the Rev B fault output | ICD-09 "power and safety signals", drafted later by PGM-REQ (intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)) |
| FW-MOT (MCORE-52) | firmware for Board A (upstream) and Board B (Cartesian model, linear encoders); Rev B must keep the v4 GPIO map so firmware is unchanged | ICD-06 |
| PRS-FST (MCORE-24) | fine-stage motors (3 × NEMA 17 ≤ 38 mm body, upstream) and its encoder board | upstream EncoderBoard pin-out |
| PRS-CXY (MCORE-23) | NEMA 11 motor coil resistance/current and the linear magnet-array MT6835 placement and cable length | ICD-06 (axis naming), this file R07/R08 |
| PRS-T4N (nozzle tool) | NEMA 8 θ motor rating and shaft MT6835 | ICD-02, ICD-04 |
| PRS-T1S (scribe tool) | scribe-force Hall sensor (TMAG5273 class, I²C) for the force loop of FW-MOT-R04 | ICD-02 (SIG pins), R04 I²C header |
| PRS-DCK, ARM-ATC | spring-pin connector pin-out carrying θ motor/encoder and Hall I²C | ICD-02, ICD-04 |
| SW-ORC (MCORE-54) | host drivers speaking ICD-06 over USB-CDC | ICD-06 |
| FRM-BAS | under-deck electronics area where the boards and tray mount | ICD-01 (mounting grid) |

## Interfaces (ICD references)

* **ICD-06 Device protocols** — G-code/M-code set for MCB-A/B (R09), incl. the MCore additions M100–M128 and the fault codes (50 = VM undervoltage, Rev B, R15). FW-MOT owns the command set; this unit provides the transport and the VM sense.
* **ICD-02 Tool ↔ PRS dock / rack** and **ICD-04 Arm tool changer** — 12-pin connector (ICD-02 2.4): θ motor + θ MT6835 to MCB-B, scribe Hall I²C to MCB-A (R11). The θ CS contact and the buffer rule are intake [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/).
* **ICD-01 Station ↔ deck** — board tray mounts in the under-deck electronics bay on the M6 / 25 mm grid (R12).
* **Power and safety signals** — ICD-09, drafted later by PGM-REQ (intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)).

## Open questions

Answered at the design review (2026-12-14); the status column records the answer.

| # | Question | Options | Recommendation | Status |
|---|---|---|---|---|
| Q1 | The θ axis needs 4 motor wires + 6 MT6835 SPI wires (3V3, GND, SCK, MOSI, MISO, CS) but ICD-02 gives a tool only SIG1–SIG4 plus +24 V/+5 V/GND/ID. The scribe Hall sensor also needs 2 I²C lines. | (a) grow ICD-02/04 to 12 pins (4 motor, SCK/MISO/MOSI/CS, SDA/SCL, +5 V, GND, ID, +24 V spare); (b) a small MCU on the tool that serialises the encoder onto 2 SIG lines; (c) θ open loop (NEMA 8 1.8°, 16 µstep = 0.11°, meets SYS-007 ±0.5° only if no missed steps) | (a): cheapest and keeps one firmware; PGM-REQ change to ICD-02/04 | **closed** 2026-12-14: 12-pin per ICD-02 2.4 (CS and buffer: [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/)) |
| Q2 | NEMA 11 coil resistance of the 50 mm stages is unknown until LL-02 arrives. | measure on receipt; or pick a 12 V vs 6 V VM for Board B now | measure, then set VM and firmware amplitude cap with `02-design/calcs/motor_current.py` | coil data from the PBC call [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/); re-run on receipt |
| Q3 | "Assembled" Rev A: JLCPCB stocks the passives and connectors but not the SparkFun-style TB6612 breakouts or the 5 V buck module. | (a) JLC PCB + SMT/THT for stocked parts, modules hand-fitted by owner on sockets; (b) bare PCB, owner solders everything; (c) consign modules to JLC | (a) | **closed**: one JLC order, `00-program/bom/orders/ORD-009` |
| Q4 | Isolated USB on Rev B with a Pico 2 module needs D+/D− from the module's underside test pads. | (a) chip-down RP2350A + flash (fully JLC-assembled, isolator inline); (b) keep module, wire test pads; (c) external USB isolator dongle | (a) for Rev B; (c) as interim for Rev A if ground loops show up | **closed**: (a) chip-down RP2350A + ADuM3160 (risk R31) |
| Q5 | No ICD defines the 24 V rail, the safety-OK signal level and the fault return between ELC-PWR, ELC-MCB and ELC-IOB. | new ICD-08 owned by PGM-REQ; or define inside ELC-PWR | new ICD (PGM-REQ, MCORE-61) | **ICD-09**, intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/) |

## Change log
| Rev | Date | Change | Why |
|---|---|---|---|
| v1.0 | 2026-12-13 | R06–R14 added | 01-requirements gate |
| v1.2 | 2026-12-14 | R07 fine-stage factor 0.4; R10 ICD-09; R11 12-pin per ICD-02 2.4 with the board split and the buffer rule; **R15 VM sensing** (ICD-06 fault 50); Q1–Q5 answered | design review [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/), Project Manager under owner delegation. No target weakened |
