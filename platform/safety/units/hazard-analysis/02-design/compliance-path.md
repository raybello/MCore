# Compliance path for selling MCore (SAF-HAZ-R04, R11)

Status: analysis behind **ADR-0020** (filed at the 03-review, 2026-12-14, status proposed; the owner accepts it via [MCORE-133](https://plane.raybello.com/voltpak/browse/MCORE-133/)). **This is engineering research, not legal advice;**
before the first sale the owner should confirm the chosen path with a test house (NRTL / notified body or
consultant). Statements marked UNVERIFIED were not confirmed from the primary text.

## 1. What MCore is, in regulatory terms
* An enclosed, mains-powered (100–240 VAC, ≤ 1.5 kW, SYS-018 since plan v1.1) cell with a 6-axis arm, spinning chucks,
  heaters and wet chemistry, for laboratory use. It has moving parts driven by motors and performs a
  specific application, so in the EU it is **machinery**, not only electrical equipment.
* Its open-source licence (ADR-0007) does not change product-safety duties: whoever places it on the
  market (sells it) is the manufacturer.

## 2. Rules that apply
### European Union
| Instrument | Applies? | Notes / source |
|---|---|---|
| Machinery Regulation (EU) 2023/1230 | **Yes** | Replaces Directive 2006/42/EC; applies from **20 January 2027** with no transition period: machinery placed on the market from that date must meet the Regulation ([EU-OSHA](https://osha.europa.eu/en/legislation/directive/regulation-20231230eu-machinery), [TÜV NORD](https://www.tuev-nord.de/en/services/audit-and-expertise/product-certification/machinery-regulation/)). MCore launches at M6 (2027-06-13), so the Regulation, not the Directive, applies. Text: [EUR-Lex 2023/1230](https://eur-lex.europa.eu/eli/reg/2023/1230/eng). |
| Research exclusion ("machinery specially designed and constructed for research purposes for temporary use in laboratories") | **No** for a product | Present in 2006/42/EC Art. 1(2) and carried into 2023/1230. Read strictly: only unique prototypes for one research project run by the researchers themselves ([DTI guide to CE marking](https://www.dti.dk/_/media/97346%5FGuide%20to%20CE%20marking.pdf)). A series product sold to many labs does not qualify. |
| Low Voltage Directive 2014/35/EU | electrical objectives apply through the machinery EHSRs | Under the machinery legislation electrical hazards are covered by the machinery essential requirements (UNVERIFIED for 2023/1230 article wording). [EUR-Lex 2014/35](https://eur-lex.europa.eu/eli/dir/2014/35/oj) |
| EMC Directive 2014/30/EU | **Yes** | stepper/BLDC drives, PC, cameras. [EUR-Lex 2014/30](https://eur-lex.europa.eu/eli/dir/2014/30/oj) |
| RoHS 2011/65/EU, WEEE 2012/19/EU | **Yes** | materials declaration for PCBs and bought parts; take-back registration per country. [EUR-Lex 2011/65](https://eur-lex.europa.eu/eli/dir/2011/65/oj) |
| Kit form | no escape | 2006/42/EC defines *partly completed machinery* as something that "cannot in itself perform a specific application" ([EUR-Lex 2006/42](https://eur-lex.europa.eu/eli/dir/2006/42/eng)). A kit containing every part of a working cell can perform its application once assembled, so selling it as a kit does not make it partly completed machinery (UNVERIFIED: confirm against the Commission's guide, ed. 2.3, §§ 36–46). The *precision-station-only* kit (plan.md §11 offer 1) could be partly completed machinery with a Declaration of Incorporation if it is sold for integration into a user's own system. |

### United States
| Rule | Applies? | Notes / source |
|---|---|---|
| Federal pre-market certification of lab equipment | none | No federal law requires listing before sale; the requirement sits with the **employer** that uses it. |
| OSHA 29 CFR 1910.303(a) + 1910.399 | **Yes, at the customer** | Electrical equipment used in a workplace must be "approved", i.e. listed by an NRTL or otherwise acceptable ([OSHA SHIB](https://www.osha.gov/dts/shib/shib021610.pdf), [OSHA NRTL FAQ](https://www.osha.gov/nationally-recognized-testing-laboratory-program/frequently-asked-questions)). Universities and companies usually enforce this through EHS: an unlisted cell needs a field evaluation (one-off NRTL inspection) at each site. |
| Product standard | choose one | IEC/UL 61010-1 + IEC 61010-2-081 (automatic and semi-automatic laboratory equipment, which includes hazardous chemical substances in its scope, [BSI](https://knowledge.bsigroup.com/products/safety-requirements-for-electrical-equipment-for-measurement-control-and-laboratory-use-particular-requirements-for-automatic-and-semi-automatic-laboratory-equipment-for-analysis-and-other-purposes)) + 61010-2-010 for the hotplates. IEC 61010-1 excludes equipment within IEC 60204 (machinery electrical equipment, UNVERIFIED wording). Recommendation: design to 61010-1/-2-081/-2-010 for the US and use ISO 12100 + 60204-1 + ISO 13849-1 for the EU technical file; the hazards overlap (this FMEA serves both). |
| FCC 47 CFR Part 15 Subpart B | **Yes** (digital device) | §15.103(c) exempts "a digital device used exclusively as industrial, commercial, or medical test equipment" ([eCFR](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-A/part-15/subpart-B/section-15.103)). MCore is fabrication equipment with a test function, so relying on that exemption is weak; plan on Class A verification and labelling (UNVERIFIED: Class A vs B depends on marketing to non-residential users only). |
| Robot standards | guidance | ISO 10218-1/-2 (industrial robots) for the arm integration; the fixed guard + interlocked doors are the main measure (`interlocks.md`). |
| Chemicals | customer duty; MCore only if it ships chemicals | OSHA HazCom 29 CFR 1910.1200 (labels, SDS) and Lab Standard 1910.1450 at the customer. Shipping acetone/IPA (Class 3) or Transene 1020 (UN3093, Class 8/5.1, per its [SDS](https://nanofab.usc.edu/files/2018/07/CHROMIUM-ETCH-2mw0yvf.pdf)) makes MCore a dangerous-goods shipper. |

## 3. Options compared
| | **A. Research-use kit** (unassembled or partly assembled, customer builds) | **B. Finished machine** (assembled, tested cell) |
|---|---|---|
| What "research use only" buys | Marketing scope and customer expectation only. "RUO" is an FDA term for diagnostics; it has **no** legal meaning for machinery. | — |
| US | Can be sold without listing. Each customer site will likely need an NRTL field evaluation before use; the customer's EHS decides. Kit assembly quality (U-02) is a real risk → mandatory commissioning tests. | NRTL listing to UL 61010-1 + -2-081 (+ -2-010) makes the cell acceptable at any US site without field evaluation; needs a production-line follow-up programme. |
| EU | Still machinery under 2023/1230 → CE technical file, risk assessment, Declaration of Conformity, instructions; the seller is the manufacturer even for a kit. | Same CE obligations, easier to control because MCore builds and tests every unit. |
| Effort for MCore | Lowest up front: design to the standards, self-declared, this FMEA + interlock test record shipped with each kit. | Highest: test-house fees and lead time (quote needed, UNVERIFIED), factory test per unit, listing follow-up visits. |
| Customer friction | High at EHS-strict institutions; low at small labs and start-ups. | Lowest. |
| Liability | MCore still liable for design defects; assembly errors shift some risk to the builder but not the design. | MCore owns everything; easiest to defend with a listing and test records. |

## 4. Recommendation (draft ADR text below)
1. **v1.0 (M6): sell Option A in the US only** — the precision-station kit and the full-cell kit, both labelled
   "for research and development use by qualified personnel", designed to IEC/UL 61010-1 + -2-081 + -2-010,
   built from listed sub-assemblies (PSUs, inlet/filter, safety relay, door switches, e-stop, power cord) so that a
   field evaluation is short. Ship each kit with: risk assessment (this FMEA), SOPs, PPE list, the interlock test
   matrix and a commissioning record template; SW-ORC enforces commissioning before chemistry.
2. **Do not ship chemicals** in v1.0. Publish the chemical list with SDS links; customers buy locally.
3. **No EU sales before a CE technical file under 2023/1230 exists** (ISO 12100 risk assessment = this FMEA extended,
   IEC 60204-1, ISO 13849-1 validation of SF-01…SF-13, EMC test report, RoHS file). Target v1.1.
4. **Option B (NRTL-listed assembled cell)** when sales volume justifies the listing cost; revisit at M6 + 6 months.

### Labelling (R11) for Option A
* Rating plate: manufacturer, model, serial, 100–240 VAC, 50/60 Hz, ≤ 1.5 kW (SYS-018), mass ≤ 170 kg (SYS-024, for handling, SOP S7), year.
* Warning signs (ISO 7010; codes to confirm against the current edition, UNVERIFIED): W017 hot surface on CTS/CUR
  hotplates, W021 flammable material and W023 corrosive substance on the wet-side door, W024 crushing of hands on the
  arm doors, W012 electricity on the power enclosure, M004 eye protection + M009 gloves on the wet-side door.
* Kit-specific: "Assemble and commission per manual before connecting mains. Do not load chemicals until the
  commissioning test record is complete."
* FCC Class A statement if Class A route is chosen.

## 5. Draft ADR (filed as `00-program/decisions/ADR-0020-compliance-path-v1-0.md`, status proposed; kept here as the record of the draft)
```
# ADR-00xx · Compliance path for v1.0 sales

* Status: proposed (SAF-HAZ, 2026-12-13); owner decides at SAF-HAZ 03-review
* Plane: MCORE-60, MCORE-63

## Context
MCore is machinery (arm, spin chucks, heaters, wet chemistry). "Research use only" has no legal meaning for
machinery; the EU research exclusion does not cover series products; Machinery Regulation (EU) 2023/1230
applies from 2027-01-20, before launch. In the US, listing is an employer requirement (OSHA 1910.303), not a
pre-market one. See platform/safety/units/hazard-analysis/02-design/compliance-path.md.

## Decision
v1.0 is sold as a research and development kit in the US only, designed to IEC/UL 61010-1 + 61010-2-081 +
61010-2-010, built from listed sub-assemblies, shipped with risk assessment, SOPs and a mandatory commissioning
interlock test. No chemicals are shipped. EU sales wait for a CE technical file under 2023/1230 (target v1.1).
An NRTL-listed assembled cell is reconsidered 6 months after launch.

## Consequences
Lowest launch cost and schedule risk; some customers will need a site field evaluation; EU revenue deferred;
SW-ORC must enforce the commissioning record; GTM-DOC ships the safety documents in the kit.
```
