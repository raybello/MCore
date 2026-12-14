# PRS-DCK · Kinematic tool dock — Design

Plane: [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) (PRS-DCK). Gate M2. Author agent:claude-prs-dck, 2026-12-14.
Requirements: `../01-requirements/requirements.md` (R01–R15).
Every number below comes from `calcs/dck_calcs.py` → `calcs/dck_calcs_output.txt` (section letters in brackets,
e.g. [C]) or from `cad/dck_cad.py` → `cad/dck_cad_output.txt` [CAD]. Shared parameters: `calcs/dck_params.py`.

Frame **Fz**: station X, Y of ICD-08 8.1 (origin on the optical axis OA, +Y away from the operator) and z above the
focal plane H_w (H_w = 240.0 mm above the granite). C = ball-circle centre = (0, −60, 40). "rel" = relative to C.

## 1. Concept and alternatives

The dock is **one milled 6061 bar (DCK-BAR) bolted across the front faces of the two bridge columns**, with the
coupling, magnet, connectors, ports, sensor and lead-ins in its central pad. It sits entirely between
z = 22.7 and 44.5 (posts), i.e. below the tool plate and above the wafer hand-off path.

```
 Top view (Fz, mm). Bridge columns at x = ±117.7 (PR #7); the bar bolts to their front faces (y = −50.8).

        column                               OA (0,0) ◯ objective Ø34                            column
   ┌──────────┐                                  │                                            ┌──────────┐
   │          │           back posts ▮   ▮  ┌────┴────┐ ▮   ▮                                  │          │
   │          ├─end block──arm────────┐  ▮  │ opening │  ▮  ┌───────arm────────end block──────┤          │
   └──────────┘                       │ b3 ●  18 mm   ● b2  │                                  └──────────┘
                                      │ ▮ ▭▭12-pin  ⊙C ▯20  ◦U1 ▮   (side posts)
                                      │    hall ▪   ▯pin ◦U2 │       C = (0, −60), balls on Ø40
                                      │         ● b1         │       b1 (0,−80), b2 (17.3,−50), b3 (−17.3,−50)
                                      └──▮──▮── front ───────┘
  front (operator, arm approach, paddle insertion +Y)
```

| Option | Verdict |
|---|---|
| Dock hung from a downward face on the bridge beam (ICD-08 8.7 pattern at (±25, −25 / −45)) | Rejected: the face would be directly above the docked tool, in the path of the arm tool changer, which must come down vertically onto the ICD-04 plate at C. With the bridge clear height 260–310 (H_w + 20…70) there is ≤ 20 mm above the tool plate. |
| Cantilever bracket from one column | Rejected: not symmetric about X = 0 (DR-01), and torsion of a long cantilever. |
| **Bar across both columns, below the ball plane** | **Chosen.** Symmetric in X; same material (6061) as the bridge and the tool, so the Y drift cancels [K]; nothing above the tool; the paddle corridor stays free below it; one Carvera part. |
| Per-ball lead-in cones (R06 wording) | Not feasible: only the 2.5 mm ball cap below the tool plate is reachable; a 45° cone that clears the seated ball captures only 0.82 mm [A]. Replaced by plate-edge lead-in posts (R06). |
| Steel preload target on the tool (ICD-02 2.2, PRS-T1S Ø12 × 2 steel disc) | Replaced by an N52 disc of the same size: magnet–magnet pull gives the 25.6 N set point at a 0.55 mm gap with a Ø12.7 × 6.35 dock magnet [C]; a 2 mm steel disc of Ø12 cannot be modelled reliably as an image and would need a much smaller gap. Also gives the Hall sensor a strong tool signature [G]. |

## 2. Chosen design

* **DCK-BAR** (6061-T6, 260 × 75 × 32.5 mm, 374 g [CAD]): central pad |x| ≤ 40, y −100…−25, z 22.7…36.7; arms
  34 × 14 mm (y −85…−51) with underside lightening pockets; end blocks x ±(106…130), y −85…−50.8, z 12…36.7, each
  with 2 × M6 clearance holes Ø8 (±1 mm adjustment) at z = 18 and 30 into the column front face, plus a Ø4 dowel
  match-reamed through the block into the column at commissioning (C-DWL4).
* **Coupling (R01):** 3 vees at 270°/30°/150° in Fz (90/210/330° in Fd), each two ISO 8734 Ø4 m6 × 10 hardened pins
  spanning r = 16…26 mm, centre spacing 7.071 mm, pin centres at z 36.464 so the Ø6 ball centre is at z 40.000 [A].
  Pins sit in 4.00 mm grooves 2.236 mm deep (walls pass the pin equator), pressed lightly and clamped at both ends by
  M2.5 screws with Ø6 washers. Dock top 0.30 mm below the seated ball bottom.
* **Magnet (R03):** N52 Ø12.7 × 6.35 in DCK-CUP under a 0.3 mm lip, top face at z 38.914; air gap 0.25 mm to the tool
  magnet (N52 Ø12 × 2, flush with the tool plate underside at z 39.464). Shims under the cup flange set the pull.
* **Connectors (R04):** 12-pin 2 × 6 spring-pin strip centred at rel (−18, −3), long axis X; 20-pin 2 × 10 strip at
  rel (12, −12), long axis Y. Both on small PCBs clamped under the bar. 12-pin free tips at z 40.16 (0.70 mm working
  compression on a flush pad PCB); 20-pin free tips at z 38.96 (0.50 mm below a standard tool underside), so only the
  probe tool, whose pads protrude 1.20 mm, presses them [CAD].
* **Ports (R12):** U1 (vacuum) at rel (21, −3), U2 (air) at rel (21, −11): Ø6 bosses 0.30 mm below the tool underside,
  AS568-001 silicone 50A O-ring in a 0.567 mm deep gland (15 % squeeze), Ø1.5 bore, M5 push-in fitting from below.
* **Sensor (R05, R15):** TMAG5273A2 on a 6 × 4 PCB at rel (0, −9.5), element at z 36.0, beside the magnet cup.
* **Lead-ins (R06):** 6 posts (front pair, sides, back pair) whose inner faces stand 0.5 mm off the 56 × 56 mm tool
  ball plate; straight to z 41.5, 45° × 3 mm chamfer to z 44.5 (0.96 mm under the ICD-04 tool plate).
* **Opening (R08, R09):** |x| ≤ 9 mm from rel y +5 to the bar's back edge: the tools' lower bodies pass down through it.

## 3. Requirement by requirement

### PRS-DCK-R01 Coupling — meets (I)
Maxwell 3-vee per section 2: 6 hardened Ø4 dowel pins in milled 6061, vees at 120°, for Ø6 balls on Ø40 (ICD-02 2.1).
Contact stress at the worst ball (P + tol + 250 g, 7.40 N per contact): **1687 MPa** with 52100 balls and 1912 MPa with
Si₃N₄, below the 2800 MPa design limit (2/3 of the ISO 76 static limit 4200 MPa) [B]. Both ball materials allowed by
R01 are fine for the dock.

### PRS-DCK-R02 Repeatability ≤ 1 µm (3σ) — meets by analysis (T in 05)
Budget at the WP [H]: contact micro-slip 0.13 µm, tilt from one ball's micro-slip × 72 mm lever 0.32 µm, 0.1 °C
dock-to-tool change during a swap 0.14 µm, ±20 % spring-force variation 0.09 µm → **RSS 0.37 µm**, margin 2.7×.
Two conditions are part of the design, not assumptions: (1) the tool must not be dropped onto the pins: a 0.3 mm
magnet snap gives 5.5 GPa contact pressure (brinelling) while a latched descent at 2 mm/s gives 1.2 GPa [F], so the
changer unlatches only on SEATED (R15); (2) the contacts are kept clean (a 0.5 µm particle costs 1.2 µm at the WP [H]):
the dock is in the ISO 7 precision zone and the post-docking WP check (plan 6.1) catches it. Friction μ = 0.15 is an
assumption; the 100-swap test is the verification.

### PRS-DCK-R03 Preload and release — meets (T)
Interpretation (requirements note R03): magnet pull − constant spring forces ≥ 3 × (W + max process force).
Constant forces: 12-pin 3.6 N, 20-pin 6.0 N (probe only), seals 1.6 N [D, J]. Required pull: scribe 9.1, probe
**23.4**, dispense 20.1, nozzle 22.8 N; the 25 N release limit allows ≤ 27.75 N [D]. **Set point 25.6 ± 1.5 N**
(magnet face gap 0.55 mm, dF/dg −11.9 N/mm, so ±1.5 N = ±126 µm of shim) [C]. N52 Br 1.42–1.48 T gives 25.2–27.4 N at
the nominal gap, hence the shim and a force-gauge measurement per ICD-02 3 (C-FGAUGE). Release (straight lift) worst
**24.4 N ≤ 25 N**; rocking 3° about the ball 2–3 line first (0.17 N·m at the wrist) lowers it to 22.9 N [E]. Ball
reactions stay ≥ 1.7 N for every tool, and each tool's process force can rise 3.0× (probe) to 16.9× (scribe) before a
ball unloads [D]. Temperature: −0.06 N/°C [C].

### PRS-DCK-R04 Electrical — meets by design (T)
12-pin and 20-pin spring-pin strips, 2.54 mm pitch, as section 2. Specified per pin: ≤ 0.30 N at 0.7 mm, ≥ 100 k cycles,
≥ 1 A on the +24 V and GND pins (ICD-02 2.4); the part is chosen in 04-build against this spec (UNVERIFIED until the
datasheet is checked, bom C-SPR12/C-SPR20). Float: pins are axially compliant and press flat pads, so they add no
constraint (DR-02); their 3.6 N (and 6.0 N) are inside the preload budget [D]. Pins touch in the last 0.7 mm; the
tool rails are switched on only on SEATED (R13). Pin-out = ICD-02 2.4 12-pin proposal (1 +24V, 2 GND, 3 +5V, 4 GND,
5 ID, 6–8 SIG1–3, 9–12 motor); GND pins 2 and 4 are the long (make-first) pins. 20-pin: 16 needles, 2 guards, 2 GND/shield.

### PRS-DCK-R05 Presence and mis-seat — meets with Hall + WP check (T)
Hall (TMAG5273A2, ±133/266 mT; an A1 would saturate at |B| ≈ 140 mT) [G]: empty vs seated differ by 34.8 mT; a tool
held 1.0 mm high (ball on a pin top) differs by 5.5 mT from seated, against a 0.9 mT threshold (6σ noise + 2 °C drift).
States: EMPTY, SEATED, NOT SEATED. A 50 µm one-ball mis-seat changes Bz by only 0.12 mT at the sensor, so the Hall
alone does not see it. It is caught by the **WP check after every docking** (plan 6.1; PRS-T1S-R14, SW-VIS): it tilts
the tool 1.67 mrad and moves the WP 67 µm laterally and 117 µm in Z; with a 10 µm threshold against the tool's stored
WP, any one-ball lift > 7.5 µm is detected [G]. See question Q4.

### PRS-DCK-R06 Capture ±1.5 mm, ±2° — meets (T)
Lead-in posts on the standard 56 × 56 tool ball plate: worst plate-edge offset 1.78 mm (1.5 mm + 2° yaw) against a
3.5 mm chamfer + clearance; with a 2° tilt the balls are still 2.6 mm above the pin tops when the plate first meets a
chamfer, so the lead-in acts before any ball touches a pin [I]. A cone cannot do it here [A] (section 1).

### PRS-DCK-R07 One standard for 4 tools ≤ 250 g — meets (I)
One geometry: ICD-02 coupling, 56 × 56 × ≥ 6 mm ball plate, N52 Ø12 × 2 target at C, 12-pad field at rel (−18, −3),
flat ≥ 0.8 µm Ra boss areas at U1/U2, 20-pad field (probe only) protruding 1.2 mm at rel (12, −12), lower body through
the 18 mm opening. Every check in [D] uses 250 g for the non-T1S tools.

### PRS-DCK-R08 Position and adjustment — meets (I, T)
C at (0, −60), ball plane at H_w + 40, Fd rotated 180°, opening 18 mm ≥ 16 [A, CAD]. Adjustment at commissioning, with
PRS-T1S as the reference tool and its touch mark (T1S-R14) as the gauge: X and Z ±1 mm by the Ø8 clearance holes for
M6, Y by shims between the end blocks and the column faces; then 2 × Ø4 dowels are match-reamed (C-DWL4). Re-mount on
the dowels: H7/h6 at Ø4 gives ≤ 20 µm clearance (ICD-04 4.3 numbers); ≤ 10 µm is reached by the same bias procedure
as PRS-MFR-R05 (push −X/−Y before torquing), verified by 5 re-mounts (T). OA in Fd: (0, −60, −40). Nozzle axis
proposal: 22 mm from OA toward −Y, i.e. rel (0, +38) (Q8).

### PRS-DCK-R09 Envelopes — meets (I) [CAD]
(a) zero intersection with the PRS-T1S column and lower body, the objective barrel, and the seated balls and plates;
the opening corner is 9.6 mm outside the barrel [A]. (b) bar underside z 22.7, paddle corridor |x| ≤ 60, z ≤ 20.7: zero
intersection. (c) nothing above the tool plate; the Ø64 changer corridor above C clears the PRS-OPT envelope (y = −23)
by 5.0 mm [A], if the ARM-ATC master is ≤ Ø60 (Q2).

### PRS-DCK-R10 Thermal ≤ 0.2 µm/°C — meets (A)
Y: column (−50.8 mm), bar (−9.2 mm) and tool (+60 mm) are all 6061: −1.199 − 0.217 + 1.416 = **0.000 µm/°C**. X:
symmetric. A 0.5 °C dock-to-tool gradient gives 0.71 µm, which the WP check removes. Z: −0.47 µm/°C, taken up by
touchdown / the force loop [K]. Condition for PRS-MFR: the column Y datum stays on Y = 0 (ICD-08 8.6).

### PRS-DCK-R11 Stiffness — meets (A, T)
0.5 N vertical at the WP [L]: coupling tilt 0.300 µm vertical / 0.200 µm lateral, coupling translation 0.017, bar
bending 0.063, arm torsion 0.127 / 0.056 → **0.51 µm vertical, 0.26 µm lateral** (≤ 0.6 / 0.3). The coupling term
dominates: it comes from the WP being 60 mm outside the ball circle. For the scribe at 20 mN the lateral share is
0.010 µm. T: dead weight on the docked T1S, WP read in the camera.

### PRS-DCK-R12 Utility ports — meets by design (T)
Effective seal Ø2.78 ≤ 3 (AS568-001 OD); compression 0.83 N per port (Gent modulus for 50A, 15 % squeeze; estimate,
measured in 04-build), 1.66 N ≤ 2 N; 4 bar gives 2.43 N lift on U2, inside the R03 budget; vacuum adds 0.42 N hold
[J]. The boss stops 0.30 mm short of the tool so the seal never carries the tool (DR-02). Leak test as ICD-02 3.

### PRS-DCK-R13 Wiring — meets by design (T)
DCK-PCB-12 brings the 12 lines to a shielded 12-core cable; the harness splits at the IOB end per ICD-02 2.4 board
routing (scribe SIG1/SIG2 → MCB-A J5 with the v4 label swap, MCORE-97; θ motor + MT6835 → MCB-B; ID → IOB ADC with the
10 kΩ pull-up; +24 V / +5 V through IOB high-side switches enabled on SEATED). DCK-PCB-20 → guarded ribbon → TMB relay
matrix. DCK-PCB-HAL → IOB I²C. The dock is fixed, so its cables are static; DR-12 applies to the arm side only.

### PRS-DCK-R14 Mass ≤ 500 g — meets (I)
417 g including a 25 g allowance for screws, shims, O-rings and fittings [CAD].

### PRS-DCK-R15 Dock state — meets by design (T)
IOB publishes EMPTY / SEATED / NOT SEATED from the Hall [G] plus the ID voltage (ICD-02 2.7). SW-ORC rules (interface,
section 4): (1) start a PRS wafer hand-off only on EMPTY with ID = open (owner decision 30); (2) during docking, the arm
descends latched at ≤ 2 mm/s over the last 2 mm, unlatches only on SEATED, and aborts on NOT SEATED after 1 s;
(3) tool rails on only on SEATED; (4) run the WP check after every docking.

## 4. Interfaces and requests to other units

| To | Item | Route |
|---|---|---|
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) ICD-02 | 12-pin baseline text (still 8-pin in 2.4); preload 25.6 ± 1.5 N with spring forces subtracted; magnet target on tools; standard 56 × 56 ball plate and lead-in; pad/boss/20-pin positions; Fd rotated 180°; OA in Fd; nozzle offset direction −Y | Plane intake (this PR) |
| PGM-REQ ICD-08 8.7 / 8.9-4 and PRS-MFR ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) | dock bar on the column front faces (2 × M6 per column at z = H_w + 18 / + 30, x = ±117.7) replaces the tie-plate pattern; dock approach corridor (Ø64 above C up to H_w + 250) free of bridge parts | Plane intake (this PR), Q1 |
| PRS-T1S ([MCORE-28](https://plane.raybello.com/voltpak/browse/MCORE-28/)) | (1) pad PCB moves from rel (0, −20), which is on ball 1, to rel (−18, −3); (2) Ø12 × 2 steel target → N52 Ø12 × 2, S face down; (3) flat areas at rel (21, −3) and (21, −11) for the seals | Plane intake (this PR), Q7 |
| ARM-ATC ([MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/)) / ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | master ≤ Ø60 inside the corridor; latched descent ≤ 2 mm/s; unlatch on SEATED; release ≤ 24.4 N straight or 3° rock; arm must pull 25 N at the dock pose | Q2, Q6 |
| ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)) | paddle neck ≤ H_w + 20.7 for y −100…−25 | ICD-03 note |
| PRS-T2P ([MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/)) | needle force (0.10 N assumed) sets the tipping margin 3.0 | Q9 |
| PRS-T3D / PRS-T4N ([MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/), [MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/)) | lower body ≤ 16 mm wide through the opening; nozzle at OA − 22 mm in Y | Q8 |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) / ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | dock state machine (R15); rail switches; Hall on I²C | note |

## 5. Fabrication routes
* DCK-BAR and DCK-CUP: Carvera, 6061 (metrology loop, DR-01; fits 300 × 200 × 130). Two setups with Ø4 re-registration
  holes plus a vise setup for the end-block holes (DR-08). Groove ends and pockets use a 1/8 in tool (r 1.6).
* Three small PCBs: JLCPCB, ordered with the PRS-T1S boards (one shipment, China order by 2027-01-20, R11).
* COTS: pins, magnet, spring-pin strips, TMAG5273A2, O-rings, fittings, screws, shims, dowels, force gauge.
  No print parts: nothing here may be printed (metrology loop, DR-01).

## 6. Bill of materials
`bom.csv`: 2 milled parts, 3 PCBs, 13 COTS lines. Prices come with the 04-build order drafts (status `draft`).

## 7. Verification approach (for 05)
R01, R07, R09, R14 I; R02 T (100 arm swaps of PRS-T1S, WP in the camera); R03 T (force gauge: pull at the set point and
release, 10 pulls per tool); R04 T (resistance per pin through 100 dockings, cycle count from the datasheet); R05 T
(shim 50 µm under one ball, 1 mm block under one ball, empty); R06 T (arm releases at ±1.5 mm / ±2° offsets); R08 T
(5 re-mounts); R10 A; R11 A + T (dead weight); R12 T (leak decay, seal force on the gauge); R13, R15 T (bench with IOB).

## 8. Open questions (Project Manager), with recommendations
| # | Question | Recommendation |
|---|---|---|
| Q1 | ICD-08 8.7 puts the dock under a downward bridge face in front of the axis, which would sit over the tool and block the arm changer. | Mount the dock as a bar on the column front faces (this design); PGM-REQ updates ICD-08 8.7 and PRS-MFR keeps the Ø64 corridor above C free when it re-designs the raised bridge. |
| Q2 | The changer corridor clears the PRS-OPT envelope by only 5.0 mm with a Ø60 master. | Cap the ARM-ATC master at Ø60 in the bottom 40 mm (ICD-04); keep the dock at y −60 (moving it would re-open the accepted PRS-T1S design). |
| Q3 | ICD-02 says 20 ± 2 N with a steel target. The budget needs 23.4–27.75 N once spring and seal forces are counted. | Set 25.6 ± 1.5 N, subtract constant spring forces (no ADR: R03 target unchanged); tool targets become N52 Ø12 × 2 discs. |
| Q4 | R05: the Hall alone cannot see a 50 µm mis-seat (0.12 mT vs 0.9 mT threshold). | Accept Hall (empty / seated / gross) + the mandatory WP check (≥ 7.5 µm caught) as meeting R05; no ADR. |
| Q5 | R06 says "lead-in cone"; a cone cannot reach the balls. | Accept plate-edge lead-in posts and the standard 56 × 56 ball plate in ICD-02. |
| Q6 | The arm must pull up to 24.4 N straight up at the dock (B601-DM rated payload 1.5 kg ≈ 14.7 N, static pull at that pose unknown). | ARM-INT checks the joint torques at the dock pose; use the 3° rock (22.9 N) by default. If the arm cannot do it, PRS-DCK adds a lever release on the dock in 04-build (no requirement change). |
| Q7 | PRS-T1S (in build) needs 3 small changes: pad PCB position, magnet target, seal flats. | Do them in PRS-T1S 04-build via the intake item; no re-review. |
| Q8 | Nozzle offset direction (ICD-02 2.6 TBD). | Toward −Y (the dock side): nozzle at (0, −22); placement field 28 mm in Y, 50 mm in X. Tool lower bodies ≤ 16 mm wide through the dock. |
| Q9 | Probe tipping margin is 3.0 at the assumed 0.10 N per needle. | Keep; PRS-T2P measures the needle force (ICD-02 02-4) before its design gate. |

## 9. Risks found in design
* Contamination on a contact (1.2 µm per 0.5 µm particle): clean SOP, ISO 7 zone, WP check.
* Dropping the tool onto the pins brinells them (5.5 GPa): enforced by the unlatch-on-SEATED rule; spare pins in the BOM.
* Arm pull capacity (Q6). Spring-pin force not yet from a datasheet (≤ 0.30 N spec). Seal force is an estimate.
* 0.25 mm air gap over the magnet cup: debris on the cup top changes the pull and the Hall reading; a taller dock
  magnet (Ø12.7 × 9.5) would allow a larger gap if needed.
* The bridge (PRS-MFR) is being re-designed for the raised height; the column face position (y −50.8) and bolt heights
  are proposals until then.
