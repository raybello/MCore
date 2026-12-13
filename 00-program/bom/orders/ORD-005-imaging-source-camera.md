---
order_id: ORD-005
status: draft
supplier: The Imaging Source (via OEMCameras)
supplier_url: "https://www.oemcameras.com/?p=3221"
items: [LL-05]
est_subtotal_usd: 845.00
need_by: 2027-01-04
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-005 · The Imaging Source (via OEMCameras) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-05 | USB 3.1 mono camera, Sony IMX264LLR 2/3", 2448 × 2048, 3.45 µm, up to 38 fps, C-mount | DMK 37BUX264 | 1 | 845.00 | 845.00 | LISTING |

Estimated subtotal: **$845.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-18** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Confirm price and stock (the listing was seen by search; the fetched page did not show the product). OEMCameras is closed 12-25 to 01-01, so order before 12-24.
- [ ] Confirm the Linux (Ubuntu 24.04) driver: tiscamera. SW-VIS needs it.
- [ ] Lower-cost alternative: Vision Datum Mars5000S-68UM-Lite at $470 (listing; that page now returns HTTP 410). Use it only if SW-VIS confirms a Linux SDK.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Capture one frame on the cell PC with the vendor tool; record the serial number.
- [ ] Set `status: received` here and in `../master-bom.csv`.
