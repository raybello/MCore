# ELC-MCB · Motion controller boards — Design

Scope of this design: **Rev A** = the unchanged upstream v4 control board (PCB v1.3), two units ordered
at M0 and used for M1 (MCB-A fine stage, MCB-B coarse X/Y + θ); **Rev B** = the v1.0 board with 24 V
input, safety enable, fault output, isolated USB and a robust I²C header, specified here to block level
with part choices and numbers; schematic capture and layout follow after the design review.

Evidence files: `calcs/v4_board_facts.md` (generated from the upstream KiCad PCB by `calcs/v4_extract.py`),
`calcs/motor_current.py` → `calcs/motor_current.out.txt`, `calcs/pwm_jitter.md`, `calcs/i2c_hall_timing.md`,
`calcs/revb_power_io.md`, `cad/mcb_tray.py` → `cad/mcb_tray.step`, `cad/v4-jlcpcb/`, `cad/v4-kicad/`,
`bom.csv`; the board order is `00-program/bom/orders/ORD-009-jlcpcb-fine-stage-pcbs.md` (`long-lead-order-draft.md` is retired).

## Changes since the 02-design gate (design review, 2026-12-14)

Review revision for [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/). Decisions by the Project Manager under owner delegation. No KiCad source, gerber or tray
geometry changed; the Rev A boards are ordered exactly as upstream v1.3.

| # | Change | Where |
|---|---|---|
| M1 | **Rev B accepted at block level for this review.** M1 uses Rev A; the Rev B schematic and layout are a v1.0 task, due before M3. | Rev B section, R04 |
| M2 | **Rev B = chip-down RP2350A + ADuM3160 isolated USB** (Q4 option a), which is the Rev B answer to risk R31 (USB drop-outs). | R04, R09, `calcs/revb_power_io.md` §4 |
| M3 | **12-pin tool connector per ICD-02 2.4:** θ motor (pins 9–12) → MCB-B J3, θ MT6835 (SIG1–SIG3 + CS) → MCB-B encoder bus as CS3; scribe Hall I²C (SIG1/SIG2) → MCB-A J5. Found: the shared SIG lines need a **buffer** on the MCB-B side (enabled only with the nozzle tool) and the θ encoder has **no CS contact** in the PRS-DCK pin-out; both to PGM-REQ/PRS-DCK as intake [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/). | R11, `calcs/revb_power_io.md` §7 |
| M4 | **v4 J5 I²C label swap** ([MCORE-97](https://plane.raybello.com/voltpak/browse/MCORE-97/), FW-MOT [MCORE-99](https://plane.raybello.com/voltpak/browse/MCORE-99/)): on Rev A the sensor SDA goes to the J5 pin labelled SCL (GPIO16 = I2C0 SDA); Rev B names the nets correctly. | R04, `calcs/i2c_hall_timing.md` |
| M5 | **One JLC order:** `ORD-009` = control board × 5 with partial PCBA on 2 + encoder splitter × 5 + ball-joint plate × 15. The duplicate draft `long-lead-order-draft.md` is retired. The 3 blank LCSC numbers are filled: J5 **C131334**, C1–C3 **C1579331**, J1–J3 **C5116483** (`calcs/v4_extract.py`). Board sizes from the gerbers: 64 × 85, 36 × 36, ≈ 20 × 8 mm. Placing it and checking the CPL preview is owner item [MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/). | R01, R13 |
| M6 | **ICD-06 M100–M128 and fault 50:** Rev B gets **VM sensing** (GPIO28 divider, trip at 80 % of nominal); new R15. NTC moves to GPIO29. | R15, `calcs/revb_power_io.md` §3, §6 |
| M7 | **Fine-stage current factor 0.4** (PRS-FST §F, FW-MOT-R18): MCB-A VM power 13.0 → **3.2 W** at 5 V (4.5 W at the Rev B 6 V setting), board heat in the drivers 0.83 W; Rev B board-A VM buck ≥ 1.5 A. Fine motor fixed to the 17HS3401 class (PRS-FST review). | R07, `calcs/motor_current.out.txt` |
| M8 | **Power budget D3** (1156 W plausible peak, "stages 60 W" DC): both boards ≤ **22.3 W** at 24 V, margin 37.7 W. | R04, R10 |
| M9 | **NEMA 11 coil data** come from the PBC call ([MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)); `motor_current.py` is re-run on receipt; caps 0.467 / 0.412 stay provisional. | R03, R07 |
| M10 | **ICD-09** (power and safety signals) is drafted later by PGM-REQ: intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/). | R04, R10 |
| M11 | Requirements to **v1.2** (R15 added). | `../01-requirements/requirements.md` |

## Concept and alternatives considered

| Option | Pros | Cons | Verdict |
|---|---|---|---|
| A. Reuse v4 board as-is for both MCB-A and MCB-B (Rev A), then a chip-down Rev B | orderable today; firmware exists; jitter-free hardware PWM; one design for both boards | 5–12 V only, no safety I/O, non-isolated USB, hand-soldered modules | **chosen** (ADR-0004) |
| B. Commercial 3-axis stepper board (e.g. TMC2209-based) | turnkey | TMC/DRV-class chopper drivers re-time edges (R05 forbids); no MT6835 closed loop; different firmware | rejected |
| C. Rev B keeping the Pico 2 module | small change from v4 | isolated USB needs the module's underside test pads (Q4); still hand assembly | fallback only |
| D. Rev B chip-down RP2350A + TB6612FNG ICs | fully JLC SMT-assembled; isolator inline; same GPIO map | new schematic/layout, first-article risk | **chosen for Rev B** |

## Chosen design

### Rev A (M0 order, M1 use) — unchanged v4
* Board: 64.00 × 85.00 mm, 2 layers, 1.6 mm, 6 × M2.5 holes at x = 3.5/33.5/59.5, y = 3.5/81.5 mm (`calcs/v4_board_facts.md`).
* Parts: Pico 2 (A1), 3 × TB6612FNG breakouts (U1–U3, ROB-14450 footprint), 5 V buck module (U4) feeding Pico VSYS through Schottky D2 (blocks USB back-feed into VM, v1.2 change), XT60 power (J7), 3 × 470 µF bulk on VM, 3 motor headers, JST-PH 8p encoder bus (J4), JST-PH 4p I²C (J5).
* GPIO map (unchanged, firmware `hw_config.h`): motors GPIO4–15 (hardware PWM on IN1/IN2), STBY GPIO18, PWMA/B GPIO19 (held high = slow decay), SPI0 SCK 2 / MOSI 3 / MISO 0, CS 20/21/22, I²C SCL 16 / SDA 17.
* MCB-A: VM = 5 V (Mean Well DDR-15G-5 from the safety-gated 24 V rail), 3 × NEMA 17 fine-stage motors, upstream EncoderBoard splitter + 3 MT6835.
* MCB-B: VM = 12 V (DDR-30G-12), X/Y NEMA 11 + θ NEMA 8, encoder splitter → 2 linear-array MT6835 + 1 θ shaft MT6835; firmware amplitude cap 0.467 (X/Y) / 0.412 (θ) until coil R is measured.
* Order: `00-program/bom/orders/ORD-009` (5 PCBs, JLC places D2 + THT connectors/caps on 2; owner fits modules; M5).

### Rev B (v1.0) — block diagram
```
24 V motion rail ─ PTC + TVS + rev. FET ─┬─ buck → VM (6 V MCB-A / 12 V MCB-B, divider variant) → 3 × TB6612FNG → J1–J3
 (safety-gated, ELC-PWR)                 └─ buck → 5 V → 3.3 V LDO → RP2350A, flash, 3 × MT6835 (J4), ADuM3160 side 2
Safety OK 24 V ─ opto ─┬─ AND(GPIO18) → STBY (all TB6612)      USB-C ─ ADuM3160 (side 1 from host VBUS) ─ RP2350 USB
                       └─ GPIO26 readback                      J5 I²C (2.2 kΩ pull-ups, PCA9615 footprint) — scribe Hall sensor
Fault out (opto, closed = healthy) ← AND(GPIO27, PGOOD_VM, PGOOD_5V)      GPIO28 ADC ← VM divider (fault 50), GPIO29 ADC ← NTC
Tool-port SPI (SCK, MOSI, MISO, CS3) ─ 74LVC125 buffer, OE = GPIO (on only with the nozzle tool, M3)
```
Same 64 × 85 mm outline and hole pattern as v4 (fits the same tray), same GPIO numbers for every v4
function, so FW-MOT builds for both revisions with only the three new pins added. Area budget 3 574 mm² of
5 440 mm² (66 %), single-side SMT, 4 layers (`calcs/revb_power_io.md` §5).

## Requirement compliance

### ELC-MCB-R01 — Baseline v4 PCB, order 2 at M0
Upstream gerber `PrecisionStepperController3X_v1.3.zip` copied with SHA-256 into `cad/v4-jlcpcb/`; KiCad
sources in `cad/v4-kicad/`; JLC BOM/CPL generated by `calcs/v4_extract.py`. Draft order for 2 assembled
boards (+3 spare PCBs, +5 encoder splitters, +15 ball-joint plates): `00-program/bom/orders/ORD-009`, status draft. Matches master
BOM LL-10. Verification I: boards received, version label "v1.3" on silkscreen.

### ELC-MCB-R02 — Board A unchanged electrically
MCB-A is a stock Rev A board, stock upstream firmware (FW-MOT-R01), VM 5 V as the upstream README
("powered by 5V–6V (2A)"). The only population differences are optional parts the upstream BOM marks
optional (C4–C6 fitted, R1/R2 = 2.2 kΩ, `calcs/i2c_hall_timing.md`) — no net changes. Verification T:
upstream test (G-code moves, closed loop at the upstream loop rate) on the fine stage.

### ELC-MCB-R03 — Board B: X, Y NEMA 11 ≤ 0.6 A, θ NEMA 8, 3 MT6835
Same hardware; three channels drive X, Y, θ. Current limit by firmware amplitude cap
`A_max = I_pk,allowed · (R + 2·R_on) / VM`: with VM 12 V and R 5.6 Ω (UNVERIFIED typical) → A_max = 0.467,
I_pk 0.85 A = 0.60 A rms per phase (`calcs/motor_current.out.txt`). Encoders: J4 → encoder splitter →
2 linear magnet-array MT6835 (PRS-CXY) + θ shaft MT6835 (PRS-T4N, through the tool connector — Q1).
Verification T: measured phase current ≤ 0.6 A rms with a current probe at the cap; encoder counts
change monotonically over 50 mm travel.

### ELC-MCB-R04 — Rev B: 24 V + buck, enable in, fault out, isolated USB, I²C header
* 24 V input + local bucks: two 4.5–36 V 3 A synchronous bucks (LMR51430 class), VM 12 V needs 1.08 A
  worst case (2.8× margin), 5 V logic ≤ 250 mA. 24 V input 0.66 A per board (`calcs/revb_power_io.md` §1).
* Enable input: 24 V opto (I_F 4.9 mA) AND GPIO18 → TB6612 STBY; hardware forces outputs off within
  ≈ 20 µs of losing the signal, independent of firmware (§2).
* Fault output: opto open-collector, closed = healthy, opens on firmware fault, PGOOD loss, or power
  loss (fail-safe) (§3). Consumer ELC-IOB 24 V input.
* Isolated USB: ADuM3160 (12 Mbps full speed, 2.5 kV), side 1 powered by host VBUS (≤ 8 mA) (§4).
* I²C header: J5 pin-out kept (GND, SDA, SCL, 3V3), 2.2 kΩ pull-ups for a 1.5 m dock run at 400 kHz
  (R ≤ 2.95 kΩ for 120 pF), PCA9615 footprint for differential I²C; 400 kHz read of X/Y/Z takes 208 µs →
  4.8 kHz ≥ 2 kHz force loop (`calcs/i2c_hall_timing.md`).
Verification T (05-verification on Rev B): 24 V input range 20–28 V, enable-off → STBY low time, fault
contact states, USB enumeration through the isolator with 500 V hipot side-to-side (not full 2.5 kV),
I²C read rate on the dock cable.

### ELC-MCB-R05 — PWM jitter ≤ 10 ns, TB6612 kept
Hardware PWM at f_sys 250 MHz: MCU edge uncertainty ≤ 1 system clock = 4.0 ns from the fractional divider
(3.0625 for 20 kHz/12 bit); software adds none (`calcs/pwm_jitter.md`). TB6612 has no internal chopper,
so outputs follow inputs; Rev B keeps TB6612FNG (LCSC C88224). Budget leaves 6 ns for driver variation,
measured in 05-verification (scope persistence over 10⁴ edges). Integer divider option (0 ns MCU term)
recommended to FW-MOT if needed.

### ELC-MCB-R06 — VM within TB6612 operating range
MCB-A 5 V, MCB-B 12 V, both ≤ 13.5 V operating max / 15 V abs. max (Toshiba TB6612FNG datasheet);
Rev A supplies are fixed-output DIN-rail DC-DCs (no user-adjustable trim to overshoot), Rev B VM set by a
fixed divider. `motor_current.py` asserts VM ≤ 13.5 V.

### ELC-MCB-R07 — Phase current ≤ motor rating, ≤ 1.2 A avg per TB6612 channel
Amplitudes from `motor_current.py`: fine NEMA 17 at the **fixed 0.4** (I_pk 0.53 A at 5 V, cap 0.912; M7), X/Y cap
0.467, θ cap 0.412. Worst-case standstill VM power 3.2 W (board A) and 13.0 W (board B). Re-run with
measured coil R on receipt (Q2). Verification T + A.

### ELC-MCB-R08 — Encoder bus, zero CRC errors in 10⁶ reads
Unchanged v4 bus: SPI0 at 8 MHz (upstream `robot.cpp`: `setup_spi(..., 8000000)`), J4 8p JST-PH (GND,
3V3, MOSI, MISO, SCK, CS1–3), encoder splitter board 36 × 36 mm. MT6835 frames carry a CRC that the
firmware checks. Mitigation if long linear-encoder cables show errors: lower SPI clock to 4 MHz (loop
budget allows; FW-MOT). Verification T on the installed cable set.

### ELC-MCB-R09 — USB-CDC host interface per ICD-06
Rev A: Pico 2 native USB full-speed CDC (upstream firmware). Rev B: RP2350A USB through ADuM3160,
USB-C receptacle. Command set owned by FW-MOT/ICD-06; no hardware dependence beyond full-speed USB.

### ELC-MCB-R10 — VM only from the safety-gated rail; no back-feed
Rev A: MCB-A/MCB-B VM come from DDR-15G-5/DDR-30G-12 whose 24 V input is the ELC-PWR safety-relay
output (STO-like), so door/e-stop removes motor power ≤ 100 ms (ELC-PWR-R04). D2 (Schottky) prevents
USB 5 V reaching VM. Rev B adds the hardware enable path (R04). Verification T together with ELC-PWR:
scope VM at the board while opening a door.

### ELC-MCB-R11 — θ motor + encoder through the tool connector
12-pin connector per ICD-02 2.4 (M3): θ motor pins 9–12 → MCB-B J3; θ MT6835 on SIG1–SIG3 + CS → MCB-B encoder bus
(CS3) through a buffer that is on only with the nozzle tool; scribe Hall I²C SIG1/SIG2 → MCB-A J5. Open: a CS contact
(proposal pin 4) and the buffer rule in ICD-02, intake [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/). Until then, Rev A bench work runs θ with a direct cable. Verification I:
ICD pin table matches the Board B harness drawing.

### ELC-MCB-R15 — VM sensing (Rev B, added at review)
47 kΩ / 10 kΩ divider + 100 nF into GPIO28 (ADC2): 4.59 mV/LSB at VM, τ 0.82 ms. Trip at 80 % of nominal for ≥ 1 ms
(9.6 V MCB-B, 4.8 V MCB-A), clear at 85 %; firmware sends `!F code=50`, opens the fault contact and holds STBY low
(`calcs/revb_power_io.md` §6). Verification T on Rev B: ramp VM down on a bench supply, check the trip voltage ±0.1 V
and the `!F` message. Rev A has no VM sense and never sends 50.

### ELC-MCB-R12 — Mechanical mounting
`cad/mcb_tray.py` (CadQuery, parametric) → `cad/mcb_tray.step` / `.stl`: PETG tray 156 × 141 × 11 mm for
both boards, 12 standoffs Ø7 × 8 mm with M2.5 heat-set inserts at the v4 hole pattern (board underside
11 mm above deck, clears ≤ 3 mm THT leads), 4 × M6 clearance holes at 125 × 125 mm on the 25 mm deck grid
(ICD-01), cable-tie slots beside the motor edge. Fits the AD5M 220 × 220 × 220 mm envelope. Same tray for
Rev B (same outline). Verification I.

### ELC-MCB-R13 — KiCad 9, JLCPCB, legal routes
Rev A sources are KiCad 9.0.2 (gerber headers); PCB/PCBA via `jlcpcb`; tray `print-ad5m`; purchased
items `cots` — every `bom.csv` row is on a route in `00-program/fab-routes.yaml` and inside its envelope
(gate_check). Rev B: KiCad 9, JLC 4-layer + SMT.

### ELC-MCB-R14 — Bring-up plan per board
Rev A owner procedure is in `00-program/bom/orders/ORD-009` ("Owner procedure after delivery") and will be
expanded into `04-build/build-plan.md` and the 05-verification test plan (power, USB, each motor, each
encoder, enable/fault on Rev B).

## Interfaces (ICD references)
* ICD-06 — G-code/M-code over USB-CDC (R09); this unit only guarantees the transport.
* ICD-02 / ICD-04 — 12-pin tool connector (2.4) for θ motor/encoder and Hall I²C (R04, R11); CS + buffer rule: intake [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/).
* ICD-01 — tray on the M6 / 25 mm deck grid (R12).
* ICD-09 (to be drafted by PGM-REQ, intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)) — 24 V motion rail, safety-OK signal (24 V, ≥ 5 mA sink capability
  per board), fault contact (opto, ≤ 30 V, ≤ 10 mA) between ELC-PWR, ELC-MCB and ELC-IOB (Q5).

## Fabrication routes and why (cheapest legal route per part)
* PCBs → `jlcpcb` ($2/5 pcs 2-layer ≤ 100 × 100 mm); the only PCB route in plan.md §5.1.
* Rev A connectors/caps/diode → JLC-placed (`jlcpcb`) because they are LCSC-stocked and THT-soldered with
  the board; modules → `cots` because JLC does not stock them (owner hand-fits, ~1 h/board UNVERIFIED).
* Rev A VM supplies → `cots` DIN-rail DC-DCs (cheaper and faster than a custom power PCB for 2 boards).
* Tray → `print-ad5m` PETG (not in the metrology loop, not hot, not wetted: plan.md §5.1 cost rule says print).
* Fasteners/inserts → `cots`.

## Risks and open questions
| # | Item | Impact | Plan |
|---|---|---|---|
| Q1 | ICD-02/04 pin budget for θ motor + encoder + Hall I²C | Rev B layout, MCB-B θ | closed: 12 pins (ICD-02 2.4); CS + buffer [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/) |
| Q2 | NEMA 11 / NEMA 8 coil R unknown | amplitude caps | PBC call [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/); re-run `motor_current.py` on receipt |
| Q3 | Rev A assembly split (JLC vs owner) | order cost/time | closed: ORD-009, partial PCBA on 2 (M5) |
| Q4 | Rev B chip-down vs Pico 2 module | Rev B effort | closed: chip-down RP2350A + isolated USB (M2, R31) |
| Q5 | No ICD for power/safety signals | Rev B enable/fault | ICD-09 by PGM-REQ, [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/) |
| R-a | Fine stage torque at the 0.4 factor (I_pk 0.53 A at 5 V) | less holding torque than the motor rating | PRS-FST decision (heat, §F); static load is 21 % of holding torque at 0.4 (PRS-FST calcs) |
| R-d | Shared tool-port SIG lines between MCB-A and MCB-B | bus contention if both drive | buffer with OE, nozzle tool only (M3) |
| R-b | TB6612 breakout clones vary in pin-out | wrong VM/VCC wiring | step 4 of owner procedure checks pin 1 |
| R-c | Rev B first-article risk (new RP2350 layout) | M5 schedule | build Rev B by S06; Rev A remains a working fallback |

UNVERIFIED values (each listed where used): motor coil resistances and ratings; JLC PCBA and shipping cost
and lead time; prices of COTS modules and DC-DCs; LCSC numbers left "TBD"; LMR51430 suitability; opto CTR
and t_off; cable capacitance; heat-set insert pilot Ø3.6 mm; 5 V logic current 250 mA; TB6612 edge
variation; RP2350 PLL jitter.
