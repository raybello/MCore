# PRS-FST · Fine stage (Open Micro-Manipulator v4, upgraded) — Design

Status: design complete for agent gate 02 (2026-12-13, agent:claude-prs-fst); revised in the design review
2026-12-14 (section "Changes since the 02-design gate").
All numbers below are reproduced by `calcs/fst_calcs.py` (output `calcs/fst_calcs_output.txt`) and
`cad/fst_cad.py` (output `cad/fst_cad_output.txt`). Section letters (§A … §K) refer to the calc output.
**UNVERIFIED** marks an input that a datasheet of the bought part or a measurement must confirm; the
verification that closes it is named.

## Changes since the 02-design gate (review pass, 2026-12-14)

Plane: [MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/) (PRS-FST). The 02-design gate (PR #10) stays
passed. The geometry of the MCore parts does not change, so the CAD and its STEP files are not regenerated.

| # | Change | Where |
|---|---|---|
| F1 | **Seat preload 4 → 8 N** (owner decision 32, ICD-08 8.5). New §K: the Ø10 × 3 N52 magnet pulls 24.1 N at 0.1 mm on an ideal steel plate; with a 0.5 knock-down for the finite Ø12 × 2 disc it still gives **12.1 N at 0.1 mm** and reaches **8 N at a 0.45 mm gap** (ideal 1.27 mm). The disc does not saturate (30 µWb into the face vs 94 µWb it can carry). **The Ø10 × 3 magnet is kept**; Ø12 × 3 (15.2 N at 0.1 mm with the knock-down) is the larger-magnet fallback | R10, §K |
| F2 | Seat re-run at 9.08 N (8 N + 1.08 N chuck weight): contact pressure 1009 → **1225 MPa** (hardened steel, allow ~2500), slip force 3.75 → **6.71 N** (margin 19× → **34×** on the 200 mN tool load), approach 0.48 µm | R10, §J |
| F3 | Z sag and R04 moving mass re-run: the preload is internal to the seat and the magnet is unchanged, so the moving mass stays **273 g** and the payload sag **5.99 µm** | R04, §D, §E, §J |
| F4 | Bottom interface per **ICD-08 8.4** at z = 70.0 (placeholder until the PBC stage is measured): seat plane z **227.37** (ICD 227.4), wafer surface **H_w 239.97** (ICD 240.0). §G now uses the CAD values (base 6 mm, motor corner −108.83), so the calc and the CAD agree at 157.37 mm | R10, R12, §G |
| F5 | R02 test: the 50 nm step must be resolved against **20 nm RMS on means of ≤ 25 frames** (SW-VIS-R02, PRS-OPT-R07, plan.md v1.2 change 30) | R02 |
| F6 | **Motor fixed now**: NEMA 17, body ≤ 34 mm, 17HS3401 class (R11 mass); a **printed collar clamp** around the motor body on the same pedestal is the fallback if the rear-cap through-bolts do not fit FST-BAS | R11, Q2, bom.csv C-MOT |
| F7 | **R05 MVP lateral 0.224 vs 0.2 µm accepted as a risk for M1** (owner decision): tested at build; an ADR only if the test fails | R05 |
| F8 | SYS-013 / G-09 (no thermal partition between the PRS zone and the hotplates) flagged to PGM-REQ as intake [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/); R06 still assumes "enclosure stable" | R06 |

## Concept and alternatives considered

**Base design: upstream Open Micro-Manipulator v4** (github.com/0x23/MicroManipulatorStepper, commit `552f773`,
MIT; local clone `/Users/raybello/Github/MicroManipulatorStepper`). It is a 3-DOF translational parallel
mechanism: three NEMA 17 steppers with 30 mm-radius magnet-arc rotors ("horns"), each driving a parallelogram of
two Ø2 mm brass rods (ball-centre length 72.5 mm, spacing 17 mm) with Ø1 mm steel-ball joints held by PU bands,
to a 29 mm cube end effector (EE). Each rotor angle is read through 70 Ø3 × 5 mm N52 magnets at 3 mm pitch by
an MT6835 (magnetic gearing ×31.4). Controller: RP2350 + 3 × TB6612, 30 kHz closed loop, G-code over USB.

Upstream facts extracted for MCore (paths are upstream-relative):

| Item | Value | Source |
|---|---|---|
| Kinematic constants | arm 72.5 mm, rotor radius 15 mm, base offset (−47.5)³, EE attach points, actuator poses | `firmware/.../kinematic_models/kinematic_model_delta3d.cpp` |
| Homing / calibration | hard-stop pin at 0°, calibration over 83°, neutral at 42° | `hw_config.h` (`CALIBRATION_RANGE`), `kinematic_model_delta3d.cpp` |
| Encoder gearing | magnet pitch 3 mm at R 30 mm → 0.2 rad rotor per encoder period | `hw_config.h` |
| Motors | 1.8° (50 pole pairs), body ≤ 38 mm, 5–6 V supply, current factor 0.6 | `hw_config.h`, `README.md`, `documentation/bom/bom.md` |
| Part placements | actuator, motor, mount, horn, EE poses | `construction/micro_manipulator/Assembly_MicroManipulator.FCStd` (Document.xml) |
| Printed parts and sizes | BaseBlock 34.5³, EndEffector 29³, MotorHorn 48.5 × 44.8 × 20, MotorMount 61.5 × 75.5 × 7 (bbox), RubberBandCollet | `construction/v4_3dprinting_stl/machine/*.stl` |
| BOM | see `bom.csv` rows `UP-*`, `PCB-*`, `C-*` | `documentation/bom/bom.md` |

**What MCore changes** (the "upgrade"):

1. **Orientation and use.** The stage stands with its body diagonal vertical (the upstream demo frame, a pure
   rotation of the firmware frame) and carries the chuck on top of the EE; the wafer moves under the fixed objective.
   In this pose the three arm pairs are each 54.74° from vertical and mutually orthogonal (§A), so stiffness,
   resolution and gravity load are **isotropic and equal on all three motors** (§C, §D, §E).
2. **Base frame FST-BAS (new).** Extracting the assembly showed that the three motors sit flush against the three
   back faces of the base block and hang 27 mm below it; the free space under the block corner is < 5 mm in
   radius down to 18 mm below it (§G). There is no free face to bolt the stage down. FST-BAS is a bottom plate with
   three hollow pedestals that clamp the **motor rear caps** with the motors' own (lengthened) through-bolts. The
   motor housing is already in the loop (it holds the rotor bearings), the frame is symmetric about Z, and it heat-sinks
   the motors into the coarse stage. Alternatives rejected: a socket under the base block (no room, §G); a crown
   ring on the motor-mount plates' Ø2.5 holes (the holes sit inside the horn sweep and their purpose upstream is
   undocumented); a cube-axis-vertical mount (loses the symmetry, unequal motor loads and asymmetric thermal drift).
3. **Chuck interface FST-EEA + FST-TOP (new).** A corner socket sits on the EE apex, located by the three upper EE
   faces and fixed with 6 × M3 through the EE's existing Ø3.0 holes; a milled 6061 top plate carries the chuck seat:
   3 hardened Ø6 mm balls (the "3 pins") on a Ø40 mm pitch circle and a central N52 preload magnet.
4. **Vacuum spiral (new).** 4/2.5 mm PU tube, from a fixed anchor post (FST-SPA) to the chuck fitting, coiled in the free
   annulus under the chuck rim.
5. **Builds.** MVP (M1): upstream parts printed in PETG + new parts (FST-TOP milled, the rest printed). v1.0 (M5):
   BaseBlock, EE, horns, mounts, FST-BAS and FST-EEA milled in 6061; hybrid Si₃N₄ motor bearings.
6. **Firmware / control (owned by FW-MOT, requested here).** Workspace transform to the MCore frame, soft joint
   limits 5°–78° (R13), current factor 0.4 instead of 0.6 (heat, §F), Z force loop input from PRS-T1S.

## Chosen design

Stage frame: origin = EE centre at the neutral pose, +Z vertical (away from the base), X = (1,−1,0)/√2 of the
upstream base frame. Heights at neutral (§G, `cad/fst_cad_output.txt`):

| Level | Z [mm] |
|---|---|
| Bottom interface plane (FST-BAS underside, bolts to the coarse-XY adapter) | −118.83 |
| Lowest motor corner | −108.83 |
| Base block corner / motor rear-cap centres | −82.27 / −84.58 |
| EE apex | +24.54 |
| Top of FST-EEA | +30.54 |
| **Chuck seat plane (FST-TOP top face)** | **+38.54** |
| Seat ball tops (chuck vee contact ≈ 1 mm lower) | +42.04 |

Interface-to-seat-plane height **157.4 mm** at neutral (+6 / −6 mm over the work zone). Footprint Ø 140 mm
(FST-BAS); the widest upstream part (motor mount) reaches R 83.1 mm, so the stage fits in Ø 170 mm (R12 ≤ 180).

Parts (all parametric in `cad/fst_cad.py`, STEP in `cad/`):

| Part | Function | MVP | v1.0 |
|---|---|---|---|
| FST-BAS | bottom plate Ø140 × 6 + 3 hollow pedestals under the motor rear caps; 3 × M4 + 2 × Ø4 dowels to the adapter; Ø16 central cable hole; horn-sweep keep-out cut | PETG print | 6061 milled |
| FST-EEA | corner socket on the EE apex, Ø40 × 19, 6 × M3 to the EE, 3 × M3 to FST-TOP | PETG print | 6061 milled |
| FST-TOP | Ø60 × 8 seat plate, 3 × Ø6 balls press-fit, Ø10 × 3 magnet pocket, 3 lightening pockets, tube clip notch | 6061 milled | same |
| FST-SPA | 10 × 10 anchor post at R 70 mm, az 180°, for the fixed end of the spiral | PETG print | same |

## Requirement compliance

### PRS-FST-R01 Workspace — meets
Inverse kinematics of the upstream model with joints limited to the R13 guarded range 5°–78°: a cylinder of radius
4.24 mm (the ±3 mm square) is reachable over **Z −9.90 … +8.60 mm = 18.5 mm** (§B); over the full calibrated range
0°–83° it is 21.8 mm. Target ≥ 6 mm → margin 3×. MCore work zone defined as r ≤ 4.25 mm, Z −6 … +6 mm (12 mm:
focus + touchdown + 3 mm retract each way with margin). At r = 5 mm the band is 16.4 mm, at r = 8 mm 8.4 mm.
Verification: commanded moves to the 8 corners of the work zone plus camera/indicator check (test).

### PRS-FST-R02 Resolution 50 nm — meets by analysis, test pending
|dp/dθ| = 15.0 mm/rad at neutral, isotropic; ≤ 15.94 mm/rad over the work zone (§C). A 50 nm step = 3.14 µrad
of rotor = 33 LSB of the 21-bit MT6835 after the ×31.4 magnetic gearing (1.5 nm per LSB). Upstream demonstrates
50 nm steps (README). Encoder noise in this geometry is **UNVERIFIED**. Test (R02): command 50 nm steps and track
the wafer fiducial with SW-VIS; each position is the mean of ≤ 25 frames, whose noise is ≤ 20 nm RMS (SW-VIS-R02,
PRS-OPT-R07, plan.md v1.2 change 30); the step passes when consecutive means differ by 50 nm ± the 3σ of that noise.

### PRS-FST-R03 Repeatability — design supports, test
Camera-closed: SW-VIS tracks wafer fiducials and corrects the fine stage; the loop error is the tracking noise (≤ 20 nm
RMS, PRS-OPT-R07) plus the 1.5 nm encoder LSB, so 0.5 µm (3σ) is a test target with ~8× margin on noise. Open
loop ≤ 2 µm relies on encoder repeatability and the hysteresis of the ball joints, which are always in compression
(§D: 0.77 N per rod from the moving mass alone, a 100 mN tool load changes it by ≤ 0.08 N), so joints never lift
off and the mechanism has no backlash reversal. Verification: bidirectional 30-sample test (R03 note).

### PRS-FST-R04 Payload — meets
Moving mass 273 g (EE 12.7 g + FST-EEA/TOP 110 g in 6061, worst case + 150 g payload). Arm pair compression 1.54 N,
motor torque 23.2 mN·m = 8.3 % of a 0.28 N·m holding torque (≈ 21 % at the 0.4 current factor; motor torque
**UNVERIFIED** until bought), rod buckling margin 191× (§D). Payload sag 6.0 µm vertical (MVP), constant and therefore calibrated out
(Z offset in the workspace transform, calibration done with the chuck on). By 3-fold symmetry a vertical load causes
no XY shift in the ideal geometry; swapping a wafer (10 g) moves Z by 0.21 µm and XY by 0 (§E). The 8 N seat
preload is internal to the seat (magnet in FST-TOP, disc in the chuck), so it changes none of these numbers (§J). Residual XY error from
build asymmetry is measured in the R04 test (target ≤ 0.2 µm).

### PRS-FST-R05 Stiffness under tool load — v1.0 meets, MVP marginal
Series chain per arm pair: 2 rods in parallel, each with 2 Hertz ball contacts (steel/FR4 1234 N/mm, steel/brass
3128 N/mm at 1.77 N per ball) and the rod (4333 N/mm), then the horn (short cantilever) and the motor shaft
(5454 N/mm). Servo holds the rotor at the encoder (integrator, infinite at DC). EE stiffness is isotropic (§E):

| Build | Pair k [N/mm] | Lateral / vertical [N/mm] | 100 mN lateral | 100 mN vertical |
|---|---|---|---|---|
| MVP (PETG horn, E 2 GPa) | 447 | 447 / 447 | **0.224 µm** (target 0.2) | 0.224 µm (target 0.5) |
| v1.0 (6061 horn) | 689 | 689 / 689 | **0.145 µm** | 0.145 µm |

MVP lateral is 12 % over the target by this estimate. Mitigations, in order: raise band preload (2 N/ball → 0.208 µm,
4 N → 0.192 µm, §E sensitivity; the preload is **UNVERIFIED**, measured in 04-build); in scribing the lateral load is
the drag (μ·F_N ≈ 0.1–0.3 × 100 mN) so the real lateral deflection is ≤ 0.07 µm; v1.0 meets with margin. Not
modelled (all in series, test decides): motor bearing play, FST-BAS, FST-EEA. If the MVP test fails, the result is
recorded and the waiver/ADR question goes to the owner; v1.0 is the fix. **Owner decision (design review
2026-12-14): the 0.224 vs 0.2 µm risk is accepted for M1, tested at build, ADR only if the test fails.**

### PRS-FST-R06 Thermal drift — design supports, test
Uniform +1 K moves the wafer **+4.88 µm in Z and 0 in XY** (symmetry; brass rods 2.39, PETG EE 1.67, motor body
0.55, top plate 0.28 µm/K, §F). Z is closed in process by autofocus (PRS-OPT-R05) and the scribe force loop, so the
1 µm / 10 min requirement is driven by XY: a side-to-side temperature difference change of 1 K on one arm pair gives
1.13 µm XY, i.e. ≤ 0.89 K per 10 min, which SYS-013 (±0.5 °C/h) bounds. If Z is used open-loop, |dT/dt| must stay
≤ 0.20 K / 10 min. Heat source is the motors: 3.2 W each at the upstream current factor 0.6, **1.4 W each at 0.4**
(§F, phase resistance 2.8 Ω **UNVERIFIED**). Design measures: current factor 0.4 (equal in all three motors →
symmetric heat → Z-only drift), motor rear caps clamped to FST-BAS which conducts into the coarse stage, 60 min
warm-up, enclosure (FRM-ENC). Risk R3 stays open until the 60 min drift log (M1 evidence). "Enclosure stable" relies
on SYS-013, whose allocation has gap G-09 (no thermal partition between the PRS zone and the CTS/CUR hotplates):
flagged to PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) as intake item [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/).

### PRS-FST-R07 MVP build — meets
Every upstream printed part in PETG (`bom.csv` rows `UP-*-P`, `UP-RBC`), upstream ball joints (Ø1 mm G10 balls,
ball-joint PCBs) and PU stretch-cord bands (`C-BALL1`, `C-PU`, `PCB-BJP`). New printed parts also PETG. Print
settings and the build sequence go in `04-build/build-plan.md`.

### PRS-FST-R08 v1.0 build — meets by design
BaseBlock, EndEffector, MotorHorn (rotor arms) and MotorMount milled 6061 (`UP-*-M`, all inside 300 × 200 × 130),
FST-BAS and FST-EEA milled 6061; hybrid Si₃N₄ bearings in the motors (`C-BRG`, size **UNVERIFIED** until the
motors arrive). Printed parts remaining in v1.0: band collets, spiral anchor and clip — none in the stiffness or
metrology path. Upstream states its parts are designed for 3-axis milling; STEP export from the upstream FCStd
(FreeCAD 1.2) is a 04-build task.

### PRS-FST-R09 Vacuum spiral ≤ 0.05 N/mm — meets
PU tube 4/2.5 mm, ≥ 3 turns, mean coil Ø ≥ 30 mm, as a helical spring with a hollow wire: axial 0.0035 N/mm,
lateral ≤ 0.0069 N/mm with E = 30 MPa; still ≤ 0.023 N/mm at a stiff-bound E = 100 MPa (§I). Force on the chuck at
6 mm stroke ≤ 42 mN, against a seat slip force of 3.75 N. The routed coil sits in the free annulus under the chuck rim
(R 24–45 mm, Z 0–28 mm, clear of the rods, which leave the EE below Z ≈ −2 mm), so the real coil is larger and softer
than the calc case. Tube vacuum rating and bend radius (10 mm < 15 mm coil radius) from the SMC TU0425 catalogue,
**UNVERIFIED** for the tube bought. Verification: force gauge on the chuck while stepping ±6 mm, under vacuum.

### PRS-FST-R10 Interface — meets
*Top:* FST-TOP seat plane at Z +38.54 mm. 3 × Ø6.000 mm 52100 G10 balls pressed into Ø5.98 reamed holes,
protruding 3.5 mm, on a Ø40 mm pitch circle at 90°/210°/330° (the "3 pins"). The chuck (PRS-CHK) carries three radial
vees, each two hardened Ø3 mm dowel pins (Maxwell, same standard as PRS-DCK-R01), and a steel disc over the Ø10 × 3
N52 magnet. Preload **8 N** (ICD-08 8.5, owner decision 32) from the magnet, set by shims under the chuck's disc,
+ 1.08 N chuck weight → contact pressure 1225 MPa, fine for hardened steel; a ball on a plain 6061 vee was rejected
(536 MPa > 276 MPa yield) (§J). Slip margin 34× against the 200 mN tool load. §K: the Ø10 × 3 magnet reaches 8 N at
a 0.45 mm gap with a 0.5 knock-down for the finite disc (1.27 mm on an ideal plate), so 8 N at a gap ≥ 0.1 mm holds
with ×1.5 margin at 0.1 mm; **UNVERIFIED** until the PRS-CHK shim-and-pull measurement (PRS-CHK design, 04-build
step 3). If that measurement needs a gap under 0.1 mm, FST-TOP takes a Ø12 × 3 magnet (pocket Ø12.1, same plate). Three-groove couplings repeat to sub-µm (Slocum 1992), PRS-CHK-R06 asks ≤ 5 µm.
*Bottom (ICD-08 8.4):* FST-BAS underside is the interface plane, at z = 70.0 above the granite (placeholder until the
PBC stage is measured): 3 × M4 counterbored on R 60 mm at 0°/120°/240°, 2 × Ø4 H7 dowel holes on R 60 mm at 60° and
300°, central Ø16 mm cable hole. The PRS-CXY top plate provides matching M4 tapped holes and Ø4 dowels; under the
axis it has a Ø16 recess and a radial channel instead of a through hole (its X carriage sits there), so the cables
leave FST-BAS sideways through a 7 mm passage under the plate (PRS-CXY design C4).

### PRS-FST-R11 Mass ≤ 1.5 kg — meets (v1.0 worst case)
§H with CAD volumes, v1.0 worst case (6061 FST-BAS 383 g, FST-EEA + FST-TOP 110 g): **1433 g** ≤ 1500 g; with the
150 g payload 1583 g of the 2.0 kg PRS-CXY-R03 limit. This requires motors with a ≤ 34 mm body (0.23 kg each,
17HS3401 class, **UNVERIFIED**); with 40 mm / 0.28 kg motors the total is 1583 g and R11 fails, so the motor choice
is part of this design (`C-MOT`). **The motor is fixed now: NEMA 17, body ≤ 34 mm, 17HS3401 class** (owner
decision, design review 2026-12-14). The MVP (PETG FST-BAS 180 g) is 1.23 kg.

### PRS-FST-R12 Envelope — stated; conflict raised
Interface-to-seat plane 157.4 mm, footprint Ø 170 mm, nothing above the seat plane (FST-TOP is the highest part;
the CAD collision check sweeps the EE, FST-EEA and FST-TOP over the work zone against all fixed upstream parts).
In the station frame (ICD-08 8.2, §G): interface z 70.0, seat plane z 227.37 (ICD 227.4), wafer surface
H_w 239.97 (ICD 240.0). The earlier bridge-height conflict (Q4) is closed: the bridge is raised to a 260–310 mm clear
height (owner decision 2026-12-13, ICD-08 8.2/8.8).

### PRS-FST-R13 Joint range guard — meets by analysis
The R01 work zone is reachable inside 5°–78° (§B); FW-MOT implements the soft limit (request in this design). Test:
command a target outside the range and check the rejection.

### PRS-FST-R14 Cable forces — meets
Motor and encoder cables run from the motors and the encoder board (fixed side) down through the Ø16 mm hole in
FST-BAS into the coarse-stage drag chain (PRS-CXY-R09). The only thing on the moving EE is the vacuum spiral (R09).

### PRS-FST-R15 Control interface — design delegated to FW-MOT / ELC-MCB
MCB-A = upstream control board v1.3 (ELC-MCB owns it). MCore frame = rotation of the firmware frame
(z ↦ (1,1,1)/√3, as in the upstream demo), set with the existing workspace-transform API
(`set_workspace_transform`), then a calibrated yaw so X/Y align with the coarse axes within ±0.5° (SW-VIS
measures the angle). G-code additions (soft limits, force loop, telemetry) go to ICD-06 via PGM-REQ.

## Interfaces (ICD references)

| Interface | Where defined | Content |
|---|---|---|
| ICD-06 device protocols | `00-program/interfaces/ICD-06-device-protocols.md` | upstream G-code set + MCore additions requested in R15 / R13 |
| ICD-07 utilities | `00-program/interfaces/ICD-07-utilities.md` | −70 kPa vacuum, 4 mm push-in bulkhead at FST-SPA |
| ICD-03 wafer hand-off | `00-program/interfaces/ICD-03-wafer-handoff.md` | nothing of the stage above the seat plane; chuck seat Ø is PRS-CHK's |
| FST ↔ CXY top plate | ICD-08 8.4 | 3 × M4 on R60 + 2 × Ø4 dowels on R60, interface plane z 70.0 (stage frame Z −118.83) |
| FST ↔ CHK seat | ICD-08 8.5 | 3 balls Ø6 on Ø40 PCD at 90/210/330°, magnet Ø10 × 3 at centre, preload 8 N, chuck = 3 pin-pair vees + steel disc |

## Fabrication routes and why (cheapest legal route per part)

* **Printed (AD5M, PETG):** all MVP mechanism parts (the MVP exemption of plan.md 5.1 / DR-01), FST-BAS and FST-EEA
  in the MVP, the spiral anchor and band collets always (not in the loop). Cheapest route; material cost < $5.
* **Milled (Carvera Air, 6061):** FST-TOP in both builds (ball press fit and seat flatness need metal); all loop parts in
  v1.0 (R08). All sizes inside 300 × 200 × 130 mm. Inclined faces of FST-BAS/FST-EEA: 3D finishing with a 1/8 in ball
  end or a printed tilt fixture; DR-08 dowel re-registration for multi-setup parts.
* **JLCPCB:** the three upstream PCBs (fabrication zips exist upstream).
* **COTS:** motors, encoders, balls, magnets, rod, cord, tube, fasteners. Prices are not quoted yet: `unit_cost_usd`
  is empty until PGM-BOM quotes (plan.md 9 budgets $250–400 for the fine stage). Nothing is ordered by this design.

## Risks and open questions

| # | Item | Plan |
|---|---|---|
| Q2 | FST-BAS relies on motor rear-cap through-bolts (common on 17HS-series motors, **UNVERIFIED** for the motor bought) | motor fixed (17HS3401 class, ≤ 34 mm); check on receipt; fallback **printed collar clamp** around the motor body on the same pedestal (owner decision) |
| Q3 | FST↔CXY and FST↔CHK interfaces need ICD annexes | **closed**: ICD-08 8.4 / 8.5 |
| Q4 | stack height vs PRS-MFR-R03 bridge clear height | **closed**: bridge raised to 260–310 mm (ICD-08 8.2/8.8) |
| R3 | thermal drift of the PETG MVP | §F measures; v1.0 metal; G-09 flagged to PGM-REQ (intake) |
| R5-MVP | MVP lateral stiffness estimate 0.224 µm vs 0.2 µm | **accepted for M1** (owner), test at build, ADR only if it fails; v1.0 fixes |
| K1 | 8 N preload rests on a 0.5 knock-down for the Ø12 × 2 disc (§K) | PRS-CHK 04-build shim-and-pull measurement; fallback Ø12 × 3 magnet |
| U1 | upstream MotorMount Ø2.5 holes and EE Ø3.0 holes: purpose not documented | EE holes used for M3 thread-forming screws; check in the FCStd during 04-build |
| U2 | the collision check uses mesh vertices (not exact solids) and a 42 × 42 × 40 mm motor body | re-check in FreeCAD with the full assembly before printing (04-build step 1) |
