---
order_id: ORD-005
status: draft
supplier: Machine Vision Store (Basler)
supplier_url: "https://machinevisionstore.com/catalog/details/22042"
items: [LL-05]
est_subtotal_usd: 669.00
need_by: 2027-01-04
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-005 · Machine Vision Store (Basler) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/), owner action [MCORE-79](https://plane.raybello.com/voltpak/browse/MCORE-79/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

Owner decision 2026-12-13 (MCORE-79): order the Basler camera chosen in the PRS-OPT design (PR #5), not the DMK 37BUX264 ($845) drafted earlier. The owner's KP-2307V HDMI camera is kept for bench bring-up only; it fails PRS-OPT-R02 (colour, rolling shutter, compressed stream).

## Lines

| BOM | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|
| LL-05 | Basler ace 2 Basic USB3 mono camera, Sony IMX250 2/3", 2448 × 2048, 3.45 µm, global shutter, 75 fps, C-mount | a2A2448-75umBAS | 1 | 669.00 | 669.00 | LISTING |

Estimated subtotal: **$669.00**, excluding tax, shipping and duties. The price-basis codes are defined in `../calcs/allowances.md`; anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-18** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Confirm price and stock at Machine Vision Store. Other offers: [Basler shop](https://www.baslerweb.com/en/shop/a2a2448-75umbas/) €599, [Edmund #56-311](https://www.edmundoptics.com/p/basler-ace2-a2a2448-75umbas-monochrome-usb3-basic-camera/56311/) $945. Take the cheapest in-stock offer and update master-bom.csv.
- [ ] Part number must be exactly **a2A2448-75umBAS** (mono, "m"; not the colour "c" version).
- [ ] A USB3 cable with screw lock is not included; add Basler's 3 m USB 3.0 Micro-B screw-lock cable if the store offers it, or use one from stock.
- [ ] Linux driver: Basler pylon SDK + `pypylon` (SW-VIS, PRS-OPT-R09).
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Capture one frame on the cell PC with pylon Viewer; record the serial number.
- [ ] Set `status: received` here and in `../master-bom.csv`.
