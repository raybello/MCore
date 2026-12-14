# ARM-WEE · Design review

| Field | Value |
|---|---|
| Unit | ARM-WEE, Plane: [MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/) (ARM-WEE) |
| Design reviewed | `02-design/` at 04922c3 (PR #61, agent design gate), then the review changes in the same PR |
| Reviewers | Project Manager under owner delegation (gate signed `raybello`). Owner item [MCORE-183](https://plane.raybello.com/voltpak/browse/MCORE-183/) was approved by the Project Manager and released |
| Agent pre-review | agent:claude-arm-wee, 2026-12-14 (findings P1–P9 below). It is not an approval |
| Date | 2026-12-14 |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | Retention: × 3.6 on 1 g on the effective vacuum area, but × 1.7–2.7 on the slot-only bound (R03 asks × 3) | M | **Accepted with a test (PM):** a lateral pull test at 50 kPa (≥ 0.283 N before slip, 10 pulls on 3 wafers) in 05 settles it; fallback 6.6 × 1.0 slot or higher vacuum (design §8, §12; requirements R03 note) | this PR |
| P2 | WET spin-etch: ARM-INT's 130 mm retreat fails harder with the real paddle (−3.8 mm into the CTS lid) | H | **Closed (Q3):** heading 166°, 60 mm retreat, lift 40 (score 0.11, opening margin 6.2 mm); ARM-INT intake [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/), relates to [MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/) | this PR |
| P3 | WIO seats at y 80 put the wafer on the front enclosure wall | H | **Closed (Q5):** WIO-PAL (240, 120), WIO-CAS (130, 120) with seats z 180–220; intakes [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/), [MCORE-184](https://plane.raybello.com/voltpak/browse/MCORE-184/) | this PR |
| P4 | The fork hangs 169 mm under its plate in the rack and leaves the RCK zone | M | **Closed (Q4):** slot 5 at yaw 90, bay x 132–314, y 186–264 to deck z 28; ARM-RCK intake [MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/), ICD-01 change via PGM-REQ | this PR |
| P5 | PRS approach A 15: wafer 4.0 mm under the bridge plate at its lowest height | L | **Closed (Q1):** A 15 → 10 in ICD-03 §3.4 (PGM-REQ [MCORE-184](https://plane.raybello.com/voltpak/browse/MCORE-184/)) | this PR |
| P6 | ATC-TP has no U1 bore and the plate is anodised (no ESD ground) | M | **Closed (Q2):** ARM-ATC adds the bore, seal face and a GND point ([MCORE-185](https://plane.raybello.com/voltpak/browse/MCORE-185/)) | this PR |
| P7 | Cassette pick: edge-band contact holds only for a wafer within ±0.4 mm | L | **Closed (Q6):** WIO-CAS requirement ([MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/)) | this PR |
| P8 | BOM $97 vs the $45 allocation | M | **Decided (Q8):** S5 + restrictor ($18) move to the ELC-IOB budget → **$79**; ESD PEEK kept; the +$34 goes into the MV cost-down study (`allocations.py` OVERRUNS) | this PR |
| P9 | Bought-part data UNVERIFIED (ESD PEEK grade, polyimide film seal, μ PEEK/Si, wafer bow) | M | Open build items OI-1…OI-4, checked before any order | this PR |

## Decisions (Project Manager under owner delegation, 2026-12-14)

| # | Decision | Applied in |
|---|---|---|
| Q1 | ICD-03 §3.2/§3.4: tine tips +28, stadium pads 8 × 2.2, minimum retreat 55 mm, PRS approach A 10 | PGM-REQ intake [MCORE-184](https://plane.raybello.com/voltpak/browse/MCORE-184/) |
| Q2 | ATC-TP for the fork: U1 bore + seal face, GND point | ARM-ATC intake [MCORE-185](https://plane.raybello.com/voltpak/browse/MCORE-185/) |
| Q3 | WET path: heading 166°, 60 mm retreat, lift 40 | ARM-INT intake [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/) |
| Q4 | Rack slot 5 at yaw 90 with the hanging bay; 3 balls under the vees | ARM-RCK intake [MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/); ICD-01 via [MCORE-184](https://plane.raybello.com/voltpak/browse/MCORE-184/) |
| Q5 | WIO-PAL (240, 120) −75° retreat 70; WIO-CAS (130, 120) seats z 180–220, −110°, retreat 90 | WIO intake [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/); ARM-INT [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/) |
| Q6 | Cassette centres wafers within ±0.4 mm for the first pick | WIO intake [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/) |
| Q7 | S5 + Ø0.3 restrictor on a forearm tee ≤ 0.35 m from U1; V6 3/2 exhausting | ARM-INT [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/); ELC-IOB allocation |
| Q8 | Cost: $79 vs $45; S5 to ELC-IOB (+$18 there); +$34 into the MV study | `bom.csv`, `00-program/bom/calcs/allocations.py`, `cost-allocations.md` |
| Added | Retention pull test at 50 kPa in 05 (≥ 0.283 N before slip) | `02-design/design.md` §12, requirements R03 note |

**Result: approved; the unit advances to build.**
