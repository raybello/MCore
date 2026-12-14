# Cost roll-up · master BOM v0 (long-lead list)

| | |
|---|---|
| Unit | PGM-BOM · [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/) |
| Version | v0.3, 2026-12-14 (v0.3: utilities line re-priced without the compressor, ADR-0017, `calcs/allowances.md` A11, agent:claude-pgm-req in Plane: [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ)); v0.2 prepared by agent:claude-pgm-bom (v0.1: wafers 40 → two batches, owner 2026-12-13; v0.2: batch 2 oxide from an oxidation service on 9 of the 10 bare wafers bought, 1 kept bare, stonylab price in CAD, owner 2026-12-14; `calcs/wafer_batches.py`; LL-11 Gesswein CP2 cancelled, replacement styli by RFQ at the same $412 placeholder, owner 2026-12-14 via the PRS-T1S design review, PR #21) |
| Inputs | `master-bom.csv`; allowances in `calcs/allowances.md`; the tables below are the output of `python3 00-program/bom/calcs/rollup.py` |
| Targets | SYS-022: one cell excl. labour and consumables ≤ $12,000 (stretch ≤ $9,000). plan.md section 9: $8,000–$14,900 incl. program consumables. |

> **Read this first.** Of the $11,103 priced so far, only $3,035 comes from supplier pages read on
> 2026-12-13 (`PAGE`). $3,048 comes from search listings whose pages could not be opened, or an owner-reported
> purchase price (`LISTING`), and $5,020 comes from allowances (`ALLOWANCE`). Five lines have no price yet (`TBD`). Treat every figure
> as UNVERIFIED until the matching `orders/ORD-*.md` has a written quote. Prices exclude tax, shipping,
> duties and hazmat fees.

## 1. Headline

| Measure | Value | Against |
|---|---|---|
| Priced long-lead total (quantities as ordered, incl. 2 spare stages, 10 bare wafers and the batch 2 oxide + Cr/Au services on 9 of them) | **$11,103** + 6 unpriced lines (LL-21 PRS-MFR columns added 2026-12-14, quotes pending) | — |
| Projected one-cell BOM, SYS-022 basis | **$9,850 – $13,078** (v0.2: $9,787 – $12,787) | target $12,000: **at risk** (the upper bound exceeds it by $1,078); stretch $9,000: **not reachable** with current choices |
| Utilities line (compressor off the cell, ADR-0017) | **$363 – $891** (was $300 – $600 with the compressor) | itemised in section 3a; +$63 low, +$291 high |
| Projected program consumables | **≈ $4,274** | section 9 $1,200–$2,500: **over by $1,800–$3,100**, mostly the batch 2 services; excludes the later wafer purchases (about 28 coated wafers, and more bare wafers for scribe trials, below) |
| Projected total incl. consumables | **$14,124 – $17,352** | section 9 $8,000–$14,900: low end inside, high end **over** by $2,452 |

Section 9 assumed that 25 coated wafers, chemicals, epoxy and styli would cost $1,200–$2,500 together. The owner
first raised the wafer order to 40 (PGM-RSK found about 37 needed), then on 2026-12-13 cut it to two batches, and
on 2026-12-14 decided that batch 2 is made from the bare wafers already bought (`calcs/wafer_batches.py` W0–W5):

* **Bare wafers (LL-08a), bought by the owner 2026-12-13:** 10 × 4-inch prime N-type <100> SSP low-resistivity
  wafers (Amazon.ca, stonylab) at **CAD 45.99** each, CAD 459.90 = **USD 320.00** (USD 32.00 each at the Bank of
  Canada rate of 1.4371 CAD per USD, daily average of 2026-12-11; excl. tax and shipping; W0). **9 become batch 2;
  1 stays bare** for scribe-tool trials only (PRS-T1S force, tip wear, line width), no electrical test.
* **Batch 2 (LL-08b), ORD-007:** the 9 wafers go to a **thermal-oxidation service** (0.5–1 µm SiO₂), then
  Cr 10 nm / Au 200 nm. LL-08b is now services only. Allowance **$2,780** ($308.89 per wafer: one oxidation run
  priced at the A5 oxidised-lot price of $1,800, which includes 25 substrates and so is a ceiling, plus one
  9-wafer deposition lot at $980; the CSV line shows $2,780.01 from rounding). No oxidation-service price was found
  published; RFQ-02a asks for one.
* **Later purchases, not in this roll-up:** (a) C13 needs 37 coated wafers, 10 of them up to M2. Batch 2's 9 leave
  M2 one short, closed by running the CTS spin curve on one re-coated wafer instead of two. About **28** more
  (24 if beta sites supply their own) are bought around M3–M4 once TV-0 yield is known; at the old 40-quantity
  rate that is about $5,950 (reference only; risk R20). (b) More bare wafers for PRS-T1S scribe trials, quantity
  set by the PRS-T1S test plan (reference: one more pack of 10, CAD 459.90 ≈ USD 320), need-by **2027-01-25**
  (S04 start), order by 2027-01-11 on an assumed 14-day lead (W5).

The wafer spend in this roll-up is $3,100 (was $3,240 with the CAD price taken at face value, and $8,500 for 40
coated wafers); much of the difference from $8,500 is deferred, not saved.

## 2. Long-lead purchase list (ordered quantities)

| Part | Name | Qty | Unit $ | Ext $ | Basis | Order |
|---|---|---|---|---|---|---|
| LL-01 | reBot Arm B601-DM assembled kit with gripper (Seeed US warehouse) + power adapter kit | 1 | 1,753.99 | 1,753.99 | PAGE | ORD-001 |
| LL-02 | 50 mm stage, ballscrew 0601 1 mm lead + NEMA 11, rated ≥ 4.9 kg | 4 | 350.41 | 1,401.64 | LISTING | ORD-002 |
| LL-03 | Mitutoyo M Plan Apo 10x NA 0.28 WD 34 mm M26 | 1 | 1,177.00 | 1,177.00 | PAGE | ORD-003 |
| LL-04 | 200 mm infinity tube lens | 1 | 450.00 | 450.00 | ALLOWANCE | ORD-004 |
| LL-05 | USB3 global-shutter mono camera IMX250 5 MP 3.45 µm (Basler a2A2448-75umBAS, owner 2026-12-13) | 1 | 669.00 | 669.00 | LISTING | ORD-005 |
| LL-06 | Coaxial in-line illuminator + 590 nm LED + CC driver | 1 | 700.00 | 700.00 | ALLOWANCE | ORD-004 |
| LL-07 | Granite surface plate 12x12x2 in grade A black | 1 | 400.00 | 400.00 | ALLOWANCE | ORD-006 |
| LL-21 | Bridge column 6061 44.45 × 101.6 × 440 machined (PRS-MFR MFR-101; JLCPCB CNC or SendCutSend, decision 22) | 2 | TBD | TBD | TBD | quotes on the owner action track |
| LL-08a | 4-inch Si bare (stonylab, N-type <100> SSP), 10 bought: 9 → batch 2 substrates, 1 kept bare for scribe trials; CAD 45.99 each | 10 | 32.00 | 320.00 | LISTING | owner purchase 2026-12-13 |
| LL-08b | Batch 2 services on 9 LL-08a wafers: 0.5–1 µm thermal SiO₂ (oxidation service) + 10 nm Cr + 200 nm Au | 9 | 308.89 | 2,780.01 | ALLOWANCE | ORD-007 |
| LL-09 | MT6835 encoder module with magnet | 8 | 21.00 | 168.00 | ALLOWANCE | ORD-008 |
| LL-10 | MicroManipulatorStepper v4 PCB set | 2 | TBD | TBD | TBD | ORD-009 |
| LL-11 | Diamond stylus 90° cone, R 2 µm ×2 + R 5 µm ×2 (RFQ; replaces the cancelled Gesswein CP2, owner 2026-12-14) | 4 | 103.04 | 412.16 | ALLOWANCE | RFQ (PRS-T1S stylus-spec.md); ORD-010 cancelled |
| LL-12 | EPO-TEK H20E 1 oz kit | 1 | 104.28 | 104.28 | PAGE | ORD-011 |
| LL-13 | Glass stage micrometer 50 mm | 1 | 110.00 | 110.00 | ALLOWANCE | ORD-012 |
| LL-14 | Extrusion 4040 + 2020 + brackets | 1 | TBD | TBD | TBD | ORD-013 |
| LL-15 | Deck plate 6061 6.35 mm 500 × 850 (new) | 2 | TBD | TBD | TBD | after FRM-BAS DXF |
| LL-16 | S1813 photoresist 1 qt (new) | 1 | TBD | TBD | TBD | ORD-014 |
| LL-17 | Transene gold etchant TFA 1 qt (new) | 1 | 265.06 | 265.06 | LISTING | ORD-015 |
| LL-18 | Chromium etchant 500 ml, Sigma 651826 (new) | 1 | 140.00 | 140.00 | LISTING | ORD-016 |
| LL-19 | IPA 99.9 % 4 L (new) | 1 | 252.30 | 252.30 | LISTING | ORD-014 |
| LL-20 | Acetone ACS 4 L (new) | 1 | TBD | TBD | TBD | ORD-014 |

By basis: PAGE $3,035.27 · LISTING $3,048.00 · ALLOWANCE $5,020.17.

**Added rows LL-15 … LL-20.** plan.md section 9 lists "extrusion + deck plates" and "chemicals (with SDS)"
as M0 long-lead orders, but the v0 CSV had no rows for the deck plates or for any chemical. The resist,
Au etch, Cr etch and strip solvents come from WET-BNC-R01 and plan.md 14 #3.

## 3. Comparison with plan.md section 9 categories

The per-cell quantities are: 2 of the 4 stages (2 are program spares) and 6 of the 8 MT6835 modules
(assumption: 3 fine stage + 2 coarse XY + 1 nozzle θ; 2 spares). Consumables are counted in full and kept
out of SYS-022. Only one cell is budgeted: the M6 beta is kit-level (beta sites buy or build their own parts; owner, 2026-12-13), so no beta cells are in this roll-up. "Projected" is the section 9 range, raised to the priced long-lead sum wherever that sum
already exceeds it. The arm line is a single priced item, so it uses its own price.

| Category | Sec. 9 low | Sec. 9 high | Priced LL in category | Projected low | Projected high |
|---|---|---|---|---|---|
| Arm | 1,500 | 2,500 | 1,753.99 | 1,753.99 | 1,753.99 |
| Precision station | 1,600 | 3,200 | 4,332.82 | 4,332.82 | 4,332.82 |
| Fine stage | 250 | 400 | 0.00 (PCBs TBD) | 250.00 | 400.00 |
| Coat + wet + cure | 900 | 1,600 | 0.00 | 900.00 | 1,600.00 |
| Feeders + up-camera | 350 | 700 | 0.00 | 350.00 | 700.00 |
| Frame + enclosure | 900 | 1,600 | 0.00 (LL-14/15 TBD) | 900.00 | 1,600.00 |
| Electronics | 1,000 | 1,800 | 0.00 | 1,000.00 | 1,800.00 |
| Utilities | 363 | 891 | 0.00 (allowance A11) | 363.00 | 891.00 |
| Consumables (MVP program) | 1,200 | 2,500 | 4,273.81 | 4,273.81 | 4,273.81 |

**The precision station is the overrun.** Its long-lead items alone ($4,509) exceed the section 9
high estimate ($3,200) by $1,309, and the station's other parts (N52 magnets, 6061 stock, balls/pins, sorbothane
feet) are not in that figure yet. Its projected cost is therefore a floor.

## 3a. Utilities without the compressor (ADR-0017, allowance A11)

Owner decision 34 moved the compressor off the cell: the site supplies 5.0 bar(g) clean, dry, oil-free air at the
cell inlet (ICD-07 §7.1). On board stay the inlet lockout shut-off, the 5 µm filter, the supply sensor S2, the
headers and the PRS dispense precision regulator (ICD-07 §7.5), plus the vacuum pump. Output of `calcs/rollup.py`:

| Item | Low $ | High $ | Basis |
|---|---|---|---|
| Vacuum pump, oil-free diaphragm, ≥ −70 kPa | 89.00 | 347.94 | eBay listings $89–94 (vacuum not stated); Thomas 007BDC19/24 $347.94 |
| Inlet lockout shut-off valve, SMC VHS20 G 1/4 | 30.67 | 45.76 | RS Ireland €29.21; RS Australia AUD 70.40 |
| 5 µm point-of-use filter, SMC AF20 | 28.19 | 53.20 | Zoro $28.19; Motion $53.20 |
| Air supply sensor S2, 0–10 bar | 20.00 | 136.72 | assumption; Omega PX119-150GI $136.72 |
| PRS dispense precision regulator, SMC IR1000 | 90.25 | 164.88 | RS UK £71.06; Motion $164.88 |
| PU tube 6 mm × 20 m, 2 spools | 47.70 | 47.70 | RS UK SMC TU0604 £18.78 each |
| Push-in fittings, 30–50 | 56.94 | 94.90 | $9.49 per 5-pack |
| **Total** | **362.75** | **891.10** | was $300–600 including the compressor |

The compressor leaves the BOM, but the line goes **up**, not down. The section 9 figure had no item list; the
mass study (C-6) assumed the compressor was half of it, which left $150–300 for everything else. The parts the ADR
keeps on board (lockout valve, filter, S2, precision regulator) alone are $169–401, and the pump spread
($89–348) is the largest uncertainty. The planning saving in ADR-0017 (−$150 to −$300 for the compressor) is
therefore not realised against the old line. Every price is a listing or an assumption (UNVERIFIED); exchange rates
are assumptions (A11). The kit's customers without house air buy their own compressor; it is not in SYS-022.

## 4. Levers to stay under SYS-022 ($12,000) and toward the $9,000 stretch

| Lever | Saving vs current pick | Cost / risk | Owner of the decision |
|---|---|---|---|
| Camera: Vision Datum Mars5000S-68UM-Lite ($470 listing) instead of the Basler a2A2448-75umBAS ($669) | −$199 | listing page now returns HTTP 410; Linux SDK support unknown | PRS-OPT |
| Illuminator: DIY Thorlabs path held to the $700 cap instead of InfiniTube (~$1,284) | already assumed | design effort in PRS-OPT | PRS-OPT |
| Stages: VXB T0601-50 ($129.99) instead of PBC BE111S ($350.41) | −$441 per cell | **rejected**: 3 kg rating and a T6×1 lead screw. PRS-CXY (PR #8) finds a Y moving load of up to about 2.4 kg, so the 50 % rule needs a ballscrew stage rated ≥ 4.9 kg | PRS-CXY |
| Granite: HHIP 12 × 18 × 3 Grade A ($137.99 listing) | −$262 | **fails PRS-MFR-R01 size and R07 mass** (28.7 kg, calcs A4) | PRS-MFR (ADR) |
| Objective: second-hand Mitutoyo 10x | about −$300 to −$500 (UNVERIFIED, no listing checked) | condition and coating risk | owner |
| Arm from the Seeed US warehouse ($1,694.99 + adapter) | +$96, **decided** (owner, 2026-12-13) | avoids import handling | owner (Q2) |

Even with every lever that keeps all requirements met, the floor stays near $9,600. **The $9,000 stretch
is not credible for v1.0.** The PR proposes a plan.md note (see the PR description).

## 5. Schedule check (need-by dates in `master-bom.csv`)

| Need | Date | Driver | Long-lead items | Risk |
|---|---|---|---|---|
| S02 build start | 2027-01-04 | M1 precision alpha (2027-01-24) | LL-02, 03, 04, 05, 07, 09, 10 | **LL-02 PBC "lead time currently extended"** (listing); with a 42-day estimate, ordering on 2026-12-16 lands about 2027-01-27, after M1. Blocked on the owner's call to PBC (Q5); no compliant fallback has been found yet |
| S02 optics | 2027-01-11 | PRS-OPT | LL-06, LL-13 | low; domestic stock |
| Scribe trials | 2027-01-25 | S04 PRS-T1S | LL-08a (1 bare wafer kept); later bare purchase (W5) | 10 bought by the owner 2026-12-13, only 1 kept bare; the later bare wafers must be ordered by **2027-01-11** (assumed 14-day lead, UNVERIFIED) |
| TV-0 coupon | 2027-02-01 | M2 (2027-02-21) | LL-08b, 11, 16–20 | **LL-08b oxidation + Cr/Au about 35 days** from the wafers reaching the vendor (route B adds a second vendor hop: oxidation, then deposition); the 9 bare wafers must first arrive from Amazon.ca and be shipped on; the RFQs must go out in S01 |
| TV-1 bring-up | 2027-03-22 | S08 (M4) | later wafer purchase (about 28) | order by **2027-02-15** for a 35-day lead; ordering right after M2 (02-22) lands about 03-29 (W4) |
| Arm bring-up | 2027-02-08 | S06 | LL-01 | Seeed ship date not stated |
| Frame build | 2027-02-15 | S06 | LL-14, LL-15 | needs the FRM-BAS cut list and DXF first |
| Dispense | 2027-03-08 | S08 | LL-12 | Silmid states 40 business days: order by **2027-01-08** at the latest |

## 6. What changes these numbers next
1. Written quotes for every `ALLOWANCE` and `LISTING` line, recorded in the order files, then re-run `calcs/rollup.py`.
2. Unit `02-design/bom.csv` files as units reach design. They roll into `master-bom.csv` and replace the section 9 ranges category by category.
3. Weekly re-run of this roll-up (plan.md section 9: "PGM-BOM tracks this weekly").
