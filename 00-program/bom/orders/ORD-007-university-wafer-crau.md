---
order_id: ORD-007
status: draft
supplier: University Wafer (RFQ); alternative Rogue Valley Microdevices
supplier_url: "https://universitywafer.com/gold-coated-silicon-wafers.html"
items: [LL-08b]
est_subtotal_usd: 2780.00
need_by: 2027-02-01
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-007 · Batch 2 wafers (9 × oxide + Cr/Au) · University Wafer (RFQ); alternative Rogue Valley Microdevices · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

**Owner decisions 2026-12-13: two batches, 10 bare + 9 coated.** Batch 1 (LL-08a) is 10 bare Si wafers already
bought by the owner (Amazon.ca, stonylab, $45.99 each). They are used only for scribe-tool trials and are not part
of this order. This order is **batch 2 (LL-08b)**: **9** wafers, one Cr/Au deposition lot (owner, 2026-12-13; was 10), that get **0.5–1 µm thermal oxide first**, then
Cr 10 nm / Au 200 nm. The oxide is required: low-resistivity Si under the traces would short them and fail SYS-009
isolation. More wafers (about 28, `../calcs/wafer_batches.py` W4) are bought later, around M3–M4, once TV-0 yield
is known; they are not in this order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-08b | 100 mm Si wafer, 500–550 µm, SEMI primary flat, 0.5–1 µm thermal SiO₂ (1 µm preferred), 10 nm Cr + 200 nm Au (e-beam or sputter) | RFQ | 9 | 308.89 | 2,780.00 | ALLOWANCE |

Estimated subtotal: **$2,780.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2026-12-18** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [x] Owner decision 2026-12-13 (Q1): send **both** RFQs and choose a route once the quotes are in. Draft emails: `rfq-01-university-wafer-full-stack.md`, `rfq-02a-oxide-wafers.md`, `rfq-02b-cr-au-deposition.md`.
- [x] Owner decision 2026-12-13: quantity **9** (batch 2, one deposition lot; first set at 10); batch 1 (10 bare wafers) already bought separately.
- [ ] **Owner choice, route B oxide step:** buy oxidised wafers (RFQ-02a, lots of 25, so 16 oxidised spares for the later purchase) **or** have 9 bare wafers oxidised by a service (unpriced). Either way the oxide (0.5–1 µm) comes before the Cr/Au.
- [ ] **This is a request for quote, not an order.** Send this specification to University Wafer (quote form on the page) and to Rogue Valley Microdevices (sales@roguevalleymicro.com, for the oxide plus a metallisation partner):
  Spec: 9 pcs (owner decision 2026-12-13; one deposition lot), 100 mm, P- or N-type <100> (the oxide isolates, so doping and resistivity are free), 500–550 µm, SSP prime or test grade, SEMI primary flat; thermal oxide 0.5–1.0 µm, 1.0 µm ± 5 % preferred (wet OK); Cr 10 nm adhesion + Au 200 nm, same pump-down; film thickness report; individually packed in wafer carriers.
- [ ] Ask for: price per wafer, lot charges, lead time, and whether 'test grade' lowers the price (the film quality matters, not the Si grade).
- [ ] The allowance is $308.89 per wafer ($2,780 for 9, `../calcs/wafer_batches.py` W2 on the A5 lot prices: one oxide lot plus one 9-wafer deposition lot). Ask for the price for a later repeat of about 28.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Record the lot number and the oxide and film-thickness reports. PRC-RCP measures sheet resistance on wafer 1.
- [ ] Set `status: received` here and in `../master-bom.csv`.
