# Carvera Air rev-1 survey, milling queue and PRS bench test rig

PGM-BOM · Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM) · 2026-12-17 · source: main @ 91f753e (full post-PR-#60 sweep: all M3 units + PRS-DCK rev B, ARM-INT park cradle, CTS-SPN layout E, CUR-HOT M02 root-cut fix, ARM-RCK plate C move)

**Owner goal:** build and test the control systems sooner by milling rev-1 parts in house on the Makera Carvera Air
(route `mill-carvera`, `00-program/fab-routes.yaml`: 300 × 200 × 130 mm, 1/8 in shank tools, internal radius ≥ 0.8 mm,
dowel re-registration for two-sided parts).
**Owner material rule (2026-12-14):** the Carvera mills aluminium and other soft metals (brass, copper), HDPE, epoxy
(tooling board / cast epoxy) and hard plastics (POM, PEEK, PP, acrylic, PC, nylon); **no fiberglass** (no FR4 / G10 /
GFRP, so no PCB milling). Applied in `fab-routes.yaml` (7075 kept: aluminium alloys in general are allowed; nothing
dropped) and in the survey below.

> **JLCPCB CNC split (owner decisions 2026-12-14 Q4 and 2026-12-15 Q5, [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md)):**
> Seven 6061 parts — **M1:** `FST-BAS-M`, `DCK-BAR` (rev B), `MFR-108` (138.3 h); **M3:** `WEE-M01`, `RCK-M05` × 4,
> `WET-R03`, `ARM-INT-P05` (55.9 h, plus `WEE-FIX` 7.2 h not needed) — go to **JLCPCB CNC**, order by 2026-12-18
> ([MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/)). Each route change lives in its unit's
> `04-build/bom-changes.csv`, which `carvera_rev1.py` and `allocations.py` read. The Carvera queue drops from
> **544.2 h to 350.0 h** and meets **M1** (10.6 h slack), **M2** (24.6 h cumulative slack) and **M3** (10.0 h cumulative
> slack) at 6 h/day, 5 days/week. All seven JLC packages (`*.step`, `*.pdf`, renders) are in each unit's `04-build/jlcpcb/`
> and verified against latest `main` CAD with zero geometric drift.

Calc: `calcs/carvera_rev1.py` → `calcs/carvera_rev1_results.md` (every row, every number). Rig CAD:
`test-rig/cad/rig.py` → `test-rig/cad/step/` (STEP + `rig_report.md`). Rig BOM: `test-rig/bom.csv`.

## 1. Result in one screen

* **Full post-PR-#60 sweep complete (24 BOMs, 0 unreviewed parts).** Across all 23 designed hardware/electronics units
  (plus `SAF-HAZ`), **96 cell part numbers (202 pieces)** across 19 units are routed `mill-carvera` (plus 2 rig parts /
  3 pieces and 3 kit-1 parts / 10 pieces = **101 active part numbers, 215 pieces**), all in legal materials (6061, PEEK,
  PP, HDPE; zero fiberglass). Every one of the **110 non-Carvera made parts** across all units (including all M3 units:
  `ELC-PWR`, `FRM-ENC`, `FRM-STD`, `ARM-ATC`, `ARM-WEE`, `ARM-RCK`, `WIO-CAS`, `WIO-PAL`, `WET-BNC`, `ELC-IOB`) has been
  checked against the envelope and material rules: **1 A-class re-route (`FRM-BAS-P05`, now formalized in
  `FRM-BAS/04-build/bom-changes.csv` and dropped from `ORD-017`)**, 0 B-class re-routes, and 110 C-class parts that stay
  on their existing routes.
* **Post-PR-#60 design updates absorbed with zero schedule slip:**
  * `PRS-DCK` rev B (PR #65): `DCK-BAR` rev B (260 × 58.5 × 29.5, 342 g, 3 lead-in posts) verified in `ORD-018`;
    `PRS-DCK/04-build/bom-changes.csv` refreshed from rev A to rev B metadata. `PRS-T1S` rev B (`T1S-ADB` +0.66 h,
    smaller `T1S-FRM`/`T1S-SBK`) already in P1.
  * `ARM-INT` park cradle (PR #84): `ARM-INT-P07` (106.8 × 136.9 × 6.35 6061 base plate from 1/4 in offcut) adds **2.15 h**
    in P5 (corrected from 3.46 h by using 6.35 mm plate stock with no Z facing); `P08`/`P09` TPU heads stay printed.
  * `ARM-INT` park cradle outboard column (MCORE-240 Step 0 option A', 2026-12-19): the column stands at deck
    (618, 346); `P07` is a 64 × 88 L plate from a 3/8 in offcut (**1.24 h**), plus two 1 in 6061 cantilevers in 2 setups
    each, `P10` (**12.48 h**) and `P11` (**5.88 h**): +17.5 h in P5. Under plan A2 in `calcs/carvera_rev1_results.md`
    the **M3 batch is 7 h short and finishes 2027-03-23 (2 working days late)**; M4 stays on time. **Owner decision
    2026-12-19:** accept the slip (option a); no JLCPCB part is planned for P10/P11. Lever recorded, not applied:
    saw-rough the `P10` blank (`LEVERS_NOT_APPLIED`, ASSUMPTION stock).
  * `CTS-SPN` layout E (PR #85): placement moved to (528, 140) −90°, hose `CTS-C13` +0.7 m (+$5); **zero** machined-part
    geometry changes (P4 stays 77.2 h).
  * `CUR-HOT` M02 root-cut pocket fix (PR #85): root cut −45.5 → −42.5 mm, heaters/guides shifted; `CUR-M02.step` already
    updated (6.40 h in P3).
  * `ARM-RCK` plate C / fork cradle moves (PR #78, PR #85): deck-grid placement updates only; **zero** part geometry
    changes (P5 rack parts stay 4.6 h).
* **The bridge columns stay outside (C).** `MFR-101` is 440 mm long. A split column on the Carvera would change
  `PRS-MFR-R03` (owner decision 22 names JLCPCB or SendCutSend) and puts a bolted joint in a bridge whose first mode has
  no margin (`R09` ≥ 200 Hz; FEA 196–210 Hz, `metrology-frame/02-design/calcs/bridge_fea_results.md`). Not proposed.
* **Bench test rig (A-class, new):** a Carvera-milled base plate and two 285 mm columns (`MFR-101` section) carry the
  **real** bridge plate, foot angles, dock, microscope, fine stage, chuck and scribe tool at their ICD-08 positions
  relative to the wafer, with the coarse stage left out (everything 70 mm lower). Takes the granite (LL-07) and
  quote-blocked columns (LL-21) off the bring-up path. Rig-only parts: **2.6 machine hours, $156** (program equipment).
* **Queue (with `ORD-018`):** **350.0 machine + setup hours** (options excluded) at the assumed cutting rate (±50 %,
  calibrate on the first parts): P0 kit-1 **7.3 h**, P1 rig + station **57.4 h**, P2 coarse XY **24.0 h**, P3 hotplate
  **22.6 h**, P4 spin coater **77.2 h**, P5 arm hand-offs + WIO **74.8 h**, P6 fine-stage v1.0 metal **20.8 h**, P7
  covers/IOB **7.6 h**, P8 wet processor **58.4 h**. Before `ORD-018` it was **544.2 h**.
* **Capacity meets M1, M2 and M3 with `ORD-018`** (section 6a): at 6 h/day, 5 days/week (start 2026-12-22, holidays off),
  M1 finishes **2027-01-21** (109.4 h / 120 h, **10.6 h slack**), M2 finishes **2027-02-15** (215.4 h / 240 h, **24.6 h
  slack**), and M3 finishes **2027-03-18** (350.0 h / 360 h, **10.0 h slack**). No additional external CNC parts are
  needed unless the calibrated cutting rate runs > 10 % slower than assumed.
* **Honest limits** (section 5): H7 bores and `DCK-BAR`'s 4.00 −0.01 grooves need a reamer or test coupon; flatness
  ≤ 0.02 mm needs a tram check or lapping; slender posts `CUR-M05` (123 mm), `PAL-M06` (127 mm) and `PAL-M07` (167 mm)
  cannot be end-drilled/tapped standing upright inside 130 mm of Z; `WET-W06` and `WET-W20` deep walls need a long-reach
  1/8 in end mill (LOC ≥ 25 mm).

## 2. Method

1. Every unit `02-design/bom.csv` + build-stage `04-build/bom-changes.csv` (all 24 units with hardware/electronics/safety
   BOMs, all at stage `build`; code units `FW-IO`, `SW-VIS`, `SW-CAM`, `SW-UI`, `SW-ORC` have no made parts; M4 units
   `PRS-T2P/T3D/T4N`, `FDR-*`, `ELC-TMB` are still at requirements/concept with no BOM yet) and their CAD.
2. Each made part not on `mill-carvera` (plus machined-looking COTS such as `ARM-INT-C01`): envelope (sorted sizes vs
   300/200/130), material vs the owner rule, and the reason it is or is not a Carvera part, from the unit's `design.md`,
   `bom.csv` notes and orders. Price and lead time from `bom.csv` (TBD where not priced).
3. Each Carvera part: part volume from its STEP (OpenCascade), stock from the `bom.csv` note or bbox + margin, setups
   from the note, machine time from the model below, priority from the control-system test it unblocks.

**Machine-time model (assumptions, `calcs/carvera_rev1.py` M1–M6):** aluminium/brass roughing 0.40 cm³/min with a 1/8 in
flat end mill (1.0 mm DOC × 0.4 mm WOC × 1000 mm/min; feed and DOC from Makera's speeds-and-feeds entry for a 3.175 mm
flat end mill at 10 000 rpm, [wiki.makera.com/en/speeds-and-feeds](https://wiki.makera.com/en/speeds-and-feeds), read
through a search snippet, material of that row not visible; the radial step is an assumption); plastics 1.2 cm³/min;
+40 % finishing/drilling (≥ 10 min per setup); 20 min per setup; small pieces of one part number share a fixture.
Power check: 0.40 cm³/min ≈ 5 W of cutting power against a 200 W spindle, so the tool, not the spindle, sets the rate.
**Calibrate M1 on the first part** (`RIG-BAS` or `MFR-102`): every hour in this document scales with it.

## 3. Survey: parts on other routes (classes)

Full table with price, lead, envelope and material per row (110 rows, 0 unreviewed): `calcs/carvera_rev1_results.md` section S.

| Class | Parts | Why |
|---|---|---|
| **A** (applied) mill on the Carvera for rev 1 | **FRM-BAS-P05** WET pass-through cover, HDPE 100 × 60 × 3.18 (`sendcutsend` → `mill-carvera`, formalized in `FRM-BAS/04-build/bom-changes.csv`) | Fits, legal material. Holes wait for `WET-EXH` and `ORD-017` dropped it so the deck order is not coupled to `WET-EXH`. Milled from an HDPE offcut: **0.51 h**, saves ~6 d lead coupling and ~$10–15 SendCutSend line. |
| **A** (new) PRS bench test rig | **RIG-BAS**, **RIG-COL** × 2 | Section 4 (**2.6 h**, **$156** program equipment). |
| **C** stays (ORD-018) | `FST-BAS-M`, `DCK-BAR` rev B, `MFR-108` (M1); `WEE-M01`, `RCK-M05` × 4, `WET-R03`, `ARM-INT-P05` (M3) | Owner decisions 2026-12-14 & 2026-12-15 (`ORD-018`): offloads **194.1 h (+7.2 h `WEE-FIX`)** to JLCPCB CNC so one Carvera meets M1 and M3. |
| **C** stays | `MFR-101` bridge columns (JLCPCB, est. $120 each, 15 d, quote pending, LL-21) | 440 > 300; split column conflicts with `PRS-MFR-R03` / decision 22 and `R09` has no margin for a joint. The rig removes it from the bring-up path instead. |
| **C** | Turned stainless shafts: `CTS-J01` (316 SS, $45), `WET-J01` (316 SS, $45), `PAL-C01` (303 SS, $15) — JLCPCB turning | Stainless is not a Carvera material; turned g6 bearing seats and Ra 0.4 seal zones need a lathe. Order `CTS-J01` + `WET-J01` together by 2027-01-20 (CNY rule). |
| **C** | All PCBs (`PCB-BJP/ENC/BAD`, `DCK-PCB-12/20/HAL`, `T1S-SNS/PAD`, `ATC-J01/J02`, `RCK-J01`, `PAL-C04/E01`, `A-/B-/ENC-PCB`, `IOB-M/X-PCB/PCBA`, LL-10, LL-22) | Fiberglass (FR4): strictly excluded by the owner rule (no FR4 / G10 / GFRP). |
| **C** | Oversize or bent sheet parts: `FRM-BAS-P01/P02`, `FRM-ENC-P01/P02/P03/P05/P06/P07/P08`, `ELC-PWR-P01/P02/P03`, `CUR-S01..S05`, `CTS-S02/S03`, `WET-S02`, `WET-EXH` walls/roof/cabinet (`EXH-WAL-*`, `EXH-COL`, `EXH-ROOF`, `EXH-CAB`), `MFR-201` tray | Larger than 300 × 200 and/or bent; `CUR-S03` is 304 SS (laser). |
| **C** | Flat parts that fit but ride a needed SendCutSend order: `ARM-INT-P01/P02`, `FRM-BAS-P03`, `FRM-ENC-P04/P09`, `CTS-S04`, `IOB-S01` (~60 louvre slots), `RCK-S01/S02/S03` (base plates + yoke laser blanks), `EXH-SHT/CDR/GDE/ORF/PLN`, `WET-W21` (157 × 232 × 6.35 HDPE base plate) | No control test waits for them; milling saves no order and eats Carvera hours (e.g. `WET-W21` would consume ~1.5 h of M3's 10.0 h slack; `IOB-S01` has ~60 laser slots; `FRM-ENC-P09` is 0.8 mm perforated sheet). In-house fallbacks: `EXH-ORF` Ø80.0 bore edge if not square (ISO 5167-2), and `WET-W21` if the `WET-EXH` HDPE order slips. |
| **C** | Printed parts (`ELC-MCB` tray, `ELC-PWR-P04..P06`, `FRM-ENC-P10`, `CXY-P01/P02`, fine-stage MVP set, `FST-SPA/SPC`, `T1S-CAP`, `OPT-BSI`, `OPT-NKA`, `ARM-INT-P03/P06/P08/P09`, `CAS-P01..P04`, `PAL-P01`, `CUR-P01`, `FRM-BAS-P06`) | `plan.md` 5.1 cost rule (print unless metrology loop, hot or wetted) and 1-day turnaround. `OPT-NKA`'s M25 × 0.75 thread needs a thread mill; `ARM-INT-P08/P09` are TPU 95A park cradle heads. |
| **C** | `ARM-INT-C01` riser tube (COTS 90 × 90 × 193.65) and `FRM-STD` cell stand (37 COTS wood/caster lines) | `ARM-INT-C01` end faces need > 130 mm Z. `FRM-STD` is plywood/lumber > 300 mm (wood is not on the Carvera material list). |

No B-class re-route was found. Three slender existing Carvera parts (`CUR-M05`, `PAL-M06`, `PAL-M07`) have the standing-Z end-tapping limit flagged in section 5.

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

## 5. Tolerances, Z clearance and tooling vs what the Carvera holds

Machine: runout < 0.01 mm, not for parts needing ±0.005 mm (`plan.md` 5.1); ≤ 4 × tool diameter per setup (DR-08,
`PRS-MFR-R10`); 130 mm Z includes tool and holder.

| Part | Critical tolerance / Z / reach (unit bom/design) | Carvera verdict | Action / fallback |
|---|---|---|---|
| `DCK-BAR` (now JLCPCB, ORD-018) | vee groove width 4.00 +0/−0.01 for light pin press | at ±0.005 class (removed from Carvera by ORD-018) | annotated on JLC 2D drawing; verify with Ø4 m6 pins on receipt; fallback retaining compound + M2.5 end clamps |
| `CTS-M03` (and `WET-R03` on ORD-018) | two Ø19 H7 bearing bores, coaxial ≤ 0.01, 60 mm tall | H7 (0/+0.021) by helical interpolation is marginal; coaxiality depends on dowels | rough to Ø18.9, finish with a Ø19 H7 hand reamer through both bores in one pass |
| `PAL-M02` | two Ø22 H7 bearing bores, coaxial ≤ 0.01, 34 mm tall | H7 by helical interpolation is marginal | helical rough + Ø22 H7 hand reamer in one pass (fallback: JLCPCB CNC) |
| `CUR-M01`, `CTS-M01`, `CAS-M06`, `ARM-INT-P07` | L1 Ø8 H7 hole, L2 Ø8 H7 slot (ICD-01 type P) | marginal by interpolation | Ø7.9 + Ø8 H7 hand reamer; slot width checked with an Ø8 gauge pin |
| `CAS-M01`, `CAS-M03/M04`, `RCK-M01/M02` | Ø5 H7 post sockets (`CAS`), Ø4 H7 post holes + Ø3.90 ball holes (`RCK`) | marginal by interpolation | drill undersize and finish with hand reamers (Ø5 H7, Ø4 H7, Ø3.90) |
| `ATC-M02`, `PAL-M01`, `CHK-BOD` | pad/chuck face flatness ≤ 5–10 µm | tighter than Carvera holds | mill then hand-lap on float glass (`CHK-BOD` 9/3 µm, `ATC-M02` after anodizing) |
| `CUR-M02`, `CXY-M03`, `CAS-M02` | `CUR-M02` flat ≤ 0.02 over Ø100 (incl. PR #85 root-cut update); `CXY-M03` 5 pads coplanar ≤ 20 µm; `CAS-M02` length 8.00 ± 0.02 | depends on spindle tram over 140–150 mm | indicator check of spindle tram before finishing pass; fallback: lap on glass |
| `FST-TOP`, `T1S-BPL`, `CXY-M04` | Ø5.98 ball press bores; 26 × Ø3.05 bores ±0.02 | yes with reamer | drill + hand reamer as designed |
| **`CUR-M05`**, **`PAL-M06`**, **`PAL-M07`** | slender posts: `CUR-M05` Ø12 × 123, `PAL-M06` 12 × 12 × 127, `PAL-M07` Ø10 × 167 | **side features fit along X** (≤ 300 mm), but **standing end-drilling/tapping does NOT fit 130 mm Z** (tool + holder leave < 7 mm or negative clearance) | mill side flats/features lying horizontal in the vise; cut rod/bar to length and face/drill/tap axial ends by hand in a tap guide / drill press (`CUR-M05` intake [MCORE-177](https://plane.raybello.com/voltpak/browse/MCORE-177/)) |
| **`WET-W06`**, **`WET-W20`** | bowl ring walls 37 mm per side (from both ends), drive pod 36 mm deep pockets (> 4 × D) | exceeds standard 1/8 in end mill flute length | requires one **long-reach 1/8 in flat end mill (LOC ≥ 25 mm)** added to the 5-tool rev-1 set |
| `MFR-101` (rig: `RIG-COL`) | column end square (datum on granite) | not on Carvera (285/440 mm end face) | rig only: saw-cut + shim ≤ 2 mrad; station: JLCPCB/SendCutSend |

## 6. Prioritized milling queue

Full per-part table (104 rows, 101 active + 2 optional + 1 qty-0 `WEE-FIX`): `calcs/carvera_rev1_results.md` section Q.
Hours = machine + setup, model M1–M6.

| # | Priority / unblocks | Parts (in order) | Hours |
|---|---|---|---|
| 0 | **P0 frame and enclosure kit 1** (owner goal 2026-12-14: build cell structure now; `FRM-BAS` `04-build/build-plan.md`, [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | `FRM-BAS-P04` × 12 (13.51 h), `BAS-J01` drill guide, `BAS-J02` tap guide, `ENC-G01` door gussets × 8 | **20.8** |
| 1 | **P1 PRS bench rig**: fine-stage loop under microscope, vision, chuck, dock, scribe force loop | `RIG-BAS`, `RIG-COL` × 2, `MFR-102` × 4, `FST-TOP`, `CHK-BOD`, `CHK-LOC` × 6, `OPT-BP`, `OPT-BODY`, `DCK-CUP`, `T1S-ADB/BPL/FRM/MOV/SBK`, `T1S-CLF/CLM` × 2 each, `T1S-CRT` × 5 (`MFR-108` and `DCK-BAR` rev B on JLCPCB, `ORD-018`) | **57.4** |
| 2 | **P2 coarse XY** firmware bring-up (gated by LL-02 / PBC call; `CXY-M01` after stage receipt) | `CXY-M01`…`M08` (`M09`/`M10` optional MGN add-on, +3.4 h) | **24.0** |
| 3 | **P3 hotplate**: heater PID, independent over-temp cutoff (DR-10), cooling jets, lid (`CUR-HOT`, incl. PR #85 M02 root-cut fix) | `CUR-M01`…`M07` (`M05` ends by hand per section 5) | **22.6** |
| 4 | **P4 spin coater**: BLDC speed loop + tach, chuck vacuum, lid interlock (`CTS-SPN` layout E, PR #85; `CTS-J01` shaft gates it) | `CTS-M01`…`M11` (bowl `M06` 26.4 h and lid `M07` 17.1 h dominate; `CTS-M03` 10.6 h optional on `ORD-018`) | **77.2** |
| 5 | **P5 arm hand-offs & wafer I/O**: tool changer (`ARM-ATC`), wafer fork (`ARM-WEE`), rack (`ARM-RCK`), park cradle (`ARM-INT`, PR #84), deck seats (`PRS-MFR`), cassette + prealigner (`WIO-CAS`/`WIO-PAL`) | `ATC-M01..M06`, `ATC-TP` × 5; `ARM-INT-P07` (2.15 h); `RCK-M01` × 4, `M02`, `M04`; `WEE-M02`, `WEE-P01` × 6; `MFR-202` × 3, `203..205`; `CAS-M01` × 5, `M02` × 12, `M03/M04/M06`, `B01` × 20, `B02` × 10; `PAL-M01..M07` (`WEE-M01`, `RCK-M05` × 4, `ARM-INT-P05` on `ORD-018`; `WEE-FIX` qty 0) | **74.8** |
| 6 | **P6 fine stage v1.0** metal (after printed MVP works, `PRS-FST-R08`) | `FST-EEA-M`, `UP-BB/EE/MH/MM-M` (`FST-BAS-M` on JLCPCB, `ORD-018`) | **20.8** |
| 7 | **P7** no control dependency (`ELC-IOB`, `FRM-BAS`, `WET-EXH`) | `IOB-M01` (0.93 h), `FRM-BAS-P05` (0.51 h, A-class applied), `EXH-BLK` × 16 (6.16 h) | **7.6** |
| 8 | **P8 wet processor** (`WET-BNC`, [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)): dispense timing, drain segregation, conductivity end-point, pod purge | `WET-W07` lid (17.1 h), `WET-W20` pod (9.4 h), 3-part bowl (`W06` pipe ring 8.4 h, `W06F` disc 5.6 h, `W06C` collar 0.6 h), `WET-W02` (5.8 h), `W05`, `W08`–`W11`, `W06B` × 2, `W22` × 2, `R04`, `R08`, `R09` (`WET-R03` on JLCPCB, `ORD-018`) | **58.4** |
| | **Total (options excluded)** | **101 active part numbers, 215 pieces** (544.2 h before `ORD-018`) | **350.0** |

Inside P1, mill the cheap rig parts first (2.6 h); `MFR-108` and `DCK-BAR` rev B arrive from JLCPCB about 2027-01-02 and
are fitted to the rig then. The longest P1 jobs left on the Carvera are `OPT-BODY` (18.3 h) and `OPT-BP` (12.3 h). The
safety interlocks (`ELC-PWR`, `FRM-ENC`) and cell stand (`FRM-STD`) need no cell Carvera part.

## 6a. Capacity: one Carvera against the gates

Full tables: `calcs/carvera_rev1_results.md` section C (generated by `carvera_rev1.py`).

**Assumptions:** the owner runs the Carvera **6 h/day, 5 days/week**; machining starts **2026-12-22** (P1 stock ordered
2026-12-15, 7 d); no machining on 2026-12-24/25/31 and 2027-01-01. Batches run in gate order: **M1** (2027-01-24) =
P0 + P1 + P2 + P6, **M2** (2027-02-21) = P3 + P4 + `EXH-BLK`, **MV** (2027-03-07) = visual mock-up freeze (0 h due),
**M3** (2027-03-21) = P5 + P8 + `FRM-BAS-P05` + `IOB-M01`.

| Gate | Date | Carvera only: batch / cum. [h] | Carvera only: finishes | With `ORD-018`: batch / cum. [h] | Capacity to gate [h] | With `ORD-018`: finishes | Slack |
|---|---|---|---|---|---|---|---|
| **M1** | 2027-01-24 | 247.7 / 247.7 | 2027-02-23 (**late 30 d**, short 128 h) | **109.4 / 109.4** | 120 | **2027-01-21** | **+10.6 h (3 d)** |
| **M2** | 2027-02-21 | 105.9 / 353.6 | 2027-03-18 (**late 25 d**, short 114 h) | **105.9 / 215.4** | 240 | **2027-02-15** | **+24.6 h (6 d)** |
| **MV** | 2027-03-07 | 0.0 / 353.6 | 2027-03-18 (**late 11 d**, short 54 h) | **0.0 / 215.4** | 300 | **2027-02-15** | free (+84.6 h) |
| **M3** | 2027-03-21 | 190.5 / 544.2 | 2027-05-03 (**late 43 d**, short 184 h) | **134.6 / 350.0** | 360 | **2027-03-18** | **+10.0 h (3 d)** |

**JLCPCB CNC split (`ORD-018`, owner-accepted 2026-12-14 & 2026-12-15; all 7 parts verified against `main` CAD):**

| Part | Unit | Qty | Gate | Carvera h saved | JLCPCB ESTIMATE | Order by | Arrives (15 d) | CNY rule (by 2027-01-15) |
|---|---|---|---|---|---|---|---|---|
| `FST-BAS-M` | PRS-FST | 1 | M1 | 78.4 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| `DCK-BAR` rev B | PRS-DCK | 1 | M1 | 38.5 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| `MFR-108` | PRS-MFR | 1 | M1 | 21.4 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| `WEE-M01` | ARM-WEE | 1 | M3 | 23.0 (+7.2 `WEE-FIX`) | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| `RCK-M05` | ARM-RCK | 4 | M3 | 12.1 | $180 | 2026-12-18 | ≈ 2027-01-02 | met |
| `WET-R03` | WET-BNC | 1 | M3 | 10.6 | $120 | 2026-12-18 | ≈ 2027-01-02 | met |
| `ARM-INT-P05` | ARM-INT | 1 | M3 | 10.2 | $60 (incl. +$15 hard anodize) | 2026-12-18 | ≈ 2027-01-02 | met |
| **Total (7 lines, 10 pcs)** | | | | **194.1 (+7.2)** | **≈ $840** | | | |

Basis: no JLCPCB price was read (prices come from upload quote + manual review,
[jlccnc.com ordering guidelines](https://jlccnc.com/help/article/cnc-machining-ordering-guidelines); "as fast as 3 days"
production at [jlc3dp.com/cnc-machining](https://jlc3dp.com/cnc-machining)). `$120` (> 200 cm³ stock, `MFR-101` basis)
and `$45` (< 200 cm³ stock, `CTS-J01` basis) + `$15` hard anodize on `ARM-INT-P05` are UNVERIFIED repo estimates.
Cost effect in `cost-allocations.md`: +$278/cell (M1) + $407/cell (M3, plus $10 bearing sleeves) + $55 program equipment.

**Schedule risk and fallback levers (calibrate M1 on the first parts):**
1. **M1 slack is 10.6 h (~10 % of the 109.4 h M1 batch).** If the measured cutting rate on `RIG-BAS`/`MFR-102` runs more
   than ~10 % slower than assumed, move `OPT-BODY` (18.3 h, ~$120) and/or `UP-*-M` (20.8 h) to JLCPCB CNC; decide by
   **2027-01-05** to beat M1 and the 2027-01-15 CNY cut-off.
2. **M3 cumulative slack is 10.0 h (~7.4 % of the 134.6 h M3 batch).** No extra part is needed today; if the measured rate
   is slower, the cleanest levers are: (a) add `CTS-M03` (+10.6 h freed in M2, already an optional line on `ORD-018` at
   ~$120 or lower as qty 2 with `WET-R03`), or (b) send `WET-W02` (5.8 h) + `PAL-M03` (5.6 h) to JLCPCB CNC (~$90–$165).
3. Keep the PP bowls and lids (`CTS-M06/M07` 43.5 h, `WET-W06/W06F/W07` 31.0 h) on the Carvera: no outside route on
   `fab-routes.yaml` mills PP, and M2 has 24.6 h cumulative slack.

## 7. Stock list (one cell + rig + kit 1, options excluded)

From `calcs/carvera_rev1_results.md` section K (101 active part numbers, 215 pieces):

| Material | Pieces | Stock volume [cm³] | Mass [kg] | Cost basis (existing lines, no new prices) |
|---|---|---|---|---|
| 6061 aluminium | 131 | 10,291 | 27.78 | per-part stock in `PRS-CXY` ($68), `PRS-MFR`, `PRS-OPT` ($25); allocations for `PRS-FST` ($48), `PRS-CHK` ($32), `PRS-DCK` ($3), `PRS-T1S` ($30), `ARM-ATC` ($30), `ARM-WEE` ($15 paddle plate), `ARM-RCK` ($18), `WIO-CAS`/`PAL`, `CTS-STK`, `CUR-STK`, `WET-STK`, `ELC-IOB`, `ARM-INT-P07` offcut; rig $136 |
| PP (PP-H pipe + plate/block) | 16 | 6,399 | 5.82 | `CTS-STK` (bowl/lid blocks) + `WET-STK` (Ø160 & Ø50 SDR11 PP-H pipe + plate/block) |
| HDPE | 19 | 1,287 | 1.22 | `CTS-STK` (tray), `WET-STK` (drive pod), `WET-EXH` `EXH-BLK` ($10), `FRM-BAS-P05` offcut |
| PEEK (incl. ESD PEEK) | 49 | 127 | 0.17 | `CTS-STK`, `CUR-STK`, `PRS-CHK`, `ARM-WEE` `WEE-PK`, `WIO-CAS` `CAS-B01/B02` |

Buy for P1 first: 6061 plate 11.75 × 7.75 × 0.5 in (`RIG-BAS`), 1.75 × 4 in 6061 bar 2 × 285 mm (`RIG-COL`), 3 × 2 × 1/2 in
angle 4 × 44.45 mm (`MFR-102`), 1/2 in plate 100 × 100 (`CHK-BOD`) and 65 × 65 (`FST-TOP`), 6 mm PEEK offcut (`CHK-LOC`),
small 6061 blocks for `OPT-BODY` (95 × 60 × 75), `OPT-BP` (95 × 25 × 125) and the `T1S` rev B parts.

## 8. Fab-route and BOM changes, and ORD-018 verification

All 24 hardware/electronics/safety units are at stage **build**, so `02-design/bom.csv` is never edited (AGENTS.md 3);
route changes live in each unit's `04-build/bom-changes.csv`.

| Unit | Change | Status / reference |
|---|---|---|
| `FRM-BAS` ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | `FRM-BAS-P05` `sendcutsend` → `mill-carvera` (HDPE offcut, 0.51 h, P7; dropped from `ORD-017`) | **Done (2026-12-17):** formalized in `FRM-BAS/04-build/bom-changes.csv`; intake [MCORE-176](https://plane.raybello.com/voltpak/browse/MCORE-176/) |
| `PRS-DCK` ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)) | `DCK-BAR` rev B (`260 × 58.5 × 29.5`, 3 posts, side slide-in, PR #65) metadata synced in `04-build/bom-changes.csv` | **Done (2026-12-17):** matches `04-build/jlcpcb/DCK-BAR.step` and `ORD-018` |
| `CUR-HOT` ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)) | `CUR-M05` standing-Z end-tapping limit (hand tap); `CUR-M01/M02` reamer and tram; PR #85 M02 root-cut fix absorbed | intake [MCORE-177](https://plane.raybello.com/voltpak/browse/MCORE-177/) |
| `CTS-SPN` ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) | `CTS-M03` bores and `CTS-M01` L1/L2 reamer finish; PR #85 layout E verified (0 machined-part changes) | intake [MCORE-178](https://plane.raybello.com/voltpak/browse/MCORE-178/) |
| `PRS-FST`, `PRS-DCK`, `PRS-MFR` ([MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/), [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/), [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) | `FST-BAS-M`, `DCK-BAR` rev B, `MFR-108` `mill-carvera` → `jlcpcb` (`ORD-018`, M1) | **Done (2026-12-14); re-verified 2026-12-17** against `main` CAD (0 drift); [MCORE-179](https://plane.raybello.com/voltpak/browse/MCORE-179/) |
| `ARM-WEE`, `ARM-RCK`, `WET-BNC`, `ARM-INT` ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/), [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/), [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/), [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | `WEE-M01`, `RCK-M05` × 4, `WET-R03`, `ARM-INT-P05` `mill-carvera` → `jlcpcb` (`ORD-018`, M3); `WEE-FIX` qty 0 | **Done (2026-12-15); re-verified 2026-12-17** against `main` CAD (0 drift); [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/) |

**`ORD-018` (`MCORE-189`) consistency check (2026-12-17, main @ `91f753e`):** all 7 JLC packages (`FST-BAS-M`, `DCK-BAR`
rev B, `MFR-108`, `WEE-M01`, `RCK-M05`, `WET-R03`, `ARM-INT-P05`) verified with OpenCascade volume + bounding-box
comparison against latest `main` CAD and BOMs: **0 geometric drift**, all STEP + PDF + render files present.

## 9. Decisions and questions

| # | Question | Status |
|---|---|---|
| Q1 | Build the PRS bench rig (2.6 h, $156) and run P1 first? | **Recommended by the Project Manager (2026-12-14).** The $156 purchase is the owner's: a `[YOU]` owner-action item is raised when the build starts. |
| Q2 | Time the first parts (`RIG-BAS`, `MFR-102`) to calibrate the cutting rate | **Accepted (2026-12-14).** Queue and section 6a re-run with measured rate; if > 10 % slower, trigger fallback levers (`OPT-BODY` / `CTS-M03`). |
| Q3 | Keep `MFR-101` on JLCPCB/SendCutSend (decision 22)? | **Accepted (2026-12-14).** |
| Q4 | Send `FST-BAS-M`, `DCK-BAR` rev B and `MFR-108` to JLCPCB CNC (≈ $360 ESTIMATE, order by 2026-12-18)? | **Accepted by the owner (2026-12-14).** Order draft [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md); cell cost +$278. |
| Q5 | Send `WEE-M01`, `RCK-M05` × 4, `WET-R03` and `ARM-INT-P05` to JLCPCB CNC too (≈ $480 ESTIMATE incl. hard anodize) so M3 is on time? | **Accepted by the owner (2026-12-15, PM item 25).** In [ORD-018](orders/ORD-018-jlcpcb-cnc-large-aluminium.md) (7 parts, ≈ $840, order by 2026-12-18). Cell cost +$407 (+$10 bearing sleeves), program equipment +$55. M3 finishes **2027-03-18** (10.0 h slack). |
