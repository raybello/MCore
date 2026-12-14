---
order_id: ORD-004
status: draft
supplier: Thorlabs
supplier_url: "https://www.thorlabs.com/thorproduct.cfm?partnumber=AC254-200-A"
items: [LL-04, LL-06]
est_subtotal_usd: 531.68
need_by: 2027-01-04
place_by: 2026-12-16
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-13
revised_by: agent:claude-prs-opt
revised: 2026-12-14
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-004 · Thorlabs (+ one Mean Well driver) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM), [MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/) (PRS-OPT). Owner action: [MCORE-79](https://plane.raybello.com/voltpak/browse/MCORE-79/). Status stays **draft** until the owner approves and places the order (AGENTS.md section 4). Agents do not order.

**Revised 2026-12-14 (PRS-OPT design review, decision O2):** the tube lens is the **AC254-200-A** achromat the design
calls for, not the TTL200-A. The TTL200-A ($572.99) is only bought if the USAF corner test (PRS-OPT-R03) fails. That
saves ≈ $380 against the $450 TTL200-A allowance (A1). The illuminator part list from the PRS-OPT design
(`stations/precision-station/units/microscope/02-design/bom.csv`) replaces the LL-06 allowance, so the order can be split and placed.

## Lines

| BOM | PRS-OPT id | Description | Part no. | Qty | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|---|
| LL-04 | OPT-TL | Tube lens, achromat f = 200 mm, Ø25.4, AR 400–700 nm | AC254-200-A | 1 | 71.30 | 71.30 | LISTING (old catalog page, UNVERIFIED) |
| LL-06 | OPT-LED | Mounted LED 590 nm, ≥ 230 mW at 1000 mA | M590L4 | 1 | 254.08 | 254.08 | PAGE (thorlabs.com/item/M590L4) |
| LL-06 | OPT-BS | Plate beamsplitter 50:50, Ø25.4, 450–600 nm, 45° | EBS1 | 1 | 28.30 | 28.30 | LISTING (old catalog, UNVERIFIED) |
| LL-06 | OPT-COL | Aspheric condenser f = 20.1 mm, Ø25, AR 350–700 nm | ACL2520U-A | 1 | 30.00 | 30.00 | ALLOWANCE (estimate, UNVERIFIED) |
| LL-06 | OPT-DIF | Ground-glass diffuser Ø25.4, 600 grit | DG10-600 | 1 | 30.00 | 30.00 | ALLOWANCE (estimate, UNVERIFIED) |
| LL-06 | OPT-TUBE | SM1 tubes and adapters: 2 × SM1L30, 2 × SM1L10, 1 × SM1A10 (SM1 → C-mount), 2 × SM1RR | SM1L30, SM1L10, SM1A10, SM1RR | 1 set | 110.00 | 110.00 | ALLOWANCE (estimate, UNVERIFIED) |
| LL-06 | OPT-DRV | Constant-current LED driver 1000 mA, 24 V in, analog DIM — **not Thorlabs: DigiKey / Mouser** | Mean Well LDD-1000HS | 1 | 8.00 | 8.00 | LISTING (findchips, UNVERIFIED) |

Estimated subtotal: **$531.68** (Thorlabs $523.68 + Mean Well $8.00), excluding tax, shipping and duties. Was $1,150.00
(TTL200-A allowance $450 + illuminator cap $700). The price-basis codes are defined in `../calcs/allowances.md`;
anything other than PAGE is UNVERIFIED.

Need by **2027-01-04**; place by **2026-12-16** to make that date with the estimated lead time in `../master-bom.csv`.

## Before placing (owner)

- [ ] Price every Thorlabs line in the cart and enter it here (only M590L4 is a fetched page price).
- [ ] **Split:** the Thorlabs lines are one cart; the LDD-1000HS goes with another DigiKey/Mouser order (the LDD-1000H
      without "S" is obsolete at DigiKey; the HS pin version is the one in the design). Check its data sheet: the DIM
      pin must accept a DC voltage (PRS-OPT-R04, DR-11: no PWM).
- [ ] **SM1A9 vs SM1A10:** confirm the thread direction against the Basler a2A2448's internal C-mount before ordering
      (PRS-OPT design, receiving inspection §3).
- [ ] Do **not** add the TTL200-A. It is the fallback only if the USAF corner test fails (PRS-OPT-R03).
- [ ] The calibration grid is a separate owner purchase (PRS-OPT `bom.csv` OPT-GRID shortlist), not on this order.
- [ ] Ship-to address and payment entered by the owner (not recorded in the repo).
- [ ] After placing: set `status: placed`, fill `placed_by`, `placed_date`, `po_or_order_no`, and update `unit_cost_usd`, `lead_time_days` and `status` in `../master-bom.csv`.

## On receipt

- [ ] Check the coatings for damage; keep the caps on until the bridge is assembled.
- [ ] Weigh the LED assembly and the tube set (PRS-OPT `calcs/mass_heat.md`).
- [ ] Set `status: received` here and in `../master-bom.csv`.
