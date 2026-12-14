---
rfq_id: RFQ-02b
status: draft
route: "B, step 2 (Cr/Au deposition on customer-supplied oxidised wafers)"
to: "TBD by owner. Candidates: University Wafer (its page quotes metallisation lot charges, customer example #256983), or a shared university cleanroom with e-beam or sputter service"
items: [LL-08b]
qty: 9
related_order: ORD-007
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-14
sent_by:
sent_date:
quote_ref:
---
# RFQ-02b · Cr/Au deposition service · 9 wafers · DRAFT

Route B, step 2. The **owner chooses the recipient and sends this email**. No deposition vendor's price was verified in this session. The allowance basis (University Wafer example: a lot charge of 980 per 9 wafers, 5 nm Cr / 500 nm Au) is in `../calcs/allowances.md` A5.

**Owner decisions 2026-12-13 / 2026-12-14:** quantity **9** (batch 2, one Cr/Au deposition lot). Batch 2 is made
from **9 of the 10 bare stonylab wafers the owner already bought** (LL-08a: 4-inch prime N-type <100> SSP,
low resistivity); the 10th stays bare for scribe trials. Their 0.5–1 µm thermal oxide comes from an
**oxidation service** (owner, 2026-12-14), not from bought oxidised wafers. The oxide under the metal is
**required**: low-resistivity Si would short the traces (SYS-009 isolation). About 28 more coated wafers follow
around M3–M4 once yield is known, so the email asks for a repeat price.

The wafers reach this vendor from the oxidation service (RFQ-02a) already carrying the oxide. The one wafer kept
bare (and any later bare scribe-trial wafers) must **not** be sent for metallisation without oxide.

---

**Subject:** RFQ: Cr 10 nm / Au 200 nm deposition on 9 customer-supplied 100 mm wafers

Hello,

We would like a quote for metallisation of wafers that we supply:

| Item | Specification |
|---|---|
| Wafers | 9 × 100 mm N-type <100> SSP Si with 0.5–1 µm thermal SiO₂ (we supply them; shipped in a cassette directly from our oxidation vendor); a repeat of about 25–30 in 2–3 months |
| Pre-clean | Your standard pre-deposition clean (e.g. in-situ sputter etch or O₂ plasma); please state it |
| Films | Cr 10 nm adhesion + Au 200 nm, same pump-down, polished side only |
| Uniformity | Please state the expected thickness uniformity over 100 mm |
| Data | Thickness measurement per run |
| Return | Ship back to the USA in the original cassettes |

Please include price per run and per wafer, wafers per run (we send 9, sized to one run of 9; please say if your run holds a different number), lead time after the wafers arrive, and the shipping address for our wafers.

Thank you,
<name>
MCore
<contact>

---

## After sending (owner)
- [ ] Fill in `to` with the chosen vendor, plus `sent_by`, `sent_date` and `quote_ref`.
- [ ] Compare RFQ-01 against RFQ-02a + RFQ-02b (total cost and total lead time, including shipping our wafers to the first vendor and between vendors), then place ORD-007 with the chosen route.
