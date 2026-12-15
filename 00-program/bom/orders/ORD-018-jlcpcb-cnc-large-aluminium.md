---
order_id: ORD-018
status: draft
supplier: JLCPCB (JLCCNC, CNC machining)
supplier_url: "https://jlccnc.com/"
items: [FST-BAS-M, DCK-BAR, MFR-108]
est_subtotal_usd: 360.00
tbd_lines: []
need_by: 2027-01-05
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-14
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-018 · JLCPCB CNC · three large 6061 parts moved off the Carvera · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM); units
[MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/) (PRS-FST),
[MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) (PRS-DCK),
[MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/) (PRS-MFR); route change noted on
[MCORE-179](https://plane.raybello.com/voltpak/browse/MCORE-179/). Status stays **draft** until the owner approves and
places the order (AGENTS.md section 4). Agents do not order.

**Why:** owner decision 2026-12-14 (`../carvera-rev1.md` section 6a, Q4): one Carvera cannot carry the M1 batch
(240 h due against 120 h). These three parts are 137.6 h of it; with them at JLCPCB the Carvera queue is 242 h and
meets M1 (18 h slack), M2 and M3 (`../calcs/carvera_rev1_results.md` section C). The route change is in each unit's
build-stage `04-build/bom-changes.csv`.

## Lines (one JLCCNC cart)

| Part | Unit | Files (upload STEP + PDF with the same base name) | Material / finish | Qty | Envelope [mm] | Unit $ | Ext $ | Price basis |
|---|---|---|---|---|---|---|---|---|
| FST-BAS-M fine-stage base frame v1.0 | PRS-FST | `stations/precision-station/units/fine-stage/04-build/jlcpcb/FST-BAS-M.step`, `.pdf` | 6061-T6, as machined | 1 | 140 × 140 × 53.6 | 120.00 | 120.00 | ESTIMATE |
| DCK-BAR dock bar **rev B** (side slide-in, owner decision 2026-12-14, PR #65 option 2) | PRS-DCK | `stations/precision-station/units/tool-dock/04-build/jlcpcb/DCK-BAR.step`, `.pdf` | 6061-T6, as machined | 1 | 260 × 58.5 × 29.5 | 120.00 | 120.00 | ESTIMATE |
| MFR-108 bridge plate rev. B | PRS-MFR | `stations/precision-station/units/metrology-frame/04-build/jlcpcb/MFR-108.step`, `.pdf` | 6061-T6, as machined | 1 | 290 × 25.4 × 150 | 120.00 | 120.00 | ESTIMATE |

Estimated subtotal **$360.00** before shipping and tax. **Price basis:** no JLC price was read (JLCCNC prices come
from an upload quote with manual review, [ordering guidelines](https://jlccnc.com/help/article/cnc-machining-ordering-guidelines)).
$120 per part is the repo's own JLCPCB CNC estimate for a part of this class (MFR-101 column, $120 each, PRS-MFR
`02-design/bom.csv`), UNVERIFIED. Expect FST-BAS-M to quote highest (inclined pads, possibly 5-axis) and MFR-108
to be driven by its 2.1 kg of material. Shipping UNVERIFIED. Cost effect: +$278 per cell against Carvera stock
(`../cost-allocations.md`); an owner question in the PR, lever = mill in house again for later cells.
Quantity: 1 per cell; **no spares agreed** (add one only if the quote shows a small second-piece price; the owner's call).

Renders, drawings and the check on receipt: each unit's `04-build/jlcpcb/README.md`.

| | | |
|---|---|---|
| ![FST-BAS-M](../../../stations/precision-station/units/fine-stage/04-build/jlcpcb/FST-BAS-M_renders.png) | ![DCK-BAR](../../../stations/precision-station/units/tool-dock/04-build/jlcpcb/DCK-BAR_renders.png) | ![MFR-108](../../../stations/precision-station/units/metrology-frame/04-build/jlcpcb/MFR-108_renders.png) |

## Lead time and dates

| | Date | Basis |
|---|---|---|
| Place by | **2026-12-18** | `carvera-rev1.md` 6a (JLC_ORDER in `carvera_rev1.py`) |
| Production | from 3 business days, after manual review | [jlccnc.com capabilities](https://jlccnc.com/capabilities/cnc-machining-service) |
| Arrives | ≈ 2027-01-02 (15 days door to door) | repo JLCPCB basis (MFR-101 15 d, CTS-J01 12 d), UNVERIFIED |
| Need by | 2027-01-05 | MFR-108 and DCK-BAR go on the PRS bench rig (P1); M1 is 2027-01-24 |
| CNY rule | met (China orders by 2027-01-15, plan.md 10.2 / R11) | |

## Order settings and checks in JLC's quote (do these before paying)

1. **Upload both files per part**, STEP and PDF with the same base name. If the upload refuses PDF drawings
   (one JLC page lists DWG/DXF only), say so on the Plane item and an agent exports DXF.
2. **Material:** Aluminum **6061-T6** for all three (not 6061-T651 substitutes without asking: fine either way, T651 is
   the stress-relieved plate and is better for MFR-108).
3. **Finish:** **As machined** (standard deburr). **No anodizing, no bead blasting** (H7 bores, grooves and datum faces
   must stay as cut).
4. **Tolerance:** choose the option that **annotates tolerances from the 2D drawing** (not "ISO 2768-m only"). The
   drawing flags (pink rows on sheet 2) are:
   * FST-BAS-M: underside flatness 0.02; 2 × Ø4 H7 dowel holes 103.92 ± 0.02 apart;
   * DCK-BAR (rev B): groove width **4.00 +0/−0.01** (six grooves), pad flatness 0.02, groove edges sharp; 3 lead-in
     posts, top z 41.5 ±0.05, pad back edge y −41.5 ±0.1 (drawing rows 8 and 9);
   * MFR-108: 2 × Ø4 H7 dowel holes 97.00 ± 0.02 apart.
   If the review says a tolerance cannot be held, accept JLC's best (±0.02 / reamed H7) and keep the in-house
   fallback written in the drawing (hand reamer, pin press check, face or lap). Do not drop the H7 call-outs.
5. **Threads: select "Threads: YES"** and check the thread list matches the drawings: FST-BAS-M none; DCK-BAR
   6 × M2.5 (thread 5), 2 × M2 (thread 3), 2 × M5 (thread 5); MFR-108 4 × M6 (thread 12). If JLC refuses M2 or M2.5,
   accept tap-drill holes only (Ø1.6 / Ø2.05, already in the STEP) and tap by hand.
6. **Quantity:** 1 each (see spares above).
7. **Review the manual-review notes** before paying: any change JLC proposes to internal radii, the 0.236 mm groove
   walls of DCK-BAR or the inclined pads of FST-BAS-M is a design question: reply on the Plane item before accepting.
8. Record the order number, price per part and promised ship date here (`placed_by`, `placed_date`, `po_or_order_no`,
   unit prices) and in each unit's `04-build/build-log.md`.

## Not in this order
* MFR-101 bridge columns (JLCPCB or SendCutSend, quotes in [MCORE-119](https://plane.raybello.com/voltpak/browse/MCORE-119/)): could
  share the JLC cart and shipping if that quote is ready by 2026-12-18 and MCORE-121 is closed; not required.
* OPT-BODY and the UP-*-M set stay on the Carvera unless the measured cutting rate is more than about 15 % slower than
  assumed (`carvera-rev1.md` 6a, decide by 2027-01-05).
