---
order_id: ORD-010
status: cancelled
superseded_by: stations/precision-station/units/tool-scribe/02-design/stylus-spec.md (RFQ)
supplier: Gesswein
supplier_url: "https://www.gesswein.com/products/diamond-cone-points-cp2-90"
items: [LL-11]
est_subtotal_usd: 412.14
need_by: 2027-02-01
place_by: 2027-01-08
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-010 · Gesswein · CANCELLED

> **Cancelled 2026-12-14 by the owner** (PRS-T1S design review, Q1; PR #21). Do not place this order. The Gesswein
> CP2 90° is a 3/8 in × 2 in dresser point with no stated tip radius and does not fit the scribe tool. The styli are
> sourced by the RFQ in `stations/precision-station/units/tool-scribe/02-design/stylus-spec.md` (owner sends it);
> master BOM line LL-11 now carries that RFQ. The text below is kept for the record.

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-11 | Diamond cone point, 90° | CP2 90° | 3 | 137.38 | 412.14 | LISTING |

Estimated subtotal: **$412.14**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-02-01**; place by **2027-01-08** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] **Phone Gesswein first:** the listing does not state the tip radius. PRS-T1S needs a 90° cone with a 2–5 µm tip radius and a shank it can clamp; ask for the radius and shank drawing.
- [ ] If the radius cannot be confirmed: Zeiss 90° / 5 µm diamond roughness stylus at $224.00 (listing, https://shop.metrology.zeiss.com/stylus-roughness-ml-22-b-7-ds-2-7-dse-1-2-zid625006-3047-000). PRS-T1S must confirm it can mount that stylus.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Image each tip at 10x on the PRS microscope once it runs; log the radius estimate per tip ID.
- [ ] Set `status: received` here and in `../master-bom.csv`.
