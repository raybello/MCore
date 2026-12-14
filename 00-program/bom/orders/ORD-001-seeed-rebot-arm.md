---
order_id: ORD-001
status: draft
supplier: Seeed Studio (US warehouse)
supplier_url: "https://www.seeedstudio.com/reBot-Arm-B601-DM-p-6740.html"
items: [LL-01, LL-23]
est_subtotal_usd: 1813.89
need_by: 2027-02-08
place_by: 2026-12-20
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-001 · Seeed Studio · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-01 | reBot Arm B601-DM Assembled Kit with Gripper, shipped from the **Seeed US warehouse** | 100065783 | 1 | 1,694.99 | 1,694.99 | PAGE |
| LL-01 | reBot Power Adapter Kit (24 V) | 100029903 | 1 | 59.00 | 59.00 | PAGE |
| LL-23 | Circuit Protection and Emergency Stop Switch Module for reBot Arm B601-DM (power discharge module); owner decision 2026-12-14, ARM-INT review Q7 ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)). Price: Seeed datasheet https://files.seeedstudio.com/Bazaar/product_pdf/100050746.pdf (updated 2026-11-11), excl. VAT | 100050746 | 1 | 59.90 | 59.90 | PAGE |
| optional | G-clamp for bench testing (not in bundle; page says one is required) | 100014192 | 1 | 14.70 | 14.70 | PAGE |

Estimated subtotal: **$1,813.89** (LL-01 $1,753.99 + LL-23 $59.90), excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-08**; place by **2026-12-20** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [x] Warehouse: **US warehouse at $1,694.99**, an owner decision on 2026-12-13 (Q2). Select the US warehouse at checkout; the product page lists China/Germany at $1,599 and US at $1,694.99.
- [ ] Confirm the Power Adapter Kit (100029903) can be added to a US-warehouse order. If it cannot, buy an equivalent 24 V supply rated at least 10 A (arm spec: DC 24 V 10 A) and update this file.
- [ ] Confirm what the $59 Power Adapter Kit contains. The assembled-bundle page lists a 24 V 15 A adapter; the arm spec says DC 24 V 10 A.
- [ ] Confirm the discharge module (100050746) can be added to the US-warehouse order and ships with the arm. If it cannot, order it separately from Seeed (same part number); the arm must not run fast moves on the 24 V bus without it (ARM-INT R13).
- [ ] Ask for a ship date in writing (none on the page).
- [ ] Alternative if Seeed cannot ship by 2027-01-25: Robotics Center $2,464.00 + $158.48 US shipping estimate, ships in 4–6 weeks, power supply sold separately (https://www.roboticscenter.ai/ar/store/product/seeed-studio-rebot-arm-b601-dm).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Inventory against the packing list (discharge module with its e-stop button; gripper, DAMIAO USB-CAN board, XT30 power separation board, hex keys, USB cable).
- [ ] Photograph the labels and serials into stations/arm-station/units/arm-integration/04-build/ when ARM-INT reaches build.
- [ ] Set `status: received` here and in `../master-bom.csv`.
