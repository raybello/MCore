# SDS library and chemical register (SAF-HAZ-R02, R08, R11)

Scope: every chemical named in plan.md (WET-BNC-R01, CTS-SPN-R05, ADR-0006 / PRC-RCP-R05). The links
below are the SDSs found on 2026-12-13; the USC, UCSB, UNM and Münster links returned HTTP 200 on that date, the Sigma, Conro and EMS links refused automated requests. Most are university-hosted copies of the manufacturer's SDS;
**before the first chemical is bought (M0 long-lead order), the owner saves the current supplier SDS
for the exact part number into `04-build/sds/` and updates this table.** Rows marked UNVERIFIED have a
classification taken from an older or third-party SDS.

| # | Chemical (plan.md ref) | Example product | Main components | Key hazards | Flash point / AIT | Stream (R08) | SDS (link) |
|---|---|---|---|---|---|---|---|
| C1 | Au etch, KI/I₂ (WET-BNC-R01) | Transene Gold Etchant TFA | KI ~21 %, I₂ ~8 %, water ([UCSB copy, rev. 2006](https://wiki.nanofab.ucsb.edu/w/images/8/83/GoldEtchantTypeTFAMSDS.pdf)); 18–42 % / 3–10 % in the [2001 copy](https://wiki.nanofab.usc.edu/images/d/d4/Gold_Etchant_TFA_MSDS-1vossr4.pdf) | eye/skin irritant, stains; iodine vapour; NFPA health 2. Incompatible: reducing agents, ammonia, powdered/alkali metals. GHS H-codes UNVERIFIED (pre-GHS sheet) | non-flammable | iodide | [Transene TFA (UCSB)](https://wiki.nanofab.ucsb.edu/w/images/8/83/GoldEtchantTypeTFAMSDS.pdf) |
| C2 | Cr etch, ceric ammonium nitrate (WET-BNC-R01) | Transene Chromium Etchant 1020 | ceric ammonium nitrate 10–20 %, nitric acid 5–6 %, water | causes severe skin burns and eye damage, H290, H302; **oxidiser**: transport UN3093, Class 8 (5.1), PG II. Nitric acid is incompatible with acetone ([Cornell EHS Appendix K](https://ehs.cornell.edu/node/1487)); ceric ammonium nitrate is incompatible with organics and combustibles ([Spectrum SDS](https://www.spectrumchemical.com/MSDS/C1198_AGHS.pdf)) | non-flammable, but supports combustion | oxidiser | [Transene 1020 (USC)](https://nanofab.usc.edu/files/2018/07/CHROMIUM-ETCH-2mw0yvf.pdf) |
| C3 | Acetone (resist strip, WET-BNC-R01) | Sigma-Aldrich 179124, ACS ≥ 99.5 % | acetone, CAS 67-64-1 | H225 highly flammable, H319, H336; OSHA PEL 1000 ppm, NIOSH REL 250 ppm, LEL 2.5 % ([NIOSH NPG](https://www.cdc.gov/niosh/npg/npgd0004.html)) | FP −18 °C (0 °F, NIOSH); AIT 465 °C ([CAMEO](https://cameochemicals.noaa.gov/chemical/8)) | solvent | [Sigma-Aldrich 179124](https://www.sigmaaldrich.com/US/en/sds/sigald/179124) (link timed out for automated check; confirm in a browser); reachable copy [UNM](https://mfg.unm.edu/become-a-user/files/solvents/acetone_sds.pdf) |
| C4 | IPA (rinse, WET-BNC-R01) | Sigma-Aldrich 190764, ACS ≥ 99.5 % | 2-propanol, CAS 67-63-0 | H225, H319, H336; PEL 400 ppm, REL 400 ppm, LEL 2.0 % ([NIOSH NPG](https://www.cdc.gov/niosh/npg/npgd0359.html)) | FP 12 °C (53 °F, NIOSH); AIT 399 °C ([CAMEO](https://cameochemicals.noaa.gov/chemical/946)) | solvent | [Sigma-Aldrich 190764](https://www.sigmaaldrich.com/US/en/sds/sigald/190764) (link timed out for automated check; confirm in a browser); reachable copy [Münster](https://www.uni-muenster.de/imperia/md/content/mnf/isopropanol.pdf) |
| C5 | S1813-class positive resist (CTS-SPN-R05, owner decision 3) | MICROPOSIT S1813 (DuPont/Kayaku) | novolak resin + diazonaphthoquinone in PGMEA (carrier solvent UNVERIFIED, read SDS section 3) | flammable liquid and vapour; drowsiness/dizziness (H336); butyl-rubber gloves recommended by the SDS | PGMEA FP 43 °C, lowest published ignition temperature 315 °C ([Spectrum PGMEA SDS](https://www.spectrumchemical.com/MSDS/P1439_AGHS.pdf), [CAMEO](https://cameochemicals.noaa.gov/chemical/24058)) | solvent (waste) / resist (supply) | [Dow S1813 SDS 2015 (Münster)](https://www.uni-muenster.de/imperia/md/content/mnf/s1813_photoresist_sds.pdf); G2 variant [RIT copy 2017](https://nano-fab.git-pages.rit.edu/lab-user-information/SDS/sds_S1813_photoresist.pdf) |
| C6 | Silver epoxy, EPO-TEK H20E (ADR-0006) | Epoxy Technology H20E Part A + Part B | A: epoxy resin + silver; B: amine/imidazole hardener 2.5–10 % + silver | skin/eye irritant, skin sensitiser (UNVERIFIED H-codes); reacts violently with strong oxidisers; transport Class 9 (Part A) | Part A FP 93 °C | solid waste (wipes, syringes) | Part A [REACH SDS v2.0, 2023](https://conro.com/downloads/Manuals/Epo-Tek-epoxy-H20E-Silver-Part-A-B-1-oz-KIT-A-SDS.PDF); Part B [OSHA SDS 2017](https://Www.emsdiasum.com/docs/technical/msds/12671-B.pdf); combined A+B [rev. 3, 2017 (Münster)](https://www.uni-muenster.de/imperia/md/content/mnf/epo-tek_h20e.pdf) |
| C7 | DI water (WET-BNC-R01) | — | water | none (no SDS) | — | aqueous | — |
| C8 | N₂ (optional, WET-BNC-R02, CUR-HOT-R03) | compressed or generated N₂ | nitrogen | asphyxiant, gas under pressure | — | — | supplier SDS when chosen (UNVERIFIED) |
| C9 | EBR solvent: PGMEA-based edge-bead remover (CTS-SPN-R04 v1.2, ICD-07 V10; 50 ml, counts toward the 1 L solvent limit, calc 1) | PGMEA-based EBR chosen by CTS-SPN (reference: PGMEA, Spectrum P1439) | propylene glycol monomethyl ether acetate, CAS 108-65-6 | H226 flammable liquid and vapour | AIT 315–354 °C; 315 °C is the R10 basis (calc 4) | solvent | [Spectrum P1439 SDS](https://www.spectrumchemical.com/MSDS/P1439_AGHS.pdf) |

## Waste streams (WET-EXH-R04, SAF-HAZ-R08)
| Stream | Bottle | Contents | Never mix with | Disposal |
|---|---|---|---|---|
| iodide | 500 ml HDPE, label "Iodide etch waste — KI/I₂, Au" | C1 + first rinse | oxidiser stream (iodide + nitric acid releases I₂), ammonia | hazardous waste contractor; ≤ 30 mg Au/wafer (calc 6) may be worth recovering |
| oxidiser | 500 ml HDPE, label "Oxidiser — ceric ammonium nitrate / nitric acid, Cr" | C2 + first rinse | **any solvent, resist, epoxy, paper wipes** | hazardous waste (oxidiser, corrosive, Cr) |
| solvent | 400 ml HDPE or safety can, label "Flammable — acetone/IPA/PGMEA" | C3, C4, C5 residue | oxidiser stream | flammable hazardous waste |
| aqueous rinse | 1000 ml PP | later rinses | — | local rules; test pH / metals before drain disposal (UNVERIFIED per jurisdiction) |
| solid | lidded bin | wipes, gloves, epoxy syringes, wafer shards (sharps box) | oxidiser-wet wipes (rinse them first) | per SDS of C6; shards as sharps |

## Labelling (SAF-HAZ-R11)
* Every bottle (supply and waste) carries a GHS label: product identifier, pictograms, signal word,
  H- and P-statements, supplier; decanted bottles get a secondary GHS label (OSHA HazCom 29 CFR 1910.1200(f)).
* Bottles sit in the compartment matching their stream; compartments are colour-coded and labelled.
