# PRS-DCK · Kinematic tool dock — Requirements

Plane: [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) (PRS-DCK). Gate M2. plan.md 6.1.6.

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.
Refined 2026-12-14 by agent:claude-prs-dck. R04 is updated to plan.md v1.1 (change 5, owner decision 10:
12-pin tool connector plus a separate 20-pin probe connector). R01–R07 keep their plan.md targets, with
clarifications in the notes. R08–R15 are added; IDs are never renumbered. No plan.md target is weakened.

## Concept (plan.md 6.1, 6.1.6)
A Maxwell 3-vee kinematic coupling fixed to the precision-station bridge receives every PRS tool (scribe,
probe card, dispense, nozzle). The arm sets a tool down with its tool changer and lets go; magnets hold it,
the vees locate it to ≤ 1 µm, spring pins connect it, two face seals give it vacuum and air, and a Hall sensor
reports whether it is seated. The dock is in the metrology loop (DR-01: tool tip → dock → bridge → granite).

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-DCK-R01 | Coupling | Maxwell 3-vee: 6 hardened Ø4 mm dowel pins pressed in milled 6061 (vees at 120°), mating Ø6 mm Si₃N₄ or 52100 balls on each tool | I |
| PRS-DCK-R02 | Repeatability | tool working point re-seats within ≤ 1 µm (3σ) over 100 swaps (camera-measured) | T |
| PRS-DCK-R03 | Preload | N52 magnets ≥ 3 × (tool weight + max process force); release force ≤ 25 N for the arm | T |
| PRS-DCK-R04 | Electrical | 12-pin spring-pin tool connector (≥ 100 k cycles) carrying tool power and signals, plus a separate 20-pin probe connector for the probe card (owner decision 2026-12-13); both mate after kinematic seating (float) | T |
| PRS-DCK-R05 | Presence | Hall sensor detects seated vs. not seated; mis-seat > 50 µm detected | T |
| PRS-DCK-R06 | Capture | lead-in cone gives ±1.5 mm, ±2° capture for the arm (DR-03) | T |
| PRS-DCK-R07 | Standard | one dock geometry for all 4 tools (ICD-02); tools ≤ 250 g | I |
| PRS-DCK-R08 | Position and adjustment | ball-circle centre 60.0 mm from the optical axis on −Y, ball-centre plane at H_w + 40.0 mm, dock frame rotated 180° (ICD-02 balls 90/210/330° in Fd, tool arm toward the axis), ≥ 16 mm opening between balls 2 and 3 (PRS-T1S proposal, accepted 2026-12-14); adjustable ±1.0 mm in X, Y and Z at assembly so the reference tool's working point lies within 0.3 mm of the optical axis at the focal plane; re-mount on its dowels ≤ 10 µm | I, T |
| PRS-DCK-R09 | Envelopes | (a) no dock part inside the tool lower-body opening (\|x\| ≤ 9 mm, from 5 mm behind the ball-circle centre toward the axis) or within the objective keep-out (ICD-08 8.6); (b) every dock part under the wafer hand-off path at z ≥ H_w + 22.7 mm, so the paddle corridor below is free (ICD-03, owner decision 30); (c) nothing of the dock above the tool plate (free approach for the arm tool changer) | I |
| PRS-DCK-R10 | Thermal | dock contribution to the working-point drift ≤ 0.2 µm/°C laterally for a uniform temperature change (share of PRS-MFR-R06, 1 µm/°C) | A |
| PRS-DCK-R11 | Stiffness | dock + coupling deflection at the working point ≤ 0.6 µm vertical and ≤ 0.3 µm lateral for a 0.5 N vertical working-point load (the PRS-MFR-R04 load case) | A, T |
| PRS-DCK-R12 | Utility ports | 2 face-seal ports (U1 vacuum −70 kPa(g), U2 air ≤ 4 bar(g)) per ICD-02 2.5: effective seal Ø ≤ 3 mm, total seal compression force ≤ 2 N; leak decay ≤ 2 kPa / 10 s at −70 kPa with the port capped by a tool boss | T |
| PRS-DCK-R13 | Wiring | dock harness: 12-pin power and signals split per ICD-02 (scribe I²C → MCB-A, θ motor and MT6835 → MCB-B, ID and Hall → IOB); 20-pin probe lines → TMB relay matrix with guards; tool power is switched on only after R05 reports SEATED; moving cables per DR-12 | T |
| PRS-DCK-R14 | Mass | dock ≤ 500 g including magnets, connectors and fittings (PRS-MFR FEA allocates 0.75 kg to dock + tool) | I |
| PRS-DCK-R15 | Empty-dock state | the R05 sensor reports EMPTY / SEATED / NOT SEATED to SW-ORC, so a wafer hand-off at PRS starts only with the dock empty (owner decision 30, ICD-03) and the arm tool changer unlatches only on SEATED | T |

### Notes and clarifications (do not change the targets above)

* **R01** — Pins: ISO 8734 type A Ø4 m6 × 10, hardened. "Pressed" = a light press in milled 4.00 mm grooves whose
  walls pass the pin equator, plus an M2.5 clamp screw and washer over the pin ends (no adhesive, DR-09). Balls are
  the tool's choice (PRS-T1S uses 52100 G10); the dock is checked for both.
* **R02** — Working point (WP) per ICD-02 2.6. "Re-seats" = the arm removes and re-docks the tool (release, lift,
  re-dock per R15 sequence); 3σ over 100 swaps of the WP position in the camera, X and Y separately, with the tool
  type PRS-T1S as the reference tool. The orchestrator still measures the WP after every docking (plan.md 6.1).
* **R03** — "Max process force" = the largest force trying to lift the tool off the dock while it works: scribe
  overload 300 mN, probe 16 needles (0.10 N each, UNVERIFIED), dispense 4 bar on the U2 seal, nozzle 1.0 N place plus
  blow-off (ICD-02 C3). Spring-pin and seal forces are constant and present on every docking; they are subtracted from
  the magnet pull (net preload), not multiplied by 3. Release force = force the arm needs to lift the tool straight
  off. Its value is computed for the worst tool and verified by pull test (ICD-02 3).
* **R04** — "Float" = the connectors add no constraint to the seat (DR-02): spring pins on the dock press on flat pads
  on the tool, with ≥ 0.5 mm lateral pad margin; the pins touch in the last 0.7 mm of travel. "Mate after seating" is
  achieved electrically: GND pins are longest, and the tool rails are switched on only on SEATED (R13). The 20-pin
  block touches the probe tool only; every other tool clears it by ≥ 0.5 mm. ≥ 100 k cycles applies to both.
* **R05** — "Mis-seat > 50 µm" = any ball ≥ 50 µm above its seated position (debris, ball on a pin). Detection may use
  the Hall sensor together with the post-docking WP check (plan.md 6.1); the design states which part detects what.
* **R06** — "Lead-in cone" names the function; the geometry is free (see design: a per-ball cone cannot reach the
  ball under the tool plate). Capture is ±1.5 mm laterally and ±2° about any axis of the tool as released by the arm,
  and the lead-in must act before any ball touches a pin.
* **R07** — One dock geometry: the ICD-02 coupling, the standard 56 × 56 mm tool ball plate (new ICD-02 item,
  PRS-T1S T1S-BPL), the pad and boss positions and the magnet target are common to all 4 tools.
* **R08** — Position from the PRS-T1S design (PRS-T1S design.md 1 and 4, review finding 4, Plane intake
  [MCORE-104](https://plane.raybello.com/voltpak/browse/MCORE-104/)). It fills `TBD-PRS-DCK` in ICD-02 2.6 and ICD-08 8.7 / 8.9 item 4.
* **R10** — The dock carries the tool from the bridge's Y = 0 thermal datum (ICD-08 8.6) to the ball-circle centre;
  gradients between dock and tool are not covered by this number (they are measured by the WP check).
* **R11** — PRS-MFR-R04 (≤ 0.2 µm at the tip, 0.5 N) is scoped to the bridge; dock and tool compliance were allocated
  to their units (PRS-MFR design R04 note). This is the dock's allocation.

## Dependencies

| Unit / item | What PRS-DCK needs from it | What it needs from PRS-DCK |
|---|---|---|
| PRS-MFR ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)) / ICD-08 | column front faces (y = −50.8) with 2 × M6 per column at z = H_w + 12 / + 28; Y = 0 thermal datum; no bridge part in the dock approach corridor | dock mass ≤ 500 g, mount pattern, approach corridor (R09) |
| PRS-T1S ([MCORE-28](https://plane.raybello.com/voltpak/browse/MCORE-28/)) | ball plate per the standard; Ø12 × 2 magnet target; pad PCB position | seat geometry, pad and boss positions, preload |
| PRS-T2P ([MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/)) | needle force at 50 µm over-travel (ICD-02 02-4) | 20-pin block position and pin-out |
| PRS-T3D ([MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/)) / PRS-T4N ([MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/)) | tool mass, process forces, boss positions | ports, envelope, nozzle offset direction |
| ARM-ATC ([MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/)) / ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | master Ø ≤ 60 mm in the corridor; descent ≤ 2 mm/s; unlatch only on SEATED | release force, rocking release, corridor |
| ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)) / ICD-03 | paddle neck ≤ H_w + 20.7 under the dock | dock-empty rule (R15) |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | ID ADC input, I²C for the Hall, tool-rail switch | sensor and ID lines |
| ELC-MCB ([MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)), ELC-TMB ([MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/)) | harness endpoints | pin-out |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | dock state machine (R15) | Hall states |

## Interfaces

| Interface | Reference | Content for PRS-DCK |
|---|---|---|
| Tool ↔ dock | ICD-02 | coupling, preload, 12-pin and 20-pin connectors, ports, envelope, WP, tool ID |
| Bridge ↔ dock | ICD-08 8.7 | mount, position, keep-outs |
| Wafer hand-off | ICD-03 | dock empty during a PRS hand-off; paddle corridor |
| Arm changer | ICD-04 | tool plate above the ball plate; master corridor |
| Utilities | ICD-07 | U1 vacuum, U2 air, 4 mm PU to the PRS utility block |

## Open questions
See `02-design/design.md` section 8; they are listed with a recommended answer in the PR.
