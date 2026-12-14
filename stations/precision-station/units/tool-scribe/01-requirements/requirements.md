# PRS-T1S · Scribe tool (force-controlled diamond tip) — Requirements

Seeded from plan.md 6.1.7 on scaffold. This file is now the controlled copy for this unit.
Refined 2026-12-13 by agent:claude-prs-t1s (MCORE-28). R01 is updated to plan.md v1.1 (change 20:
resolution 0.5 → 0.1 mN). No plan.md target is weakened: R01–R09 keep their plan.md wording, with
clarifications in the notes. R10–R15 are added; IDs are never renumbered.

## Concept (plan.md 6.1.7)
A diamond conical stylus (90°, tip radius 2–5 µm) sits on a parallel-blade flexure. A 3D Hall sensor
(TMAG5273 class) facing a magnet on the moving block reads the deflection, and force = k·δ. The fine stage Z
closes the force loop (FW-MOT). The tool only has to cut **resist** (1.2–1.5 µm, S1813 class) cleanly down to
the metal; the etch does the rest (ADR-0008, ADR-0009).

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T1S-R01 | Force range / resolution | 1–100 mN / ≤ 0.1 mN (±10 % regulation at the 1.7 mN resist-cut force, PR #1 C5) | T |
| PRS-T1S-R02 | Force regulation while scribing at 0.5–5 mm/s | ±10 % of set-point | T |
| PRS-T1S-R03 | Flexure | stiffness 50–200 N/m vertical; lateral stiffness ≥ 50 × vertical; blades COTS 0.1 mm 301 SS shim clamped in milled blocks | A, T |
| PRS-T1S-R04 | Geometry | last 5 mm of stylus vertical; tip within 0.3 mm of optical axis; body clear of the objective | I |
| PRS-T1S-R05 | Line quality | resist fully cleared to metal over 100 % of a 1 m test path; edge roughness ≤ 1 µm RMS | T |
| PRS-T1S-R06 | Line width | 3–8 µm at nominal force (characterised vs. force in PRC-RCP) | T |
| PRS-T1S-R07 | Tip life | ≥ 50 m of scribing before width grows > 20 %; tip swap ≤ 5 min with re-calibration | T |
| PRS-T1S-R08 | Overload | mechanical stop protects the tip at 300 mN | T |
| PRS-T1S-R09 | Mass | ≤ 120 g | I |
| PRS-T1S-R10 | Dock and arm interface | 3 × Ø6 mm balls on the ICD-02 Ø40 mm ball circle, magnetic preload target, flat contact pads for the 12-pin tool connector (ICD-02 2.4), ICD-04 tool plate on top; ID resistor 1 kΩ (ICD-02 2.7, code 1) | I |
| PRS-T1S-R11 | Electrical | runs from the +5 V pin only, ≤ 50 mW; I²C on SIG1 (SDA) / SIG2 (SCL), data-ready on SIG3 (ICD-02 2.4); no +24 V and no motor pins used | T |
| PRS-T1S-R12 | Force sample rate | force reading available at ≥ 2 kHz to MCB-A (FW-MOT-R04) and streamable at 200 Hz (FW-MOT-R06) | T |
| PRS-T1S-R13 | Lateral tip stiffness | tip lateral deflection ≤ 0.5 µm under the scribe drag force at any set-point ≤ 20 mN | A, T |
| PRS-T1S-R14 | Working-point calibration | tip position in the camera frame found to ≤ 1 µm after every docking and every tip swap (plan.md 6.1) | T |
| PRS-T1S-R15 | Handling safety | a tip guard covers the stylus whenever the tool is off the dock (hazard S-01, SAF-HAZ FMEA) | I |

### Notes and clarifications (do not change the targets above)

* **R01** — *Range*: set-points 1–100 mN are regulated. *Resolution*: a 0.1 mN set-point step is resolved,
  i.e. the 1σ noise of the force reading in the 200 Hz telemetry band (FW-MOT-R06) is ≤ 0.033 mN
  (0.1 mN ≥ 3σ). The ±10 % at 1.7 mN is the R02 regulation band (±0.17 mN).
* **R02** — Regulation = deviation of the force read by the calibrated sensor from the set-point, 3σ over ≥ 30
  samples (plan.md 4), at 0.5, 2 and 5 mm/s, on a levelled wafer. Absolute force accuracy (sensor against a
  reference) is a separate calibration item, verified against a 1 mg balance.
* **R03** — "Vertical" = along Z (the scribe force axis). "Lateral" = both in-plane axes X and Y.
* **R04** — "Tip within 0.3 mm of the optical axis" is the designed position at the focal plane, after the dock
  shim adjustment. "Clear of the objective" = the ICD-02 2.3 under-objective envelope: tool parts between wafer
  + 1.0 mm and objective front − 2.0 mm, except the last ≥ 5 mm of stylus. A vertical stylus coaxial with the
  objective hides its own contact point from the camera (design calcs I); the tip position is therefore found
  by R14, and live viewing covers the line from about 0.4–0.6 mm behind the tip.
* **R05** — "Metal" is Cr/Au on batch 2 wafers. On the batch 1 bare Si trial wafer the same criterion is
  applied to Si (resist cleared to the substrate); this is a design-validation trial, not the verification.
* **R06** — "Nominal force" = the force chosen by the PRC-RCP DOE for the stylus fitted. The bare-Si trials
  (`02-design/scribe-trials.md`) produce the first width-vs-force curve.
* **R07** — Width measured at the nominal force with the PRS-OPT 10× objective; "tip swap" = cartridge swap
  plus the R14 calibration, operator time.
* **R08** — The tip never carries more than 300 mN: a force limiter lets go below 300 mN whatever the stage does;
  the flexure has hard stops so the blades are never overstressed.
* **R10** — Ball positions, preload and pin-out are ICD-02 (owner decision 2026-12-13: 12-pin connector). Dock
  face height and the ball-circle position relative to the optical axis are `TBD-PRS-DCK` (ICD-08 8.9 item 4);
  this unit proposes them in its design.
* **R13** — Drag force = friction plus ploughing; design value ≤ 0.5 × normal force (assumption, measured in the
  trials). The deflection is direction dependent and would show as a trace offset; 0.5 µm is 10 % of the
  SYS-006 ±5 µm registration budget.

## Dependencies

| Unit / item | What PRS-T1S needs from it | What it needs from PRS-T1S |
|---|---|---|
| PRS-DCK (MCORE-27) | vee seat, 20 ± 2 N magnetic preload, 12-pin spring-pin connector, dock face height and position, shims to put the tip within 0.3 mm of the axis | ball/pad/target positions (R10), tool envelope and reach (design), mass (R09) |
| PRS-FST (MCORE-24) | Z resolution 50 nm (R02), Z stiffness (R05), Z work zone ±6 mm (R01) | force signal for the Z loop |
| FW-MOT (MCORE-52) / ICD-06 | `M100 S L K` force loop ≥ 2 kHz, `M101`, `M110` telemetry; tare at contact; Z limit after contact (design) | sensor register map, sample rate, calibration constants (R12) |
| ELC-MCB (MCORE-49) | MCB-A J5 I²C with 2.2 kΩ pull-ups (Rev B header, `calcs/i2c_hall_timing.md`) | bus load ≤ 1 device + cable (R11) |
| PRS-OPT (MCORE-26) | 10× NA 0.28, WD 34 mm, Ø34 barrel; tool keep-out (OPT-R15) | tool envelope under the objective (R04) |
| ARM-ATC (MCORE-33) / ICD-04 | tool plate geometry and mass | mounting pattern on the ball plate |
| ARM-RCK (MCORE-35) | rack cradle (ICD-02 2.8) | tip guard (R15) |
| PRC-RCP (MCORE-58) | DOE on coated wafers for nominal force/speed (R06) | bare-Si trial results (`02-design/scribe-trials.md`) |
| CTS-SPN (MCORE-38) | resist coat on the bare trial wafer (by hand for the trials) | — |
| PGM-BOM (MCORE-62) | ORD-010 stylus order (LL-11), bare wafer (LL-08a) | stylus specification (design) |

## Interfaces

| Interface | Reference | Content for PRS-T1S |
|---|---|---|
| Tool ↔ dock / rack | ICD-02 | balls, preload target, 12-pin pads, tool ID, envelope, working point |
| Tool plate ↔ arm changer | ICD-04 | tool plate on top of the ball plate; 12-pin pass-through (same pin numbers) |
| Device protocol | ICD-06 | M100/M101/M110; force units mN |
| Station stack | ICD-08 8.2, 8.7 | wafer plane H_w, objective front H_w + 34, dock face (TBD-PRS-DCK) |

## Open questions

| # | Question | Resolution / status |
|---|---|---|
| Q1 | ORD-010 line LL-11 (Gesswein CP2 90°) is a grinding-wheel dresser point, 3/8 in × 2 in (Gesswein family page); its tip radius is not stated and the size cannot fit under the objective or meet R09/R03. | Design specifies a Ø1.0 (preferred Ø0.5) mm shank, 90°, R 2 µm and R 5 µm stylus and drafts an RFQ; owner decision in the PR. Order change to PGM-BOM via Intake. |
| Q2 | Dock face height and ball-circle position (`TBD-PRS-DCK`). | Proposed in the design (ball-centre plane H_w + 40 mm, ball-circle centre 60 mm from the axis on −Y); PRS-DCK to accept or change. |
| Q3 | Only 1 bare Si wafer is left for trials (owner decision 2026-12-13: 9 of the 10 go to batch 2). | Trial plan fits on one wafer with 4 strip/recoat cycles; 2 more bare wafers recommended as breakage spares (owner question in the PR). |
| Q4 | Direct live view of the tip contact is not physically possible with a vertical stylus on the optical axis (design calcs I). | R04 is met as written; R14 (touch-mark calibration) added. Owner to confirm at design review that viewing the line ≥ 0.4–0.6 mm behind the tip is acceptable. |
