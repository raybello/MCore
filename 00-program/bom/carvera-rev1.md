# Carvera Air rev-1 survey, milling queue and PRS bench test rig

PGM-BOM · Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM) · 2026-12-14 · source: main @ d737001 (incl. ARM-ATC, PR #58)

**Owner goal:** build and test the control systems sooner by milling rev-1 parts in house on the Makera Carvera Air
(route `mill-carvera`, `00-program/fab-routes.yaml`: 300 × 200 × 130 mm, 1/8 in shank tools, internal radius ≥ 0.8 mm,
dowel re-registration for two-sided parts).
**Owner material rule (2026-12-14):** the Carvera mills aluminium and other soft metals (brass, copper), HDPE, epoxy
(tooling board / cast epoxy) and hard plastics (POM, PEEK, PP, acrylic, PC, nylon); **no fiberglass** (no FR4 / G10 /
GFRP, so no PCB milling). Applied in `fab-routes.yaml` (7075 kept: aluminium alloys in general are allowed; nothing
dropped) and in the survey below.

> **Update 2026-12-14 (owner decision, Q4 accepted):** FST-BAS-M, DCK-BAR and MFR-108 go to **JLCPCB CNC**, order
> by 2026-12-18 ([ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md)). The route change is in each unit's
> build-stage `04-build/bom-changes.csv` (PRS-FST, PRS-DCK, PRS-MFR are at build), which `carvera_rev1.py` and
> `allocations.py` read. The Carvera queue drops from **379.8 h to 242.2 h** and meets M1 (18 h slack), M2 and M3.
> Cell cost +$278 (`cost-allocations.md`). JLC packages (STEP, drawing PDF, renders) are in each unit's
> `04-build/jlcpcb/`.

Calc: `calcs/carvera_rev1.py` → `calcs/carvera_rev1_results.md` (every row, every number). Rig CAD:
`test-rig/cad/rig.py` → `test-rig/cad/step/` (STEP + `rig_report.md`). Rig BOM: `test-rig/bom.csv`.

## 1. Result in one screen

* **The designs already chose the Carvera.** Of the 19 designed units, 63 part numbers (121 pieces) are already
  routed `mill-carvera`, all in legal materials (6061, PEEK, PP, HDPE). The survey of the 83 made parts on other routes
  (JLCPCB, SendCutSend, printing, machined COTS) finds **one A-class re-route (FRM-BAS-P05)**, no B, and 82 C
  (fiberglass PCBs, bent or oversize sheet, stainless, turned parts, printed parts that meet their requirement, and
  small flat parts that ship in an outside order that is needed anyway).
* **The bridge columns stay outside (C).** MFR-101 is 440 mm long. A split column on the Carvera would change PRS-MFR-R03
  (owner decision 22 names JLCPCB or SendCutSend) and puts a bolted joint in a bridge whose first mode has no margin
  (R09 ≥ 200 Hz; FEA 196–210 Hz, `metrology-frame/02-design/calcs/bridge_fea_results.md`). Not proposed.
* **What actually speeds up control testing is a bench rig (A-class, new):** a Carvera-milled base plate and two
  285 mm columns (MFR-101 section) that carry the **real** bridge plate, foot angles, dock, microscope, fine stage, chuck
  and scribe tool at their ICD-08 positions relative to the wafer, with the coarse stage left out (everything 70 mm
  lower). It takes the granite (LL-07) and the quote-blocked columns (LL-21) off the bring-up path for the fine stage,
  vision, dock and scribe force loop. Rig-only parts: **2.6 machine hours, $156** (program equipment).
* **Queue (after the JLCPCB route change):** 242 machine + setup hours for every Carvera part of one cell plus the
  rig at the assumed cutting rate (± 50 %, calibrate on the first parts). P1 (rig + the station parts it carries) is
  **57 h**; P2 coarse XY 24 h; P3 hotplate 23 h; P4 spin coater 77 h; P5 arm hand-off parts 34 h (incl. the ARM-ATC
  changer and 5 tool plates (spare tool removed 2026-12-14), all Carvera 6061 since PR #58); P6 fine-stage v1.0 metal 21 h; P7 6.7 h. Before the
  change it was 380 h (P1 116 h, P6 99 h).
* **One Carvera cannot keep up** (section 6a): at 6 h/day, 5 days/week the M1 batch alone needs 240 h against 120 h
  of machine time before 2027-01-24. **Split (owner-accepted 2026-12-14):** FST-BAS-M, DCK-BAR and MFR-108 (138 h) go
  to JLCPCB CNC (≈ $360 ESTIMATE, order by 2026-12-18, arrive ≈ 2027-01-02, ORD-018); the Carvera keeps 242 h and
  meets M1, M2 and M3.
* **Honest limits** (section 5): H7 bores and the dock's 4.00 −0.01 grooves need a reamer or a test coupon; flatness
  ≤ 0.02 mm needs a tram check or lapping; CUR-M05 (123 mm posts) cannot be end-tapped inside 130 mm of Z.

## 2. Method

1. Every unit `02-design/bom.csv` (19 designed units, all at stage build; WET-BNC, ARM-WEE and the other
   requirements-stage units have no BOM yet) and its CAD.
2. Each made part not on `mill-carvera` (plus machined-looking COTS such as the ARM-INT riser tube): envelope
   (sorted sizes vs 300/200/130), material vs the owner rule, and the reason it is or is not a Carvera part, from the
   unit's design.md, bom.csv notes and orders. Price and lead time from the bom.csv (TBD where it is not priced).
3. Each Carvera part: part volume from its STEP (OpenCascade), stock from the bom.csv note or bbox + margin, setups from
   the note, machine time from the model below, priority from the control-system test it unblocks.

**Machine-time model (assumptions, `calcs/carvera_rev1.py` M1–M6):** aluminium/brass roughing 0.40 cm³/min with a 1/8 in
flat end mill (1.0 mm DOC × 0.4 mm WOC × 1000 mm/min; feed and DOC from Makera's speeds-and-feeds entry for a 3.175 mm
flat end mill at 10 000 rpm, [wiki.makera.com/en/speeds-and-feeds](https://wiki.makera.com/en/speeds-and-feeds), read
through a search snippet, material of that row not visible; the radial step is an assumption); plastics 1.2 cm³/min;
+40 % finishing/drilling (≥ 10 min per setup); 20 min per setup; small pieces of one part number share a fixture.
Power check: 0.40 cm³/min ≈ 5 W of cutting power against a 200 W spindle, so the tool, not the spindle, sets the rate.
**Calibrate M1 on the first part** (RIG-BAS or MFR-102): every hour in this document scales with it.

## 3. Survey: parts on other routes (classes)

Full table with price, lead, envelope and material per row: `calcs/carvera_rev1_results.md` section S.

| Class | Parts | Why |
|---|---|---|
| **A** mill on the Carvera for rev 1 | **FRM-BAS-P05** WET pass-through cover, HDPE 100 × 60 × 3.18 (SendCutSend, TBD, 6 d) | Fits, legal material. Its holes are set by WET-EXH, and ORD-017 says to drop it from the deck order if they are not ready by the place-by date (2027-01-25). Milled in house from an HDPE offcut it no longer couples the deck order to WET-EXH. 0.5 h. |
| **A** (new) PRS bench test rig | **RIG-BAS**, **RIG-COL** × 2 | Section 4. |
| **C** stays | MFR-101 bridge columns (JLCPCB, est. $120 each, 15 d, quote pending, LL-21) | 440 > 300; split column conflicts with PRS-MFR-R03 / decision 22 and R09 has no margin for a joint (above). The rig removes it from the bring-up path instead. |
| **C** | CTS-J01 spindle shaft 316 SS (JLCPCB turning, $45, 12 d) | Stainless is not a Carvera material; turned g6 seats and Ra 0.4 seal zone need a lathe. Order early (bom note: by 2027-01-20). |
| **C** | All PCBs (PCB-BJP/ENC/BAD, DCK-PCB-12/20/HAL, T1S-SNS/PAD, A-/B-/ENC-PCB, LL-10, LL-22) | Fiberglass: excluded by the owner rule. |
| **C** | Sheet parts: deck plates, ELC-PWR tray/lid/barrier, FRM-ENC panels, FFU plenum, CUR canopy/sleeves/lid, CTS belt guard and bracket, FRM-BAS brackets, MFR-201 tray | Larger than 300 × 200 and/or bent; CUR-S03 is 304 SS (laser). |
| **C** | Flat parts that fit but ship in an order needed anyway: ARM-INT-P01/P02, FRM-BAS-P03 (deck order ORD-017; FRM-BAS design.md: milling the pedestal "would need 12.7 mm stock and an hour of owner time for no functional gain"), CTS-S04 (CTS order with the bent S02/S03), EXH-SHT/CDR/GDE/ORF (WET-EXH HDPE order with the 400 mm walls) | No test waits for them; milling saves no order and costs machine time. EXH-ORF: if the supplied Ø80.0 bore edge is not square (ISO 5167-2), re-cut it on the Carvera. |
| **C** | Printed parts (MCB tray, ELC-PWR boxes, FRM-ENC clips, CXY jigs and chain brackets, fine-stage MVP set, FST-SPA/SPC, T1S-CAP, OPT-BSI, OPT-NKA, ARM-INT clips/rest/carrier, CUR-P01, FRM-BAS grommets) | plan.md 5.1 cost rule (print unless metrology loop, hot or wetted) and 1-day turnaround. OPT-NKA's M25 × 0.75 thread is not millable with a 1/8 in tool without a thread mill. |
| **C** | ARM-INT-C01 riser tube (COTS cut to 193.65) | End faces need more than 130 mm of Z (ARM-INT design). |

No B-class re-route was found. One **existing** Carvera part needs a tweak (section 5, CUR-M05).

## 4. Recommended PRS bench test rig (pays off: 2.6 h and $156 for the rig-only parts)

![PRS bench test rig: rig base and two 285 mm columns (new), carrying the real MFR-108 bridge plate, MFR-102 foot angles, PRS-DCK dock, PRS-OPT microscope, PRS-FST (MCore parts; upstream v4 parts not in its STEP), PRS-CHK chuck and PRS-T1S docked; H_w 170 mm](img/rig_assembly.png)

| | |
|---|---|
| ![RIG-BAS](img/RIG-BAS.png) | ![RIG-COL](img/RIG-COL.png) |
| **RIG-BAS** 298.45 × 196.85 × 12.7, 6061 plate bought cut to size; 1.98 kg; 1 setup, 1.1 h | **RIG-COL** × 2, 44.45 × 101.6 × 285, 1.75 × 4 in bar saw-cut; 3.47 kg each; 2 setups, 1.6 h for both |

**Geometry (all from ICD-08 and PRS-MFR `calcs/params.py`; `test-rig/cad/step/rig_report.md`).** Rig frame = station
frame with the coarse stage left out: the fine-stage interface plane moves from z 70.0 to 0 (ICD-08 8.2), so
H_w = 170.0, bridge-plate underside = H_w + 32.5 = 202.5 (station nominal 272.5), dock bolts at H_w + 18 / + 30 =
188 / 200 (ICD-08 8.7), microscope pattern at H_w + 80 / + 160 (ICD-08 8.6). Every station part keeps its position
relative to the wafer surface. Columns at x = ±127.225, centred on y = 0 (ICD-08 8.8); the bridge plate uses its two
lower bolt rows (z 217.5 / 267.5; the third row, 115 mm up, needs a longer column). The base carries the ICD-08 8.4 fine-stage
pattern (3 × M4 + 2 × Ø4 H7 on R 60, Ø16 cable recess + 12 mm channel to −Y, 7 mm deep for the ≥ 7 mm passage) and
the eight M6 foot-angle holes of the granite inserts. Interference of the rig parts with all station parts: 0 mm³.
Fine stage to column inner face 27.6 mm (no coarse travel on the rig).

**What it lets the team test before the station exists** (granite LL-07 draft, place-by 2026-12-16; columns LL-21 quote pending):

| Test | Units | On the rig |
|---|---|---|
| Fine-stage closed loop (6-DOF moves, encoder read-back) under the microscope | PRS-FST, ELC-MCB, FW-MOT | yes |
| Vision: autofocus, fiducials, pixel scale with the OPT-GRID | PRS-OPT, SW-VIS | yes (H_w set by the stage, objective WD 34 unchanged) |
| Chuck vacuum and wafer seat, kinematic re-seat ≤ 5 µm (PRS-CHK-R06) seen by the camera | PRS-CHK, FW-IO | yes |
| Dock re-seat and tool presence (hall sensor), manual tool placement | PRS-DCK, PRS-T1S | yes |
| **Scribe force loop**: fine-stage Z raises the wafer against the docked stylus, T1S hall sensor closes the force loop | PRS-T1S, PRS-FST, FW-MOT, SW-CAM | yes |
| Coarse XY | PRS-CXY | **no**: the ICD-08 8.3 pattern needs 230 mm in Y and H_w 240 needs the 440 mm columns. Stage firmware bring-up (homing, hard stops, encoder read-out) runs with the stages on CXY-M01 on the bench; the encoder LUT calibration waits for the station |
| Arm hand-offs, spin coater, hotplate, interlocks | ARM-INT, CTS-SPN, CUR-HOT, ELC-PWR, FRM-ENC | no (own stations; queue P3–P5) |

**Limits (be honest).** The rig is a bring-up fixture, not the metrology frame: no stiffness or thermal claim (R04, R06,
R09 apply to the station only); expect a lower first mode (12.7 mm aluminium base instead of 50.8 mm granite, no
isolators) and do a tap test before using it for numbers. Column ends are saw-cut: check lean on the base with a square
and shim to ≤ 2 mrad (PRS-OPT-R14). The parts it carries are the station's own parts and move to the station when the
granite and columns arrive, so nothing is built twice.

**Rig BOM** (`test-rig/bom.csv`, program equipment in `cost-allocations.md`): RIG-BAS $50, RIG-COL 2 × $43, 4 levelling
feet $20 = **$156**, all ESTIMATE/ASSUMPTION (stock scaled by volume from CXY-M01 $25 and the DCK-BAR $25 bar allocation;
no supplier listing read). Screws: the station's own (MFR-308 kit).

## 5. Tolerances vs what the Carvera holds

Machine: runout < 0.01 mm, not for parts needing ±0.005 mm (plan.md 5.1); ≤ 4 × tool diameter per setup (DR-08,
PRS-MFR-R10); 130 mm Z includes tool and holder.

| Part | Critical tolerance (unit bom/design) | Carvera verdict | Action |
|---|---|---|---|
| DCK-BAR | vee groove width 4.00 −0.01 for a light pin press | at the ±0.005 class: not reliable by toolpath alone | cut a groove coupon first, adjust the wall offset, verify with the Ø4 pin; fallback: groove 4.00 +0.01 and pin retention by the clamp |
| CTS-M03 | two Ø19 H7 bearing bores, coaxial ≤ 0.01, 60 mm tall (bom note: breaks the 4 × D rule, bored from both ends on dowels) | H7 (0/+0.021) by helical interpolation is marginal; coaxiality from two setups depends on the dowels | rough to Ø18.9, finish with a Ø19 H7 hand reamer through both bores in one pass |
| CUR-M01, CTS-M01 | L1 Ø8 H7 hole, L2 Ø8 H7 slot (ICD-01 type P) | marginal by interpolation | Ø7.9 + Ø8 H7 hand reamer; slot width checked with an Ø8 gauge pin |
| CUR-M02 | top flat ≤ 0.02 mm over Ø100 | depends on the spindle tram over 150 mm | indicator check of the tram before the finishing pass; fallback: lap like CHK-BOD |
| CXY-M03 | five riser pads coplanar ≤ 20 µm in one setup (R13) | depends on tram over 140 mm | same tram check; measure on the granite with an indicator |
| CHK-BOD | Ø80 seat, lapped (bom note) | yes: milled then lapped 9/3 µm | as designed |
| FST-TOP, T1S-BPL | Ø5.98 reamed for 6.000 mm ball press fit | yes with a reamer | as designed |
| CXY-M04 | 26 bores Ø3.05, position ±0.02 | yes (bores by 3 mm drill + 3.05 reamer, bom note) | as designed |
| MFR-108 | microscope face flat and square ≤ 2 mrad, shim allowed (ICD-08 8.6) | yes | as designed |
| **CUR-M05** (B-class tweak) | Ø12 post 123 mm long, "ends faced and tapped" M4 | **no**: a 123 mm part standing on end leaves < 7 mm of Z for tool and holder | cut Ø12.7 rod to length, face and tap the ends by hand in a tap guide (or turn it at JLCPCB); intake filed on CUR-HOT |
| FST-BAS-M | 3 inclined cap faces (35.26°) | yes with a printed fixture or 3-D finishing (bom note), but **78 h** from a 150 × 150 × 65 block | use the bom's alternative (3 bolted pedestals) if the v1.0 base is needed early |
| MFR-101 (rig: RIG-COL) | column end square (datum on the granite) | not on the Carvera (end face of a 285/440 mm part) | rig only: saw-cut + shim; station: JLCPCB/SendCutSend |

## 6. Prioritized milling queue

Full per-part table: `calcs/carvera_rev1_results.md` section Q. Hours = machine + setup, model M1–M6.

| # | Priority / unblocks | Parts (in order) | Hours |
|---|---|---|---|
| 0 | **P0 frame and enclosure kit 1** (owner goal 2026-12-14: build the cell structure now; FRM-BAS 04-build `build-plan.md`, [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | BAS-J01 band-hole drill guide, BAS-J02 tap guide block, ENC-G01 door gussets × 8 | 7.3 |
| 1 | **P1 PRS bench rig**: fine-stage loop under the microscope, vision, chuck, dock, scribe force loop | RIG-BAS, RIG-COL × 2, MFR-102 × 4, FST-TOP, CHK-BOD, CHK-LOC × 6, OPT-BP, OPT-BODY, DCK-CUP, T1S-BPL, T1S-FRM, T1S-MOV, T1S-CLF/CLM × 2 each, T1S-CRT × 5, T1S-SBK (MFR-108 and DCK-BAR from JLCPCB, ORD-018) | 57.2 |
| 2 | **P2 coarse XY** firmware bring-up (gated by LL-02 / the PBC call; CXY-M01 not before stage receipt inspection, bom note) | CXY-M01 … M08 (M09/M10 only with the MGN add-on, +3.4 h) | 24.0 |
| 3 | **P3 hotplate**: heater PID, independent over-temperature cutoff (DR-10), cooling jets, lid | CUR-M01 … M07 (M05 per section 5) | 22.5 |
| 4 | **P4 spin coater**: BLDC speed loop + tach, chuck vacuum, lid interlock (CTS-J01 shaft from JLCPCB gates it) | CTS-M01 … M11 (bowl M06 26 h and lid M07 17 h dominate) | 77.1 |
| 5 | **P5 arm hand-offs**: tool changer (ARM-ATC, PR #58), wafer fork (ARM-WEE, PR #61), teach pin (ARM-INT R04), station kinematic deck seats | ATC-M01/M02/M03/M06, ATC-M04 × 3, ATC-M05, ATC-TP × 5, WEE-FIX, WEE-M01, WEE-M02, WEE-P01 × 6, ARM-INT-P05, MFR-202 × 3, MFR-203/204/205, WIO-CAS carrier + base plate (CAS-M01 × 5, M02 × 12, M03, M04, M06, B01 × 20, B02 × 10), WIO-PAL (PAL-M01…M07), rack (ARM-RCK) RCK-M01 × 4, RCK-M02, RCK-M04, RCK-M05 × 4 | 125.1 |
| 6 | **P6 fine stage v1.0** metal (after the printed MVP works, PRS-FST-R08) | FST-EEA-M, UP-BB/EE/MH/MM-M (FST-BAS-M from JLCPCB, ORD-018) | 20.8 |
| 7 | **P7** no control dependency | FRM-BAS-P05 (A), EXH-BLK × 16 | 6.7 |
| 8 | **P8 wet processor** (WET-BNC, [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)): dispense timing, drain segregation logic and latches, conductivity end-point, pod purge; its drive is the CTS-SPN drive proven in P4 | WET-W07 lid (17.1 h), WET-R03 bearing housing (10.6 h), WET-W20 pod (9.4 h), bowl in 3 parts (Q7 option B: W06 ring from PP-H pipe 8.4 h, W06F floor disc 5.6 h, W06C collar 0.6 h), WET-W02, W05, W08–W11, W06B × 2, W22 × 2, R04, R08, R09 | 69.0 |
| | **Total** (options excluded) | | **249.5** with the P0 kit-1 jobs (242.2 without; 379.8 before the route change) |

Re-run 2026-12-14 for the ARM-WEE design ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/), PR #61): +35.5 h in P5 (neck WEE-M01 23.0 h from a 76 mm bar, fixture 7.2 h, paddle 4.1 h, 6 pads 1.3 h). The Carvera queue is now **285.0 h** with the P0 kit-1 jobs and still meets M3 (2027-03-03 on the JLCPCB-split schedule, `calcs/carvera_rev1_results.md`).

Re-run 2026-12-14 for PRS-T1S rev B (side slide-in dock, [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/), PR #65): new T1S-ADB adapter (0.66 h), smaller T1S-FRM (2.07 → 1.68 h) and T1S-SBK; the queue is **285.2 h** (+0.2 h in P1).

Re-run 2026-12-14 for the WIO-CAS and WIO-PAL designs ([MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/), [MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)): +39.5 h in P5 (WIO-CAS 24.7 h: 5 shelves, 12 spacers, 2 carrier plates, the WIO base plate, 30 ESD-PEEK buttons and stops; WIO-PAL 14.8 h: chuck, spindle housing, motor tower plates, CCD block, sub-plate, stem, LED post). The queue is **324.7 h** and still meets M3 (2027-03-12 on the JLCPCB-split schedule, `calcs/carvera_rev1_results.md`).

Re-run 2026-12-14 for the ARM-RCK design ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)) and the owner's 5-tool decision ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)): +16.7 h in P5 (5 yokes finished from SendCutSend blanks 3.3 h, 4 rack collars 12.1 h, accessory block 1.3 h) and −0.6 h for one tool plate fewer (ATC-TP × 5). The queue is **340.8 h** and still meets M3 (2027-03-16).

Re-run 2026-12-14 for the WET-BNC design ([MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)): **+87.8 h in a new class P8** (14 parts; the PP-H bowl alone 35.2 h from a 170 × 160 × 75 block, the lid 17.0 h). The queue is **412.5 h** (options excluded). With the owner's route change the M3 batch (197.3 h) now finishes **2027-04-01, 11 days after M3** (`calcs/carvera_rev1_results.md` C, A2). The script's further split (WEE-M01, WET-R03, ARM-INT-P05, WEE-FIX, WET-W02 to JLCPCB, +$375) brings M3 back on time (2027-03-19). The cheaper lever, open as WET-BNC design Q7: turn the bowl from PP-H tube Ø160 × 7 so only the floor, hood and stub are milled (~6 h instead of 35 h), which alone recovers 29 of the 52 h. Tools: the five tools of the current set (spare removed) cover the WET parts except the 60 mm deep bowl and pod walls, which need one long-reach 1/8 in end mill (LOC ≥ 25 mm).

Re-run 2026-12-15 for the WET-BNC PM review round 1: +1.8 h (2 PP rim clamps W22). Queue **414.3 h**; the M3 batch (199.1 h) finishes 12 days late with the route change. WET-BNC design Q7: the owner has no lathe, so the bowl options are A (one block, 35.2 h, current), **B (two parts from PP-H plate, ≈ 12 h, recommended)**, C (outside CNC, owner purchase). B cuts the M3 shortfall from 54 h to ≈ 31 h; the rest still needs part of the script's JLCPCB split.

Re-run 2026-12-15 for the WET-BNC PM review round 2: Q7 option B decided (PM). The bowl is a wall ring from PP-H pipe Ø160 × 14.6 plus a floor disc and a collar, joined with FFKM O-rings (`carvera_rev1.py` TUBE stock): 14.5 h instead of 35.2 h. P8 is now **69.0 h**, the queue **393.6 h**. The M3 batch (178.4 h) finishes 8 days late with the route change. The remaining JLCPCB split (WET-R03, WEE-M01) is an owner purchase the PM is raising; it is not in any order.

Re-run 2026-12-15 after merging ARM-RCK (PR #68) into WET-BNC (PR #67): both units' parts are in the queue, which is **409.7 h**. The M3 batch (194.5 h) finishes **2027-04-01, 11 days late** (short 50 h) with the route change. The script's further JLCPCB split brings it back on time (2027-03-18); that split is an owner purchase the PM is raising.

Re-run 2026-12-15 for the **M3 JLCPCB split (owner decision, PM item 25; [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md))**:
WEE-M01 (23.0 h), RCK-M05 × 4 (12.1 h), WET-R03 (10.6 h) and ARM-INT-P05 (10.2 h) move to JLCPCB CNC in their units'
`04-build/bom-changes.csv`, and WEE-FIX (7.2 h, the neck's angle fixture) is not made while the neck is at JLCPCB. The
queue is **347.8 h** (with the drive-plate tapped holes and the seal-block floor change, owner decision on PR #71, and the ELC-IOB parts merged from main);
the M3 batch (132.5 h) finishes **2027-03-17, on time** (360 h capacity, 12 h slack). CTS-SPN's
CTS-M03 (same drawing as WET-R03) stays on the Carvera (PM: M2 is on time without it); it is an optional ORD-018 line.

Inside P1, mill the cheap rig parts first (2.6 h); the bridge plate (MFR-108) and the dock bar (DCK-BAR) arrive from
JLCPCB about 2027-01-02 and are fitted to the rig then. The longest P1 jobs left on the Carvera are OPT-BODY (18 h)
and OPT-BP (12 h). The safety interlocks (ELC-PWR, FRM-ENC) need no Carvera part: their boxes are printed and their
switches are COTS.

## 6a. Capacity: one Carvera against the gates

Full tables: `calcs/carvera_rev1_results.md` section C (same script, so they move with the BOMs and the rate).

**Assumptions:** the owner runs the Carvera about **6 h a day, 5 days a week**; machining starts 2026-12-22 (P1 stock
ordered 2026-12-15, 7 d); no machining on 2026-12-24/25/31 and 2027-01-01. Batches run in gate order: M1 (2027-01-24)
= P1 + P2 + P6, M2 (2027-02-21) = P3 + P4 + EXH-BLK, M3 (2027-03-21) = P5 + FRM-BAS-P05. MV (2027-03-07) is the visual
mock-up freeze: no part is due at it.

| Gate | Hours due | Carvera only: finishes | Carvera only | With the split: finishes | With the split |
|---|---|---|---|---|---|
| M1 2027-01-24 | 246.8 (incl. P0 7.3) | 2027-02-23 | **late 30 d** (short 127 h) | 2027-01-21 | on time (11 h slack) |
| M2 2027-02-21 | 105.8 | 2027-03-18 | **late 25 d** | 2027-02-15 | on time |
| MV 2027-03-07 | 0 | (2027-03-18) | Carvera still busy | 2027-02-15 | free |
| M3 2027-03-21 | 34.5 | 2027-03-26 | **late 5 d** | 2027-02-23 | on time |

**Where it cannot keep up:** the M1 batch. Its three biggest jobs are FST-BAS-M (78 h, the v1.0 fine-stage base from a
150 × 150 × 65 block), DCK-BAR (38 h from a 38.1 × 76.2 bar) and MFR-108 (21 h). Every later gate slips only because
M1 overflows into it.

**Moving them to JLCPCB CNC** (route `jlcpcb`: 6061 is on its material list; PP, PEEK and HDPE are not, so the CTS
bowl and lid, the chemistry parts and the PEEK parts cannot go):

| Part | Carvera hours saved | JLCPCB ESTIMATE | Order by | Arrives (15 d) | CNY rule (China orders by 2027-01-15, plan.md 10.2 / R11) |
|---|---|---|---|---|---|
| FST-BAS-M | 78.4 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| DCK-BAR | 37.8 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| MFR-108 | 21.4 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| **Total** | **137.6** | **≈ $360** | | | |

Basis: no JLCPCB price was read. JLCPCB says CNC prices and lead times come from an upload quote with manual review
([jlccnc.com ordering guidelines](https://jlccnc.com/help/article/cnc-machining-ordering-guidelines)) and lists 6061 at
"as fast as 3 days" production ([jlc3dp.com/cnc-machining](https://jlc3dp.com/cnc-machining)). The $120 per part and the
15 days door to door are the repo's own JLCPCB estimates for MFR-101 ($120, 15 d) and CTS-J01 ($45, 12 d), all
UNVERIFIED. The units already carry stock for these parts (MFR-108 $45, DCK-BAR in the $28 PRS-DCK allocation,
FST-BAS-M in the $60 PRS-FST allocation), so the extra spend is roughly **$360 − $100 ≈ $260**, prototype only, not
yet in `cost-allocations.md` (the unit BOMs are at build; it goes in with the route change once quoted).

**Recommended split (owner-accepted 2026-12-14; order draft [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md)):**
1. **JLCPCB:** FST-BAS-M, DCK-BAR, MFR-108. Upload the STEP files with drawings by 2026-12-18. On DCK-BAR, call out
   the 4.00 −0.01 groove width; JLCPCB confirms it in manual review, which also removes the Carvera's weakest
   tolerance (section 5). MFR-108 arrives in time for the rig.
2. **Carvera (242 h):** everything else in the queue order, starting with the rig (2.6 h) and MFR-102.
3. **If the measured rate is slower than assumed:** time the first parts (Q2). The M1 slack is 18 h, about 18 % of the
   102 h left on the Carvera for M1. If the first parts run more than about 15 % slower, also send OPT-BODY (18 h) and the UP-*-M set (21 h)
   to JLCPCB. Decide by 2027-01-05 so they still arrive before M1 and well before the CNY cut-off.
4. Keep the spin-coater PP bowl and lid (43 h) on the Carvera. No outside route on `fab-routes.yaml` makes PP parts,
   and M2 has 32 h of slack with the split.

## 7. Stock list (one cell + rig)

| Material | Pieces | Stock volume | Mass | Cost basis (existing lines, no new prices) |
|---|---|---|---|---|
| 6061 aluminium plate/bar/round | 82 | 8 209 cm³ | 22.2 kg | per-part stock in PRS-CXY ($68), PRS-MFR (MFR-102/108/202–205, $91), PRS-OPT ($25) bom.csv; allocations for PRS-FST ($60 incl. small parts), PRS-CHK ($32), PRS-DCK ($28), PRS-T1S ($30), ARM-INT-P05 ($5); ARM-ATC ATC-STK ($30: Ø63.5 round + 6.35 plate); CTS-STK $120 and CUR-STK $70 (mixed); rig $136 |
| PP block | 3 | 2 647 cm³ | 2.4 kg | in CTS-STK (160 × 160 × 60 + 160 × 160 × 45) |
| HDPE | 18 | 685 cm³ | 0.65 kg | CTS-STK (tray), WET-EXH EXH-BLK allocation $10, FRM-BAS-P05 offcut |
| PEEK rod/plate | 13 | 121 cm³ | 0.16 kg | CTS-STK (Ø65 rod), CUR-STK (Ø12.7 rod), PRS-CHK allocation |

Buy for P1 first: 6061 plate 11.75 × 7.75 × 0.5 in (RIG-BAS), 1.75 × 4 in 6061 bar 2 × 285 mm (RIG-COL), 3 × 2 × 1/2 in
angle 4 × 44.45 mm (MFR-102), 1/2 in plate 100 × 100
(CHK-BOD) and 65 × 65 (FST-TOP), 6 mm PEEK offcut (CHK-LOC), small 6061 blocks for OPT-BODY (95 × 60 × 75),
OPT-BP (95 × 25 × 125) and the T1S parts.

## 8. Fab-route and BOM changes, and where they were filed

All 19 designed units are at stage **build**, so their `02-design/bom.csv` is not edited here (AGENTS.md 3: write only in
the current stage folder). Changes go to each unit as Plane intakes:

| Unit | Change | Intake |
|---|---|---|
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | FRM-BAS-P05 sendcutsend → mill-carvera (HDPE offcut, cut after WET-EXH sets the holes); drop it from ORD-017 | [MCORE-176](https://plane.raybello.com/voltpak/browse/MCORE-176/) |
| CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)) | CUR-M05: end facing/tapping does not fit 130 mm Z; rod cut + hand tap; CUR-M01/M02 reamer and tram | [MCORE-177](https://plane.raybello.com/voltpak/browse/MCORE-177/) |
| CTS-SPN ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) | CTS-M03 bores and CTS-M01 L1/L2: reamer finish (section 5) | [MCORE-178](https://plane.raybello.com/voltpak/browse/MCORE-178/) |
| PRS-MFR ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) and PRS siblings | mill MFR-102/108 first and use them on the bench rig; DCK-BAR groove coupon; CXY-M03 tram check | [MCORE-179](https://plane.raybello.com/voltpak/browse/MCORE-179/) |
| PRS-FST, PRS-DCK, PRS-MFR ([MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/), [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/), [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) | **Done (2026-12-14, owner decision):** FST-BAS-M, DCK-BAR, MFR-108 mill-carvera → jlcpcb in each unit's `04-build/bom-changes.csv` and build plan; JLC packages in `04-build/jlcpcb/`; order [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md) | noted on [MCORE-179](https://plane.raybello.com/voltpak/browse/MCORE-179/) |
| ARM-WEE, ARM-RCK, WET-BNC, ARM-INT, CTS-SPN ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/), [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/), [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/), [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/), [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) | **Done (2026-12-15, owner decision):** WEE-M01, RCK-M05, WET-R03, ARM-INT-P05 mill-carvera → jlcpcb, WEE-FIX qty 0, WEE-STK without the neck bar, CTS-M03 note (same drawing as WET-R03, stays on the Carvera) in each unit's `04-build/bom-changes.csv`; JLC packages in `04-build/jlcpcb/` | [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/), owner item [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/) |

Done in this PR: `fab-routes.yaml` materials (owner rule), AGENTS.md 3b (Carvera-first rule for rev-1 designs, every
design lists its Carvera parts), the unit design template, the rig (CAD, BOM, renders), the cost model
(`allocations.py` reads `test-rig/bom.csv`: program equipment +$156; cell unchanged at $19,137).

## 9. Decisions and questions

| # | Question | Status |
|---|---|---|
| Q1 | Build the PRS bench rig (2.6 h, $156) and run P1 first? | **Recommended by the Project Manager (2026-12-14).** The $156 purchase is the owner's: a `[YOU]` owner-action item is raised when the build starts. |
| Q2 | Time the first parts (RIG-BAS, MFR-102) to calibrate the cutting rate | **Accepted (2026-12-14).** The queue and section 6a are re-run with the measured rate. |
| Q3 | Keep MFR-101 on JLCPCB/SendCutSend (decision 22)? | **Accepted (2026-12-14).** |
| Q4 | Send FST-BAS-M, DCK-BAR and MFR-108 to JLCPCB CNC (≈ $360 ESTIMATE, order by 2026-12-18)? | **Accepted by the owner (2026-12-14).** Order draft [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md); the owner places it. Cell cost +$278. |
| Q5 | Send WEE-M01, RCK-M05 × 4, WET-R03 and ARM-INT-P05 to JLCPCB CNC too (≈ $465 ESTIMATE) so M3 is on time? | **Accepted by the owner (2026-12-15, PM item 25).** Added to [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md) (7 parts, ≈ $840 incl. hard anodize on ARM-INT-P05, order by 2026-12-18). Cell cost +$407 (+$10 bearing sleeves), program equipment +$55. Open-seat housing accepted with the matching drive-plate holes and bearing retention (PR #71). M3 on time (2027-03-17). |
