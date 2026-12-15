# WET-BNC · Spin-etch processor — Design

Plane: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC). Gate M3. Author agent:claude-wet-bnc, 2026-12-14.
Requirements: `../01-requirements/requirements.md` (R01–R22).
Every number comes from `calcs/bnc_calcs.py` → `calcs/bnc_calcs_output.txt` (section letters in brackets, e.g. [D2]),
from `calcs/bnc_arm_check.py` → `calcs/bnc_arm_check_output.txt` [ARM], or from `cad/bnc_cad.py` →
`cad/bnc_cad_output.txt` / `cad/cad_report.json` [CAD]. Shared parameters: `calcs/bnc_params.py`, which imports
`cts_params.py` (CTS-SPN) and `exh_params.py` (WET-EXH) instead of copying them. Calcs result: **42/42 checks pass**;
the BOM cost is over the allocation (owner question Q1).

Frame **Fw** (ADR-0018 local frame): origin on the spindle axis at the deck top, X/Y parallel to the bench frame, Z up.
Placement: Fw origin at bench **(195, 690, 186.18)** (`00-program/layout/placements.yaml`).

![Assembly, lid closed](img/wet-bnc_assembly.png)

## 1. What this unit is, and what shaped it

ADR-0003 makes the wet steps puddle + spray on a spinning wafer in a copy of the spin coater. Three inputs decided
almost everything:

* **Nothing powered in the vapour spaces** (WET-EXH-R10, R08, SAF-HAZ F-01). The CTS-SPN coater has its motor, hall
  sensors, tach sensor and solenoid lock right next to the bowl. In WET they would sit in acetone vapour. So:
  * the reused CTS drive sits in a **sealed drive pod that breathes cell air** (pressurised by the 13–25 Pa the
    sub-enclosure runs below the cell, purged into the bowl exhaust) [I];
  * every liquid and drain valve is **air-operated** with its 24 V pilot under the deck;
  * the CTS solenoid lock becomes a **spring-locked pneumatic pin**.
* **Space.** The WET-EXH floor tray (x 112–277, y 560–800) and the plenum face (x 110) leave a 154 mm bowl and two
  corners. The CTS drive is turned about the spindle so the motor sits front-left (−118°) and the lid cylinder
  front-right (−65°), both outside the paddle footprint [A9, A10]. The seat is 25 mm higher than in the coater
  (Z_s = deck + 150, WET-EXH allocation), so every reused part is raised by 25 mm.
* **Segregation in hardware** (R13, SAF-HAZ-R08). A moving drain spout over funnels would pass over the wrong funnel
  while it moves; so the bowl drains through **four normally-closed valves**, one per stream. Pneumatic and discrete
  interlocks make it impossible to dispense a chemistry unless its own drain is open, to open two drains, or to send
  oxidiser/iodide residue to the solvent line (or the reverse) without a proven rinse [E].

## 2. Concept and alternatives

| Choice | Options considered | Decision and reason |
|---|---|---|
| Drive | new air motor; motor outside the sub-enclosure with a shaft through the wall; motor under the deck; **reused CTS drive in a sealed pod** | **CTS drive unchanged in an HDPE pod at cell pressure.** An air motor needs a new speed loop and gives up the CTS tach/index and lock logic. Under the deck is the WET-EXH chemical cabinet (also a vapour space) with 15 mm to the deck. The pod keeps every reused part, and R08 allows "a sealed housing" |
| Pod atmosphere | sealed and passive; N₂-purged; **cell air in through a conduit, out through a Ø7 vent into the bowl exhaust** | Cell air: the pod sits 11.3 Pa above the sub-enclosure [I2], so every leak runs *into* the vapour space; 5.4 pod volumes in the 30 s WET PERMIT on-delay [I1]; no gas supply needed |
| Chuck | CTS PEEK chuck; **PP-H chuck on the CTS outline** | R03 names PP/PTFE. PP-H at 3000 rpm has SF 873 [G2]; screws only from below (no 316 on the wetted face) |
| Bowl | PVDF; **PP-H**; COTS beaker | R03 allows PVDF, but **acetone attacks PVDF** [C2]. PP-H is rated A for CAN, acetone, IPA, DI, and B (stains) for iodine [C] |
| Bowl exhaust | Ø32 floor port (CTS); **Ø50 side stub straight into the plenum port** | The plenum port is 8 mm from the bowl wall at (110, 690, deck + 120) [A2]. The stub needs the −X wall raised to z 150 over ±35°; that sector is outside the fork's reach (tine tips r 63.7 vs 73) [A8] |
| Dispense | solenoid valves (powered, not allowed in the vapour space); pot-only time-pressure; **air-operated PTFE valves on a lid manifold + per-stream pot valves** | Valve outlet straight into the nozzle bore (no line drains after the valve); 3σ volume error ±6.7–8.9 % vs ±10 % [D2]. Pot-only (no liquid valves) is the cost lever of Q1 |
| Pot | one pot supply valve + one vent valve (ICD-07 7.5); **one 3/2 exhausting pot valve per stream** | Per stream: no shared headspace between oxidiser, iodide and solvent bottles; de-energised = vented (SF-12) in 1.1 s [D7]; ICD-07 change (Q5) |
| Drain diverter | moving spout over 4 funnels (2 binary cylinders); rotary spout; **4 NC air-operated drain valves on a manifold** | A spout passes over the funnels in between while it moves; with 4 streams no funnel order keeps oxidiser and solvent apart on every move. Valves switch without passing anything |
| Etch end (R05) | camera; fibre-optic reflectance (optics passive in the lid); **timed ±5 %** | Timed: valve and step timing are ±0.1 s on 30–60 s [D2]. A camera would be powered in the vapour space; the fibre-optic sensor is option Q9 |
| Lid | new design; **CTS lid outline + 6 nozzle bosses, CTS lid arm, the CTS twin-rod cylinder in its 65 mm stroke** | Reuse. With the CTS 55 mm stroke only A ≤ 21 fits under the raised skirt, and at A = 20 the straight entry through the opening passes 19.2 mm from the closed CTS lid (rule 20, found by the full-cycle check). With 65 mm, **A = 25**: 42.1 mm to the CTS lid, 16.9 mm skirt clearance [A7, A12b]; lid raised to z 304 ≤ 400 [A4] |

## 3. Placement and the arm (R09, R10, R18)

![Hand-off motion: approach, place, release, 60 mm retreat, lift](img/handoff.gif)

![Hand-off seen from the front: the wafer passes under the raised lid skirt at A = 25 (16.9 mm)](img/handoff_front.gif)

![WET-BNC in the WET-EXH sub-enclosure (cutaway), lid raised, paddle at release](img/wet_zone_context.png)

* Spindle at bench **(195, 690)**, seat **Z_s = deck + 150**, bowl Ø154 (≤ 157) [A1]: 6.65 mm to the arm-side wall
  inner face, 8.0 mm to the plenum face [A2]. Everything in the sub-enclosure lies within x 106–272, y 565–780 [A3];
  the cell-side conduit exit and connector box reach x 345 (outside the sub-enclosure, in front of the CTS zone at x 357).
* **Hand-off path** (ARM-WEE Q3 path with this unit's bodies, [ARM]): heading **166°**, a **143 mm straight entry**
  through the shutter opening at Z_s + A (until the wafer front edge is outside the wall), approach **A = 25**, descent
  to Z_s − 3, **60 mm** retreat at Z_s − 3, lift 25. The designed ARM-WEE fork and wafer on the ARM-INT model in the
  FRM-ENC scene, 3 mm steps, continuous IK (point model) and exact CAD distances (full-cycle check, §3.1):

  | Rule | Result | Limit |
  |---|---|---|
  | arm score, whole path incl. the entry (worst point: 89 mm into the entry) | **0.08** | ≥ 0 |
  | joint margin | **10.8°** (entry), 11.7° (lift) | ≥ 10° |
  | arm to other stations | 42.1 mm (CTS lid, entry); 44.5 (CTS motor, lift) | ≥ 20 |
  | arm to the walls / own station | 91.4 / 89.4 mm | ≥ 30 / ≥ 10 |
  | fork/wafer to the bowl rim (+X, under the root) | **5.2 mm** | ≥ 3 |
  | fork/wafer to the lid cylinder, lock and switch | **5.8 mm** | ≥ 3 |
  | fork/wafer to the shutter opening edge | 6.2 mm | ≥ 3 |
  | tines to the chuck | 8.0 mm | ≥ 3 |
  | fork/wafer to the raised lid skirt | 13.2 mm point model; **16.9–17.0 mm exact** | ≥ 10 |
  | fork/wafer to the motor turret / lid top and valves | 22.2 / 28.9 mm | ≥ 3 / ≥ 10 |

  The fork model is 2.75 mm thicker than the real paddle (point radius 4 mm), so the tool margins are conservative.
  Exact CAD distances in the full-cycle check (§3.1): bowl 8.0 mm, opening edge/wall 9.0 mm, cylinder group 9.7 mm.
  With **A = 40** (the ICD-03 proposal) the wafer reaches the raised skirt (0.3 mm), heading 163° fails on joint margin
  (8.3°) and a 70 mm retreat fails on the CTS motor (17.8 mm) [ARM]. **ICD-03 changes to A = 25 for WET (Q6).**
* **Found by the full-cycle check and fixed:** the first design (A = 20, CTS 55 mm stroke) checked only the place and
  retreat; adding the straight entry through the opening gave **19.2 mm** from the closed CTS lid (rule 20; every heading
  166–172° the same, A = 15 worse). A = 25 with the 65 mm stroke clears it by 22 mm.
* The CTS-SPN design path still passes with the WET-BNC cell-side bodies (score 0.04, unchanged) [A14].
* ICD-03 3.3: seat 14 mm proud of the rim under the paddle root, tines 8 mm over it at release [A5, A6].

### 3.1 Full operating cycle, exact clearances (owner request 2026-12-14)
`cad/bnc_cycle_gif.py` renders the whole cycle in 60 frames, using the reused lid cylinder and arm, the lock pin, and the
ARM-WEE paddle and wafer on the checked path. The sequence:
1. lid opens;
2. wafer enters at A = 25;
3. place;
4. retreat and lift;
5. lid closes and locks;
6. dispense and spin;
7. unlock at 0 rpm, lid opens;
8. pick under the wafer;
9. lift out;
10. lid closes.

In every frame each moving body (paddle, wafer, lid group, lock pin) is checked against every other body with exact
distances (OCP BRepExtrema). A body is coloured red when it collides and amber when it is below its pair rule:
* fork/wafer to the raised lid ≥ 10 mm;
* fork/wafer to the cylinder, lock and switch ≥ 3 mm;
* fork/wafer to the other WET-BNC and WET-EXH bodies ≥ 3 mm;
* lid/pin to fixed parts > 0.5 mm.

The ARM-INT arm-link clearances (other stations ≥ 20 mm, walls ≥ 30 mm) come from the per-step trace of
`calcs/bnc_arm_check.py`. Designed fits are excluded: pin in its lid-arm hole (0.2 mm radial), rods in the cylinder,
wafer on the chuck and paddle.

**Result: 0 red and 0 amber frames.**

| Pair class | Minimum over the cycle | Rule |
|---|---|---|
| fork/wafer to the raised lid | 17.0 mm | ≥ 10 |
| fork/wafer to the cylinder, lock and switch | 9.7 mm | ≥ 3 |
| fork/wafer to WET-EXH wall/opening, tray, plenum | 9.0 mm | ≥ 3 |
| fork/wafer to WET-BNC bodies (bowl, chuck) | 8.0 mm | ≥ 3 |
| lid/pin to fixed parts | 1.0 mm (skirt in the bowl labyrinth, closed) | > 0.5 |
| arm to other stations / walls | 23.7 / 69.7 mm | ≥ 20 / ≥ 30 |

![Full cycle, captions per phase with the smallest clearance in each frame](img/cycle.gif)

![Clearance vs time over the cycle, rule lines dashed](img/cycle_clearance.png)

![Lid raised with a wafer on the chuck](img/wet-bnc_lid_open.png)

The processor in the cell (`tools/assemble_cell.py`):

![Cell context](img/cell_context.png)

## 4. Chosen design

| Part | Description | Route |
|---|---|---|
| Reused CTS drive | bearing housing M03, seal block M04, tach disc M09, shaft J01, belt guard S02, motor 42BLR83 + BLD-305S driver (under the deck), pulleys, belt, bearings, lip seal: **unchanged parts**, turned by +40.2° about the spindle and raised 25 mm | Carvera / JLCPCB / SendCutSend / COTS as CTS |
| W02 drive plate | the CTS M02 drawing with its **outline trimmed** to the pod (the full plate reaches 1.7 mm past the tray front wall at any motor angle) | Carvera |
| W20 drive pod | HDPE, stadium R 40 round the spindle and R 25.7 round the motor, z 3–80, round turret over the motor to z 160 (PE pipe DN50); O-ring on the housing, PTFE lip seal on the shaft passage; inner volume 0.79 L [CAD] | Carvera (2 shells) + COTS |
| W05 chuck | PP-H Ø60 (CTS M05 outline, grooves inside r 26), seat z 150, skirt labyrinth over the bowl collar, PEEK inserts from below | Carvera |
| W06 bowl | PP-H Ø154/146, floor z 85–91 sloped to the drain at (−30, 58), rim z 136, collar to z 130, **−X hood to z 150 with a Ø50 stub** into the WET-EXH plenum port (slip fit, suction side), orifice ring W06b | Carvera (3 setups) |
| W07 lid + W08 block | CTS M07 outline (skirt Ø142/136 to z 127.5, 8.5 mm overlap) with 6 nozzle bosses: OX, IOD, ACE, IPA at r 6, DI fan at r 25, N₂/air knife; PP manifold block on top carrying **5 air-operated PTFE valves** whose outlets feed the nozzle bores | Carvera + COTS |
| Lid actuator and lock | CTS twin-rod cylinder family in the **65 mm** stroke (CTS uses 55; lid down when de-energised) on a PP riser 10 mm lower; **lock pin Ø10 spring-extended** into the lid arm plate (air retracts it, valve under the deck); coded IP67 lid switch on the cylinder's outboard face | COTS |
| Drain | PTFE convoluted coupling → W10 PP manifold → **4 NC air-operated PTFE valves** (OX, IOD, SOL, AQ) with reed position switches → 4 PFA 3/8 lines | Carvera + COTS |
| Rinse end-point | W11 PP sump (10 ml U-trap) on the AQ line with a K 0.1 cell (2 concentric 316 tubes; AQ only) + PT1000, read by an EZO-EC-class interface under the deck | Carvera + COTS |
| Supply | 4 round PP 250 ml bottles (Ø ≤ 64, ≤ 95 tall) with 3-port caps (PFA dip tube + foot check valve, gas, relief 0.45 bar(g)) in the WET-EXH drawers; DI from the bench aqueous station through a mixed-bed polishing cartridge | COTS |
| Pneumatics under the deck | 11 pilot 3/2 valves (5 dispense, 4 drain, knife, lock), 4 per-stream pot valves (3/2 exhausting), regulator 0.30 bar(g) + S9, V11 chuck vacuum (holds on de-energise), lid 5/2, 3 shuttle valves | COTS |
| Conduit and connector box | PP Ø26 conduit pod → arm-side wall at (285, 795, deck + 80) carries the harness and pilot tubes in cell air; connector box on the deck x 288–345, harness grommet at (340, 797) | COTS |

Mass **3.01 kg** ≤ 5 kg [L1]. Exports: `cad/export/WET-BNC.step` + `.glb` (lid closed); `cad/WET-BNC_lid-open.step`.
The CAD has no interference above 1 mm³ (11 intended overlaps: tube ends in their ports and the fits inherited from
the CTS STEPs) [CAD].

![W06 bowl](img/part_W06.png)
![W07 lid](img/part_W07.png)
![W05 chuck](img/part_W05.png)
![W20 drive pod](img/part_W20.png)
![W10 drain manifold](img/part_W10.png)

### 4.1 Carvera-milled parts (AGENTS.md 3b)
| Part | Stock | Setups | Critical tolerance vs Carvera | Machine time (carvera_rev1.py) |
|---|---|---|---|---|
| W06 bowl | PP-H 170 × 160 × 75 | 3 (dowels) | floor slope and Ø146 bore ±0.1: met; **wall pockets 60 deep > 4 × 1/8 in**: long-reach 1/8 in tool (LOC ≥ 25) from both sides | **35.2 h** (the queue driver, Q7) |
| W07 lid | PP-H 160 × 160 × 40 | 2 | skirt Ø142/136 ±0.2: met | 17.0 h |
| W20 pod (2 shells) | HDPE 180 × 85 × 45 × 2 | 4 | O-ring groove ±0.05: met; 36 deep pockets > 4 × D: long-reach tool | 9.3 h |
| W02 drive plate, R03, R04, R08, R09 | 6061 (CTS drawings) | 1–2 | H7 bearing bores of R03 by helical interpolation as CTS (hand reamer fallback) | 5.7 + 10.6 + 0.8 + 1.1 + 0.8 h |
| W05 chuck, W08, W09, W10, W11, W06b | PP-H | 1–2 | chuck seat skimmed on the assembled spindle | 1.9 + 1.3 + 0.8 + 1.2 + 1.2 + 1.0 h |

**Total 87.8 h**, queue class **P8** (wet processor tests: dispense timing, drain logic, end-point, pod purge; after
P4 proves the shared drive). With it the M3 Carvera load is late by 11 days in the base plan (`carvera-rev1.md`).
Lever (Q7): turn the bowl from PP-H tube Ø160 × 7 (~6 h instead of 35 h). Not on the Carvera: J01 shaft (316, turned:
JLCPCB, as CTS), S02 belt guard (bent sheet: SendCutSend, as CTS). Materials are all on the owner's Carvera list
(aluminium, PP, HDPE; no fiberglass). The tool set (5 tools) covers it: 1/8 in flat for roughing and pockets,
1/8 in ball for the floor slope and fillets, 1/16 in flat for the 0.8 mm vacuum and port details, plus a
long-reach 1/8 in flat for the bowl and pod walls — if the long-reach tool is not one of the five, it is the one to add.

### 4.2 Control, interlocks and segregation (R07, R11, R12, R13)
```
 WET PERMIT (ELC-PWR: airflow proven 30 s, leaks dry, WET lid closed, wet door, key not DEV) ─► WET valve rail 24 V
   ├─ pot valves P-OX, P-IOD, P-SOL, P-AQ (3/2 exhausting: off = bottle vented to the extracted cabinet, SF-12)
   ├─ dispense pilots V12 OX, V13 IOD, V14 ACE, V15 IPA, V23 DI ── air from: OX drain pilot, IOD drain pilot,
   │      SOL drain pilot (ACE, IPA), OR of all 4 drain pilots (DI)        ── and the lid-closed contact in the coil feed
   ├─ drain pilots V17 OX, V18 IOD, V24 SOL, V25 AQ ◄── 2-to-4 decoder (one coil at a time) ◄── enables:
   │      SOL enable = NOT AQX ; OX/IOD enable = NOT SLV ; WET-EXH waste-full switch per stream (SF-07)
   └─ knife V16
 Latches on the ELC-IOB expansion (discrete logic, power up SET):
   AQX set by the OX or IOD drain-open reed; reset by conductivity >= 1.2 MOhm cm for 5 s with the AQ drain open
   SLV set by the SOL drain-open reed; reset by the DI-flow timer (V23 on >= 20 s with the AQ drain open)
 Drive: 24 V motion rail ─► vacuum switch (SF-09) ─► lid switch closed+locked ─► WET PERMIT contact ─► IOB EN ─► BLD-305S
 Lock pin valve V26 coil ◄── IOB lock output AND hardware zero-speed (spindle tach, as CTS) AND driver EN off (SF-04)
 V11 chuck vacuum: 3/2, chuck on vacuum when de-energised + check valve (M-10); lid valve: 5/2, lid down when de-energised
```
![Drain valves: one of OX, IOD, SOL, AQ open at a time; the open valve and its stream highlighted](img/drain_valves.gif)

* **Exhaustive check** [E1]: every request sequence up to 3 steps (1.74 million, every drain/dispense/sensor state)
  leaves 0 cases where oxidiser or iodide reaches the solvent line or solvent reaches the oxidiser/iodide lines.
* A dispense needs an open drain, so the bowl never fills; the high-level sensor at floor + 2.5 mm (37 ml) stops
  dispense, 67 ml below the stub [J4].
* Fail states: power loss → lid down and locked, chuck on vacuum, pots vented, drains closed; air loss → lid stays down,
  every valve closes (spring return), pots vent; extraction loss → WET PERMIT drops ≤ 1 s, motor enable drops.

### 4.3 Default recipe (R21; owner PRC-RCP)
Au etch 4 ml KI/I₂, 60 s puddle at 0–60 rpm → spin-off to IOD drain → DI quench + rinse to 1.2 MΩ·cm (AQ) → Cr etch
4 ml CAN, 30 s → OX drain → rinse → acetone 3 ml × 2, 60 s → SOL drain → IPA 4 ml → DI flush 20 s (SLV reset) →
knife spin-dry at 3000 rpm 45 s → index → lid up. **7.6 min** per wafer [M2] (R21 ≤ 12).

## 5. Requirement trace

| Req | How it is met | Evidence |
|---|---|---|
| WET-BNC-R01 chemistries | 4 chemical lines (OX, IOD, ACE, IPA) + DI; wetted materials rated for each [C] | I |
| WET-BNC-R02 delivery | sealed round bottles, per-stream pot at 0.30 bar(g) (≤ 0.5), relief 0.45; air-operated PTFE valves ("solenoid valves" via 24 V pilots outside the vapour space, Q8); 3σ ±6.7–8.9 % on 3–4 ml [D1–D7] | A now, T (gravimetric) in 05 |
| WET-BNC-R03 spin / diverter | 0–3000 rpm on the CTS drive, torque margin 2.2× [B2], motor ≤ 1500 rpm [B3]; PP chuck Ø60; PP bowl (PVDF not used: acetone); 4 drain valves route each stream [E] | T |
| WET-BNC-R04 rinse / dry | DI spray to ≥ 1.2 MΩ·cm in 19 s [F1], conductivity cell in the AQ drain sump [F4–F6]; N₂/air knife at 3000 rpm | T |
| WET-BNC-R05 etch control | timed ±5 % (timing ±0.1 s); camera not allowed in the vapour space; fibre-optic option Q9 | T |
| WET-BNC-R06 materials | PP-H, PTFE, PFA, PEEK, HDPE, FFKM, 316 (AQ only) — all DR-05 / A-rated where they are wetted [C1] | I |
| WET-BNC-R07 interlocks | 4.2: dispense pilots on the WET valve rail behind the lid switch; leaks and airflow via WET PERMIT; waste full per stream (SF-07); motor enable on WET PERMIT, so the 30 s purge also gates the spin | T (SAF-HAZ IT-04/05/06/07/09/12) |
| WET-BNC-R08 ignition | motor, halls, tach sensor in the pod at cell pressure [I1–I4]; driver under the deck; no heater; only pneumatic actuators and sealed ≤ 24 V sensors in the vapour space [H8, K4] | I |
| WET-BNC-R09 WET-EXH interfaces | Ø154 at (195, 690); Ø50 stub into the plenum port, 19–30 m³/h over 20–50 Pa [H1]; bottles round 250 ml ≤ 95 tall (Q4); one drain line per stream through (150, 575) (raised tray bulkheads, Q3); only sealed sensors powered inside; DI and rinse waste outside | I |
| WET-BNC-R10 hand-off | [A5–A7, A12, A12b], [ARM] table in §3 and the full-cycle check §3.1: all rules met; A = 25 (Q6) | A now, D in 05 |
| WET-BNC-R11 lid | CTS lid logic; pneumatic lock pin locked unpowered, released only on zero speed + driver off; closing force 26.9 N ≤ 75 [G8] | T |
| WET-BNC-R12 vacuum | SF-09 switch in the enable; V11 holds vacuum on de-energise (coast 0.3 s) [G3, G7] | T |
| WET-BNC-R13 segregation | 4.2; 0 failing sequences of 1.74 M [E1–E5] | T, A |
| WET-BNC-R14 vapour | static acetone puddle 14.3 % LEL at 19 m³/h (3× EPA rate) [H3]; bounding whole puddle in 10 s: 9.9 % LEL in the WET-EXH duct, 14.4 % at the 100 m³/h trip [H5, H6]; **locally in the bowl stub up to 76 % LEL for ≤ 10 s during spin-off** [H4] (vapour space, no ignition source; thin item §9) | A, T |
| WET-BNC-R15 containment | 286 ml (bottle + lines + puddle) is 13.9 mm deep in the WET-EXH floor tray [J1]; pod walls and glands sealed above the 60 mm rim [J2]; tray-floor bulkheads raised (Q3) [J3]; bowl level trip [J4] | I, T |
| WET-BNC-R16 rotating parts | wafer SF 212, chuck SF 873 [G1, G2]; hold-down 16.8× [G3]; fragment 0.15 J vs 1.0 J (7×) [G5, G6]; belt guard S02 | A, T |
| WET-BNC-R17 compliance | §8 | A, I |
| WET-BNC-R18 envelope, mount, mass | [A1–A4]; stands in the floor tray on 3 bowl standoffs, the pod and the cylinder riser, located by the tray walls and 2 PP wedges, held by 2 thumb clamps on the tray rim (no holes below the spill level; ICD-01 deviation Q2); 3.02 kg [L1] | I, D |
| WET-BNC-R19 utilities | 17 valve coils under the deck (§4.2) + S9; 30 W peak on the 24 V motion rail [K2] | T |
| WET-BNC-R20 rinse water | polishing cartridge ≥ 5 MΩ·cm at the nozzle (air-equilibrated water is 1.25, only 4 % above the trip) [F2, F3]; PT1000 compensation [F5] | T |
| WET-BNC-R21 cycle time | 7.6 min [M2] | D |
| WET-BNC-R22 interface | §7 | T |

## 6. Interfaces and changes asked of other units
* **ICD-01:** no deck bolts — the unit stands in the WET-EXH floor tray (Q2); harness grommet at (340, 797) in the deck
  outside the cabinet (Q2).
* **ICD-03:** WET A = 25 (was a 40 proposal), heading 166°, 143 mm straight entry, 60 mm retreat, lift 25 (Q6).
* **ICD-07:** per-stream pot valves P-OX/IOD/SOL/AQ replace "pot supply valve + NO vent valve" (Q5); new valve numbers
  V23 (DI), V24/V25 (SOL/AQ drain: the ICD has V17–V18 for "3 waste"), V26 (lock), lid 5/2 for WET; 3 shuttle valves.
* **ICD-06:** `wet/0` = `spin/0` resources + `wet/0/dispense` (line, ml), `wet/0/drain` (stream), `wet/0/rinse`
  (to end-point or time), `wet/0/dry`, `wet/0/latch` (AQX, SLV state) and the refusals `E_NOTCLEAN`, `E_NODRAIN`.
* **ICD-09 / ELC-PWR:** motor enable through a WET PERMIT contact (in addition to the vacuum and lid contacts).
* **ELC-IOB:** expansion board: 2-to-4 drain decoder, AQX/SLV latches with the 1.2 MΩ·cm comparator and the 20 s DI
  timer, 4 drain reeds, bowl level, lock reed, lid switch, EZO-EC on I²C, zero-speed AND (CTS).
* **WET-EXH:** round supply bottles (Q4), raised PP pedestal with 8 bulkheads over the pass-through in the floor tray
  (Q3), a route for the AQ line and the DI line past the plenum front to the wet-side bulkheads (Q3), the Ø50 port
  socket takes the stub (slip fit, suction side).
* **CTS-SPN:** calcs B10 divides the spindle torque by the pulley ratio; the motor torque is ×2 the spindle torque
  (40 T motor → 20 T spindle). Corrected, the coater still passes (≈ 1.8× instead of 7.1×). Intake filed.

## 7. Calculations
`calcs/bnc_calcs.py` (A–M), `calcs/bnc_arm_check.py` (ARM-WEE head on main, PR #61). Sources in the code comments:
Cole-Parmer chemical compatibility database, Kalrez guide and Parker handbook (C); NIOSH NPG acetone 0004 and IPA 0359
(vapour pressure, LEL), EPA RMP guidance eq. D-1 × 3 (the SAF-HAZ/WET-EXH basis) (H); CTS-SPN calcs B, E (drive
assumptions, fragment capacity); WET-EXH calcs B2, E, G (flows, LEL basis, tray). **Assumptions to close in 04-build:**
valve response and jitter (D), DI cartridge spec, rinse mixing volume (F), PP–iodine coupon (C3), puddle spin-off
evaporation fraction (H4), BLD-305S low-speed behaviour (B4).

## 8. Safety and IEC/UL 61010-1 compliance (R17; ADR-0020: 61010-1 + 61010-2-010 + 61010-2-081)

| Clause | Hazard | Measure and number | Verification |
|---|---|---|---|
| 6 electric shock | — | 24 V DC only on the unit (ES1/SELV), driver under the deck [K1] | I |
| 7.3 moving parts | spinning chuck, belt, lid | lid locked until spindle 0 rpm + driver off (SF-04, PLr c); belt guard in the pod; lid closing 26.9 N [G8] | T (IT-04) |
| 7.7 expelled parts | wafer breaks at 3000 rpm | fragment 0.15 J vs 1.0 J (7×) [G6]; second barrier sub-enclosure + PC door | T (deliberate break, lid closed) |
| 9 fire / 13.2 explosion | acetone vapour | no ignition source in the vapour spaces: pod at cell pressure [I], pneumatic actuators, sealed ≤ 24 V sensors [H8, K4]; ≤ 25 % LEL in the exhaust [H3, H5, H6]; 30 s purge gates spin and dispense | A, T (IT-05) |
| 11.2–11.3 spillage, overflow | etchants, solvent | dispense only with its own drain open [E3]; bowl level trip [J4]; tray and drawers ≥ 110 % (WET-EXH) [J1] | I, T (IT-06) |
| 11.4 / 61010-2-081 chemicals | mixing oxidiser + solvent | segregation in hardware [E1]; one line, cap and bottle per stream | T |
| 13.1 poisonous gases | iodine, NOx | bowl exhausted 19–30 m³/h, inward 5.5 m/s at the lid gap [H1, H2] | A, T |
| 10.1 surface temperature | — | no heater; seal friction as CTS | T |
| 16 misuse | lid lifted by hand while spinning | pin holds until zero speed | T |

## 9. Thin margins and safety items (flagged)
* **Acetone in the bowl stub during spin-off: up to 76 % LEL for ≤ 10 s** if half the puddle evaporates off the wall
  [H4]. It is a vapour space with no ignition source and the duct stays at 9.9 % LEL [H5]; recipe lever: acetone
  spin-off at ≤ 300 rpm so the liquid drains (PRC-RCP), and 3 ml puddles. SAF-HAZ to confirm (Q10).
* **Air-equilibrated DI is 1.25 MΩ·cm against a 1.2 trip** [F2]: without the polishing cartridge the end-point is
  unreachable in practice. The cell reads the supply before every run.
* Joint margin 10.8° on the entry (rule 10) [A12b]; fork to the rim 5.2 mm in the point model (8.0 exact, rule 3) [ARM].
* Motor turret 3.7 mm to the tray side wall, 6.2 mm to the front wall [A11].
* Pod purge 5.4 volume changes in 30 s (rule ≥ 5) [I1].
* IPA dispense 3σ ±8.9 % (rule ±10 %): IPA viscosity changes 2 %/°C [D2].
* Bowl: 35 h on the Carvera (Q7).

## 10. Risks and open items for 04-build
* OI-1 air-operated PTFE valves: confirm response (40 ms assumed) and dead volume on the chosen listing; gravimetric
  calibration per line (D).
* OI-2 BLD-305S below 100 rpm motor speed (puddle agitation), as CTS OI-1; fallback static puddle.
* OI-3 PP–KI/I₂ coupon test (30 days) and PP–CAN.
* OI-4 rinse decay measured with the cell (mixing volume 3 ml assumed).
* OI-5 deep-pocket milling of the bowl and pod (long-reach tool) or the tube-stock lever.

## 11. Cost against the allocation (AGENTS.md 4a)
**BOM $2,034 vs allocation $900 (`00-program/bom/cost-allocations.md`); cell cost after spares $2,015.** MV study target
was $600. Price basis: estimates and listings (every line UNVERIFIED until quotes). Big lines: 9 air-operated PTFE
valves $405 (listing class $35–60 each), 15 pilot/pot valves $210, reused CTS drive/lid/vacuum set $589 (same parts as
CTS-SPN), conductivity interface $80, round bottles with caps $96, stock $130, PFA/PP lines, restrictors and fittings $280.
The $900 allocation assumed the coater plus $150 for valves, pot, cell and diverter; it did not count air-operated
valves (no powered valve allowed in the vapour space) or four drain valves (hardware segregation). Levers in Q1.

## 12. Questions (each with a recommendation)

| # | Question | Recommendation | To |
|---|---|---|---|
| Q1 | **Cost $2,015 per cell vs $900 allocation (+$1,115)**, MV target $600 not reachable with the safety rules | **Accept ~$2,000 for rev 1** and carry the levers into the MV study: (a) pot-only time-pressure dispense, no liquid valves (−$295, demo the ±10 % first); (b) share the CTS pot regulator (−$70); (c) sealed reed lid switch instead of the coded switch if SAF-HAZ accepts PL c with it (−$50); (d) offcut stock (−$60): ≈ $1,540. Below that the hazards would come back (powered valves in the vapour space or a shared drain path) | **owner** |
| Q2 | No deck bolts: the unit stands in the WET-EXH floor tray (ICD-01 type P / SYS-021 "≤ 4 bolts" deviation); harness grommet at (340, 797) | **Accept**: bolts would pierce the containment; tray walls + 2 wedges locate it (DR-02 3-2-1 against the tray), 2 thumb clamps on the rim; spin loads 1.6 N [G4] ≪ 9 N friction | PM (PGM-REQ, FRM-BAS) |
| Q3 | Drain and supply lines must cross the tray floor over the pass-through; AQ and DI lines must pass the plenum front | **WET-EXH adds** a PP pedestal with 8 PP bulkheads ≥ 24 mm above the tray floor [J3] and a 10 × 30 mm notch in the plenum front edge for the 2 aqueous lines | PM (WET-EXH intake) |
| Q4 | Pressurised supply bottles must be round (rectangular 60 mm panels see ~36 MPa at the relief) [D6] | **Replace** the 4 rectangular supply bottles of WET-EXH EXH-BOT with WET-BNC's round PP 250 ml bottles (WET-BNC-B01); waste bottles stay | PM (WET-EXH) |
| Q5 | ICD-07 7.5 names one pot supply valve + one NO vent valve; this design has a 3/2 exhausting pot valve per stream | **Accept** per-stream pots (no shared headspace between oxidiser and solvent, same SF-12 fail-vent), and the new valve numbers of §6 | PM (PGM-REQ, SAF-HAZ) |
| Q6 | ICD-03 WET approach A = 40 (proposal) collides with the raised lid; A = 20 passes 19.2 mm from the CTS lid on the entry | **A = 25 with the 65 mm lid stroke**, heading 166°, 143 mm straight entry, 60 mm retreat, lift 25 (whole path passes, §3) | PM (PGM-REQ, ARM-INT) |
| Q7 | The bowl takes 35 h of Carvera time and the M3 Carvera load is late by 11 d with it | **Turn the bowl from PP-H tube Ø160 × 7** (wall finished, floor welded/insert-machined: ~6 h), or send the bowl to an outside PP machining shop (a purchase: owner) | PM; owner only if outside machining |
| Q8 | R02 says "solenoid valves"; this design uses air-operated valves with 24 V solenoid pilots outside the vapour space | **Accept as meeting R02's intent** (WET-EXH-R10 forbids powered valves inside) | PM |
| Q9 | R05 end-point: timed ±5 % chosen; a passive fibre-optic reflectance probe in the lid (amplifier under the deck, ~$45) could detect Au → Cr | **Timed for rev 1**; fibre option at 05 if the TV-1 etch spread exceeds ±5 % | PM (PRC-RCP) |
| Q10 | Spin-off of acetone may take the bowl stub above the LEL for ≤ 10 s [H4] (duct ≤ 10 %) | **Accept** with the recipe rule (acetone spin-off ≤ 300 rpm, 3 ml puddles) and SAF-HAZ F-01 noting the bowl as a vapour space; confirm at M3 with a PID meter in the stub | PM (SAF-HAZ, PRC-RCP) |
| Q11 | R03 lists "PVDF/PP bowl"; PVDF is attacked by acetone | **PP only** for anything the solvent reaches (C2); add the note to R03 at the next PGM-REQ pass | PM (PGM-REQ) |
