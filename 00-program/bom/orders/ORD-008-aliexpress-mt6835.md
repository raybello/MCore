---
order_id: ORD-008
status: draft
supplier: AliExpress (seller from upstream fine-stage BOM)
supplier_url: "https://www.aliexpress.com/item/1005012795954973.html"
items: [LL-09]
est_subtotal_usd: 168.00
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-008 · AliExpress (seller from upstream fine-stage BOM) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-09 | MT6835 21-bit magnetic encoder module with magnet, SPI | item 1005012795954973 | 8 | 21.00 | 168.00 | ALLOWANCE |

Estimated subtotal: **$168.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Choose the variant with SPI broken out (the fine-stage firmware reads SPI).
- [ ] The allowance comes from a Fruugo listing ($14.95 + $5.99 shipping, calcs A6); enter the real cart price.
- [ ] Of the 8: 3 fine stage, 2 coarse XY, 1 nozzle θ, 2 spares (assumption; owners PRS-FST, PRS-CXY, PRS-T4N).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Read all 8 on a bench SPI test before assigning them to units.
- [ ] Set `status: received` here and in `../master-bom.csv`.
