---
order_id: ORD-002
status: draft
blocked_on: "owner phone call to PBC Linear (Q5): confirm guide/carriage, rated load >= 4.9 kg, ship date"
supplier: PBC Linear
supplier_url: "https://pbclinear.com/products/be111s-b0601-50-ak1-0-100"
items: [LL-02]
est_subtotal_usd: 1401.64
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-002 · PBC Linear · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-02 | Ball screw linear actuator, 50 mm, 6 mm × 1 mm lead (0601), external AK1 nut, NEMA 11; **must be rated ≥ 4.9 kg horizontal** | BE111S-B0601-50-AK1-0-100 | 4 | 350.41 | 1,401.64 | LISTING |

Estimated subtotal: **$1,401.64**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] **BLOCKED until the owner calls PBC (owner decision 2026-12-13, Q5).** Required stage spec (PRS-CXY, PR #8): square-rail guided carriage + **ballscrew 0601 (6 mm, 1 mm lead)** + NEMA 11, **rated ≥ 4.9 kg horizontal**. T6×1 lead-screw stages and generic 2.5–3 kg stages are not acceptable.
- [ ] On the call, ask PBC: (a) does the BE111S include a guided carriage (linear rail), or is it a screw + nut + motor only? (b) rated horizontal load (needs ≥ 4.9 kg: Y moving load up to about 2.4 kg at ≤ 50 % of rating); (c) straightness, pitch and yaw; (d) ship date for 4 units (the listing says lead time is currently extended).
- [ ] If the BE111S has no guide, ask PRS-CXY to add 2 × MGN rails + carriages per axis to its bom.csv before ordering.
- [ ] Record the call outcome here (date, contact, answers) and in `../master-bom.csv`, then clear `blocked_on`. No compliant alternative has been found yet: VXB 1121-7453 is a T6×1 lead screw rated 3 kg and is rejected.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] PRS-CXY-R02 receipt checks: record screw lead, backlash, straightness (≤ 10 µm / 50 mm) and pitch/yaw (≤ 50 µrad) for each unit, serial by serial.
- [ ] Set `status: received` here and in `../master-bom.csv`.
