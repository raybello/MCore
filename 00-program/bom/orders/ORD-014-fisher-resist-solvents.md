---
order_id: ORD-014
status: draft
supplier: Fisher Scientific (+ Genesee Scientific for IPA)
supplier_url: "https://www.fishersci.com/shop/products/s1813-positive-photoresist-1qt-1/NC1165634"
items: [LL-16, LL-19, LL-20]
est_subtotal_usd: 252.30 (+ TBD lines: LL-16, LL-20)
need_by: 2027-02-01
place_by: 2027-01-08
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-014 · Fisher Scientific (+ Genesee Scientific for IPA) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-16 | Kayaku Microposit S1813 positive photoresist, 1 qt | NC1165634 | 1 | TBD | TBD | TBD |
| LL-19 | Isopropyl alcohol 99.9 % HPLC/ACS, 4 L (Genesee) | 71-568 | 1 | 252.30 | 252.30 | LISTING |
| LL-20 | Acetone ACS, 4 L | TBD | 1 | TBD | TBD | TBD |

Estimated subtotal: **$252.30** plus TBD lines LL-16, LL-20, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2027-01-08** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Fisher and many chemical suppliers ship only to business or institutional addresses; confirm the account and ship-to before ordering.
- [ ] Download the SDS for every item and file it for SAF-HAZ and WET-EXH (containment volume, SYS-017).
- [ ] S1813 has a limited shelf life: buy 1 qt, not a gallon.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Label each item with its received date; store flammables in a flammables cabinet.
- [ ] Set `status: received` here and in `../master-bom.csv`.
