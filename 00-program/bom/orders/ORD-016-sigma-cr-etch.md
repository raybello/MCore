---
order_id: ORD-016
status: draft
supplier: Sigma-Aldrich
supplier_url: "https://www.sigmaaldrich.com/US/en/product/aldrich/651826"
items: [LL-18]
est_subtotal_usd: 140.00
need_by: 2027-02-01
place_by: 2027-01-08
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-016 · Sigma-Aldrich · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-18 | Chromium etchant (ceric ammonium nitrate), 500 ml | 651826 | 1 | 140.00 | 140.00 | LISTING |

Estimated subtotal: **$140.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2027-01-08** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] US listings show $121.83–$140.00; confirm the price at order time.
- [ ] Sigma-Aldrich requires a business or institutional account; confirm the ship-to.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] File the SDS; store as an oxidiser, segregated from solvents.
- [ ] Set `status: received` here and in `../master-bom.csv`.
