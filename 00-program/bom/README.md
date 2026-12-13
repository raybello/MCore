# BOM

`master-bom.csv` rolls up every unit's `02-design/bom.csv` plus long-lead items (prefix LL-). Status: quote → approved (human) → ordered (human) → received. Agents only add and update quotes.

| File | What it is |
|---|---|
| `master-bom.csv` | Master BOM v0: long-lead items LL-01…LL-20 with supplier, part number, unit cost, lead time, source link, price/lead basis, alternative supplier, need-by date and draft order ID |
| `cost-rollup.md` | Roll-up against SYS-022 and plan.md section 9, levers, schedule check |
| `calcs/allowances.md` | Every allowance, estimate and lead-time assumption, with its basis; price-basis codes |
| `calcs/rollup.py` | Produces the tables in `cost-rollup.md` from the CSV: `python3 00-program/bom/calcs/rollup.py` |
| `orders/ORD-*.md` | One **draft** order per supplier. Only the owner changes `status` to approved / placed / received |

## Columns added in v0 (2026-12-13)
`source_url`, `price_basis` (PAGE / LISTING / ALLOWANCE / TBD; see `calcs/allowances.md`), `lead_basis`
(PAGE / UNVERIFIED), `alt_supplier`, `alt_part_number`, `alt_unit_cost_usd`, `alt_source_url`, `need_by`, `order_id`.
The columns in front of them are unchanged.

## Open owner questions (v0)
* **Q1 · Wafer spend.** 40 wafers are allowed $8,500 (calcs A5), which is 3–7× the whole section 9 consumables line. Send the RFQs (ORD-007) now and decide once the quotes are in. The other route is to buy 1 µm-oxide wafers and get the Cr/Au deposited at a shared university facility. Recommendation: send both RFQs this week; the decision waits for the quotes.
* **Q2 · Arm warehouse.** Seeed US warehouse ($1,694.99) or the China/Germany price ($1,599) plus import handling? Recommendation: US warehouse, because it avoids customs uncertainty for $96.
* **Q3 · Granite size.** Keep 12 × 12 × 2 in (custom McMaster quote, allowance $400), or accept the $138 12 × 18 × 3 in plate? The larger plate breaks PRS-MFR-R01 and R07 (28.7 kg) and would need an ADR. Recommendation: keep 12 × 12 × 2.
* **Q4 · Stage micrometer.** No stock 50 mm scale with 10 µm divisions was found. Accept a 50 mm / 0.1 mm-division scale with an accuracy certificate (PRS-CXY to confirm R05 is met)? Recommendation: yes.
* **Q5 · Stage supplier.** PBC Linear's guide and rated load are unconfirmed and its lead time is "currently extended". Is the owner willing to call PBC before ordering, and to fall back to a different ballscrew stage if PBC ships after 2027-01-04?
