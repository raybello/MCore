---
order_id: ORD-013
status: draft
supplier: Misumi USA
supplier_url: "https://us.misumi-ec.com/"
items: [LL-14]
est_subtotal_usd: 0.00
tbd_lines: [LL-14]
need_by: 2027-02-15
place_by: 2027-01-25
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-013 · Misumi USA · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

**Superseded for kit 1 (2026-12-14):** the cut list is frozen (FRM-BAS `04-build/build-plan.md` §4) and the
Canada sourcing list (`../frame-enclosure-canada.md`, order K1-EXT) recommends 1 m bars from 3D Printing Canada (4040)
and Spool3D (2020), cut by the owner. Misumi (Canadian Customer Care program) stays the alternative for cut-to-length.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-14 | HFS8-4040 (≈ 8 m) + HFS5-2020 (≈ 14 m) cut-to-length + brackets/T-nuts | cut list from FRM-BAS | 1 | TBD | TBD | TBD |

Estimated subtotal: **$0.00** plus TBD lines LL-14, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-15**; place by **2027-01-25** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] **Do not place until FRM-BAS design commits a cut list.** The lengths here are an estimate (calcs A9).
- [ ] Pick one slot series and stay in it (Misumi notes that economy and standard profile accessories are not compatible).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Check the cut lengths against the cut list (±0.5 mm).
- [ ] Set `status: received` here and in `../master-bom.csv`.
