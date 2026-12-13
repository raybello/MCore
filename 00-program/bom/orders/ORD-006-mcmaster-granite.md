---
order_id: ORD-006
status: draft
supplier: McMaster-Carr
supplier_url: "https://www.mcmaster.com/products/surface-plates/length~12"
items: [LL-07]
est_subtotal_usd: 400.00
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-006 · McMaster-Carr · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-07 | Granite surface plate, black, Inspection Grade A, 12 × 12 × 2 in, no ledges (custom size) | 2245A999 | 1 | 400.00 | 400.00 | ALLOWANCE |

Estimated subtotal: **$400.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [x] Size kept at 12 × 12 × 2 in (owner decision 2026-12-13, Q3).
- [ ] The order line is 2245A999 with this note: 'Grade A, black granite, 12 in × 12 in × 2 in, no ledges, with NIST-traceable accuracy certificate'.
- [ ] Ask for the price and ship date; the allowance (calcs A3) is $400.
- [ ] Do not substitute 12 × 12 × 4 in (25.5 kg) or 12 × 18 × 3 in (28.7 kg): both break PRS-MFR-R07 (calcs A4).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Keep the accuracy certificate (PRS-MFR-R01 evidence) and weigh the plate.
- [ ] Set `status: received` here and in `../master-bom.csv`.
