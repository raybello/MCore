# BOM

`master-bom.csv` rolls up every unit's `02-design/bom.csv` plus long-lead items (prefix LL-). Status: quote → approved (human) → ordered (human) → received. Agents only add and update quotes.

| File | What it is |
|---|---|
| `master-bom.csv` | Master BOM v0: long-lead items LL-01…LL-23 (LL-08 split into LL-08a / LL-08b, the two wafer batches; LL-22 the EA rev A enable adapter; LL-23 the B601-DM discharge module) with supplier, part number, unit cost, lead time, source link, price/lead basis, alternative supplier, need-by date and draft order ID |
| `cost-rollup.md` | Roll-up against SYS-022 and plan.md section 9, levers, schedule check |
| `calcs/allowances.md` | Every allowance, estimate and lead-time assumption, with its basis; price-basis codes |
| `calcs/wafer_batches.py` | Wafer batches (10 bare bought: 9 → batch 2, 1 bare), CAD → USD, batch 2 service allowance, later purchases (coated and bare) with order dates; output in `wafer_batches.out.txt` |
| `cost-allocations.md` | Per-unit cost allocations against SYS-022 ($12,000, owner decision 2026-12-14): status, current cost or allocation, MV recovery share, top 5 cost-down candidates |
| `calcs/allocations.py` | Produces the tables in `cost-allocations.md` from `units.yaml`, the unit `02-design/bom.csv` files and `master-bom.csv`; stops if an unpriced line has no allocation |
| `calcs/rollup.py` | Produces the tables in `cost-rollup.md` from the CSV: `python3 00-program/bom/calcs/rollup.py` |
| `orders/ORD-*.md` | One **draft** order per supplier. Only the owner changes `status` to approved / placed / received |
| `orders/rfq-*.md` | **Draft** request-for-quote emails (wafers). The owner sends them and records the replies |

## Columns added in v0 (2026-12-13)
`source_url`, `price_basis` (PAGE / LISTING / ALLOWANCE / TBD / QUOTE; see `calcs/allowances.md`), `lead_basis`
(PAGE / UNVERIFIED), `alt_supplier`, `alt_part_number`, `alt_unit_cost_usd`, `alt_source_url`, `need_by`, `order_id`.
The columns in front of them are unchanged.

## Owner decisions (2026-12-13, answers to Q1–Q5 on PR #2, and Q6–Q7; Q8 on 2026-12-14)
| # | Decision | Applied in |
|---|---|---|
| Q1 | **Wafers:** send both RFQs (University Wafer for oxide + Cr/Au, and an oxidation service + separate deposition; Q8); choose the route once the quotes are in. Quantity was 40 (earlier owner decision); now 9 for batch 2, see Q6 and Q7. | `orders/rfq-01-university-wafer-full-stack.md`, `orders/rfq-02a-oxidation-service.md`, `orders/rfq-02b-cr-au-deposition.md`, ORD-007 |
| Q2 | **Arm:** order the reBot B601-DM from the **Seeed US warehouse at $1,694.99**, plus the $59 power adapter kit. | LL-01 ($1,753.99), ORD-001 |
| Q3 | **Granite:** keep the custom 12 × 12 × 2 in Grade A plate. | LL-07, ORD-006 |
| Q4 | **Stage micrometer:** accept 50 mm with 0.1 mm divisions, with a calibration certificate of ≤ ±1 µm (PRS-CXY CXY-C04). | LL-13, ORD-012 |
| Q5 | **Stages:** the owner calls PBC to confirm guide/carriage, load rating and ship date before ordering. ORD-002 stays draft and is **blocked on that call**. The stage line now requires a **ballscrew 0601 (1 mm lead), rated ≥ 4.9 kg horizontal**. Per PRS-CXY (PR #8), generic 2.5–3 kg stages fail its 50 % load rule (Y moving load up to about 2.4 kg), and many "square rail" listings are T6×1 lead screws. | LL-02, ORD-002 |
| Q6 | **Wafer count 40 → 20, two batches of 10** (batch 2 then cut to 9, Q7). Batch 1 (LL-08a): 10 bare 4-inch prime N-type <100> SSP low-resistivity wafers, bought by the owner (Amazon.ca, stonylab, $45.99 each), for scribe-tool trials only (no oxide, no metal, no electrical test). Batch 2 (LL-08b): 9 wafers (Q7) with 0.5–1 µm thermal oxide, then Cr 10 nm / Au 200 nm. About 28 more coated wafers are bought around M3–M4 once yield is known (`calcs/wafer_batches.py` W4, risk R20). | LL-08a, LL-08b, ORD-007, RFQ-01, RFQ-02a, RFQ-02b, `cost-rollup.md` |
| Q7 | **Batch 2 is 9 wafers**, one Cr/Au deposition lot, not 10 (allowance $2,780 instead of $3,760). M2 is then one coated wafer short of C13; the CTS spin curve runs on one re-coated wafer. The later purchase becomes about 28. | LL-08b, ORD-007, RFQ-01, RFQ-02a, RFQ-02b, `calcs/wafer_batches.py` |
| Q8 | **Batch 2 from our own wafers (2026-12-14).** The oxide comes from a thermal-oxidation service on bare wafers, not bought oxidised wafers (RFQ-02a rewritten). 9 of the 10 stonylab wafers bought become batch 2; 1 stays bare for scribe trials; more bare wafers are bought later (W5). The $45.99 price is CAD: CAD 459.90 = USD 320.00 at 1.4371 (Bank of Canada, 2026-12-11; W0). | LL-08a, LL-08b, ORD-007, RFQ-01, RFQ-02a, RFQ-02b, `calcs/wafer_batches.py`, `cost-rollup.md` |
| ARM-INT Q7 | **Power discharge module (2026-12-14, ARM-INT design review, [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)):** buy the Seeed circuit protection / e-stop (discharge) module 100050746, $59.90, with the first arm order. | LL-23, ORD-001 |

## Calibration consequence of the 0.1 mm scale (Q4), for PRS-CXY, FW-MOT and SW-VIS
The PRS-CXY linear-encoder LUT was planned against a finer (10 µm-division) reference scale. With 0.1 mm divisions:
* **Fewer lines per frame.** The microscope field is about 0.85 × 0.7 mm (PRS-OPT-R02), so it sees about 8 graduation lines at 0.1 mm pitch instead of about 85 at 10 µm. Each frame gives about 10× fewer line positions to average. To reach the same noise, SW-VIS's sub-pixel line finder needs more frames per calibration point or a longer dwell.
* **Coarser direct sampling of the encoder error.** Lines every 0.1 mm give 60 reference points per 6 mm magnet period (PRS-CXY encoder period). Error components finer than 0.2 mm (the Nyquist limit of a 0.1 mm grid) cannot be measured directly. Between lines, the LUT must rely on interpolation, or on the camera measuring stage displacement relative to the nearest line within the field of view (pixel scale from PRS-OPT-R06).
* **Accuracy rests on the certificate.** The scale's line-position accuracy (≤ ±1 µm certificate) uses one third of PRS-CXY-R05's ±3 µm budget. A scale without a certificate cannot support R05 verification.
* **Action for PRS-CXY** (its calibration-procedure.md is in PR #8): recompute the LUT point spacing, frames per point and calibration time for a 0.1 mm grid, and confirm R05 still closes. This BOM change does not edit PRS-CXY's files; the note is raised here for its owner.

## Questions still open
* Quantity of the later bare-wafer purchase for PRS-T1S scribe trials (W5; need-by 2027-01-25, order by 2027-01-11 on an assumed 14-day lead).
* Thickness and resistivity of the stonylab wafers, to fill in RFQ-01 / RFQ-02a before sending.
* The next decisions come from the quotes: wafer route (RFQ-01 vs RFQ-02a/02b), the PBC call outcome, and whether the Seeed US warehouse can ship the power adapter kit with the arm.
