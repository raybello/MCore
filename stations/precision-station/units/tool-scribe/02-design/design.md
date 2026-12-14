# PRS-T1S · Scribe tool — Design

Unit PRS-T1S, Plane MCORE-28, gate M2. Author agent:claude-prs-t1s, 2026-12-13.
Requirements: `../01-requirements/requirements.md` (R01–R15).
Every number below comes from `calcs/t1s_calcs.py` → `calcs/t1s_calcs_output.txt` (section letters in
brackets, e.g. [E]) or from `cad/t1s_cad.py` → `cad/t1s_cad_output.txt` [CAD]. Shared parameters live in
`calcs/t1s_params.py`. The bare-Si trial plan is `scribe-trials.md`; the stylus specification and RFQ text are
in `stylus-spec.md`.

## 1. Concept and layout

```
 Side view (YZ), tool frame Tt: origin = stylus tip on the focal plane, +Y toward the optical axis
                                                             objective Ø34, front at z = 34 (WD 34.0)
  z=49.5 ┌──────── ICD-04 tool plate Ø60 (ARM-ATC) ───────┐        ┌─────┐
  z=45.5 ├──────── T1S-BPL ball plate 56×56×6 ──────────┤        │     │
  z=39.5 └─●───────────[pad PCB]──────[■ column]────●───┘        └──┬──┘ z=34
           ball (z=40, on dock vees)   │ T1S-FRM               │  2 mm keep-out to z=32
                                       │ upper stop arm ══════╗│
  z=21  blade ═════════════════════════╪═════════════╗ T1S-MOV ║│ (moving block, L-shape)
  z=9   blade ═════════════════════════╪═════════════╣ magnet ◘║│ ← TMAG5273 beside it (+X), 3.0 mm
                                       │             ╚═══╦═══════════╗ cartridge arm (z 7–9)
         lower stop arm ═══════════════╧══════            ledge ▲     ║ stylus Ø1, 7 mm vertical
  z=0 ─────────────────────────────────────────────────────── wafer ──▼── tip on the optical axis
         y = −80 … −40 (dock)        y = −53…−43       y=−15…−6         y = 0
```

* **Fixed side (T1S-FRM, milled 6061):** a C-profile in the YZ plane, 14 mm thick (X), cut in one setup:
  a column (y −53…−43, z 2…39.5) bolted under the ball plate, an upper arm over the moving block (hard stop and
  stop screw), and a lower arm under it (down stop). The column's front face at y = −43 is the fixed clamp edge
  of both blades.
* **Flexure:** two 301 SS full-hard shim blades, 0.10 × 6 mm, free length 28 mm, at z = 9 and 21 mm (s = 12 mm),
  clamped by 1.5 mm bars and M2 screws (T1S-CLP) in seats milled in T1S-FRM and T1S-MOV.
* **Moving block (T1S-MOV, milled 6061):** an L: the upright (y −15…−11) holds the blade ends; the ledge
  (y −15…−6, top at z = 7) carries the stylus cartridge on 3 vees and a Ø3 × 2 mm preload magnet. A Ø2 × 2 mm
  N52 sensing magnet sits flush in the +X face at (3.0, −11.5, 15.0), magnetised along +X.
* **Cartridge (T1S-CRT, the swap unit):** 6061 seat plate on 3 × Ø2 mm balls, a 1.6 × 2.0 mm arm reaching to the
  axis, and a Ø2.4 mm boss holding the stylus (bonded at assembly; the cartridge and stylus are replaced together).
  A Ø3 × 1 mm steel target in the seat plate is pulled down by the ledge magnet.
* **Sensor (T1S-SNS PCB on T1S-SBK bracket):** TMAG5273A1 on an 8 × 8 mm PCB, horizontal, its Hall element
  3.0 mm from the magnet centre along +X at magnet height. Sensor Z axis (vertical) reads the deflection; sensor
  X axis reads the large axial field used as a reference.
* **Ball plate (T1S-BPL, milled 6061):** 3 × Ø6 mm 52100 balls pressed in on the ICD-02 Ø40 mm circle,
  Ø12 × 2 mm steel preload target at the centre, a pocket for the 12-pad contact PCB (T1S-PAD), 4 × M3 for the
  ICD-04 tool plate on top, lightening pocket.
* **Tip guard (T1S-CAP, printed PETG):** slides over the lower stop arm and covers the stylus whenever the tool
  is in the rack or in the hand (R15).

Proposed dock geometry (to PRS-DCK, `TBD-PRS-DCK` in ICD-02/ICD-08): ball-centre plane at **H_w + 40 mm**
(6 mm above the objective front, so the ball plate never needs to be under the barrel), ball-circle centre
**60 mm from the axis on −Y**, dock frame rotated 180° from the ICD-02 sketch so the tool arm points at the axis
(balls at 270°, 30°, 150° in Tt). The dock needs a ≥ 16 mm wide opening between balls 2 and 3 for the column
(x ±7 mm at y −53…−43). Ball positions are listed in [CAD].

## 2. Requirement by requirement

### PRS-T1S-R01 Force range / resolution — meets by analysis (T in 05)
* **Range.** Flexure k_v = 105.5 N/m [B]; 1 mN = 9.5 µm and 100 mN = 0.95 mm deflection. The upper hard stop is
  at 1.5 mm (158 mN) [B], so the full 1–100 mN range is inside the free travel. The sensor stays in range over
  the whole stop-to-stop travel (−0.5…+1.5 mm): |Bz| ≤ 23.5 mT on the ±40 mT Z range, Bx = 54.1 mT on the
  ±80 mT X range, and still 68.8 mT < 80 mT at the upper Br bound (1.48 T) with the gap 0.2 mm short [D].
* **Read-out.** Signal is Bz at the sensor, which goes through zero when magnet and Hall element are level and has
  a gradient of 26.9 µT/µm (255 µT/mN) [D]. The force is computed from the ratio Bz/Bx, which cancels the magnet's
  Br temperature coefficient (−0.12 %/°C) and the common part of the sensor gain drift; the ratio is
  non-linear by 1.8 % FS over 0…1 mm and is calibrated with a 3rd-order fit [D, F].
* **Magnet choice.** For a given Bx limit, the gradient is ≈ 1.5·Bx/d, so a small magnet close to the sensor gives
  the most signal: Ø2 × 2 mm at d = 3.0 mm gives 26.9 mT/mm against 19.7 mT/mm for Ø3 × 2 mm at the same Bx [D].
* **Resolution.** TMAG5273A1 at CONV_AVG = 4×, Z+X channels, continuous mode: 225 µs conversion, read in 208 µs
  over I²C at 400 kHz → 4.44 kHz [E]. 1σ force noise: 0.13 mN per sample, **0.028 mN at 200 Hz** (0.1 mN = 3.5σ),
  0.011 mN in the 16 Hz closed-loop noise band [E]. Quantisation 0.005 mN/LSB [D]. **R01 met.**
* **Calibration (absolute).** k_v varies 77–140 N/m for a ±0.01 mm shim tolerance [B], so every tool is
  calibrated: tip pressed on a 1 mg-resolution balance (0.0098 mN) at 5 forces from 1 to 20 mN plus 50 and 100 mN,
  3rd-order fit of the ratio against force; ±2 % assumed for the fit → ±0.035 mN at 1.7 mN [F].

### PRS-T1S-R02 Force regulation at 0.5–5 mm/s — meets by analysis (T in 05)
Budget at the hardest set-point, 1.7 mN (±10 % = ±0.17 mN) [F]: sensor noise 3σ in the loop band 0.034,
Z step 50 nm × k 0.005, residual non-linearity 0.050, zero drift over 10 min at 0.5 °C 0.020, tilt tracking
(1 mrad wafer slope, 5 mm/s, 10 Hz loop) 0.008, tip-to-wafer vibration 0.1 µm RMS (SYS-014) 0.032 mN.
**RSS 0.072 mN = 4.2 % of set-point.** Loop structure (to FW-MOT, ICD-06 `M100 S L K`): sample at 4.44 kHz,
control at 2 kHz, bandwidth ≤ f_n/3 = 10 Hz because the moving mass (2.6 g CAD, 2.8 g calc) on 105 N/m has its
first mode at 31 Hz [C]. Zero is tared off the wafer before every touchdown (gravity sag 261 µm [C] and offset
drift 0.012–0.039 mN/°C [E] are removed there). The loop gain is set from k so the FW does not depend on the
sensor scale. The mode's Q is unknown: it is measured by ring-down in the bring-up; if Q > 10 a Cu eddy-current
plate is added on the sensor bracket 1 mm below the magnet (space is reserved, no part drawn).

### PRS-T1S-R03 Flexure — meets
k_v 105.5 N/m (50–200) ✓; lateral k_x 379 810 N/m = **3600 × k_v**, axial k_y 8.3 × 10⁶ N/m = 78 400 × [B] ✓
(≥ 50 ×). Blades are COTS 0.10 mm 301 SS full-hard shim cut to 6 × 34 mm (28 free + 3 + 3 clamped), in
milled 6061 clamp seats with clamp bars ✓. Blade stress at the stops: 111 MPa at +1.5 mm and 37 MPa at −0.5 mm,
SF 8.7 against the 965 MPa minimum yield of full-hard 301 (ASTM A666) [B], so stop hits do not yield the blades.
Parasitic Y motion of the parallel guide is 0.05 µm at the 50 µm deflection of a 5 mN scribe and 21 µm at
full scale [B]; it is a fixed function of force and is part of the R14 calibration at the nominal force.
Verification: A (calcs), T (balance stiffness measurement, lateral push with the camera).

### PRS-T1S-R04 Geometry — meets (I)
Stylus free length below the cartridge 7.0 mm, vertical (≥ 5 mm) [CAD]. Tip on the optical axis by design; the
0.3 mm is set at docking by PRS-DCK shims and measured by R14. Envelope [CAD]: lowest fixed part z = 2.0 mm
(≥ 1.0), lowest moving part z = 4.0, highest part under the objective z = 23.0 (≤ 32.0), zero volume inside the
objective keep-out (Ø36 barrel above z = 32) for every part, and no interference between moving and fixed
parts at −0.49, 0 and +1.49 mm deflection while both stops engage just past their gaps.
**View of the tip [I].** A vertical stylus on the optical axis hides its own contact point: the shank is directly
above it, so 100 % of the NA 0.28 cone is blocked at the tip for any shank. The scribed line becomes visible
(< 50 % of the cone blocked) at 0.6–0.8 mm from the tip with a Ø1.0 mm shank, 0.4–0.6 mm with Ø0.5 mm and
0.3–0.5 mm with Ø0.3 mm. Further out, the cartridge arm still blocks 34–59 % of the cone, so the image is
about 20–45 % as bright (double pass) and needs a longer exposure or more LED current while the tool is docked.
Hence the Ø0.5 mm shank preference in `stylus-spec.md` and the touch-mark calibration (R14). Accepted by the owner at
the design review on 2026-12-14 (requirements Q4).

### PRS-T1S-R05 Line quality — design inputs, verified by test
Clearing the resist needs 1.4–2.9 mN with R = 2 µm and 3.6–7.1 mN with R = 5 µm (resist hardness 0.2–0.4 GPa,
assumption) [A]. On Cr/Au, ploughing into the Au starts roughly 6 mN (R = 2 µm) or 39 mN (R = 5 µm) above
the clearing force [A], so the window is wide in force and the ±4.2 % regulation [F] is not the limit; the limit
is tip radius and resist hardness, which the trials measure. Edge roughness depends on tip quality and stage
smoothness; the trial T3 measures it on bare Si. Verification: T on the 1 m path in 05 (coated wafer) after the
PRC-RCP DOE.

### PRS-T1S-R06 Line width 3–8 µm — design inputs
Model widths at the resist top [A]: R = 2 µm gives 2.9 µm at 1 mN, 4.1 µm at 2 mN and clears at about 2.1 mN (4.3 µm);
R = 5 µm gives 5.0 µm at 3 mN and clears at about 5.3 mN (6.7 µm). Both tips land in 3–8 µm at their clearing force.
Passes per 20 µm gap at 30 % overlap: 10 passes (3 µm line) to 4 passes (8 µm line) [J]. The trials T2/T3
(`scribe-trials.md`) measure the real curves on bare Si.

### PRS-T1S-R07 Tip life ≥ 50 m; swap ≤ 5 min — met by design (T in trials and 05)
Swap: lift the cartridge off its magnet seat (no tools), drop in a new cartridge (3 balls in 3 vees), run the R14
touch-mark calibration (≈ 2 min of stage moves) and the zero/gain check on the balance only if the stylus model
changed. The cartridge seat repeats well within the 0.3 mm R04 capture, so no adjustment is needed. Life: T5
in `scribe-trials.md` scribes 50 m on resist over bare Si with width witnesses every 5 m. 50 m covers 8–21 TV-1
wafers depending on passes [J], so 3 styli in ORD-010 last about 24–63 wafers.

### PRS-T1S-R08 Overload: tip protected at 300 mN — meets by design (T in 05)
The cartridge is a force limiter: it rests on 3 balls and a magnet holds it down. An upward tip force tips it
about the rear ball line when F_tip × 13 mm > F_mag × 4 mm [H]. With the magnet pull set to 0.81 N by a gap shim,
the cartridge lets go at 250 mN (212–288 mN with ±15 % tolerance), always below 300 mN and more than twice the
100 mN maximum set-point; at 100 mN normal plus 50 mN drag it stays seated with margin 1.97 [H]. The flexure's
upper hard stop engages first, at 158 mN, so the blades are never loaded beyond 111 MPa [B]. After a breakaway
the cartridge rests on the moving block and is reseated by hand; the dock Hall/seat check is not affected.
Collision with the fixed parts needs a further +2 mm of stage travel (lowest fixed part z = 2.0); FW-MOT must
limit Z travel after contact to ≤ 1.2 mm and trip on force > L (`M100 L`), which is an interface requirement on
FW-MOT (section 4).

### PRS-T1S-R09 Mass ≤ 120 g — meets (I)
CAD mass 100.1 g including a 30.5 g estimate for the ICD-04 tool plate, 3.8 g of balls and 4 g of screws and wiring
[CAD]. 19.9 g margin. The tip guard (2.8 g) comes off before docking.

### PRS-T1S-R10 Dock and arm interface — meets (I)
Balls 3 × Ø6.000 mm 52100 G10, pressed in reamed Ø5.98 holes, on Ø40 mm at 270°/30°/150° in Tt, centres at
z = 40.0; plate underside 1.0 mm above the dock pin tops (ICD-02 2.1: ball centre 3.54 mm above pin centres) [CAD].
Preload target: Ø12 × 2 mm low-carbon steel disc at the ball-circle centre, facing down to the dock magnets
(ICD-02 2.2). Tool weight 0.99 N; 3 × (weight + 0.1 N) = 3.27 N, far below the 20 ± 2 N dock preload [L].
Contact pads: T1S-PAD, 20 × 9 × 1.6 mm FR4, 12 ENIG pads facing down, position `TBD-PRS-DCK` (drawn at
y = cy − 20). ID: 1 kΩ 1 % to GND on pad 5 (code 1, V_ID 0.300 V). ICD-04 tool plate: 4 × M3 on a 30 mm square on top.

### PRS-T1S-R11 Electrical — meets (T in 05)
Pin use of the 12-pin connector (ICD-02 2.4 proposed assignment): 3 +5 V, 2 and 4 GND, 5 ID, 6 SIG1 = SDA,
7 SIG2 = SCL, 8 SIG3 = INT (TMAG5273 data-ready, open drain). Pins 1 (+24 V) and 9–12 (motor) are left unconnected
on the tool. Tool PCB content: TMAG5273A1 (A1 = ±40/±80 mT), 3.3 V LDO with 100 nF/1 µF, 1 kΩ ID resistor, no I²C
pull-ups on the tool (MCB-A has 2.2 kΩ, ELC-MCB `calcs/i2c_hall_timing.md`). The sensor PCB and the pad PCB are
joined by a 5-wire 0.1 mm² cable (3V3, GND, SDA, SCL, INT) clipped along the column. Power 12 mW [L] (≤ 50 mW).
The I²C address of the TMAG5273A1 default variant is from the datasheet ordering table (UNVERIFIED until the part
is chosen in 04-build).

### PRS-T1S-R12 Force sample rate — meets (T)
4.44 kHz sensor rate (≥ 2 kHz) with 4× averaging on Z and X [E]. The 200 Hz telemetry is a decimated stream of the
same samples (FW-MOT-R06). At 1 MHz I²C (Fast-mode Plus) the read drops to 83 µs (ELC-MCB calc); it is not needed.

### PRS-T1S-R13 Lateral tip stiffness — meets (A, T)
With drag = 0.5 × normal force (assumption), tip deflection is 0.03/0.01 µm (X/Y) at 1.7 mN, 0.09/0.03 µm at 5.3 mN
and **0.34/0.13 µm at 20 mN** (≤ 0.5 µm) [G]. The X value is dominated by roll of the blade pair about Y, which is
why the blades are 6 mm wide and 12 mm apart. At 100 mN it is 1.7 µm: forces above 20 mN are for overload and Si
damage tests only.

### PRS-T1S-R14 Working-point calibration — design
After docking or a cartridge swap: (1) tare off the wafer; (2) move to a free patch in the chuck-rim calibration
area or the wafer edge zone; (3) touch at 2 mN and scribe a 50 µm cross (two orthogonal strokes); (4) retract,
move the stage by the nominal tip offset, image the cross and fit its centre with SW-VIS (sub-pixel, PRS-OPT-R07
≤ 20 nm noise); (5) the tip position = cross centre corrected by the known stage move. Expected uncertainty: stage
encoder repeat and the R13 drag offset of the strokes (≤ 0.1 µm at 2 mN), well under 1 µm. Verified by T: 10
repeat marks, spread ≤ 1 µm.

### PRS-T1S-R15 Handling safety — meets (I)
T1S-CAP (PETG, 16 × 21 × 15 mm, 2.8 g) slides over the lower stop arm and covers stylus and cartridge. SOP: fit
the cap whenever the tool leaves the dock by hand; the arm uses the rack, whose cradle (ARM-RCK) must leave room
for the capped tool (interface note to ARM-RCK).

## 3. Materials, fabrication routes and design rules
* DR-01: everything in the force/metrology path (ball plate, frame, moving block, cartridge, clamp bars, sensor
  bracket) is milled 6061 on the Carvera; blades and balls are COTS metal. Only the tip guard is printed, and it is
  removed before docking.
* DR-02: tool ↔ dock is the ICD-02 3-vee; cartridge ↔ block is a 3-ball/3-vee with magnetic preload; blade clamps are
  not repeated interfaces.
* DR-07/DR-08: T1S-FRM is a 2D profile cut through 14 mm (1/8 in tool, internal radii 1.6 mm); T1S-MOV and T1S-CRT
  are small parts with two setups and dowel-free re-registration on the vice jaws (tolerances on the vees are not
  critical because the tip position is calibrated). The ball plate needs two setups (pockets top, ball holes
  bottom) with 2 × Ø3 alignment holes.
* DR-09: M2 and M3 A2 screws only; the stylus bond in the cartridge is not a serviceable joint (the cartridge is the
  spare).
* DR-10: only +5 V/3.3 V on the tool.
* DR-11: the tool emits no light.

## 4. Interfaces and requests to other units
| To | Item | Status |
|---|---|---|
| PRS-DCK (MCORE-27) | dock seat plane at H_w + 40, ball-circle centre 60 mm on −Y, dock rotated 180° (arm toward +Y), ≥ 16 mm column opening between balls 2 and 3, pad PCB location, shims for the 0.3 mm tip position | accepted by the owner 2026-12-14 (review Q4) as the PRS-DCK starting point; input to PRS-DCK (Plane Intake MCORE-104) |
| FW-MOT (MCORE-52) / ICD-06 | `M100 S L K` loop at 2 kHz on samples at 4.44 kHz; tare before touchdown; ratio Bz/Bx with a 3rd-order calibration table; loop bandwidth ≤ 10 Hz; Z travel after first contact ≤ 1.2 mm and force trip at L | request via PGM-REQ / FW-MOT (Plane Intake) |
| ELC-MCB (MCORE-49) | 2.2 kΩ pull-ups, 400 kHz, INT line on SIG3 to a GPIO | consistent with the ELC-MCB design |
| ARM-RCK (MCORE-35) | cradle clearance for the T1S-CAP | note |
| PGM-BOM (MCORE-62) | ORD-010 LL-11 (Gesswein CP2) cancelled; styli per `stylus-spec.md` by RFQ | done in this PR on the owner's decision 2026-12-14 (review Q1); master BOM, ORD-010 and cost roll-up updated |

## 5. Bill of materials
`bom.csv`: 7 milled parts, 1 printed part, 2 JLCPCB PCBs (sensor, pads), COTS blades, balls, magnets, steel targets,
screws, sensor, LDO, styli (RFQ), and a 1 mg balance for calibration. Sizes are the CAD bounding boxes [CAD].

## 6. Verification approach (for 05-verification, not written yet)
R01/R02/R12 T on the built tool with the balance and the fine stage; R03 A + T; R04, R09, R10, R15 I; R05–R07 T on
coated wafers after the PRC-RCP DOE (bare-Si trials first, `scribe-trials.md`); R08 T (balance push until breakaway,
10 repeats); R11 T (current, ID voltage, I²C scan through the dock); R13 A + T (camera, lateral push); R14 T (10 marks).

## 7. Risks found in design
* Pupil obscuration under the objective (R04 view; accepted 2026-12-14, requirements Q4).
* The specified stylus is not a catalogue part (Q1); lead time for a custom diamond may exceed the M2 date
  (2027-02-21). Fallback: a profilometer roughness stylus (Zeiss 90°/5 µm, ORD-010 alternative) on an adapter
  cartridge; its geometry must be checked against R04 before buying.
* Q of the flexure mode (damper option reserved).
* Resist hardness and drag ratio are assumptions; the trials measure both.
