---
rfq_id: RFQ-02a
status: draft
route: "B, step 1 (thermal-oxidation service on customer-supplied bare wafers; metal deposited separately, see RFQ-02b)"
to: "TBD by owner. Candidates: Rogue Valley Microdevices (sales@roguevalleymicro.com, as given on its thermal-oxide product pages) or Pure Wafer (thermal oxidation service, 100–300 mm, wet oxide 1,000–100,000 Å: https://purewafer.com/films/thermaloxidation)"
items: [LL-08b]
qty: 9
related_order: ORD-007
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-14
sent_by:
sent_date:
quote_ref:
---
# RFQ-02a · Thermal-oxidation service · 9 customer-supplied 100 mm Si wafers, 0.5–1 µm SiO₂ · DRAFT

Route B, step 1: a service grows the oxide on wafers **we supply**; a second vendor then deposits the Cr/Au
(RFQ-02b). The **owner chooses the recipient and sends this email**. No oxidation-service price was found
published (searched 2026-12-14; Rogue Valley and Pure Wafer quote on request). The allowance in
`../calcs/wafer_batches.py` W2 uses the A5 oxidised-lot price ($1,800 per lot of 25 **including** substrates) as
a ceiling for one service run.

**Owner decisions 2026-12-14** (plan.md 14 #25): batch 2's oxide comes from an **oxidation service on our bare
wafers**, not from bought oxidised wafers. The wafers are **9 of the 10** stonylab wafers the owner bought on
2026-12-13 (LL-08a); the 10th stays bare for scribe trials. Quantity **9** = one Cr/Au deposition lot (owner,
2026-12-13). The 0.5–1 µm thermal oxide under the metal is **required**: the substrate is low-resistivity
N-type Si and would short the traces (SYS-009 isolation). About 28 more coated wafers follow around M3–M4 once
yield is known (W4), so the email asks for a repeat price.

Before sending, the owner fills in the wafer thickness and resistivity from the stonylab listing or packing slip
(not recorded in the repo yet). The wafers came from a retail listing, not in cleanroom packaging, so the email
asks for a pre-furnace clean.

---

**Subject:** RFQ: thermal oxidation (0.5–1 µm) of 9 customer-supplied 100 mm Si wafers

Hello,

We would like a quote for thermal oxidation of wafers that we supply:

| Item | Specification |
|---|---|
| Wafers (we supply) | 9 × 100 mm Si, prime, N-type (phosphorus), <100>, single-side polished, low resistivity (<resistivity> Ω·cm), <thickness> µm; shipped in a cassette. A repeat of about 25–30 wafers may follow in 2–3 months |
| Pre-clean | Your standard pre-furnace clean (e.g. RCA); the wafers are new but not from a cleanroom-sealed pack. Please state the clean you use |
| Oxide | Thermal SiO₂ 0.5–1.0 µm (1.0 µm ± 5 % preferred), wet oxide acceptable; both sides is fine. Please state the thickness and uniformity you quote |
| Data | Oxide thickness measurement per run (ellipsometry or reflectometry) |
| Return | Cassette, cleanroom-bagged, shipped to our Cr/Au deposition vendor or back to us (to be confirmed) |

Please include the price per run and per wafer, any setup or minimum charge, how many wafers a run holds, lead
time after the wafers arrive, the address to ship our wafers to, and return shipping. Please also say whether you
can deposit Cr 10 nm + Au 200 nm on these wafers after oxidation, or recommend a partner who can.

Thank you,
<name>
MCore
<contact>

---

## After sending (owner)
- [ ] Fill in `to`, `sent_by`, `sent_date` and `quote_ref`; record the quote in `../master-bom.csv` LL-08b notes.
- [ ] Ship the 9 wafers only after a route is chosen (RFQ-01 alone, or RFQ-02a + RFQ-02b; ORD-007).
