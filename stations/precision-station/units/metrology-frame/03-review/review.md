# PRS-MFR · Design review

| Field | Value |
|---|---|
| Design | rev. B (plan v1.2), branch `MCORE-22-mfr-v1-2`; rev. A was PR #7 |
| Plane | [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/) (PRS-MFR); owner review item [MCORE-87](https://plane.raybello.com/voltpak/browse/MCORE-87/) |
| Reviewers | owner (human gate, open); agent pre-review below by agent:claude-prs-mfr |
| Date | 2026-12-14 (pre-review) |

The 03-review gate stays **open**: only the owner can pass it.

## What to review
`02-design/design.md` (section 0 lists every change from rev. A), `02-design/calcs/*_results.md`,
`02-design/cad/step/parts_report.md` (masses, clearance checks), `02-design/bom.csv`, and the 00-program rows this
revision touches: ICD-01 §1.3 PRS row, ICD-08 8.8 and 8.9-3, `00-program/requirements/calcs/mass_rollup.*`,
`00-program/bom/master-bom.csv` LL-21 and `cost-rollup.md`.

## Headline numbers
| Item | Result | Limit |
|---|---|---|
| R09 f1, nominal joints | 208 / 210 / 206 / 201 / **196** Hz at 260 / 272.5 / 285 / 297.5 / 310 mm | ≥ 200 Hz |
| R04 bridge tip δ, 0.5 N | 0.0050 µm worst | ≤ 0.2 µm |
| R06 frame share (incl. the 40 mm face offset) | 0.040 µm/°C; loop terms 0.70 | ≤ 1 µm/°C |
| R07 unit mass | 28.83 kg | ≤ 30 kg |
| Loaded station | 34.73 kg | ≤ 35 kg (ICD-01), 35.1 kg (FRM-BAS C4b) |
| R02 isolators | 4 × Sorbothane 0510120-70-10, 18.1 lb each, ≈ 8 Hz from static deflection | 8–15 Hz |
| Cell roll-up | 148.7–163.9 kg | ≤ 170 kg (SYS-024) |

## Questions for the owner (with recommendations)

| # | Question | Recommendation |
|---|---|---|
| Q1 | **f1 at the 310 mm setting is 196 Hz (model), 2 % under R09.** Every setting the ICD-08 stack tolerance can call for (H_w ± 6 → clear height 264–276 → setting 272.5 or 285) gives ≥ 206 Hz. | Accept as designed; R09 is verified by tap test at the setting actually used. If the tap test fails, fit the inboard foot brackets (≈ 220 Hz, design.md § 9), with an ADR only then. Do not narrow R03. |
| Q2 | **Column route.** The 44.45 × 101.6 × 440 column fits only `jlcpcb` in `fab-routes.yaml`: the SendCutSend route there is sheet (13 mm thick). Decision 22 wants the cheaper of JLCPCB CNC and SendCutSend. | Get both quotes (owner action track: [MCORE-119](https://plane.raybello.com/voltpak/browse/MCORE-119/)). If SendCutSend's CNC service is cheaper, PGM-REQ adds it as a route with its envelope before the order; else order from JLCPCB. |
| Q3 | **Isolator check.** Sorbothane's online calculator refuses automated clients (HTTP 403), so the part comes from the vendor load table only. | Run the vibration calculator for 0510120-70-10 (hemisphere, 70 duro) at 18.1 lb, 4 mounts. Accept if f_n is 8–15 Hz. If it is under 8 Hz, keep the part and confirm by the tap test before choosing another. |
| Q4 | **PRS-FST envelope vs the 210 mm span.** PR #10 declares Ø170 for the fine stage; swept ±25 mm in X it reaches x = ±108.1, 3.1 mm past the column inner faces (z 70–227). | Keep the 210 mm span (brief). PRS-FST confirms that its widest parts (motor mounts, R 83.1) never point along ±X, i.e. its X half-width is ≤ 78 mm, and ICD-08 8.4 records that limit (Intake [MCORE-121](https://plane.raybello.com/voltpak/browse/MCORE-121/)). |
| Q5 | **PRS-OPT pattern placement.** ICD-08 8.6 gives the 50 × 80 field; this design puts its centre at z = H_w + 115 and the Ø4 dowels at x = ±35 on that line. | PRS-OPT confirms or sends its numbers; the CAD changes in one place (`params.py`). |
| Q6 | **Granite inserts.** 12 M6 inserts and 4 pin bores per `cad/step/MFR-001_granite.step`; the outer foot inserts are 15.2 mm from the edge. Does McMaster (custom 2245A999) or its maker install them? | Ask McMaster before ORD-006 is placed (owner action track: [MCORE-120](https://plane.raybello.com/voltpak/browse/MCORE-120/)). If not, the owner core-drills with a guide plate (BOM note); 15.2 mm edge distance needs the maker's OK either way. |
| Q7 | **Loaded-station margin 0.27 kg** to 35 kg, with the PBC stages at the high end of the estimate (no published mass). | Accept. Weigh the stages on receipt; if over, deeper column pockets give ≈ 0.3 kg. |
| Q8 | **Column length 440 mm vs the plan's "≈ 394".** The third bolt row the f1 needs sets it; the route rule is unchanged. | Accept as a design value (R03 says "≈"); no ADR. |
| Q9 | **Cross-unit edits in this PR.** The brief asked for one PR: ICD-01 §1.3 PRS row (loaded station ≤ 35 kg, height ≤ 720 mm), ICD-08 8.8/8.9-3, the mass roll-up parser, LL-21 in the master BOM. AGENTS.md 3 normally puts these in a PGM-REQ PR. | Review them here as the PGM-REQ owner. The roll-up figures in plan.md 1.2 change log / ADR-0017 (144.9–161.7 kg) stay as the record of the decision; the live figure is `mass_rollup.md`. |
| Q10 | **PRS height above the deck 719 mm** (camera top) leaves 185 mm under SYS-001 for the enclosure roof and FFU. | FRM-ENC checks this when it designs (ICD-08 8.9-5). |

## Pre-review findings (agent)

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | 1 × 4 in columns of rev. A give f1 ≈ 100 Hz at the raised height | H | 1.75 × 4 in columns, 3-row plate joint, columns on the granite (design.md 2.2) | this PR |
| P2 | Rev. A dowels at y = −82.55 put the bridge's Y fixed point off Y = 0 (ICD-08 8.6 rule) | M | pins on Y = 0 under the column ends | this PR |
| P3 | Rev. A tie plate sat over the docked tool and the changer corridor | H | no tie plate; dock bar on the column front faces; corridor checked clear in CAD | this PR |
| P4 | Foot-joint stiffness drives f1 (0.1× → 120 Hz) | M | tap test in 05; inboard-bracket fallback sized (≈ 220 Hz) | this PR |
| P5 | Fine-stage envelope vs span (Q4) | M | open: PRS-FST / PGM-REQ, [MCORE-121](https://plane.raybello.com/voltpak/browse/MCORE-121/) | — |
