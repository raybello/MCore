---
order_id: ORD-011
status: draft
supplier: Silmid (US)
supplier_url: "https://www.silmid.com/us/adhesives/epoxy-adhesives/epotek-h20e-adhesive-1oz-kit/"
items: [LL-12]
est_subtotal_usd: 104.28
need_by: 2027-03-08
place_by: 2027-01-08
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-011 · Silmid (US) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-12 | EPO-TEK H20E A/B Electrical Adhesive 1 oz kit | EPOH20E1OZ | 1 | 104.28 | 104.28 | PAGE |

Estimated subtotal: **$104.28**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-03-08**; place by **2027-01-08** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] The page says 'No Stock – Lead time 40 business days' and 'From $104.28' (price on request because of raw-material fluctuation). Ask for a firm quote.
- [ ] Hazmat UN3082 class 9: confirm US shipping at checkout. The SDS is behind a Silmid login; download it and pass it to SAF-HAZ.
- [ ] Alternative: Fisher Scientific 5033842 (price not retrieved).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Record the lot number and expiry date; store per the TDS.
- [ ] Set `status: received` here and in `../master-bom.csv`.
