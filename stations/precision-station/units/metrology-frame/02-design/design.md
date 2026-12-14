# PRS-MFR · Metrology frame: granite base + bridge — Design (rev. B, plan v1.2)

| | |
|---|---|
| Plane | [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/) (PRS-MFR) |
| Stage | design (02), re-opened from review for the plan v1.2 redesign |
| Author | agent:claude-prs-mfr; rev. A 2026-12-13 (PR #7), **rev. B 2026-12-14** |
| Requirements | `../01-requirements/requirements.md` (R01–R12, rev. B) |
| CAD | `cad/frame.py` (CadQuery, parametric) → `cad/step/*.step`, assembly `cad/step/PRS-MFR_assembly_h272p5.step`, views `cad/step/assembly_h272p5_{iso,front,side}.svg`, clearance checks in `cad/step/parts_report.md` |
| Calcs | `calcs/` — `params.py` holds every number; results in `calcs/*_results.md` |

**Station frame (ICD-08 8.1):** origin on the optical axis at the granite top surface, X right, Y back (away
from the operator), Z up. H_w = 240.0 mm (wafer surface, ICD-08 8.2).

## 0. What changed from rev. A (PR #7) and why

| Input (plan v1.2) | Rev. A | Rev. B |
|---|---|---|
| R03 clear height 260–310 mm (D6, decision 22) | 90–140 mm, 220 mm columns | 260–310 mm in 12.5 mm steps; 440 mm columns by JLCPCB CNC (or SendCutSend, review Q2) |
| ICD-08 8.6 microscope face (y = +40, facing −Y) | microscope on top of a box beam | one **bridge plate** behind the axis; its front pad is the face |
| PRS-DCK PR #28: dock bar on the column front faces, Ø64 corridor | dock under the tie plate | no tie plate; column front faces carry the dock; nothing over the dock |
| ICD-08 8.6 rule: Y fixed point and thermal centre in Y = 0 | dowels in the front foot angles (y = −82.55) | columns centred on Y = 0, pins under the column ends on Y = 0 |
| ADR-0017 MFR-1, ICD-08 8.3 | stage base plate MFR-107 | **deleted**; PRS-CXY base plate sits on the granite |
| R01 12 × 12 × 2 in | 300 × 300 × 50 | 304.8 × 304.8 × 50.8 |
| R07 ≤ 30 kg unit alone (decision 23) | 24.30 kg of 25 | 28.83 kg of 30; loaded station 34.74 kg ≤ 35 (ICD-01) |
| R09 at the new height | f1 223–299 Hz | 1 × 4 in columns give ~100 Hz → 1.75 × 4 in columns, 3-row plate joint: f1 196–210 Hz (section 3, R09) |
| R02 isolators for the new load | part number open | Sorbothane 0510120-70-10 from the vendor load table |

Parts deleted: MFR-103 (dowel foot angle), MFR-104 (web plates), MFR-105 (deck plate), MFR-106 (tie plate),
MFR-107 (stage base). New: MFR-108 (bridge plate). Re-designed: MFR-001, MFR-101, MFR-102, MFR-201, MFR-301.

## 1. Concept and alternatives considered

| Option | Verdict |
|---|---|
| Rev. A box beam raised on longer columns | Rejected: the box sits over the axis where the PRS-OPT body has to be (ICD-08 8.6) and over the docked tool where the arm changer comes down (PR #28 Q1). |
| Beam on the column **front** faces | Rejected: the dock bar end blocks use the front faces at z 252–277 (PR #28), and a front beam would cross the Ø64 changer corridor. |
| Beam on top of the columns, face on a hanging bracket | Rejected: one more joint in the loop and a cantilevered bracket carrying the 1.25 kg microscope. |
| **Single plate across the column back faces; its front pad is the microscope face** | **Chosen.** One Carvera part (290 × 150 × 25.4, laid flat); the face is a milled datum of the same part; nothing in front of y = +40 except the microscope; the dock and corridor stay free; the out-and-back thermal path in Y is all 6061 (R06). |
| Columns standing on the granite vs on feet 1 mm off it (rev. A) | Standing on the granite: the end face carries the load and gives the base its rocking stiffness (bridge_fea.py section 1), and the pins can sit on Y = 0 under the column ends. |

## 2. Chosen design

### 2.1 Stack (bottom → top)
deck (FRM-BAS) → 3 deck seats (cone / vee / flat, MFR-203/204/205) → 3 Ø12.7 balls in cups (MFR-202/305) →
isolation tray with snubber tabs (MFR-201) → 4 Sorbothane hemispheres (MFR-301) → granite 304.8 × 304.8 × 50.8
(MFR-001) → PRS-CXY base plate (ICD-08 8.3, PRS-CXY's part) and the bridge (MFR-101, 102, 108).

### 2.2 Bridge
* **Columns** MFR-101 (×2, identical): 6061, 44.45 (X) × 101.6 (Y) × 440 (Z), inner faces at x = ±105 (clear
  span **210 mm**), centres x = ±127.225, **centred on Y = 0** (front face y = −50.8, back face y = +50.8). The
  milled bottom end stands on the granite. Lightening pockets 24 (X) × 38 deep centred on the front face
  (z 85–240) and back face (z 85–260). Tapped M6: 4 on the front face for the dock bar (x = ±117.7 station, i.e.
  9.525 mm toward the inner face, both sides tapped so one part fits left and right; z = 258, 270 = H_w + 18/+30,
  PR #28), 2 × 13 on the back face for the bridge plate (x = column centre ±10, z = 275 … 425 at 12.5 pitch),
  2 + 2 for the foot angles (z = 20, 55). Reamed Ø6 H7 × 12 pin hole in the bottom end on the column axis.
  Made by **JLCPCB CNC** (route `jlcpcb`, no envelope; added to `unit.yaml`); the column does not fit the
  SendCutSend sheet envelope (13 mm), see review Q2.
* **Foot angles** MFR-102 (×4, identical, no dowel holes now): 3 × 2 × ½ in 6061 angle, 44.45 long, on the front
  and back face of each column (2 × M6 into the column) and on the granite (2 × M6 into epoxied inserts at
  x = column centre ± 10, |y| = 82.55). They clamp the column end onto the granite.
* **Pins:** Ø6 h6 pins bonded in the granite **on Y = 0** under the column ends: round under the left column,
  diamond (floats in X) under the right. The bridge's Y fixed point is the plane Y = 0 (ICD-08 8.6 rule).
* **Bridge plate** MFR-108: 6061, 290 (X) × 25.4 (Y) × 150 (Z), Carvera (laid flat it is 290 × 150 × 25.4, inside
  300 × 200 × 130). Front pad (|x| ≤ 104.5) at **y = +40.0 = the PRS-OPT mounting face**, facing −Y; end flanges
  milled back 10.8 mm so they sit on the column back faces (y = +50.8), 14.6 thick. Back: two 60 × 120 × 12.7
  lightening pockets (≤ 12.7 deep, DR-08). 3 bolt rows × 2 M6 per column at 15, 65, 115 mm above the plate bottom.
* **Clear height** (plate underside) **260, 272.5, 285, 297.5, 310 mm**: the column back-face holes run at 12.5 mm
  pitch, so every setting uses 3 rows of the 13. **Nominal 272.5 = H_w + 32.5 (≥ H_w + 30, ICD-08 8.2)**: the face
  then spans z 272.5–422.5, covering H_w + 55 … H_w + 175 = 295–415. The ICD-08 stack tolerance (H_w ± 6)
  needs at most the 285 setting. Between steps, focus comes from the PRS-OPT coarse rail (PRS-OPT-R05).
* **PRS-OPT pattern on the pad (ICD-08 8.6, confirmed PR #33):** 4 × M6 × 15 at (±25, H_w + 80) and (±25, H_w + 160),
  centre z = H_w + 120 (87.5 mm above the plate bottom at nominal 272.5); 2 × Ø4 H7 dowels at (0, H_w + 70)
  and (0, H_w + 167), 97 mm apart. All features inside the 90 × 120 mm pad. `params.py` updated per ICD-08 8.6
  change log 2026-12-14.
* **Dock (PRS-DCK, PR #28):** the dock bar bolts to the column front faces at the holes above. The Ø64 changer
  corridor above C = (0, −60) up to H_w + 250 is free of bridge parts (CAD check, parts_report.md).

### 2.3 Granite pattern (R05, R08, ICD-08 8.3)
12 epoxied M6 inserts: 8 for the foot angles at (±127.225 ± 10, ±82.55), 4 for the PRS-CXY base plate at
(±45, −105) and (±45, +95). 4 pin bores: column pins at (±127.225, 0); CXY round pin at (0, 0) and diamond pin
at (0, +100) (ICD-08 8.3). The outer foot inserts are 15.2 mm from the granite edge (risk 4).

### 2.4 Isolation and kinematic mount (R02, R07, R11)
Tray MFR-201: 5052, 6.35 mm, SendCutSend, 325.5 mm square with spider cut-outs, 4 tabs bent up 40 mm to face
the granite sides (1.0 mm gap after a 3 mm Sorbothane bumper). 4 hemispheres at (±110, ±110). 3 balls under
the tray at (−130, −120) cone, (+130, −120) vee, (0, +140) flat; deck seats on the ICD-01 M6 / 25 mm grid.

## 3. Requirement compliance

### PRS-MFR-R01 — Granite plate
12 × 12 × 2 in black granite grade A (2.5 µm, ASME B89.3.7, Starrett catalog), McMaster 2245A999 custom size
per master BOM LL-07, **$400 allowance** (owner decision 19; ORD-006). Mass 14.58 kg at 3090 kg/m³ (upper bound,
Rock of Ages guide). Calibration certificate asked for in the order (I).

### PRS-MFR-R02 — Isolation, 8–15 Hz
Sprung load with the heaviest tool docked 32.82 kg → **18.1 lb per isolator**. Selected from the vendor's load
table (Sorbothane SPG rev. 06/2025 p. 8: match the load per isolator to the rated load; hemispheres deflect 20–30 %
at rated load): **4 × 0510120-70-10**, hemisphere Ø1.25 × 0.625 in, 70 duro, rated 15–22 lb. Static deflection
≈ 3.9 mm → f_n ≈ 8.0 Hz from static stiffness; Sorbothane's dynamic stiffness is higher, so f_n ≥ 8 Hz. Taller
hemispheres in range give 6–7.6 Hz (too soft). The vendor's online calculator blocks automated clients
(HTTP 403), so the owner runs it in the review (Q3); R02 is verified by tap test. Calc: `calcs/budgets_results.md` § R02.

### PRS-MFR-R03 — Bridge geometry
* 6061 columns and plate. The plate and every other bridge part fit the Carvera envelope (parts_report.md,
  bom.csv); the 440 mm columns are made by JLCPCB CNC under owner decision 22 (route `jlcpcb`).
* Clear span **210 mm ≥ 160**. Clear height **260–310 mm** in 12.5 mm steps, nominal 272.5 ≥ H_w + 30.
* Microscope face per ICD-08 8.6 (y = +40.0, 209 × 150 mm pad ≥ 90 × 120, pattern section 2.2). Dock face per
  PR #28 (column front faces). Column length 440 vs the plan's "≈ 394": the third bolt row (R09) needs it.

### PRS-MFR-R04 — Stiffness ≤ 0.2 µm at the tip for 0.5 N (bridge only)
3D frame FEA (`calcs/bridge_fea.py`, self-checked against closed form): the 0.5 N at the working point is carried
by the dock bar (rigid lever, PR #28's own compliance is its R11) to the two column front faces. Worst vertical
tip deflection of the bridge **0.0050 µm** over all five heights and both joint knock-down cases → margin × 40.
Lateral 0.5 N: ≤ 0.09 µm. Granite bending (outside the scope, information): 0.0007 µm. Test in 05-verification:
0.5 N dead weight on a stylus in the dock, camera reads the tip.

### PRS-MFR-R05 — Attachment, re-mount ≤ 10 µm
8 M6 epoxied inserts + 2 pins on Y = 0 (round left, diamond right, 254.4 mm apart). Free play worst case 15 µm at
the axis (fails), so the **bias procedure stays mandatory** (push −X/−Y ~20 N before torquing): estimated ≤ 2 µm
(**UNVERIFIED**; test: 10 re-mounts). Calc: `calcs/budgets_results.md` § R05.

### PRS-MFR-R06 — Thermal ≤ 1 µm/°C lateral
Feet friction-locked (slip only above a large excursion, thermal_drift § 1). **Y, microscope:** column centre →
back face (+50.8) → plate step (−10.8) → face (+40.0 from Y = 0) → PRS-OPT 6061 back plate and body back to the
axis (−40.0): **0.000 µm/°C**, ±0.040 with a ±1 ppm/K spread between 6061 parts — the ICD-08 face offset is in the
calc. **Y, tool:** 0.000 (PR #28 K), condition "column Y datum on Y = 0" met. **X:** symmetric, 0.010 µm/°C from
placement tolerance. Frame share **0.040 µm/°C**; listed loop terms **0.70 µm/°C ≤ 1**. Gradients (information):
1 °C left–right → 5.2 µm in X at the focal plane; 1 °C front–back across the columns → 17 µm bow at the plate
(microscope and dock move together; the wafer-referenced vision removes slow drift). Calc:
`calcs/thermal_drift_results.md`.

### PRS-MFR-R07 — Deck interface, mass ≤ 30 kg
3-point kinematic mount (cone/vee/flat) on the ICD-01 grid. Unit **28.83 kg** (margin 1.17): granite 14.58,
columns 9.11, plate 2.14, angles 0.70, tray 1.52, rest 0.79 (CAD masses agree within 0.06 kg, parts_report.md).
**Loaded station 34.74 kg ≤ 35 (ICD-01 §1.3)** and ≤ 35.1 (FRM-BAS C4b): margin 0.26 kg, with the PRS-CXY stages at
the high end of their estimate because the PBC mass is unpublished (flagged). Calc: `calcs/budgets_results.md`.

### PRS-MFR-R08 — Modularity, 50 and 100 mm stages
The stage pattern lives on the PRS-CXY base plate (ICD-08 8.3); the granite holds 4 inserts and 2 pins that never
change. The span (210 mm) and the |x| ≤ 92.7 zone near the granite (foot angles start at x = ±105, inserts at
|x| ≥ 117) take a ≤ 200 mm fixed body of a 100 mm-stroke X stage: flagged assumption until PBC (Q4 of 01).

### PRS-MFR-R09 — f1 ≥ 200 Hz with payload
FEA with PRS-OPT 1.25 kg at its CG (0, −5, H_w + 160) on the plate and the dock + heaviest tool (0.67 kg) lumped on
the columns (the dock bar not counted as a tie: conservative). Section study: 1 × 4 in columns 101–106 Hz,
1.5 × 4 in 170–191 Hz, **1.75 × 4 in 196–208 Hz** (widest that keeps the outer face on the granite).

| Clear height | 260 | 272.5 | 285 | 297.5 | 310 |
|---|---|---|---|---|---|
| f1 nominal joints (Hz) | 208 | 210 | 206 | 201 | **196** |

**R09 is met at every setting the ICD-08 stack tolerance can call for (260–285) and at 297.5; at 310 the model
gives 196 Hz, 2 % short** (review Q1). The first modes are X sway of the portal and fore-aft (Y) rocking. Joint
sensitivity: foot joint at 0.1× → 120–122 Hz; plate joint at 0.1× → 168–182 Hz. The foot contact stiffness is the
main unknown (UNVERIFIED, Rivin's contact model at half the soft end of its range); the tap test in
05-verification measures it. **Fallback (no ADR unless the tap test fails):** low-profile inboard foot brackets
on the inner column faces (z ≤ 60, |x| 92.7–105), two more granite inserts each: estimate f1 ≈ 219–220 Hz.
Calc: `calcs/bridge_fea_results.md`.

### PRS-MFR-R10 — Manufacturability
Every made part has a legal route and fits its envelope (bom.csv; gate_check). Carvera parts (plate, angles,
cups, seats): features ≤ 12.7 mm deep per setup (plate pockets 12.7, end steps 10.8, tapped holes ≤ 15 in the
25.4 pad done as helical Ø5 × 12.7 from the front then hand-tapped; reamed Ø4 dowels). The plate has two setups
(front and back) re-registered on the stock's ground faces against vise stops. The columns go to JLCPCB CNC, so the
Carvera Z-clearance risk of rev. A (risk 3) is gone.

### PRS-MFR-R11 — Lateral retention ±1.0 mm
Tray tabs with a 1.0 mm gap to the granite sides; worst excursion 1.0 mm < 1.5 mm DR-03 capture.

### PRS-MFR-R12 — Sibling interfaces
CXY: ICD-08 8.3 pattern in the granite. OPT: face y = +40, 4 × M6 on 50 × 80 + 2 × Ø4 (section 2.2). DCK: 2 × M6
per column front face at x = ±117.7, z = H_w + 18 / + 30; Ø64 corridor free (CAD). Y fixed point and Y thermal
centre in Y = 0 (pins and columns, section 2.2). All referenced to the optical axis.

## 4. Interfaces (ICD references)
| ICD | Content from this unit |
|---|---|
| ICD-01 station ↔ deck | 3 seats at local (−130, −120) cone, (130, −120) vee, (0, 140) flat; unit 28.83 kg, loaded station 34.74 kg ≤ 35 (§1.3 row updated in this PR); PRS height above the deck 719 mm (camera top). |
| ICD-02 / ICD-08 8.7 dock | column front faces per PR #28; ICD-08 8.7 text update is [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/) (PGM-REQ). |
| ICD-07 utilities | none; passive unit. Cables and vacuum pass between the columns. |
| ICD-08 | 8.3 granite ↔ CXY (adopted), 8.6 face (adopted), 8.8 envelope and 8.9-3 (updated in this PR). |

## 5. Fabrication routes and why
| Part | Route | Why |
|---|---|---|
| Granite, isolators, pins, balls, inserts, fasteners, epoxy | cots | bought items |
| Columns MFR-101 | jlcpcb | 440 mm > 300 mm Carvera axis; owner decision 22 (JLCPCB CNC or SendCutSend, cheaper quote); metal in the metrology loop (DR-01) |
| Bridge plate, foot angles | mill-carvera | metrology loop, datum faces; fit 300 × 200 × 130 |
| Ball cups, deck seats | mill-carvera | 100 N continuous load (PETG creep); offcuts |
| Isolation tray | sendcutsend | sheet part with bends, outside the metrology loop |

Cost estimate (UNVERIFIED, no quotes): bom.csv sum ≈ $946, of which the granite allowance is $400 and the two
columns ≈ $240 (quotes: owner action track).

## 6. Assembly outline (for 04-build)
1. Bond the 12 inserts and 4 pins in the granite (or receive vendor-installed, review Q6); cure 24 h.
2. Stand the columns on their pins; fit the foot angles finger-tight; **bias −X/−Y**, torque the angles to the
   granite, then to the columns.
3. Bridge plate at the chosen clear height (3 rows per column).
4. PRS-CXY base plate on its pins (PRS-CXY's procedure). Dock bar per PR #28.
5. Tray on the deck seats, hemispheres, granite; set the snubber gaps with a 1.0 mm feeler.

## 7. Verification hooks (for 05-verification)
R02 tap test on the granite (f_n); R04 0.5 N dead weight at the tip, camera; R05 10 re-mounts; R09 tap test on the
plate and the column tops (accelerometer or phone IMU), first peak ≥ 200 Hz at the chosen setting; R06 analysis plus
the M1 60-min drift log; R01/R03/R07/R08/R10/R11/R12 inspection against CAD and certificates.

## 8. Calculation index
`calcs/README.md`.

## 9. Risks and open items
| # | Risk / item | Impact | Mitigation / owner |
|---|---|---|---|
| 1 | Foot contact stiffness unverified; at 0.1× f1 ≈ 120 Hz | R09 | tap test at build; fallback inboard brackets (≈ 220 Hz); ADR only if the tap test fails |
| 2 | f1 196 Hz at the 310 mm setting (model) | R09 | only needed beyond the ICD-08 stack tolerance; review Q1 |
| 3 | PRS-FST envelope Ø170 swept ±25 mm in X reaches |x| = 108.1 > 105 (column inner faces), z 70–227 | collision | review Q4: PRS-FST keeps its widest parts off ±X; span stays 210 |
| 4 | Outer foot inserts 15.2 mm from the granite edge; vendor installation unknown | R05 | review Q6 (McMaster question, owner action track) |
| 5 | Loaded station margin 0.26 kg to 35 kg; PBC stage mass unpublished | ICD-01, C4b | weigh the stages on receipt; review Q7 |
| 6 | Isolator f_n near the 8 Hz lower bound | R02 | vendor calculator (review Q3); tap test; 0510130-70-10 is the softer/taller alternative, a stiffer one is a 1.00 in hemisphere at 70 duro if the load drops |
| 7 | Column quotes, JLCPCB vs SendCutSend | cost | owner action track |
| 8 | PRS height 719 mm above the deck: 185 mm left under SYS-001 for the roof and FFU | SYS-001 | FRM-ENC check (ICD-08 8.9-5) |
| 9 | Front–back gradient bows the columns 17 µm/°C at the plate | SYS-013 | no one-sided heat source on the columns; vision is referenced to the wafer |
