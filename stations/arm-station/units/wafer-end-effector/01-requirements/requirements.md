# ARM-WEE · Wafer end effector (fork paddle) — Requirements

| | |
|---|---|
| Unit | ARM-WEE, Plane: [MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/) (ARM-WEE), gate M3 |
| Source | plan.md v1.2 6.2.3 (R01–R05, controlled copy below, unchanged), refined here with R06–R18 |
| Interfaces | ICD-03 (wafer hand-off: §3.1 wafer, §3.2 paddle, §3.3 seats, §3.4 motion and path rule), ICD-04 (§4.3 interface T, §4.5 U1 vacuum, §4.6 rack), ICD-02 §2.3 / §2.7 (tool mass, ID code), ICD-07 §7.5 (V6 paddle valve, S5 paddle sensor), ICD-01 §1.3 (RCK zone) |
| Inputs | ARM-ATC design (PR #58: ATC-TP standard plate Ø50 + lugs to Ø56, 4 × M3 on a 30 mm square, keep-out Ø49 to 7.0 mm under T, 5° wedge, U1 at Fm (−6, 6), fork ID 22 kΩ); ARM-INT design (PR #34: fork −30° crank, 30° pitch, wafer centre 170 mm ahead of and 60 mm below the flange, fork ≤ 0.18 kg, ≤ 1.0 m/s² with a wafer); hand-offs: PRS-CHK (PR #15), CTS-SPN (PR #51), WET-EXH (PR #50), CUR-HOT (PR #53), FRM-ENC (PR #56); plan.md 6.2 (B601-DM 1.5 kg rated) |
| Author | agent:claude-arm-wee, 2026-12-14 |

Verification: T test, A analysis, I inspection, D demonstration. Fp = paddle frame of ICD-03 §3.2 (origin under the
wafer centre in the pad-top plane, +Y toward the tine tips). Fm = ARM-ATC tool frame (origin at interface T).

## Requirements from plan.md 6.2.3 (targets unchanged)

| ID | Requirement | Target | Interface | Ver. |
|---|---|---|---|---|
| ARM-WEE-R01 | Form | fork paddle, milled from 4 mm 6061 (Carvera), ≤ 3 mm thick at the tines, inner span 86 mm (DR-04) | ICD-03 §3.2 | I |
| ARM-WEE-R02 | Contact | 3 PEEK vacuum pads within the 3 mm edge exclusion; no other contact | ICD-03 §3.1, §3.2 | I |
| ARM-WEE-R03 | Retention | vacuum ≥ 50 kPa; holds wafer at 1 g lateral with factor 3; vacuum loss detected ≤ 50 ms | ICD-04 §4.5, ICD-07 §7.5 | T |

R03 is verified by a lateral pull test at 50 kPa (≥ 0.283 N before slip), added at the design review (2026-12-14) because the slot-only bound of the retention calc is × 1.7.
| ARM-WEE-R04 | Cleanliness | no particles added > 10 per wafer ≥ 1 µm (inspection under microscope) | ICD-03 §4 | T |
| ARM-WEE-R05 | Flatness | tine sag ≤ 0.3 mm loaded | ICD-03 §3.2 | T |

## Refinements added by this unit (no plan target weakened)

| ID | Requirement | Target | Source / interface | Ver. |
|---|---|---|---|---|
| ARM-WEE-R06 | Paddle geometry (ICD-03 binding) | inner span 86.0 +0.2/−0; tines \|x\| 43–53 in Fp; ≤ 3.0 mm incl. pads over the whole footprint (tines and root), pad tops 0.5 above the paddle; every root part at y ≤ −44 within \|x\| ≤ 53; tine tips at y ≤ +30 (the value CTS-SPN and CUR-HOT designed their channels and retreats to); pads at (±45.5, 16.8) and (0, −48.5) | ICD-03 §3.2, §3.3; cts_params / cur_params `TINE_TIP_Y` | I |
| ARM-WEE-R07 | Pose on the arm | with the fork coupled, the pad-top plane is level and the wafer centre is 170 mm ahead of and 60 mm below the flange-face centre along the paddle heading, flange pitched 30° down and yawed −30° (ARM-INT allocation), through ARM-ATC's 5° wedge plate; paddle tilt to the flange ≤ 0.3° (taught out to the ICD-03 1° at release) | ARM-INT design §4.3, `arm_model.FORK_*`; ARM-ATC review Q7 | I, A |
| ARM-WEE-R08 | Tool-changer interface | one ARM-ATC ATC-TP plate; fork parts inside Ø49 down to 7.0 mm under interface T; vacuum through U1 with a face seal; tool ID code 22 kΩ on the plate's pad PCB | ICD-04 §4.3, §4.5; ARM-ATC R14; ICD-02 §2.7 | I |
| ARM-WEE-R09 | Under the PRS dock | at the PRS hand-off and its A = 15 mm approach, every fork part over station y −100…−25, \|x\| ≤ 60 stays ≤ H_w + 20.7 (2 mm under the dock bar) | ICD-03 §3.2 (PRS-DCK R09, [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/)) | A, I |
| ARM-WEE-R10 | Contact rules | the fork touches the wafer only on the backside at r 47–50 (land), never the polished / film face; contact only by vertical place and pick (no sliding during a hand-off); wafer centre offset up to ±0.4 mm keeps the land at r ≥ 47 and the vacuum slot sealed | ICD-03 §3.1, §3.4 | I, A |
| ARM-WEE-R11 | Hot wafers | place and pick a wafer at ≤ 115 °C (soft bake) and ≤ 60 °C (cure pick), dwell ≤ 10 s over the 115 °C plate; every fork material stays below its rating and the paddle below 40 °C | ICD-03 §3.4 CUR row; CUR-HOT-R04; DR-06 | A, T |
| ARM-WEE-R12 | ESD / static | wafer-contact surfaces static-dissipative, 1 × 10⁵ – 1 × 10⁹ Ω to ground; the fork bonded to the arm ground (ICD-02 pin 2) | ANSI/ESD S20.20 practice; ICD-02 §2.4 | T |
| ARM-WEE-R13 | Mass | fork incl. its ATC-TP plate ≤ 180 g (ARM-INT allocation; ICD-02 cap 250 g) | ARM-INT design §4.3 / D1; ICD-02 §2.3 | I |
| ARM-WEE-R14 | Arm reach and clearance | every hand-off path (approach with the wafer, release, retreat, lift; ICD-03 §3.4) with the designed fork and the wafer as bodies: ≥ 20 mm to other stations and enclosure bodies, ≥ 30 mm to the walls, joint margin ≥ 10°, σ_min ≥ 0.10, along the whole path in ≤ 4 mm steps (ARM-INT model); retreats sized to the paddle | ICD-03 §3.4 path rule ([MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/)); ARM-INT study rules | A |
| ARM-WEE-R15 | Vacuum circuit | at the paddle sensor S5, wafer and no wafer differ by ≥ 30 kPa; loss of one pad detected ≤ 50 ms (R03); release (pads above −5 kPa(g)) ≤ 300 ms after V6 vents | ICD-07 §7.5 (V6, S5); ARM-INT `ARM_E06` | A, T |
| ARM-WEE-R16 | Rack | the fork rests in its ARM-RCK cradle under gravity on an exact-constraint set (DR-02) with its centre of mass inside the support triangle; the master couples from above (ICD-04 §4.6); the hanging fork keeps ≥ 20 mm from other stations | DR-02; ICD-04 §4.6; ICD-02 §2.8 | A, D |
| ARM-WEE-R17 | Fabrication (rev 1) | every made part milled on the owner's Carvera Air (route mill-carvera: 300 × 200 × 130, 6061 / PEEK, 1/8 in shank tools, pockets ≤ 4 × tool Ø, internal radius ≥ 0.8); the rest COTS | owner rule 2026-12-14; plan.md 5.1, DR-08 | I |
| ARM-WEE-R18 | Safety and compliance | IEC/UL 61010-1: no electrical parts on the fork except the ground lead; no sharp edges; hot surfaces; strength factor ≥ 3 on yield for every load case at 3 g | ADR-0020; DR-10 | A, I |

## Dependencies

| On | What ARM-WEE needs | Status |
|---|---|---|
| ARM-ATC ([MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/)) | ATC-TP plate for the fork with a Ø1.5 U1 bore and a flat underside seal face, and a ground connection from the pad PCB GND to the fork; 22 kΩ ID | design passed (PR #58); plate change requested (design Q2) |
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | fork pose allocation, `pick` / `place` and `ARM_E06`, re-taught WET and WIO paths, S5 tee on the forearm | design passed (PR #34); path changes requested (design Q3, Q5) |
| ARM-RCK ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)) | cradle with 3 balls under the fork's vees and a hanging bay for the paddle | not designed (design Q4) |
| WIO-CAS ([MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/)), WIO-PAL ([MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)) | seat positions that keep the wafer off the front wall and the fork off CUR; cassette wafer centring ≤ ±0.4 mm | not designed (design Q5, Q6) |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | V6 (3/2 exhausting) and S5 analog input | requested in ICD-07 §7.5 |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-03 §3.2 / §3.4 updates (tine tip, pad shape, retreats), plan.md 6.2.3 copy of R06–R18 | design Q1–Q7 |

## Open questions

None block the requirements gate. The design questions (Q1–Q8) are in `02-design/design.md` §11 with recommendations.
