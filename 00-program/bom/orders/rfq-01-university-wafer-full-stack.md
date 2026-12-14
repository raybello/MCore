---
rfq_id: RFQ-01
status: draft
route: "A (full stack from one supplier)"
to: "University Wafer (quote form at https://universitywafer.com/gold-coated-silicon-wafers.html)"
items: [LL-08b]
qty: 9
related_order: ORD-007
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
sent_by:
sent_date:
quote_ref:
---
# RFQ-01 · University Wafer · 9 × 100 mm Si / 0.5–1 µm SiO₂ / Cr 10 nm / Au 200 nm · DRAFT

Owner decision 2026-12-13 (Q1): send this RFQ and RFQ-02a/02b, then choose the route on the quotes. The **owner sends this email**; agents do not. Fill in the signature before sending. No contact details are stored in the repo.

**Owner decisions 2026-12-13:** quantity **9** (batch 2, one Cr/Au deposition lot; first set at 10; batch 1 is
10 bare wafers the owner already bought for scribe trials). The 0.5–1 µm thermal oxide under the metal is **required**: low-resistivity Si
would short the traces (SYS-009 isolation). About 28 more wafers follow around M3–M4 once yield is known, so the
email asks for a repeat price.

---

**Subject:** RFQ: 9 × 100 mm Si wafers, thermal oxide, Cr 10 nm / Au 200 nm

Hello,

Please quote the following coated wafers:

| Item | Specification |
|---|---|
| Quantity | 9 wafers now (one deposition run; please also quote a repeat order of about 25–30 in 2–3 months) |
| Substrate | Si, 100 mm, <100>, P- or N-type, any resistivity, 500–550 µm, single-side polished, SEMI primary flat. Prime or test grade; please quote both if test grade is cheaper |
| Oxide | Thermal SiO₂ **required**, 0.5–1.0 µm (1.0 µm ± 5 % preferred; wet oxide acceptable), under the metal on the polished side; please state the thickness you quote |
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
- [ ] Enter the quoted unit price and lead time into `../master-bom.csv` (LL-08b, `price_basis: QUOTE`) and re-run `../calcs/rollup.py`.
