# ADR-0009 · S1813-class positive resist as scribe mask

* Status: accepted (owner, 2026-12-13, MCORE-92) — formalises owner decision 3 (plan 14: "default; change via ADR")
* Date: 2026-12-13
* Plane: MCORE-63
* Related: CTS-SPN-R05, CUR-HOT (soft bake since ADR-0021; was CTS-HOT), DR-11, PRC-RCP-R01/R04; ADR-0008

## Context
The resist is used only as an etch mask cut by a stylus; it is never exposed. It must: spin to
1.2–1.5 µm uniformly, survive KI/I₂ and ceric ammonium nitrate etchants, strip in acetone/IPA, and be
handled under amber light. S1813 (Microposit / Kayaku) is the common reference: ~1.3 µm at 4000 rpm,
soft-bake 115 °C / 60 s (Kayaku S1800 series datasheet,
https://kayakuam.com/wp-content/uploads/2019/09/S1800-G2-Data-Sheet.pdf — URL UNVERIFIED).

## Decision
Use S1813-class positive resist, 1.3 µm ±3 % (CTS-SPN-R05), soft-baked on CUR-HOT (ADR-0021; CTS-HOT was dropped 2026-12-14), amber light only
(DR-11, 590 nm is outside its g/h/i-line sensitivity). PRC-RCP may replace it with a harder or
thinner resist through a superseding ADR if the scribe DOE needs it.

## Consequences
* Positive resist is never exposed, so it stays soluble in acetone: strip is easy, but any UV leak
  does not harm the mask either (it only becomes developer-soluble, which the process never uses).
* The resist solvent (PGMEA) is flammable (flash point ~42 °C, SDS); coat and bake vapour goes to the
  CTS bowl exhaust.
* Shelf life and storage temperature become consumable-handling rules (GTM-DOC).
