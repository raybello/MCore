# ICD-01 · Station ↔ deck

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Deck: FRM-BAS (MCORE-46). Stations: every station unit (PRS, ARM, WIO, CTS, WET, CUR, FDR, RCK) |
| Satisfies | SYS-001, SYS-021, DR-02, DR-03, DR-09; PRS-MFR-R07; FRM-BAS-R01…R03, R05, R06; ARM-INT-R01 |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` section C1 |

"TBD-XXX" means the value depends on that unit's design. That unit fills it in, in a PR against PGM-REQ.
"UNVERIFIED" means the value is not yet backed by a source or a measurement. The line says what would verify it.

## 1. Definition

### 1.1 Deck coordinate system and datum
* Origin **D0** = the front-left top corner of deck plate 1. **+X** runs right, **+Y** runs to the back, **+Z** is up, normal to the deck top surface (plan.md 3.1).
* The deck is 2 plates of 6.35 mm 6061, each 500 × 850 mm (FRM-BAS-R02). Plate 1 covers x 0–500 and plate 2 covers x 500–1000. The total is 1000 × 850 mm.
* Datum features on plate 1: **A** = deck top surface; **B** = front edge (y = 0); **C** = left edge (x = 0). Plate 2 is registered to plate 1 by 2 × Ø6 dowels across the joint. Their position is TBD-FRM-BAS.
* Deck flatness after levelling: ≤ 0.3 mm over the full deck (FRM-BAS-R03).

### 1.2 Mounting grid
| Item | Value | Source |
|---|---|---|
| Thread | M6 × 1.0 | FRM-BAS-R02, DR-09 |
| Pitch | 25.0 mm in X and Y | FRM-BAS-R02 |
| First hole | (12.5, 12.5) mm from D0 | this ICD. Gives 12.5 mm edge distance on every plate edge, including the plate joint at x = 500 (C1) |
| Grid extent | x = 12.5 … 987.5 (40 columns), y = 12.5 … 837.5 (34 rows), 1360 positions | C1 |
| Positional tolerance | ±0.2 mm to D0 (SendCutSend laser/waterjet; UNVERIFIED: confirm the quoted tolerance on the order) | TBD-FRM-BAS |
| Thread form | Tapped M6 in 6.35 mm 6061 gives only 1.06 × d engagement (C1). **Recommended:** M6 clearance Ø6.6 + captive/press nut underneath, or steel thread inserts at the station positions actually used. FRM-BAS-R02 already allows captive nuts. | TBD-FRM-BAS |
| Hole positions over frame members | Grid positions that fall on a 4040 cross member are blind or omitted. The list is TBD-FRM-BAS. | TBD-FRM-BAS |

Grid index notation: **G(i, j)** is the hole at x = 12.5 + 25·i, y = 12.5 + 25·j (i = 0…39, j = 0…33).

### 1.3 Station zones (top view, from plan.md 3.1)

```
 y=850 ┌──────────────────────────┬──────────────────┬────────────────────────────┐
       │ WET   x 0–330, y 550–850 │ CTS  x 330–620   │ PRS  x 620–1000            │
       │ (sub-enclosure, -ΔP;     │      y 650–850   │      y 300–850             │
 y=650 │  arm-side wall x ≤ 285,  ├──────────────────┤   optical axis (790, 640)  │
 y=550 ├──≤ 400 high)┬────────────┘  (open: arm     │   ⊕                        │
       │ CUR         │                  corridor)    │                            │
       │ x 0–260     │                               │                            │
 y=435 │ y 338–550   ├──┐            ┐ ARM base      │                            │
 y=338 │ (+ x 0–155  │  └─RCK────────┤ (480, 400)    │                            │
 y=300 ├─ y 300–338)─┤ x 155–395     │ keep-out      ├────────────────────────────┤
       │             │ y 185–435     │ r 100 (§1.5)  │ FDR  x 620–1000, y 0–300   │
 y=185 │             └───────────────┘               │                            │
 y=150 ├───────────────────┐                         │                            │
       │ WIO x 0–330       │                         │                            │
       │     y 0–150       │                         │                            │
 y=0   └───────────────────┴─────────────────────────┴────────────────────────────┘
      x=0                                                                   x=1000
```
Layout image (bench frame, before/after the v1.2 rows 17–19 change): `00-program/requirements/img/cell_layout_arm_decisions_diff.png`.
Before/after the v1.2 rows 33–37 changes (rack corner to CUR, slots 4/5, WET wall x ≤ 285, M2 station designs):
`00-program/requirements/img/cell_catchup2_diff.png`.

| Zone | x (mm) | y (mm) | Feet type (§1.4) | Mass budget (kg) | Height above deck (mm) |
|---|---|---|---|---|---|
| PRS (optical axis at deck **(790, 640)**, §1.4) | 620–1000 | 300–850 | K (kinematic, PRS-MFR-R07) | PRS-MFR unit ≤ 30 (PRS-MFR-R07, owner decision 23); **loaded station ≤ 35** (PRS-MFR + CXY + FST + CHK + OPT + DCK + docked tool; under the FRM-BAS C4b limit of 35.1; PRS-MFR design rev. B: 34.74) | ≤ 720 (PRS-OPT camera top + cable bend, 719 in PRS-MFR rev. B; bridge plate top ≤ 563) |
| ARM riser | centre (480, 400) | | R (rigid, ARM-INT-R01) | arm ≈ 4.7 (UNVERIFIED: B601-DM product page) + riser ≤ 0.8 (ADR-0017 cap), TBD-ARM-INT | riser TBD-ARM-INT |
| WET | 0–330 (arm-side wall at **x ≤ 285**, shutter mechanism x 285–304 and ≤ 312 above the deck; WET-EXH-R07) | 550–850 | P | WET-EXH ≤ 7 (ADR-0017 cap; design 6.13) + WET-BNC ≤ 5, TBD-WET-BNC (zone ≤ 12) | ≤ 400 inside the sub-enclosure; the sub-enclosure's **arm-side wall ≤ 400** above the deck (WET-EXH-R07) |
| CTS | **440–620 (front strip, §1.7, in effect)**; spin coater only, spindle axis and hand-off at **(528, 140)**, turned −90° (was 330–620 / 650–850 at (535, 728)) | **30–330** | P | ≤ **5** (was 8 with the bake hotplate; ADR-0021 H6); CTS-SPN design 2.97 | ≤ 200 |
| CUR (the cell's one hotplate: soft bake + cure, ADR-0021) | **0–260 for y 338–550**, plus x 0–155 for y 300–338 (the RCK corner x 155–260, y 338–435 goes to CUR, CUR-HOT design Q1) | 300–550 | P | ≤ 5; CUR-HOT design 3.27 | ≤ **180** (was 150; CUR-HOT design Q2: seat at z 160 for the arm, closed height 173 mm at the actuator top; the lid opens to 321 mm only while the arm serves CUR, CUR-HOT design §3) |
| RCK | **155–395**, less the corner x < 260, y > 338 (to CUR) | **185–435** | P | ≤ 4, TBD-ARM-RCK | cradles **≤ 120**; ICD-04 plate tops of the parked tools at z 200 |
| WIO | 0–330 | 0–150 | P | ≤ 5, TBD-WIO-CAS | ≤ 200 (the prealigner at x 215–315 stands ≤ 260 mm high at the east end of the zone) |
| FDR | 620–1000 | 0–300 | P | ≤ 6, TBD-FDR-TAP | ≤ 150 |
| Cell total | | | | ≤ 170 (SYS-024, owner decision 34, ADR-0017; was 130; FRM-BAS-R04 feet rated for it). Deck plates alone are 13.8 kg (FRM-BAS C3) | ≤ 1100 above bench (SYS-001) |

**Arm integration decisions (Project Manager under owner delegation on the ARM-INT design questions, PR #34,
[MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT), design.md 3 and 10):**
* **PRS optical axis at deck (790, 640)** (Q2). It is the lowest-J5 position that keeps the ICD-03 +Y paddle entry
  within the B601-DM wrist range while the PRS-MFR tray and seats stay in the PRS zone. With the type K puck
  positions of §1.4 the pucks sit at deck (660, 520) cone, (920, 520) vee and (790, 780) flat. The ICD-08 station
  frame origin is this point on the granite top (bench z 289.18, `00-program/layout/placements.yaml` frame `PRS`).
* **RCK zone x 155–395, y 185–435** (Q3), replacing x 0–250, y 150–300, where the arm could not serve 6 cradles (wall,
  cassette and the J1 front gap). 6 cradles at ≥ 80 mm pitch, ≤ 120 mm high, ICD-04 plate tops at z 200 above the
  deck; slot plate centres from the ARM-INT pose study: (195, 305), (275, 305), (355, 305), (325, 225), (245, 385),
  (325, 395). The zone takes part of the arm corridor (§1.5) and stays outside the r 100 arm-base keep-out.
  **Amended 2026-12-14 (CUR-HOT design review Q1, PR #53, [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)):** the corner x < 260, y > 338 goes to CUR (the
  hotplate at (140, 458)); slot 4 (325, 225) → **(355, 225)** and slot 5 (245, 385) → **(275, 225)**. Slots now:
  1 (195, 305), 2 (275, 305), 3 (355, 305), 4 (355, 225), 5 (275, 225), all at ≥ 80 mm pitch and passing
  the ARM-INT end-point check (CUR-HOT `cur_arm_check_output.txt`). Open item 01-6 is closed.
  **Amended 2026-12-14 (owner decision, ARM-RCK, [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)):** 5 tools, the spare tool is removed: slot 6 (325, 395) is
  dropped. The ARM-RCK design proposes new slot positions and plate heights (design Q1, Q2).
  **Amended 2026-12-15 (ARM-RCK PR #78, [MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/)):** slot positions are updated to the ARM-RCK as-designed values: 1 (195, 305), 2 (275, 305), 3 (355, 305), 4 (355, 225), 5 (275, 225); slot plate tops at deck z 189 (tool seat z 189, z 200 is the ICD-04 plate top). ICD-01 §1.5 open corridor exception records the fork-cradle position.
* **WIO prealigner at x 215–315 ([MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/), 2026-12-15):** the arm corridor rule (≤ 50 mm in the x 250–620 open region) does not apply to the x 250–330 band where the WIO zone extends, since the prealigner's 260 mm height is an allowed exception by its zone entry. The WIO zone runs to y ≤ 185 for x ≤ 200 mm.
* **WET arm-side wall at x ≤ 300 and ≤ 400 mm** above the deck for y 550–850 (Q4), so the elbow clears it when the arm
  serves CTS and WET. Allocation to WET-EXH (WET-EXH-R07). The paddle opening (ICD-07 §7.4) is in that wall.
  **Tightened 2026-12-14 to x ≤ 285** (Project Manager option (a) on the WET-EXH design, PR #50,
  [MCORE-156](https://plane.raybello.com/voltpak/browse/MCORE-156/)): the shutter mechanism sits at x 285–304, y 557–786, ≤ 312 mm above the deck, inside
  the WET zone. The CTS-SPN retreat passes 24.9 mm from the wall and 21.3 mm from the mechanism (rule ≥ 20; WET-EXH
  calc M). The WET spin-etch hand-off moves from (210, 690) to **(195, 690)** (ICD-03 §3.4) so the WET-BNC bowl
  stays Ø ≤ 157.
* **One hotplate** (owner decision 38, ARM-INT Q5, ADR-0021): CUR-HOT does the soft bake and the cure, CTS-HOT is
  dropped. The CTS zone holds the spin coater only and its budget drops 8 → 5 kg. Open item 01-5 is closed.

The mass budgets for WET, CTS, CUR, RCK, WIO and FDR are **allocations proposed here**, not derived. Each
owner confirms or changes its value in 02-design. The sum must stay inside SYS-024 together with
the frame, enclosure, arm and under-deck equipment. The cell roll-up is
`00-program/requirements/calcs/mass_rollup.md` (**154.1–162.0 kg** vs 170 kg on 2026-12-14 with the ELC-PWR, FRM-ENC (26.0 kg allocation), CTS-SPN, CUR-HOT and WET-EXH designs; 144.9–160.0 kg after ADR-0021; gap G-19 closed) and the
reduction study behind the 170 kg cap is `00-program/requirements/calcs/mass_reduction_study.md`. These budgets carry
about 30 kg of the roll-up and the margin is **8.0 kg** (10.0 kg after ADR-0021; ELC-PWR + 5.5 kg and FRM-ENC + 2.2 kg since, station designs − 4.6 kg), so a station that exceeds its budget needs a PGM-REQ change. The heights are also proposals; they keep station tops
under the arm's free-space level. The heights depend on ARM-INT-R02 (≥ 20 mm link clearance) and on the
taught corridors, TBD-ARM-INT.

### 1.4 Station feet and fixing
DR-02 requires an exactly constrained station ↔ deck interface. SYS-021 allows ≤ 4 bolts.

**Type P — pin-and-slot (all stations except PRS and the arm):**
```
   station base plate (underside view)            section A-A
   ┌──────────────────────────────┐
   │ ◎ L1 (Ø8 H7 hole)    ○ B    │             base plate
   │                              │          ─────┬───────────┬─────
   │   ▢ pad    ▢ pad    ▢ pad   │               │ Ø8 H7     │   ← 3 contact pads,
   │                              │               │           │     1.0 mm proud, define Z
   │ ○ B                ⊂⊃ L2    │          ═════╪═══════════╪═════ deck
   │                (Ø8 H7 slot, │               ▼ locating pin (M6 thread, Ø8 g6 head)
   └──────── long axis → L1) ────┘
   L1/L2 on two grid holes; B = up to 4 x M6 clamp bolts on grid holes
```
* **Z:** 3 contact pads, ≥ Ø12 mm, 1.0 mm proud of the base plate, finish-milled coplanar within 0.05 mm.
* **X/Y:** locating pin **L1** in an Ø8 H7 hole, and locating pin **L2** in an Ø8 H7 slot whose long axis points at L1. L1 and L2 are on grid holes at least 150 mm apart. Locating pins are COTS M6-threaded pins with an Ø8 g6 head (part number TBD-FRM-BAS; UNVERIFIED: catalogue tolerance).
* **Location repeatability:** H7/g6 at Ø8 leaves 5–29 µm diametral clearance (C1, ISO 286-2). This is far inside the ±1.5 mm arm capture of DR-03. Taught arm poses therefore survive a station swap (ARM-INT-R04).
* **Clamp:** ≤ 4 × M6 SHCS, A2 or 12.9 (DR-09), into grid holes. Torque TBD-FRM-BAS (depends on the thread form in §1.2).
* **Swap time:** unplug 1 power/data connector and 1 utility block (ICD-07), remove ≤ 4 bolts, lift. Target ≤ 30 min including re-verification of the hand-off pose (SYS-021).

**Type K — kinematic (PRS, PRS-MFR-R07):** 3 balls under the granite carrier on a cone, a vee and a flat.
The three deck pucks are each fixed by one M6 into the grid, and gravity preloads the ≈ 35 kg loaded station.
Balls Ø12.7 mm; pucks at (−130, −120) cone, (+130, −120) vee, (0, +140) flat from the optical axis (PRS-MFR design rev. B). The positions must be symmetric about the optical axis
(PRS-MFR-R06). Lateral retention against a bump is 3 × M6 hold-down bolts through oversized holes with
spring washers. They must not over-constrain the coupling. The spring rate is TBD-PRS-MFR.

**Type R — rigid (ARM riser, ARM-INT-R01, FRM-BAS-R06):** the riser bolts through the deck into the
pedestal tied to the frame. The bolt pattern is TBD-ARM-INT and is not limited to 4 bolts (the arm is not swappable).

### 1.5 Keep-outs
* **Arm base:** no station hardware within a 100 mm radius of (480, 400). The volume above every station hand-off point down to its approach height (ICD-03 §3.4) stays clear for the arm.
* **Arm corridor:** the open region x 250–620, y 0–650 (outside the arm base keep-out) holds nothing taller than 50 mm above the deck except the riser and the **ARM-RCK cradles in the RCK zone (≤ 120 mm, §1.3)**. The figure of 50 mm is a proposal, TBD-ARM-INT.
* **Wet sub-enclosure wall:** WET zone boundary. Only the access opening on the arm side (ICD-07 §7.4) passes through it.
* **Enclosure walls:** stations stay ≥ 30 mm inside the enclosure inner faces (matches ARM-INT-R02 link clearance; inner faces x 30 / 970, y 30 / 820, ICD-10 §10.1). Approved deviations (2026-12-14):
  * **CTS-SPN:** bowl 5 mm from the back inner face (a Ø154 bowl cannot keep 30 mm in the 200 mm deep zone with the 40 mm band; CTS-SPN design review Q3, PR #51, [MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/)).
  * **CUR-HOT:** housing ≥ 4 mm from the left inner face (10 mm housing, 5 mm actuator in the design); valid because the housing outer surface stays ≤ 50 °C (30 °C at a 200 °C plate, CUR-HOT-R08; CUR-HOT design review Q2, PR #53, [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)).
  Approved deviations (owner item 25, 2026-12-16, ADR-0023; **in effect** with the layout-E placement, §1.7, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)):
  * **CTS-SPN front:** base plate **28.0 mm** from the front door inner face (y 30), behind front door R. The owner
    accepted it on two conditions, proven in the CTS-SPN layout study §11 ([MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)):
    * **(a) No dispense with a front door open.** The hardware chain is complete. Opening a front door trips SF-02,
      which drops MAIN and with it WET PERMIT (SF-02 and SF-14 force WET PERMIT off). K3/K4 then open and the WET
      valve rail loses power. V9 (resist) and V10 (EBR) sit on that rail and are 3/2 exhausting valves, so the
      reservoirs vent. They are also in series with the CTS lid switch (SF-04). Sources: SAF-HAZ
      `02-design/interlocks.md` SF-02, SF-04, SF-14; ICD-09 power diagram; ICD-07 §7.5; CTS-SPN BOM CTS-V09.
      The SW-ORC `coat` precondition does not yet require WET PERMIT and airflow: **gap filed as
      [MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/)** (silent no-dispense, not a hazard).
    * **(b) Solvent capture holds beside the door.** Bowl-gap inflow with the lid closed is ≥ 2.45 m/s (worst case)
      against the 0.4 m/s criterion, a **6.1×** margin, and vapour stays ≤ 20.8 % LEL at 3× the evaporation rate
      against 25 %. The worst case is: branch suction 20 Pa, orifice not re-trimmed for the extra 0.7 m of hose,
      WET-EXH at its 100 m³/h trip. Nominal is 4.5 m/s and 11.3 % LEL. With the door open, the FFU air leaves
      through it at 0.03–0.08 m/s, 57× below the gap inflow (`00-program/layout/calcs/cts_spn_study/door_conditions.py`;
      CTS-SPN calcs G2, G6, G7; WET-EXH calcs C2, D2). The coater branch is not yet in the WET-EXH calcs: **gap
      filed as [MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/)** (tie-in suction, orifice sizing,
      commissioning anemometer check).
  * **CTS-SPN chemistry tray in the arm-base keep-out:** **82 mm** from the arm axis (480, 400), against a 100 mm
    keep-out. Conditions:
    * the tray parts stay ≤ 112 mm above the deck (reservoir tops) and 32 mm in plan from the riser bottom plate P02;
    * the SW-ORC twin checks the coater as a station body on every path (the arm passes it at ≥ 25.0 mm on the CTS
      hand-off, rule 20).
  The arm keeps its own ≥ 30 mm to the enclosure faces (ARM-INT-R02); these deviations are station-to-wall only.
* **Heat:** no printed part within 30 mm of a > 60 °C surface (DR-06). The CUR hotplate faces (the only hotplate, ADR-0021) are ≥ 30 mm from any neighbouring printed station part.
* **Named zone exceptions** (ARM-RCK / SW-ORC design, 2026-12-15, [MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/)):
  | Exception | Position (deck xy, mm) | Yaw | Height above deck | CTS clearance | WET clearance | Riser clearance | Record |
  |---|---|---|---|---|---|---|---|
  | Fork cradle (ARM-RCK slot 5; ARM-RCK PR #78) | (720, 410) | −120° | z 200 (plate top) | 28.0 mm | 45.0 mm | 69.8 mm | The fork cradle sits in the PRS zone because all five RCK-zone positions were checked by ARM-INT and the PRS zone corner cleared the CTS/WET wrist corridors with these margins (SW-ORC TV-1 twin). SW-ORC refuses any path that violates the margins above. |
* **Named exception: ARM-INT park cradle** (MCORE-240 Step 0 option A′, owner choice 2026-12-19;
  [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT),
  [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC); ADR-0023, ADR-0025 Phase 3 Step 0).
  **Why.** The arm parks resting on two padded vees at a fixed park pose (ARM-INT design §6.2, owner direction
  2026-12-15). The cradle was placed (PR #84) while the front strip was still free; layout E (ADR-0023, §1.7) then gave
  that strip to the coater. The seats cannot move without a new park pose, and the vees lie over the CTS zone and the
  FDR zone corner. So the support stands outside both zones on one column and carries the two heads on cantilevers
  **above the zone height caps**. Envelope (deck frame, mm; CAD export `ARM-INT.step`, cell check of 2026-12-19):
  | Part group | x | y | z above deck | Where it lies | Rule it is excepted from |
  |---|---|---|---|---|---|
  | P07 base plate + C14 shim rings (deck grid G(25,12) pin, G(23,13) and G(24,15) M6 bolts) | 580–644.5 | 305.5–394 | 0–10.5 | arm corridor, a strip of the CTS zone (x 580–620, y 306–330), the free corner x > 620 | CTS zone (strip at deck level only, ≥ 3.0 mm from every CTS-SPN part; worst case ≥ 1.29 mm, ARM-INT `calcs/cradle_stackup.py`) |
  | C12 column (1 × 1/8 in tube) + C13 tie-rod, axis (618, 346) | 605.3–630.7 | 333.3–358.7 | 8.5–352.8 | arm corridor (x ≤ 620) and the free corner (x > 620), outside the CTS zone (y > 330) | arm corridor height (≤ 50 mm) |
  | P11 cantilever + C15 spigot + P09 head (link6) | 582.8–646.9 | 159.2–364.5 | 288.9–361.0 | over the CTS zone (cap 210) and the FDR zone (cap 150) | none in plan; ≥ 78.9 mm above the CTS cap and ≥ 138.9 mm above the FDR cap |
  | P10 cantilever + C15 post + P08 head (link3) | 538.6–636.5 | 244.9–364.5 | 319.8–427.0 | over the CTS zone and the arm corridor | arm corridor height; ≥ 109.8 mm above the CTS cap |
  | **Whole cradle** | **538.6–646.9** | **159.2–394.0** | **0–427.0** | | |

  Conditions: no other unit places anything in this envelope; the arm-base keep-out (r 100 about (480, 400)) is kept
  (P07 corner 100.2 mm, the nearest cradle point); the SW-ORC twin carries every cradle part as a structure body
  (ARM rule 10 mm, the designed fit at the seats) and refuses any path that breaks it. Cross-checks on the exports
  (ARM-INT design §6.2): 0 mm³ overlap with every unit, CTS-SPN lid at 0–55 mm stroke included; nearest CTS-SPN
  3.0 mm (M10 tray / P07), FDR-TRY 10.5 mm (TRY-PLT / C14), fork racked in RCK slot 5 20.1 mm, RCK slot 5 plate
  24.4 mm, FRM-BAS arm pedestal 15 mm (P07 x ≥ 580, pedestal plate x ≤ 565); every tool
  carried at the rack ≥ 19.2 mm (rule 10).
  **FDR (nothing of FDR in the envelope).** Over the FDR zone the cradle starts at deck z 288.9 (P11 underside). The
  FDR parts under it are FDR-TRY only: `TRY-PLT` x 625–800, y 165–295, z 0–12 and the tray inserts up to z 13.1
  (FDR-TRY export); the holder is 15.45 mm tall
  (`stations/feeder-station/units/die-tray-holder/02-design/design.md` line 75), 273 mm below the cradle. FDR-TAP
  (`tape-feeders/02-design/design.md` line 77, 97.0 mm tall) and FDR-UPC (`up-camera/02-design/design.md` line 62,
  98.15 mm) are ≥ 155 mm away in plan. The FDR arm targets (FDR-TRY R06 `die-tray-holder/02-design/design.md`
  line 83, FDR-TAP line 86, FDR-UPC line 71) keep ≥ 15.6 mm above the 10 mm rule to the column, the cantilevers and
  the post in the SW-ORC twin; the P08 head itself is unchanged from PR #84 (FDR-TRY bay 3 FL target 4.2 mm from it on
  main and now, a finding on the park location, not on this exception).
  **PRS.** The PRS zone is x 0–385, y 470–850 since §1.8 (ADR-0024); the cradle is ≥ 153 mm from it in x. Nothing of
  PRS is in or near the envelope.

### 1.6 Services entry per station
* Each station gets **one** pass-through slot in the deck for its power/data harness and its utility tubing, 60 × 25 mm with a grommet. The default position is the station's rear-left corner. Exact positions are TBD-FRM-BAS and must avoid grid holes in use.
* **CTS second pass-through:** Ø40 at bench **(515, 778)** next to the CTS harness slot, for the coater solvent exhaust branch into WET-EXH (ICD-07 §7.4; CTS-SPN design §6, review Q4, PR #51). Sealed with a grommet around the hose (ICD-10 §10.3). FRM-BAS cuts it.
* **WET:** the drain/supply lines pass through the WET pass-through at (150, 575) into the under-deck chemical cabinet (WET-EXH design §6).
* Connector type and pin-out of the station power/data connector: ICD-07 §7.3.

### 1.7 IN EFFECT: CTS-SPN front-strip layout (ADR-0023, owner item 25, 2026-12-16, [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/))
> **Status: in effect** since the placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/), branch `MCORE-38-layout-e`): placements.yaml, the CTS-SPN and
> ARM-RCK placements and the ARM-RCK export, the re-taught CTS and RCK slot 3 hand-offs, the SW-ORC allowances removed
> and the ARM-WEE fork in the twin (F3 option a: 11.2 mm to the raised lid, rule 10). Accepted by the owner (layout E
> and both deviations) on 2026-12-16. Where §1.3–1.6 still give the old CTS or slot 3 numbers, this section rules.

* **CTS zone** moves from x 330–620, y 650–850 to the **front strip x 440–620, y 30–330**. The spin coater is turned
  −90° about its spindle with the spindle and hand-off at **(528, 140)**. Its L1, L2 and 3 clamp holes land on rev B
  grid holes (512.5, 287.5), (512.5, 87.5), (462.5, 212.5), (462.5, 62.5), (587.5, 62.5). Zone height **≤ 210 mm**
  above the deck (lid raised 200 mm today, 205 mm with a 60 mm stroke); mass budget unchanged (≤ 5 kg). The arm
  corridor rule (§1.5, ≤ 50 mm in x 250–620, y 0–650) no longer covers this strip.
* **RCK zone:** ARM-RCK base plate C (slot 3 + accessory block, 175 × 124 mm) leaves the RCK zone and moves +125 x,
  +475 y onto the grid in the former CTS zone: plate x 441–615, y 665–789; **slot 3 at (485, 675)**, plate top
  deck z 120 as today; accessory block at x 539–611, y 724–746. Slots 1, 2, 4 and the slot-5 fork cradle
  (§1.5 exception) are unchanged. The rest of the former CTS zone (x 330–440, y 650–850) is free.
* **Accepted deviations** (recorded in §1.5 with the conditions the owner set):
  | Deviation | Value | Rule | Why it is acceptable |
  |---|---|---|---|
  | CTS-SPN base plate to the front door inner face (y 30) | 28.0 mm | ≥ 30 (stations) | as the existing back-face deviation; the arm keeps its own 30 mm (50.4 mm on the CTS paths) |
  | CTS-SPN chemistry tray to the arm axis (480, 400) | 82 mm | ≥ 100 keep-out | low part (reservoir tops ≤ 112 mm above the deck), 32 mm from the riser bottom plate in plan; checked as a station body by the SW-ORC twin on every path |
* **§1.6 services:** CTS harness slot **(400, 675) → (400, 150)** (40 mm to the nearest member, FRM-BAS-R09); CTS
  Ø40 exhaust pass-through **(515, 778) → (578, 160)** (18 mm to the x 500 member), hole-sawn at CTS install.

### 1.8 IN EFFECT: WET/CUR ↔ PRS corner swap (ADR-0024, owner request 2026-12-17, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/))
> **Status: in effect** ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/), ADR-0024). Where §1.3–1.7 still list left-side WET/CUR or right-side PRS coordinates, this section rules.

* **PRS zone (Top-Left):** `x 0–385, y 470–850`. Rigid assembly placed at `frames.PRS = [210, 650, 289.18], rotation [0, 0, 90]` (bridge opening and `PRS-DCK` at `(330, 650)` facing `+X` toward the arm; Type K pucks at `(330, 520)` cone, `(330, 780)` vee, `(70, 650)` flat; 0 drift on all `ORD-018` PRS parts). `FRM-BAS` extra 4040 support beam mirrors from `ymem_865` to `ymem_135`.
* **WET zone (Top-Right):** `x 670–1000, y 550–850`. `WET-EXH` arm-side wall at `x ≥ 715` (`≤ 400 mm` high), shutter mechanism `x 696–715`, collar at `x = 958` sealing to `FRM-ENC` right sealing face `x = 960`, DN100 spigot exiting `+X` at `x = 998` directly toward the room window. `WET-BNC` spindle at `(805, 690)`, heading `11°`, `A = 25 mm`. Under-deck `WASTE` cabinet moves to `x 675–975, y 560–805`; under-deck `AIR` moves to `x 25–200, y 620–820`.
* **CUR zone (Right-Middle):** `x 740–1000, y 300–550`. `CUR-HOT` wafer centre `(860, 458)`, housing `x 770–950, y 368–548`, actuator `x 905–955, y 338–368` (15 mm to right inner face `x = 970`, 4 mm to `WET-EXH`, 43 mm to `FDR-TRY`, 58 mm to `FDR-UPC`), lid hinged on `+X` opening `+85°`, heading `75°`.
* **RCK slots:** Slot 1 `(170, 280)` and Slot 2 `(290, 310)` unchanged; Slot 3 (`PRS-T3D`) `(485, 675) → (435, 675)` yaw `−120°`; Slot 4 (`PRS-T4N`) `(310, 440) → (170, 385)` yaw `−45°`; Slot 5 (`ARM-WEE` fork) `(720, 410) yaw −120° → (650, 450) yaw 180°`.
* **§1.6 pass-throughs:** WET `(850, 575)`, PRS `(320, 500)`, CUR `(875, 325)`, CTS `(400, 150)` + Ø40 `(578, 160)`, RCK `(325, 200)`, WIO `(325, 100)`, FDR `(680, 250)`.

## 2. Verification
| Item | Method |
|---|---|
| Grid position and pitch | I: measure 10 holes on each plate against D0 (calipers/height gauge), ±0.2 mm |
| Deck flatness ≤ 0.3 mm | T: straightedge + feeler or dial on the gantry, FRM-BAS verification |
| Station re-seat (type P) | T: remove/replace each station 5×; the arm hand-off pose error is measured with the paddle camera or a dial ≤ 0.1 mm |
| PRS re-seat (type K) | T: PRS-MFR verification |
| Swap ≤ 30 min | D: timed swap of CTS at M3 |

## 3. Open items
| # | Item | Owner |
|---|---|---|
| 01-1 | Thread form: **closed** (FRM-BAS 03-review, 2026-12-14): grid holes cut Ø5.0 (M6 tap drill) and tapped M6 by hand where a station bolts, unless the SendCutSend quote shows full tapping adds < ≈ $250 | FRM-BAS |
| 01-2 | Arm mass and riser bolt pattern | ARM-INT |
| 01-3 | Confirm the per-station mass and height allocations in §1.3 | each station unit |
| 01-4 | Locating-pin COTS part number and catalogue tolerance | FRM-BAS |
| 01-5 | CTS hotplate position: **closed** 2026-12-14 by owner decision 38 (ADR-0021): no CTS hotplate; CUR-HOT does soft bake and cure | owner |
| 01-6 | CUR / RCK corner: **closed** 2026-12-14 (CUR-HOT design review Q1, PR #53): the corner x < 260, y > 338 goes to CUR; rack slots 4 → (355, 225), 5 → (275, 225) (§1.3); ARM-RCK confirms in its design | CUR-HOT, ARM-RCK |
| 01-7 | CTS-SPN front-strip layout (§1.7, ADR-0023): **closed** 2026-12-16, in effect with the placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)); deviation conditions still tracked by [MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/) and [MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/); FRM-BAS moves the CTS harness slot in `deck_rev_b.py` before ORD-017 | owner, PGM-REQ, FRM-BAS |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-19 | §1.5 named exception: ARM-INT park cradle envelope (column at (618, 346) outside the CTS zone, cantilevers and heads above the CTS and FDR height caps, P07 strip in the CTS zone at deck level; FDR and PRS cross-checked), ADR-0023 / ADR-0025 Phase 3 Step 0 option A′ ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/), [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/)) | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-17 | ADR-0024 ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)): §1.8 in effect — WET-EXH/WET-BNC to Top-Right, CUR-HOT to Right-Middle, PRS rigidly (rot +90°) to Top-Left (210, 650), ARM-RCK slots 3/4/5 updated, FRM-BAS `ymem_135` & pass-throughs updated | agent:gemini-mcore-257 ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)) |
| 2026-12-16 | Placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)): §1.7 **in effect** (CTS-SPN at (528, 140) turned −90°; ARM-RCK plate C +125/+475, slot 3 at (485, 675), pin (462.5, 737.5), clamp bolts (512.5, 762.5), (587.5, 687.5)); §1.3 CTS row; §1.5 deviations in effect; 01-7 closed | agent:claude-cts-layout ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) |
| 2026-12-16 | ADR-0023 accepted (owner item 25): §1.7 accepted (effective with the placement PR); §1.5 two approved deviations with their conditions (door: dispense interlock chain and solvent capture margin; tray in the arm-base keep-out); gaps MCORE-251, MCORE-252 | agent:claude-pgm-layout ([MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)) |
| 2026-12-16 | CTS-SPN layout study ([MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)): §1.7 **proposed** (not in force) front-strip CTS zone, plate C to the former CTS zone, two named deviations, moved CTS pass-throughs; open item 01-7 | agent:claude-pgm-layout ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): WIO zone row: prealigner height note added. ARM-RCK amendment: slot positions updated to as-designed values, slot 6 dropped. §1.3: WIO prealigner corridor note added. §1.5: fork-cradle named zone exception added ([MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/)). | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §1.3: rack slot 6 (325, 395) dropped: 5 tools, the spare tool is removed (owner decision); PGM-REQ record [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) | agent:claude-arm-rck ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)) |
| 2026-12-14 | PGM-REQ catch-up #2: §1.3 WET arm-side wall x ≤ 300 → **285** (mechanism x 285–304), WET hand-off (195, 690) ([MCORE-156](https://plane.raybello.com/voltpak/browse/MCORE-156/)); RCK corner x < 260, y > 338 to CUR, slots 4 → (355, 225), 5 → (275, 225), CUR height cap 150 → **180**, 01-6 closed ([MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)); CTS row at (535, 728); §1.5 station-to-wall deviations CTS 5 mm (back), CUR ≥ 4 mm (left); §1.6 CTS Ø40 exhaust pass-through at (515, 778) ([MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/)); roll-up 154.1–162.0 kg, margin 8.0 kg ([MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): CTS zone coater only, ≤ 8 → 5 kg; CUR is the soft-bake + cure hotplate; 01-5 closed; §1.5 heat rule names one hotplate; roll-up figures | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §1.3: PRS optical axis at deck (790, 640); RCK zone x 155–395, y 185–435, cradles ≤ 120 mm; WET arm-side wall x ≤ 300, ≤ 400 mm (Project Manager decisions on ARM-INT Q2–Q4, PR #34); CUR zone less the RCK corner; §1.5 corridor exception for the rack; open items 01-5, 01-6 | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §1.3 WIO x 0–300 → **0–330** (plan.md 3.1, FRM-BAS layout); 01-1 closed (hand-tapped Ø5.0 grid) | agent:claude-frm-bas ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) |
| 2026-12-14 | §1.3 PRS row: loaded station ≤ 35 kg (under FRM-BAS C4b 35.1), height ≤ 720 mm for the raised bridge; roll-up figures; type K preload and puck positions (PRS-MFR design rev. B) | agent:claude-prs-mfr ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) |
| 2026-12-14 | §1.3 cell total 130 → 170 kg (SYS-024, owner decision 34, ADR-0017); arm riser cap 0.8 kg | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | First full draft from plan.md 3.1, 5.2, 6.1.1, 7.1.1 | agent:claude-pgm-req (MCORE-61) |
