# SAF-HAZ · Design review

| Field | Value |
|---|---|
| Design | 02-design as passed plus the 03-review changes below, branch `MCORE-46-frm-bas-saf-haz-review` |
| Plane | [MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/) (SAF-HAZ); owner review item [MCORE-91](https://plane.raybello.com/voltpak/browse/MCORE-91/) |
| Reviewers | raybello: owner decisions 36–37; Project Manager under owner delegation for the rest; agent pre-review by agent:claude-saf-haz |
| Date | 2026-12-14 |
| Pull request | see `03-review/GATE.md` evidence (one PR with FRM-BAS, titled `[MCORE-46]`) |

**Design review approved on 2026-12-14.** Two decisions are the **owner's** (36, 37); the others were taken by the
Project Manager under the owner's delegation. The residual risks are accepted now that decision 36, SF-13 and the
215 °C cutoff are plan requirements. The 03-review gate is passed and the unit moves to build.

## Owner decisions (2026-12-14)

| # | Decision | Applied in |
|---|---|---|
| 36 | **Arm stop and development mode.** The arm alone gets a **Cat 1** stop; the front doors stay **locked until the arm is parked**. A **development mode** lets the arm run with a door open: selected in the desktop software but enabled only by a **hardware key switch**, arm speed **≤ 250 mm/s**, **hold-to-run** enabling button, **every use logged**, and the **wet/chemistry permit never available** in that mode (consistent with ADR-0014, safety in hardware). | **ADR-0019** (accepted); plan.md SYS-016, ELC-PWR-R03, FRM-ENC-R02, v1.2 change log row 12, section 14 #36; `00-program/requirements/system-requirements.md` SYS-016 + change log; `interlocks.md` SF-01, SF-02, SF-11, new SF-14, IT-11, new IT-14; FMEA M-01, M-02, M-03, new SW-04 |
| 37 | **M4 "TV-1 built unattended" = zero touches with an operator present; no unattended chemistry before the M5 safety sign-off.** | plan.md 10.2 M4, v1.2 change log row 13, section 14 #37; FMEA U-01; design.md chosen design 5 |

**B601-DM brake question (confirmed from Seeed's docs, 2026-12-14):** none of Seeed's sources (product page, wiki,
GitHub README/BOM `DM4310(V4) ×4, DM4340P(V4) ×3`) nor Damiao's 2025 catalogue and DM-J4340P-2EC manual list a holding
brake or a brake variant; static loads are held by motor torque (Seeed performance test: 1.5 kg at full reach held
3 min before motor 2's over-temperature protection). Seeed's only safe-stop guidance is a software return to a rest pose
before disabling. The arm is treated as **brakeless**; sources in ADR-0019. Intake
[MCORE-69](https://plane.raybello.com/voltpak/browse/MCORE-69/) answered.

## Project Manager decisions (owner delegation, 2026-12-14)

| # | Decision | Applied in |
|---|---|---|
| PM1 | **Compliance path ADR filed** from `compliance-path.md` as **ADR-0020, status proposed**; the owner accepts it later ([MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/)). | `00-program/decisions/ADR-0020-compliance-path-v1-0.md`, decisions README; compliance-path.md header and §5 |
| PM2 | **SF-13 heat/smoke detector is an ELC-PWR safety input** on the MAIN relay. | plan.md ELC-PWR-R03, change log row 14; interlocks.md SF-13, IT-13 (now ✓ at M3); FMEA F-02, U-01 |
| PM3 | **EBR solvent is PGMEA-based** (CTS-SPN-R04, ICD-07 V10). | plan.md CTS-SPN-R04, row 16; ICD-07 V10; calc 1/4; sds-library C3, new C9 |
| PM4 | **CUR-HOT-R01 cutoff 215 °C** (100 °C under the 315 °C PGMEA AIT). | plan.md CUR-HOT-R01, row 15; calc 4 PASS; FMEA F-04; IT-08 |
| PM5 | **Pressure-pot relief ≤ 0.7 bar(g)** in ICD-07 §7.5, with the normally-open vent. | ICD-07 §7.5 + change log; interlocks SF-12; calc 7 |

## Absorbed changes since the 02-design gate

| # | Change | Applied in |
|---|---|---|
| A1 | SYS-018 is **1.5 kW** (v1.1): compliance text and rating plate. | compliance-path.md §1, §4; ADR-0020 |
| A2 | SYS-024 **170 kg**: FMEA S-03 rewritten (was "cell mass ≤ 90 kg"), new S-04 moving/lifting and S-05 tip-over; **30 kg PRS station** (34.74 kg loaded) two-person lift. | FMEA S-03…S-05; calc 8 (NIOSH 23 kg per person); SOP S7 |
| A3 | **Compressor off the cell** (ADR-0017): P-01 at the 5 bar(g) customer supply; stored pressure P-03; lockout/tagout at the lockable inlet shut-off; air connect/isolate SOP. | FMEA P-01, new P-03; calc 7; SOP S6; ICD-07 §7.5 (inlet shut-off as isolation point); FRM-BAS-R16 reserves its space |
| A4 | **PC panels** (FRM-ENC-R01, ADR-0017): 4 mm solid PC doors/window as the fragment barrier (M-06); two-wall PC flammability (F-03). | FMEA M-06, F-03 |
| A5 | **WET PERMIT, brushless fan, WET-BNC-R07/R08** are adopted (plan v1.1 row 12): moved from "proposed" to adopted; FMEA rows re-rated. | FMEA SW-01, F-01; interlocks §1; design.md R05; requirements open questions 2 and 5 |
| A6 | **Chuck vacuum decision 31** (V1 3/2 exhausting) vent behaviour: PRS chuck vents on any trip (M-09); spin chucks must hold vacuum while the rotor coasts (M-10, V8/V11). | FMEA M-09, M-10; design.md ICD-07 |
| A7 | Requirements R04, R05 to current plan wording. | `01-requirements/requirements.md` |

FMEA after the review: **49 rows, 39 HIGH before mitigation, 0 HIGH after** (`calcs/fmea_build.py`).

## Residual risks (accepted)
Accepted by the Project Manager under owner delegation now that owner decision 36, SF-13 and the 215 °C cutoff are in
(list in `02-design/fmea.md`, "Residual risks"): M-03 brakeless arm on a total 24 V loss; C-09, S-01…S-05 rely mainly on
PPE and SOPs; F-01 relies on the wet-zone layouts. If a unit does not build its safety function, the named rows return
to HIGH and this review is reopened.

## Open items handed to other units (not blocking this gate)
* ICD-06 safety-state message (PGM-REQ, [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)).
* V8/V11 spin-chuck valves hold vacuum when de-energised (CTS-SPN, WET-BNC; M-10).
* UL 94 rating of the two-wall PC at its wall thickness (FRM-ENC; F-03); wet-side e-stop (FRM-ENC).
* Pot relief valve flow sizing (WET-BNC; calc 7).

## 04-build entry conditions
1. ELC-PWR, FRM-ENC and ARM-INT carry SF-11, SF-13, SF-14 and the Cat 1 arm output in their own requirement files
   (plan.md is updated; the unit copies follow at their next stage pass).
2. IT-14 is added to the M3 commissioning record template (GTM-DOC).

## Pre-review findings (agent)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | CUR-HOT 220 °C cutoff only 95 °C under the PGMEA AIT | H | PM4 | this PR |
| P2 | B601-DM has no documented brake; Cat 0 drops the arm | H | owner decision 36, ADR-0019 | this PR |
| P3 | No fire detection for unattended runs | H | PM2; owner decision 37 | this PR |
| P4 | S-03 still quoted the v1.0 90 kg cell cap | M | A2 | this PR |
| P5 | Compressor removal left air isolation and stored pressure unaddressed | M | A3 | this PR |
| P6 | Compliance text still said ≤ 1.2 kW | L | A1 | this PR |
