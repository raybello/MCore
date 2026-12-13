---
order_id: ORD-007
status: draft
supplier: University Wafer (RFQ); alternative Rogue Valley Microdevices
supplier_url: "https://universitywafer.com/gold-coated-silicon-wafers.html"
items: [LL-08]
est_subtotal_usd: 8500.00
need_by: 2027-02-01
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-007 · University Wafer (RFQ); alternative Rogue Valley Microdevices · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-08 | 100 mm Si wafer, 500–550 µm, SEMI primary flat, 1 µm thermal SiO₂, 10 nm Cr + 200 nm Au (e-beam or sputter) | RFQ | 40 | 212.50 | 8,500.00 | ALLOWANCE |

Estimated subtotal: **$8,500.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2026-12-18** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [x] Owner decision 2026-12-13 (Q1): send **both** RFQs and choose a route once the quotes are in. Draft emails: `rfq-01-university-wafer-full-stack.md`, `rfq-02a-oxide-wafers.md`, `rfq-02b-cr-au-deposition.md`.
- [ ] **This is a request for quote, not an order.** Send this specification to University Wafer (quote form on the page) and to Rogue Valley Microdevices (sales@roguevalleymicro.com, for the oxide plus a metallisation partner):
  Spec: 40 pcs (owner decision 2026-12-13), 100 mm, P-type <100>, 500–550 µm, SSP prime or test grade, SEMI primary flat; 1.0 µm ± 5 % thermal oxide (wet OK); Cr 10 nm adhesion + Au 200 nm, same pump-down; film thickness report; individually packed in wafer carriers.
- [ ] Ask for: price per wafer, lot charges, lead time, and whether 'test grade' lowers the price (the film quality matters, not the Si grade).
- [ ] The allowance is $212.50 per wafer ($8,500 for 40, calcs A5); ask for a volume price. This exceeds the whole section 9 consumables line; see owner question Q1 before placing.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Record the lot number and the film-thickness report. PRC-RCP measures sheet resistance on wafer 1.
- [ ] Set `status: received` here and in `../master-bom.csv`.
