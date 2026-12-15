---
order_id: ORD-001
status: placed
supplier: Seeed Development Ltd (CN warehouse)
supplier_url: "https://www.seeedstudio.com/reBot-Arm-B601-DM-p-6740.html"
items: [LL-01, LL-23]
placed_total_usd: 1299.97
need_by: 2027-02-08
place_by: 2026-12-20
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
approved_by: owner
placed_by: owner
placed_date: 2026-12-15
po_or_order_no: "4000640767 (arm kit), 4000640785 (discharge module)"
---

# ORD-001 · Seeed Development Ltd · PLACED 2026-12-15

Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/). Placed by the owner on 2026-12-15. Two orders: 4000640767 (arm kit and accessories) and 4000640785 (discharge module). Ships from the CN warehouse via DHL, estimated 2–5 working days, terms DAP.

## Lines — as invoiced

### Order 4000640767 (arm kit and accessories)

| BOM | Description | SKU(s) | Qty | Unit $ | Ext $ |
|---|---|---|---|---|---|
| LL-01 | reBot Arm B601-DM Unassembled Kit · Body Motor Kit | E26041401-1000631 | 1 | 829.00 | 829.00 |
| LL-01 | reBot Arm B601-DM Unassembled Kit · Body Structure Kit | 43-100045679-1000, 29903-100009143 | 1 | 169.00 | 169.00 |
| LL-01 | Power Adapter Kit for reBot Arm B601-DM | — | 1 | 59.00 | 59.00 |
| spare | ReBot Soft Gripper (not used by cell; ATC carries the tools; kept as spare) | — | 1 | 9.90 | 9.90 |
| — | Discount WELCOME5OFF | — | — | −5.00 | −5.00 |
| — | Shipping (DHL, CN → CA) | — | — | — | 144.60 |
| **Total 4000640767** | | | | | **$1,206.50** |

### Order 4000640785 (discharge module)

| BOM | Description | Part no. | Qty | Unit $ | Ext $ |
|---|---|---|---|---|---|
| LL-23 | Circuit Protection and Emergency Stop Switch Module for reBot Arm B601-DM | 100050746 | 1 | 59.90 | 59.90 |
| — | Shipping (DHL, CN → CA) | — | — | — | 33.57 |
| **Total 4000640785** | | | | | **$93.47** |

HS code declared: 8537109090 (order 4000640785).

**Combined grand total: USD $1,299.97 / CAD $1,927.66** (order 4000640767: CAD $1,786.97 at 1.481 implied; order 4000640785: CAD $140.69 at 1.505 implied; rates include payment conversion spread). Both orders placed 2026-12-15; DAP — Canadian customs duties, GST/HST and any broker fee are payable by the owner on delivery.

Import cost ESTIMATE (see `../master-bom.csv` LL-IMP-001):
- HST 13% on ~CAD $1,612 goods value for duty: ≈ CAD $210
- Duty: HS 8537.10.90 (order 4000640785) = 0% MFN confirmed (CBSA 2026 Customs Tariff ch. 85). Order 4000640767 (arm kit) HS UNVERIFIED — likely HS 8479.50.90 (industrial robots, NES; GRI 2(a) for unassembled articles), MFN 0% (CBSA 2026 ch. 84); confirm on receipt.
- DHL brokerage: DHL Express Canada published rate (effective 2027-01-01): $16.50 clearance + $18.50 duty tax (non-account) or $12.50 (account holder) per shipment; 2 shipments = **CAD $58–70 ESTIMATE** (source: https://mydhl.express.dhl/ca/en/ship/customs-services.html)
- **Total import cost ESTIMATE: CAD $268–280**
- **Landed cost ESTIMATE: CAD $2,196–$2,208** ($1,927.66 + $210 HST + $58–70 brokerage)

## Differences from the draft

| Item | Draft | Placed | Impact |
|---|---|---|---|
| Arm kit | Assembled Kit with Gripper, SKU 100065783, **$1,694.99** (US warehouse) | Unassembled Kit (Body Motor Kit + Body Structure Kit), **$998.00** (CN warehouse) | **−$696.99 on the arm line** vs draft; kit requires Seeed assembly guide at build (see `04-build/build-plan.md`) |
| Warehouse | Seeed US warehouse | CN warehouse (DHL 2–5 working days, DAP) | Shipping now **$144.60** (not in draft) |
| Discharge module | Separate order open, ship with arm TBD | Separate order **4000640785**, $59.90 + $33.57 shipping | Confirmed bought; total $93.47 |
| Gripper | On draft arm line (included in $1,694.99) | Ordered separately at $9.90 (spare; not in cell BOM) | Kept as spare; remove no design reference |

## On receipt

- [ ] Inventory against the packing list (body motor kit, body structure kit, power adapter, soft gripper, DAMIAO USB-CAN board, XT30 power separation board, hex keys, USB cable; discharge module in second parcel with its e-stop button).
- [ ] Weigh the arm on receipt and record the actual mass against ARM-INT-R16 (design 4.7 kg).
- [ ] Check assembly state: kit should arrive unassembled; begin Seeed assembly guide (ARM-INT 04-build/build-plan.md, step B1).
- [ ] Check discharge module clamp threshold per 04-build/build-plan.md receipt check.
- [ ] Photograph the labels and serials into stations/arm-station/units/arm-integration/04-build/.
- [ ] Set `status: received` here and in `../master-bom.csv`.
