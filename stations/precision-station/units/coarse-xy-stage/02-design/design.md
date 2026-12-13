# PRS-CXY · Coarse XY stage (2x 50 mm ballscrew + linear magnet encoders) — Design

| | |
|---|---|
| Stage | 02-design (agent), 2026-12-13 |
| Inputs | `01-requirements/requirements.md` (R01–R13), plan.md 5 and 6.1 |
| Calcs | `calcs/encoder_field.py` → `encoder_field_results.md` (EF); `calcs/cxy_budgets.py` → `cxy_budgets_results.md` (BU) |
| CAD | `cad/cxy_parts.py` (CadQuery, parametric) → `cad/step/*.step`, `cad/parts.json`; `cad/check_clearance.py` |
| Procedure | `calibration-procedure.md` (glass-scale LUT calibration) |
| BOM | `bom.csv` |

**Status of numbers.** Every stage dimension is a placeholder marked UNVERIFIED in `cad/stage_params.yaml`
because no readable drawing exists for the generic listing (section 2.1). The CAD regenerates from that file;
nothing is milled before the receipt inspection replaces those values (R02) and the review gate passes.

## 1. Concept and alternatives considered

| Option | Why not / why |
|---|---|
| Open loop on the stepper + screw | screw lead error and backlash of a generic stage (R4 in plan.md 13) cannot give R04/R05 |
| Rotary MT6835 on the motor shaft | measures the screw, not the carriage: lead error, backlash and Abbe stay uncorrected |
| Commercial glass/magnetic linear scale (1 µm) | ≥ $150 per axis plus reader, needs its own interpolator; does not reuse the MT6835/RP2350 chain of ELC-MCB board B |
| **Linear magnet array + MT6835 (chosen, plan.md)** | ~$1 of magnets per axis, same chip and SPI bus as the fine stage, 2.9 nm LSB / 25 nm rms noise (EF §6); all its errors are static → one glass-scale LUT fixes them |

Stack (plan.md 6.1): granite → **base plate** → Y stage → **cross plate** → X stage (rotated 90°) →
**top plate** (riser pads) → fine stage → chuck. Each axis carries its magnet strip on the moving plate and its
sensor on the plate below, so the sensor cables never move with that axis.

## 2. Bought stage

### 2.1 What the market sells (research 2026-12-13)
"50 mm linear stage actuator, square linear slide rail, NEMA 11" listings (Amazon B07RKHPDDP / B07K7FWDZJ,
vxb.com, AliExpress 3256804089140874 / 3256807030962662, Befenybay, BELTXTROPHE):

| Property | Listing values | Source |
|---|---|---|
| Screw | **T6 × 1 trapezoidal lead screw is the common default**; options T6 × 2/4/6/12. Ballscrew variants exist but are not the default | vxb.com product page ("T0601-50 stroke slide table", "T6*1"); Amazon T-type listings |
| Lead | 1 mm (default), 2, 4, 6, 12 mm | same |
| Load | "Maximum load 3 kg; vertical 1 kg" (vxb); 2.5 kg horizontal / 1 kg vertical (Amazon); one outlier 5 kg | listings |
| Motor | NEMA 11, 24 V, 0.6 A, 0.07 N·m, 1.8°, 28 × 28 × 30 mm | vxb.com |
| Speed / repeat | "fastest 40 mm/s"; "±0.05 mm" repeat; "0.02–0.03 mm accuracy" | listings |
| Size | "total length = effective stroke + 75 mm"; "moving panel 30 × 32 mm"; rail MGN7/8/9 (conflicting) | Amazon / AliExpress listings — UNVERIFIED |
| Hole patterns, heights, mass | **not published** in any readable source | — |

**Decision:** buy the **ballscrew 0601 (6 mm, 1 mm lead)** variant if the listing states it (Q3); the design works
with the T6 variant too (closed loop on the linear encoder; BU §2 shows ×12 thrust margin) but settle is
better with a ballscrew. 1 mm lead: 10 mm/s needs only 600 rpm and gives the finest motor resolution
(20 µm per electrical period, 50 pole pairs).

### 2.2 Receipt inspection (feeds R02 and the CAD)
Measure and enter into `cad/stage_params.yaml`: body length/width, carriage-top height above the base,
carriage hole pattern and thread, base hole pattern and thread, motor height above the base, mechanical
stroke between internal stops, mass. Then run `python3 cad/cxy_parts.py && python3 cad/check_clearance.py`
(must print 0 interferences) and set `verified:` to the date. The R02 tests (lead, backlash, straightness,
pitch/yaw) are written in 05-verification later; on receipt use a dial indicator on the carriage over 50 mm
against a granite straight edge for straightness and the camera on the glass scale for lead.

## 3. Mechanical design (CAD: `cad/cxy_parts.py`)

Frame: origin on the optical axis at the granite top, axes at mid-travel; X right, Y back, Z up.

| Part | Size (mm) | Mass | Route | Key features |
|---|---|---|---|---|
| CXY-M01 base plate | 120 × 230 × 10 | 733 g | mill-carvera, 6061 | 4 × M6 c'bore (90 × 200) + Ø6 hole + Ø6 slot to granite; Y-stage holes for **both** 50 and 100 mm stages; Y sensor bracket; Y stops |
| CXY-M02 cross plate | 180 × 82 × 6 | 234 g | mill-carvera | offset +7 mm in Y to clear the Y motor at −Y end of travel; Y-carriage c'bores (top), X-stage c'bores (bottom) for both stage lengths; Y strip below; X sensor bracket and X stops on top |
| CXY-M03 top plate | 84 × 100 × 6 + 4 mm pads | 138 g | mill-carvera | offset +8 mm in X to clear the X motor; 6 riser pads put the fine-stage seat at z = 70, 4 mm above the X motor top (z = 66); M4 pattern 56 × 56 + Ø4 hole + slot (placeholder for PRS-FST-R10) |
| CXY-M04 encoder holder (×2) | 84 × 8 × 10 | 15 g | mill-carvera | 26 bores Ø3.05 × 5.1 at 3.000 mm pitch; magnets 0.1 mm below the face; polarity witness marks; 2 × M3 (brass screws) between magnets at x = ±24 |
| CXY-M05 sensor bracket (×2) | 30 × 24 × 7.5 | 14 g | mill-carvera | height computed from the stack; slots ±1.5 mm lateral; board on a shim pack |
| CXY-M06/07 stop blocks (×2 + ×2) | 14 × 12 × 30 | 13 g | mill-carvera | M4 set screw + jam nut = the hard stop |
| CXY-P01 magnet jig | 84 × 20 × 6 | 11 g | print-ad5m PETG | bolts on the holder; guide bores Ø3.25; "N" dimples |
| CXY-P02 chain bracket (×4) | 30 × 20 × 16 | 5 g | print-ad5m PETG | drag-chain ends |

Stack heights (placeholder stage height 22 mm): base plate top 10, cross plate 32–38, top plate 60–66, fine-stage
seat 70 mm above the granite. `check_clearance.py` places every part and both stage envelopes at the 9
combinations of {−26.5, 0, +26.5} mm per axis: **0 interferences** (it found and drove the fixes for two:
plates hitting the motors, and stop blocks hitting the top plate).

## 4. Linear magnet-array encoder

### 4.1 Geometry (chosen by calculation, EF)
* 26 × N52 Ø3 × 5 mm magnets per axis, axes vertical, alternating N/S at 3.000 mm pitch (6 mm period),
  bonded in the 6061 holder with their faces 0.1 mm below the holder face.
* The MT6835 lies **flat, face toward the magnet faces, 1.0 mm gap (R07), offset 2.5 mm sideways from the row
  axis** (sensing centre 1.0 mm outside the magnet edge). Above an alternating row and off its axis,
  Bx ∝ sin(kx) and By ∝ cos(kx), so the in-plane field rotates once per 6 mm — the rotary arrangement of the
  fine stage laid flat.
* Why this and not the alternatives (EF §1 and design scan):
  * chip centred over the row: By = 0, the field only flips sign — no angle;
  * chip standing on edge facing the row: the sensing centre is 2.2–2.5 mm inside the package
    (datasheet §13, X/Y = 2.45–2.55 / 2.15–2.25 mm) → ≥ 3.2 mm from the magnets → 15–25 mT, below the 30 mT minimum;
  * chip beside the row at magnet mid-height: field passes through zero (non-monotonic angle).
* Result at the nominal point: |B| = **39–41 mT** over the travel (R11 needs ≥ 36), Bx/By amplitude ratio 1.04,
  raw non-linearity **54 µm p-p** (ideal strip). Lateral offset 2.5 mm was the smallest-error point with
  ≥ 36 mT; a 0.9 mm gap reduces the raw error to 26 µm p-p at 43 mT ("tune" value of R07).
* Strip length 78 mm of magnets: the error stays within 125 % of its central value to ±28.5 mm, i.e. 2 mm beyond
  the 53 mm hard-stop travel each side (EF §3).

### 4.2 Resolution and linearity estimate
| Quantity | Value | Basis |
|---|---|---|
| LSB (21 bit over 6 mm) | 2.86 nm | EF §6 |
| Noise | 25 nm rms (75 nm 3σ) | MT6835 TN 0.0015° rms (datasheet table 5); UNVERIFIED at 40 mT → calibration step 1 measures it |
| Usable resolution | ~60 nm (plan.md "100 000 counts per period") | 2.4 × rms noise |
| Hysteresis | 0.18 µm | MT6835 0.011° typ, set HYST minimum |
| Raw non-linearity, ideal strip | 54 µm p-p | EF §2 |
| Extra from magnet scatter (σ 12.5 µm position, 1 % Br) | 91 µm p-p mean, 109 max | EF §4, Monte-Carlo 20 strips |
| Chip INL (factory cal.) | ±8.3 µm per period | ±0.5° typ, datasheet table 5 |
| After glass-scale LUT, 0.1 mm step | 0.24 µm p-p interpolation residual; total accuracy budget **±1.9 µm** | EF §5, BU §3.2 |
| Sensitivity to sensor motion after calibration | 0.29 µm per µm of gap, 0.17 µm per µm lateral | EF §2 → re-calibrate after any re-mount |

### 4.3 Polarity jig and bonding (R07)
1. Clean bores and magnets (IPA). Bolt the PETG jig onto the holder through the two M3 holes.
2. Insert magnets one at a time in order from one end, **N face down into bores with a dimple, S face down
   into the others**; check each with a marked reference magnet on a stick (attract / repel) before seating.
   Alternating neighbours attract, so a wrong magnet is immediately felt and visible.
3. Fill each bore with a drop of 2-part epoxy (BOM CXY-C13) before inserting; press to the bottom with a
   Ø2.5 brass rod; the 0.1 mm recess is set by the bore depth.
4. Cure 24 h at room temperature, holder face down on a flat glass plate (magnets self-align to the bore
   bottom). Verify with a Hall probe or magnetic viewing film: 26 alternating poles, no gaps.

### 4.4 Sensor mounting
The encoder board sits on precision shims (CXY-C11) on the bracket; gap = 1.00 mm checked with feeler gauges
(1.00 slides, 1.10 does not). Lateral offset set with the slotted bracket to 2.5 ± 0.1 mm using the gauge
line on the jig (or by maximising Bx/By symmetry read from the status registers). Both are locked and must
not be touched after calibration.

## 5. Requirement compliance

### PRS-CXY-R01 · Travel ≥ 50 mm + 3 mm over-travel
Hard stops (M4 set screws on CXY-M06/M07) are placed at ±26.5 mm from mid-travel (53 mm total, reading of
Q1). The stage's own mechanical stroke must be ≥ 53 mm (`mech_stroke`, UNVERIFIED — receipt check). The
encoder strip is good to ±28.5 mm (EF §3), so a 3 mm-per-end reading (56 mm) is also covered on the sensing
side if the stage allows it. `check_clearance.py` verifies no collision at the stops. **Met by design, verify T.**

### PRS-CXY-R02 · On receipt: lead, backlash, straightness, pitch/yaw
Procedure in section 2.2 (dimensions) plus the tests to be written in 05-verification. Lead options 1–12 mm are
inside "expected 1–4 mm" for the recommended 1 mm variant. Straightness ≤ 10 µm and pitch/yaw ≤ 50 µrad are
the stage's properties: if they fail, use a spare (2 spares on the M0 list). Note: the repeatable part of
pitch/yaw is calibrated out at the wafer plane (BU §3). **Design provides the procedure; result is a test.**

### PRS-CXY-R03 · Moving load ≤ 50 % of rating; ≤ 2.0 kg
BU §1: X carriage carries 1.24–1.57 kg, Y carriage 1.92–2.43 kg. R03 as worded (X stage + fine stage + chuck)
is 1.49–1.94 kg → **meets ≤ 2.0 kg**. The **50 % rule is not met** by 2.5–3 kg-rated stages (Y 64–97 %); it
needs ≥ 4.9 kg rating. Plates were already thinned (top 6 mm, cross 6 mm). **Open: Q2** (options and
recommendation in requirements.md). Not waived without an ADR.

### PRS-CXY-R04 · Bidirectional repeatability ≤ 5 µm (3σ)
Closed loop on the linear encoder (backlash excluded). Budget BU §3.1: RSS **1.14 µm** (dominant: non-repeatable
Abbe 0.79 µm at a 158 mm offset, servo window 0.5 µm, thermal 0.5 µm). Margin ×4.4. **Met by analysis, verify T.**

### PRS-CXY-R05 · Accuracy after calibration ≤ ±3 µm over 50 mm
Glass-scale LUT at the wafer plane, 0.1 mm step (calibration-procedure.md). Budget BU §3.2: **±1.91 µm**
(dominant: glass scale ±1.0, cross-axis coupling ±1.0 UNVERIFIED, repeatability 1.14). Margin 1.1 µm; a 2D
check is part of the procedure. **Met by analysis, verify T.**

### PRS-CXY-R06 · 10 mm/s; settle to ±2 µm in ≤ 300 ms
BU §2: 600 rpm, thrust margin ×32 (ballscrew) / ×12 (T6), first axial mode ≈ 198–323 Hz, loop bandwidth
40 Hz → settle ≈ **40 ms**. Same-direction final approach in FW-MOT if a lead screw is delivered.
**Met by analysis, verify T.**

### PRS-CXY-R07 · Encoder strip: milled 6061 holder, polarity jig, shim gap 1.0 ± 0.1 mm
CXY-M04 (milled 6061), CXY-P01 jig and bonding steps (4.3), shim pack + feeler check (4.4). The ±0.1 mm gap
band keeps |B| at 35–44 mT (EF §2), inside R11. **Met by design, verify I.**

### PRS-CXY-R08 · Homing by hard stop + encoder; repeat ≤ 2 µm
BU §3.3: stop selects the 6 mm period (needs ±3 mm, allotted ±1.5 mm), the encoder gives the position:
**0.26 µm** repeatability expected. Low-current stall into the M4 stop screw, back off 0.5 mm, read encoder
(FW-MOT homing; upstream HOMING_CURRENT 0.15). **Met by analysis, verify T.**

### PRS-CXY-R09 · Cables in drag chains; no cable force on the fine stage
Y-axis sensor is fixed (base plate); X sensor rides on the cross plate. Two drag chains (CXY-C05, 10 × 10 mm,
R18, igus E2 micro class with a published ≥ 1 M cycle rating, DR-12):
* chain Y: base plate → cross plate: X motor, X encoder, fine-stage cable bundle, chuck vacuum line;
* chain X: cross plate → top plate: fine-stage cable bundle + vacuum line.
All cables are clamped on the top plate (strain relief) before they reach the fine-stage base, so the chain
force goes into the top plate, not the fine-stage moving parts (PRS-FST-R09 handles the last vacuum loop).
Chain brackets CXY-P02. **Met by design, verify I.**

### PRS-CXY-R10 · 100 mm stages fit the same adapter pattern
Base plate and cross plate carry the 50 mm **and** 100 mm stage body hole patterns (`stage_100` in
stage_params.yaml: body 175 mm, holes 155 mm apart, assumed same section — UNVERIFIED). The base plate is long
enough (230 mm) for the 100 mm stage + motor; the encoder strip must be re-made with 43 magnets (same holder
design, `n_magnets`). The granite pattern does not change (PRS-MFR-R08). **Met by design (assumption), verify I.**

### PRS-CXY-R11 · Field 36–200 mT at the sensing centre; WEAKFIELD never set
EF §1–2: 39–41 mT at the nominal point, 35–44 mT over the R07 gap band (lowest corner 35 mT at gap 1.1 mm —
1 mT under the 20 % margin; the 30 mT datasheet minimum is still kept). Status-bit check in the calibration
procedure step 0. **Met by analysis at nominal gap; verify T.**

### PRS-CXY-R12 · Granite interface: 2 dowels + ≤ 4 × M6, re-mount ≤ 10 µm
Base plate: Ø6 round hole + Ø6 slot (exact constraint in the plane) + 4 × M6 c'bore on 90 × 200 mm. Pattern
**proposed** to PRS-MFR (ICD-08 proposal in the PR). **Met by design, verify I/T.**

### PRS-CXY-R13 · Fine-stage interface: 2 dowels + screws; face flat ≤ 20 µm
Top plate: 4 × M4 on 56 × 56, Ø4 hole + Ø4 slot, on 6 riser pads face-milled in one setup (Carvera runout
< 0.01 mm, plan.md 5.1 → pad coplanarity well inside 20 µm, verify on a surface plate). Pattern is a placeholder
until PRS-FST-R10 is defined. **Met by design, verify I.**

## 6. Interfaces (ICD references)
| Interface | Definition here | ICD |
|---|---|---|
| Base plate ↔ granite | 4 × M6 on 90 × 200, Ø6 hole + slot on the Y axis 210 mm apart | proposed ICD-08 (PRS stack), with PRS-MFR |
| Top plate ↔ fine stage | seat at z = 70 mm (placeholder stack), 4 × M4 56 × 56, Ø4 hole + slot | proposed ICD-08, with PRS-FST |
| Encoders ↔ board B | 2 × MT6835 on the board-B SPI (shared bus, one CS each), 3.3 V | ICD-06 / ELC-MCB-R03 |
| Motors ↔ board B | 2 × NEMA 11, ≤ 0.6 A, 4 wires each | ELC-MCB-R03 |
| Firmware | cartesian X/Y in mm, homing to stop, LUT load/store M-code, same-direction approach | ICD-06 / FW-MOT-R02, R03 |
| Calibration | camera line finder, pixel scale | PRS-OPT-R06, SW-VIS |

## 7. Fabrication routes and why (cheapest legal route per part)
* **Plates, holders, brackets, stop blocks → mill-carvera (6061).** All in the metrology loop (DR-01: metal only)
  or need stiffness; all fit 300 × 200 × 130 mm (largest 120 × 230 → rotate: 230 × 120 fits 300 × 200).
  Base plate needs 10 mm stock of 125 × 235. Two-sided parts use their dowel/carriage holes as re-registration
  features (DR-08). Smallest internal radius: Ø3.05 bores (1/16" or 3 mm tool), slots Ø3.4 → ≥ 0.8 mm radius OK.
* **Magnet jig, chain brackets → print-ad5m (PETG).** Not in the loop, no heat, no chemicals (plan.md 5.1 rule
  "print unless in loop, hot or wetted").
* **Stages, magnets, MT6835 boards, scale, chains, fasteners → cots.** SendCutSend was not used: no part is a
  plain sheet part with non-critical faces (the plates need c'bores, flat datum faces and positional holes).
* Estimated material/COTS cost of the unit ≈ $443 (bom.csv; all prices UNVERIFIED estimates for PGM-BOM).

## 8. Risks and open questions
| # | Item | Impact | Action |
|---|---|---|---|
| Q1 | over-travel reading (3 mm total vs per end) | R01 | owner |
| Q2 | stage rating 2.5–3 kg vs 50 % rule | R03 | owner: higher-rated variant or ADR |
| Q3 | ballscrew vs T6 lead screw in the delivered stage | R06 settle | owner: pick a listing that states ballscrew 0601 |
| Q4 | MT6835 module (unknown sensing-centre position) vs ELC-MCB board | R07/R11 set-up time | Intake to ELC-MCB recommended |
| Q5 | glass micrometer with ≤ ±1 µm certificate | R05 (largest budget term) | owner purchase |
| R-a | stage dimensions UNVERIFIED | adapter plates | receipt inspection + regenerate CAD before milling |
| R-b | gap sensitivity 0.29 µm/µm | R04/R05 | rigid bracket, locked after calibration, re-cal triggers |
| R-c | fine-stage mass and height UNVERIFIED | R03, Abbe term in R04 | PRS-FST to publish mass and wafer-plane height |
| R-d | 100 mm stage section assumed same as 50 mm | R10 | check the 100 mm listing before v1.1 |
