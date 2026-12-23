# ICD-03 · Wafer hand-off

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Paddle: ARM-WEE (MCORE-34), motion: ARM-INT (MCORE-32). Seats: PRS-CHK, WIO-CAS, WIO-PAL, CTS-SPN, WET-BNC, CUR-HOT (one hotplate for soft bake and cure, ADR-0021) |
| Satisfies | SYS-002, DR-03, DR-04; ARM-WEE-R01…R05; ARM-INT-R03, R04; PRS-CHK-R01, R03; WIO-CAS-R01, R03; WIO-PAL-R01, R03; CTS-SPN-R02; WET-BNC-R03; CUR-HOT-R01, R04 |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` section C5 |

## 3. Definition

### 3.1 Wafer
| Item | Value | Source |
|---|---|---|
| Diameter | 100 ± 0.5 mm (SEMI M1) | SYS-002 |
| Thickness | 500–550 µm | SYS-002 |
| Primary flat | SEMI, length 32.5 mm, so the flat lies 47.29 mm from the centre | C5. The flat length is UNVERIFIED (SEMI M1 is paywalled); confirm on the wafer supplier's spec sheet |
| Mass | 9.6 g | C5. ARM-INT-R03 sizes accelerations for 100 g, about 10× margin |
| Edge exclusion | 3 mm. Contact is allowed only for r ≥ 47 mm (or within 3 mm of the flat) | ARM-WEE-R02 |
| Wafer frame Fw | origin = wafer centre, top surface; **−Y toward the primary flat**; +Z up | this ICD; also used by ICD-05 |

### 3.2 Fork paddle (ARM-WEE)
Paddle frame Fp: origin under the wafer centre, in the plane of the paddle top. +Y points from the
paddle root toward the tine tips (the insertion direction). +Z is up.

```
  Top view, paddle frame Fp (wafer drawn dashed, Ø100; seat drawn dotted, Ø80)

              tine tips (+Y)
         ┌──┐               ┌──┐
         │  │  ─ ─ ─ ─ ─    │  │
         │ ◉│ ─         ─  │◉ │   ◉ PEEK vacuum pad on each tine: (±45.5, +16.8)
         │  │/   . . .   \ │  │
         │  │   .     .    │  │
        ─│─ ┼ ─ . ─ ╋ ─ . ─ ┼ ─│─ ─ x     inner span 86 mm (tine inner edges at x = ±43)
         │  │   .     .    │  │
         │  │\   . . .   / │  │       seat Ø80 (r ≤ 40) → 3 mm radial clearance to tines
         │  │  ─       ─   │  │
         │  └──── ─ ◉ ─ ───┘  │   ◉ root pad: (0, −48.5)
         └────────┬┬─────────-┘
                  ││  paddle neck → ICD-04 tool plate
  Pads at r = 48.5 mm (inside the 47–50 mm exclusion band). Pad-triangle centroid at y = −5.0 mm.
  The wafer CG (0, 0) lies inside the triangle, so the wafer is stable on the pads (C5).
  Wafer flat orientation on the paddle: flat toward +Y (tip end). The flat chord (|x| ≤ 16.25)
  then never sits over a pad.
```

| Item | Value | Source |
|---|---|---|
| Inner span between tines | **86.0 mm** (+0.2 / −0 mm) | DR-04, ARM-WEE-R01; tolerance is a proposal |
| Tine thickness | ≤ 3.0 mm including the pads, 4 mm 6061 milled down | ARM-WEE-R01 |
| Tine width | 10 mm (x 43–53), proposal | TBD-ARM-WEE |
| Pads | 3 × PEEK vacuum pads at (±45.5, 16.8) and (0, −48.5) in Fp, pad top 0.5 mm above the paddle top | C5. The pad height is a proposal, TBD-ARM-WEE |
| Vacuum | ≥ 50 kPa below ambient at the pads; loss detected ≤ 50 ms | ARM-WEE-R03 |
| Tine sag loaded | ≤ 0.3 mm | ARM-WEE-R05 |
| Reference point for poses | the TCP of the wafer fork tool = Fp origin, lying in the pad-top plane | ARM-INT-R04 |
| Root bar | every part of the paddle root (bar, root pad, neck) lies at **y ≤ −44 mm** in Fp, within \|x\| ≤ 53 mm. Binding on ARM-WEE | owner decision 2026-12-13 (PR #15, PRS-CHK Q2); PRS-CHK locators sit at y ≥ −41.25 |
| Neck under the PRS dock | at the PRS hand-off the paddle and its neck stay **≤ H_w + 20.7 mm** (2 mm under the dock bar underside at H_w + 22.7) wherever they pass under the dock, i.e. ICD-08 station y −100…−25 within \|x\| ≤ 60. Binding on ARM-WEE | PRS-DCK design R09 (PR #28); [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/) |

### 3.3 Wafer seats (DR-04)
Every seat that receives a wafer from the paddle is **≤ Ø80 mm**. It stands **≥ 8 mm** proud of any
station structure **inside the paddle footprint**: the tines (|x| 43–53 mm in Fp) and the root (y ≤ −44 mm in Fp,
§3.2), each grown by the DR-03 ±1.5 mm paddle error, over the descent from Z_s + A to Z_s − 6 mm. Structures in the
r 40–56 mm annulus but outside the footprint, such as edge locators, are allowed (owner decision 2026-12-13 (PR #15, PRS-CHK Q1)). The figure is the sum of
the release depth (pad top 3 mm below the seat top, §3.4), the 3 mm tine thickness including pads, and 2 mm
margin under the tine.

| Seat | Unit | Size | Type | Location by | Flat orientation at hand-off |
|---|---|---|---|---|---|
| Cassette slot | WIO-CAS | 5-slot fork-compatible carrier, 10 mm slot pitch ([MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)) | slot (the paddle enters the slot) | cassette walls | as loaded (random) |
| Prealigner chuck | WIO-PAL | Ø60 vacuum, at (255, 120), z 160, heading −70° ([MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/)) | spindle | edge sensor; rotates the flat to the reference | output: flat toward +Y in Fp at pick |
| Spin coater chuck | CTS-SPN | Ø60 vacuum | spindle | paddle place accuracy | any (rotational) |
| Spin-etch chuck | WET-BNC | Ø60 PP/PTFE vacuum | spindle | paddle place accuracy | any |
| Hotplate (soft bake + cure, ADR-0021) | CUR-HOT | 3 proximity pins (0.1 mm gap) inside Ø80 (CUR-HOT-R01) | pins | **3 edge guides** outside Ø100, one on the flat (CUR-HOT design §8; ≥ 8.2 mm under the paddle footprint) | keep the prealigned orientation (the guide on the flat keeps it) |
| PRS chuck | PRS-CHK | Ø80 vacuum | kinematic chuck on the fine stage | 4 fixed PEEK edge locators outside the paddle footprint (contact r 50.3, 45° lead-in), capture ±1.5 mm; the flat is not located | flat to deck **+Y** (paddle enters along deck +Y from the front, Fp = deck frame); owner decision 2026-12-13 (PR #15, PRS-CHK Q5) |

The **orientation chain** runs as follows. The prealigner sets the flat angle to ±0.2° (WIO-PAL-R03). Every first pick from WIO-CAS goes to WIO-PAL for flat detection; every flat-critical PRS load uses WIO-PAL pre-alignment ([MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/)). From there, only seats that preserve orientation (pins, PRS chuck) may be used before PRS. Spin chucks may rotate the wafer, so PRS re-registers on wafer fiducials (SW-VIS-R03) after every return to the chuck.

### 3.4 Hand-off motion (all seats)
Heights are measured from the seat top surface (the wafer underside at rest), Z_s.

```
 Place sequence (side view)                       Z above seat top
    ──►─────────── free-space move ≤ 250 mm/s ─── Z_s + A  (approach, A per station)
              │ corridor descent ≤ 20 mm/s
              ▼
    ════wafer════  paddle pad top at Z_s + 2.0  (hover, check vacuum, check seat clear)
              │ ≤ 5 mm/s
              ▼
    ════wafer════  pad top at Z_s     → vacuum OFF on paddle, seat vacuum ON (if any)
              │ ≤ 5 mm/s
              ▼
    paddle      pad top at Z_s − 3.0   (wafer resting on seat, tines 3 mm below the wafer underside)
    ◄── retract along −Y in Fp at ≤ 20 mm/s, then rise to Z_s + A
 Pick = the reverse sequence: vacuum on the paddle is confirmed before the seat vacuum is released.
```

| Item | Value | Source |
|---|---|---|
| Free-space speed | ≤ 250 mm/s | ARM-INT-R03 |
| Corridor speed | ≤ 20 mm/s | ARM-INT-R03 |
| Final approach / release speed | ≤ 5 mm/s (proposal) | TBD-ARM-INT |
| Hover height | Z_s + 2.0 mm | proposal |
| Release depth | pad top at Z_s − 3.0 mm before retract; tine bottom then at Z_s − 6.0 mm | ≥ 2 mm above station structure because the seat is ≥ 8 mm proud (§3.3) |
| XY place accuracy | ±0.2 mm arm repeatability (plan.md 1.2); seats need ±1.5 mm capture (DR-03) | plan.md 1.2, DR-03 |
| Paddle tilt at release | ≤ 1° to the seat plane (proposal) | TBD-ARM-WEE |

**Per-station approach heights A and insertion axes:**

| Station | A (mm above Z_s) | Insertion direction (deck frame) | Notes |
|---|---|---|---|
| WIO cassette | 20 (slot pitch 10 mm; [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)) | heading −110° (from deck +Y); seat (130, 120), Z_s deck + 180–220 | the paddle enters between wafers; **retreat 90 mm**, lift 50 mm. **Pick with the wafer:** exit **115 mm** (ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/), was 125 mm) at Z_s + 2 so the wafer clears the carrier and `link4` keeps ≥ 20.6 mm from Top-Left `PRS-MFR` across all 5 slots; from slot 1 the exit rises 10 mm between 70 and 115 mm out |
| WIO prealigner | 30 | heading −70°; seat (255, 120), Z_s deck + 160 | approach A 30 mm; **retreat 70 mm**, lift 30 mm ([MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/)). Strict twin: 30.7° joint margin, ≥ 36.3 mm other stations |
| CTS coater | **20** | heading **−22°** (layout E, ADR-0023); 140 mm horizontal entry at Z_s + A under the raised lid; release, then a **60 mm retreat turned 4° counter-clockwise in the coater frame**, then lift | seat **(528, 140)**, Z_s deck + 125; lid open (CTS-SPN-R03). Strict SW-ORC twin (after ADR-0024): 27.7° joint margin, ≥ 27.5 mm other stations |
| WET spin-etch | **25** | heading **11°** (ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/); mirrored to Top-Right, was 169°); entry **143 mm at 100 mm/s** through the sub-enclosure opening (ICD-07 §7.4); **retreat 60 mm**; lid clearance 65 mm | seat **(805, 690)**, Z_s deck + 150 (was (195, 690)); lid open, shutter open, extraction confirmed. Strict twin: 30.0° joint margin, 3.8 mm shutter clearance, ≥ 30.3 mm other stations |
| CUR hotplate | 30 | heading **75°** (ADR-0024, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/); mirrored to Right-Middle, was 135°); release, then a **straight 90 mm retreat**, then lift | seat **(860, 458)**, Z_s deck + 160 (was (140, 458)); lid hinged on `+X` opening `+85°` away from arm; strict twin: 27.7° joint margin, ≥ 42.7 mm other stations, clears park cradle; soft bake 115 °C (≤ 10 s dwell, DR-06); cure pick ≤ 60 °C (CUR-HOT-R04) |
| PRS chuck | 15 | deck **−X** (heading **180°** = PRS local +Y, ADR-0024 [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)), from the `+X` arm side between the bridge columns; **retreat 180 mm**; **tool dock empty** during the hand-off | seat **(210, 650)** (`frames.PRS` rot +90°); strict twin: 24.5° joint margin, ≥ 20.9 mm other stations; wafer flat toward PRS local `+Y` (deck `−X`) |

**IN EFFECT (ADR-0023, owner item 25, 2026-12-16, [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/); placement PR [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)): CTS coater row after the layout change.**
It is now the CTS coater row of the table above. The proposal as accepted at the study, for the record:

| Station | A (mm above Z_s) | Insertion direction (deck frame) | Notes |
|---|---|---|---|
| CTS coater (as accepted at the study) | 20 (unchanged) | heading **−22°** (the coater is turned −90°, so in the coater's own frame the approach is the 68° of CTS-SPN design §3); 140 mm horizontal entry at Z_s + A under the raised lid; release; **60 mm retreat turned 4° counter-clockwise (away from the drive motor; "toward deck +X" today)**, then lift | seat **(528, 140)**, Z_s deck + 125; on the strict SW-ORC twin: self 6.7 mm (rule 5), other stations ≥ 25.0, structure ≥ 24.4 (24.7 exact), walls 50.4, joint margin 27.7°; fork neck to the raised lid 7.4 (rule 10) on the allocation model: **PM decision (a)**, SW-ORC carries the real ARM-WEE fork geometry in the flange frame (CTS-SPN D4 measured 12.0); a 58–60 mm lid stroke (10.4 at 58) only if the real fork still fails |

All A values are proposals, set by the clearance of each station's tallest part. Final values come from
each unit's design and are stored in `config/poses.yaml` (ARM-INT-R04). The designed seat poses are also listed in
`00-program/layout/placements.yaml` `handoffs:` (bench frame).

**Path rule (2026-12-14, [MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/)):** every approach, release, retreat and lift is checked **along
the whole path** (straight-line steps ≤ 4 mm with continuous IK), not only at its end points: arm links and tool
≥ 20 mm from every station and enclosure part (ARM-INT-R02), and ≥ 30 mm from the enclosure inner faces. The CTS-SPN
study found ARM-INT's own coater allocation (510, 775, 130 mm retreat) 8.4 mm *inside* the WET wall mid-path, which an
end-point check does not see (`stations/coat-station/units/spin-coater/02-design/calcs/cts_arm_check.py`,
`path_check()`). Retreats are sized to the seat, not a generic 130 mm.

**The clearances apply to the executed arm (owner decision 2026-12-21, wording clarification;
[MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)).** Every clearance in this ICD (the path rule
above, the 10 mm own-station, 20 mm other-station and 30 mm enclosure rules, the 3 mm fork/wafer rule, the 2 mm dock
bar) holds for the arm as it actually moves, not only for the commanded path. The planner (SW-ORC) therefore keeps
the commanded path at the rule plus the measured tracking displacement of each body at its speed class
(SW-ORC design §8.3 and Q18, ADR-0025). The numbers are unchanged.

### 3.5 Cassette (open issue)
A common 100 mm cassette pitch is 4.76 mm (3/16 in). This is **UNVERIFIED**: measure the cassette actually
bought. That pitch leaves 4.23 mm between wafers, and only 1.23 mm in total around a 3.0 mm paddle (C5).
Recommendations: (a) load the MVP 5 wafers in **every other slot** (WIO-CAS-R01 already uses 5 of 25), which
gives ≥ 6 mm of free height; and (b) thin the tine to ≤ 2.0 mm in the slot-entry zone, TBD-ARM-WEE.

## 4. Verification
| Item | Method |
|---|---|
| Inner span, tine thickness, pad positions | I: calipers / height gauge on the paddle |
| Seat Ø ≤ 80, ≥ 8 mm proud | I: every seat unit |
| Hand-off | T: 20 transfer cycles per station, no wafer slip > 0.5 mm (camera), no particles > 10 per wafer ≥ 1 µm (ARM-WEE-R04); this is M3 evidence |
| Orientation chain | T: prealign → hotplate → PRS; flat angle at PRS within ±0.5° before vision registration |

## 5. Open items
| # | Item | Owner |
|---|---|---|
| 03-1 | Cassette pitch and slot use: **closed** — 5-slot fork-compatible carrier at 10 mm pitch adopted ([MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/), WIO-CAS design). | WIO-CAS, ARM-WEE |
| 03-2 | PRS load position and approach height: **closed** (mid-travel, A = 15, insertion +Y, PR #15) | PRS-CXY, PRS-CHK, ARM-INT |
| 03-3 | Flat-length confirmation from the wafer supplier | PGM-BOM (order spec) |
| 03-4 | CTS coater row after ADR-0023: **closed** 2026-12-16, in effect with the placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)); SW-ORC carries the ARM-WEE fork (F3 option a: 11.2 mm, rule 10; the 58–60 mm lid stroke fallback is not needed) (CTS-SPN layout study ([MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)) | owner, PGM-REQ |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-21 | Wording clarification (owner-approved): the clearance rules apply to the executed arm; the planner adds the measured tracking displacement on the commanded path (SW-ORC Q18, ADR-0025). No number changed | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)), for [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) |
| 2026-12-17 | ADR-0024 ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)): WET-BNC (805, 690) heading 11° (3.8 mm shutter, 30.0° margin); CUR-HOT (860, 458) heading 75° (27.7° margin); PRS-CHK (210, 650) heading 180° retreat 180 mm (24.5° margin); WIO-CAS pick exit 115 mm (all 26 paths pass strict twin, 0 exclusions) | agent:gemini-mcore-257 ([MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)) |
| 2026-12-16 | Placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)), PM-approved re-teaches for the real ARM-WEE fork in the SW-ORC twin: §3.4 CTS row in effect (seat (528, 140), heading −22°); WET heading 166 → 169° (seat unchanged); WIO cassette pick exit from slot 1 rises 10 mm between 70 and 125 mm; CUR row notes the corrected root cut (CUR-HOT post-review correction of a §3.3 sign error); 03-4 closed | agent:claude-cts-layout ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) |
| 2026-12-16 | ADR-0023 accepted (owner item 25): §3.4 CTS coater row accepted (effective with the placement PR); F3 by option (a), the real ARM-WEE fork in the twin | agent:claude-pgm-layout ([MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)) |
| 2026-12-16 | CTS-SPN layout study ([MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)): §3.4 **proposed** (not in force) CTS coater row for the front-strip layout (ADR-0023): seat (528, 140), heading −22°, retreat turn stated in the coater frame | agent:claude-pgm-layout ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §3.1 diameter ±0.5 mm SEMI M1. §3.3 WIO-CAS → 5-slot 10 mm pitch ([MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)), WIO-PAL position/approach (255, 120), z 160, heading −70° ([MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/)). §3.3 orientation chain: first pick → WIO-PAL rule added. §3.4 WIO cassette: (130, 120), z 180–220, heading −110°, retreat 90 mm; WIO prealigner: (255, 120), z 160, A 30, retreat 70 mm; WET A 40→25, heading 166°, 143 mm entry at 100 mm/s, retreat 60 mm, lid 65 mm. §3.5 item 03-1 closed. | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | PGM-REQ catch-up #2: §3.4 CTS A = 20, heading 68°, 60 mm retreat turned 4° ([MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/)); WET hand-off (210, 690) → (195, 690) ([MCORE-156](https://plane.raybello.com/voltpak/browse/MCORE-156/)); CUR seat (140, 458, 160), heading 135°, straight 90 mm retreat, 3 edge guides ([MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)); WIO retreats 110 / 90 mm ([MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/)); path rule for every hand-off ([MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): §3.3 seat table: one hotplate seat (CUR-HOT, pins per CUR-HOT-R01), CTS-HOT row removed; §3.4 CTS hotplate row removed, CUR hotplate row covers the soft bake (place/pick at 115 °C, ≤ 10 s dwell) and the cure (pick ≤ 60 °C) | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §3.2 paddle neck ≤ H_w + 20.7 under the PRS dock bar (PRS-DCK, PR #28; [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-13 | §3.2 root bar y ≤ −44 mm; §3.3 "≥ 8 mm proud" applies inside the paddle footprint; PRS row: edge locators, flat to deck +Y, insertion +Y, dock empty during hand-off; 03-2 closed (owner decisions on PR #15, Q1, Q2, Q5) | agent:claude-prs-chk (MCORE-25) |
| 2026-12-13 | First full draft: wafer frame, paddle geometry, seat table, hand-off sequence | agent:claude-pgm-req (MCORE-61) |
