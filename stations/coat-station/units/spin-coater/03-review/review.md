# CTS-SPN · Design review

| Field | Value |
|---|---|
| Unit | CTS-SPN, Plane: [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN) |
| Design commit | 02b8cd2 (`02-design/` as passed by the agent design gate) |
| Reviewers | the owner (gate 03-review is human-only); design questions Q1–Q10 go to the Project Manager |
| Agent pre-review | agent:claude-cts-spn, 2026-12-14. **This is not an approval.** |
| Date | |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | The coater's own 60 mm paddle retreat brings the arm elbow to 12 mm of the WET arm-side wall (ARM-INT rule ≥ 20 mm). ARM-INT's own allocation (510, 775) goes 8.4 mm into the wall on the same straight-line path; its end-point check does not see path interferences. | H | Q1: accept 12 mm as a taught corridor at ≤ 20 mm/s; Intake to ARM-INT for a path check of every hand-off | 02b8cd2 |
| P2 | Spin chucks lose the prealigned flat angle; the index gives ±15° (paddle-safe) but not the ±0.5° SW-VIS needs at the PRS. | M | Q2: re-prealign at WIO-PAL after the bake (SW-ORC flow) | 02b8cd2 |
| P3 | The bowl comes to 5 mm of the enclosure back inner face; ICD-01 1.5 asks ≥ 30 mm. The rule cannot be met by any Ø154 bowl in the 200 mm deep zone. | M | Q3: PGM-REQ amends ICD-01 1.5 for CTS | 02b8cd2 |
| P4 | The coater needs a 15 m³/h solvent exhaust that ICD-07 does not have; it takes 15–47 % of the FFU supply. | M | Q4: branch into WET-EXH through a second deck pass-through; FRM-ENC balance | 02b8cd2 |
| P5 | Several bought-part data are not verified: BLD-305S features and size (OI-1), motor rotor inertia and mass (OI-2), lip-seal friction and leak (OI-3), bearing ratings, belt rating, S1813 viscosity. | M | Large margins (torque 7.1×, vacuum 4.7×, dispense 1.8×) absorb them; each is checked at 04-build before the parts are machined | 02b8cd2 |
| P6 | The fragment containment number (2.3×) is a screening shear-plug estimate with an assumed PP shear strength and contact size. | M | Deliberate-break test at 6000 rpm with the lid closed in 05 (IEC 61010-1 7.7); 4 mm PC doors are the second barrier | 02b8cd2 |
| P7 | R05 (±3 % thickness) has no measuring method in the cell yet. | M | Q8: decide at 05 (reflectometer or lab measurement) | 02b8cd2 |
| P8 | The ICD-06/07 additions (V20, lock output, zero-speed AND, second signal connector) raise the IOB I/O count (open conflict G-17). | L | Q6: PGM-REQ folds them into ICD-06/07 with ELC-IOB | 02b8cd2 |
| P9 | The cell render still shows the CTS-HOT envelope over the coater: its placement entry belongs to the PGM-REQ scope-change PR. | L | Removed by that PR; not touched here | 02b8cd2 |

## Owner decisions

(to be filled by the owner)
