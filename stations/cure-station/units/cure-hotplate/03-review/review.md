# CUR-HOT · Design review

| Field | Value |
|---|---|
| Unit | CUR-HOT, Plane: [MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) (CUR-HOT) |
| Design commit | the commit of this PR that passes the 02-design gate (`02-design/` as written by agent:claude-cur-hot) |
| Reviewers | Project Manager under owner delegation (gate signed `raybello`, owner item [MCORE-158](https://plane.raybello.com/voltpak/browse/MCORE-158/) approved by the Project Manager) |
| Agent pre-review | agent:claude-cur-hot, 2026-12-14. **This is not an approval.** |
| Date | 2026-12-14 |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | No 150 mm plate fits the CUR zone as drawn; the ARM-INT allocation put the plate inside the 40 mm cage band and 30 × 40 mm into the RCK zone. The design takes the RCK corner x < 260, y > 338 and moves rack slots 4/5. Until PGM-REQ updates ICD-01 and the ARM-RCK/ARM-WEE placements, `assemble_cell` warns ARM-RCK ↔ CUR-HOT and ARM-WEE ↔ CUR-HOT | H | Q1 (PM, PGM-REQ, ARM-RCK); rack slots checked with the ARM-INT model (design §3) → **Closed: Q1 accepted** | this PR |
| P2 | ARM-INT's generic 130 mm retreat at the WIO cassette (slot 1) and prealigner passes 10.5 / 7.4 mm from the CUR lid | H | Q3: seat-sized retreats (110 / 90 mm) pass at 23.1 / 28.0 mm; or cassette seats +20 mm → **Closed: Q3 accepted** (110 / 90 mm) | this PR |
| P3 | The seat must sit at z 160 for the arm (no IK at headings 170–200, < 20 mm to the rack below z 155): the closed unit is 173 mm tall vs the 150 mm CUR cap, and it sits 4.5–10 mm from the enclosure inner face (≥ 30 asked) | M | Q2 (PGM-REQ): cap 180, ≥ 4 mm at the left wall → **Closed: Q2 accepted** | this PR |
| P4 | ADR-0021 H3 left out the ≤ 60 °C cure pick: cure → soft bake is 11.4 min, not 6.6 | M | Q4: SW-ORC soft-bakes wafer N+1 before curing wafer N (2.9 min changeover); TV-1 effect 2.0 min single flow (0.4 % of 8 h) → **Closed: Q4 accepted**, ADR-0021 amendment note | this PR |
| P5 | Wafer-level spread 1.3 K over Ø100 (the strips over the tine channels) and a 2.1 / 2.6 K offset below the plate setpoint | M | Q5: setpoint offsets calibrated in 05 with a thermocouple on a scrap wafer; R05 (plate ±1 °C) met at ±0.43 → **Closed: Q5 accepted** | this PR |
| P6 | Bought-part data not verified: heater listing (OI-1), blower curve (OI-2), bimetal DC rating (OI-3), actuator torque (OI-4); emissivities and contact conductance in the thermal model are assumptions | M | margins: cooling 1.8×, heat-up 2.1×, actuator 2.3×; each item checked at 04-build before ordering | this PR |
| P7 | Cost ≈ $496 for bought and sheet parts vs ADR-0021 H6 allowance $60–130 | L | Q8 → **Closed: accepted**, roll-up updated now (one cell $10 826 – $13 512) | this PR |
| P8 | ICD-06/07 additions (lid, fans, purge resources; lid valve V21, fan outputs, reed inputs) raise the IOB I/O count (G-17) | L | Q6 (PGM-REQ with ELC-IOB) → **Closed: Q6 accepted** | this PR |

## Decisions (Project Manager under owner delegation, 2026-12-14)

Design review **approved** (PR #53; owner item [MCORE-158](https://plane.raybello.com/voltpak/browse/MCORE-158/)
approved by the Project Manager and released). Every question answered as recommended:

| # | Decision | Follow-up |
|---|---|---|
| Q1 | **Accepted:** RCK corner x < 260, y > 338 released to CUR; rack slot 5 → (275, 225), slot 4 → (355, 225) | PGM-REQ intake [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/): ICD-01 1.3, ARM-RCK and ARM-WEE placements |
| Q2 | **Accepted:** CUR height cap 180 mm; ≥ 4 mm to the left enclosure wall, valid because the housing outer surface stays ≤ 50 °C (30 °C at a 200 °C plate) | [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/) (ICD-01 1.3, 1.5) |
| Q3 | **Accepted:** seat-sized retreats: WIO cassette 110 mm, prealigner 90 mm | ARM-INT / WIO intake [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/) |
| Q4 | **Accepted:** SW-ORC soft-bakes wafer N+1 before it cures wafer N. ADR-0021 H3/H5 corrected to 11.4 min by an amendment note (not a new decision) | [MCORE-161](https://plane.raybello.com/voltpak/browse/MCORE-161/); `00-program/decisions/ADR-0021-…md` amendment note |
| Q5 | **Accepted:** setpoint offsets calibrated in 05 with a thermocouple bonded to a scrap wafer | 05 test plan; [MCORE-161](https://plane.raybello.com/voltpak/browse/MCORE-161/) |
| Q6 | **Accepted:** PGM-REQ folds the lid/fans/purge resources, V21, fan outputs and reed inputs into ICD-06/07 with ELC-IOB | [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/) |
| Q7 | **Accepted:** R08 reads "housing outer surface ≤ 50 °C with the plate at 200 °C" (target unchanged) | plan.md 6.6.1 and `01-requirements/requirements.md` updated in this PR |
| Q8 | **Accepted:** PGM-BOM roll-up updated now: "Coat + wet + cure" from the CTS-SPN, WET-EXH and CUR-HOT design BOMs ($2 435 – $2 592 incl. a WET-BNC allowance); **one cell $10 826 – $13 512** vs SYS-022 $12 000 | `00-program/bom/calcs/rollup.py`, `cost-rollup.md`, plan.md 9 updated in this PR |

## Post-review correction: root cut sign error against ICD-03 §3.3 (2026-12-16, PM-approved, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

Found when SW-ORC loaded the real ARM-WEE fork (F3, layout E placement PR). `ROOT_CUT_Y = ROOT_Y - DR03` (−45.5)
shrank the root footprint that ICD-03 §3.3 grows: the paddle root bar went 0.97 mm into M02 and touched heater C01 on
the place and the pick. Project Manager decision 2026-12-16: correct the plate in the placement PR (design §4.2a).

| # | Change | Before | After | Check |
|---|---|---|---|---|
| C1 | Root / neck cut | y_p < −45.5 | **y_p < −42.5** | D5b PASS |
| C2 | Two lower edge guides | contact (±32.3, −38.5) | **(±35.07, −36.06)**, 2.2 mm to the grown tine and 2.1 mm to the grown root footprint | D5, D5c PASS |
| C3 | Heater grooves (same 101.6 mm CUR-C01) | y_p −44.0…57.6 | **−41.0…60.6** | D8 PASS (0.5 mm wall as reviewed; 19.5 mm to the plate edge) |
| C4 | Plate uniformity, R05 ±1 °C | ±0.43 (±0.59 high-loss) | **±0.48 (±0.65)** | T2a, T2b PASS |
| C5 | Fork ↔ M02 / C01 / guides, strict twin, no excuse | contact / contact / – | **0.5 / 2.0 / 2.7 mm** | `seat_parts_check.py` |

M02 is not milled yet; $0. Intake [MCORE-253](https://plane.raybello.com/voltpak/browse/MCORE-253/) (CUR-HOT, ARM-WEE), closed by this PR.
