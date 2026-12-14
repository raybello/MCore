# ELC-MCB · Design review

Plane: [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/) (ELC-MCB). Owner action item: [MCORE-89](https://plane.raybello.com/voltpak/browse/MCORE-89/).

| Field | Value |
|---|---|
| Design commit | design gate 2026-12-13; review revision in PR #32 |
| Reviewers | raybello (owner), decided by the Project Manager under owner delegation; review revision by agent:claude-elc-mcb |
| Date | 2026-12-14 |
| Outcome | **Approved** on 2026-12-14 by the Project Manager under owner delegation, with Rev B accepted at block level (M1 uses Rev A; the Rev B schematic is a v1.0 task before M3). The design was revised to the decisions below (`02-design/design.md` "Changes since the 02-design gate", M1–M11). No KiCad, gerber or tray geometry changed. |

## Findings and resolutions
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) Rev B is specified to block level only; no captured schematic yet | M | **Accepted for review at block level.** M1 runs on Rev A; Rev B schematic and layout are a v1.0 task before M3 | PR #32 |
| A2 | (agent pre-review) Tool connector pin budget for θ motor + MT6835 + Hall I²C | H | 12-pin per ICD-02 2.4 absorbed (R11, M3): θ to MCB-B, Hall I²C to MCB-A. **New:** the PRS-DCK pin-out leaves no CS contact, and the shared SIG lines need a buffer on MCB-B (enabled only with the nozzle tool); intake [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/) | PR #32 |
| A3 | (agent pre-review) Motor coil R values are catalogue typicals | M | NEMA 11 coil data from the PBC call [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/); `motor_current.py` re-run on receipt; caps stay provisional | PR #32 |
| A4 | (agent pre-review) 3 BOM lines without LCSC numbers; CPL rotations unverified | M | J5 C131334, C1–C3 C1579331 (alt C89786), J1–J3 C5116483 filled via `v4_extract.py`; the owner checks the CPL preview when placing ORD-009 ([MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/)) | PR #32 |
| A5 | (agent pre-review) No ICD for 24 V / safety-OK / fault | M | ICD-09, drafted later by PGM-REQ: intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/) | PR #32 |
| 6 | Two drafts for the same JLC boards (`long-lead-order-draft.md` and ORD-009), with wrong board sizes in ORD-009 | M | One order, ORD-009: control × 5 (PCBA on 2), encoder × 5, ball-joint plate × 15; sizes from the gerbers (64 × 85, 36 × 36, ≈ 20 × 8 mm, all < 100 × 100); the duplicate is retired | PR #32 |
| 7 | ICD-06 fault 50 "VM undervoltage" needs VM sensing that Rev B did not have | M | R15 added: GPIO28 divider, trip at 80 % of nominal (9.6 V / 4.8 V); NTC to GPIO29 | PR #32 |
| 8 | Fine-stage current factor 0.4 not in the power/heat numbers | L | MCB-A VM power 13.0 → 3.2 W (4.5 W at 6 V); drivers 0.83 W; Rev B board-A buck ≥ 1.5 A. PRS-FST §F quotes 0.71 A at 0.4 because it leaves out the 2 × 0.5 Ω switch resistance; this calc includes it (0.53 A), so PRS-FST's heat figure is the conservative one | PR #32 |
| 9 | Power budget D3 (1156 W peak) | L | Both boards ≤ 22.3 W of the 60 W "stages" allocation | PR #32 |
| 10 | v4 J5 I²C labels swapped against the RP2350 (GPIO16 = SDA) | L | Rev A harness: sensor SDA on the pin labelled SCL ([MCORE-97](https://plane.raybello.com/voltpak/browse/MCORE-97/), [MCORE-99](https://plane.raybello.com/voltpak/browse/MCORE-99/)); Rev B renames the nets; `i2c_hall_timing.md` corrected | PR #32 |

## Decisions (Project Manager under owner delegation, 2026-12-14)
| # | Question | Decision |
|---|---|---|
| D1 | Rev B depth for review | Block-level spec accepted; Rev B schematic before M3 (v1.0). |
| D2 | Rev B MCU and USB | Chip-down RP2350A with ADuM3160 isolated USB (risk R31). |
| D3 | Board orders | One JLC order (ORD-009); duplicate draft retired; LCSC numbers filled; placing it and the CPL check are owner item [MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/). |
| D4 | NEMA 11 coil data | From the PBC call [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/); re-run `motor_current.py` on receipt. |
| D5 | ICD-09 | Drafted later by PGM-REQ; intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/). |
| D6 | Tool connector | 12-pin per ICD-02 2.4; θ motor + MT6835 on MCB-B, scribe Hall I²C on MCB-A; CS and buffer rule to PGM-REQ ([MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/)). |
| D7 | Fault 50 | Rev B measures VM (R15). |
| D8 | Requirements | requirements.md brought to v1.2. |

Owner-only items: no new `[YOU]` item. ORD-009 placement and the CPL preview are added to [MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/); the coil data question is on [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/).
