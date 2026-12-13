---
rfq_id: RFQ-02a
status: draft
route: "B, step 1 (oxidised wafers; metal deposited separately, see RFQ-02b)"
to: "Rogue Valley Microdevices (sales@roguevalleymicro.com, as given on its thermal-oxide product pages)"
items: [LL-08b]
qty: 10
related_order: ORD-007
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
sent_by:
sent_date:
quote_ref:
---
# RFQ-02a · Rogue Valley Microdevices · 10 × 100 mm Si with 0.5–1 µm thermal oxide · DRAFT

Route B buys oxidised wafers here and has the Cr/Au deposited by a second supplier (RFQ-02b). The **owner sends this email**. The allowance basis is in `../calcs/allowances.md` A5: about $1,800 per lot of 25, from listings for thinner oxides.

**Owner decision 2026-12-13:** quantity **10** (batch 2 of two batches of 10; batch 1 is 10 bare wafers the owner
already bought for scribe trials). The 0.5–1 µm thermal oxide under the metal is **required**: low-resistivity Si
would short the traces (SYS-009 isolation). About 27 more wafers follow around M3–M4 once yield is known, so the
email asks for a repeat price.

**Open owner choice:** buy oxidised wafers here, **or** send 10 bare wafers to an oxidation service (not yet
identified or priced). If Rogue Valley sells only lots of 25, the 15 extra oxidised wafers are kept for the later
purchase (they still need Cr/Au). The email below asks for both options.

---

**Subject:** RFQ: 10 × 100 mm Si wafers with 0.5–1 µm thermal oxide

Hello,

Please quote:

| Item | Specification |
|---|---|
| Quantity | 10 wafers (please also quote 1 lot of 25 if 10 is not possible) |
| Substrate | Si, 100 mm, <100>, P- or N-type, any resistivity, 500–550 µm, SSP, SEMI primary flat; test grade acceptable |
| Oxide | Thermal SiO₂ 0.5–1.0 µm (1.0 µm ± 5 % preferred), wet oxide acceptable; please state the thickness you quote |
| Data | Oxide thickness measurement per lot |
| Packing | Cassette, cleanroom-bagged |
| Ship to | USA, or directly to our metallisation vendor (to be confirmed) |

Please include the price per lot, lead time from PO, shipping, and whether you can also deposit Cr 10 nm + Au 200 nm on these wafers or recommend a partner who can. Please also say whether you would oxidise customer-supplied 100 mm wafers, and at what price.

Thank you,
<name>
MCore
<contact>

---

## After sending (owner)
- [ ] Fill in `sent_by`, `sent_date` and `quote_ref`; record the quote in `../master-bom.csv` LL-08b notes.
