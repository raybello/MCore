# WET-BNC · Spin-etch processor — Design

Plane: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC). Gate M3. Author agent:claude-wet-bnc, 2026-12-14.
Requirements: `../01-requirements/requirements.md` (R01–R22).
Every number comes from `calcs/bnc_calcs.py` → `calcs/bnc_calcs_output.txt` (section letters in brackets, e.g. [D2]),
from `calcs/bnc_arm_check.py` → `calcs/bnc_arm_check_output.txt` [ARM], or from `cad/bnc_cad.py` →
`cad/bnc_cad_output.txt` / `cad/cad_report.json` [CAD]. Shared parameters: `calcs/bnc_params.py`, which imports
`cts_params.py` (CTS-SPN) and `exh_params.py` (WET-EXH) instead of copying them. Calcs result: **45/45 checks pass**;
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
| Bowl exhaust | Ø32 floor port (CTS); **Ø50 side stub straight into the plenum port, Ø44 bellmouth throat flush with the bowl wall** | The plenum port is 8 mm from the bowl wall at (110, 690, deck + 120) [A2]. The stub needs the −X wall raised to z 150 over ±35°; that sector is outside the fork's reach (tine tips r 63.7 vs 73) [A8]. With the lid closed the flow is set by the skirt annulus in series with the throat: 4 mm annulus → 25.9–27.3 m³/h at the WET-EXH operating point [H1] |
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

### 3.0a Heading 169° with the real fork (post-review, PM-approved 2026-12-16, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

When the SW-ORC twin started carrying the real ARM-WEE fork (finding F3, layout E placement PR) the fork neck M01 passed
**2.32 mm** from the WET-EXH shutter at heading 166° (own-station rule 3). The heading is now **169°**; the seat
(195, 690, Z_s 150), A = 25, the 143 mm entry, release, 60 mm retreat and 25 mm lift are unchanged. Strict twin, no
allowance: neck → shutter **3.57 mm** (3), other stations **21.9** (20, link4 → PRS-MFR column), joint margin
**14.9°** (was 10.8°). Scan 162–176°: 168–170° pass; 172° fails on the PRS-MFR column (17.2), ≤ 164° on the shutter.
ICD-03 §3.4 and placements.yaml `handoffs` carry 169°. No hardware change; $0.

![WET-BNC place, heading 166° vs 169° (real ARM-WEE fork)](../04-build/img/retaught_wet_bnc_heading.png)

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

**Result: 0 red and 0 amber frames** (re-run after the PM review round 1 changes).

**Closed lid to bowl (PM review):** the 1.0 mm in round 1 (frame 10) was the Ø50 exhaust stub: it was modelled 1 mm proud
of the bowl inner wall (to r 72), so the closed skirt (outer r 71) passed 1.0 mm from its end. Fixed: the stub now ends
flush with the wall in an R6 bellmouth, and the skirt is Ø138 (outer r 69): the closed skirt has **4.0 mm radial gap** to
the wall and the stub (CTS: 2.0). The lid is centred by the twin-rod guide; rod/bushing play plus arm deflection is about
±0.5 mm (class value, feeler check at assembly), so the gap stays 3.5–4.5 mm, and the skirt still overlaps the rim by
8.5 mm with ≥ 3.6 m/s inward air at the proof flow [H2].

| Pair class | Minimum over the cycle | Rule |
|---|---|---|
| fork/wafer to the raised lid | 17.0 mm | ≥ 10 |
| fork/wafer to the cylinder, lock and switch | 9.7 mm | ≥ 3 |
| fork/wafer to WET-EXH wall/opening, tray, plenum | 9.0 mm | ≥ 3 |
| fork/wafer to WET-BNC bodies (bowl, chuck) | 8.0 mm | ≥ 3 |
| lid/pin to fixed parts | 3.0 mm (lock pin between the guide rods); closed skirt to bowl wall and stub **4.0 mm** | > 0.5 |
| lid/pin to the wafer on the chuck | 7.0 mm | > 0.5 |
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
| W21 base plate + W22 clamps | HDPE 6.35 plate (tray inner outline − 1 mm, cut-out round the WET-EXH pedestal) carrying the pod, bowl standoffs, cylinder riser and sump; located by the tray walls and 2 PP wedges; **2 PP C-clamps over the back tray rim** (the only side with room: 4.8 mm to the sub-enclosure wall), thumb screw from inside: **no hole in the tray** [N] | SendCutSend + Carvera |
| W20 drive pod | HDPE, stadium R 40 round the spindle and R 25.7 round the motor, z 9.35–80 on the base plate, round turret over the motor to z 160 (PE pipe DN50); O-ring on the housing, PTFE lip seal on the shaft passage; inner volume 0.73 L [CAD] | Carvera (2 shells) + COTS |
| W05 chuck | PP-H Ø60 (CTS M05 outline, grooves inside r 26), seat z 150, skirt labyrinth over the bowl collar, PEEK inserts from below | Carvera |
| W06 / W06F / W06C bowl (Q7 option B) | PP-H, OD 154 (≤ 157): **W06 wall ring** from PP-H pipe Ø160 × 14.6 (rim z 136, −X hood to z 150, Ø50 stub with an R6 bellmouth flush with the wall, inner lip r 62–73 at z 81–85 notched at the drain); **W06F floor disc** Ø145.8 × 14 from plate (floor sloped 2° to the drain at (−28, 54), drain boss, 3 leg bosses at r 50) sitting on the lip with a **radial FFKM O-ring** and 6 × M4 A4 screws from below (dry side); **W06C collar** Ø50/42 from PP-H pipe seated 4 mm in the disc on an FFKM O-ring. DI leak test of both joints before the first chemistry (build plan) | Carvera (≈ 14.5 h) |
| W07 lid + W08 block | CTS M07 outline with the skirt reduced to **Ø138/132** (4.0 mm radial gap to the bowl wall, CTS 2.0; z 127.5, 8.5 mm overlap) with 6 nozzle bosses: OX, IOD, ACE, IPA at r 6, DI fan at r 25, N₂/air knife; PP manifold block on top carrying **5 air-operated PTFE valves** whose outlets feed the nozzle bores | Carvera + COTS |
| Lid actuator and lock | CTS twin-rod cylinder family in the **65 mm** stroke (CTS uses 55; lid down when de-energised) on a PP riser 10 mm lower; **lock pin Ø10 spring-extended** into the lid arm plate (air retracts it, valve under the deck); coded IP67 lid switch on the cylinder's outboard face | COTS |
| Drain | PTFE convoluted coupling → W10 PP manifold → **4 NC air-operated PTFE valves** (OX, IOD, SOL, AQ) with reed position switches, mounted horizontally (outlets at z 53) → 4 PFA **1/4 in** lines falling ≥ 3° round the pod's +x side to the **WET-EXH bulkhead pedestal**, a 20 × 32 mm strip of the deck pass-through left free by the motor turret (Fw x −25…−5, y −127…−95, top 30 mm above the tray floor) | Carvera + COTS |
| Rinse end-point | W11 PP sump (10 ml U-trap) on the AQ line with a K 0.1 cell (2 concentric 316 tubes; AQ only) + PT1000, read by an EZO-EC-class interface under the deck | Carvera + COTS |
| Supply | 4 round PP 250 ml bottles (Ø ≤ 64, ≤ 95 tall) with 3-port caps (PFA dip tube + foot check valve, gas, relief 0.45 bar(g)) in the WET-EXH drawers; DI from the bench aqueous station through a mixed-bed polishing cartridge | COTS |
| Solvent hardware limits (PM review Q10) | **S-BX bowl-flow proof switch** (Dwyer 1910-00 class at the connector box, static tap in the stub, trips < 24 m³/h); **solvent rpm cap**: overspeed comparator on the spindle tach trips the driver enable above 120 rpm (firmware 100) whenever the SLV latch is set or the SOL drain or a solvent pilot is on; **dispense limiter**: 4.5 s hardware monostable on the ACE/IPA pilots and P-SOL | COTS + ELC-IOB |
| Pneumatics under the deck | 11 pilot 3/2 valves (5 dispense, 4 drain, knife, lock), 4 per-stream pot valves (3/2 exhausting), regulator 0.30 bar(g) + S9, V11 chuck vacuum (holds on de-energise), lid 5/2, 3 shuttle valves | COTS |
| Conduit and connector box | PP Ø26 conduit pod → arm-side wall at (285, 795, deck + 80) carries the harness and pilot tubes in cell air; connector box on the deck x 288–345, harness grommet at (340, 797) | COTS |

Mass **4.03 kg** ≤ 5 kg [L1] (made parts from the CAD plus bought parts per part, N1). Exports: `cad/export/WET-BNC.step` + `.glb` (lid closed); `cad/WET-BNC_lid-open.step`.
The CAD has no interference above 1 mm³ (11 intended overlaps: tube ends in their ports and the fits inherited from
the CTS STEPs) [CAD].

![W06 bowl](img/part_W06.png)
![W07 lid](img/part_W07.png)
![W05 chuck](img/part_W05.png)
![W20 drive pod](img/part_W20.png)
![W21 base plate in the tray (no holes), with the cut-out round the WET-EXH pedestal](img/part_W21.png)
![W10 drain manifold](img/part_W10.png)

### 4.1 Carvera-milled parts (AGENTS.md 3b)
| Part | Stock | Setups | Critical tolerance vs Carvera | Machine time (carvera_rev1.py) |
|---|---|---|---|---|
| W06 ring / W06F disc / W06C collar | PP-H pipe Ø160 × 14.6 × 75 / plate 15 mm / pipe Ø50 offcut | 3 / 2 / 1 | Ø146 bore and O-ring seat ±0.1: met; ring walls 37 mm per side from both ends with a long-reach 1/8 in end mill | **8.4 + 5.6 + 0.6 = 14.5 h** (was 35.2 h from a block) |
| W07 lid | PP-H 160 × 160 × 40 | 2 | skirt Ø142/136 ±0.2: met | 17.0 h |
| W20 pod (2 shells) | HDPE 180 × 85 × 45 × 2 | 4 | O-ring groove ±0.05: met; 36 deep pockets > 4 × D: long-reach tool | 9.3 h |
| W02 drive plate, R03, R04, R08, R09 | 6061 (CTS drawings) | 1–2 | H7 bearing bores of R03 by helical interpolation as CTS (hand reamer fallback) | 5.7 + 10.6 + 0.8 + 1.1 + 0.8 h |
| W05 chuck, W08, W09, W10, W11, W06b | PP-H | 1–2 | chuck seat skimmed on the assembled spindle | 1.9 + 1.3 + 0.8 + 1.2 + 1.2 + 1.0 h |

**Total 69.0 h** (queue class **P8**: wet processor tests, after P4 proves the shared drive). With it the M3 Carvera batch
finishes 11 days late in the base plan after the ARM-RCK merge (PR #68; `carvera-rev1.md`); the JLCPCB split that recovers it is an owner purchase the PM
is raising (not in any order here). Not on the Carvera: J01 shaft (316, turned: JLCPCB, as CTS), S02 belt guard
(bent sheet: SendCutSend, as CTS), W21 base plate (SendCutSend). Materials are all on the owner's Carvera list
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
   AQX set by the OX or IOD drain-open reed; reset by the DI-flow timer (as SLV) AND firmware conductivity
       >= 1.2 MOhm cm for 5 s with the AQ drain open (ELC-IOB HB5; PM Q1 on PR #70: the EZO-EC is digital)
   SLV set by the SOL drain-open reed; reset by the DI-flow timer (V23 on >= 20 s with the AQ drain open)
 Solvent limits (hardware, PM review Q10):
   S-BX bowl-flow switch (closed = bowl flow >= 24 m3/h) in series with the P-SOL coil, the ACE/IPA pilot coils and the
   SOL drain enable; dispense limiter (4.5 s monostable) on the ACE/IPA pilots and P-SOL
   overspeed comparator: tach > 120 rpm AND (SLV set OR SOL drain on OR solvent pilot on) -> driver EN off (latched)
 Drive: 24 V motion rail ─► vacuum switch (SF-09) ─► lid switch closed+locked ─► WET PERMIT contact ─► solvent overspeed
        trip ─► IOB EN ─► BLD-305S
 Lock pin valve V26 coil ◄── IOB lock output AND hardware zero-speed (spindle tach, as CTS) AND driver EN off (SF-04)
 V11 chuck vacuum: 3/2, chuck on vacuum when de-energised + check valve (M-10); lid valve: 5/2, lid down when de-energised
```
![Drain valves: one of OX, IOD, SOL, AQ open at a time; the open valve and its stream highlighted](img/drain_valves.gif)

* **Exhaustive check** [E1]: every request sequence up to 3 steps (1.74 million, every drain/dispense/sensor state)
  leaves 0 cases where oxidiser or iodide reaches the solvent line or solvent reaches the oxidiser/iodide lines.
* **Re-run for the ELC-IOB latch (PM Q1 on PR #70, [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)):** the
  conductivity sensor (EZO-EC) is a digital I²C module, so the "1.2 MΩ·cm comparator" cannot be hardware. ELC-IOB builds
  AQX reset = hardware DI-flow timer (V23 on with the AQ drain open, 24 s nominal, 21.6–26.4 s) **AND** firmware EC OK;
  SLV reset = the same timer. [E1a] runs every sequence of depth ≤ 3 from power-up **and** from a rinsed state (the
  second start reaches OX → rinse → SOL, which E1 from power-up alone could not): 0 failing of 3.49 M. [E1b] removes
  the EC check entirely: still **0 failing**. **Hardware-only guarantee:** with the firmware absent or wrong, the timer
  alone keeps the streams apart, because a timer rinse of ≥ 21.6 s exceeds the modelled 19 s to 1.2 MΩ·cm [F1] by
  ×1.14 (nominal 24 s: ×1.26). [E1c] shows what that rests on: if a timer rinse left residue (F1 wrong), 1152 of 3.49 M
  sequences would fail; the firmware EC check and the per-run DI inlet check are the second barrier for that case.
* A dispense needs an open drain, so the bowl never fills; the high-level sensor at floor + 2.5 mm (37 ml) stops
  dispense, 67 ml below the stub [J4].
* DI inlet check: before every run the cell rinses to the AQ drain with no wafer and reads the DI at the conductivity
  cell; < 5 MΩ·cm at 25 °C refuses the wet steps (`E_DI_QUALITY`) (site requirement, `gtm/docs/site-requirements.md`).
* Fail states: power loss → lid down and locked, chuck on vacuum, pots vented, drains closed; air loss → lid stays down,
  every valve closes (spring return), pots vent; extraction loss → WET PERMIT drops ≤ 1 s, motor enable drops.

### 4.3 Default recipe (R21; owner PRC-RCP)
Au etch 4 ml KI/I₂, 60 s puddle at 0–60 rpm → spin-off to IOD drain → DI quench + rinse to 1.2 MΩ·cm (AQ) → Cr etch
4 ml CAN, 30 s → OX drain → rinse → acetone 3 ml × 2, 60 s static → **IPA 4 ml onto the acetone puddle (IPA chase)** →
spin-off at ≤ 100 rpm to the SOL drain → DI flush 20 s at ≤ 100 rpm (SLV reset) → knife spin-dry at 3000 rpm 45 s →
index → lid up. **7.6 min** per wafer [M2] (R21 ≤ 12).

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
| WET-BNC-R14 vapour | **Worst case the hardware allows, at the bowl stub: 22.5 % LEL** (pure acetone, 120 rpm overspeed trip, dispense limiter, bowl flow at the 24 m³/h S-BX trip, 30 °C room, wafer + wall band + whole floor wet) [H4]; normal recipe with the IPA chase 13.1 % [H4n]; static puddle 11.3 % [H3]; duct 10.1 % bounding, 5.4 % at the airflow trip [H5, H6]; without the rpm cap 25–41 % at 200–500 rpm [H4s] | A, T |
| WET-BNC-R15 containment | 286 ml (bottle + lines + puddle) is 19.8 mm deep (the base plate displaces 231 ml) in the WET-EXH floor tray [J1]; pod walls and glands sealed above the 60 mm rim [J2]; tray-floor bulkheads raised (Q3) [J3]; bowl level trip [J4] | I, T |
| WET-BNC-R16 rotating parts | wafer SF 212, chuck SF 873 [G1, G2]; hold-down 16.8× [G3]; fragment 0.15 J vs 1.0 J (7×) [G5, G6]; belt guard S02 | A, T |
| WET-BNC-R17 compliance | §8 | A, I |
| WET-BNC-R18 envelope, mount, mass | [A1–A4]; W21 base plate in the floor tray, located by the tray walls and 2 PP wedges, 2 PP C-clamps over the back rim, no hole in the tray (Q2 approved); free-standing tip angle 36° (≥ 10°), spin reaction 7× under friction [N]; 4.03 kg ≤ 5 [L1] | I, D |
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
  timer, **solvent overspeed comparator (120 rpm, latched) and 4.5 s solvent dispense monostable**, S-BX input, 4 drain
  reeds, bowl level, lock reed, lid switch, EZO-EC on I²C, zero-speed AND (CTS).
* **WET-EXH:** round supply bottles (Q4), raised PP pedestal ≥ 30 mm with 8 bulkheads (4 × 1/4 in, 4 × 1/8 in, 8 mm
  pitch) in the **20 × 32 mm strip** of the pass-through left free by the motor turret (Fw x −25…−5, y −127…−95) (Q3), a route for the AQ line and the DI line past the plenum front to the wet-side bulkheads (Q3), the Ø50 port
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
| 9 fire / 13.2 explosion | acetone vapour | no ignition source in the vapour spaces: pod at cell pressure [I], pneumatic actuators, sealed ≤ 24 V sensors [H8, K4]; ≤ 25 % LEL at the bowl stub in every case the hardware allows (22.5 % worst, S-BX, rpm cap, dispense limiter) [H4] and in the duct [H5, H6]; 30 s purge gates spin and dispense | A, T (IT-05; PID check in the stub at M3) |
| 11.2–11.3 spillage, overflow | etchants, solvent | dispense only with its own drain open [E3]; bowl level trip [J4]; tray and drawers ≥ 110 % (WET-EXH) [J1] | I, T (IT-06) |
| 11.4 / 61010-2-081 chemicals | mixing oxidiser + solvent | segregation in hardware [E1]; one line, cap and bottle per stream | T |
| 13.1 poisonous gases | iodine, NOx | bowl exhausted 25.9–27.3 m³/h, ≥ 3.6 m/s inward at the skirt annulus [H1, H2] | A, T |
| 10.1 surface temperature | — | no heater; seal friction as CTS | T |
| 16 misuse | lid lifted by hand while spinning | pin holds until zero speed | T |
| 7.4 stability | unit tipping or moving in the tray | tip angle 36° free-standing, held by the tray walls and 2 rim clamps; spin reaction 1.6 N vs 11 N friction [N] | A, T |

## 9. Thin margins and safety items (flagged)
* **Acetone at the bowl stub, worst case the hardware allows: 22.5 % LEL (limit 25, margin 1.11×)** [H4]. The margin
  rests on the 120 rpm overspeed trip, the 24 m³/h S-BX proof and a 30 °C room. The normal recipe is at 13.1 % [H4n].
  Verify at M3 with a PID (photoionisation) meter in the stub: pure-acetone spin-off at 120 rpm with the bowl flow
  throttled to 24 m³/h. If the measurement exceeds 25 %, lower the hardware trip to 80 rpm (a resistor change).
* **Bowl flow 25.9 m³/h at the WET-EXH operating minimum against a 24 m³/h S-BX trip** (8 % margin) [H1]: a dirty WET-EXH
  filter or a weak site fan stops the solvent steps (fail safe, nuisance risk). Commission and log the bowl flow.
* **Air-equilibrated DI is 1.25 MΩ·cm against a 1.2 trip** [F2]: the polishing cartridge and the inlet check are site
  requirements now.
* Joint margin 10.8° on the entry (rule 10; accepted as thin by the PM, measure at the first teach) [A12b].
* Fork to the rim 5.2 mm in the point model (8.0 exact, rule 3) [ARM].
* Motor turret 3.7 mm to the tray side wall, 6.2 mm to the front wall [A11]; pedestal strip only 20 × 32 mm.
* IPA dispense 3σ ±8.9 % (rule ±10 %): IPA viscosity changes 2 %/°C [D2].
* Bowl: two sealed joints in the wetted bowl (Q7 option B): DI leak test before the first chemistry.

## 10. Risks and open items for 04-build
* OI-1 air-operated PTFE valves: confirm response (40 ms assumed) and dead volume on the chosen listing; gravimetric
  calibration per line (D).
* OI-2 BLD-305S below 100 rpm motor speed (puddle agitation), as CTS OI-1; fallback static puddle.
* OI-3 PP–KI/I₂ coupon test (30 days) and PP–CAN.
* OI-4 rinse decay measured with the cell (mixing volume 3 ml assumed).
* OI-5 bowl ring and pod walls need a long-reach 1/8 in end mill (37 mm per side).
* OI-6 verification plan (05): PID meter check of the acetone worst case at the bowl stub at M3 (PM round 2), S-BX
  trip at 24 m³/h, rpm trip at 120 rpm, dispense limiter, DI inlet check, bowl-joint leak test record.

## 11. Cost against the allocation (AGENTS.md 4a)
**BOM $2,136 vs allocation $900 (`00-program/bom/cost-allocations.md`); cell cost after spares $2,102.** The PM-review
fixes added $87: S-BX switch $55, W21 base plate $25, 1/4 in drain tubing −$8, FFKM O-rings for the two-part bowl $15. **Owner decision Q1 (2026-12-15,
[MCORE-210](https://plane.raybello.com/voltpak/browse/MCORE-210/)): about $2,000 per cell is accepted for rev 1**; the
levers below go to the MV cost-down study (cost-allocations.md, MV and overrun tables).

Price basis: estimates and listings, every line UNVERIFIED until quoted. Big lines:
* 9 air-operated PTFE valves: $405 (listing class $35–60 each);
* 15 pilot and pot valves: $210;
* reused CTS drive, lid and vacuum set: $589 (the same parts as CTS-SPN);
* conductivity interface: $80;
* round bottles with caps: $96;
* stock: $130;
* PFA/PP lines, restrictors and fittings: $272.

MV levers:
* time-pressure dispense without the 5 liquid valves: −$295, after a ±10 % demo;
* share the CTS pot regulator: −$70;
* reed lid switch instead of the coded switch: −$50;
* offcut stock: −$60.

Together these bring the cell to about $1,625.

## 12. Questions and decisions

PM review rounds 1 and 2, 2026-12-15 (PR #67), and the owner decision on Q1. Round 2 also accepted the restraint, the
4.0 mm lid gap and the DI cartridge. The 03-review gate is signed `raybello` under the owner delegation, as on PR #66.

| # | Question | Decision | Applied in |
|---|---|---|---|
| Q1 | Cost $2,102 per cell vs the $900 allocation | **Owner: about $2,000 accepted for rev 1**; the levers go to the MV study ([MCORE-210](https://plane.raybello.com/voltpak/browse/MCORE-210/)) | §11, cost-allocations.md |
| Q2 | No deck bolts: the unit stands in the WET-EXH floor tray | **Approved**, with a no-hole restraint and a stability check. Done: base plate, 2 wedges and 2 C-clamps over the back rim; tip angle 36°; spin reaction 7× under friction [N] | §4, calcs N, CAD W21/W22 |
| Q3 | Lines through the tray floor; aqueous route past the plenum | **Approved**: pedestal + plenum notch through the WET-EXH intake. The pedestal fits only a 20 × 32 mm strip beside the motor turret, so the drain lines are 1/4 in | §4, §6, intake MCORE-212 |
| Q4 | Round PP supply bottles | **Approved** | intake MCORE-212 |
| Q5 | One 3/2 exhausting pot valve per stream | **Approved** | intake MCORE-213 |
| Q6 | A = 25, 65 mm lid stroke, heading 166°, 143 mm straight entry, 60 mm retreat, lift 25 | **Approved**; joint margin 10.8° accepted as thin, measure it at the first teach | §3, intake MCORE-213 |
| Q7 | Which machine makes the bowl (no lathe on record) | **PM: option B** (two Carvera parts with an FFKM O-ring joint) with a DI leak test of the joint before the first chemistry. Detailed with the joint inside the Ø157 limit: wall ring + floor disc + collar, 14.5 h (§12.1) | §4, BOM, build plan |
| Q8 | Air-operated valves with 24 V pilots outside the vapour space | **Approved**; R02 reworded | requirements.md |
| Q9 | R05 end-point | **Approved**: timed ±5 % for rev 1 | — |
| Q10 | Acetone above the LEL at the bowl stub during spin-off | **Not accepted in round 1; the fix is accepted in round 2.** The 1.11× margin is accepted as thin, with the PID check at M3 in the verification plan. Fixed in hardware, worst case **22.5 % LEL** [H4]: S-BX bowl-flow proof ≥ 24 m³/h, solvent rpm cap 100 (trip 120), dispense limiter 4.5 s, 4 mm skirt annulus and bellmouth stub, IPA chase in the recipe | §4, §4.2, §9, calcs H |
| Q11 | PP only on the solvent path | **Approved**; noted in R03 | requirements.md |

### 12.1 Q7: how the bowl is made (no lathe on record)
The owner has the Carvera Air and no lathe, so "turned from tube" is not an option without a purchase. Hours use
`carvera_rev1.py` model M2 (1.2 cm³/min for plastics, +40 % finishing, 20 min per setup); ±50 %.

| Option | Machine | Hours | Cost | Notes |
|---|---|---|---|---|
| **A. One piece from a PP-H block 170 × 160 × 75** (current BOM) | Carvera Air | **35.2 h** | stock in WET-STK (≈ $60 of the $130) | 1,758 cm³ removed; wall pockets 45–60 deep need a long-reach 1/8 in end mill from both sides. With it, the M3 Carvera batch finishes 12 days late unless the script's JLCPCB split of 5 aluminium parts (+$375) is taken |
| **B. Two Carvera parts with an FFKM O-ring joint (PM decision)**: the W06 wall ring from PP-H pipe Ø160 × 14.6 with an inner lip; the W06F floor disc from 15 mm plate sits on the lip with a radial FFKM O-ring and 6 × M4 A4 screws from below (dry side); the W06C collar from PP-H pipe on its own O-ring. **Corrected from round 1**, where an outside screw flange would have broken the Ø157 limit | Carvera Air | **14.5 h** (`carvera_rev1.py`: ring 8.4 + disc 5.6 + collar 0.6) | ≈ $30 pipe and plate + $15 FFKM O-rings | Saves 20.7 h of the M3 shortfall (54 → 34 h). Two sealed joints in the wetted bowl: DI leak test before the first chemistry; the floor tray catches any weep |
| C. Outside CNC in PP (Xometry/Protolabs class) | outside shop | 0 Carvera h | ≈ $180–300 (ASSUMPTION, needs a quote), 10–15 d | Not on `fab-routes.yaml`: an owner purchase plus a PGM-REQ route entry |
| D. Buy a mini lathe | — | — | ≈ $600–900 | Not recommended: one part |

**Decision: B** (PM, round 2). The JLCPCB parts that recover the rest of the M3 shortfall are an owner purchase the PM
is raising; they are not in any WET-BNC order.
