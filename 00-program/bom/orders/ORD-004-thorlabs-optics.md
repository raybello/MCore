---
order_id: ORD-004
status: draft
supplier: Thorlabs
supplier_url: "https://www.thorlabs.com/thorproduct.cfm?partnumber=TTL200-A"
items: [LL-04, LL-06]
est_subtotal_usd: 1150.00
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-004 · Thorlabs · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-04 | Tube lens, f = 200 mm, 350–700 nm AR | TTL200-A | 1 | 450.00 | 450.00 | ALLOWANCE |
| LL-06 | Coaxial illuminator parts (cube, beamsplitter, 590 nm mounted LED, CC driver), list from PRS-OPT design | TBD | 1 | 700.00 | 700.00 | ALLOWANCE |

Estimated subtotal: **$1,150.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Price TTL200-A on thorlabs.com and enter it here (the allowance is calcs A1).
- [ ] **Split this order:** place LL-04 now. Place the LL-06 lines only when PRS-OPT design lists exact part numbers and confirms 590 nm, constant current, PWM-free (PRS-OPT-R04, DR-11), within the $700 cap (calcs A2).
- [ ] Check the thread adapters between the M26 objective, the tube lens and the C-mount camera; PRS-OPT owns the optical train.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Check the coatings for damage; keep the caps on until the bridge is assembled.
- [ ] Set `status: received` here and in `../master-bom.csv`.
