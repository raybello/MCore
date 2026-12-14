# CUR-HOT · Design review

| Field | Value |
|---|---|
| Unit | CUR-HOT, Plane: [MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) (CUR-HOT) |
| Design commit | the commit of this PR that passes the 02-design gate (`02-design/` as written by agent:claude-cur-hot) |
| Reviewers | owner (gate signature) and the Project Manager for the design questions Q1–Q8 (design.md §11) |
| Agent pre-review | agent:claude-cur-hot, 2026-12-14. **This is not an approval.** |
| Date | open |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | No 150 mm plate fits the CUR zone as drawn; the ARM-INT allocation put the plate inside the 40 mm cage band and 30 × 40 mm into the RCK zone. The design takes the RCK corner x < 260, y > 338 and moves rack slots 4/5. Until PGM-REQ updates ICD-01 and the ARM-RCK/ARM-WEE placements, `assemble_cell` warns ARM-RCK ↔ CUR-HOT and ARM-WEE ↔ CUR-HOT | H | Q1 (PM, PGM-REQ, ARM-RCK); rack slots checked with the ARM-INT model (design §3) | this PR |
| P2 | ARM-INT's generic 130 mm retreat at the WIO cassette (slot 1) and prealigner passes 10.5 / 7.4 mm from the CUR lid | H | Q3: seat-sized retreats (110 / 90 mm) pass at 23.1 / 28.0 mm; or cassette seats +20 mm | this PR |
| P3 | The seat must sit at z 160 for the arm (no IK at headings 170–200, < 20 mm to the rack below z 155): the closed unit is 173 mm tall vs the 150 mm CUR cap, and it sits 4.5–10 mm from the enclosure inner face (≥ 30 asked) | M | Q2 (PGM-REQ): cap 180, ≥ 4 mm at the left wall | this PR |
| P4 | ADR-0021 H3 left out the ≤ 60 °C cure pick: cure → soft bake is 11.4 min, not 6.6 | M | Q4: SW-ORC soft-bakes wafer N+1 before curing wafer N (2.9 min changeover); TV-1 effect 2.0 min single flow (0.4 % of 8 h) | this PR |
| P5 | Wafer-level spread 1.3 K over Ø100 (the strips over the tine channels) and a 2.1 / 2.6 K offset below the plate setpoint | M | Q5: setpoint offsets calibrated in 05 with a thermocouple on a scrap wafer; R05 (plate ±1 °C) met at ±0.43 | this PR |
| P6 | Bought-part data not verified: heater listing (OI-1), blower curve (OI-2), bimetal DC rating (OI-3), actuator torque (OI-4); emissivities and contact conductance in the thermal model are assumptions | M | margins: cooling 1.8×, heat-up 2.1×, actuator 2.3×; each item checked at 04-build before ordering | this PR |
| P7 | Cost ≈ $496 for bought and sheet parts vs ADR-0021 H6 allowance $60–130 | L | Q8: PGM-BOM roll-up after quotes | this PR |
| P8 | ICD-06/07 additions (lid, fans, purge resources; lid valve V21, fan outputs, reed inputs) raise the IOB I/O count (G-17) | L | Q6 (PGM-REQ with ELC-IOB) | this PR |
