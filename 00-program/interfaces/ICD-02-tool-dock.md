# ICD-02 · Tool ↔ PRS dock / tool rack

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Dock: PRS-DCK (MCORE-27). Rack cradles: ARM-RCK (MCORE-35). Tools: PRS-T1S, PRS-T2P, PRS-T3D, PRS-T4N |
| Satisfies | DR-01, DR-02, DR-03, DR-10; PRS-DCK-R01…R07; PRS-T1S-R04, R09; PRS-T2P-R04, R05; PRS-T3D-R05; PRS-T4N-R04…R06; ARM-RCK-R01 |
| Related | ICD-04: every docking tool also carries the arm tool-changer plate |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` sections C2, C3, C4 |

## 2. Definition

### 2.1 Coupling geometry (Maxwell 3-vee)
| Item | Value | Source |
|---|---|---|
| Tool balls | 3 × Ø6.000 mm, grade ≤ G10, Si₃N₄ or 52100 | PRS-DCK-R01. Grade is a proposal, TBD-PRS-DCK |
| Ball circle | Ø40.0 mm, balls at 90°, 210° and 330° in the dock frame Fd. Chord 34.64 mm | ICD stub value; C2. To be confirmed by PRS-DCK design |
| Dock vees | each vee = 2 hardened Ø4 mm dowel pins, parallel, axes radial to the ball circle, centre spacing **7.07 mm** (3.07 mm gap) | PRS-DCK-R01; C2 (45° contact angle) |
| Ball centre height | 3.54 mm above the plane of the pin centres | C2 |
| Seat direction | tool lowered **vertically onto** the dock (balls down, vees up), so gravity adds to the preload | proposal, TBD-PRS-DCK |
| Material (dock) | milled 6061 body, pins pressed (DR-01: metrology loop metal only) | PRS-DCK-R01 |

```
 Dock, top view. Dock frame Fd: origin = ball-circle centre, in the ball-centre plane;
 X, Y parallel to deck X, Y; Z up. Angles measured CCW from +X.

                          +Y
                           ▲        ball 1 (90°)
                           │          ●
                           │         ═║═   ← vee: 2 × Ø4 pins, axes radial
                           │
                           ┼──────────────► +X      Ø40 ball circle
                         ╱   ╲
          ball 2 (210°) ●     ● ball 3 (330°)
                      ═╱═     ═╲═
                 (−Y side: arm approach and tool arm toward the optical axis, TBD-PRS-DCK)
```
The vee axes all intersect at the ball-circle centre. This makes the coupling thermally centred: uniform
expansion moves no point at the centre. The tool working point is referenced to Fd (§2.6).

### 2.2 Preload, capture and release
| Item | Value | Source |
|---|---|---|
| Preload rule | ≥ 3 × (tool weight + max process force) | PRS-DCK-R03 |
| Worst case required | **18.8 N** (nozzle: 2.45 N weight + 1.0 N place force + 2.83 N blow-off on the port seal) | C3 |
| Specified preload | **20 ± 2 N** by N52 magnets at the seated gap. The magnets are on the dock; a steel or magnet target is on the tool. | C3; magnet selection TBD-PRS-DCK |
| Release force (arm) | preload + weight ≤ **24.5 N** ≤ 25 N | PRS-DCK-R03; C3 |
| Capture | lead-in cone on the dock, ±1.5 mm and ±2° capture, before any ball touches a pin | DR-03, PRS-DCK-R06 |
| Seated detection | Hall sensor on the dock; detects a mis-seat > 50 µm | PRS-DCK-R05 |
| Repeatability | working point re-seat ≤ 1 µm (3σ, 100 swaps) | PRS-DCK-R02 |

The budget is tight: 24.5 N against the 25 N limit. It holds only if the port seal effective
diameter is ≤ Ø3 mm (§2.5). With Ø4 mm the blow-off force rises to 5.0 N and the preload rule
needs 25.4 N, which is over the release limit (C3). The probe needle force assumption (0.10 N per needle)
is **UNVERIFIED**. It is verified by measuring the probe-card force at 50 µm over-travel (PRS-T2P).

### 2.3 Tool envelope
| Item | Value | Source |
|---|---|---|
| Mass | ≤ 250 g including the ICD-04 tool plate | PRS-DCK-R07, PRS-T4N-R05 |
| Plan envelope | ≤ 80 × 80 mm around the ball-circle centre at dock level, plus the working arm that reaches under the objective | proposal, TBD-PRS-DCK |
| Under-objective clearance | tool parts under the objective lie between the wafer plane + 1.0 mm and the objective front − 2.0 mm, except the last ≥ 5 mm of a stylus, needle or dispense needle, which is vertical | PRS-T1S-R04, PRS-OPT-R08; WD ≥ 33 mm, PRS-OPT-R01 |
| Retract | every tool clears the wafer by ≥ 3 mm with the fine stage at Z retract | PRS-FST-R01 |

```
 Side view at the optical axis (not to scale)
            ┌───────┐  objective (front ≥ 25 mm above wafer, PRS-OPT-R08)
            │       │
            └───┬───┘  ── objective front ─────────────────────────────
                │      ↕ ≥ 2 mm
  dock ▓▓▓▓═════╪═══════════╗   tool arm (horizontal, below objective)
  (on bridge)   │ optical   ║   last ≥ 5 mm vertical, tip ≤ 0.3 mm from axis
                │ axis      ▼
  ──────────────┴────────── wafer surface (focal plane) ───────────────
                     ↕ fine stage Z: focus + touchdown + 3 mm retract
```

### 2.4 Electrical connector
**Baseline (PRS-DCK-R04):** 8-position spring-pin connector, ≥ 100 k cycles. The spring pins are on the dock,
the flat target pads are on the tool. The connector floats, so it mates only after the kinematic seat
(it must not add a constraint, DR-02). COTS part number TBD-PRS-DCK. Rating ≥ 2 A per pin is
UNVERIFIED, to be checked on the selected part's datasheet.

| Pin | Signal | Level / limit | Notes |
|---|---|---|---|
| 1 | +24V | ≤ 1.0 A, fused on the source board | DR-10: 24 V max outside the power enclosure |
| 2 | +5V | ≤ 0.2 A | tool logic, sensor supply |
| 3 | GND | return for 1 and 2 | make first, break last (longer pin), proposal |
| 4 | ID | analog resistor ID, §2.7 (or 1-Wire) | make after GND |
| 5 | SIG1 | 3.3 V logic | scribe: I²C SDA (TMAG5273) |
| 6 | SIG2 | 3.3 V logic | scribe: I²C SCL |
| 7 | SIG3 | 3.3 V logic | scribe: Hall INT; nozzle: contact Hall |
| 8 | SIG4 | 3.3 V logic / analog 0–3.3 V | dispense: syringe-present or level; nozzle: vacuum sensor if local |

**Conflicts found (owner decision Q-01 and Q-02):**
* **Nozzle tool (PRS-T4N-R01):** a hollow-shaft NEMA 8 stepper (4 wires) plus an MT6835 on SPI (4 wires) plus power and ID needs at least 11 contacts. The 8-pin baseline cannot carry it. The same limit applies to ARM-ATC-R03 (ICD-04).
  **Recommendation:** go to a **12-position** connector on both the dock and the changer (change PRS-DCK-R04 and ARM-ATC-R03 by ADR). Proposed 12-pin assignment: 1 +24V, 2 GND, 3 +5V, 4 GND, 5 ID, 6 SIG1, 7 SIG2, 8 SIG3, 9 MOT_A+, 10 MOT_A−, 11 MOT_B+, 12 MOT_B−. The MT6835 then needs SPI on SIG1–SIG3 plus a chip select. Pin 4 could carry CS if 5 V/GND are shared; that is TBD-PRS-T4N.
  **Board routing (FW-MOT design §4.2, 2026-12-13):** the dock harness splits: θ motor + MT6835 lines go to MCB-B (coarse board), the scribe Hall I²C (SIG1/SIG2) goes to MCB-A (fine board, which closes the Z force loop). On v4 boards the J5 header nets are labelled opposite to the RP2350 I²C0 function (GPIO16 = SDA), so the sensor SDA goes to the J5 pin labelled SCL (MCORE-97).
  Alternative: keep 8 pins and put a small MCU and driver in the nozzle tool on RS-485. This adds mass against the 250 g limit and moves θ off board B (ELC-MCB-R03).
* **Probe tool (PRS-T2P-R04):** 16 needles + 2 guards cannot pass through any of the above.
  **Recommendation:** a second, **probe-only 20-position connector** on the dock (16 needles + 2 guard + 2 GND/shield), with low-leakage insulation. It is used by the probe tool only. Leakage ≤ 10 pA at 10 V is required if SYS-009 keeps 1 GΩ at ±1 % (see system-requirements G-06). Part TBD-PRS-DCK / PRS-T2P.

### 2.5 Utility ports (PRS-T3D-R05, PRS-T4N-R04)
| Port | Medium | Range | Used by |
|---|---|---|---|
| U1 | vacuum | −70 kPa(g) supply (ICD-07) | nozzle pick, dispense suck-back |
| U2 | air | 0–4 bar(g) regulated (ICD-07; see the ICD-07 note on supply headroom) | dispense pulse, nozzle blow-off |

* **Coupling:** face seal. An O-ring sits on the dock in a milled gland; the tool has a flat, ≥ 0.8 µm Ra boss. Effective seal diameter **≤ Ø3 mm** (§2.2). Bore Ø1.5 mm. The O-ring size and gland are TBD-PRS-DCK. The seal compression force counts against the preload and must be ≤ 2 N total; that limit is a proposal.
* Dock-side tubing: 4 mm OD PU push-in to the ICD-07 PRS utility block.
* Tools without a port carry flat bosses so that the seal load is identical for every tool.

### 2.6 Working point definition
* **Tool frame Ft** coincides with the dock frame Fd when seated (origin = ball-circle centre, ball-centre plane).
* **Working point WP** = the stylus tip, needle tip, dispense needle exit or nozzle tip centre, given as a vector in Ft. The design nominal comes from the tool's CAD; the true value is measured after every docking (plan.md 6.1).
* **Optical axis OA** is given in Fd by PRS-DCK/PRS-MFR. Its position is TBD-PRS-DCK.
* **In-view tools (scribe, probe, dispense):** WP lies within **0.3 mm** radially of OA at the focal plane (plan.md 6.1, PRS-T1S-R04). After docking, WP is measured in the camera to ≤ 1 µm.
* **Probe card:** the reference point is the needle-array centroid. Tips are within the FOV edge at 10–15° card tilt (PRS-T2P-R05).
* **Offset tool (nozzle):** nozzle axis vertical at **22.0 ± 0.5 mm** from OA. The nominal value is from plan.md 6.1; the ±0.5 mm design tolerance is a proposal (see system-requirements G-02). The offset is measured after every docking to ≤ 2 µm by a test touch (PRS-T4N-R06). The direction of the offset is TBD-PRS-DCK. The placement field (28 × 50 mm, SYS-003) assumes the offset lies along one stage axis.

### 2.7 Tool identification
Primary scheme: a resistor from ID to GND in the tool, with a 10 kΩ pull-up to 3.3 V on the reader (dock: IOB; arm: changer). 1 % resistors. The minimum step between codes is 0.295 V (C4).

| Code | Tool | R (Ω) | V_ID nominal (V) |
|---|---|---|---|
| 1 | scribe (T1S) | 1 k | 0.300 |
| 2 | probe (T2P) | 2.2 k | 0.595 |
| 3 | dispense (T3D) | 4.7 k | 1.055 |
| 4 | nozzle (T4N) | 10 k | 1.650 |
| 5 | wafer fork (ARM-WEE) | 22 k | 2.269 |
| 6 | spare | 47 k | 2.721 |
| — | no tool | open | 3.300 |

Decision windows sit at the midpoints between adjacent nominal values. A 1-Wire EEPROM (ARM-ATC-R04
option) may replace the resistor later. It uses the same pin and the open-circuit level still means "no tool".

### 2.8 Tool rack cradle (ARM-RCK-R01)
The rack cradle uses **the same 3-vee pattern and ball circle** as the dock, built as printed cradles with
steel vee inserts (ARM-RCK-R03), and the same lead-in. The rack does not need the 1 µm repeatability; it
needs ±0.1 mm so the arm re-picks within the changer capture (ICD-04). Rack preload is gravity only
(no magnets), so the arm releases with a force equal to the tool weight. A presence sensor in each slot is
TBD-ARM-RCK.

## 3. Verification
| Item | Method |
|---|---|
| Vee pin spacing 7.07 ± 0.01 mm | I: pin gauge / microscope |
| Preload 20 ± 2 N, release ≤ 25 N | T: force gauge pull-off, 10 pulls per tool |
| Re-seat ≤ 1 µm (3σ) | T: 100 swaps by the arm, WP measured in the camera (PRS-DCK-R02) |
| Seal leak | T: −70 kPa held, decay ≤ 2 kPa / 10 s with the port capped (proposal) |
| Tool ID | T: read all 6 codes plus open at the dock and the changer |

## 4. Open items
| # | Item | Owner |
|---|---|---|
| 02-1 | 8 → 12-pin connector (nozzle) | owner decision Q-01; PRS-DCK, ARM-ATC, PRS-T4N |
| 02-2 | Separate 20-pin probe connector | owner decision Q-02; PRS-DCK, PRS-T2P |
| 02-3 | Optical-axis position in Fd; nozzle offset direction | PRS-DCK, PRS-MFR |
| 02-4 | Probe needle force at 50 µm over-travel (UNVERIFIED 0.10 N assumption) | PRS-T2P |
| 02-5 | Magnet and O-ring part selection | PRS-DCK |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-13 | First full draft: geometry, preload budget, pin-out, ports, WP, tool ID | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | Board routing note: θ lines → MCB-B, Hall I²C → MCB-A; v4 J5 I²C label swap (FW-MOT, MCORE-52 / MCORE-99) | agent:claude-fw-mot (MCORE-52) |
