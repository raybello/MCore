---
order_id: ORD-015
status: draft
supplier: Capitol Scientific
supplier_url: "https://www.capitolscientific.com/Transene-Gold-Etchant-TFA-1-Quart"
items: [LL-17]
est_subtotal_usd: 265.06
need_by: 2027-02-01
place_by: 2027-01-08
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-015 · Capitol Scientific · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-17 | Transene Gold Etchant TFA, 1 qt | Transene TFA 1 qt | 1 | 265.06 | 265.06 | LISTING |

Estimated subtotal: **$265.06**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2027-01-08** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] The listing page now returns HTTP 404; re-find the item or buy directly from Transene.
- [ ] Expect a hazmat fee or LTL freight (per the listing).
- [ ] Alternative: Thermo Scientific gold etchant AA44584R0, 1 qt, $230.00 (listing). Check its chemistry is KI/I₂ (WET-BNC-R01) before substituting.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] File the SDS; store away from the Cr etchant (oxidiser).
- [ ] Set `status: received` here and in `../master-bom.csv`.
