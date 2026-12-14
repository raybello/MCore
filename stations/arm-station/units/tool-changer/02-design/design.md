# ARM-ATC · Automatic tool changer — Design

| | |
|---|---|
| Unit | ARM-ATC, Plane: [MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/) (ARM-ATC), gate M3 |
| Author | agent:claude-arm-atc, 2026-12-14 |
| Requirements | `../01-requirements/requirements.md` (R01–R07 from plan.md 6.2.2, R08–R16 added) |
| Inputs | ARM-INT design (PR #34), PRS-DCK design (PR #28), CUR-HOT design (PR #53, rack slots 4/5 moved), CTS-SPN (PR #51), WET-EXH (PR #50); ICD-02 §2.2–2.10, ICD-04, ICD-01 §1.3 |
| Parameters | `calcs/atc_params.py`: every number of the CAD and the calcs |
| Calcs | `calcs/atc_calcs.py` → `atc_calcs_output.txt` (sections A–L, quoted as calcs A … L); `calcs/atc_arm_check.py` → `atc_arm_check_output.txt` (arm check sections L, R, D, E) |
| CAD | `cad/atc_cad.py` → part STEPs, `cad/export/ARM-ATC.step` + `.glb` (ADR-0018), `cad/ARM-ATC_open_*.step`; placement in `00-program/layout/placements.yaml` |
| Visuals | `img/` (renders by `tools/render.py`, plots by `img/render_atc.py`), section 10 |
| BOM | `bom.csv`: **$114 against the $150 allocation** (`00-program/bom/cost-allocations.md`) |

## 1. What it is

The changer is a master on the B601-DM flange plus one standard tool plate on every tool (scribe, probe, dispense,
nozzle, wafer fork, spare). The master is **Ø60 × 35 mm** from the flange face to interface T. That is the ARM-INT
allocation, and the PRS dock reach makes it a ceiling (calcs L). The master weighs about **170 g**.

![Assembly](img/atc_assembly.png)

```
 section (Fm: z up toward the flange; interface T at z = 0)
 z 38 ┤      ┌─Ø14 spigot─┐                         flange face z 35: 6 x M3 on Ø27 (ARM-INT 4.2)
 z 35 ┤ ═fittings═╪═════╪══ M01 housing (6061, black) ══════════
      │  │ worm gearmotor (self-locking), output shaft down at r 20 │
 z 13 ┤  │      crank e 5.2 ─┐  window                             │
 z 11 ┤ ─┴───── M03 latch ring top (up-stop) ──┬─ tab + radial slot ┤
      │      M02 base (posts to M01) │ PCB, Halls │ ring shoulder    │
 z  4 ┤        spring-seat flange ───┴─ wave spring 105 N ───────────┤ ring wall Ø60/Ø56.8
 z  0 ┤══ lapped pad face, 3 pins Ø4 on Ø40, 2x6 spring pins, U1/U2 ══╡  ← interface T
      │   ATC-TP tool plate (Ø50 + 3 lugs to Ø56, 4 mm)  ← lug underside z -2.8
 z -6 ┤                 M04 inserts (7075) under the lugs, 2 mm capture chamfer
```

**How it couples.** The ring starts OPEN at −15°. The arm brings the master down over the plate:

1. The insert chamfers centre the plate rim (±2.5 mm).
2. The pin cones clock it (±3.9°).
3. The plate lugs pass between the ring inserts.

The gearmotor then turns the crank through 210°, which turns the ring +30° to LOCKED. The insert ramps (5.2°) slide
under the plate lugs and push the ring 0.30 mm down against the wave spring. The spring then pulls the plate onto the
three pads with **110–136 N**.

**Why it stays locked unpowered (R05).** Three independent holds work in series:

* the lugs sit on a flat dwell, so the clamp makes no back-driving torque;
* the crank stops at dead centre (dφ/dψ = 0);
* the worm gear is self-locking.

Two Halls sense LOCKED and OPEN on the ring tab magnet, independently of the drive.

![Latch travel](img/latch_travel.gif)

## 2. Results against the requirements

| Req | Design | Result | Status |
|---|---|---|---|
| ARM-ATC-R01 coupling | 3 × Ø4 h6 pins in 3 radial 4 H7 slots, 3 lapped pads, 3-lug bayonet ring with wave-spring clamp, worm gearmotor (Q1) | clamp ≥ 110 N vs 40.5 N needed (35.3 N + 5.2 N spring pins and seals): **× 2.72** (calcs B) | meets (A); T in 05 |
| ARM-ATC-R02 repeatability | pins h6 in slots H7 (0–20 µm), clamp-preloaded pads | worst case **13.3 µm** at the plate centre (≤ 50) and 0.50 mrad (≤ 0.6, Q2) (calcs F) | meets (A); T in 05 |
| ARM-ATC-R03 pass-through | 2 × 6 spring pins on the master, flush pad PCB on the plate, ICD-02 §2.4 pin numbers; U1/U2 face seals AS568-001 | 18 conductors to the cell (12 tool + 6 changer, Q3); ID shift 17 mV vs 147 mV window (calcs J, K) | meets (design) |
| ARM-ATC-R04 tool ID | resistor codes of ICD-02 §2.7 on each pad PCB, read by the IOB through pin 5 | × 8.9 on the decision window (calcs J) | meets (A) |
| ARM-ATC-R05 fail-safe | flat dwell + dead-centre crank + self-locking worm | 0 N·m back-drive; slipping the ring needs 16 000 rad/s², vs ~2 000 for J6 (calcs E) | meets (A); T: pull test unpowered |
| ARM-ATC-R06 cycle life | spring pins 100 k; motor 15.6 h of 300 h; 2.4 MPa sliding pressure | × 5 on the pins, × 19 on the motor (calcs H) | meets (A); 2 000-cycle T in 05 |
| ARM-ATC-R07 envelope | everything below the flange face inside Ø60.0 (CAD check); fittings and gland above the flange face at r ≤ 28.5 | Ø60.00 over the bottom 40 mm (`atc_cad_output.txt`) | meets (I) |
| ARM-ATC-R08 dock release | lever analysis at interface T (calcs A, B) | rocked × 6.1; straight lift **× 1.02 (THIN)**; it is the fallback only (Q6) | meets, thin |
| ARM-ATC-R09 mass | CAD + COTS estimates | master **170 g** (cap 350); with a 250 g tool **0.42 kg** (cap 0.6, 28 % of the arm rating) (calcs I) | meets |
| ARM-ATC-R10 stack | 35.0 mm | dock end-point score 0.14 at 35, 0.07 at 38, −0.02 at 42 mm (arm check L) | meets, at the ceiling |
| ARM-ATC-R11 arm reach | ARM-INT model, 2 mm steps, the whole path with the tool | 6 rack cradles pass (≥ 30.3 mm to other stations); dock passes every clearance rule, but the J4 margin is **9.1°** at the top of the 30 mm vertical (rule 10°, Q7) (§5) | rack meets; dock: Q7 |
| ARM-ATC-R12 latch state/time | 2 Halls; stroke 1.40 s at 5 V | ≤ 2 s (calcs D) | meets (A); T in 05 |
| ARM-ATC-R13 capture | 2 mm × 45° insert chamfer, 1.5 mm pin cones, 4° lug gap | radial 2.5 mm, angular 3.9° and 4° vs ±1.5 mm / ±2° (calcs G) | meets (A) |
| ARM-ATC-R14 plate standard | ATC-TP, 20.3 g (CAD), 4 × M3 on a 30 mm square | keep-out Ø49 to z −7.0 under T (Q5) | design |
| ARM-ATC-R15 electrical safety | 24 V max; rails on the arm only when LOCKED and the ID is valid; 0.75 A fuse on 5 V | §8 | design |
| ARM-ATC-R16 unlatch interlock | OPEN only at a taught hand-off pose with SEATED / PRESENT | SW-ORC + IOB rule (Q4) | design |

## 3. Parts

| Part | What | Route | Why this route |
|---|---|---|---|
| M01 housing | flange adapter and body in one part: Ø60 × 24 cup, Ø14 spigot, 6 × M3, crank window, fitting and gland ports | Carvera 6061 | two setups on the spigot; fits Ø63.5 bar |
| M02 base | lapped pad face, pin holes (reamed 3.98 for the m6 press fit), spring-pin window, port glands, spring-seat flange, 3 posts | Carvera 6061 | precision face, lapped after anodising |
| M03 latch ring | Ø60/Ø56.8 wall, spring shoulder, crank tab with a 3.2 radial slot | Carvera 6061, hard anodised | |
| M04 lug inserts × 3 | 28° sectors with a 12° ramp (0.5 mm) and a 2 mm capture chamfer, 2 × M2 each | Carvera 7075, hard anodised + PTFE | wear part, replaceable without re-machining the ring |
| M05 crank | e = 5.2 mm, Ø3 pin | Carvera 7075 | |
| TP tool plate × 6 | Ø50 + 3 lugs to Ø56, 4 mm, 3 radial slots 4 H7, 3 pads Ø6 × 0.3, pad-PCB pocket, seal flats | Carvera 6061, blue anodised | slots milled to 3.95, then finished to a Ø4.000 go / Ø4.012 no-go gauge pin (Carvera H7 is marginal) |
| J01 master PCB | spring-pin footprint, DRV8837 H-bridge, 2 omnipolar Halls, cable connector | JLCPCB | |
| J02 pad PCB × 6 | 12 flush gold pads, ID resistor | JLCPCB | same panel as J01 |
| C01–C09 | dowels, wave spring, thrust bearing, worm gearmotor, spring-pin strip, fittings, gland, small parts, fasteners | COTS | specs in `bom.csv`; part choices OI-1, OI-2 |

Assembly order:

1. Bolt the housing to the flange.
2. Fit the motor and crank.
3. Put the spring on the base and drop the ring onto it from above. The ring's lower bore (Ø56.8) clears the Ø56 base
   flange; its shoulder rests on the spring.
4. Screw the base to the housing (3 × M3 from below).
5. Screw on the inserts.

## 4. Interfaces

**Interface F (ARM-INT 4.2).** The master replaces the stock gripper connector on all six M3 holes on Ø27, with a Ø14
spigot in the flange bore. These values are UNVERIFIED until the delivered arm is measured (ARM-INT 04). The changer
cable is a 0.3 m pigtail from an M8 gland on the top annulus to the ARM-INT cable. The two M5 push-in fittings
stand up beside the flange at r ≤ 28.5 mm.

**Interface T (ICD-04 §4.3).** Pins, slots and pads stay as in ICD-04: Ø4, Ø40 circle, 90/210/330°. The proposals
that ICD-04 left open are now fixed:

* tool plate **Ø50 + 3 lugs (24°) to Ø56**, 4 mm thick, pads at r 21 on 30/150/270°;
* bayonet rotation **30°** (ICD-04 allows ≤ 60°);
* clamp 110–136 N;
* tool keep-out: **Ø49 down to 7.0 mm below T**.

**Clocking on docking tools.** Slot 1 (pin 1, +Y of Fm) points from the plate toward C (ICD-02 §2.10), so pad 3 (270°)
is the pivot opposite C. This is the orientation calcs A uses (Q5).

**12-pin pass-through (ICD-02 §2.4, ICD-04 §4.4).**

* The same pin numbers apply as in the dock: pin 2 is the long GND, pin 4 is θ_CS.
* All 12 positions are carried 1:1 to the cell (R03).
* In v1.0 no tool needs power on the arm (the nozzle runs θ only in the dock). Pins 1 and 3 therefore stay unpowered
  unless LOCKED and the ID is valid (R15). Pins 4 and 6–12 end at the ARM utility-block connector, not connected.
* The ICD-02 §2.4 θ-buffer rule therefore never applies on the arm.

**Changer signals (6 conductors).** +5V_ATC, GND_ATC, IN1/IN2 (H-bridge), LOCKED and OPEN (Hall, open drain). The
ID (pin 5) goes to an IOB analog input with the 10 kΩ pull-up (ICD-02 §2.7). These are IOB resources (Q4).

**Pneumatics (ICD-04 §4.5).**

* U1 vacuum and U2 air: AS568-001 face seals on the master (the same gland as the dock), flat on the plate.
* The fork uses U1. The nozzle uses U1 and U2 before it is docked.
* Settling time through 2 m of 4/2.5 tube is about 16 ms (calcs K).

**Rack (ICD-04 §4.6, ARM-RCK).** The plate tops sit at z 200, and the master comes down along −Z. The slot positions
after CUR-HOT Q1 are 1 (195, 305), 2 (275, 305), 3 (355, 305), 4 (355, 225), 5 (275, 225) and 6 (325, 395). The
fork is in slot 5.

## 5. Arm reach and clearance (R11; `calcs/atc_arm_check.py`)

**Model.** The ARM-INT model is used unchanged: URDF, collision points, 200 mm riser, the study rules. The scene is
the merged one: CUR-HOT with the RCK corner released and slots 4/5 moved, CTS-SPN, and WET-EXH's wall at x ≤ 285.

**Changer model.** The designed master: the Ø60 cylinder from z −6 to the flange, plus the fittings and the gland
above the flange face. On every lift the carried tool is included: ICD-02's 80 × 80 × 90 body at C, or ARM-INT's
fork.

![Arm path clearance](img/arm_path_clearance.png)

| Path (2 mm steps) | Yaw | Min to other stations (≥ 20) | Min to own (≥ 10) | Joint margin (≥ 10°) | Result |
|---|---|---|---|---|---|
| Slot 1 scribe: approach 60, couple, lift 60 | −150 | 45 mm | 108.5 | 48.3° | pass (score 0.91) |
| Slot 2 probe | −120 | 60 mm | 108.5 | 36.6° | pass (0.57) |
| Slot 3 dispense | −60 | 113 mm | 108.5 | 20.7° | pass (0.06, σmin 0.106) |
| Slot 4 nozzle | −120 | 74 mm | 108.5 | 16.0° | pass (0.49) |
| Slot 5 fork | −150 | **30.3 mm** (WIO cassette) | 108.5 | 30.0° | pass (0.51) |
| Slot 6 spare | −150 | 65 mm | 108.5 | 20.3° | pass (0.05, σmin 0.105) |
| PRS dock: approach 20, couple, 3° rock, lift 5 tilted, level, lift to 30 | −120 | 175 mm | **24.7 mm** (PRS) | **9.1°** (J4) at lift 18 mm after the rock | **clearances pass; J4 margin 0.9° short (Q7)** |

**At the dock.**

* With the flange pointing down, J4 runs toward its +90° limit as the master rises: margin 16.0° at the plate,
  11.4° at +20 mm, 9.1° at +30 mm, 6.7° at +40 mm.
* The highest lift with ≥ 10° margin is **26 mm**; with ≥ 8°, 34 mm; with ≥ 5° (the soft limit), 46 mm.
* ICD-02 §2.3 checks the docking descent as vertical over its last 30 mm, so the dock segment needs J4 margin ≥ 9° there.
* This is a limit of the arm pose at the dock (ARM-INT §B3, J4 margin 11.4° at its 20 mm approach). The changer did
  not cause it: L = 35 mm is ARM-INT's allocation, and moving the plate ±20 mm in Y does not help (22–26 mm).
* Q7 asks the PM to accept ≥ 8° for this one slow (≤ 2 mm/s) segment.

**The Ø64 corridor (ICD-02 §2.10).**

* During the descent the master is coaxial with the corridor, with 2 mm clearance radially.
* During the 3° rock it sweeps to r 32.4, i.e. 0.4 mm outside the reservation.
* No PRS body is near it: the closest arm or master point to any PRS body is 24.7 mm along the whole path.
* Q6 asks PGM-REQ to state the rock sweep in ICD-02 §2.10.

**Every other hand-off with the designed master (arm check E).** All 16 targets were re-run, with the ARM-INT
allocation and the designed master on the same paths.

* CUR-HOT and CTS-SPN use their own design paths; WIO uses the CUR-HOT Q3 retreats.
* All pass except **WET spin-etch**. It fails with the allocation too: −0.05 there, −0.27 with the designed master.
  The worst point is the CTS lid at 14.7 mm with the designed master, against 20.2 mm with the allocation.
* That retreat is already an ARM-INT build item: re-teach the straight 130 mm retreat (WET-EXH calc M, intake).
* The designed master makes it 5.5 mm worse. The likely cause is the fittings and gland above the flange face,
  which the fork model inflates by r 8 mm. It is recorded in Q7's intake for the re-teach.

**Enclosure and roof bodies (FRM-ENC, merged after this check was written).** FRM-ENC's own run of the same model
(`platform/frame-enclosure/units/enclosure/02-design/calcs/enc_arm_check_output.txt`, PR #56) puts the CUR canopy,
the FFU rails and the ELC-PWR detectors ≥ 74 mm from the rack paths and ≥ 99 mm from the dock path. Those runs use
the same 60 mm / 20 mm vertical heights as the couple/lift paths here, so the changer paths keep the same margin.

**Free-space transfers and the park pose.** The master stays inside ARM-INT's Ø60 × 35 allocation everywhere below
the flange face, so ARM-INT §F2 (park ≥ 79 mm) is unchanged.

## 6. Requirement by requirement

### ARM-ATC-R01 Coupling (calcs A, B, C)

**Loads.**

* R01 asks for 0.6 kg × 2 g × 3 = **35.3 N**. The 12 spring pins (3.6 N) and the two seals (1.6 N) push the plate off
  too, so the clamp must give ≥ 40.5 N.
* Clamp: wave spring F0 105 ± 8 N at the up-stop, k 60 N/mm, compressed 0.30 ± 0.08 mm when locked. That gives
  **110 / 123 / 136 N** (min / nominal / max), × 2.72 on R01.

**Strength.** Every part has ≥ × 33 on yield at the 136 N design load (calcs C):

* lug bending: 7.3 MPa (6061 plate lug), 8.7 MPa (7075 insert);
* lug bearing: 2.4 MPa;
* insert screws M2: 45 N each;
* flange bolts: 68 N in the worst bolt under 2.05 N·m;
* base screws: 136 N across 3 × M3.

**Lateral loads.** Pad friction (0.15 × 110 N = 16.5 N) carries the 2 g lateral load (4.9 N) without loading the pins.

### ARM-ATC-R02 Repeatability (calcs F)

**What the pins allow.** The three pins in radial slots are an exact in-plane constraint (DR-02), and the clamp
preloads the plate on its three lapped pads for Z and tilt. In the worst case, with H7/h6 and all three pins at
+20 µm clearance:

* the plate centre moves **13.3 µm** (R02 ≤ 50 µm at the plate centre);
* the plate rotates **0.50 mrad**.

**What the rotation does at the tool.** It is the larger effect at a distance:

* 56 µm at a docking tool's C;
* 111 µm at the fork's wafer centre.

Both go into ARM-INT's capture budget: the worst-case sum rises from 0.78 to 0.79 / 0.84 mm, against ±1.5 mm.

**Typical case.** The ring's sliding friction turns the plate in the latch direction while it locks, so all pins tend
to sit on the same flank. The typical value should be well below the worst case. It is measured in 05 (50 cycles).

**Machining.** The Carvera cannot hold an H7 slot reliably: the slots are finished to a gauge pin (BOM note). Q2 sets
the R02 reference point and adds the rotation figure.

### ARM-ATC-R03 / R04 Pass-through and ID

See §4. The ID resistor sits on the tool's pad PCB, so the dock and the arm read the same code. The worst shift is
17 mV (1 % parts, 2 m of cable, 2 × 0.1 Ω contacts) against a ± 147 mV window. A 1-Wire EEPROM can replace the
resistor later on the same pin (ICD-02 §2.7).

### ARM-ATC-R05 Fail-safe (calcs E)

**Three holds in series:**

* the flat dwell makes no torque;
* the crank is at dead centre;
* the worm is self-locking: lead angle 4.8° against a 5.7° friction angle for a typical micro worm. This is
  UNVERIFIED for the chosen part (OI-1); with the other two holds it is not the only hold.

Even without the crank, friction alone holds the ring in the dwell up to 16 000 rad/s² (0.30 N·m). The arm's J6
reaches ~2 000 rad/s².

**Test.** Pull test with the motor unpowered (ICD-04 §5).

### ARM-ATC-R06 Life (calcs H)

* Spring pins 100 k cycles (× 5).
* Gearmotor 15.6 h of running for 20 k cycles (× 19 on a ~300 h brushed-motor life, UNVERIFIED).
* Wave spring cycled 0.3 mm: specified for ≥ 1e6 cycles.
* Insert sliding pressure 2.4 MPa on hard anodising + PTFE.
* Inserts are replaceable. Test: 2 000 cycles in 05.

### ARM-ATC-R07 Envelope

The CAD check: the master's bounding half-width below z = 40 is 30.00 mm. The ring, the housing and the inserts are
Ø60.0; the pins, PCB and motor are inside.

### ARM-ATC-R08 Dock release (calcs A, B; `img/dock_release.png`)

**Geometry.** The plate is 60 mm from C, so the magnet pull acts on a lever. The plate tips about the pad opposite C
(r 21): 81 mm lever against 21 mm.

**Required clamp (no gap at the pads):**

* the **3° rock** (the default release, ICD-02 §2.9 rule 6) puts 0.17 N·m and ~2.4 N on interface T: **18.2 N**,
  × 6.1;
* a **straight lift** of 24.4 N, kept only as a fallback: **107.7 N** against the 110 N minimum, **× 1.02 (thin)**.

If the clamp ran at its minimum and the straight lift were used, the plate would open by microns on the spring (tilt
stiffness 21 N·m/rad) and re-seat on the pads once the tool is free. The pins stay engaged by 4 mm. Q6 recommends
making the rock mandatory.

![Dock release](img/dock_release.png)
![Clamp cases](img/clamp_cases.png)

### ARM-ATC-R09 Mass (calcs I)

* Made parts, pins, spring and PCB: 131.8 g (CAD).
* COTS estimates: 38 g.
* **Master: 170 g** (cap 350).
* Tool plate: 20.3 g. The PRS-T1S design carried 30.5 g for it.

### ARM-ATC-R10 Stack (arm check L)

35 mm is the most that keeps the dock end point inside the rules (score 0.14). At 42 mm the dock fails.

### ARM-ATC-R12 Latch state and time (calcs D)

**Drive.** The worm gearmotor (6 V, 30 rpm, ≥ 0.6 N·m stall, run at 5 V) turns the crank 210°, which turns the ring
30° in **1.40 s**. Peak demand is 0.143 N·m at mid-stroke on the ramp (× 4.2 to the stall spec); with μ 0.20 it is
0.219 N·m (× 2.7). Without the thrust bearing (PTFE washers instead) it is 0.22 N·m.

![Latch torque](img/latch_torque.png)

**State sensing.** LOCKED and OPEN come from two Halls under the tab magnet. A stroke that does not reach its Hall
within 3 s stops the motor and raises **`ARM_E11` latch fault** (ICD-06 addition, Q4).

### ARM-ATC-R13 Capture (calcs G)

* The insert chamfers centre the plate rim first (z −6.1, ±2.5 mm).
* Then the pin cones clock it (±3.9°).
* The OPEN gaps pass the lugs with 4° each side.
* ARM-INT's worst-case hand-off error is 0.78 mm and 0.36°.

![Couple descent](img/couple_descent.gif)

The couple GIF shows the master (OPEN) coming down 12 mm onto a plate: **0 interference frames** (OpenCascade
boolean, `tools/render.py gif --collide`).

### ARM-ATC-R14 Tool plate

See §4 and `img/part_TP_tool_plate.png`.

* One part number, six off, made by ARM-ATC and handed to the tool units with 4 × M3 screws (Q5).
* PRS-T1S (already in build) gets its plate from here instead of its own 30.5 g estimate.
* The tool units keep the Ø49 × 7 mm keep-out under the plate.

### ARM-ATC-R15 / R16 Safety (§8)

## 7. Software and control

**Driver calls.** `couple_tool(id)` and `release_tool()` (ARM-INT §7) run these sequences:

```
couple_tool(id):  ring OPEN? -> approach above plate (corridor speed) -> down to T at <= 20 mm/s (rack) / <= 2 mm/s
                  last 2 mm (dock, ICD-02 2.9 rule 1) -> LOCK (<= 3 s to the LOCKED Hall) -> ID == id (else ARM_E07)
                  -> at the dock: 3 deg rock about the ball 2-3 line, lift; at the rack: lift
release_tool():   latched descent to the cradle / dock -> PRESENT / SEATED (else abort, lift) -> OPEN (<= 3 s to the
                  OPEN Hall) -> ID reads "no tool" -> lift
```

**Where the rules are enforced.**

* The IOB firmware refuses OPEN unless SW-ORC has set the hand-off permit for this pose and the destination reports
  SEATED / PRESENT (R16).
* It cuts the motor at the end Hall.
* It switches the tool rails on the arm only when LOCKED and the ID is valid (R15).

## 8. Compliance and safety (IEC/UL 61010-1, ADR-0020; calcs L)

| Item | Value | Basis |
|---|---|---|
| Shock | ≤ 24 V DC everywhere in the changer | below the 61010-1 6.3.1 "hazardous live" levels; DR-10 |
| Energy / fire | 24 V rail fused ≤ 1 A, 5 V changer branch fused 0.75 A (ICD-09 / IOB) | limited-energy class (61010-1 9.4); SAF-HAZ to confirm |
| Moving parts | latch ring: 117 N at an insert edge with the motor stalled; gaps < 4 mm; inside the interlocked enclosure; in development mode the enabling device holds the arm | 61010-1 7.3; the arm hazards themselves are ARM-INT / SAF-HAZ |
| Falling tool | none on power loss: three holds (R05) | 61010-1 7.7 |
| Temperature | motor < 1 s per stroke, negligible rise | 61010-1 10.1 |
| Wrong unlatch | OPEN gated by the pose and SEATED / PRESENT (R16); worst case a ≤ 250 g tool drop inside the closed cell (equipment damage, not a hazard to people) | SAF-HAZ FMEA input |

**Thin margins:**

* straight-lift dock release × 1.02 (R08, Q6);
* dock J4 margin 9.1° against the 10° rule (R11, Q7);
* rotation repeatability × 1.2 against my own 0.6 mrad target (R02).

## 9. Cost (AGENTS.md 4a)

**BOM $114 vs allocation $150 (cost-allocations.md): $36 under.** None of the lines is a quote: they are allowance
or estimate prices.

| Line | Amount | Basis |
|---|---|---|
| Spring-pin strip | $14 | |
| Wave spring | $12 | |
| PCBs | $18 | JLCPCB estimate |
| Gearmotor | $8 | |
| Thrust bearing | $6 | |
| Fittings, gland, small parts, fasteners | $24 | |
| Dowels | $1.50 | |
| Stock | $30 | covers all milled parts, including the 6 tool plates |

`00-program/bom/calcs/allocations.py` now covers ARM-ATC's milled lines with ATC-STK, like CTS-STK and CUR-STK.
Re-run on main after FRM-ENC (PR #56): projected cell $19,137 → **$19,100**. The MV recovery share for ARM-ATC is $56.

## 10. Visuals and how to regenerate

| File | What | Command |
|---|---|---|
| `img/atc_assembly.png` | iso, iso-left, front, bottom (LOCKED with plate) | `python3 tools/render.py assembly …/cad/export/ARM-ATC.step --unit ARM-ATC --views iso,iso-left,front,bottom` |
| `img/part_M01_housing.png`, `part_M02_base.png`, `part_M03_ring.png`, `part_TP_tool_plate.png` | made parts | `tools/render.py part …` |
| `img/latch_travel.gif` | ring OPEN ↔ LOCKED with the crank, view from below | `tools/render.py gif --script …/cad/atc_cad.py:sweep --param phi --range -15 15 --pingpong --view bottom` |
| `img/couple_descent.gif` | master down 12 mm onto a plate, 0 collision frames | `tools/render.py gif …/cad/ARM-ATC_open_approach.step --move "ATC-M*,ATC-C*,ATC-J*" --axis z --range 0 -12 --collide` |
| `img/arm_path_clearance.png`, `clamp_cases.png`, `latch_torque.png`, `dock_release.png` | calcs plots | `python3 img/render_atc.py` |
| `img/cell_context.png` | the master on the parked arm in the cell | `python3 tools/assemble_cell.py --png …` |

## 11. Open questions (the Project Manager answers design questions; none needs the owner)

| # | Question | Recommendation | Who |
|---|---|---|---|
| Q1 | R01 says "driven by a small servo". A hobby RC servo does not fit inside Ø60 × 35 and is not self-locking. | **Accept a worm gearmotor with two Hall end sensors and a dead-centre crank** as the "servo". The plan target is unchanged; PGM-REQ adds "(worm gearmotor with position sensing)" to R01. | PM, PGM-REQ |
| Q2 | R02 names no reference point. Rotation dominates at a distance (111 µm at the fork wafer centre in the worst case). | **R02 at the tool-plate centre (≤ 0.05 mm) plus ≤ 0.6 mrad about the axis.** The lever effect goes into ARM-INT's capture budget (0.84 ≤ 1.5 mm). If the 05 test shows more, go to H6 slots and h5 pins. | PM |
| Q3 | 12 tool + 6 changer = 18 conductors; ARM-INT C05 is a 12-core cable. | **ARM-INT C05 becomes a 20-core torsion-rated cable** (2 spare), about +$15 on ARM-INT. | PM, ARM-INT |
| Q4 | IOB resources and new rules: 1 AI (ID), 2 DI (LOCKED/OPEN), 2 DO (IN1/IN2), 5 V 0.75 A branch, the R16 unlatch interlock, `ARM_E11`. | **Accept;** PGM-REQ adds them to ICD-04 §4.4, ICD-06 §6.5 and the ELC-IOB I/O list (with the CUR-HOT G-17 additions). | PM, PGM-REQ, ELC-IOB |
| Q5 | ICD-04 §4.3 tool plate: fix it as ATC-TP (Ø50 + lugs to Ø56, 4 mm, 4 × M3 on a 30 mm square, keep-out Ø49 × 7 mm, slot 1 toward C). ARM-ATC makes all six plates. | **Yes.** PGM-REQ updates ICD-04; PRS-T1S takes the plate in build; ARM-WEE, PRS-T2P/T3D/T4N design to it. | PM, PGM-REQ, tool units |
| Q6 | The straight-lift dock release gives × 1.02 on the no-gap clamp. The rock sweeps the master to r 32.4 (Ø64 corridor). | **Make the 3° rock mandatory** (ICD-02 §2.9 rule 6: "straight lift only after a rock fault, at ≤ 2 mm/s"); ICD-02 §2.10 notes the r 32.4 sweep (no PRS part nearer than 24.7 mm). Raising F0 is the alternative: +10 N clamp → +0.01 N·m motor demand. | PM, PGM-REQ |
| Q7 | At the PRS dock the J4 margin falls below 10° after 26 mm of vertical travel (9.1° at 30 mm). This is the arm pose, not the changer. | **Accept ≥ 8° J4 margin (soft limit 5° unchanged) for the ≤ 2 mm/s dock segment only;** ARM-INT re-checks when it teaches the pose. Alternatives: PRS-DCK / tools keep the vertical descent ≤ 25 mm, or ARM-INT raises the riser 10 mm (all poses re-run). An intake goes to ARM-INT with the WET retreat note (§5). | PM, ARM-INT |

**Open build items:**

* **OI-1:** gearmotor listing (stall torque, lead angle).
* **OI-2:** wave spring and thrust bearing part numbers (load at the working height).
* **OI-3:** the spring-pin part is chosen with PRS-DCK.
* **OI-4:** flange values, once the arm is measured (ARM-INT).

## 12. Verification approach (05)

| Req | Test |
|---|---|
| ARM-ATC-R01 | pull test at 40.5 N on the axis with the latch locked, motor unpowered |
| ARM-ATC-R02 | 50 couple cycles, dial indicator on the plate and a camera on a fork mark |
| ARM-ATC-R05 | pull test with the motor unpowered, plus vibration on the arm at 2 m/s² stops |
| ARM-ATC-R06 | 2 000 cycles, then inspection of the inserts and pins |
| ARM-ATC-R08 | 20 dock releases (rock), with a 5 µm feeler and LVDT at the pads |
| ARM-ATC-R11 | taught poses run with the clearances measured |
| ARM-ATC-R12 | stroke time and fault injection (Hall unplugged) |
| ARM-ATC-R13 | offsets ±1.5 mm and ±2° on a jig |
| R03/R04 | continuity, and ID for all 6 codes plus open |
| U1 seal | −70 kPa, decay ≤ 2 kPa / 10 s |
