---
rfq_id: RFQ-01
status: draft
route: "A (full stack from one supplier)"
to: "University Wafer (quote form at https://universitywafer.com/gold-coated-silicon-wafers.html)"
items: [LL-08]
qty: 40
related_order: ORD-007
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
sent_by:
sent_date:
quote_ref:
---
# RFQ-01 · University Wafer · 40 × 100 mm Si / 1 µm SiO₂ / Cr 10 nm / Au 200 nm · DRAFT

Owner decision 2026-12-13 (Q1): send this RFQ and RFQ-02a/02b, then choose the route on the quotes. The **owner sends this email**; agents do not. Fill in the signature before sending. No contact details are stored in the repo.

---

**Subject:** RFQ: 40 × 100 mm Si wafers, 1 µm thermal oxide, Cr 10 nm / Au 200 nm

Hello,

Please quote the following coated wafers:

| Item | Specification |
|---|---|
| Quantity | 40 wafers (please also quote 25 and 50 for comparison) |
| Substrate | Si, 100 mm, P-type (boron) <100>, 500–550 µm, single-side polished, SEMI primary flat. Prime or test grade; please quote both if test grade is cheaper |
| Oxide | Thermal SiO₂ 1.0 µm ± 5 % (wet oxide acceptable), polished side |
| Adhesion layer | Cr 10 nm |
| Metal | Au 200 nm, deposited in the same pump-down as the Cr (e-beam or sputter; please state which) |
| Data | Film-thickness measurement per lot (oxide and Au) |
| Packing | Individual wafer carriers or a cassette, cleanroom-bagged |
| Ship to | USA (address on order) |

Please include unit price, any lot or setup charges, lead time from PO, shipping cost to the US, and quote validity.
If 200 nm Au is not standard, please quote your nearest standard thickness as well.

Thank you,
<name>
MCore
<contact>

---

## After sending (owner)
- [ ] Fill in `sent_by`, `sent_date` and `quote_ref`; save the quote PDF next to this file or link it.
- [ ] Enter the quoted unit price and lead time into `../master-bom.csv` (LL-08, `price_basis: QUOTE`) and re-run `../calcs/rollup.py`.
