---
order_id: ORD-009
status: draft
supplier: JLCPCB
supplier_url: "https://jlcpcb.com/quote"
items: [LL-10]
est_subtotal_usd: 0.00 (+ TBD lines: LL-10a, LL-10b, LL-10c)
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-009 · JLCPCB · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-10a | PrecisionStepperController3X_v1.3 (≈ 218.8 × 124.1 mm) | PrecisionStepperController3X_v1.3.zip | 5 | TBD | TBD | TBD |
| LL-10b | balljoint_plate_pcb (≈ 160 × 85 mm) | balljoint_plate_pcb_jlcpcb.zip | 15 | TBD | TBD | TBD |
| LL-10c | EncoderBoard (≈ 170 × 110 mm) | EncoderBoard.zip | 5 | TBD | TBD | TBD |

Estimated subtotal: **$0.00** plus TBD lines LL-10a, LL-10b, LL-10c, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Upload the 3 zips from MicroManipulatorStepper/construction/v4_PCB_zip/: 2 layers, 1.6 mm FR4, HASL lead-free, green, default copper. Bare boards only; no PCBA (the boards take plug-in modules).
- [ ] Quantities: 2 fine stages need 2 control boards, 12 ball-joint plates and 2 encoder boards; JLC's minimum is 5 per design (calcs A7).
- [ ] Record the quoted total in master-bom.csv (LL-10).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Inspect visually; check one control board's power rails before populating it (ELC-MCB).
- [ ] Set `status: received` here and in `../master-bom.csv`.
