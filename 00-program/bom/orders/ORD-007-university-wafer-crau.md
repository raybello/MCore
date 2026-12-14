---
order_id: ORD-007
status: draft
supplier: University Wafer (RFQ-01, oxidation + Cr/Au on our wafers); alternative oxidation service (RFQ-02a) + Cr/Au deposition service (RFQ-02b)
supplier_url: "https://universitywafer.com/gold-coated-silicon-wafers.html"
items: [LL-08b]
est_subtotal_usd: 2780.00
need_by: 2027-02-01
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-14
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-007 · Batch 2 services (oxidation + Cr/Au on 9 of our wafers) · University Wafer (RFQ-01); alternative RFQ-02a + RFQ-02b · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

**Owner decisions 2026-12-13 / 2026-12-14.** The owner bought 10 bare 4-inch prime N-type <100> SSP
low-resistivity Si wafers on 2026-12-13 (LL-08a; Amazon.ca, stonylab, **CAD 45.99** each = USD 32.00 at the Bank
of Canada rate of 1.4371, 2026-12-11; `../calcs/wafer_batches.py` W0). On 2026-12-14 the owner decided that
**9 of them are batch 2** and 1 stays bare for scribe-tool trials. This order is **batch 2 (LL-08b): services
only**. The 9 wafers get **0.5–1 µm thermal oxide from an oxidation service** (not bought oxidised wafers), then
Cr 10 nm / Au 200 nm. The oxide is required: low-resistivity Si under the traces would short them and fail
SYS-009 isolation. More coated wafers (about 28, W4) are bought later, around M3–M4, once TV-0 yield is known;
more bare wafers for scribe trials are bought separately (W5). Neither is in this order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-08b | Services on 9 customer-supplied 100 mm N-type <100> SSP Si wafers (LL-08a): pre-clean, 0.5–1 µm thermal SiO₂ (1 µm preferred), then 10 nm Cr + 200 nm Au (e-beam or sputter) | RFQ | 9 | 308.89 | 2,780.00 | ALLOWANCE |

Estimated subtotal: **$2,780.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2026-12-18** to make that date with the estimated lead time in `../master-bom.csv`. The 35-day lead (UNVERIFIED) starts when our wafers reach the vendor, so the 9 wafers must be in hand and shipped as soon as the route is chosen.

## Before placing (owner)

- [x] Owner decision 2026-12-13 (Q1): send **both** RFQs and choose a route once the quotes are in. Draft emails: `rfq-01-university-wafer-full-stack.md`, `rfq-02a-oxidation-service.md`, `rfq-02b-cr-au-deposition.md`.
- [x] Owner decision 2026-12-13: quantity **9** (batch 2, one deposition lot; first set at 10).
- [x] Owner decision 2026-12-14: the 9 substrates are 9 of the 10 bare wafers already bought (LL-08a); 1 stays bare for scribe trials.
- [x] Owner decision 2026-12-14: the oxide comes from an **oxidation service** on our 9 bare wafers (RFQ-02a rewritten as an oxidation-service RFQ), not from bought oxidised wafers. The oxide (0.5–1 µm) comes before the Cr/Au.
- [ ] **This is a request for quote, not an order.** Send RFQ-01 to University Wafer (quote form on the page) and RFQ-02a to an oxidation service (Rogue Valley Microdevices or Pure Wafer) plus RFQ-02b to a deposition service:
  Spec: 9 customer-supplied wafers (one deposition lot): 100 mm prime N-type (phosphorus) <100> SSP low-resistivity Si (thickness and resistivity from the stonylab listing, to be filled in by the owner); pre-furnace clean; thermal oxide 0.5–1.0 µm, 1.0 µm ± 5 % preferred (wet OK); Cr 10 nm adhesion + Au 200 nm, same pump-down; oxide and film thickness report; returned in a cassette.
- [ ] Ask for: price per run and per wafer for each step, lot or setup charges, lead time after our wafers arrive, and shipping between vendors.
- [ ] The allowance is $308.89 per wafer ($2,780 for 9, `../calcs/wafer_batches.py` W2: one oxidation run at the A5 oxidised-lot price of $1,800, a ceiling because it includes 25 substrates, plus one 9-wafer deposition lot at $980). Substrates are already paid (LL-08a). Ask for the price for a later repeat of about 28 complete wafers.
- [ ] Ship the 9 bare wafers to the first vendor once the route is chosen; ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Record the lot number and the oxide and film-thickness reports. PRC-RCP measures sheet resistance on wafer 1.
- [ ] Set `status: received` here and in `../master-bom.csv`.
