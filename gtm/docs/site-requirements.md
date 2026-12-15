# MCore site requirements (for buyers and installers)

What the buyer's room must provide before an MCore cell is installed and before the first chemical is loaded.
The cell's own design does the rest. This page is the source for the install guide (GTM-DOC,
[MCORE-64](https://plane.raybello.com/voltpak/browse/MCORE-64/)) and the sales spec sheet. Every value cites the
requirement, ICD or decision it comes from; when one of those changes, this page changes in the same PR.

Status: **draft** from the M2/early-M3 designs, PGM-REQ catch-up #2 (2026-12-14,
[MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), plan.md v1.2 rows 33 and 45). Values marked
UNVERIFIED are confirmed at M3 commissioning of the first cell.

## 1. Space and bench

| Item | Requirement | Source |
|---|---|---|
| Footprint | 1000 × 850 mm, height ≤ 1100 mm above the bench top (enclosure and FFU included; 1092 mm with the feet fully up) | SYS-001; FRM-ENC-R07, ICD-10 §10.1 |
| Clear space around it | front: door swing of the two front doors (hinged at the outer corners, door leaves about 460 mm wide); left: wet-side door swing (about 280 mm) plus room for the bench-side aqueous tray and the exhaust duct; right: mains, air and data entries | FRM-ENC design §2, R07 (door swing declared for this guide) |
| Bench | level, rigid, rated for the full cell mass (≤ 170 kg on four feet; the most loaded foot carries about 31 % of it) with margin | SYS-024; FRM-BAS-R04, C9 |
| Mass | ≤ 170 kg complete with empty bottles (2026-12-14 roll-up: 154–162 kg) | SYS-024; `00-program/requirements/calcs/mass_rollup.md` |
| Noise | the cell makes ≤ 60 dBA at 1 m during processing; the site extraction fan is allocated ≤ 45 dBA at 1 m | SYS-023; FRM-ENC-R09 |

## 2. Room climate (precision work)

| Item | Requirement | Source |
|---|---|---|
| Temperature stability | room temperature change **≤ ±0.5 °C per hour** during fine operations (scribe, placement, metrology) | SYS-013 site condition; FRM-ENC design review Q6 ([MCORE-172](https://plane.raybello.com/voltpak/browse/MCORE-172/)) |
| Air jets | **no direct HVAC supply jet or fan blowing on the cell** | as above |
| Why | the HEPA fan filter unit feeds room air straight to the precision station; only the granite's thermal mass filters room-temperature swings | FRM-ENC design §6 |
| Light | the cell uses amber light; avoid strong daylight on the panels (they carry amber film) | DR-11; FRM-ENC-R01 |

## 3. Electrical

| Item | Requirement | Source |
|---|---|---|
| Cell supply | one 100–240 V AC, 50/60 Hz outlet for the cell's IEC C20 inlet; peak ≤ 1.5 kW, mean ≤ 1.44 kW, so a dedicated **15 A / 120 V** branch (or a 10 A / 230 V branch) | SYS-018; ELC-PWR-R01, R06 |
| Earth | a protective-earth outlet. Expected protective-conductor current about 2.6 mA at 120 V (US kit); at 230–240 V it is to be measured before CE sale (SAF-HAZ, [MCORE-169](https://plane.raybello.com/voltpak/browse/MCORE-169/)) | ELC-PWR design calc H |
| Extraction fan | a **second** outlet for the site extraction fan, near the duct, switched by the cell's 24 V fan relay or left always on; no fan mains passes through the cell | ICD-07 §7.1; WET-EXH design §15 |
| Network | Ethernet for SW-UI access (optional) | SW-UI-R03 |

## 4. Compressed air (ADR-0017)

| Item | Requirement | Source |
|---|---|---|
| Supply | **5.0 bar(g) ± 0.2 bar**, clean, **dry and oil-free**, filtered to 5 µm, at the cell inlet push-in fitting (right side) | ICD-07 §7.1; ADR-0017 |
| Equipment | the site supplies the compressor (or shop air), main regulator and dryer **outside the cell**; the cell has no compressor | ADR-0017 |
| Isolation | the cell inlet has a lockable shut-off that vents the cell side (lockout/tagout point); the site keeps a valve on its own line | ICD-07 §7.5; SAF-HAZ SOP S6 |
| N₂ (optional) | ≤ 1.0 bar(g) for the hotplate purge if wanted; air is used otherwise | ICD-07 §7.1 |

## 5. Wet extraction (ADR-0022): supplied by the site to this specification

The cell contains the wet sub-enclosure, plenum, the Ø110 spigot, the cabinet branch, the flow orifice and the
**airflow switch** that gates all wet chemistry in hardware (WET PERMIT). Everything **downstream of the cell outlet
flange** (the Ø110 PP-HT socket on the outside of the wet-side panel) is the site's: duct, fan or house exhaust, and
outlet.

| Item | Requirement | Source |
|---|---|---|
| Flow and suction | **≥ 148 m³/h with ≥ 95 Pa suction at the cell outlet flange**, plus the site duct's own losses. Reference install: 4 m of DN100 duct, 3 elbows and a terminal with a backdraft damper need about 147 Pa in total at 148 m³/h | WET-EXH-R02; ADR-0022; WET-EXH calc N |
| Adjustment | a speed control or blast gate so commissioning can set **145–151 m³/h**. Below 100 m³/h the airflow switch drops the WET PERMIT and no wet step can run | WET-EXH design §4, §15 |
| Motor | **brushless (EC) or induction, no brushes or commutator**; sealed to at least **IP54** | ADR-0022 |
| Location | fan at the **discharge end** (at least about 3 m of duct from the cell), so the duct inside the building is under suction; any duct after the fan is sealed and runs outdoors; outlet away from air intakes, windows and doors | ADR-0022; WET-EXH design §13 |
| Materials | wetted parts resistant to acetone, IPA, PGMEA and iodine/NOx traces: PP, PE, PVDF, PTFE, stainless or epoxy-coated steel. **Not** ABS, polycarbonate or PVC fan housings | ADR-0022; WET-EXH design §15 |
| Static | metal duct parts and any metal fan housing bonded to protective earth; no ungrounded conductive parts in the air stream | ADR-0022 |
| Duct | Ø100 mm, ≤ 4 m and ≤ 3 elbows to the outlet for the reference loss; longer runs need a stronger fan | WET-EXH design §13 |
| Vapour | by design the fan never sees more than 22.4 % of the lower explosive limit (worst modelled spill at the trip flow); normal process about 2.7 % | WET-EXH calc E, N |
| Checks | the cell runs a daily fan-off proof test of the airflow switch at start-up; the buyer keeps the fan running whenever the cell holds solvent | SW-ORC-R11 |

## 6. Chemicals, waste and the aqueous stream

| Item | Requirement | Source |
|---|---|---|
| Chemicals | **MCore ships no chemicals.** The buyer buys the gold etch, chromium etch, acetone, IPA, resist and epoxy locally, with SDS, per the chemical list in the safety manual | ADR-0020; SAF-HAZ `sds-library.md` |
| Storage | a flammable-liquids cabinet for stock bottles; the cell holds only the working bottles (≤ 1 L solvent) | SAF-HAZ-R05; SAF-HAZ SOPs |
| Waste | a hazardous-waste pick-up arrangement for the segregated streams (iodide etch, Cr etch, solvent) | WET-EXH-R04; SAF-HAZ SOPs |
| Aqueous stream | DI water supply (1 L) and rinse waste (1 L) sit **outside the cell** in a bench-side polypropylene tray (≥ 110 % of their volume) at the wet-side panel, connected through two bulkheads; the bench must have room for it | WET-EXH-R17 |
| DI water | DI water for the rinse; the rinse end-point is ≥ 1 MΩ·cm effluent, so the water **at the cell inlet must be ≥ 5 MΩ·cm** (water left open to air settles at ≈ 1.25 MΩ·cm from dissolved CO₂, too close to the end-point) | WET-BNC-R04, R20; WET-BNC design calcs F |
| DI polishing cartridge | **buyer item:** an inline mixed-bed DI polishing cartridge (PP housing, 1/4 in tube ports) between the DI supply bottle and the cell bulkhead, replaced when the inlet check fails; ≈ 2 L per wafer-day class consumption, cartridge life per its rating | WET-BNC-R20 (PM review round 1, PR #67) |
| DI inlet conductivity check | before every run the cell reads the DI water at its conductivity cell (rinse to the AQ drain, wafer absent): **≥ 5 MΩ·cm at 25 °C** or the wet steps are refused (`E_DI_QUALITY`) and the operator replaces the cartridge; the reading is logged with the run (SYS-019) | WET-BNC design 4.2 |
| Room temperature (wet steps) | **≤ 30 °C** room air while solvent steps run (the solvent-vapour calculation is made at 30 °C) | WET-BNC design calcs H |

## 7. Safety equipment and PPE

Supplied **with each cell** (SAF-HAZ operator safety kit, `platform/safety/units/hazard-analysis/02-design/bom.csv`
SAF-01…SAF-14): indirect-vent splash goggles × 2, face shield, butyl gloves × 2 pairs, nitrile gloves (box), chemical
apron, cut-resistant gloves, heat-resistant gloves, spill kit, squeeze-bottle eyewash (supplementary only), 2 kg CO₂
extinguisher, GHS label set, ISO 7010 sign set, sharps container, secondary carrier tote.

The **site** must provide, before the first chemical is loaded (SAF-HAZ SOPs, site prerequisites):

| Item | Requirement | Source |
|---|---|---|
| Eyewash / drench | a plumbed eyewash and drench facility within quick reach wherever corrosives are used (OSHA 29 CFR 1910.151(c)); ANSI Z358.1 sets about 10 s travel and 15 min flushing (UNVERIFIED against the standard). The kit's squeeze bottle only bridges the walk to it | SAF-HAZ `sops.md` |
| Chemical hygiene plan | if the site is a US workplace laboratory (OSHA 29 CFR 1910.1450); the MCore SOPs feed it | SAF-HAZ `sops.md` |
| Lab coat and shoes | cotton or FR lab coat, closed shoes and long trousers for every chemical task | SAF-HAZ `ppe.md` |
| Emergency contact | site emergency / EHS contact posted at the cell for spills larger than the kit handles | SAF-HAZ `sops.md` S3 |
| Training | operators trained on the SOPs and PPE list before use; commissioning interlock test record kept with the cell | SAF-HAZ-R02; compliance path (ADR-0020) |

## 8. Commissioning checklist (site side)

1. Bench, space and door swing as §1; room meets §2.
2. Mains outlets as §3; earth checked.
3. Air at 5.0 ± 0.2 bar(g), dry, oil-free, at the inlet (§4).
4. Extraction installed per §5 and set to 145–151 m³/h on the cell's orifice; airflow-switch trip checked at
   100 m³/h; the fan's motor type, IP rating and materials recorded.
5. Eyewash, flammables cabinet, waste route and PPE in place (§6, §7).
6. Interlock commissioning test passed (SAF-HAZ) before any chemistry recipe is enabled.

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-15 | DI water ≥ 5 MΩ·cm at the inlet, DI polishing cartridge (buyer item), DI inlet conductivity check, room ≤ 30 °C during solvent steps (WET-BNC PM review round 1, [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/), PR #67) | agent:claude-wet-bnc |
| 2026-12-14 | First draft: room temperature ([MCORE-172](https://plane.raybello.com/voltpak/browse/MCORE-172/)), site extraction (ADR-0022), compressed air (ADR-0017), mains, chemicals and aqueous stream, PPE and safety kit | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
