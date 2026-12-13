# PRS-MFR · Metrology frame: granite base + bridge — Design

| | |
|---|---|
| Plane | MCORE-22 |
| Stage | design (02) |
| Author | agent:claude-prs-mfr, 2026-12-13 |
| Requirements | `../01-requirements/requirements.md` (R01–R12) |
| CAD | `cad/frame.py` (CadQuery, parametric) → `cad/step/*.step`, assembly `cad/step/PRS-MFR_assembly_h115.step`, views `cad/step/assembly_h115_{iso,front,side}.svg` |
| Calcs | `calcs/` — `params.py` holds every number; results in `calcs/*_results.md` |

**Station frame used everywhere:** origin on the optical axis at the granite top surface, X right, Y back
(away from the operator), Z up. The optical axis is the XY datum for the bridge, the stage base and all
sibling-unit patterns (R12).

## 1. Concept and alternatives considered

| Option | Verdict |
|---|---|
| **A. Single milled beam on two milled uprights** (plan.md sketch) | Rejected. One-piece uprights and a solid beam need features > 12.7 mm deep (DR-08 / R10: deep pockets > 4 × 1/8 in tool) and holes into end faces of parts taller than the 130 mm Z envelope. A beam carrying the microscope on its front face also puts the optical axis ~55 mm off the beam's thermal centre: (23.6 − 5.7) ppm × 55 mm ≈ 1 µm/°C, the whole R06 budget. |
| B. Twin open beam plates, no flanges | Rejected after FEA: f1 = 134 Hz (microscope rocking on the open section). |
| **C. Closed box beam between two bar columns on angle feet** | **Chosen.** Every part is bar/plate stock with features ≤ 12.7 mm deep per setup; the box is symmetric about the optical axis in X and Y; f1 223–299 Hz, tip δ 0.008 µm. |
| Isolation directly under granite, granite on the deck | Rejected: R07 needs a 3-point kinematic mount on the deck, R02 needs 4 isolators. Solution: isolators sit on a sheet tray that carries the 3 kinematic balls (section 2.4). |

## 2. Chosen design

### 2.1 Stack (bottom → top)
deck (FRM-BAS) → 3 deck seats (cone / vee / flat, MFR-203/204/205) → 3 Ø12.7 balls in cups (MFR-202/305)
→ isolation tray with snubber tabs (MFR-201) → 4 Sorbothane isolators (MFR-301) → granite 300 × 300 × 50
(MFR-001) → stage base plate (MFR-107) and bridge (MFR-101…106).

### 2.2 Bridge
* **Columns** MFR-101 (×2): 1 × 4 in 6061 bar, 25.4 (X) × 101.6 (Y) × 220 (Z), inner faces at x = ±105
  (clear span **210 mm**), centres x = ±117.7, standing 1 mm clear of the granite.
* **Foot angles** MFR-102/103 (×4): 3 × 2 × ½ in 6061 angle, 50 mm long, bolted to the front and back faces
  of each column (2 × M6) and to the granite (2 × M6 into epoxied inserts at x = column ± 12, |y| = 82.55).
  The two front angles carry the dowels: round pin front-left, diamond pin (floats in X) front-right.
* **Box beam**: two web plates MFR-104 (½ × 2½ in bar × 260.8) bolted to the columns' front/back faces
  (2 × M6 per joint), closed by a deck plate MFR-105 (top) and a tie plate MFR-106 (bottom), 3/8 in × 209 ×
  127, each 8 × M5 into the web edges. Ø50 objective window through both plates on the axis.
* **Clear height** (underside of the tie plate) **90, 102.5, 115, 127.5, 140 mm**: each column face has 8
  tapped M6 at 12.5 mm pitch; the web plates' two bolt rows are 37.5 mm (3 pitches) apart, so every
  setting uses 2 of the 8 holes. Between steps, focus comes from the PRS-OPT coarse rail (≥ 25 mm,
  PRS-OPT-R05) — continuous coverage of 90–140 mm.
* **Interfaces on the box** (provisional until ICD-08, MCORE-66): deck top 4 × M6 on a 80 × 80 square + 2 × Ø4
  dowels at x = ±60 for the PRS-OPT focus rail; tie underside 4 × M6 at (±25, −25/−45) + 2 × Ø4 dowels at
  (±45, −45) for the PRS-DCK dock, in front of the axis.

### 2.3 Stage base (R08)
MFR-107, 6061 ½ in plate 180 × 280, on 6 epoxied M6 inserts; **round dowel on the optical axis (0, 0)**,
diamond dowel at (0, +125). Top: M5 grid at 25 mm pitch (60 holes, offset 12.5 mm from the axis). The
granite carries only the 6 inserts and 2 dowels; a 100 mm-stroke stage that does not fit the grid gets a
new base plate (one Carvera part), never new granite holes.

### 2.4 Isolation and kinematic mount (R02, R07, R11)
Tray MFR-201: 5052, 6.35 mm, SendCutSend, spider cut-outs, 4 tabs bent up 40 mm to face the granite sides
(1.0 mm gap after a 3 mm Sorbothane bumper). 4 isolators at (±110, ±110). 3 balls under the tray at
(−130, −120) cone, (+130, −120) vee, (0, +140) flat; deck seats bolt to the ICD-01 M6 / 25 mm grid.

## 3. Requirement compliance

### PRS-MFR-R01 — Granite plate
COTS 300 × 300 × 50 black granite, grade A: 12 × 12 in grade A = 0.000100 in = **2.5 µm** flatness
(ASME B89.3.7-2013, as listed in the Starrett granite catalog,
https://www.cdiweb.com/datasheets/starrett/Starrett_GraniteSurfacePlates_CatalogPrecision.pdf). BOM MFR-001
asks for a calibration certificate (inspection, I). Mass 13.8–13.9 kg (density 3050–3090 kg/m³, Rock of Ages
technical guide). 14 M6 inserts + 4 pins, vendor-installed if offered.

### PRS-MFR-R02 — Isolation, 8–15 Hz
4 Sorbothane isolators, 25 mm free height. Sprung mass 29.4 kg (unit + sibling payloads) → 7.4 kg each.
Design point 10–12 Hz → 29–42 kN/m dynamic stiffness per isolator; static sag ≤ 5 mm (≤ 20 % of height,
the Sorbothane SPG limit). Part number chosen with the vendor calculator: **UNVERIFIED** until bought;
the requirement is verified by test (tap the granite, read f_n). Calc: `calcs/budgets_results.md` § R02.

### PRS-MFR-R03 — Bridge geometry
* Milled 6061 columns and box parts; largest made bridge part 260.8 × 63.5 × 12.7 (web), column
  25.4 × 101.6 × 220: every part inside 300 × 200 × 130 (`cad/step/parts_report.md`, bom.csv; gate_check
  verifies the envelope).
* Clear span **210 mm ≥ 160** (larger to admit a ≤ 200 mm-long fixed body of a 100 mm-stroke X stage, Q4 /
  MCORE-68).
* Clear height **90–140 mm** in 12.5 mm steps + ≥ 25 mm focus rail (section 2.2).

### PRS-MFR-R04 — Stiffness ≤ 0.2 µm at the tip for 0.5 N
3D frame FEA (`calcs/bridge_fea.py`, self-checked against closed form): worst vertical tip deflection
**0.0077 µm** (all 5 heights, joints at 0.1× their estimated stiffness, granite bending included) →
margin × 26. Lateral 0.5 N at the tip: ≤ 0.06 µm worst case. Scope per requirements note: dock and tool
compliance allocated to their units (MCORE-67). Test in 05-verification: 0.5 N dead weight on a stylus,
camera reads the tip.

### PRS-MFR-R05 — Attachment, re-mount ≤ 10 µm
8 × M6 epoxied inserts + 2 pins (Ø6 h6 round + Ø6 diamond, in Ø6 H7 hand-reamed holes in the front angles).
Free play worst case = 15 µm at the axis (fails), so the **bias procedure is mandatory**: push the bridge
~20 N to −X/−Y before torquing; estimated ≤ 2 µm (**UNVERIFIED**, test: 10 re-mounts). Calc:
`calcs/budgets_results.md` § R05.

### PRS-MFR-R06 — Thermal ≤ 1 µm/°C lateral
Loop symmetric about the axis in X and Y by construction (box and columns centred, stage base dowel on the
axis). Bridge feet stay friction-locked (thermal force 2.3 N/°C vs 3.2 kN slip capacity); the stage base
may slip after 1.5 °C but expands about its axis dowel. Frame share **0.010 µm/°C** (tolerance asymmetry
only); with the PRS-CXY and wafer allocations the listed loop terms are **0.66 µm/°C ≤ 1**. A 1 °C left–right
gradient gives 1.1 µm (reported, outside R06's uniform-soak wording; 0.1 °C expected → 0.11 µm).
Calc: `calcs/thermal_drift_results.md`.

### PRS-MFR-R07 — Deck interface, mass ≤ 25 kg
3-point kinematic mount (cone/vee/flat + 3 balls, DR-02 exact constraint) on the ICD-01 M6 / 25 mm grid.
Unit mass **24.30 kg** (margin 0.70 kg) — granite 13.91 (upper-bound density), bridge 6.25, stage base 1.70,
tray 1.46, rest 0.99. Sibling payloads add 7.35 kg → loaded station ≈ 31.7 kg (Q3 / MCORE-67). Calc:
`calcs/budgets_results.md` § R07, modelled masses in `cad/step/parts_report.md`.

### PRS-MFR-R08 — Modularity, 50 and 100 mm stages
The stage-specific pattern lives on the replaceable base plate MFR-107; the granite pattern (6 inserts + 2
pins) never changes. Clear span 210 mm and the stage zone |x| ≤ 90 mm (angles start at |x| = 92.7) take a
100 mm-stroke X stage with a fixed body ≤ 200 mm (UNVERIFIED until PRS-CXY selects, MCORE-68).

### PRS-MFR-R09 — f1 ≥ 200 Hz with payload
FEA with microscope 2.5 kg (CG 100 mm above the deck) and dock + tool 0.75 kg: **f1 = 223 Hz (140 mm) … 299 Hz
(90 mm)** with nominal joints; bolted box at 0.5× stiffness: 221–291 Hz. With the foot joint at 0.1× its
estimate f1 drops to 92–110 Hz, so the foot joint is the critical unknown: verified by tap test, with the
fallback in section 9. Calc: `calcs/bridge_fea_results.md`.

### PRS-MFR-R10 — Manufacturability
Every made part is on a legal route and inside its envelope (bom.csv, gate_check). Carvera features are
≤ 12.7 mm deep per setup: tapped holes Ø5 × 12.5 (helical with a 1/8 in end mill, hand-tapped), through
holes in ≤ 12.7 mm sections, counterbores ≤ 6.5 mm. Two-sided parts (columns, angles, web plates) are
re-registered on the stock's own ground faces against vise stops; dowel holes are hand-reamed after
milling. Note: the column's Y-face setup stands 101.6 mm tall in the vise — Z clearance on the Carvera Air
is **UNVERIFIED** (section 9, risk 3).

### PRS-MFR-R11 — Lateral retention ±1.0 mm
Tray tabs with 1.0 mm gap to the granite sides; worst excursion 1.0 mm < 1.5 mm DR-03 capture.

### PRS-MFR-R12 — Sibling interfaces
Patterns in section 2.2/2.3, all referenced to the optical axis: PRS-CXY → stage base M5 / 25 mm grid; PRS-OPT
→ deck 4 × M6 □80 + 2 × Ø4 at ±60; PRS-DCK → tie 4 × M6 + 2 × Ø4 in front of the axis. Provisional until
ICD-08 (MCORE-66) is accepted; the CAD script changes them in one place.

## 4. Interfaces (ICD references)
| ICD | Content from this unit |
|---|---|
| ICD-01 station ↔ deck | 3 seats on the M6 / 25 mm grid at local (−130, −120) cone, (130, −120) vee, (0, 140) flat; local origin = optical axis, to be placed in the PRS zone x 620–1000, y 300–850 by FRM-BAS. Unit mass 24.3 kg; loaded ≈ 32 kg. |
| ICD-02 dock | tie-plate pattern above; dock datum = optical axis. |
| ICD-07 utilities | none; passive unit. Cable and vacuum lines pass between the columns (210 mm) under the box. |
| ICD-08 (proposed) | stage base grid, microscope mount, dock mount — the three patterns above. |

## 5. Fabrication routes and why (cheapest legal route per part)
| Part | Route | Why |
|---|---|---|
| Granite, isolators, pins, balls, inserts, fasteners, epoxy | cots | bought items |
| Columns, angles, webs, deck/tie, stage base | mill-carvera | metrology loop (DR-01: metal only), datum faces and dowel holes; stock bar/plate keeps machining to holes and facing |
| Ball cups, deck seats | mill-carvera | continuous 100 N load: printed PETG would creep; parts are offcuts |
| Isolation tray | sendcutsend | sheet part with bends, outside the metrology loop: cheapest legal route |

Cost estimate (UNVERIFIED, no quotes yet): bom.csv sum ≈ $608 including granite ($150 est.). Quotes go to PGM-BOM.

## 6. Assembly outline (for 04-build)
1. Bond inserts and pins in the granite (or receive vendor-installed); cure 24 h.
2. Bolt angles to columns finger-tight; place on granite over the pins; **bias −X/−Y**, torque feet, then
   angles to columns.
3. Webs to columns at the chosen clear height, then tie and deck plates (box closes last, so it does not
   fight the column spacing).
4. Stage base: axis pin first, diamond pin, torque from the centre out.
5. Tray on the deck seats, isolators, granite; set snubber gaps with a 1.0 mm feeler.

## 7. Verification hooks (for 05-verification)
R02 tap test f_n; R04 0.5 N dead weight at the tip, camera; R05 10 re-mounts; R09 tap test on the box with a
phone/accelerometer, peak ≥ 200 Hz; R06 analysis only (plus the M1 60-min drift log); R01/R03/R07/R08/R10/R11/R12
inspection against CAD and certificates.

## 8. Calculation index
`calcs/README.md`.

## 9. Risks and open questions
| # | Risk / question | Impact | Mitigation / owner action |
|---|---|---|---|
| 1 | Foot-joint stiffness (insert + epoxy + granite) unknown; at 0.1× estimate f1 ≈ 92–110 Hz | R09 | Tap test at build; fallback: add inboard low-profile foot brackets (needs stage zone ≤ ±75 mm) or bond the angles (epoxy is allowed only in non-serviceable joints — ADR needed) |
| 2 | Sorbothane part number and dynamic/static ratio UNVERIFIED | R02 | owner buys 4 candidates via vendor calculator; tap test |
| 3 | Carvera Air Z clearance for a 101.6 mm-tall column in the Y-face setup UNVERIFIED | R10 | owner checks with the longest tool; fallback: JLCPCB CNC for the 2 columns |
| 4 | Granite insert edge distance 20 mm (x = ±129.7) and vendor installation UNVERIFIED | R05 | ask vendor; else owner core-drills with a guide plate |
| 5 | Microscope mass/CG (2.5 kg, 100 mm) and dock position are allocations, not data | R09, R12 | PRS-OPT, PRS-DCK confirm (ICD-08, MCORE-66) |
| 6 | Mass margin only 0.70 kg | R07 | lighten columns with through-windows (≈ −0.6 kg) if payload confirmation pushes it |
| 7 | R04 scope and R07 mass meaning | R04, R07 | MCORE-67 |
| 8 | 100 mm-stage body length | R03, R08 | MCORE-68 |
