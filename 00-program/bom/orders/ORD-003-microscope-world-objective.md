---
order_id: ORD-003
status: draft
supplier: Microscope World
supplier_url: "https://www.microscopeworld.com/mitutoyo-m-plan-apo-10x-objective/"
items: [LL-03]
est_subtotal_usd: 1177.00
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-003 · Microscope World · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-03 | Mitutoyo M Plan Apo 10x, NA 0.28, WD 34.0 mm, f 20 mm, M26 | 378-803-3 | 1 | 1,177.00 | 1,177.00 | PAGE |

Estimated subtotal: **$1,177.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] The page says the item is not returnable; the part number must match 378-803-3 exactly.
- [ ] Price check: Edmund Optics #46-144 was listed at $1,145.00 (search listing, page blocked) and Microscope Marketplace at $1,045.00 (listing). Take the cheapest in-stock offer at order time and update master-bom.csv.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Inspect the front lens under a loupe; record the serial number. PRS-OPT-R03 (USAF test) is the functional check.
- [ ] Set `status: received` here and in `../master-bom.csv`.
