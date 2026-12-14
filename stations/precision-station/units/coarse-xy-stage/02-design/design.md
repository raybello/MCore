# PRS-CXY · Coarse XY stage (2x 50 mm ballscrew + linear magnet encoders) — Design

| | |
|---|---|
| Stage | 02-design (agent), 2026-12-13; revised in 03-review 2026-12-14 (section 0) |
| Inputs | `01-requirements/requirements.md` (R01–R13), plan.md 5 and 6.1 |
| Calcs | `calcs/encoder_field.py` → `encoder_field_results.md` (EF); `calcs/cxy_budgets.py` → `cxy_budgets_results.md` (BU) |
| CAD | `cad/cxy_parts.py` (CadQuery, parametric) → `cad/step/*.step`, `cad/parts.json` (integral guide) and `cad/step/mgn/*.step`, `cad/parts_mgn.json` (MGN add-on option); `cad/check_clearance.py` → `cad/check_clearance_output.txt` |
| Procedure | `calibration-procedure.md` (glass-scale LUT calibration) |
| BOM | `bom.csv` |

**Status of numbers.** The stage is the PBC Linear BE111S-B0601-50-AK1-0-100 (owner decision 21, ORD-002). Only the
listing facts are known (ballscrew 6 × 1 mm, length 50 mm, external AK1 nut, NEMA 11, motor body ≤ 32 mm, 1.00 A).
Every other stage dimension is a placeholder marked UNVERIFIED in `cad/stage_params.yaml`. The CAD regenerates from
that file; **nothing is milled before the receipt inspection** replaces those values (R02, 04-build rule).

## 0. Changes since the 02-design gate (review pass, 2026-12-14)

Plane: [MCORE-23](https://plane.raybello.com/voltpak/browse/MCORE-23/) (PRS-CXY). The 02-design gate (PR #8) stays
passed; these changes answer the review questions and the interfaces fixed after it (ICD-08, owner decisions 20, 21, 32).

| # | Change | Where |
|---|---|---|
| C1 | Stage = **PBC BE111S-B0601-50** (ballscrew 0601, 1 mm lead, required rating ≥ 4.9 kg). `stage_params.yaml` placeholders redone around the PBC listing; `mass_kg`, `rated_load_kg`, `mech_stroke` added | 2, `cad/stage_params.yaml` |
| C2 | Guide/carriage of the BE111S is **not confirmed** (owner PBC call, [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)). The **2 × MGN9 rail add-on per axis** is designed as a ready option (`guide: mgn_addon`): CAD, clearance check and load budget run for both. **Flag:** the add-on raises each stage from 22 to 30 mm, so the seat plane goes from z 70.0 to z 86.0 (ICD-08 8.2 / 8.4) | 3.1, `cad/`, BU §1.2 |
| C3 | Base plate holes to **ICD-08 8.3**: round Ø6 H7 dowel at (0, 0) on the optical axis, diamond pin at (0, +100), 4 × M6 at (±45, −105) and (±45, +95) | 3, R12 |
| C4 | Top plate to **ICD-08 8.4**: Ø140 (144 g) with 5 riser pads under the R 60 pattern (3 × M4 at 0/120/240°, 2 × Ø4 H7 at 60/300°), seat plane z 70.0. A flat at x = −35 keeps the plate clear of the X motor at the −X stop. The Ø16 cable hole cannot go through (the X carriage sits under the axis): it is a Ø16 × 3 recess plus a 12 × 3 mm channel to −Y in the top face, which with the 4 mm pad gap gives a 7 mm cable passage under FST-BAS. ICD wording change → PGM-REQ intake [MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/) | 3, R13 |
| C5 | X hard stops act on a **stop dog** under the top plate (the round plate has no straight ±X edge on the cross plate); Y stops moved to x = −30 (clear of the ICD-08 M6 counterbores) | 3, R01 |
| C6 | `check_clearance.py` re-run, both guide options, 9 travel corners each: **0 interferences** | `cad/check_clearance_output.txt` |
| C7 | Load budget re-run with the new top plate, FST 1.43 kg (v1.0) / 1.23 kg (MVP), CHK ≤ 90 g, R03 ≤ 2.45 kg: **met for M1, not guaranteed for v1.0** (R03) | BU §1 |
| C8 | Abbe offsets from H_w = 240 mm (ICD-08 8.2) instead of the 180 mm estimate: R04 RSS 1.14 → **1.36 µm**, R05 ±1.91 → **±2.05 µm** | BU §3 |
| C9 | Over-travel = **3 mm in total, 53 mm between hard stops** (owner decision). FW-MOT soft limits **±25.5 mm** inside the ±26.5 mm stops (FW-MOT-R12) | R01 |
| C10 | Encoder gap nominal **0.95 mm** (owner decision), set band 0.85–1.05 mm: 37–46 mT over the band, so R11 (≥ 36 mT) holds at every corner; raw error 40 µm p-p; LUT residual 0.17 µm p-p | 4, EF §1–2, 5 |
| C11 | M1 encoders are the **MT6835 modules of ORD-008**; their sensing-centre position is measured on receipt and entered in `stage_params.yaml` before the bracket is milled. The ELC-MCB small encoder board is a v1.0 item | 4.4, bom.csv |
| C12 | The PBC motor is rated 1.00 A; ELC-MCB-R03 drives NEMA 11 at ≤ 0.6 A. Thrust at 0.6 A: 119 N vs 6.3 N needed (×19) | R06, BU §2 |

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

**Decision (owner decision 21, 2026-12-13):** **PBC Linear BE111S-B0601-50-AK1-0-100**, ballscrew 0601 (6 mm, 1 mm
lead), NEMA 11, rated ≥ 4.9 kg horizontal (to be confirmed on the PBC call, MCORE-83); T6 lead-screw and generic
2.5–3 kg stages are not accepted. 1 mm lead: 10 mm/s needs only 600 rpm and gives the finest motor resolution
(20 µm per electrical period, 50 pole pairs).

Known from the PBC listing (https://pbclinear.com/products/be111s-b0601-50-ak1-0-100): 6 mm × 1 mm ballscrew, length
50 mm, external AK1 nut, NEMA 11, motor body ≤ 32 mm, rated current 1.00 A. Not known (asked on the call): whether the
BE111S has its own guided carriage, its rated load, moment rating, straightness, and whether "50 mm" is the stroke
(R01 needs ≥ 53 mm between stops; if the stroke is only 50 mm, the 100 mm length is the fallback, which R10 already
provides for).

### 2.2 Receipt inspection (feeds R02 and the CAD)
**Rule: no part of this unit is milled before this inspection is done and the CAD is regenerated (04-build).**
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
| CXY-M01 base plate | 120 × 230 × 10 | 734 g | mill-carvera, 6061 | ICD-08 8.3: 4 × M6 c'bore at (±45, −105/+95), Ø6 H7 round-dowel hole at (0, 0), Ø6 H7 diamond-pin hole at (0, +100); Y-stage holes for **both** 50 and 100 mm stages; Y sensor bracket; Y stops at x = −30 |
| CXY-M02 cross plate | 180 × 82 × 6 | 234 g | mill-carvera | offset +7 mm in Y to clear the Y motor at −Y end of travel; Y-carriage c'bores (top), X-stage c'bores (bottom) for both stage lengths; Y strip below; X sensor bracket and X stops on top |
| CXY-M03 top plate | Ø140 × 6 + 4 mm pads (bbox 105 × 140) | 144 g | mill-carvera | ICD-08 8.4: 5 riser pads Ø10 put the fine-stage seat at z = 70.0, 4 mm above the X motor top (z = 66); 3 × M4 tapped on R 60 at 0/120/240°, 2 × Ø4 H7 on R 60 at 60/300°; flat at x = −35 clears the X motor; Ø16 cable recess + 12 × 3 channel to −Y; 3 mm underside lightening ring r 17–52 |
| CXY-M08 X stop dog | 10 × 10 × 12 | 3 g | mill-carvera | under the top plate at y = −27; the X stop screws hit its faces |
| CXY-M04 encoder holder (×2) | 84 × 8 × 10 | 15 g | mill-carvera | 26 bores Ø3.05 × 5.1 at 3.000 mm pitch; magnets 0.1 mm below the face; polarity witness marks; 2 × M3 (brass screws) between magnets at x = ±24 |
| CXY-M05 sensor bracket (×2) | 30 × 24 × 7.5 | 14 g | mill-carvera | height computed from the stack; slots ±1.5 mm lateral; board on a shim pack |
| CXY-M06/07 stop blocks (×2 + ×2) | 14 × 12 × 30 (Y) / 14 × 12 × 21 (X) | 13 / 9 g | mill-carvera | M4 set screw + jam nut = the hard stop |
| CXY-P01 magnet jig | 84 × 20 × 6 | 11 g | print-ad5m PETG | bolts on the holder; guide bores Ø3.25; "N" dimples |
| CXY-P02 chain bracket (×4) | 30 × 20 × 16 | 5 g | print-ad5m PETG | drag-chain ends |

Stack heights (placeholder stage height 22 mm): base plate top 10, cross plate 32–38, top plate 60–66, fine-stage
seat 70.0 mm above the granite (ICD-08 8.2). `check_clearance.py` places every part and both stage envelopes at the 9
combinations of {−26.5, 0, +26.5} mm per axis: **0 interferences** for both guide options (`check_clearance_output.txt`;
it found and drove the fixes for: plates hitting the motors, stop blocks hitting the top plate, the Ø140 plate hitting
the X motor (→ flat at x = −35), and in the MGN option the blocks hitting the actuator and the X stops).

### 3.1 MGN rail add-on (ready option, `guide: mgn_addon`) — flagged
Used only if the PBC call shows the BE111S is a screw + nut + motor without its own guided carriage. Per axis:

| Item | Value | Source |
|---|---|---|
| Rails | 2 × MGN9, 100 mm, at ±25 mm from the actuator axis, each on a 6061 riser bar 100 × 12 × 20 (CXY-M09, 63 g) | HIWIN MG catalogue (W_R 9, H_R 6.5) |
| Blocks | 2 × MGN9H (H 10, W 20, L 39.9, M3 on 15 × 16), the moving plate bolts on them | HIWIN MG catalogue |
| Drive | AK1 nut coupled to the moving plate by a 4 mm 6061 nut bracket (CXY-M10); nut flange pattern from the PBC drawing (UNVERIFIED) | — |
| Stage height | **30 mm** (22 mm integral): screw axis 14 mm (NEMA 11 flange on the same face) + AK1 nut radius 12 (UNVERIFIED) + 4 mm bracket | `stage_params.yaml` `mgn_layout` |
| Layout | encoder rows move out to 40 mm from the axis, cross plate 180 × 110, X stop dog at y = −42 | `stage_params.yaml` `mgn_layout` |
| Seat plane | **z 86.0** instead of 70.0 → ICD-08 8.2/8.4 change ([MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/)) and +16 mm on H_w (PRS-MFR bridge range 260–310 mm absorbs it) | `cad/parts_mgn.json` |
| Load | rated by the blocks, 2 × 4.02 kN static per axis → R03 ratio 0.4 % (BU §1.2) | BU §1.2 |

If chosen: owner orders 4 rails + 4 blocks (+ spares) with ORD-002 (MCORE-83 comment), `guide:` is set to
`mgn_addon`, and PGM-REQ updates ICD-08 8.2 and 8.4.

## 4. Linear magnet-array encoder

### 4.1 Geometry (chosen by calculation, EF)
* 26 × N52 Ø3 × 5 mm magnets per axis, axes vertical, alternating N/S at 3.000 mm pitch (6 mm period),
  bonded in the 6061 holder with their faces 0.1 mm below the holder face.
* The MT6835 lies **flat, face toward the magnet faces, 0.95 mm gap (R07), offset 2.5 mm sideways from the row
  axis** (sensing centre 1.0 mm outside the magnet edge). Above an alternating row and off its axis,
  Bx ∝ sin(kx) and By ∝ cos(kx), so the in-plane field rotates once per 6 mm — the rotary arrangement of the
  fine stage laid flat.
* Why this and not the alternatives (EF §1 and design scan):
  * chip centred over the row: By = 0, the field only flips sign — no angle;
  * chip standing on edge facing the row: the sensing centre is 2.2–2.5 mm inside the package
    (datasheet §13, X/Y = 2.45–2.55 / 2.15–2.25 mm) → ≥ 3.2 mm from the magnets → 15–25 mT, below the 30 mT minimum;
  * chip beside the row at magnet mid-height: field passes through zero (non-monotonic angle).
* Result at the nominal point (gap **0.95 mm**, owner decision): |B| = **41–42 mT** over the travel (R11 needs ≥ 36),
  Bx/By amplitude ratio 1.02, raw non-linearity **40 µm p-p** (ideal strip). Over the set band 0.85–1.05 mm the field
  stays at **37–46 mT**. Lateral offset 2.5 mm was the smallest-error point with ≥ 36 mT.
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
| After glass-scale LUT, 0.1 mm step | 0.17 µm p-p interpolation residual; total accuracy budget **±2.05 µm** | EF §5, BU §3.2 |
| Sensitivity to sensor motion after calibration | 0.29 µm per µm of gap, 0.16 µm per µm lateral | EF §2 → re-calibrate after any re-mount |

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
M1 uses the **MT6835 modules of ORD-008** (owner decision). Their sensing-centre position on the board is not
published: measure it on receipt (package position under a microscope, datasheet die offset) and enter it in
`stage_params.yaml` before the sensor bracket is milled. The ELC-MCB small encoder board with a defined sensing
centre is a v1.0 item. The board sits on precision shims (CXY-C11) on the bracket; gap = 0.95 mm checked with feeler
gauges (0.90 slides, 1.00 does not). Lateral offset set with the slotted bracket to 2.5 ± 0.1 mm using the gauge
line on the jig (or by maximising Bx/By symmetry read from the status registers). Both are locked and must
not be touched after calibration.

## 5. Requirement compliance

### PRS-CXY-R01 · Travel ≥ 50 mm + 3 mm over-travel
Over-travel is **3 mm in total, 53 mm between hard stops** (owner decision 2026-12-13, Q1). Hard stops (M4 set screws
on CXY-M06 against the cross plate for Y, on CXY-M07 against the X stop dog CXY-M08) sit at ±26.5 mm from mid-travel.
FW-MOT soft limits are **±25.5 mm** (FW-MOT-R12), so the working range is 51 mm ≥ 50 mm and a normal move never
reaches a stop. The PBC stage must give ≥ 53 mm between its own internal stops (`mech_stroke`, UNVERIFIED — asked on
the PBC call and checked on receipt; fallback 100 mm length). The encoder strip is good to ±28.5 mm (EF §3).
`check_clearance.py` verifies no collision at the stops. **Met by design, verify T.**

### PRS-CXY-R02 · On receipt: lead, backlash, straightness, pitch/yaw
Procedure in section 2.2 (dimensions) plus the tests to be written in 05-verification. Expected lead 1 mm (ballscrew
0601, plan.md v1.2). Straightness ≤ 10 µm and pitch/yaw ≤ 50 µrad are
the stage's properties: if they fail, use a spare (2 spares on the M0 list). Note: the repeatable part of
pitch/yaw is calibrated out at the wafer plane (BU §3). **Design provides the procedure; result is a test.**

### PRS-CXY-R03 · Moving load ≤ 50 % of the rating (≥ 4.9 kg) → ≤ 2.45 kg
BU §1.1 (integral guide, new Ø140 top plate 144 g, FST 1.23 kg MVP / 1.433 kg v1.0, CHK ≤ 90 g, PBC stage
0.35–0.50 kg UNVERIFIED): X carriage 1.53–1.76 kg, **Y carriage 2.20–2.62 kg**.
* **M1 build (MVP fine stage): met** — Y ≤ 2.41 kg even with the stage at its 0.50 kg high estimate.
* **v1.0 (metal fine stage, 1.433 kg): not guaranteed** — met only if the PBC stage weighs ≤ 0.335 kg; otherwise
  165 g over. Options, decided at v1.0 with the weighed stage: the MGN add-on (rule met on the rail rating, BU §1.2)
  or 165 g off the v1.0 FST-BAS. Not waived; no ADR now.
* The top plate is not the driver: 144 g against 138 g for the PR #8 plate.
**Met for M1 by analysis; verify A with the weighed parts.**

### PRS-CXY-R04 · Bidirectional repeatability ≤ 5 µm (3σ)
Closed loop on the linear encoder (backlash excluded). Budget BU §3.1: RSS **1.36 µm** (dominant: non-repeatable
Abbe 1.09 µm at a 218 mm offset from the Y strip to H_w = 240 mm, servo window 0.5 µm, thermal 0.5 µm). Margin ×3.7.
**Met by analysis, verify T.**

### PRS-CXY-R05 · Accuracy after calibration ≤ ±3 µm over 50 mm
Glass-scale LUT at the wafer plane, 0.1 mm step (calibration-procedure.md; 50 mm micrometer with 0.1 mm divisions and
a ≤ ±1 µm certificate, owner decision 20). Budget BU §3.2: **±2.05 µm** (dominant: glass scale ±1.0, cross-axis
coupling ±1.0 UNVERIFIED, repeatability 1.36). Margin 0.95 µm; a 2D check is part of the procedure.
**Met by analysis, verify T.**

### PRS-CXY-R06 · 10 mm/s; settle to ±2 µm in ≤ 300 ms
BU §2: 600 rpm; thrust margin ×19 with the PBC motor (rated 1.00 A) driven at ≤ 0.6 A by ELC-MCB board B;
first axial mode ≈ 191–311 Hz with 2.62 kg, loop bandwidth 38 Hz → settle ≈ **42 ms**. **Met by analysis, verify T.**

### PRS-CXY-R07 · Encoder strip: milled 6061 holder, polarity jig, shim gap 1.0 ± 0.1 mm
CXY-M04 (milled 6061), CXY-P01 jig and bonding steps (4.3), shim pack + feeler check (4.4). Gap set to the tuned
nominal **0.95 ± 0.1 mm** (owner decision); that band keeps |B| at 37–46 mT (EF §2), inside R11. **Met by design, verify I.**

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
EF §1–2: 41–42 mT at the 0.95 mm nominal, **37–46 mT over the 0.85–1.05 mm set band** — every corner is above
36 mT (the 1.1 mm corner of the old 1.0 ± 0.1 band, 35 mT, is no longer used). Status-bit check in the calibration
procedure step 0. **Met by analysis over the band; verify T.**

### PRS-CXY-R12 · Granite interface: 2 dowels + ≤ 4 × M6, re-mount ≤ 10 µm
Base plate per **ICD-08 8.3**: Ø6 H7 hole for the round dowel at (0, 0) on the optical axis (thermal fixed point),
Ø6 H7 hole for the diamond pin at (0, +100) (floats in Y), 4 × M6 c'bore at (±45, −105) and (±45, +95) into the
PRS-MFR inserts. **Met by design, verify I/T.**

### PRS-CXY-R13 · Fine-stage interface: 2 dowels + screws; face flat ≤ 20 µm
Top plate per **ICD-08 8.4**: 3 × M4 tapped on R 60 at 0/120/240°, 2 × Ø4 H7 dowel holes on R 60 at 60/300° (one
round, one diamond in FST-BAS), on 5 riser pads face-milled in one setup (Carvera runout < 0.01 mm, plan.md 5.1 →
pad coplanarity well inside 20 µm, verify on a surface plate); seat plane z = 70.0 (placeholder until the PBC stage
is measured). Ø16 cable recess + channel instead of a through hole (C4). **Met by design, verify I.**

## 6. Interfaces (ICD references)
| Interface | Definition here | ICD |
|---|---|---|
| Base plate ↔ granite | 4 × M6 at (±45, −105/+95), Ø6 round dowel (0, 0), diamond (0, +100) | ICD-08 8.3 |
| Top plate ↔ fine stage | seat at z = 70.0 (placeholder until the stage is measured), 3 × M4 + 2 × Ø4 on R 60, Ø16 cable recess + channel | ICD-08 8.4 (channel: change request to PGM-REQ) |
| Encoders ↔ board B | 2 × MT6835 modules (ORD-008) on the board-B SPI (shared bus, one CS each), 3.3 V | ICD-06 / ELC-MCB-R03 |
| Motors ↔ board B | 2 × NEMA 11 (PBC, rated 1.00 A) driven at ≤ 0.6 A, 4 wires each | ELC-MCB-R03 |
| Firmware | cartesian X/Y in mm, homing to stop, LUT load/store M-code, soft limits ±25.5 mm | ICD-06 / FW-MOT-R02, R03, R12 |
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
* Estimated material/COTS cost of the unit ≈ $1 029 (bom.csv; 2 PBC stages at the $350.41 listing price, the rest UNVERIFIED estimates for PGM-BOM); the MGN add-on option adds ≈ $134 if chosen.

## 8. Risks and open questions
| # | Item | Impact | Action |
|---|---|---|---|
| Q1 | over-travel reading | R01 | **closed**: 3 mm total, 53 mm between stops (owner) |
| Q2 | stage rating vs 50 % rule | R03 | **closed**: PBC BE111S rated ≥ 4.9 kg (decision 21); R03 met for M1, v1.0 depends on the weighed stage |
| Q3 | ballscrew vs T6 | R06 | **closed**: ballscrew 0601 (decision 21) |
| Q4 | MT6835 module vs ELC-MCB board | R07/R11 | **closed**: ORD-008 modules for M1, sensing centre measured on receipt; ELC-MCB board at v1.0 |
| Q5 | glass micrometer | R05 | **closed**: 50 mm, 0.1 mm divisions, ≤ ±1 µm certificate (decision 20) |
| R-0 | BE111S guide/carriage, rating, stroke, moment rating unconfirmed | R01, R03 | owner PBC call ([MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)); MGN add-on ready (3.1) |
| R-a | stage dimensions UNVERIFIED | adapter plates | receipt inspection + regenerate CAD before milling (04-build rule) |
| R-b | gap sensitivity 0.29 µm/µm | R04/R05 | rigid bracket, locked after calibration, re-cal triggers |
| R-c | fine-stage mass and height | R03, Abbe term in R04 | **closed**: PRS-FST 1.433 kg v1.0 / 1.23 kg MVP, H_w = 240 (ICD-08 8.2) |
| R-e | MGN option raises the seat plane to z 86 | ICD-08 8.2/8.4 | only if chosen; PGM-REQ updates ICD-08 |
| R-d | 100 mm stage section assumed same as 50 mm | R10 | check the 100 mm listing before v1.1 |
