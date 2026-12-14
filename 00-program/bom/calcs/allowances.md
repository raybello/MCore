# PGM-BOM allowances and estimates

Prepared by agent:claude-pgm-bom on 2026-12-13. Every `ALLOWANCE` or estimated lead time in
`../master-bom.csv` is derived here. An allowance is a **planning number, not a price**. It is
UNVERIFIED until a written quote replaces it, and the "To verify" line says what that quote is.

## Price-basis codes used in master-bom.csv

| Code | Meaning |
|---|---|
| `PAGE` | Read from the supplier's own product page on 2026-12-13 (fetched). |
| `LISTING` | Seen in a dated web-search listing on 2026-12-13. The page itself was blocked (HTTP 403/429/404) or not fetched. **UNVERIFIED**: open the link and confirm before ordering. |
| `ALLOWANCE` | A calculation below. **UNVERIFIED.** |
| `TBD` | No price source found. The roll-up treats it as unpriced. |
| `QUOTE` | A written supplier quote, saved or linked in the matching `orders/` file. Replaces any of the codes above. |

Prices exclude sales tax, shipping, duties and hazmat fees unless a row's notes say otherwise.

## A1 · LL-04 tube lens, $450
* Thorlabs pages render client-side and gave the fetcher no price. The search found no USD price for TTL200-A.
* Comparable 200 mm tube lens: OptoSigma TL-VIS-1.0X listed at S$568.18 ([sea.optosigma.com](https://sea.optosigma.com/en_sg/tl-vis-1.0x.html), search listing).
* Conversion: S$568.18 × 0.77 USD/SGD = $437. The exchange rate is an approximate assumption (UNVERIFIED). Rounded up: **$450**.
* To verify: price TTL200-A on thorlabs.com, or ask OptoSigma US for a quote on TL-VIS-1.0X.

## A2 · LL-06 coaxial illuminator, $700 budget cap
* The COTS ceiling is the Edmund InfiniTube in-line attachment for 10X+ objectives (#56-191) at S$1,667.50 (search listing), about $1,284 at 0.77 USD/SGD (UNVERIFIED).
* A DIY Thorlabs path (beamsplitter cube, collimated 590 nm mounted LED, constant-current driver) was not priced: the Thorlabs pages did not render.
* **$700** is a budget cap for PRS-OPT to design against, not a quote. If PRS-OPT cannot meet R04 within $700, it raises this in its design review.

## A3 · LL-07 granite plate, $400
* McMaster-Carr stocks only 12 × 8 × 2 in Grade A plates (2245A83). Other sizes are ordered as 2245A999 with the size specified (fetched page, no prices shown).
* Comparable Grade A listings found by search: Starrett 8 × 12 × 2 in at $393.99 and Starrett 12 × 12 × 4 in (88604) at $846.99 (Zoro).
* A 12 × 12 × 2 in plate has 1.5× the area of the 8 × 12 × 2 in plate, but custom-size pricing is unknown. **$400** is the floor set by the 8 × 12 × 2 Starrett listing.
* To verify: a McMaster 2245A999 quote for 12 × 12 × 2 Grade A, black, no ledges.

## A4 · granite mass check (PRS-MFR-R07: station ≤ 25 kg)
Granite density is taken as 2,700 kg/m³ (typical black granite 2,600–3,000; assumption).

| Plate | Volume (m³) | Mass (kg) |
|---|---|---|
| 300 × 300 × 50 mm (spec) | 0.3 × 0.3 × 0.05 = 0.00450 | **12.2** |
| 12 × 12 × 2 in (305 × 305 × 51 mm) | 0.00474 | **12.8** |
| 12 × 12 × 4 in (Starrett 88604) | 0.00945 | **25.5**, already over 25 kg before the bridge |
| 12 × 18 × 3 in (HHIP, cheapest Grade A found at $137.99) | 0.305 × 0.457 × 0.0762 = 0.01062 | **28.7**, over 25 kg |

The cheap 12 × 18 × 3 in plate breaks PRS-MFR-R01 (size) and R07 (mass). Using it would need an ADR from PRS-MFR. See question Q3.

## A5 · LL-08 wafers: lot prices (the 40-wafer total below is superseded)
**Update 2026-12-14 (owner decisions 2026-12-13 and 2026-12-14):** LL-08a: 10 bare stonylab wafers bought by the
owner at **CAD 45.99** each (CAD 459.90), recorded as **USD 32.00** each (USD 320.00) at the Bank of Canada daily
average of **1.4371 CAD per USD on 2026-12-11** (series FXUSDCAD, Valet API
https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json; last business day before the 2026-12-13 purchase);
excl. tax and shipping (`wafer_batches.py` W0). 9 of them become batch 2, 1 stays bare for scribe trials.
LL-08b, batch 2: **services only** on those 9 wafers, a thermal-oxidation service (0.5–1 µm) then Cr/Au; allowance
**$308.89 per wafer** ($2,780 for 9) = one oxidation run at the oxidised-lot price below ($1,800, which
includes 25 substrates, so it is a ceiling for a service run on our wafers) plus ⌈9/9⌉ = 1 deposition lot ($980).
No oxidation-service price was found published (search 2026-12-14: Pure Wafer, https://purewafer.com/films/thermaloxidation,
and Rogue Valley Microdevices both quote on request), so RFQ-02a asks for one. Calculation: `wafer_batches.py` W2.
The 40-wafer build-up is kept as the record of the earlier plan.

Original quantity: 40, an owner decision on 2026-12-13 (the PGM-RSK analysis found the program needs about 37). No supplier lists 4-inch Si + 1 µm thermal SiO₂ + 10 nm Cr + 200 nm Au as a catalogue part. Built-up estimate:
* **Oxidised substrates:** Rogue Valley Microdevices sells wet-oxide 100 mm wafers in lots of 25 at about $1,400–$1,800 per lot for 1,000–3,000 Å (search listings). A 1 µm (10,000 Å) lot was not seen. The top of the range is used. 40 wafers need ⌈40/25⌉ = 2 lots = $3,600; the 10 extra oxidised wafers are kept as uncoated spares.
* **Cr/Au metallisation:** University Wafer's page quotes a lot charge of 980 (currency symbol not shown; assumed USD) for 9 × 100 mm wafers with 5 nm Cr / 500 nm Au (fetched page, customer example #256983). 40 wafers need ⌈40/9⌉ = 5 lots = $4,900. 200 nm Au uses less gold than 500 nm, so this is conservative.
* Total: 3,600 + 4,900 = $8,500, or $8,500 / 40 = **$212.50 per wafer**.
* For comparison, SPI 4176GSW-AB (100 nm Au on 10 nm Ti, bare Si, no thermal oxide; wrong stack) costs $374.47 per wafer at 30+ pieces (fetched page).
* Volume should cut the per-lot charges (larger deposition batches); only a written quote will show by how much.
* To verify: written quotes for 9 customer-supplied wafers (RFQ-01, RFQ-02a, RFQ-02b): University Wafer (oxidation + Cr/Au), or an oxidation service (Rogue Valley or Pure Wafer) plus a deposition service.

## A6 · LL-09 MT6835 module, $21
Fruugo marketplace listing: $14.95 + $5.99 shipping = **$20.94** (search listing). The AliExpress link in the upstream fine-stage BOM could not be fetched. To verify: the AliExpress cart price shipped to the US.

## A7 · LL-10 PCB sizes (for the JLCPCB quote)
Board extents measured from the Edge.Cuts gerbers in `MicroManipulatorStepper/construction/v4_PCB_zip/`. These are the max−min of the X/Y coordinates, so arc bulges are not included and the figures are approximate:

| Board | Extent (mm) | Per fine stage | Order (2 stages, JLC minimum 5) |
|---|---|---|---|
| PrecisionStepperController3X_v1.3 | 218.8 × 124.1 | 1 | 5 |
| balljoint_plate_pcb | 160.0 × 85.0 | 6 | 15 (12 + 3 spare) |
| EncoderBoard | 170.0 × 110.0 | 1 | 5 |

All three are larger than JLCPCB's 100 × 100 mm promotional size, so the $2 price does not apply. No price is entered: the owner uploads the three zips to jlcpcb.com/quote (2 layers, 1.6 mm, HASL, green) and records the total.

## A8 · LL-13 stage micrometer, $110
Euromex AE.1112 (50 mm, 500 divisions = 0.1 mm) at about $101 (search listing, EU shop), plus about $9 for shipping (assumption). **$110**, UNVERIFIED. No 50 mm × 10 µm-division scale was found in stock (Q4).

## A9 · LL-14 extrusion length estimate (for FRM-BAS; not a cut list)
* 4040 base: perimeter 2 × 1000 + 2 × 850 = 3.70 m. Cross members every ≤ 250 mm across the 850 mm depth: (1000 / 250 − 1) = 3 × 0.85 = 2.55 m. Arm pedestal ties: about 1.0 m (assumption). Total about **7.3 m, rounded to 8 m**.
* 2020 enclosure (height 1100 mm): 6 verticals × 1.1 = 6.6 m, top perimeter 3.7 m, and door frames for 2 front doors + 1 side door, about 3.5 m (assumption). Total about **13.8 m, rounded to 14 m**.
* Not priced. Misumi USA prices cut lengths per metre and needs a login; DigiKey lists Rose+Krieger 40 × 40 × 1000 mm at $84.62, which is not representative of Misumi or 80/20.

## A10 · LL-15 deck plate mass
500 × 850 × 6.35 mm 6061 at 2,700 kg/m³ is 0.5 × 0.85 × 0.00635 × 2700 = **7.3 kg** each. Size check: the 500 × 850 mm plate fits SendCutSend's 30 × 44 in (762 × 1118 mm) instant-quote sheet, and 6.35 mm (0.250 in) is a stocked 6061 thickness ([sendcutsend.com](https://sendcutsend.com/materials/6061-aluminum)).

## Lead-time estimates (`lead_basis = UNVERIFIED`)
The supplier pages fetched on 2026-12-13 did not state lead times, except where `lead_basis = PAGE`. The estimates below are planning assumptions, to be replaced by the order confirmation:
* Domestic US stock items (Microscope World, Thorlabs, McMaster, Genesee, Fisher): 7–21 days.
* Seeed Studio arm: 21 days (no ship date on the page). The reseller alternative states "Ships in 4–6 weeks" (fetched).
* PBC Linear: 42 days, because the series page says the lead time is "currently extended" (search listing).
* AliExpress: 20 days. JLCPCB: 12 days including shipping. Custom wafers: 35 days.
* Silmid H20E: **40 business days**, stated on the page (= 56 calendar days).
