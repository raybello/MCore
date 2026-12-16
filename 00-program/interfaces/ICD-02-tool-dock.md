# ICD-02 · Tool ↔ PRS dock / tool rack

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Dock: PRS-DCK (MCORE-27). Rack cradles: ARM-RCK (MCORE-35). Tools: PRS-T1S, PRS-T2P, PRS-T3D, PRS-T4N |
| Satisfies | DR-01, DR-02, DR-03, DR-10; PRS-DCK-R01…R07 (and the PRS-DCK unit's R08–R15); PRS-T1S-R04, R09; PRS-T2P-R04, R05; PRS-T3D-R05; PRS-T4N-R04…R06; ARM-RCK-R01 |
| Related | ICD-04: every docking tool also carries the arm tool-changer plate |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` sections C2, C3, C4 |

## 2. Definition

Frames. **Fz** = the PRS station axes of ICD-08 8.1 (origin on the optical axis OA, +X right, +Y back, away from the
operator), z above the focal plane H_w. **C** = ball-circle centre = Fz (0, −60, +40): the dock sits 60 mm in front
of the axis with its ball-centre plane at H_w + 40 (PRS-DCK design, PR #28). "rel (a, b)" = Fz X, Y relative to C.
**Fd** (dock frame) = origin C, Z up, X and Y **rotated 180° about Z** from Fz (Fd +X = deck −X, Fd +Y = deck −Y).
Ball angles below are in Fd.

### 2.1 Coupling geometry (Maxwell 3-vee)
| Item | Value | Source |
|---|---|---|
| Tool balls | 3 × Ø6.000 mm, grade ≤ G10, Si₃N₄ or 52100 | PRS-DCK-R01 |
| Ball circle | Ø40.0 mm, balls at 90°, 210° and 330° in Fd (270°, 30°, 150° in Fz): ball 1 at rel (0, −20), ball 2 at rel (17.3, +10), ball 3 at rel (−17.3, +10). Chord 34.64 mm | C2; PRS-DCK design 2 |
| Dock vees | each vee = 2 hardened ISO 8734 Ø4 m6 pins, parallel, axes radial to the ball circle (r 16…26 mm), centre spacing **7.07 mm** (3.07 mm gap) | PRS-DCK-R01; C2 (45° contact angle) |
| Ball centre height | 3.54 mm above the plane of the pin centres; ball-centre plane at **H_w + 40.000** | C2; PRS-DCK design 2 |
| Seat direction | tool lowered **vertically onto** the dock (balls down, vees up), so gravity adds to the preload; side slide-in also available ([MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/), PRS-DCK PR #65): descend to Fz×−34, slide +X 34 mm with 4.5 mm lift, drop 4.5 mm | PRS-DCK design |
| Tool ball plate | **standard on every docking tool: 56 × 56 × ≥ 6 mm**, centred on C, carrying the 3 balls, the magnet target (§2.2), the 12-pad field, the port bosses and (probe only) the 20-pad field | PRS-DCK Q5, decided 2026-12-14 ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) review) |
| Capture (lead-in) | **6 lead-in posts** on the dock (front pair, sides, back pair) whose inner faces stand 0.5 mm off the ball-plate edges, straight to H_w + 41.5, 45° × 3 mm chamfer to H_w + 44.5. Capture ±1.5 mm, ±2° before any ball touches a pin (DR-03; worst plate-edge offset 1.78 mm). A per-ball lead-in cone captured only 0.82 mm and is not used | PRS-DCK-R06; PRS-DCK design 2, calcs A, I |
| Tool lower body | the part of a tool below the ball plate that goes down through the dock opening is **≤ 16 mm wide** (opening \|x\| ≤ 9 mm from rel y +5 to the bar's back edge) | PRS-DCK Q8 |
| Material (dock) | milled 6061 bar on the bridge column front faces (ICD-08 8.7), pins pressed (DR-01: metrology loop metal only) | PRS-DCK-R01 |

```
 Dock, top view in Fz (deck axes). C = (0, −60); OA = (0, 0) is 60 mm behind C.

                     +Y (back)   OA ◯ (0, 0)
                       ▲          │  opening |x| ≤ 9 (tool lower body ≤ 16 wide)
          ball 3 ●     │     ● ball 2        rel (∓17.3, +10)
                ═╲═    │    ═╱═
   12-pad ▭▭▭▭▭▭       ⊙ C (N52 Ø12×2 target)    ◦ U1 rel (21, −3)
   rel (−18, −3)       │      ▯ 20-pad rel (12, −12)  ◦ U2 rel (21, −11)
                      ═║═
                       ● ball 1   rel (0, −20)
   ─ front (operator, arm, paddle +Y) ── ICD-04 tool plate centre at rel (0, −60) = Fz (0, −120), §2.10 ─►
```
The vee axes all intersect at C. This makes the coupling thermally centred: uniform expansion moves no point at
C. The tool working point is referenced to Fd (§2.6).

### 2.2 Preload, capture and release
| Item | Value | Source |
|---|---|---|
| Preload rule | magnet pull − constant spring and seal forces ≥ 3 × (tool weight + max process force) | PRS-DCK-R03 (interpretation accepted at the PRS-DCK review, Q3, no ADR: R03 target unchanged) |
| Constant forces | 12-pin spring pins 3.6 N; 20-pin 6.0 N (probe only); port seals 1.6 N | PRS-DCK calcs D, J |
| Required pull | scribe 9.1, probe **23.4**, dispense 20.1, nozzle 22.8 N; the 25 N release limit allows ≤ 27.75 N | PRS-DCK calcs D |
| Specified preload | **25.6 ± 1.5 N** magnet pull at the seated gap: N52 Ø12.7 × 6.35 mm on the dock (top face H_w + 38.914) against an **N52 Ø12 × 2 mm disc on the tool, S face down**, flush with the ball-plate underside, 0.55 mm face gap. Set by shims under the magnet cup and checked by force gauge (±1.5 N = ±126 µm of shim) | PRS-DCK design 2, calcs C; replaces 20 ± 2 N and the steel target |
| Release force (arm) | straight lift ≤ **24.4 N** ≤ 25 N worst case; **22.9 N** after a 3° wrist rock about the ball 2–3 line (0.17 N·m at the wrist). The rock is the default release | PRS-DCK-R03; calcs E; ARM-INT design 4.4 (PR #34) |
| Seated detection | TMAG5273 Hall on the dock (EMPTY / SEATED / NOT SEATED) **plus the mandatory WP check after every docking** (catches ≥ 7.5 µm); together they meet the 50 µm mis-seat rule | PRS-DCK-R05; PRS-DCK Q4 |
| Repeatability | working point re-seat ≤ 1 µm (3σ, 100 swaps) | PRS-DCK-R02 |
| Temperature | −0.06 N/°C on the pull | PRS-DCK calcs C |

The ball reactions stay ≥ 1.7 N for every tool; each tool's process force can rise 3.0× (probe, with the UNVERIFIED
0.10 N per needle) to 16.9× (scribe) before a ball unloads (PRS-DCK calcs D).

### 2.3 Tool envelope
| Item | Value | Source |
|---|---|---|
| Mass | ≤ 250 g including the ICD-04 tool plate and its 60 mm bracket (§2.10, ≈ +10 g) | PRS-DCK-R07, PRS-T4N-R05; ARM-INT design 4.4 |
| Plan envelope | ball plate 56 × 56 at C; tool body ≤ 80 × 80 mm around C at dock level, plus the ICD-04 plate bracket toward −Y (§2.10) and the working arm that reaches under the objective | PRS-DCK design; ARM-INT design 4.4 |
| Dock clearance | with the tool seated, **no tool part may intersect a dock part** except the intended spring-pin compression (12-pin 0.70 mm, 20-pin on probe pads only). Checked on the committed STEPs with `python3 tools/render.py gif <PRS-DCK step> <tool step> --exclude "PRS-DCK:ref_*" --move "<TOOL>:*" --axis z --range 30 0 --collide --collide-min 1`, docked pose and the last 30 mm of the descent | [MCORE-128](https://plane.raybello.com/voltpak/browse/MCORE-128/); open item 02-6 |
| Under-objective clearance | tool parts under the objective lie between the wafer plane + 1.0 mm and the objective front − 2.0 mm, except the last ≥ 5 mm of a stylus, needle or dispense needle, which is vertical | PRS-T1S-R04, PRS-OPT-R08; WD ≥ 33 mm, PRS-OPT-R01 |
| Retract | every tool clears the wafer by ≥ 3 mm with the fine stage at Z retract | PRS-FST-R01 |
| Paddle corridor under the dock | the dock bar underside is at H_w + 22.7; the ARM-WEE paddle neck stays ≤ H_w + 20.7 for Fz y −100…−25 (ICD-03 §3.2) | PRS-DCK design R09 |

```
 Side view at the optical axis (not to scale)
            ┌───────┐  objective (front ≥ 25 mm above wafer, PRS-OPT-R08)
            │       │
            └───┬───┘  ── objective front ─────────────────────────────
                │      ↕ ≥ 2 mm
  dock ▓▓▓▓═════╪═══════════╗   tool arm (horizontal, below objective)
  (bar on the   │ optical   ║   last ≥ 5 mm vertical, tip ≤ 0.3 mm from axis
  column faces) │ axis      ▼
  ──────────────┴────────── wafer surface (focal plane) ───────────────
                     ↕ fine stage Z: focus + touchdown + 3 mm retract
```

### 2.4 Electrical connectors
**12-pin tool connector (PRS-DCK-R04, owner decision 10):** 2 × 6 spring-pin strip, 2.54 mm pitch, centred at
rel (−18, −3), long axis X; ≤ 0.30 N per pin at 0.7 mm working compression, ≥ 100 k cycles, ≥ 1 A on +24 V and GND
(part chosen in PRS-DCK 04-build against this spec; UNVERIFIED until the datasheet is checked). The spring pins are on
the dock, flat gold pads on the tool (flush pad PCB); the pins are axially compliant, so they add no constraint
(DR-02). They touch in the last 0.7 mm; the tool rails are switched on only on SEATED (§2.9). The same pin numbers
apply on the arm changer (ICD-04 §4.4).

| Pin | Signal | Level / limit | Notes |
|---|---|---|---|
| 1 | +24V | ≤ 1.0 A, fused on the source board | DR-10: 24 V max outside the power enclosure; ICD-09 §9.2 |
| 2 | GND | return for 1 and 3 | **long pin: make first, break last** |
| 3 | +5V | ≤ 0.2 A | tool logic, sensor supply; 3.3 V for sensors is made in the tool |
| 4 | **θ_CS** | 3.3 V logic, from MCB-B through the tool-port buffer | **θ MT6835 chip select (nozzle only)**; no connection in the other tools. Standard-length pin ([MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/); was a second GND in the PRS-DCK design) |
| 5 | ID | analog resistor ID, §2.7 (or 1-Wire) | make after GND |
| 6 | SIG1 | 3.3 V logic | scribe: I²C SDA (TMAG5273) to MCB-A · nozzle: θ SPI SCK from MCB-B |
| 7 | SIG2 | 3.3 V logic | scribe: I²C SCL to MCB-A · nozzle: θ SPI MOSI from MCB-B |
| 8 | SIG3 | 3.3 V logic, always tool → board | scribe: Hall INT · nozzle: θ SPI MISO |
| 9–12 | MOT_A+, MOT_A−, MOT_B+, MOT_B− | ≤ 0.6 A per phase (NEMA 8, ELC-MCB-R03) | nozzle θ motor to MCB-B; no connection in the other tools |

**Shared SIG lines: buffer rule (binding on ELC-MCB, FW-MOT, PRS-T4N; [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/)).**
SIG1–SIG3 go to both boards (only one tool is docked at a time). On MCB-B the θ MT6835 sits on the shared encoder
SPI bus, whose SCK/MOSI toggle all the time, so a direct connection would drive against the scribe's open-drain
SDA/SCL. Therefore:
* MCB-B connects SCK, MOSI, θ_CS (out) and MISO (in) to the tool port **only through a 74LVC125-class buffer**,
  high-impedance by default;
* the buffer is enabled only after `M124 S1` (θ attached) **and** the dock reports SEATED with ID = nozzle (code 4,
  §2.7); it is disabled before the nozzle tool leaves the dock and whenever the ID is not nozzle;
* Rev B: buffer on MCB-B, OE from an MCB-B GPIO (FW-MOT). Rev A: the same buffer on the dock-harness adapter
  ([MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)); until it exists θ runs on its own bench cable;
* MCB-A's I²C pins on SIG1/SIG2 are inputs/open-drain only; MCB-A does not drive SIG1/SIG2 while the nozzle is docked.

Board routing (FW-MOT design §4.2, 2026-12-13): θ motor + MT6835 lines to MCB-B (coarse board), scribe Hall I²C to
MCB-A (fine board, which closes the Z force loop). On v4 boards the J5 header nets are labelled opposite to the
RP2350 I²C0 function (GPIO16 = SDA), so the sensor SDA goes to the J5 pin labelled SCL
([MCORE-97](https://plane.raybello.com/voltpak/browse/MCORE-97/)).

**20-pin probe connector (PRS-T2P-R04, owner decision 10):** 2 × 10 spring-pin strip at rel (12, −12), long axis Y:
16 needles, 2 guards, 2 GND/shield, low-leakage insulation (leakage ≤ 0.5 nA budget, ELC-TMB-R03). Free pin tips
0.50 mm below a standard tool underside, so only the probe tool, whose pads **protrude 1.20 mm** below its ball
plate, presses them. Other tools carry no pads there.

### 2.5 Utility ports (PRS-T3D-R05, PRS-T4N-R04)
| Port | Medium | Range | Used by |
|---|---|---|---|
| U1 | vacuum | −70 kPa(g) supply (ICD-07) | nozzle pick, dispense suck-back |
| U2 | air | 0–4 bar(g) regulated (ICD-07; see the ICD-07 note on supply headroom) | dispense pulse, nozzle blow-off |

* **Position:** U1 at rel (21, −3), U2 at rel (21, −11) (PRS-DCK design 2). Every docking tool has flat seal areas there on its ball-plate underside.
* **Coupling:** face seal. An AS568-001 silicone 50A O-ring sits on the dock in a 0.567 mm deep gland (15 % squeeze) on an Ø6 boss 0.30 mm below the tool underside; the tool has a flat, ≥ 0.8 µm Ra area. Effective seal diameter **≤ Ø3 mm**. Bore Ø1.5 mm, M5 push-in fitting from below. Seal force 1.6 N for both ports, counted in the preload (§2.2).
* Dock-side tubing: 4 mm OD PU push-in to the ICD-07 PRS utility block.
* Tools without a port carry flat bosses so that the seal load is identical for every tool.

### 2.6 Working point definition
* **Tool frame Ft** coincides with the dock frame Fd when seated (origin = C, ball-centre plane, axes rotated 180° from deck axes).
* **Working point WP** = the stylus tip, needle tip, dispense needle exit or nozzle tip centre, given as a vector in Ft. The design nominal comes from the tool's CAD; the true value is measured after every docking (plan.md 6.1).
* **Optical axis OA** at the focal plane is **Fd (0, −60, −40)** = Fz (0, 0, 0): 60 mm behind C (deck +Y) and 40 mm below the ball plane (PRS-DCK design, PR #28).
* **In-view tools (scribe, probe, dispense):** WP lies within **0.3 mm** radially of OA at the focal plane (plan.md 6.1, PRS-T1S-R04). After docking, WP is measured in the camera to ≤ 1 µm.
* **Probe card:** the reference point is the needle-array centroid. Tips are within the FOV edge at 10–15° card tilt (PRS-T2P-R05).
* **Offset tool (nozzle):** nozzle axis vertical at **22.0 ± 0.5 mm** from OA. The nominal value is from plan.md 6.1; the ±0.5 mm design tolerance is a proposal (see system-requirements G-02). The offset is measured after every docking to ≤ 2 µm by a test touch (PRS-T4N-R06). The offset points **toward deck −Y** (the dock side): nozzle axis at Fz (0, −22) = Fd (0, −38) (PRS-DCK Q8, decided 2026-12-14). The placement field (28 × 50 mm, SYS-003) is therefore 28 mm in Y and 50 mm in X.

### 2.7 Tool identification
Primary scheme: a resistor from ID to GND in the tool, with a 10 kΩ pull-up to 3.3 V on the reader (dock: IOB; arm: changer). 1 % resistors. The minimum step between codes is 0.295 V (C4).

| Code | Tool | R (Ω) | V_ID nominal (V) |
|---|---|---|---|
| 1 | scribe (T1S) | 1 k | 0.300 |
| 2 | probe (T2P) | 2.2 k | 0.595 |
| 3 | dispense (T3D) | 4.7 k | 1.055 |
| 4 | nozzle (T4N) | 10 k | 1.650 |
| 5 | wafer fork (ARM-WEE) | 22 k | 2.269 |
| 6 | **teach pin tool (ARM-INT-P05)**: the code freed when the spare tool was removed ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)); PM decision 2026-12-15 ([MCORE-221](https://plane.raybello.com/voltpak/browse/MCORE-221/)) | 47 k | 2.721 |
| — | no tool | open | 3.300 |

Decision windows sit at the midpoints between adjacent nominal values. A 1-Wire EEPROM (ARM-ATC-R04
option) may replace the resistor later. It uses the same pin and the open-circuit level still means "no tool".

### 2.8 Tool rack cradle (ARM-RCK-R01)
The rack cradle uses **the same 3-vee pattern and ball circle** as the dock, built with the **RCK-M05 collar**: Ø48 × 6.5 mm disc, 3 tabs with 2.0 mm vee inserts at 15°/165°/270°; collar underside at z −10.8 mm below plate top ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/), [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)); and the same lead-in. The rack does not need the 1 µm repeatability; it
needs ±0.1 mm so the arm re-picks within the changer capture (ICD-04). Rack preload is gravity only
(no magnets), so the arm releases with a force equal to the tool weight. A presence sensor in each slot is
TBD-ARM-RCK. Rack position and slots: ICD-01 §1.3 (x 155–395, y 185–435, plate tops at deck z 200).

### 2.9 Docking rules (binding on ARM-INT, ARM-ATC, SW-ORC, ELC-IOB; [MCORE-116](https://plane.raybello.com/voltpak/browse/MCORE-116/))
From PRS-DCK design R15 and review findings P3, P7 (PR #28):
1. **Latched descent:** the arm brings the tool down vertically with the changer **latched**; over the last 2 mm above
   the seat it moves at **≤ 2 mm/s**. A 0.3 mm magnet snap onto the pins gives 5.5 GPa contact pressure and brinells
   them (PRS-DCK calcs F), so the tool is never dropped onto the dock.
2. **Unlatch only on SEATED:** the changer unlatches only when the dock Hall reads SEATED; on NOT SEATED for 1 s it
   aborts and lifts.
3. **Tool rails on only on SEATED** (+24 V, +5 V on pins 1 and 3; the θ buffer rule of §2.4 on top).
4. **WP check after every docking** (§2.2, §2.6), before the tool is used.
5. **Wafer hand-off at the PRS only on EMPTY** with ID = open (owner decision 30, ICD-03 §3.4).
6. **Release:** latch, then rock 3° about the ball 2–3 line (0.17 N·m at the wrist) and lift; 22.9 N rocked, 24.4 N
   straight worst case. ARM-INT checked the B601-DM at the dock pose: 25 N straight up needs J2 15.9 N·m and J3 12.0 N·m
   (59 % / 44 % of the URDF effort) as a ≤ 1 s peak, so no lever is needed; above the ~9 N·m rated torque (UNVERIFIED),
   so it is tested in ARM-INT 05 before PRS-DCK drops its lever fallback (ARM-INT design 4.4, PR #34).
7. **Changer master ≤ Ø60 mm in its bottom 40 mm** (ARM-ATC; PRS-DCK Q2).
8. **Z retract interlock:** arm must retract clear above the seat before any lateral move while a tool is seated ([MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/)).
9. **Rock mandatory:** SW-ORC must sequence the release rock (rule 6) before any Z retract; no straight lift ([MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)).

### 2.10 ICD-04 tool plate position on docking tools
The changer approach corridor is **stadium-shaped** (semi-circles radius 32 mm — Ø64 column — at each end of the ±X travel arc; [MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/), PRS-DCK PR #65, ICD-08 §8.7).

The ICD-04 tool plate of **every docking tool** (scribe, probe, dispense, nozzle) is centred **60 mm toward deck −Y
from C**: Fz (0, −120), Fd (0, +60), plate top at about H_w + 49.5 (deck z 392 with the PRS at its ICD-01 position).
Reason: the B601-DM wrist hangs about 90 mm beside the flange. With the plate over C the wrist enters the PRS-OPT
envelope by 22 mm; with the plate 60 mm in front of C it clears it by 28 mm and the right column by 28 mm (ARM-INT
design 4.4 and calcs B3; Project Manager decision on ARM-INT Q1, PR #34,
[MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)). Each tool carries its plate on a bracket from the ball
plate (≈ +10 g of 6061 inside the 250 g). PRS-T1S, already in build, gets an adapter bracket. The changer therefore
comes down over Fz (0, −120), in front of the column faces (y −50.8); a Ø64 mm column above that point up to
H_w + 250 stays free of PRS parts, as does the Ø64 corridor above C (ICD-08 8.7).

## 3. Verification
| Item | Method |
|---|---|
| Vee pin spacing 7.07 ± 0.01 mm | I: pin gauge / microscope |
| Preload 25.6 ± 1.5 N, release ≤ 24.4 N straight / 22.9 N rocked | T: force gauge pull-off, 10 pulls per tool (PRS-DCK C-FGAUGE) |
| Dock clearance (§2.3) | A: `tools/render.py gif … --collide` on the committed STEPs of PRS-DCK and each tool, 0 interferences above 1 mm³ except the spring-pin compression |
| Docking rules (§2.9) | T: SW-ORC simulator test, then 100 arm dockings with the Hall log (ARM-INT 05) |
| Re-seat ≤ 1 µm (3σ) | T: 100 swaps by the arm, WP measured in the camera (PRS-DCK-R02) |
| Seal leak | T: −70 kPa held, decay ≤ 2 kPa / 10 s with the port capped (proposal) |
| Tool ID | T: read all 6 codes plus open at the dock and the changer |

## 4. Open items
| # | Item | Owner |
|---|---|---|
| 02-1 | 8 → 12-pin connector (nozzle): **closed**, owner decision 10; pin-out §2.4 | — |
| 02-2 | Separate 20-pin probe connector: **closed**, owner decision 10; §2.4 | — |
| 02-3 | Optical-axis position in Fd; nozzle offset direction: **closed** (§2.6, PRS-DCK review 2026-12-14) | — |
| 02-4 | Probe needle force at 50 µm over-travel (UNVERIFIED 0.10 N assumption) | PRS-T2P |
| 02-5 | Magnet: **closed** (N52 Ø12.7 × 6.35 on the dock, N52 Ø12 × 2 on the tool); O-ring AS568-001 chosen; spring-pin part chosen in PRS-DCK 04-build against the §2.4 spec | PRS-DCK |
| 02-6 | Dock clearance of PRS-T1S: side slide-in adopted (PRS-DCK PR #65, [MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/)); the new approach geometry eliminates the vertical-descent interference. **Open: pending PRS-DCK collision re-check against the T1S STEP in build to confirm the slide-in corridor** ([MCORE-128](https://plane.raybello.com/voltpak/browse/MCORE-128/)). | PRS-T1S, PRS-DCK |
| 02-7 | Pin 4 becomes θ_CS (standard-length pin, not a second long GND) in the PRS-DCK 12-pin PCB and the ARM-ATC pass-through | PRS-DCK, ARM-ATC, PRS-T4N |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §2.1 seat direction: side slide-in approach note added ([MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/)). §2.8: RCK-M05 collar details ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/), [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)). §2.9: rules 8 (Z retract interlock) and 9 (rock mandatory) added. §2.10: stadium corridor note added (radius corrected to 32 mm in round 2). Item 02-6 updated, still open pending the PRS-DCK re-check. | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-15 | §2.7: code 6 (47 k) is the **teach pin tool ARM-INT-P05** (owner decision 2026-12-15, PR #71): the teach tool carries the ATC-TP pad PCB (6th ATC-J02) with a 47 k 1 % resistor; ARM-ATC `atc_params.ID_CODES["teach"]`, `ID_RESERVED` empty. PGM-REQ / ARM-ATC intake filed with PR #71 | agent:claude-pgm-bom ([MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/)) |
| 2026-12-14 | §2.7: tool 6 "spare" (47 k) is unused and reserved: 5 tools, the spare tool is removed (owner decision); PGM-REQ record [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) | agent:claude-arm-rck ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)) |
| 2026-12-14 | From PRS-DCK (PR #28, [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/)): frames Fz/Fd (Fd rotated 180°), standard 56 × 56 ball plate, lead-in posts, preload 25.6 ± 1.5 N with constant forces subtracted, N52 tool target, pad/port/20-pin positions, OA in Fd, nozzle toward −Y, lower body ≤ 16 mm; 12-pin pin-out with pin 4 = θ_CS and the tool-port buffer rule ([MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/)); §2.9 docking rules ([MCORE-116](https://plane.raybello.com/voltpak/browse/MCORE-116/)); §2.10 tool plate 60 mm toward −Y from C (ARM-INT Q1, PR #34); dock clearance rule and open item 02-6 ([MCORE-128](https://plane.raybello.com/voltpak/browse/MCORE-128/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-13 | First full draft: geometry, preload budget, pin-out, ports, WP, tool ID | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | Board routing note: θ lines → MCB-B, Hall I²C → MCB-A; v4 J5 I²C label swap (FW-MOT, MCORE-52 / MCORE-99) | agent:claude-fw-mot (MCORE-52) |
