---
order_id: ORD-012
status: draft
supplier: Euromex (via astroshop.eu); alternative Edmund Optics
supplier_url: "https://www.astroshop.eu/microscopy/microscopy-accessories/cameras/calibration/object-micrometers/23_60_53_30/m,Euromex/m,ToupTek"
items: [LL-13]
est_subtotal_usd: 110.00
need_by: 2027-01-11
place_by: 2026-12-20
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-012 · Euromex (via astroshop.eu); alternative Edmund Optics · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-13 | Stage micrometer 50 mm, 500 divisions (0.1 mm) | Euromex AE.1112 | 1 | 110.00 | 110.00 | ALLOWANCE |

Estimated subtotal: **$110.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-11**; place by **2026-12-20** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] **Hold until owner question Q4 is answered:** the CSV asked for 50 mm with 10 µm divisions, but no such stock part was found. A 0.1 mm pitch scale with sub-pixel line centroiding calibrates the encoder over 50 mm; the line-position accuracy class matters more than the division count.
- [ ] Confirm the EU shop ships to the US, and ask for the line-position accuracy (certificate if available).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Keep the certificate (PRS-CXY-R05 evidence).
- [ ] Set `status: received` here and in `../master-bom.csv`.
