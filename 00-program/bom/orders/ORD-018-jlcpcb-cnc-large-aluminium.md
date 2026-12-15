---
order_id: ORD-018
status: draft
supplier: JLCPCB (JLCCNC, CNC machining)
supplier_url: "https://jlccnc.com/"
items: [FST-BAS-M, DCK-BAR, MFR-108, WEE-M01, RCK-M05, WET-R03, ARM-INT-P05]
optional_items: [CTS-M03]
est_subtotal_usd: 840.00
tbd_lines: []
need_by: 2027-01-05
place_by: 2026-12-18
prepared_by: agent:claude-pgm-bom
prepared: 2026-12-14
updated: 2026-12-15
approved_by:
placed_by:
placed_date:
po_or_order_no:
---

# ORD-018 · JLCPCB CNC · seven 6061 parts moved off the Carvera (M1 + M3 batches) · DRAFT

Plane: [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) (PGM-BOM); units
[MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/) (PRS-FST),
[MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) (PRS-DCK),
[MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/) (PRS-MFR),
[MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/) (ARM-WEE),
[MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) (ARM-RCK),
[MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC),
[MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT); route change noted on
[MCORE-179](https://plane.raybello.com/voltpak/browse/MCORE-179/). Owner action:
[MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/) (`[YOU]` place ORD-018). Status stays **draft** until the owner approves and
places the order (AGENTS.md section 4). Agents do not order.

**Why:**
* **M1 parts (owner decision 2026-12-14,** `../carvera-rev1.md` section 6a, Q4): one Carvera cannot carry the M1 batch
  (247 h due against 120 h). FST-BAS-M, DCK-BAR and MFR-108 are 137.6 h of it.
* **M3 parts (owner decision 2026-12-15, PM item 25,** `../carvera-rev1.md` Q5, `../calcs/carvera_rev1_results.md`
  split B): WEE-M01, RCK-M05 × 4, WET-R03 and ARM-INT-P05 are 55.9 h of the M3 batch; with WEE-FIX (7.2 h, the neck's
  angle fixture) no longer needed the M3 batch is 132.5 h and finishes **2027-03-17, on time** (360 h capacity,
  12 h slack). Without them it finished 2027-04-01, 11 days late.
* With all seven at JLCPCB the Carvera queue is **347.8 h** and meets M1 (2027-01-21), M2 (2027-02-15) and M3
  (2027-03-17) (`../calcs/carvera_rev1_results.md` section C, A2). The route change is in each unit's build-stage
  `04-build/bom-changes.csv`.

## Lines (one JLCCNC cart)

| # | Part | Unit | Files (upload STEP + PDF with the same base name) | Material / finish | Qty | Envelope [mm] | Unit $ | Ext $ | Price basis | Carvera h saved | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | FST-BAS-M fine-stage base frame v1.0 | PRS-FST | `stations/precision-station/units/fine-stage/04-build/jlcpcb/FST-BAS-M.step`, `.pdf` | 6061-T6, as machined | 1 | 140 × 140 × 53.6 | 120.00 | 120.00 | ESTIMATE (a) | 78.4 | M1 |
| 2 | DCK-BAR dock bar **rev B** (side slide-in, owner decision 2026-12-14, PR #65 option 2) | PRS-DCK | `stations/precision-station/units/tool-dock/04-build/jlcpcb/DCK-BAR.step`, `.pdf` | 6061-T6, as machined | 1 | 260 × 58.5 × 29.5 | 120.00 | 120.00 | ESTIMATE (a) | 37.8 | M1 |
| 3 | MFR-108 bridge plate rev. B | PRS-MFR | `stations/precision-station/units/metrology-frame/04-build/jlcpcb/MFR-108.step`, `.pdf` | 6061-T6, as machined | 1 | 290 × 25.4 × 150 | 120.00 | 120.00 | ESTIMATE (a) | 21.4 | M1 |
| 4 | WEE-M01 wafer fork **neck** (flange, 3 rack tabs with the 2.0 mm vees and 1.5 mm tab chamfers of PR #68, strut, base pad, vacuum channel) | ARM-WEE | `stations/arm-station/units/wafer-end-effector/04-build/jlcpcb/WEE-M01.step`, `.pdf` | 6061-T6, as machined, **bare: no anodize** (ESD ground path) | 1 | 77.6 × 72.7 × 62.9 | 120.00 | 120.00 | ESTIMATE (a) | 23.0 (+7.2 WEE-FIX) | M3 |
| 5 | RCK-M05 rack collar for docking tools (class D) | ARM-RCK | `stations/arm-station/units/tool-rack/04-build/jlcpcb/RCK-M05.step`, `.pdf` | 6061-T6, as machined | 4 | 89.3 × 80.5 × 6.5 | 45.00 | 180.00 | ESTIMATE (b) | 12.1 | M3 |
| 6 | WET-R03 bearing housing (CTS-SPN M03 drawing: open Ø19 H7 seats, 4 × Ø3.4 flange holes) | WET-BNC | `stations/wet-station/units/wet-bench/04-build/jlcpcb/WET-R03.step`, `.pdf` | 6061-T6, as machined | 1 | Ø60 × 60 | 120.00 | 120.00 | ESTIMATE (a) | 10.6 | M3 |
| 7 | ARM-INT-P05 teach pin tool rev B (ATC-TP plate in full + Ø10 pin body; ID PCB 47 k and Ø3 hardened pin fitted in house) | ARM-INT | `stations/arm-station/units/arm-integration/04-build/jlcpcb/ARM-INT-P05.step`, `.pdf` | 6061-T6, **hard anodize** (as the ATC-TP plates) | 1 | 53.3 × 52.9 × 34.3 | 60.00 | 60.00 | ESTIMATE (b) + (c) | 10.2 | M3 |
| | **Subtotal (7 lines, 10 pieces)** | | | | | | | **840.00** | | **193.4 (+7.2)** | |
| opt. | **CTS-M03** bearing housing for CTS-SPN, same STEP + PDF as line 6 (**owner choice, not in the total**) | CTS-SPN | as line 6 (`WET-R03.step`, `.pdf`, change the quantity to 2) | 6061-T6, as machined | (+1) | Ø60 × 60 | 120.00 | (120.00) | ESTIMATE (a), a second identical piece usually quotes lower | 10.6 (M2 batch) | M2 |

Estimated subtotal **$840.00** before shipping and tax (M1 parts $360, M3 parts $480). **Price basis:** no JLC price
was read (JLCCNC prices come from an upload quote with manual review,
[ordering guidelines](https://jlccnc.com/help/article/cnc-machining-ordering-guidelines)). (a) $120 per part: the
repo's JLCPCB CNC estimate for a part from more than 200 cm³ of stock (`carvera_rev1.py` JLC_LARGE, MFR-101 basis),
UNVERIFIED. (b) $45 per part: stock under 200 cm³ (`carvera_rev1.py` JLC_SMALL, CTS-J01 basis), UNVERIFIED. (c) +$15
for hard anodizing ARM-INT-P05: ASSUMPTION, no JLC finish price read. Expect
FST-BAS-M and WEE-M01 to quote highest (inclined faces, 3+2 / 5-axis) and MFR-108 to be driven by its 2.1 kg of
material; the four RCK-M05 should quote below 4 × $45 (one setup program, second-piece price). Shipping UNVERIFIED.
**Cost effect** (`../cost-allocations.md`): +$278 per cell for the M1 parts and +$407 per cell for the M3 parts
(WEE-M01 +$120 less the $13 neck bar, RCK-M05 +$180, WET-R03 +$120); ARM-INT-P05 is program equipment ($5 → $60.40,
incl. the $0.40 Ø3 × 16 dowel pin). This follows from the owner decision of 2026-12-15 (yes to the 4 parts); lever for
later cells = mill them in house again. The bearing retention for the open seats (sleeves CTS-C21 / WET-C25) adds
$10 per cell outside this order.
**CTS-M03 (optional):** stays on the Carvera (PM 2026-12-15: M2 is on time without it, 10.6 h of 105.8 h); add it to
line 6 as quantity 2 only if the owner wants both housings from one process.
**Quantity:** 1 per cell, RCK-M05 4 (one per docking tool); **no spares agreed** (a 5th collar or a second
WEE-M01 only if the quote shows a small second-piece price; the owner's call).

Renders, drawings and the check on receipt: each unit's `04-build/jlcpcb/README.md`.

| | | |
|---|---|---|
| ![FST-BAS-M](../../../stations/precision-station/units/fine-stage/04-build/jlcpcb/FST-BAS-M_renders.png) | ![DCK-BAR](../../../stations/precision-station/units/tool-dock/04-build/jlcpcb/DCK-BAR_renders.png) | ![MFR-108](../../../stations/precision-station/units/metrology-frame/04-build/jlcpcb/MFR-108_renders.png) |
| ![WEE-M01](../../../stations/arm-station/units/wafer-end-effector/04-build/jlcpcb/WEE-M01_renders.png) | ![RCK-M05](../../../stations/arm-station/units/tool-rack/04-build/jlcpcb/RCK-M05_renders.png) | ![WET-R03](../../../stations/wet-station/units/wet-bench/04-build/jlcpcb/WET-R03_renders.png) |
| ![ARM-INT-P05](../../../stations/arm-station/units/arm-integration/04-build/jlcpcb/ARM-INT-P05_renders.png) | ![WEE-M01 with the paddle](../../../stations/arm-station/units/wafer-end-effector/04-build/jlcpcb/WEE-M01_context.png) | |

## Lead time and dates

| | Date | Basis |
|---|---|---|
| Place by | **2026-12-18** | `carvera-rev1.md` 6a (JLC_ORDER in `carvera_rev1.py`) |
| Production | from 3 business days, after manual review | [jlccnc.com capabilities](https://jlccnc.com/capabilities/cnc-machining-service) |
| Arrives | ≈ 2027-01-02 (15 days door to door) | repo JLCPCB basis (MFR-101 15 d, CTS-J01 12 d), UNVERIFIED |
| Need by | 2027-01-05 (M1 lines); M3 lines by 2027-03-07 | MFR-108 and DCK-BAR go on the PRS bench rig (P1); M1 is 2027-01-24. The M3 lines (arm hand-offs P5, wet processor P8) are needed for M3 2027-03-21 |
| CNY rule | met (China orders by 2027-01-15, plan.md 10.2 / R11) | one cart for all seven: the M3 lines arrive 11 weeks early, which is the point (they leave the Carvera queue) |

## Order settings and checks in JLC's quote (do these before paying)

1. **Upload both files per part**, STEP and PDF with the same base name. If the upload refuses PDF drawings
   (one JLC page lists DWG/DXF only), say so on the Plane item and an agent exports DXF.
2. **Material:** Aluminum **6061-T6** for all seven (6061-T651 plate is fine, better for MFR-108; ask before any
   other substitute).
3. **Finish:** **As machined** (standard deburr) for lines 1 to 6. **No anodizing, no bead blasting, no conversion coat.**
   **Line 7 ARM-INT-P05: hard anodize (Type III) all over**, as the ARM-ATC tool plates (owner decision 2026-12-15); its
   slots, pads and pin bore are finished in house after anodizing. If JLC offers no hard anodize, pick their anodize
   option and say so on MCORE-189 (ARM-ATC decides). Lines 1 to 6: H7 bores, grooves, seal glands and datum faces stay as cut; **WEE-M01 must stay bare** (ESD ground path of the fork,
   ARM-WEE R12, and no anodise to craze at 115 °C).
4. **Tolerance:** choose the option that **annotates tolerances from the 2D drawing** (not "ISO 2768-m only"). The
   drawing flags (pink rows on sheet 2) are:
   * FST-BAS-M: underside flatness 0.02; 2 × Ø4 H7 dowel holes 103.92 ± 0.02 apart;
   * DCK-BAR (rev B): groove width **4.00 +0/−0.01** (six grooves), pad flatness 0.02, groove edges sharp; 3 lead-in
     posts, top z 41.5 ±0.05, pad back edge y −41.5 ±0.1 (drawing rows 8 and 9);
   * MFR-108: 2 × Ø4 H7 dowel holes 97.00 ± 0.02 apart;
   * WEE-M01: face A and base face B flatness 0.02; 2 × Ø3 H7 dowel holes; vees 2.00 ±0.05 on r 40 ±0.05; face A to
     B angle ±0.1° (±0.5° acceptable, the pose is taught); seal glands 0.80 ±0.03 deep;
   * RCK-M05: vees 2.00 ±0.05 on r 40 ±0.05; thickness 6.50 ±0.05 (no pink row: all inside JLC's annotated ±0.02);
   * WET-R03: 2 × Ø19 **H7** bearing seats **coaxial Ø0.01**, flange flat and square 0.02 (a turned part: ask for both
     seats in one chucking if they can);
   * ARM-INT-P05: 3 slots **4 H7** (ask 3.95 +0.02/0, finished in house to the ARM-ATC gauge pins), pads +0.02/0
     high (lapped in house), Ø3 H7 pin bore 6.00 ±0.02 deep, pin body coaxial Ø0.04.
   If the review says a tolerance cannot be held, accept JLC's best (±0.02 / reamed H7) and keep the in-house
   fallback written in each drawing (hand reamer, pin press check, face or lap; WET-R03: Ø18.90 and a Ø19 H7 hand
   reamer from each end). Do not drop the H7 call-outs.
5. **Threads: select "Threads: YES"** and check the thread list matches the drawings: FST-BAS-M none; DCK-BAR
   6 × M2.5 (thread 5), 2 × M2 (thread 3), 2 × M5 (thread 5); MFR-108 4 × M6 (thread 12); **WEE-M01 3 × M3 (thread 4)
   and 2 × M5 (thread 3.5)**; RCK-M05 none; WET-R03 none; ARM-INT-P05 none (its 4 × Ø2.5 holes stay untapped). If JLC
   refuses M2 or M2.5, accept tap-drill holes only (Ø1.6 / Ø2.05, already in the STEP) and tap by hand.
6. **Quantity:** 1 each, **RCK-M05: 4**. CTS-M03 only if the owner chooses it: then WET-R03 quantity 2.
7. **Review the manual-review notes** before paying: any change JLC proposes to internal radii, the 0.236 mm groove
   walls of DCK-BAR, the inclined pads of FST-BAS-M, the inclined base pad or the Ø1.6 vacuum passages of WEE-M01, or
   the bearing seats of WET-R03 is a design question: reply on the Plane item before accepting.
8. Record the order number, price per part and promised ship date here (`placed_by`, `placed_date`, `po_or_order_no`,
   unit prices) and in each unit's `04-build/build-log.md`.

## Check list for the owner (M3 additions, 2026-12-15)

- [ ] WEE-M01: STEP + PDF uploaded, finish **bare / as machined**, threads YES (3 × M3, 2 × M5), 3+2 accepted.
- [ ] RCK-M05: STEP + PDF uploaded, **quantity 4**.
- [ ] WET-R03: STEP + PDF uploaded, H7 seats and coaxiality annotated; CTS-M03 (+1, same files): yes / no.
- [ ] ARM-INT-P05: STEP + PDF uploaded, **hard anodize**, slots at 3.95 for in-house finishing (the 47 k ID PCB is the 6th ATC-J02, fitted in house).
- [ ] Quote total, ship date and order number recorded here and on [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/).

## Not in this order
* MFR-101 bridge columns (JLCPCB or SendCutSend, quotes in [MCORE-119](https://plane.raybello.com/voltpak/browse/MCORE-119/)): could
  share the JLC cart and shipping if that quote is ready by 2026-12-18 and [MCORE-121](https://plane.raybello.com/voltpak/browse/MCORE-121/) is closed; not required.
* OPT-BODY and the UP-*-M set stay on the Carvera unless the measured cutting rate is more than about 15 % slower than
  assumed (`carvera-rev1.md` 6a, decide by 2027-01-05).
* WEE-M02 fork paddle (round R5 tine tips, pad seats, underside vacuum groove): stays on the Carvera (4.1 h; the owner
  may iterate the pad seats there, coordinator decision 2026-12-15). It is shown with the neck in
  `WEE-M01_context.png` only to show the fit.
* CTS-M03: optional line above (owner choice); by default it is milled on the Carvera from the same STEP
  (`stations/coat-station/units/spin-coater/02-design/cad/CTS-SPN-M03.step`). The drive plates CTS-M02 / WET-W02 carry
  the matching 4 × M3 tapped holes (Carvera).
