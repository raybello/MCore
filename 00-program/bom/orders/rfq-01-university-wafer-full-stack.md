---
rfq_id: RFQ-01
status: draft
route: "A (oxidation + Cr/Au from one supplier, on our wafers)"
to: "University Wafer (quote form at https://universitywafer.com/gold-coated-silicon-wafers.html)"
items: [LL-08b]
qty: 9
related_order: ORD-007
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-14
sent_by:
sent_date:
quote_ref:
---
# RFQ-01 · University Wafer · oxidation + Cr 10 nm / Au 200 nm on 9 customer-supplied 100 mm Si wafers · DRAFT

Owner decision 2026-12-13 (Q1): send this RFQ and RFQ-02a/02b, then choose the route on the quotes. The **owner sends this email**; agents do not. Fill in the signature before sending. No contact details are stored in the repo.

**Owner decisions 2026-12-13 / 2026-12-14:** quantity **9** (batch 2, one Cr/Au deposition lot). Batch 2 is made
from **9 of the 10 bare stonylab wafers the owner already bought** (LL-08a: 4-inch prime N-type <100> SSP,
low resistivity); the 10th stays bare for scribe trials. Their 0.5–1 µm thermal oxide comes from an
**oxidation service** (owner, 2026-12-14), not from bought oxidised wafers. The oxide under the metal is
**required**: low-resistivity Si would short the traces (SYS-009 isolation). About 28 more coated wafers follow
around M3–M4 once yield is known, so the email asks for a repeat price.

Route A is now one vendor doing both services on our wafers (oxidise, then metallise), which saves the hop
between two vendors on route B. Before sending, the owner fills in the wafer thickness and resistivity from the
stonylab listing or packing slip.

---

**Subject:** RFQ: thermal oxide + Cr 10 nm / Au 200 nm on 9 customer-supplied 100 mm Si wafers

Hello,

Please quote oxidation and metallisation of wafers that we supply:

| Item | Specification |
|---|---|
| Quantity | 9 wafers now (one deposition run). Please also quote a repeat of about 25–30 complete wafers in 2–3 months **with substrates supplied by you** (Si, 100 mm, <100>, P- or N-type, any resistivity, 500–550 µm, SSP, SEMI primary flat; prime or test grade) |
| Wafers (we supply) | 9 × 100 mm Si, prime, N-type (phosphorus), <100>, single-side polished, low resistivity (<resistivity> Ω·cm), <thickness> µm; new, but not from a cleanroom-sealed pack, so please include your pre-furnace clean (e.g. RCA) |
| Oxide | Thermal SiO₂ **required**, 0.5–1.0 µm (1.0 µm ± 5 % preferred; wet oxide acceptable), under the metal on the polished side; please state the thickness you quote |
| Adhesion layer | Cr 10 nm |
| Metal | Au 200 nm, deposited in the same pump-down as the Cr (e-beam or sputter; please state which) |
| Data | Film-thickness measurement per lot (oxide and Au) |
| Packing | Individual wafer carriers or a cassette, cleanroom-bagged |
| Return | Ship back to the USA (address on order); please give the address to send our wafers to |

Please include price per wafer and per run for each step (oxidation, metallisation), any lot or setup charges, lead time after our wafers arrive, return shipping cost to the US, and quote validity.
If 200 nm Au is not standard, please quote your nearest standard thickness as well.

Thank you,
<name>
MCore
<contact>

---

## After sending (owner)
- [ ] Fill in `sent_by`, `sent_date` and `quote_ref`; save the quote PDF next to this file or link it.
- [ ] Enter the quoted unit price and lead time into `../master-bom.csv` (LL-08b, `price_basis: QUOTE`) and re-run `../calcs/rollup.py`.
