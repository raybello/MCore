# ARM-INT · reBot B601-DM integration — Requirements

Seeded from plan.md 6.2.1 on scaffold. This file is now the controlled copy for this unit.
Refined 2026-12-14 by agent:claude-arm-int (Plane: [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT))
against plan.md **v1.2** and main at `c6bcd62`.

* R01–R08 keep the plan.md targets word for word. R03 carries the v1.1 wording ("≈ 10 g"); the scaffold still had "100 g".
* R09–R16 are new. They derive from:
  * ICD-01, ICD-02, ICD-03, ICD-04, ICD-06, ICD-07 and ICD-08;
  * DR-03 and DR-12;
  * SYS-016 and SYS-018;
  * the PRS-DCK design (PR #28) and the PRS-MFR rev. B design (PR #30);
  * SAF-HAZ SF-11 and FMEA M-01…M-03;
  * the owner decision of 2026-12-14 on the arm stop category and the maintenance mode.

  IDs are never renumbered.
* Notes below the table clarify the targets without changing them.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ARM-INT-R01 | Mount | milled riser at (480, 400) on the deck grid; base stiffness so arm motion causes ≤ 0.05 µm RMS at the PRS (verify) | T |
| ARM-INT-R02 | Workspace limits | joint and Cartesian soft limits keep every link ≥ 30 mm inside the enclosure walls and ≥ 20 mm above station tops except at taught approach corridors | T |
| ARM-INT-R03 | Speeds | ≤ 250 mm/s in free space, ≤ 20 mm/s in approach corridors; acceleration limits set so a 100 mm wafer (≈ 10 g) never slips on the paddle | T |
| ARM-INT-R04 | Poses | every station has a taught approach, hand-off and retreat pose, stored in `config/poses.yaml`, re-teachable in ≤ 10 min | D |
| ARM-INT-R05 | Collision | current-based collision detection stops the arm in ≤ 50 ms; arm power is in the safety chain | T |
| ARM-INT-R06 | Precision interlock | arm parked and torque-held (or brakes) during PRS fine operations | T |
| ARM-INT-R07 | Driver | Python driver exposing move_to_pose, pick/place primitives, state, faults for SW-ORC | T |
| ARM-INT-R08 | Payload | heaviest tool + changer ≤ 0.6 kg (40 % of rated) | A |
| ARM-INT-R09 | Reach over the bench | every station hand-off in the plan 3.1 / ICD-01 layout (WIO cassette and prealigner, CTS coater and hotplate, WET, CUR, PRS chuck, PRS dock, 6 RCK slots, FDR feeders, up-camera and trays) has an approach, hand-off, release and retreat pose. Each pose has ≥ 10° to every URDF joint limit, position-Jacobian σ_min ≥ 0.10 m/rad, and the R02 clearances. Each hand-off point and insertion direction is stated per station and fed back to ICD-01 / ICD-03 | A, D |
| ARM-INT-R10 | Repeatability vs capture | at every hand-off, the worst-case sum of arm repeatability (±0.2 mm), changer repeatability, teach error, station re-seat, thermal and mount deflection stays inside the DR-03 capture (±1.5 mm, ±2°) with ≥ 0.3 mm margin | A, T |
| ARM-INT-R11 | Tool interfaces | the flange interface F (ICD-04 4.2) is stated from vendor CAD and measured on receipt. The stock gripper is removed. The fork geometry (wafer-centre offset, flange pitch and crank) is allocated to ARM-WEE. The changer-master envelope is ≤ Ø60 mm in its bottom 40 mm (PRS-DCK). The docking-tool plate position relative to the dock is defined so that the wrist clears the PRS-OPT envelope | I, A |
| ARM-INT-R12 | Stop category and access | the arm alone uses a **Cat 1** stop: a controlled stop at ≤ 2 m/s², then arm power is removed by the safety chain ≤ 0.5 s after the stop demand. The front doors stay locked until the arm is parked (SAF-HAZ SF-11). In the park pose the arm rests on a passive park rest, so removing power moves no link more than 5 mm. A **keyed hardware maintenance mode** lets the arm run with a door open: a key switch enables it, the software selects it, the arm is capped at ≤ 250 mm/s TCP, a 3-position hold-to-run enabling device is in the arm power path, every use is logged, and WET PERMIT is unavailable while the mode is active (owner decision 2026-12-14) | T |
| ARM-INT-R13 | Power | the arm runs from the 24 V motion rail behind the safety chain on its own fused branch. Peak ≤ 240 W (vendor 24 V / 10 A); moving and holding power are measured and entered in the ELC-PWR-R06 budget; stop energy is absorbed without lifting the rail above 28 V | T, A |
| ARM-INT-R14 | Cabling | arm, changer (12 conductors + 2 × Ø4 PU tubes, ICD-04) and CAN cables are clipped to the arm with service loops at J1, J4 and J6 sized for the full soft-limit travel. Every moving cable is rated ≥ 1 M cycles in bending and torsion (DR-12). No cable force on any station | I |
| ARM-INT-R15 | Control interface | USB-CAN (`/dev/mcore/arm-can`, ICD-06 6.1). The driver API of ICD-06 6.5 plus `teach()`, `set_mode()` and `estop_state()` runs on Python 3.12. It has a simulator with identical API, so SW-ORC-R07 runs a full TV-1 in CI without the arm. State streams at ≥ 50 Hz; fault codes are listed in ICD-06 | T |
| ARM-INT-R16 | Mass and height | arm + riser + clamping rods ≤ 5.5 kg (arm ≈ 4.7 kg UNVERIFIED, riser ≤ 0.8 kg ADR-0017). The highest point of the arm in any taught pose or the park pose stays ≥ 30 mm below the enclosure roof/FFU (R02) | I, A |

### Notes and clarifications (do not change the targets above)

* **R01**: "milled riser" is read as "a rigid riser", made by whichever legal route (plan 5.1) is cheapest and fits
  the ADR-0017 mass cap. The riser height comes from the pose study (design A5).
  * The 0.05 µm figure is the PRS tip-to-wafer motion while the arm moves at its R03 limits, measured with the PRS
    camera (SYS-014 method).
  * During fine operations R06 parks the arm anyway.
* **R02**: "taught approach corridors" are the column above a seat down to Z_s + A, and the insertion path of the
  paddle or changer (ICD-01 1.5, ICD-03 3.4). Inside the corridor of the station being served, a link may come to
  ≥ 10 mm of that station (design B1).
  * The enclosure inner faces are allocated at 40 mm inside the deck edge (FRM-BAS perimeter band). The roof is
    allocated at 794 mm above the deck top (SYS-001 1100 above the bench, deck top 186.2, FFU 120). FRM-ENC confirms
    both.
* **R03**: "never slips" holds even with the paddle vacuum lost: friction only, μ 0.2 (design E).
  * Acceleration ramps (jerk limit) are part of the acceleration limit; they keep the arm from exciting the PRS
    isolators (R01, design G).
* **R04**: re-teaching uses the teach pin tool (ARM-INT-P05) on the station's datum feature. "≤ 10 min" is per
  station, with SW-UI jog.
* **R05**: the stop is Cat 1 (R12); "stops in ≤ 50 ms" is the detection-to-deceleration-start time. The stop
  distance at 250 mm/s is in design F1.
* **R06**: B601-DM joints have no brakes (SAF-HAZ M-03; UNVERIFIED, no vendor statement either way). Torque-held
  in the park pose (design F2), with the park rest as the passive fallback.
* **R08**: 0.25 kg tool (PRS-DCK-R07) + 0.35 kg master and adapter (ICD-04 4.3).
* **R09**: the targets are the hand-off points of design B1. Each is an allocation to the owning unit, which
  confirms or moves it in its own design and then re-runs `calcs/arm_calcs.py`.
* **R11**: the plate offset is open question Q1. PRS-DCK (PR #28) puts the ICD-04 plate directly over the ball
  circle centre C; design B3 shows that the B601-DM wrist then enters the PRS-OPT envelope.
* **R12**: implements owner decision 2026-12-14, relayed by the Project Manager. Safety stays in hardware
  (ADR-0014): the key switch and the enabling device are hardware contacts in the ELC-PWR chain; software only
  selects and logs.
  * The SYS-016 and SAF-HAZ changes this implies are open items for PGM-REQ and SAF-HAZ (below).
* **R13**: 28 V is the assumed over-voltage limit of the Damiao drives (UNVERIFIED). Seeed sells a power discharge
  module for the B601-DM for this purpose.

## Dependencies

| Unit / ICD | What ARM-INT needs from it | What ARM-INT gives it |
|---|---|---|
| FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)) | pedestal at (480, 400), 4 × M4 on a 64 mm square, Ø9 reliefs under the deck | riser height 200 mm and clamping-rod length; max base moment |
| FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) | inner wall and roof positions; front-door guard lock (SF-11) | arm envelope (highest point, wall clearances) |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | fused 24 V arm branch; time-delayed (≤ 0.5 s) safe-off output for the Cat 1 stop; key switch + enabling device in the arm power path; safety state to the IOB | arm power figures; stop-signal timing |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | door-lock request input, park-confirm output, mode inputs | — |
| ARM-ATC ([MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/)) | master + adapter ≤ 0.35 kg, ≤ Ø60 in the bottom 40 mm, flange-to-interface-T 35 mm | interface F (flange) geometry; clocking of the tool plate |
| ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)) | fork mass ≤ 0.18 kg | fork geometry allocation: wafer centre 170 mm ahead of and 60 mm below the flange centre, flange pitched 30° down, crank −30° |
| ARM-RCK ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)) | cradle positions | reachable slot positions (design B1) |
| PRS-DCK ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)), PRS-MFR ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)), PRS-OPT ([MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/)) | dock bar geometry; bridge and microscope envelopes | dock pull capacity; plate offset need (Q1); PRS axis position (Q2) |
| WIO, CTS, WET, CUR, FDR units | seat positions and heights | reachable hand-off points and insertion directions (design B1) |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | — | driver API + simulator (R07, R15) |
| SAF-HAZ ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) | SF-11, M-01…M-03 | Cat 1 stop timing, park rest, maintenance mode |
| ICD-01, 03, 04, 06, 07, 08 (PGM-REQ, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | as listed | changes listed in design.md section 9 |

## Open items for other units (raised, not decided here)

| # | Item | Owner |
|---|---|---|
| OI-1 | SYS-016 wording: add "the arm uses a Cat 1 stop; a keyed maintenance mode allows arm motion with a door open at ≤ 250 mm/s with a hold-to-run enabling device; no chemistry permit in that mode" | PGM-REQ |
| OI-2 | SAF-HAZ: adopt SF-11 (proposed → required); add SF-14 maintenance mode (key switch, enabling device, speed limit, WET PERMIT inhibit, logging) with its PLr and test IT-14; update FMEA M-01/M-02/M-03 | SAF-HAZ |
| OI-3 | ELC-PWR-R03/R04: the arm branch opens on a delayed (≤ 0.5 s) safe output, all other motion and heaters stay < 100 ms | PGM-REQ, ELC-PWR |
