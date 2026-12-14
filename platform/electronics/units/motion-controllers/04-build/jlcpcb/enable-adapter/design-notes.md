# EA rev A: design notes and verification

Plane: [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/) (ELC-MCB) · unit [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/) (ELC-MCB)
Brief: [PRD.md](PRD.md). Sources: `v4_board_facts.md`, the upstream v4 KiCad PCB (read directly, read-only), `revb_power_io.md` §2–3,
ICD-09 §9.3–9.4, `board_config.h`, `mcb_tray.py`, plan.md DR-10.

Coordinates in this file are the **v4 board's KiCad coordinates** (mm, x right, y down). The adapter PCB was drawn in the
same frame, so every adapter pad sits exactly on the v4 point it is quoted at.

## 1. Architecture as built

```
 24 V SAFETY-OK ─J1.1─┬─TP1           (isolated 24 V side)
                      ├─D1 SMF28CA (bidirectional TVS) ── J1.2 0 V return
                      └─D2 1N4148WS ─┬─ R1─R2─R3 (3 × 1.5 k) ─ U2 LED (LTV-217) ── J1.2
                                     └─ R4 15 k ─ D3 green LED ──────────────────── J1.2
 Pico 3V3 ─ U2 transistor ─ SAFETY_OK_LOGIC ─┬─ R5 10 k ─ GND   (R8 DNP footprint in parallel)
                                             ├─ R7 1 k ─ Pico GPIO26 (pin 31, readback)
                                             └─ U1 74LVC1G08 input A
 Pico GPIO18 (pin 24) ─ GPIO18_PRE ─┬─ R6 100 k ─ GND
                                    └─ U1 input B
 U1 output ─ STBY ─ v4 A1 pin 24 (/MotorEN → STBY of all three TB6612)
 Pico GPIO27 (pin 32) ─ R9 1 k ─ U3 LED ─ GND;  U3 transistor: J1.3 FAULT_C ─ D4 ─ C … E ─ J1.4 FAULT_E (isolated)
 All other Pico pins 1–40 ─ 1:1 ─ v4 A1 pins (GPIO26/GPIO27 do not reach the v4 board)
```

Mechanics: the bottom pin rows J2 (v4 pins 1–20, x 181.36) and J3 (v4 pins 21–40, x 163.58) are standard 1×20 male headers
inserted from below. Their plastic (2.54 mm) sits on the v4 board and their mating pins solder into A1. The Pico 2 sits
on its own 2×20 headers in a second hole pattern **shifted +2.54 mm in x** (rows at x 166.12 and 183.90).

**Why the Pico is shifted (design decision, recorded for review).** If the Pico sat directly over the v4 pin pattern
(one hole per pin, or castellations over the bottom pins), the Pico's own pad 24 (GPIO18) would lie on the adapter's
pin-24 ring (STBY). Solder or contact there bypasses the AND gate, a single fault that enables the motors, which EA-R03
forbids. With the shift, the two hole sets interleave (1.69 mm ring to ring) and there is 2.54 mm of air under the Pico.
Cost: the Pico and its USB connector move 2.54 mm towards the TB6612 breakouts. They still clear them by 2.2 mm, and the
USB plug stays reachable at the v4 board edge.

Outline (30.5 × 58.9 mm, notched): main body x 161.4–185.9, y 64.4–123.3, plus a left **wing** x 155.4–161.4,
y 82.6–123.3 that holds the isolated circuit and J1. The wing hangs over v4 parts no taller than 1.2 mm (v4 D2, the DNP
D1 pads, the H4 screw head). The notch clears J5 (I²C) and its plug. The **top strip** (y 64.4–72.1, outside the Pico)
carries the gate, the pull-downs and test points TP2–TP5.

## 2. Requirement verification

| ID | Requirement (short) | Verification | Result |
|---|---|---|---|
| EA-R01 | Pins 1–40 pass 1:1 except pin 24; 8 GND pins tied and stitched | Netlist check against `kicad/expected.net` (`NETLIST MATCHES: 46 nets, 129 pins`); DRC schematic parity 0. Each pass-through pin is a 2.54 mm hop (Pico row ↔ v4 row) on B.Cu. All 8 GND pairs are tied by direct tracks and to GND pours on both layers (solid pad connection). Pins 31/32 stay on the adapter (EA-R06/R07); J3.11/J3.12 are no-connect. | PASS |
| EA-R02 | STBY = AND(GPIO18, SAFETY_OK_LOGIC), 74LVC1G08 from Pico 3V3, 100 nF at the gate | Schematic: U1 SN74LVC1G08DBVR (SOT-23-5), VCC = Pico pin 36 +3V3, C1 100 nF 0805 next to the VCC pin (1.8 mm, direct track); U1.4 → v4 A1 pin 24 only | PASS |
| EA-R03 | 100 k pull-down on GPIO18, 10 k on SAFETY_OK_LOGIC, no single fault enables the motors | R6 100 k, R5 10 k. Single-fault table, §4. **See open question Q1** (RP2350 erratum E9 against the 100 k value). | PASS (Q1) |
| EA-R04 | 20–28 V input, ≥3.5 mA @20 V, ≤8 mA @28 V, R ≤50 % power, CTR end-of-life ≥0.8×3V3 | Calc §3.1: 3.90–5.95 mA; 43 % R power; ≥2.8 V logic high at EOL CTR with 5.9× drive margin | PASS |
| EA-R05 | Reverse polarity + TVS; −28 V / +30 V continuous | D2 1N4148WS (V_R 100 V) blocks reverse; D1 SMF28CA bidirectional (V_RWM 28 V, V_BR ≥31.1 V) does not conduct at ±30 V. Calc §3.2. | PASS (analysis) |
| EA-R06 | SAFETY_OK_LOGIC → GPIO26 via 1 k; GPIO26 not passed to v4 | R7 1 k to Pico pin 31; J3.11 (v4 pin 31) unconnected; v4 facts: GPIO26 "not connected" | PASS |
| EA-R07 | GPIO27 → 1 k → second opto; isolated OC, closed = healthy, ≤30 V ≤10 mA | R9 1 k → U3 LTV-217 (BV_CEO 80 V, I_C max 50 mA) → J1.3/J1.4. Added D4 (reverse-loom protection, §5). **Open question Q2** on IOB input current. | PASS (Q2) |
| EA-R08 | SAFETY-OK fall → STBY low ≤100 µs worst case | Calc §3.3: ≈ 92 µs at 70 °C from datasheet typical curves (thin margin). Bench test T-EA-03; R8 DNP footprint (4.7 k) gives ≈ 40 µs if needed. | PASS (analysis, bench test pending) |
| EA-R09 | Optional green status LED on 24 V side, must not keep the opto on | **Fitted.** D3 + R4 15 k in their own branch after D2, in parallel with the opto LED string. A shorted D3 only raises the branch current to ≤1.8 mA and cannot supply U2 when 24 V is absent; it adds no part to the safety path. | PASS |
| EA-R10 | Test points: 24 V in, SAFETY_OK_LOGIC, STBY, GPIO18 pre-gate, GND | TP1 24V_IN, TP6 0V_24 (24 V return), TP2 SOK_LOGIC, TP3 STBY, TP4 GPIO18, TP5 GND. All on exposed copper (wing and top strip), not under the Pico. | PASS |
| EA-R11 | Locking 4-pin ≥30 V/1 A, polarised, fixed pinout | J1 JST B4B-XH-A (250 V, 3 A, friction lock, polarised): 1 SAFETY_OK+, 2 SAFETY_OK−, 3 FAULT_C, 4 FAULT_E | PASS |
| EA-R12 | Wiring table | [wiring.md](wiring.md) | PASS |
| EA-R13 | Two 1×20 male rows at 17.78 mm into v4 A1; Pico 2 on top, pin 1 as v4 | J2/J3 pads equal v4 A1 pads to 0.01 mm (`v4_board_facts.md`, upstream PCB). Pico pin 1 bottom-right next to USB, same as the v4 silkscreen; Pico shifted 2.54 mm (§1). | PASS |
| EA-R14 | Small; no collision with v4 parts/plugs; USB reachable; no overhang | `cad/build_ea_on_v4.py`: **0 mm³ interference** against every v4 part, with U4 as a 4 mm envelope. Adapter inside the v4 outline (x 155.4–185.9 vs 154.78–218.78; y 64.4–123.3 vs 39.1–124.1). TB6612 breakout 2.06 mm away; J5 0.66 mm (x), 0.9 mm (y); U4 courtyard 0.7 mm; H5 screw head (Ø4.5) 0.1 mm outside the edge at x 185.9. Pico USB at the v4 edge (as upstream). | PASS |
| EA-R15 | ≤25 mm total height; nothing below touches v4 | Adapter bottom +2.54, Pico top +10.4, J1 top +11.1 mm above v4 (mated XH plug ≈ +14 mm). Below the adapter: header plastic only; J1 THT tails 0.7 mm above v4; Pico tails trimmed flush (build note). | PASS |
| EA-R16 | Two retention points or justify none | **None.** The 40 header pins, soldered at both boards, carry the load: XH un-mating force ≤ ~20 N, spread over 40 joints (< 0.5 N per joint) with a 48 mm baseline. Cable strain relief belongs at the tray tie slots (`mcb_tray.py`). Bench test T-EA-05 (pull 20 N on the loom). | PASS (justified) |
| EA-R17 | JLC 2-layer 1.6 mm FR4, 1 oz, HASL-LF, green/white; ≥0.15/0.15, via drill ≥0.3; DRC with JLC rules | Custom rules in `kicad/enable_adapter.kicad_dru`: track ≥0.15, clearance ≥0.15, hole ≥0.3, annular ≥0.13, edge ≥0.3, hole-to-hole ≥0.5. Smallest used: 0.25 tracks, 0.6/0.3 vias. `reports/drc.rpt`: **0 errors**, 0 unconnected, 0 parity; 35 warnings, all silk/library cosmetics (§7). | PASS |
| EA-R18 | SMD from JLC library with LCSC, basic preferred, extended justified, ≥0805, THT owner | §6. 11 SMD lines; 1 extended (74LVC1G08: JLC has no basic single AND gate). Passives, LED and optos 0805/SOP; SOT-23-5 and SOD-323 for semis. THT and Pico marked owner in `fab/enable_adapter_bom_full.csv`. | PASS |
| EA-R19 | ≥1.0 mm creepage across each opto; body gap clear of copper and silk | Opto pad-to-pad 4.75 mm (SOP-4 footprint). DRC rules `EA_R19_*` enforce ≥1.0 mm between ISO_24V / ISO_FAULT nets and all logic copper on every layer; DRC passes. Pour keep-out over the isolated wing from the opto pad rows down (y ≥ 85.25). No copper in either body gap (y 85.1–89.9): logic vias moved to the pad ends. Footprint silk only on the body outline. | PASS |
| EA-R20 | Silk: "MCore EA rev A · MCORE-101", pin names, "24 V SELV", pin-1 marks, date code | Bottom silk: "MCore EA rev A / MCORE-101", "2026-12-14", "J1: 24V SELV", J1 pin list, +24/0V/FC/FE at the J1 pins. Top: "EA rev A", pin-1 marks from the footprints (Pico square pad + silk notch, J1, J2/J3). The full title is on the bottom: the top wing (6 mm) cannot hold it at JLC's 0.8 mm minimum text height. | PASS (bottom) |

## 3. Calculations

### 3.1 EA-R04: SAFETY-OK input current and logic level
Values: D2 1N4148WS V_F 0.50–0.86 V at 1–10 mA (1N4148 family: 0.715 V max @1 mA, 0.855 V max @10 mA);
U2 LTV-217 LED V_F 1.0 min (curve Fig. 3, 5 mA, 100 °C) to 1.4 V max (datasheet, 20 mA);
R1+R2+R3 = 3 × 1.5 kΩ ±1 % = 4.455–4.545 kΩ. Datasheet: [LTV-217 (Lite-On DS70-2009-0016)](https://pcbparts.dev/mcp/datasheet/C115450).

| Case | Formula | Result | Limit |
|---|---|---|---|
| I_F min @ 20 V | (20 − 0.86 − 1.4) / 4.545 k | **3.90 mA** | ≥ 3.5 mA ✓ |
| I_F max @ 28 V | (28 − 0.50 − 1.0) / 4.455 k | **5.95 mA** | ≤ 8 mA ✓ (LED abs. max 50 mA) |
| P per resistor @ 28 V | 5.95² × 1.515 k | **53.6 mW** = 43 % of 125 mW (0805) | ≤ 50 % ✓ |
| Status LED branch (R4 15 k, D3 V_F 2.6–3.1 V) | (20 − 0.86 − 3.1)/15.15 k … (28 − 0.5 − 2.6)/14.85 k | 1.06–1.68 mA; R4 42.6 mW = 34 % | ✓ |
| Total input current | 3.90+1.06 … 5.95+1.68 | **5.0–7.6 mA** per board | see Q3 |

Logic high. Load on SAFETY_OK_LOGIC: R5 10 kΩ, plus µA for the gate input and the GPIO26 input through R7. At most
I_C,need = 3.3 V / 10 kΩ = 0.33 mA. Minimum available collector current, worst case:
CTR (rank B, datasheet min) 130 % × 0.85 (CTR at 3.9 mA vs 5 mA, Fig. 12) × 0.9 (70 °C, Fig. 14) × **0.5 (end-of-life
LED degradation allowance)** = **49.7 %** → I_C ≥ 0.497 × 3.90 mA = **1.94 mA = 5.9 × the need**. The transistor
saturates: V_CE(sat) ≤ 0.4 V (datasheet, at a heavier I_C 2.4 mA). With the Pico 3V3 at its 3.2 V low end,
SAFETY_OK_LOGIC ≥ 3.2 − 0.4 = **2.8 V ≥ 0.8 × 3.3 V = 2.64 V** ✓, and above the 74LVC1G08 V_IH of 2.0 V.
Off state: I_CEO ≤ 100 nA (25 °C), about 1 µA at 85 °C (Fig. 11) → ≤ 10 mV across 10 kΩ ≪ V_IL 0.8 V ✓.

### 3.2 EA-R05: input protection
* −28 V continuous: D2 reverse-biased (V_RRM 100 V), I_R ≤ 1 µA. The opto LED never sees reverse voltage beyond D2
  leakage (LED V_R max 6 V). D1 is bidirectional, so a reversed loom does not forward-bias it. ✓
* +30 V continuous: D1 V_BR min 31.1 V (some makers 34.4 V) > 30 V, so no conduction; leakage ≤ 1 µA at V_RWM 28 V.
  I_F at 30 V = (30 − 0.5 − 1.0)/4.455 k = 6.4 mA; resistors 61 mW (49 %). ✓
* Surge: D1 200 W (10/1000 µs), clamps ≤ 45.4 V. D2, R1–R3 and the opto LED (I_F ≤ 9 mA at clamp) survive.
* The fault output has no TVS: it is a passive contact to the IOB input, which carries the line protection.

### 3.3 EA-R08: SAFETY-OK falling → STBY low
Chain: input discharge → U2 LED current to zero → phototransistor turn-off (emitter-follower into 10 kΩ) → U1 input
falls below V_IL → U1 output low.

| Stage | Basis | Worst case |
|---|---|---|
| Input node discharge after the relay contact opens | Cable + D1 capacitance (≤ 1 nF assumed incl. 3 m loom) into the 4.5 kΩ string; LED current falls below the switching threshold within ~1 τ | ≤ 5 µs |
| U2 t_off at R_L = 10 kΩ | LTV-217 Fig. 15: t_off ≈ 50 µs at R_L 10 kΩ, V_CC 5 V, I_F 16 mA, 25 °C (typical curve, read ±20 % → 60 µs). Fig. 16: t_off rises ×1.45 from 25 to 70 °C. Our I_F ≤ 6 mA saturates less than the 16 mA test, so storage time is shorter (conservative). | 60 × 1.45 = **87 µs** |
| U1 74LVC1G08 t_pd | TI SN74LVC1G08 datasheet, 3.3 V | < 0.01 µs |
| **Total** | | **≈ 92 µs ≤ 100 µs** |

Margin is thin and rests on typical curves (Lite-On gives no maximum t_off at 10 kΩ), hence:
* **T-EA-03 (bench, before M1 use):** step SAFETY-OK 24 → 0 V with a relay; scope TP1 and TP3; pass if ≤ 100 µs at
  room temperature and ≤ 70 µs (×1.45 headroom for 70 °C).
* **Fallback in the layout:** R8 (DNP 0805 in parallel with R5). With 4.7 kΩ fitted (R_L = 3.2 kΩ): t_off ≈ 35–40 µs
  (Fig. 15), and the needed I_C of 1.03 mA stays under the 1.94 mA end-of-life minimum. Fitting R8 changes the EA-R03
  "10 kΩ" value, so it needs the reviewer's OK (Q4).
* The safety relays also remove the 24 V motor supply within 100 ms (ELC-PWR, ICD-09 §9.2). This channel is the
  second, faster one.

### 3.4 EA-R19: creepage and clearance
* Opto: SOP-4 footprint pads at x ±3.19 mm, pad length 1.63 mm → inner edges 4.75 mm apart across each body ✓.
  Isolation 3.75 kV_rms (datasheet).
* PCB: ISO_24V (SOK_*, string nodes) and ISO_FAULT (FAULT_*, D4 node) net classes, with custom DRC clearance ≥ 1.0 mm
  to every other net class. Smallest actual: FAULT_C trunk (x 161.45, 0.3 mm wide) to the J3 pads (edge x 162.73)
  = 1.13 mm; U2 24 V pads to logic vias 3.3 mm. Between the two isolated domains (both SELV ≤ 30 V): ≥ 0.27 mm; J1 pin 2
  to pin 3 is 0.8 mm (connector pitch). Neither domain is referenced to the Pico.
* SELV ≤ 30 V DC (DR-10): IEC 62368-1 basic insulation for ≤ 30 V needs well under 1 mm, so 1.0 mm is a conservative
  layout margin.

## 4. Single-fault analysis (STBY must not go high unless GPIO18 is high **and** 24 V SAFETY-OK is present)

| Fault | Effect on STBY |
|---|---|
| 24 V absent, loom unplugged, J1.1 or J1.2 open | No LED current → U2 off → R5 pulls SAFETY_OK_LOGIC low → STBY low ✓ |
| R1/R2/R3, D2 or U2 LED open | Same as above ✓ |
| One of R1–R3 shorted | I_F rises to 9 mA max at 28 V; still a correct "on" only while 24 V is present ✓ |
| D3 or R4 shorted / open | Indicator branch only; cannot feed U2 (separate branch, D3 in series with R4) ✓ |
| D1 shorted | Shorts SAFETY-OK (source current limit / fuse in ELC-PWR) → no LED current → STBY low ✓ |
| U2 transistor open | SAFETY_OK_LOGIC low → STBY low ✓ |
| U2 transistor shorted C–E | SAFETY_OK_LOGIC stuck high: the hardware channel is lost and STBY follows GPIO18 only. **Detected** by firmware: GPIO26 reads high while the SAFETY-OK state (from IOB / ICD-06) is "stop" → firmware drops GPIO18 and reports a fault. The upstream channel (ELC-PWR removes motor power) still stops the motion. A single fault does not enable motion on its own; it removes one of two channels (category-style redundancy). |
| R5 open | SAFETY_OK_LOGIC floats when U2 is off; the 74LVC input leakage keeps it near its last state. **Detected** at power-up self-test (GPIO26 must read low with 24 V off). R8 footprint can carry a second pull-down if wanted. |
| Pico unpowered | U1 has no supply → output low; the TB6612 STBY input (internal pull-down) holds the driver in standby ✓ |
| Pico in reset / unflashed | GPIO18 input with R6 100 k pull-down → STBY low ✓ (see Q1, erratum E9) |
| R6 open | GPIO18 floats only while the Pico is not driving it (reset/boot); the RP2350 pad default pull-down holds it low (see Q1) |
| U1 output stuck high (gate failure) | Motors enabled by firmware alone. Detected only by a bench/maintenance test (T-EA-02: drop SAFETY-OK with GPIO18 high, check TP3 low). Upstream motor power removal remains. |
| Solder bridge GPIO18 ↔ STBY | Prevented by design: separate hole sets (§1), ≥ 0.84 mm copper gap, solder mask. |

## 5. Part choices

| Ref | Part | LCSC | Library | Why |
|---|---|---|---|---|
| U1 | TI SN74LVC1G08DBVR, SOT-23-5 | C7666 | **extended** | PRD-specified single AND gate; JLC has no basic 1G08. TI original (204 k stock) over clones. |
| U2, U3 | Lite-On LTV-217-B-G, SOP-4 1.27 mm | C115450 | basic | PRD "PC817/EL357 class"; rank B CTR 130–260 % gives a defined minimum; basic part; 2.32 mm max height |
| D1 | SMF28CA (hongjiacheng), SOD-123FL | C19077517 | preferred | Bidirectional (reverse-tolerant) 28 V TVS; PRD "SMAJ28A class". The 200 W SOD-123FL fits the 6 mm wing (SMA does not). |
| D2, D4 | 1N4148WS, SOD-323 | C2128 | basic | 100 V reverse blocking, small |
| D3 | KENTO KT-0805G green | C2297 | basic | Only basic green 0805 |
| R1–R3 | 1.5 kΩ 1 % 0805 | C4310 | basic | Three in series meets the 50 % power derating with basic 0805 parts (no basic 1206/2010 of the right value) and tolerates one short |
| R4 | 15 kΩ 1 % 0805 | C17475 | basic | Status LED ≈ 1–1.7 mA |
| R5 | 10 kΩ 1 % 0805 | C17414 | basic | EA-R03 |
| R6 | 100 kΩ 1 % 0805 | C149504 | basic | EA-R03 (Q1) |
| R7, R9 | 1 kΩ 1 % 0805 | C17513 | basic | EA-R06/R07 |
| R8 | DNP (4.7 kΩ C17673 basic if fitted) | — | — | t_off fallback, §3.3 |
| C1 | 100 nF 50 V X7R 0805 | C49678 | basic | EA-R02 |
| J1 | JST B4B-XH-A | C144395 | owner (THT) | EA-R11 default |
| J2, J3 (+2 for the Pico) | 1×20 2.54 mm male, 2.5 mm plastic, 3/6 mm pins (XUNPU PH2.54-01-20PZD) | C7501591 | owner | standard Pico pitch |
| A1 | Raspberry Pi Pico 2 (SC1631) | — | owner | as v4 |
| TP1–TP6 | copper pads Ø1.0 / Ø1.5 mm | — | — | no part |

D4 (added, not in the PRD) blocks a reversed FAULT loom (U3 BV_ECO is only 7 V). Closed-state voltage at the IOB input
is V_CE(sat) + V_F ≈ 0.4 + 0.7 = 1.1 V, still a clear "closed" for a 24 V input.

## 6. JLC rotations and manufacturing notes
* CPL rotations add the community offsets used by kicad-jlcpcb-tools: SOT-23* +180°, SOP-* +270°. **Check every
  polarised part (U1, U2, U3, D1–D4) in JLC's CPL preview before paying**: pin 1 of U1 and U2/U3 (opto anode), cathode
  bars of D2/D4/D3. I could not open JLC's preview from here.
* Gerbers: `--subtract-soldermask`, drill Excellon mm, Protel extensions, job file included. Board 30.5 × 58.9 mm,
  non-rectangular (notch for J5); "JLC order number" placement left to JLC (no dedicated text).
* Assembly order for the owner: (1) J2/J3 into the adapter from below, plastic under the board, solder on top, trim the
  tails flush or ≤1 mm (they sit under the Pico, 2.5 mm air). (2) Pico 2 headers: short side into the adapter, solder,
  trim the tails under the adapter flush. (3) J1. (4) Solder J2/J3 mating pins into v4 A1 from the v4 bottom side, with
  the header plastic resting on the v4. Use 2.5 mm plastic headers only: taller plastic changes every height.

## 7. Remaining DRC/ERC warnings (none are errors)
* ERC: 0 violations (`reports/erc.rpt`).
* DRC (`reports/drc.rpt`): 27 silk_over_copper, 2 silk_overlap, 3 silk_edge_clearance (mostly the raised Pico outline
  drawn over adapter pads; JLC clips silk on pads), 3 lib_footprint_mismatch (J2/J3 bottom-side instances and the
  project Pico footprint differ from library copies by placement data only).
* Custom rules: `EA_stacked_parts_courtyard` ignores courtyard overlap for A1, J2, J3 only, which by design sit on
  other planes (Pico 2.54 mm above, headers below).
* The upstream v4 KiCad files are only read. `cad/build_ea_on_v4.py` exports them to a temp folder.

## 8. Tests for the bench (after JLC delivery; owner action)
| ID | Test | Pass |
|---|---|---|
| T-EA-01 | Continuity: each Pico pin ↔ v4 A1 pin (1–40) except 24/31/32; 24 isolated from STBY | as netlist |
| T-EA-02 | Truth table at TP2/TP4 → TP3 (4 states, 20 V and 28 V) | STBY high only for (1,1) |
| T-EA-03 | SAFETY-OK fall → TP3 low time (§3.3) | ≤ 100 µs (≤ 70 µs at 25 °C) |
| T-EA-04 | Input current at 20/24/28 V; reverse 28 V for 1 min | 3.5–8 mA; no damage |
| T-EA-05 | 20 N pull on the J1 loom, 10 cycles | no joint damage |
| T-EA-06 | FAULT: GPIO27 high → J1.3–J1.4 closed into the real IOB input | IOB reads "healthy" (Q2) |
| T-EA-07 | Isolation: J1.1/J1.2 to GND, J1.3/J1.4 to GND, 500 V DC megger | > 100 MΩ |

## 9. Open questions (need a reviewer decision; none block the order of 5 boards)
* **Q1. RP2350 erratum E9 vs the 100 kΩ GPIO18 pull-down (EA-R03).** On RP2350 A2 silicon (Pico 2), a Bank-0 pad with
  its input buffer enabled can latch near 2.2 V when pulled low only by a weak external pull-down. The Raspberry Pi
  guidance is ≤ 8.2 kΩ. 2.2 V is above the 74LVC1G08 V_IH (2.0 V). So with SAFETY-OK present and the Pico in a state
  where GPIO18 is an input, STBY could go high. This concerns the "Pico in reset/unflashed" default only; the
  SAFETY-OK hardware stop is unaffected. **Recommendation:** fit R6 = 4.7 kΩ (basic C17673; GPIO18 then sources
  0.7 mA when high), or confirm the Pico 2 lots are A4 stepping, where E9 is fixed. Kept at 100 kΩ per the PRD until
  decided. One BOM line changes.
* **Q2. FAULT output current vs the IOB input (EA-R07, ICD-09 §9.4).** With R9 = 1 kΩ (I_F ≈ 1.4–1.9 mA), U3 sinks
  ≥ 0.56 mA at end of life (≈ 3.7 mA typical). IEC 61131-2 type 1/3 24 V inputs need 2–15 mA "on". If the ELC-IOB input
  draws more than ~0.5 mA, R9 should drop to 330 Ω (I_F ≈ 5.5 mA, GPIO27 at 8 mA drive), which raises the EOL sink
  to ≥ 2.5 mA. Needs the ELC-IOB input spec (ELC-IOB-R05).
* **Q3. SAFETY-OK source loading (ICD-09 §9.3).** Each adapter draws 5.0–7.6 mA over 20–28 V (opto string plus status
  LED), against the ICD's nominal 4.9 mA. ELC-PWR should size the SAFETY-OK contact for ≥ 8 mA per consumer
  (≥ 32 mA for 4 consumers). Cross-unit item: Plane intake for PGM-REQ / ELC-PWR.
* **Q4. R8 fallback** (§3.3) if T-EA-03 fails. Fitting R8 changes the EA-R03 pull-down value from 10 kΩ to 3.2 kΩ
  effective; needs the reviewer's OK.
* **Q5. Pico shift.** The Pico sits 2.54 mm off the v4 A1 position (§1). Confirm the USB cable route in the tray: the
  plug stays at the v4 edge, 2.2 mm from the TB6612 breakout.
* **Q6. U4 height.** The 5 V buck module (U4) has no 3D model upstream. Fit was checked with a 4.0 mm envelope; the
  adapter strip is 0.7 mm from its courtyard in plan, so only a module wider than its footprint could touch.
* **Q7. Firmware (PRD §9, not done here):** a Rev A + adapter variant must drive GPIO27 high when healthy, read GPIO26,
  and run the R5/U2 plausibility checks of §4.
