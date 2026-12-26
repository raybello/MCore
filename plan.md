# MCore — Desktop Thin-Film Circuit Cell: Master Plan

| | |
|---|---|
| Document | `plan.md` (single source of truth for scope, requirements, schedule and workflow) |
| Version | **1.2**, 2026-12-14 (PRS-CHK design-review decisions; cell mass cap 170 kg, ADR-0017; visual mock-up gate MV and CAD conventions, ADR-0018; arm integration layout and intake fold-ins; one hotplate, ADR-0021; PGM-REQ catch-up #2 of the M2/early-M3 designs, rows 33–47; change log below). v1.1: 2026-12-13 (S01 findings and owner decisions) |
| Owner | Ray Bello (human approver for every gate) |
| Approval | **v1.1 signed by the owner (Ray Bello) on 2026-12-14** (section 14 decision 26; gate M0 evidence). v1.2 changes are owner decisions 27–40 (2026-12-13/14), confirmed by the owner's merge of each v1.2 PR (36–37: SAF-HAZ design review; 38: ARM-INT design review, ADR-0021; not yet signed). Rows 17–30 and 34–47 are Project Manager decisions under owner delegation and PGM-REQ fold-ins of intake items (row 33 is owner decision 40, ADR-0022), not yet signed |
| Tracking | Plane project **MCORE** — https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/ |
| Repository | https://github.com/raybello/MCore |
| Go-to-market date | **2027-06-13** (gate M6), 26 weeks from 2026-12-14 |

> **How to read this:** sections 1–5 define what we are building and the rules every part obeys.
> Sections 6–7 specify every station and platform unit; each unit's requirement table sits between
> `<!-- unit:ID -->` markers and is copied into that unit's `01-requirements/requirements.md` by
> `tools/scaffold.py`. Sections 10–12 define the schedule, deliverables and the agent workflow.
> Requirement IDs are stable; never renumber, only add or mark `DELETED`.

### Change log
v1.2 (2026-12-14, PGM-REQ MCORE-61). Owner answers to the PRS-CHK design review (PR #15, Q1–Q8), section 14
decisions 27–33. Calcs: `stations/precision-station/units/vacuum-chuck/02-design/calcs/chk_calcs.py`. Row 7 (decision
34, after the v1.1 signature): cell mass cap, ADR-0017; calcs `00-program/requirements/calcs/mass_reduction_study.py`,
`mass_rollup.py` and FRM-BAS `02-design/calcs/calcs.py` (C4b, C9). Row 8 applies decision 34 to the power budget and the BOM; calcs
`00-program/requirements/calcs/plan_v1_1_calcs.py` D3, D11 and `00-program/bom/calcs/rollup.py` (allowance A11). Rows 9–11
(decision 35, owner request 2026-12-14, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)): visual mock-up gate MV ([MCORE-122](https://plane.raybello.com/voltpak/browse/MCORE-122/)), CAD conventions ADR-0018, cell assembly
`tools/assemble_cell.py`, shared renderer `tools/render.py`, layout `00-program/layout/`. Rows 12–16 (decisions 36–37 and
Project Manager decisions under owner delegation at the SAF-HAZ and FRM-BAS design reviews, 2026-12-14,
[MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/), [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)):
arm stop category and development mode (ADR-0019), M4 wording, safety allocations; calcs
`platform/safety/units/hazard-analysis/02-design/calcs/safety_calcs.py`. Rows 17–21: Project Manager decisions under owner
delegation on the ARM-INT design questions (PR #34, [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT), design.md §3, §4.4, §6.3, §10; calcs
`stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs.py`); the CTS hotplate question (ARM-INT Q5) is
the owner's and is **not** decided there; the owner decided it in row 31. Rows 22–30: PGM-REQ catch-up of the open intake items (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)).
Row 31 (owner decision 38, ARM-INT design review Q5, 2026-12-14): one hotplate, ADR-0021; calcs
`00-program/decisions/calcs/adr0021_one_hotplate.py` (H1–H7).
Rows 33–47 (PGM-REQ catch-up #2, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), 2026-12-14): fold-in of the open intake items from the M2 and early-M3
design reviews (WET-EXH PR #50, CTS-SPN PR #51, SW-CAM PR #52, CUR-HOT PR #53, ELC-PWR PR #54/#57, FRM-ENC PR #56); the
decisions are the Project Manager's under owner delegation, recorded in each unit's `03-review/review.md`, except row 33
(owner decision 40, ADR-0022). Before/after layout: `00-program/requirements/img/cell_catchup2_plan_diff.png`.
These rows are part of the current unsigned v1.2.

| # | Change | Where | Source |
|---|---|---|---|
| 1 | PRS-CHK-R03: edge located by fixed PEEK locators outside the paddle footprint; flat angle from the prealigner chain, not located mechanically | 6.1.4, ADR-0016 | owner decision 27 (PR #15 Q3) |
| 2 | PRS-CHK-R05: fiducials on the chuck seat face within the coarse-stage reach (the rim is out of camera reach) | 6.1.4 | owner decision 28 (PR #15 Q4) |
| 3 | ICD-03: "≥ 8 mm proud" applies inside the paddle footprint only; paddle root bar at y ≤ −44 mm; flat to deck +Y at PRS; tool dock empty during a wafer hand-off | ICD-03 | owner decisions 29, 30 (PR #15 Q1, Q2, Q5) |
| 4 | ICD-07: Ø 0.3 mm restrictor on the pump side of V1; V1 a 3/2 exhausting valve | ICD-07 §7.5 | owner decision 31 (PR #15 Q8) |
| 5 | ICD-08: chuck magnet preload ≈ 4 → 8 N; H_w = 240.0 confirmed | ICD-08 8.2, 8.5 | owner decision 32 (PR #15 Q6) |
| 6 | PRS-CHK-R01 flatness verified by the microscope autofocus map; no optical flat | 14 | owner decision 33 (PR #15 Q7) |
| 7 | Cell mass cap SYS-024 130 → **170 kg** (scenario (c) of the G-19 mass-reduction study: roll-up 144.9–161.7 kg); enclosure panels 4 mm solid PC on the doors and wet-door window, 6 mm two-wall PC elsewhere; compressor off the cell, 5 bar(g) air supplied at the cell inlet; FRM-BAS feet ≥ 150 kg each; design-to-mass caps for FFU, arm riser, WET-EXH, PSUs, PC | SYS-024, FRM-BAS-R04, R05, FRM-ENC-R01, 3.1, ICD-01 §1.3, ICD-07, ADR-0017 | owner decision 34 (supersedes 12) |
| 8 | Compressor removed from the power budget and the BOM (decision 34 applied): plausible peak AC 1456 → **1156 W**, margin 44 → **344 W** to 1.5 kW (D3); utilities line re-priced without the compressor, **$300–600 → $363–891** (the on-board lockout valve, 5 µm filter, S2 and precision regulator outweigh the compressor saving; A11) | ELC-PWR-R06, section 9, SYS-018 | owner decision 34; D3, D11; PGM-BOM A11 |
| 9 | New design gate **MV — Visual mock-up freeze** at the end of S06 (**2027-03-07**): every hardware/electronics unit has approved requirements and committed CAD, exterior-visible parts accurate in shape and position, M4-unit internals may be envelope-accurate, the full cell assembles automatically into STEP + GLB with per-part materials; owner signs `00-program/gates/MV.md`. MV releases no unit (release gates stay M0…M6) | 10.1, 10.2, `00-program/units.yaml`, `00-program/gates/MV.md` | owner decision 35 |
| 10 | Design (not build) of the M4 units (PRS-T2P, PRS-T3D, PRS-T4N, CUR-HOT, FDR-TAP, FDR-TRY, FDR-UPC, ELC-TMB) pulled forward to S04–S06 so their CAD exists by MV; their build stays in S08; new risk R33 | 10.1, 10.3, 13, `00-program/risks.md` | owner decision 35 |
| 11 | CAD conventions: mm, Z up, bench frame of 3.1 (origin front-left on the bench top, X right, Y back); each unit exports `02-design/cad/export/<UNIT>.step` + `.glb` in its own frame; placement in `00-program/layout/placements.yaml`, materials in `00-program/layout/materials.yaml`; existing CAD mapped, not moved | 3.1, 12.2, ADR-0018, AGENTS.md | owner decision 35 |
| 12 | **SYS-016 arm stop and development mode:** the arm alone gets a **Cat 1** stop (controlled stop, then power off); every other motor stays Cat 0. The front doors are **locked until the arm is parked** (guard locking). A **development mode** lets the arm run with a front door open: selected in the desktop software but enabled only by a **hardware key switch**, arm speed **≤ 250 mm/s**, **hold-to-run** enabling button, every use logged, and the **WET PERMIT is never available** in that mode (safety stays in hardware, ADR-0014) | SYS-016, ELC-PWR-R03, FRM-ENC-R02, ADR-0019 | owner decision 36 |
| 13 | M4 "TV-1 built unattended" means **zero touches from cassette load to report with an operator present**; no unattended chemistry before the M5 safety sign-off | 10.2 M4 | owner decision 37 |
| 14 | Heat/smoke detector **SF-13** is a safety input of the ELC-PWR MAIN relay (all rails off) | ELC-PWR-R03 | Project Manager (owner delegation), SAF-HAZ review |
| 15 | CUR-HOT hardware cutoff **220 → 215 °C** (≥ 100 °C below the 315 °C auto-ignition of PGMEA, SAF-HAZ-R10, calc 4) | CUR-HOT-R01 | Project Manager (owner delegation), SAF-HAZ review |
| 16 | EBR solvent is **PGMEA-based** (counts toward the 1 L solvent limit); wet pressure pot relief valve **≤ 0.7 bar(g)** with a normally-open vent | CTS-SPN-R04, ICD-07 §7.5 | Project Manager (owner delegation), SAF-HAZ review |
| 17 | PRS optical axis on the deck at **(790, 640)** (was the provisional zone centre (810, 575)): the arm's +Y paddle entry stays within J5 reach and the PRS-MFR tray and seats stay in the PRS zone | 3.1, ICD-01 §1.3, ICD-08 8.1, `00-program/layout/placements.yaml` | Project Manager, ARM-INT Q2 (PR #34) |
| 18 | Tool rack zone **x 155–395, y 185–435** (was x 0–250, y 150–300, where 6 cradles could not be served): 6 cradles at ≥ 80 mm pitch, ≤ 120 mm high, plate tops at z 200; CUR zone loses the corner x 155–250, y 300–435 (open item ICD-01 01-6) | 3.1, ICD-01 §1.3/1.5, ARM-RCK-R04 (new), placements | Project Manager, ARM-INT Q3 (PR #34) |
| 19 | WET sub-enclosure arm-side wall at **x ≤ 300 and ≤ 400 mm** above the deck (the elbow clears it serving CTS and WET) | 3.1, ICD-01 §1.3, ICD-10 §10.5, WET-EXH-R07 (new), placements | Project Manager, ARM-INT Q4 (PR #34) |
| 20 | ICD-04 tool plate of every docking tool centred **60 mm toward −Y from the dock centre C** (wrist 28 mm clear of PRS-OPT instead of 22 mm inside it); PRS-T1S gets an adapter bracket | ICD-02 §2.10, ICD-04 §4.7 | Project Manager, ARM-INT Q1 (PR #34) |
| 21 | Development-mode **key switch and enabling device are ELC-PWR hardware** (ELC-PWR BOM); ARM-INT keeps the specification | ELC-PWR-R07 (new), ICD-09 §9.8 | Project Manager, ARM-INT Q6 (PR #34) |
| 22 | Gap G-09 closed: **FRM-ENC-R08** thermal partition between the PRS zone and the hotplates/PSUs/PC with a heat-load analysis (FRM-ENC-R07 stays reserved for the G-01 protrusion rule) | FRM-ENC-R08 (new), SYS-013, ICD-10 §10.7 | [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/) (PRS-FST review) |
| 23 | Gap G-15 closed: **FRM-ENC-R09** noise allocation (FFU, extraction fan, vacuum pump), skirt or lining decision, sound test at M3; pump isolation stays FRM-BAS-R15 | FRM-ENC-R09 (new), SYS-023, ICD-10 §10.6 | [MCORE-132](https://plane.raybello.com/voltpak/browse/MCORE-132/) (FRM-BAS review D10) |
| 24 | ICD-02/03/08 from the PRS-DCK design: dock bar on the column front faces (2 × M6 per column at x ±117.7, z H_w + 18/+30) replaces the downward face pattern; Ø64 corridor above C to H_w + 250; ball plane H_w + 40; Fd rotated 180°; standard 56 × 56 tool ball plate and lead-in posts; preload **25.6 ± 1.5 N** with constant spring forces subtracted (was 20 ± 2 N), N52 Ø12 × 2 tool target; nozzle toward −Y; paddle neck ≤ H_w + 20.7 under the dock; PRS-DCK-R06 wording "lead-in" | ICD-02 §2.1–2.6, ICD-03 §3.2, ICD-08 8.7, 6.1.6 | [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/) (PRS-DCK review Q1, Q3, Q5, Q8) |
| 25 | Docking rules: latched descent ≤ 2 mm/s over the last 2 mm, unlatch only on SEATED, rails on only on SEATED, WP check after every docking, hand-off only on EMPTY, 3° rock release (22.9 N; ARM-INT: the B601-DM pulls 25 N without a lever); changer master ≤ Ø60 in its bottom 40 mm | ICD-02 §2.9, ICD-04 §4.3, SW-ORC-R08 (new), ARM-ATC-R07 (new) | [MCORE-116](https://plane.raybello.com/voltpak/browse/MCORE-116/) (PRS-DCK review Q2, Q6; ARM-INT design 4.4) |
| 26 | ICD-08 8.4: Ø16 recess + 12 × 3 radial channel to −Y on the CXY top plate (≥ 7 mm passage under FST-BAS) instead of the impossible through-hole; plate ≥ Ø140 with a motor flat; conditional MGN9 heights (interface 86.0, H_w 256) | ICD-08 8.2, 8.4 | [MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/) (PRS-CXY review D8) |
| 27 | ICD-02 12-pin: **pin 4 = θ MT6835 chip select** (pin 2 stays the long GND); shared SIG1–SIG3 to MCB-B only through a 74LVC125-class buffer enabled after `M124 S1` with the nozzle identified | ICD-02 §2.4, ICD-04 §4.4 | [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/) (ELC-MCB review) |
| 28 | ELC-IOB gets 1 DC analog output for the PRS-OPT LED driver DIM input | ELC-IOB-R07 (new) | [MCORE-123](https://plane.raybello.com/voltpak/browse/MCORE-123/) (PRS-OPT review) |
| 29 | **ICD-09** power and safety signals drafted (24 V motion rail 20–28 V, MCB-B ≤ 0.66 A, MCB-A ≤ 0.27 A; safety-OK 24 V high ≥ 5 mA; fault open collector closed = healthy ≤ 30 V / 10 mA; arm Cat 1 and K5 ≤ 0.5 s; SF-13; key switch + enabling device) | 8, ICD-09 | [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/) (ELC-MCB review), ADR-0019 |
| 30 | **ICD-10** frame ↔ enclosure drafted (band and M6 cage bolts, sealing for +2–5 Pa, exhaust through the wet-side panel proposed, under-deck noise and skirt, thermal partition) | 8, ICD-10 | [MCORE-76](https://plane.raybello.com/voltpak/browse/MCORE-76/) (FRM-BAS) |
| 33 | **Wet extraction is site-supplied** (ADR-0022): WET-EXH-R02 becomes a site interface: the buyer's fan or house exhaust delivers ≥ 148 m³/h with ≥ 95 Pa suction at the cell outlet flange; brushless or induction motor, ≥ IP54, at the discharge end, chemically resistant, bonded to PE. Airflow switch, WET PERMIT, 30 s purge and LEL limits stay in the cell. Prototype fan AC Infinity Cloudline PRO S4 (IP44, owner-accepted risk; SAF-HAZ follow-up [MCORE-157](https://plane.raybello.com/voltpak/browse/MCORE-157/)). Extraction fan off the cell power budget (−60 W) | WET-EXH-R02, ICD-07 §7.1/7.2/7.6, ICD-10 §10.4, 14 #40, `gtm/docs/site-requirements.md` | owner decision 40 (WET-EXH Q3, PR #50) |
| 34 | **Rack corner to CUR:** the RCK corner x < 260, y > 338 goes to CUR-HOT (one hotplate at (140, 458)); rack slot 4 (325, 225) → **(355, 225)**, slot 5 (245, 385) → **(275, 225)**; CUR height cap 150 → **180 mm**; CUR housing ≥ 4 mm from the left enclosure face (housing ≤ 50 °C); CUR seat (140, 458, 160), heading 135°, A 30, 90 mm retreat | 3.1, ARM-RCK-R04, ICD-01 §1.3/1.5, ICD-03 §3.3/3.4, placements | Project Manager, CUR-HOT Q1, Q2 (PR #53), [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/) |
| 35 | **WET arm-side wall x ≤ 300 → 285** (tightened; ≤ 400 mm high), shutter mechanism x 285–304, ≤ 312 mm; WET hand-off (210, 690) → **(195, 690)**; bowl Ø ≤ 157 at the hand-off; CTS-SPN retreat 24.9 / 21.3 mm from wall / mechanism | 3.1, WET-EXH-R07, ICD-01 §1.3, ICD-03 §3.4, ICD-10 §10.5, placements | Project Manager option (a), WET-EXH (PR #50), [MCORE-156](https://plane.raybello.com/voltpak/browse/MCORE-156/) |
| 36 | **Coater interfaces:** CTS bowl 5 mm from the back inner face (ICD-01 1.5 deviation); second deck pass-through Ø40 at (515, 778); 15 m³/h coater solvent exhaust branch into WET-EXH, in the FFU balance (15–47 % of the supply); V8 holds on de-energise; V9/V10 on the WET valve rail; new V20 lid valve; lid lock with hardware zero-speed AND; CTS approach A = 20, heading 68°, 60 mm retreat turned 4° | ICD-01 §1.5/1.6, ICD-03 §3.4, ICD-06 §6.3, ICD-07 §7.1/7.4/7.5 | Project Manager, CTS-SPN Q3, Q4, Q6, Q7 (PR #51), [MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/) |
| 37 | **Hand-off paths checked along the whole path**, not only end points (≥ 20 mm, continuous IK ≤ 4 mm steps); retreats sized to the seat: WIO cassette 110 mm, prealigner 90 mm (the generic 130 mm passes 10.5 / 7.4 mm from the CUR lid) | ICD-03 §3.4, WIO-CAS-R05, WIO-PAL-R05 (new) | CTS-SPN P1 and CUR-HOT Q3 (PR #51, #53), [MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/), [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/) |
| 38 | ICD-05: fiducial keep-outs **"feature-free"** (scribed crosses in unbroken metal, ADR-0008) instead of "metal-free"; R6 power trace 200 → **500 µm** (as SW-CAM-R01), ≤ 1 mm necks into DFT pads when the R03 drop check passes | ICD-05 §5.2, §5.3, §5.5 | Project Manager, SW-CAM Q2, Q3 (PR #52), [MCORE-154](https://plane.raybello.com/voltpak/browse/MCORE-154/) |
| 39 | `M101` folds the force-loop Δz into the commanded pose (FW-MOT confirmed in its build, row 57); **SW-ORC reads back the coarse encoder after each scribe-tile move** and offsets the tile's fine moves (seam 0.82 vs 1.02 µm 3σ, SW-CAM-R07) | ICD-06 §6.2, SW-ORC-R09 (new) | Project Manager, SW-CAM Q5, Q7 (PR #52), [MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/), [MCORE-153](https://plane.raybello.com/voltpak/browse/MCORE-153/) |
| 40 | **SW-ORC sequencing:** soft-bake wafer N+1 before curing wafer N (cure → soft bake 11.4 min, soft bake → cure 2.9 min); arm out of CUR while the air supply is low; WET hand-off sequence (FFU high, shutter, ≤ 20 s), daily fan-off proof test, no dispense with the shutter open; re-prealign after the bake; no PRS fine step with the coater above 1000 rpm. **PRC-RCP:** hotplate setpoint offsets (wafer 2.1 / 2.6 K below the plate) calibrated with a thermocouple wafer | SW-ORC-R10, R11, R12 (new), PRC-RCP-R07 (new) | Project Manager, CUR-HOT Q4, Q5, WET-EXH §10, CTS-SPN Q2, Q5, [MCORE-161](https://plane.raybello.com/voltpak/browse/MCORE-161/), [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/) |
| 41 | **ELC-IOB expansion board** for the I/O the designs added (G-17): CTS lid/lock/levels, CUR lid valve V21, 2 blowers, 2 reeds, WET shutter valve V22 (WET-EXH's "V20"), shutter and level inputs, fan relay, 2 × SDP810, FFU speed; safety-chain I/O (ARM STOP in, 5 status inputs, enclosure thermostat, ARM OFF request out, guard-unlock relay, heater SSR drive) | ELC-IOB-R08, R09 (new), ICD-06 §6.3, ICD-07 §7.5, ICD-09 §9.6 | WET-EXH Q6, CTS-SPN Q6, CUR-HOT Q6, ELC-PWR §11; [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/), [MCORE-166](https://plane.raybello.com/voltpak/browse/MCORE-166/) |
| 42 | **ICD-09 as designed (ELC-PWR):** WET valve rail **24 V** (was 12 V), connectors, SAFETY-OK from K1 + K2 aux (4 × 50 mA PTC), K5A/K5B 403–448 ms, new **ARM OFF request**, **Cat 1 on enabling-device release** (no brakes), two diverse SF-13 detectors (PL d), WET PERMIT 30 s hardware on-delay; **guard-lock unlock only with K5 off and the MAIN motion and heater rails off** (SF-11) | ELC-PWR-R02, R03, ICD-09, ICD-07 §7.6 | Project Manager, ELC-PWR Q2, Q3, Q7 (PR #54), FRM-ENC Q2 (PR #56); [MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/), [MCORE-163](https://plane.raybello.com/voltpak/browse/MCORE-163/), [MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/) |
| 43 | **FRM-ENC design folded in:** R07 (protrusions, gap G-01 closed) and R10–R19 copied into 7.1.2 (R11 mass **26.0 kg**, PM Q1); ICD-10 as-designed values (inner faces 30 / 970 / 30 / 820, roof 793.8 above the deck, sealing face x = 40, deck-underside tape, skirt, CUR canopy keep-out x 60–220, y 420–550 above deck + 640) | 7.1.2, ICD-10, system-requirements G-01 | Project Manager, FRM-ENC Q1, Q2 (PR #56); [MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/), [MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/) |
| 44 | **Mass roll-up:** FRM-ENC 23.8 → 26.0 kg; CTS-SPN 2.97, CUR-HOT 3.27, WET-EXH 6.13 kg (designs) replace their zone allocations: cell **154.1–162.0 kg** vs SYS-024 170 kg (margin 8.0 kg). `mass_reduction_study.py` runs again (bracket input frozen at the study value) | `00-program/requirements/calcs/mass_rollup.md`, ICD-01 §1.3 | [MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/), [MCORE-144](https://plane.raybello.com/voltpak/browse/MCORE-144/) |
| 45 | **Site requirements for buyers:** room temperature change ≤ ±0.5 °C/h during fine operations and no HVAC jet on the cell (the FFU passes room air to the PRS); extraction (row 33); compressed air 5.0 bar(g) clean, dry, oil-free (ADR-0017); mains; PPE and safety kit | SYS-013 note, `gtm/docs/site-requirements.md` | Project Manager, FRM-ENC Q6 (PR #56), [MCORE-172](https://plane.raybello.com/voltpak/browse/MCORE-172/) |
| 46 | FRM-ENC T1/T2 temperature-sensor clip points on the PRS-MFR tray edges at (628 / 952, 640, deck + 110) | ICD-08 §8.8a | Project Manager, FRM-ENC Q5 (PR #56), [MCORE-171](https://plane.raybello.com/voltpak/browse/MCORE-171/) |
| 47 | **WET-BNC allocations** from WET-EXH: bowl Ø ≤ 157 at (195, 690), bowl exhaust Ø50 to the plenum ≤ 30 m³/h, supply bottles ≤ 95 mm tall in the cabinet drawers, one drain per stream, nothing powered in the sub-enclosure except sealed ≤ 24 V sensors; aqueous stream (DI, rinse waste) outside the cell | WET-BNC-R09 (new), WET-EXH-R17 | WET-EXH Q2, Q5 (PR #50), [MCORE-146](https://plane.raybello.com/voltpak/browse/MCORE-146/) |
| 48 | **Five tools:** the spare tool is removed (owner decision 2026-12-14); ARM-RCK 6 → **5 slots**, ICD-01 §1.3 drops rack slot 6, ARM-ATC makes 5 tool plates, the 47 k ID code (ICD-02 §2.7) is **code 6 = teach pin tool ARM-INT-P05** (PM decision 2026-12-15, [MCORE-221](https://plane.raybello.com/voltpak/browse/MCORE-221/)) | 6.2.4 ARM-RCK-R01/R04, ICD-01 §1.3, ICD-02 §2.7, ARM-ATC R11 and BOM | owner decision 2026-12-14 (ARM-RCK, [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)); PGM-REQ record [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) |
| 49 | **SW-UI becomes a desktop operator app; SW-ORC is the headless engine** (owner decision 2026-12-15, Project Manager item 25): Electron + React + three.js with a real-time 3D twin from the shared CAD exports, guided and advanced modes, every move validated through the SW-ORC dry run, problem steps and colliding parts highlighted, connection over Ethernet, Wi-Fi or USB-C network, login, also served as a web app; DELMIA-style layout, Lucide icons, no emoji, no gradients, Playwright e2e tests. SW-ORC adds the motion-validation twin, the dry-run API, the 30–60 Hz state stream, PackML modes and the control lock (SW-ORC R27–R36) | 7.4.4 SW-UI-R03 (reworded), R04–R15 (new); SW-ORC requirements R13–R36 and design §10 (interface) | owner decision 2026-12-15 (PM item 25); SW-ORC PR, [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/), [MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) |
| 50 | **New unit FRM-STD cell stand** ([MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/)): an owner-built mobile wood bench (3/4 in plywood top, SPF frame, levelling casters, top 762 mm) under the cell, requirements FRM-STD-R01…R14; site equipment, costed as program equipment (owner request 2026-12-15) | 7.1.3 (new), `00-program/units.yaml` | owner request 2026-12-15 (Project Manager dispatch) |
| 51 | **FRM-STD R06 and R08 tightened** at the design review round 1 (Project Manager, PR #76): R06 shown with factor ≥ 1.25 (≥ 22.5 Hz) on published stiffnesses; R08 every foot ≥ 20 kg under every design-load corner case. Design answer: steel levelling feet at the sill ends + 60 kg ballast | 7.1.3 FRM-STD-R06, R08 | Project Manager, [MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/) |
| 52 | **FRM-STD fits the owner's floor space 1400 × 840** (owner direction 2026-12-15): R01 replaces the 1372 × 940 top; the 840 mm back is a hard wall, the cell back is flush with it and the cell front overhangs the stand by 5.5 mm (owner decision 2026-12-15) | 7.1.3 FRM-STD-R01 | owner, [MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/) |
| 53 | **WET exhaust routed through the stand** (owner Q8, 2026-12-15): down through the left wing, under the top and out of the right side toward the window; the wet door keeps its full swing (no door stop). PM: 5 in galvanized from under the top, the owner continues in 5 in (≤ 2 elbows, ≤ 3 m, backdraft damper, window terminal), ≥ 15 Pa over the WET-EXH need at 148 m³/h (calc S13: 25.8 Pa); WET-EXH keeps 4 in inside the cell (intake [MCORE-242](https://plane.raybello.com/voltpak/browse/MCORE-242/)) | 7.1.3 FRM-STD-R01, R10 | owner and Project Manager, [MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/) |
| 54 | **PGM-REQ catch-up #3** (2026-12-15): ICDs 01–04, 06, 07, 09, 10 updated with intake items [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)–[MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/), [MCORE-241](https://plane.raybello.com/voltpak/browse/MCORE-241/), [MCORE-242](https://plane.raybello.com/voltpak/browse/MCORE-242/) accepted. Row 48 teach pin code 6 added. SW-ORC-R11 ≤ 30 s and shutter-clear rule; SW-ORC-R37 (collision bodies) added. PRs #75 (SW-ORC), #76 (FRM-STD), #78 (ARM-RCK) merged; PR #77 (SW-UI operator app, [MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/)) open. | ICDs 01–04, 06, 07, 09, 10; SW-ORC requirements | [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) PR #79 |
| 55 | **SW-ORC-R37 park cradle rules** (PM decisions 2026-12-15/16, ARM-INT [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/), review.md items 24–31): designed fit 1.0 mm on the seat and the fixed 15 mm leg; funnel on the link6 vee only (link3 capture 1.0 mm ≥ the 0.56 mm stack); cradle approach zone (within 60 mm of the pre-seat) 5 mm, 10 mm elsewhere; sag rule: link3 with the link4 J4 housing (within 0.35 mm over J4 park ±20°) and link6 may touch their own TPU heads, every other pair 1.0 mm; re-seat on power restore. | SW-ORC-R37 | [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) |
| 56 | **WET/CUR ↔ PRS corner swap (ADR-0024, owner request 2026-12-17, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)):** `WET-EXH` / `WET-BNC` (Top-Right, spigot out right wall toward window) and `CUR-HOT` (Right-Middle `(860, 458)`, heading `75°`) swap sides with `PRS` (Top-Left `(210, 650)` rot `+90°`, opening facing `+X` toward arm; 0 drift on `ORD-018`); `ARM-RCK` slots 3/4/5 updated; `FRM-ENC` wet vents/door/FFU/canopy and `FRM-BAS` `ymem_135`/pass-throughs/under-deck `WASTE`/`AIR` mirrored; all 26 paths pass strict twin with 0 exclusions. | 3.1, ICD-01 §1.8, ICD-03 §3.4, ICD-10, ADR-0024, placements | owner, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/) |
| 57 | **PGM-REQ catch-up #4, M3/M4 intakes** (2026-12-21, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)): ICD-09 §9.5 arm hold time vs the Cat 1 ramp (175 / 300 ms vs K5 ≥ 403 ms, on condition of a constant-deceleration ramp) and mains-drop behaviour (no controlled stop; owner question on a ≈ 0.5 F arm-rail buffer) ([MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/), [MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/)); park seated input `arm_park_seated` on ELC-IOB X-J6.11 ([MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)); ICD-06 `M101` fold confirmed against the FW-MOT build ([MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/)); WET-EXH signals checked against the ELC-IOB census ([MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/)); ARM-ATC placement at the seated park computed ([MCORE-246](https://plane.raybello.com/voltpak/browse/MCORE-246/); entry not yet applied: the `placements.yaml` entry lands with the SW-ORC follow-up PR after #112 (with MCORE-150, MCORE-250 and the SW-ORC parts of MCORE-276), because any edit to `placements.yaml` changes the SW-ORC transit geometry hash and needs a transit re-plan); SAF-HAZ FMEA M-11, M-12, T-05, C-13, C-14, the solvent count with the CTS waste and the refill rule ([MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/) Q11, Q16); PRC-TVY-R01 adds a Kelvin joint structure and 1 × 1 mm etch windows (Q5); SW-VIS gap gauge ≥ 50 µm (Q10); gate_check rule 8 and CODEOWNERS on recipes (Q9). Owner decisions 2026-12-21: all 12 changes of the PR #114 acceptance table **accepted**; solvent waste becomes a 237 ml HDPE jar (WET-EXH EXH-BOT-SW, Berlin PLD-06536), emptied after every 10-wafer run (a run fills 100 ml); everything full is 847 ml ≤ 1 L without the refill rule, which stays as a second line; the arm-rail buffer is decided at M5 from IT-11 bench data (M-11 open to M5, no buffer in rev 1) | ICD-06, ICD-09, 7.5.2, 12.2, gates/M5.md | intakes as listed; owner decisions 2026-12-21; PM review of PRC-RCP 2026-12-21; calcs `00-program/requirements/calcs/arm_cat1_holdtime.py`, `00-program/layout/calcs/arm_atc_park_placement.py` |

v1.1 (2026-12-13, PGM-REQ MCORE-61). "Owner" = owner decision of 2026-12-13 (section 14). Calcs:
`00-program/requirements/calcs/plan_v1_1_calcs.py` (D1–D11).

| # | Change | Where | Source |
|---|---|---|---|
| 1 | Placement field is offset +11 mm from the wafer centre toward the nozzle, not centred; up to 2 TV-1 sites per wafer | 1.3, SYS-003 | PR #1 (C2), D1 |
| 2 | Cell power limit 1.2 → 1.5 kW; heater rail 480 → 500 W (rail sum 1230 → 1250 W DC); power-budget requirement; inlet C14 → C20 | SYS-018, ELC-PWR-R01, R02, R06 | owner; PR #1 (P7, C8); PR #3 (G-12); D3 |
| 3 | Cell mass cap raised 90 → 130 kg and moved to system level | SYS-024 (new), FRM-BAS-R04 | owner; PR #9 |
| 4 | Isolation test relaxed to ±10 % at 1 GΩ; switch leakage ≤ 0.5 nA | SYS-009, ELC-TMB-R02, R03 | owner; PR #1 (P6, C7); PR #3 (Q-03); D4 |
| 5 | Dock and arm tool changer use a 12-pin connector; probe card gets a separate 20-pin connector at the dock | PRS-DCK-R04, ARM-ATC-R03, PRS-T2P-R04, section 8 ICD-02/ICD-04 | owner; PR #3 (Q-01, Q-02); PR #6 (Q1) |
| 6 | Bridge raised to fit the stack: wafer surface ≈ 240 mm above the granite; clear height 90–140 → 260–310 mm | 6.1, PRS-MFR-R03 | owner; PR #10 (Q4); PR #5; D6 |
| 7 | New ICD-08 precision station stack (granite, coarse XY, fine stage, chuck, bridge, microscope and dock mounting) | section 8, 6.1, PRS-FST-R10, PRS-CHK-R06 | PRs #5, #7, #8, #10 |
| 8 | Granite is the 12 × 12 × 2 in plate | PRS-MFR-R01 | owner (PR #2 Q3) |
| 9 | Coarse stages: ballscrew 0601, 1 mm lead, rated ≥ 4.9 kg; moving load ≤ 2.45 kg; 0.1 mm-division stage micrometer | 6.1.2, PRS-CXY-R02, R03 | owner (PR #2 Q4, Q5); PR #8 (Q2, Q3, Q5); D8 |
| 10 | Compressed air 5 bar | section 8 ICD-07 | owner; PR #3 (Q-04); D9 |
| 11 | Wet-zone make-up air from the room, not from the HEPA FFU | FRM-ENC-R03, WET-EXH-R05 (new) | owner; PR #1 (P8, C9); PR #3 (Q-05) |
| 12 | Acetone/LEL: solvent only with airflow proven in a hardware WET PERMIT chain; ≤ 25 % LEL; no ignition source in the vapour space; purge before re-enable | WET-BNC-R07, R08 (new), WET-EXH-R02, R06 (new), ELC-PWR-R03, SAF-HAZ-R05 | PR #1 (P13, C10) and PR #4 (1, 5, 6; §3), D5 |
| 13 | Sell first as a US R&D kit to IEC/UL 61010-1; ship no chemicals | 11, SAF-HAZ-R04 | owner; PR #4 |
| 14 | Power-trace rule 200 → 500 µm (200 µm gives a 12 % drop at TV-1 current) | SW-CAM-R01, 13 R5 | PR #1 (C6), D2 |
| 15 | Wafers 25 → 40; two wafer RFQ routes; section 9 costs from the master BOM; deck plates and extrusion leave the M0 list; MCB long-lead wording | 9 | owner; PR #2; PR #6; D10, D11 |
| 16 | SYS-022 defined as one cell excl. labour and program consumables | SYS-022, 9 | PR #3 (Q-06, G-14) |
| 17 | Chinese New Year (2027-02-06) risk to M2/M3; acetone LEL risk; R5 likelihood M → H; R10 likelihood L → M (raised bridge columns exceed the Carvera axis) | 10.2 M2, 13 | PR #1 (R11, R13, C6); D7 |
| 18 | M6 beta is kit-level | 10.1 S12, 10.2 M6, 11 | owner (decision 7); PR #1 (P14) |
| 19 | PRS-OPT-R03 wording: USAF G8E6 (2.19 µm period) ≥ 30 % contrast, G9E4 visible | PRS-OPT-R03 | PR #5 (MTF calc) over PR #1 (P4) |
| 20 | Scribe force resolution 0.5 → 0.1 mN | PRS-T1S-R01 | PR #1 (P5, C5) |
| 21 | Nozzle offset becomes a requirement | PRS-T4N-R07 (new) | PR #3 (G-02) |
| 22 | Editorial: ADR-0001…0015 at M0; ICD-01…08; ARM-INT-R03 wafer mass; 3.3 θ is nozzle only; ADR-0007 in 11; upstream repo URL; WIO X range and deck seam in 3.1 | 3.1, 3.3, 6.1.3, 7.7, 10.2, 11, ARM-INT-R03 | PR #1 (P1, P2, P10–P12); PR #3; PR #9 |
| 23 | Proposed ICDs for power/safety signals and frame ↔ enclosure numbered ICD-09 and ICD-10 (ICD-08 is the PRS stack) | 8 | PR #6, PR #9 |
| 24 | Section 14 records every owner decision with its date | 14 | owner |
| 25 | The ≈ 394 mm bridge columns are made by JLCPCB CNC or SendCutSend, whichever quotes cheaper (not the Carvera) | 5.1 note, PRS-MFR-R03, ICD-08 8.8, 13 R10 | owner decision 22 |
| 26 | PRS-MFR mass limit 25 → 30 kg | PRS-MFR-R07, ICD-08 8.8 | owner decision 23; D7 (≈ 26.7 kg with the taller columns) |
| 27 | Owner action track: everything only the owner can do goes in the Plane module `★ OWNER · My next actions` as `[YOU]` items labelled `owner-action`; agents block their unit and reference it | 12.3a, 12.5, AGENTS.md 5 | owner request 2026-12-13 |
| 28 | Wafers 40 → **19 in two batches**: batch 1 = 10 bare Si (bought, scribe-tool trials only), batch 2 = 9 with 0.5–1 µm oxide + Cr/Au (one deposition lot; RFQs for 9); about 28 more coated wafers bought around M3–M4 once yield is known; section 9 consumables ≈ 9 700 → ≈ 4 450 | 9, 14 #24 (supersedes #8) | owner decision 24; PGM-BOM (MCORE-62) `00-program/bom/calcs/wafer_batches.py` W1–W4 |
| 29 | Batch 2 from our own wafers: thermal-oxidation service on 9 of the 10 bare stonylab wafers bought (not bought oxidised wafers), then Cr/Au; 1 wafer stays bare for scribe trials; later bare-wafer purchase for PRS-T1S (need-by 2027-01-25); stonylab price is CAD 45.99 (USD 32.00 at 1.4371, 2026-12-11); section 9 consumables ≈ 4 450 → ≈ 4 300, total ≈ 14 250 – 17 750 | 9, 14 #25 (amends #24) | owner decision 25 (2026-12-14); PGM-BOM (MCORE-62) `00-program/bom/calcs/wafer_batches.py` W0–W5 |
| 30 | Editorial: metrology row tracking target is 20 nm RMS on means of ≤ 25 frames (as SW-VIS-R02, PRS-OPT-R07); 0.1 µm is the SYS-014 vibration limit, not a tracking target | 1.2 | SW-VIS design review 2026-12-14 (Q1, F1); PGM-REQ (MCORE-61) |
| 31 | **One hotplate (ADR-0021):** CUR-HOT (rated 200 °C) does the resist soft bake and the epoxy cure; **CTS-HOT dropped** (no arm-reachable spot in the CTS zone, ARM-INT P2). CTS-HOT-R01…R05 DELETED and carried into CUR-HOT-R01, R05–R08; new CUR-HOT-R09 clean step between epoxy and resist; cure → soft-bake changeover ≈ 6.6 min, no added time in a single-wafer flow (H3–H5); CUR-HOT gate M4 → M2 (TV-0 soft bake); CTS zone ≤ 8 → 5 kg; plausible peak AC 1156 → 878 W; ≈ $60–130 saved | 3.1, 3.2, 6.4.2, 6.6.1, ELC-PWR-R02, R06, 9, 10.2, 10.3, 12.1, 14, ICD-01/03/06/07/09, SYS-002/010/013/018, `00-program/units.yaml`, placements | owner decision 38 (ARM-INT Q5, PR #34, [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) |
| 32 | **ELC-PWR design accepted for the prototype:** ≈ $2 955 (≈ $2 705 at review + $330 for the second SF-13 detector and the safety-controller input expansion, Project Manager Q3, − $80 for the heater SSR and bimetal that the CUR-HOT design carries) and 9.50 kg; ELC-PWR design-to-mass cap **5 → 10 kg** (ADR-0017 amendment note 1); section 9 "Electronics" **1 000 – 1 800 → 3 445 – 3 985**; projected one cell $13 271 – $15 697 against SYS-022 $12 000 (with the CUR-HOT design-BOM update of PR #53); ELC-PWR first in the gate MV cost-down study | 9, ADR-0017, `00-program/bom/calcs/rollup.py`, `00-program/requirements/calcs/mass_rollup.py`, `00-program/gates/MV.md` | owner decision 39 (ELC-PWR design review Q1, PR #54, [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) |

---

## 1. Product definition

### 1.1 What MCore is
A desktop, enclosed cell (850 × 1000 mm footprint) that turns a **4-inch oxidised silicon wafer with a
thin metal film** into a **working, tested electrical circuit** without a cleanroom:

1. **Pattern** — a force-controlled diamond tip scribes trace outlines through a resist layer
   (isolation routing) at 10–20 µm feature size.
2. **Etch & strip** — single-wafer spin processing removes the exposed metal and the resist.
3. **Assemble** — conductive epoxy is dispensed and packaged parts / chip-scale packages are placed
   with ±15 µm accuracy, then cured.
4. **Validate** — a probe card contacts a design-for-test pad array and a source-measure board runs
   continuity, isolation, parametric and functional tests, producing a report.

A reBot B601-DM arm in the middle of the bench moves wafers and tools between stations. All
micron-scale work happens in the **precision station**, where the tool stays still and the wafer moves
under it on a coarse XY stage plus the Open Micro-Manipulator fine stage, watched by a microscope.

### 1.2 Architecture principle (macro / micro)
| Layer | Hardware | Job | Precision |
|---|---|---|---|
| Macro | reBot B601-DM arm | Wafer transfer, tool changes, part pick | ±0.2 mm (absorbed by lead-ins and kinematic docks) |
| Coarse | 2 × 50 mm ballscrew stages + linear magnet encoders | Bring the field under the tool | ≤ 5 µm repeatable |
| Fine | Open Micro-Manipulator (parallel kinematic, 30 kHz closed loop) | Final positioning, Z focus, tool force | 50 nm resolution, ≤ 0.5 µm repeatable with vision |
| Metrology | 10× long working distance microscope, sub-pixel tracking | Position reference = the wafer's own fiducials | ≤ 20 nm RMS tracking noise on means of ≤ 25 frames (SW-VIS-R02, PRS-OPT-R07); ≤ 0.1 µm RMS is the SYS-014 vibration limit |

The arm is never asked to be precise. Precision comes from short metrology loops on granite, kinematic
couplings (≤ 1 µm repeat) and vision referenced to the workpiece.

### 1.3 MVP scope (v1.0, ships at M6)
* 4-inch (100 mm) wafers, 500–550 µm thick, SEMI primary flat, 0.5–1 µm thermal SiO₂, 10 nm Cr + 200 nm Au film (bought pre-coated).
* **Patterning field: central 50 × 50 mm**; **placement field: 28 × 50 mm, its centre 11 mm off the wafer centre toward the nozzle side** (22 mm nozzle offset, see 6.1.10; calc D1), so up to 2 TV-1 sites (20 × 20 mm) per wafer. A v1.1 swap to 100 mm stages gives the full wafer (designed-in, section 6.1.2).
* Single metal layer, min trace / gap **20 / 20 µm guaranteed, 10 / 10 µm demonstrated**.
* Attach: silver epoxy (EPO-TEK H20E class) only. **No solder on thin Au** (Au leaches into Sn alloys within seconds and the joint de-wets from Cr). Solder needs a plated Ni/Au pad stack: roadmap v1.2.
* Parts: 0402 and larger passives, SOT-23, SOIC-8, 0603 LEDs, WLCSP ≥ 0.4 mm pitch face-down on epoxy.
* Test: 16-pin probe card on a standard DFT pad array; 2-wire and 4-wire R, isolation at 10 V, diode/LED forward voltage, powered functional test.

### 1.4 Non-goals (explicitly out of scope for v1.0)
Transistor fabrication, doping, oxidation or metal deposition in the cell; multi-layer metal; wire
bonding; photolithography/UV exposure; solder reflow on thin film; wafers other than 4-inch.

### 1.5 Roadmap after v1.0 (design for, do not build)
v1.1 100 mm stroke stages (full-wafer field) · v1.2 Ni/Au electroplating station (thick traces, solderable pads) · v1.3 second metal layer (polyimide + via scribing + sputter service) · v1.4 wire-bond tool head · v2 6-inch chuck and stage set.

---

## 2. Program overview

* **Duration:** 26 weeks, 13 two-week sprints (Plane cycles S01–S13), 2026-12-14 → 2027-06-13.
* **Gates:** M0 … M6 (section 10). A gate passes only when every exit criterion has evidence in the repo and the owner signs `00-program/gates/Mx.md`.
* **Workforce:** a swarm of AI agents does requirements, design, CAD, code, analysis, documentation and order drafting; a human (owner) approves design reviews, spends money, operates the printer/mill, assembles and measures. Section 12 defines the rules that make this safe.
* **Tracking:** every deliverable is a Plane work item; every unit is one repo folder and one Plane item whose state equals its lifecycle stage.

---

## 3. System architecture

### 3.1 Bench layout (top view, origin front-left, X → right, Y → back, mm)
Bench frame for all CAD (ADR-0018): this origin on the bench top (Z = 0, Z up; deck top Z = 186.2, FRM-BAS-R07).
Every unit's placement in this frame is in `00-program/layout/placements.yaml`; `tools/assemble_cell.py` builds the
whole cell from it (`docs/img/mcore-cell.png`).


```
Y=850 ┌──────────────────────────┬──────────────────┬────────────────────────────┐
      │ WET  spin-etch processor │ RCK plate C:     │                            │
      │  x 0–330, y 550–850      │ slot 3 + access. │  PRS  PRECISION STATION    │
      │  (own extraction, -ΔP;   │  x 441–615       │  x 620–1000, y 300–850     │
      │  arm-side wall x ≤ 285,  │  y 665–789       │  optical axis (790, 640)   │
Y=550 ├──≤ 400 high)┬────────────┴──────────────────┤  granite 300×300 + bridge  │
      │ CUR hotplate│                               │  coarse XY + fine stage    │
      │ soft bake + │          ( ARM )              │  microscope + tool dock    │
Y=435 │ cure x 0–260├──┐           ┐ base (480, 400)│                            │
Y=338 │ y 338–550   │  └RCK tool rack work radius    │                            │
Y=300 ├ (x 0–155)   │ x 155–395    │ ≤ 480 mm       ├────────────────────────────┤
      │             │ y 185–435    │                │ FDR  feeders + die trays   │
Y=185 │             └──────────────┘                │      + up-camera           │
Y=150 ├───────────────────┐   CTS spin coater       │  x 620–1000, y 0–300       │
      │ WIO cassette +    │   x 440–620, y 30–330   │                            │
      │ prealigner (front)│   hand-off (528, 140)   │                            │
Y=0   └───────────────────┴─────────────────────────┴────────────────────────────┘
       X=0                                                                 X=1000
       Front doors (operator loads cassette, feeders, chemicals at the front / wet side panel)
```
PRS optical axis, RCK zone and WET arm-side wall: v1.2 change log rows 17–19 (ICD-01 §1.3; before/after image
`00-program/requirements/img/cell_layout_arm_decisions_diff.png`). There is one hotplate, CUR-HOT, for soft bake and cure (row 31, ADR-0021); the CTS zone holds the spin coater only.
Rows 34–35: the RCK corner x < 260, y > 338 belongs to CUR (rack slots 4/5 moved) and the WET arm-side wall is at
x ≤ 285 with the hand-off at (195, 690) (`00-program/requirements/img/cell_catchup2_plan_diff.png`).
**Corner swap (ADR-0024, owner request 2026-12-17, [MCORE-257](https://plane.raybello.com/voltpak/browse/MCORE-257/)):** `WET-EXH` + `WET-BNC` (`x 670–1000, y 550–850`, hand-off `(805, 690)`, heading `11°`) and `CUR-HOT` (`x 740–1000, y 300–550`, hand-off `(860, 458)`, heading `75°`) move to the **right side** for direct right-wall room venting; `PRS` moves rigidly to **Top-Left** (`frames.PRS = [210, 650, 289.18]`, rotated `+90°`, hand-off heading `180°`, 0 drift on `ORD-018`); `ARM-RCK` slots 3 `(435, 675)`, 4 `(170, 385)`, 5 `(650, 450)` yaw `180°`; `CTS-SPN` stays on the front strip `(528, 140)` (ADR-0023). Full details in `ICD-01` §1.8 and `ADR-0024`.
WIO spans x 0–330 (assumed by FRM-BAS, PR #9). The two deck plates meet at a seam at **x = 500**
(FRM-BAS-R02); stations that straddle it bolt to both plates.
All station footprints bolt to the deck on the **M6 / 25 mm grid** (ICD-01). Under the deck: power,
controllers, vacuum pump, compressed-air inlet and filter (the compressor is off the cell, ADR-0017), waste bottles
(in the wet-side containment), PC.

### 3.2 Process flow (one wafer)
`WIO load → prealign → PRS fiducial scan (bare) → CTS coat → CUR soft bake → PRS scribe → WET Au/Cr etch, rinse, strip, spin-dry → PRS inspect + line-width metrology → PRS dispense epoxy → (per part: arm picks with nozzle tool from FDR → up-camera → dock in PRS → place) → CUR cure → PRS probe card test → WIO unload + report`
One hotplate (CUR-HOT, ADR-0021) does the soft bake and the cure; after each cure it purges (clean step) and cools to
the soft-bake setpoint before the next soft bake (CUR-HOT-R04, R09).

### 3.3 Control architecture
```
             Cell PC (N100-class mini PC, Ubuntu 24.04, Python 3.12)
   ┌─────────────── orchestrator (SW-ORC) ── REST/WebSocket ── operator UI (SW-UI)
   │       │             │              │              │             │
 USB-CDC  USB-CDC      USB-CDC        USB-CAN        USB3 ×3       USB-CDC
 G-code   G-code       JSON-lines     reBot SDK      cameras       JSON-lines
   │       │             │              │         (microscope,       │
 MCB-A   MCB-B         IOB            arm         up-cam,         TMB (SMU +
 fine    X, Y, θ       heaters, spin,              spare)          relay matrix)
 stage   (nozzle θ)    valves, vacuum,
 (3 ax)                feeders RS-485, doors, FFU, extraction
                 ▲ all motor/heater power gated by the hardware safety chain (ELC-PWR) ▲
```

---

## 4. System requirements

Verification: **T** test, **A** analysis, **I** inspection, **D** demonstration. "3σ" = over ≥ 30 samples.

| ID | Requirement | Target (MVP) | Stretch | Ver. |
|---|---|---|---|---|
| SYS-001 | Footprint of complete cell incl. enclosure | ≤ 850 × 1000 mm; height ≤ 1100 mm above bench | — | I |
| SYS-002 | Wafer format | 100 mm Si, 500–550 µm, SEMI flat | 6-inch via swap kit (v2) | I |
| SYS-003 | Patterning field / placement field | 50 × 50 mm centred / 28 × 50 mm, centre 11 mm off the wafer centre toward the nozzle side (D1) | full wafer (v1.1) | T |
| SYS-004 | Minimum trace / gap, guaranteed (yield ≥ 95 % of structures) | 20 / 20 µm | 10 / 10 µm | T |
| SYS-005 | Scribed gap width control | ±2 µm (3σ) about nominal | ±1 µm | T |
| SYS-006 | Layer-to-step registration (pattern → dispense/place/probe) | ≤ ±5 µm (3σ) | ±2 µm | T |
| SYS-007 | Placement accuracy, X/Y and θ | ±15 µm, ±0.5° (3σ) | ±8 µm, ±0.2° | T |
| SYS-008 | Probe contact on 150 × 150 µm DFT pads | 100 % first-touch contact over 100 touchdowns | 80 µm pads | T |
| SYS-009 | Electrical test capability | 0.1 Ω–10 MΩ ±1 %; isolation 10 MΩ–1 GΩ ±10 % (owner 2026-12-13); ±10 V, 1 nA–100 mA | ±1 % to 1 GΩ | T |
| SYS-010 | End-to-end cycle time for TV-1 | ≤ 8 h unattended | ≤ 4 h | D |
| SYS-011 | Unattended operation | load cassette → unload + report with zero touches | — | D |
| SYS-012 | Reliability | 10 consecutive TV-1 runs, ≥ 80 % net yield each, no aborts | 20 runs | D |
| SYS-013 | Thermal stability in precision zone | ≤ ±0.5 °C over 1 h; drift ≤ 1 µm / 10 min after 60 min warm-up. **Site condition** (the FFU supplies room air to the PRS): room temperature change ≤ ±0.5 °C/h during fine operations and no direct HVAC jet on the cell (`gtm/docs/site-requirements.md`; FRM-ENC Q6) | ±0.2 °C | T |
| SYS-014 | Vibration, tip-to-wafer, arm parked, FFU on | ≤ 0.1 µm RMS (camera-measured, 30 fps, 60 s) | 0.05 µm | T |
| SYS-015 | Cleanliness at precision and coat zones | ISO 14644 class 7 at rest (≤ 352 000 particles ≥ 0.5 µm / m³) | class 6 | T |
| SYS-016 | Safety | door interlocks stop motion and heaters < 100 ms; e-stop Cat 0 on motor power, except the arm: Cat 1 (controlled stop, then power off), front doors locked until the arm is parked; development mode (software-selected, hardware key switch, arm ≤ 250 mm/s, hold-to-run, logged, no WET PERMIT) lets the arm run with a front door open; chemistry only with extraction confirmed (owner decision 36, ADR-0019) | — | T |
| SYS-017 | Chemical containment | secondary containment ≥ 110 % of total liquid stored in the cell | — | I |
| SYS-018 | Power | single 100–240 VAC inlet, ≤ 1.5 kW peak (owner 2026-12-13; budget in ELC-PWR-R06, calc D3) | — | T |
| SYS-019 | Data | every run logs recipe version, all set-points, metrology images, probe results, to SQLite + PNG | — | I |
| SYS-020 | Fabrication route | every made part manufacturable on AD5M, Carvera Air, SendCutSend or JLCPCB (section 5) | — | I |
| SYS-021 | Modularity | each station mounts on the deck grid with ≤ 4 bolts, 1 power/data connector, 1 utility block; replaceable in ≤ 30 min | — | D |
| SYS-022 | MVP bill of materials cost (one cell, excl. labour and program consumables) | ≤ $12 000 | ≤ $9 000 | A |
| SYS-023 | Noise | ≤ 60 dBA at 1 m during processing | — | T |
| SYS-024 | Mass | complete cell incl. enclosure, empty bottles, ≤ 170 kg (owner decision 34, 2026-12-14, ADR-0017; was 130 kg); compressed air is supplied from outside the cell | — | I |

---

## 5. Fabrication routes and design rules (binding on every unit)

### 5.1 Allowed routes
| Route | Label | Envelope / limits | Use for | Do **not** use for |
|---|---|---|---|---|
| **Adventurer 5M** FDM | `fab:print-ad5m` | 220 × 220 × 220 mm; nozzle ≤ 280 °C; bed ~110 °C; PLA, PETG, TPU (ASA/ABS only with an enclosure); 0.25/0.4/0.6/0.8 mm nozzles | housings, brackets, feeders, cable management, cassette nests, jigs, fine stage MVP parts | anything in the metrology loop except the fine stage MVP; anything touching chemicals; anything > 60 °C (PETG) / 50 °C (PLA) |
| **Carvera Air** 3-axis mill | `fab:mill-carvera` | 300 × 200 × 130 mm work area (confirmed on the owner's machine), 200 W spindle, ≤ 13 000 rpm, 1/8" shank tools, runout < 0.01 mm | 6061/7075 precision parts: bridge, dock, chuck, flexure clamps, hotplates, paddle; HDPE/POM/PEEK chemical parts | parts larger than the envelope; deep pockets > 4× tool diameter; parts needing ±0.005 mm |
| **SendCutSend** | `fab:sendcutsend` | sheet parts; max ~1118 × 762 mm (44 × 30 in, verify per material); aluminium 5052/6061, stainless, steel, polycarbonate, acrylic; bending, tapping, countersink, anodise | deck plates, enclosure panels, sheet brackets, containment trays, guards | flexure blades (use COTS shim), precision datum faces (finish-mill instead) |
| **JLCPCB** | `fab:jlcpcb` | PCB/PCBA; also CNC metal, MJF nylon, SLA resin | all PCBs, probe card, complex 3D parts that fit no other route | — |
| **COTS** | `fab:cots` | — | arm, stages, granite, optics, cameras, bearings, balls, pins, magnets, PSU, extrusion, pumps, valves, chemicals | — |

**Exception (owner decision 22):** the raised PRS bridge columns (≈ 394 mm, longer than the Carvera's 300 mm axis)
are made by JLCPCB CNC or SendCutSend, whichever quotes cheaper; the part must still fit the chosen route's envelope in
`00-program/fab-routes.yaml`.

**Cost rule:** pick the cheapest route that meets the requirement; record the route, quoted price and lead
time in the unit's `02-design/bom.csv`. When a part could be printed or milled, print it unless it is in
the metrology loop, hot, or wetted.

### 5.2 Design rules
* **DR-01 Metrology loop:** tool tip → dock → bridge → granite → stages → chuck → wafer. Only metal, granite or ceramic, except the MVP fine stage. Keep it short and thermally symmetric.
* **DR-02 Kinematic interfaces:** every repeated interface (tool ↔ dock, tool ↔ rack, tool ↔ arm, cassette ↔ nest, station ↔ deck) is exactly constrained (3-ball/3-vee or 3-2-1 pin) with preload; no over-constraint.
* **DR-03 Arm capture:** every arm hand-off has passive lead-ins with capture range ≥ ±1.5 mm and ±2°.
* **DR-04 Wafer hand-off:** every wafer seat is ≤ 80 mm diameter so the fork end-effector (inner span 86 mm) can place and pick without lift pins (ICD-03).
* **DR-05 Chemicals:** wetted parts in PP, PVDF, PTFE, PEEK, HDPE or 316 SS only. No PLA/PETG/aluminium wetted.
* **DR-06 Heat:** printed parts ≥ 30 mm from any surface above 60 °C or on PEEK/ceramic standoffs.
* **DR-07 Printed precision:** printed holes printed 0.2 mm undersize and reamed; threads via heat-set inserts; mark datum faces.
* **DR-08 Milled parts:** design for 1/8" and 1/16" tools; internal radius ≥ 0.8 mm; two-sided parts need dowel-pin re-registration features.
* **DR-09 Fasteners:** metric only, M2–M6, A2 stainless or 12.9 black; no adhesives in serviceable joints.
* **DR-10 Electrical:** 24 V max on anything outside the power enclosure; all heaters have an independent hardware over-temperature cutoff.
* **DR-11 Light:** no light below 500 nm inside the cell during resist steps (amber LEDs only).
* **DR-12 Cables:** every moving cable in a drag chain or service loop rated ≥ 1 M cycles; arm cables clipped to the arm.

---

## 6. Stations

### 6.1 Precision station (PRS) — the main station
Folder `stations/precision-station/`. Footprint x 620–1000, y 300–850. Plane epic MCORE-1.

**Stack (bottom → top, ICD-08):** sorbothane feet → granite plate 12 × 12 × 2 in → CXY base plate → Y stage →
cross plate → X stage → top plate (milled) → fine stage → vacuum chuck → wafer. The chuck seat is at
≈ 227 mm and the wafer surface at **≈ 240 mm above the granite** (ICD-08 8.2, calc D6), so the bridge is
raised to a 260–310 mm clear height (owner decision 2026-12-13). **Above:** bridge (milled 6061) carrying
the microscope on a vertical face 40 mm behind the optical axis (coarse manual focus rail), the
kinematic tool dock and the amber coaxial illuminator.

**Tool geometry (critical):**
* *In-view tools* (scribe, probe card, dispense): body enters from the side below the objective; the last ≥ 5 mm of the stylus/needle/needle-tip is vertical and the working point lies within **0.3 mm of the optical axis** at the focal plane, so the process is watched live.
* *Offset tool* (nozzle): vertical, axis **22 mm** from the optical axis (objective radius + clearance). The stage moves features by the calibrated offset; hence the 28 × 50 mm placement field.
* After every docking, the orchestrator measures the tool working point in the camera (or, for the nozzle, by a test touch on a sacrificial target) to ≤ 1 µm.

<!-- unit:PRS-MFR -->
#### 6.1.1 PRS-MFR · Metrology frame (granite base + bridge) — MCORE-22
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-MFR-R01 | Granite surface plate | 12 × 12 × 2 in (304.8 × 304.8 × 50.8 mm), grade A (flatness ≤ 2.5 µm), black granite | I |
| PRS-MFR-R02 | Isolation | 4 sorbothane (or equivalent) feet, natural frequency 8–15 Hz with full load | T |
| PRS-MFR-R03 | Bridge | 6061 uprights + beam; beam and other bridge parts milled on the Carvera (each fits 300 × 200 × 130); the ≈ 394 mm columns made by JLCPCB CNC or SendCutSend, whichever quotes cheaper (owner decision 22), clear span ≥ 160 mm, clear height under the beam adjustable 260–310 mm above granite (≥ wafer surface + 30 mm, ICD-08); microscope face and dock face per ICD-08 | I |
| PRS-MFR-R04 | Bridge stiffness | ≤ 0.2 µm deflection at the tool tip for 0.5 N vertical tip load (FEA + test) | A, T |
| PRS-MFR-R05 | Attachment | bridge to granite via M6 inserts epoxied in diamond-drilled holes + 2 dowels; repeatable re-mount ≤ 10 µm | T |
| PRS-MFR-R06 | Thermal | loop symmetric about the optical axis; computed tip-to-wafer drift ≤ 1 µm / °C laterally | A |
| PRS-MFR-R07 | Deck interface | 3-point kinematic mount on the deck (ICD-01), total mass ≤ 30 kg (owner decision 23; ≈ 26.7 kg estimated with the raised bridge, calc D7) | I |
| PRS-MFR-R08 | Modularity | stage adapter pattern accepts both 50 mm and 100 mm stroke stages of the same family (v1.1) without re-machining the granite | I |
<!-- /unit:PRS-MFR -->

<!-- unit:PRS-CXY -->
#### 6.1.2 PRS-CXY · Coarse XY stage — MCORE-23
Two **50 mm linear stage actuators** (square linear slide rail + **ballscrew 0601, 1 mm lead**, rated
≥ 4.9 kg, NEMA 11 / 28 mm stepper; T6×1 lead-screw variants are not accepted — owner decision 2026-12-13),
stacked at 90°. Each axis gets a **linear magnet-array encoder**: a strip of Ø3 × 5 mm N52 magnets with
alternating polarity at 3 mm pitch (period 6 mm) read tangentially by an MT6835 — the same
magnetic-gearing principle as the fine stage, laid flat. ~100 000 usable counts per period → ~60 nm
resolution; calibrated against a 50 mm glass stage micrometer with 0.1 mm divisions and a ≤ ±1 µm
certificate (owner decision 2026-12-13). Interfaces to the granite and the fine stage: ICD-08.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-CXY-R01 | Travel | ≥ 50 mm each axis (+ 3 mm over-travel to hard stops) | T |
| PRS-CXY-R02 | On receipt: verify screw lead, backlash, straightness | record lead (expected 1 mm, ballscrew 0601), straightness ≤ 10 µm / 50 mm, pitch/yaw ≤ 50 µrad | T |
| PRS-CXY-R03 | Load | moving load on each carriage ≤ 50 % of rated stage load; stages rated ≥ 4.9 kg, so ≤ 2.45 kg (calc D8) | A |
| PRS-CXY-R04 | Closed-loop repeatability (bidirectional) | ≤ 5 µm (3σ) over 100 moves anywhere in travel | T |
| PRS-CXY-R05 | Accuracy after encoder calibration | ≤ ±3 µm over 50 mm | T |
| PRS-CXY-R06 | Speed / settle | 10 mm/s moves; settle to ±2 µm in ≤ 300 ms | T |
| PRS-CXY-R07 | Encoder strip | milled 6061 holder, magnets bonded with polarity jig; sensor gap set by shim, 1.0 ± 0.1 mm (tune) | I |
| PRS-CXY-R08 | Homing | index by hard stop + encoder; home repeatability ≤ 2 µm | T |
| PRS-CXY-R09 | Cable | sensor and motor cables in a drag chain; no cable force on the fine stage | I |
| PRS-CXY-R10 | Upgrade path | 100 mm stroke stages of the same family fit the same adapter pattern (v1.1) | I |
<!-- /unit:PRS-CXY -->

<!-- unit:PRS-FST -->
#### 6.1.3 PRS-FST · Fine stage (Open Micro-Manipulator v4, upgraded) — MCORE-24
Source: https://github.com/0x23/MicroManipulatorStepper (v4 hardware, RP2350 controller, MT6835 arc
magnet encoders, TB6612 drivers, ball-joint delta kinematics). It carries the chuck, inverted relative to
the microscope demo in the video (the sample on the end effector moving under a fixed objective).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-FST-R01 | Workspace | ≥ ±3 mm X/Y, ≥ 6 mm Z (verify in v4 CAD; Z covers focus + tool touchdown + 3 mm retract) | T |
| PRS-FST-R02 | Resolution | 50 nm steps resolved by sub-pixel tracking | T |
| PRS-FST-R03 | Repeatability (bidirectional, camera-closed) | ≤ 0.5 µm (3σ); open-loop ≤ 2 µm | T |
| PRS-FST-R04 | Payload | chuck + wafer + vacuum fitting ≤ 150 g; position error under payload ≤ 0.2 µm vs. unloaded after calibration | T |
| PRS-FST-R05 | Stiffness under tool load | lateral deflection ≤ 0.2 µm and vertical ≤ 0.5 µm at 100 mN tip load | T |
| PRS-FST-R06 | Thermal | after 60 min warm-up, drift ≤ 1 µm / 10 min (with enclosure stable) | T |
| PRS-FST-R07 | MVP build | v4 parts printed in PETG (not PLA), v4 ball joints and polyurethane preload bands | I |
| PRS-FST-R08 | v1.0 build | base and rotor arms milled 6061 on Carvera; ceramic (Si₃N₄) motor bearings; printed parts only where not in loop | I |
| PRS-FST-R09 | Vacuum | chuck vacuum line routed through a low-stiffness spiral (≤ 0.05 N/mm) | T |
| PRS-FST-R10 | Interface | top plate with a 3-ball kinematic seat for the chuck; bottom plate bolts and dowels to the coarse XY top plate; both per ICD-08 | I |
<!-- /unit:PRS-FST -->

<!-- unit:PRS-CHK -->
#### 6.1.4 PRS-CHK · Vacuum chuck and wafer nest — MCORE-25
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-CHK-R01 | Seat | Ø 80 mm vacuum seat (DR-04), concentric grooves, flatness ≤ 5 µm, lapped | T |
| PRS-CHK-R02 | Mass | ≤ 90 g including fitting (pocketed 6061) | I |
| PRS-CHK-R03 | Locating | wafer edge located by fixed PEEK locators outside the paddle footprint (ICD-03); placement capture ±1.5 mm; flat orientation from the prealigner chain (ICD-03, ±0.5° at PRS) (owner decision 27, ADR-0016) | T |
| PRS-CHK-R04 | Hold-down | ≥ 60 kPa vacuum; vacuum-present sensor; wafer does not slip under 200 mN lateral tool load | T |
| PRS-CHK-R05 | Fiducials | 2 reference fiducials engraved/scribed on the chuck seat face within the coarse-stage reach, for stage-to-camera calibration (owner decision 28) | I |
| PRS-CHK-R06 | Swap | kinematic seat per ICD-08: 3 balls on the fine stage, 3 dowel-pin-pair vees + magnetic preload on the chuck; re-seat repeat ≤ 5 µm; 6-inch chuck variant possible (v2) | T |
<!-- /unit:PRS-CHK -->

<!-- unit:PRS-OPT -->
#### 6.1.5 PRS-OPT · Microscope, camera and illumination — MCORE-26
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-OPT-R01 | Objective | infinity-corrected Plan Apo 10×, NA ≥ 0.28, WD ≥ 33 mm (Mitutoyo-compatible M26 thread) | I |
| PRS-OPT-R02 | Tube lens / camera | 200 mm tube lens; global-shutter USB3 mono camera, ≥ 5 MP, 3.45 µm pixels (→ 0.345 µm/px, FOV ≈ 0.85 × 0.7 mm), ≥ 30 fps | I |
| PRS-OPT-R03 | Resolution | resolves USAF 1951 group 8 element 6 (2.19 µm period) with ≥ 30 % contrast; group 9 element 4 (1.38 µm period) visible | T |
| PRS-OPT-R04 | Illumination | coaxial in-line illuminator, 590 nm amber LED, constant-current, PWM-free (DR-11) | I |
| PRS-OPT-R05 | Focus | manual coarse rail ≥ 25 mm on the bridge + fine Z autofocus via fine stage; autofocus repeat ≤ 1 µm | T |
| PRS-OPT-R06 | Calibration | pixel scale and camera-to-stage rotation calibrated to ≤ 0.05 % and ≤ 0.05 mrad | T |
| PRS-OPT-R07 | Tracking noise | static fiducial position noise ≤ 20 nm RMS (sub-pixel) | T |
| PRS-OPT-R08 | Clearance | objective front ≥ 25 mm above wafer leaves room for tool bodies and the arm paddle (2 mm + wafer + 5 mm) | I |
<!-- /unit:PRS-OPT -->

<!-- unit:PRS-DCK -->
#### 6.1.6 PRS-DCK · Kinematic tool dock — MCORE-27
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-DCK-R01 | Coupling | Maxwell 3-vee: 6 hardened Ø4 mm dowel pins pressed in milled 6061 (vees at 120°), mating Ø6 mm Si₃N₄ or 52100 balls on each tool | I |
| PRS-DCK-R02 | Repeatability | tool working point re-seats within ≤ 1 µm (3σ) over 100 swaps (camera-measured) | T |
| PRS-DCK-R03 | Preload | N52 magnets ≥ 3 × (tool weight + max process force); release force ≤ 25 N for the arm | T |
| PRS-DCK-R04 | Electrical | 12-pin spring-pin tool connector (≥ 100 k cycles) carrying tool power and signals, plus a separate 20-pin probe connector for the probe card (owner decision 2026-12-13); both mate after kinematic seating (float) | T |
| PRS-DCK-R05 | Presence | Hall sensor detects seated vs. not seated; mis-seat > 50 µm detected | T |
| PRS-DCK-R06 | Capture | lead-in (posts on the standard 56 × 56 mm tool ball plate, ICD-02 §2.1) gives ±1.5 mm, ±2° capture for the arm (DR-03) | T |
| PRS-DCK-R07 | Standard | one dock geometry for all 4 tools (ICD-02); tools ≤ 250 g | I |
<!-- /unit:PRS-DCK -->

<!-- unit:PRS-T1S -->
#### 6.1.7 PRS-T1S · Scribe tool — MCORE-28
Diamond conical stylus (90°, tip radius 2–5 µm) on a parallel-blade flexure. Deflection is read by a
3D Hall sensor (TMAG5273 class) facing a magnet on the moving block → force = k·δ. The fine stage Z
closes the force loop (firmware FW-MOT). The tool only needs to cut **resist** (1.2–1.5 µm S1813-class)
cleanly down to the metal; the etch does the rest.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T1S-R01 | Force range / resolution | 1–100 mN / ≤ 0.1 mN (±10 % regulation at the 1.7 mN resist-cut force, PR #1 C5) | T |
| PRS-T1S-R02 | Force regulation while scribing at 0.5–5 mm/s | ±10 % of set-point | T |
| PRS-T1S-R03 | Flexure | stiffness 50–200 N/m vertical; lateral stiffness ≥ 50 × vertical; blades COTS 0.1 mm 301 SS shim clamped in milled blocks | A, T |
| PRS-T1S-R04 | Geometry | last 5 mm of stylus vertical; tip within 0.3 mm of optical axis; body clear of the objective | I |
| PRS-T1S-R05 | Line quality | resist fully cleared to metal over 100 % of a 1 m test path; edge roughness ≤ 1 µm RMS | T |
| PRS-T1S-R06 | Line width | 3–8 µm at nominal force (characterised vs. force in PRC-RCP) | T |
| PRS-T1S-R07 | Tip life | ≥ 50 m of scribing before width grows > 20 %; tip swap ≤ 5 min with re-calibration | T |
| PRS-T1S-R08 | Overload | mechanical stop protects the tip at 300 mN | T |
| PRS-T1S-R09 | Mass | ≤ 120 g | I |
<!-- /unit:PRS-T1S -->

<!-- unit:PRS-T2P -->
#### 6.1.8 PRS-T2P · Probe tool (probe card) — MCORE-29
Because the tool is fixed and the wafer moves, independent "flying" probes are not possible. Every
design therefore routes its nets to a **standard DFT pad array** (ICD-05: 2 × 8 pads, 300 µm pitch,
150 × 150 µm), and the probe tool carries a matching **16-needle cantilever probe card** (JLCPCB PCB,
tungsten needles Ø 0.25 mm tapered to ≤ 10 µm tip). A single extra roaming needle is optional (v1.1).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T2P-R01 | Needles | 16 needles, 2 × 8 at 300 µm pitch, tip radius ≤ 10 µm | I |
| PRS-T2P-R02 | Planarity / alignment | all tips within ±10 µm Z and ±10 µm XY of nominal | T |
| PRS-T2P-R03 | Contact | 50 µm over-travel gives < 1 Ω contact on Au over 100 touchdowns, 100 % first-touch | T |
| PRS-T2P-R04 | Wiring | 16 needle lines + 2 guard lines through the dock's separate 20-pin probe connector (ICD-02) to the TMB relay matrix; guard on 2 lines for ≥ 1 GΩ tests | T |
| PRS-T2P-R05 | Visibility | needle tips within the microscope FOV edge for alignment (card at 10–15° tilt) | I |
| PRS-T2P-R06 | Wear | ≥ 5 000 touchdowns before re-tipping | T |
<!-- /unit:PRS-T2P -->

<!-- unit:PRS-T3D -->
#### 6.1.9 PRS-T3D · Dispense tool — MCORE-30
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T3D-R01 | Method | time-pressure dispensing, 3 cc syringe, 30–34 G blunt needle, 0–4 bar regulated, suck-back vacuum | I |
| PRS-T3D-R02 | Dot size | Ø 100–300 µm silver-epoxy dots; volume CV ≤ 10 % | T |
| PRS-T3D-R03 | Position | dot centre within ±10 µm of target (needle in view) | T |
| PRS-T3D-R04 | Pot life handling | syringe swap ≤ 3 min; purge-to-waste station on the tool rack | D |
| PRS-T3D-R05 | Utilities | air and vacuum via the dock utility port (2 push-in ports) | I |
<!-- /unit:PRS-T3D -->

<!-- unit:PRS-T4N -->
#### 6.1.10 PRS-T4N · Placement nozzle tool — MCORE-31
The arm picks with this tool (via the tool changer), shows the part to the up-camera, then sets the whole
tool into the PRS dock and releases it. The stage brings the pad site under the nozzle (22 mm offset)
and the fine stage lifts the wafer into the part.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T4N-R01 | Nozzle | Juki-compatible nozzles (503/504/505 class) on a hollow-shaft NEMA 8 stepper; MT6835 on the shaft | I |
| PRS-T4N-R02 | θ | ±180°, resolution ≤ 0.01°, accuracy ±0.05° | T |
| PRS-T4N-R03 | Compliance / sense | 3–5 mm Z spring compliance with Hall-sensed contact; placement force 0.1–1.0 N | T |
| PRS-T4N-R04 | Vacuum | vacuum and blow-off via utility port; vacuum sensor confirms pick and release within 50 ms | T |
| PRS-T4N-R05 | Interfaces | both the arm tool-changer plate (ICD-04) and the PRS dock balls (ICD-02) on one body; ≤ 250 g | I |
| PRS-T4N-R06 | Offset calibration | nozzle axis to optical axis measured to ≤ 2 µm after each docking (test touch on target) | T |
| PRS-T4N-R07 | Offset | nozzle axis 22.0 ± 0.5 mm from the optical axis (sets the SYS-003 placement field; ICD-02, ICD-08) | I |
<!-- /unit:PRS-T4N -->

### 6.2 Arm station (ARM)
Folder `stations/arm-station/`. Plane epic MCORE-2. reBot **B601-DM** (6 DOF + gripper, 1.5 kg payload,
767 mm reach, ±0.2 mm repeatability, 24 V, Python SDK / ROS 2). Chosen over the B601-RS because it runs
on the cell's 24 V bus and its repeatability is enough with DR-03 lead-ins.

<!-- unit:ARM-INT -->
#### 6.2.1 ARM-INT · Arm integration — MCORE-32
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ARM-INT-R01 | Mount | milled riser at (480, 400) on the deck grid; base stiffness so arm motion causes ≤ 0.05 µm RMS at the PRS (verify) | T |
| ARM-INT-R02 | Workspace limits | joint and Cartesian soft limits keep every link ≥ 30 mm inside the enclosure walls and ≥ 20 mm above station tops except at taught approach corridors | T |
| ARM-INT-R03 | Speeds | ≤ 250 mm/s in free space, ≤ 20 mm/s in approach corridors; acceleration limits set so a 100 mm wafer (≈ 10 g) never slips on the paddle | T |
| ARM-INT-R04 | Poses | every station has a taught approach, hand-off and retreat pose, stored in `config/poses.yaml`, re-teachable in ≤ 10 min | D |
| ARM-INT-R05 | Collision | current-based collision detection stops the arm in ≤ 50 ms; arm power is in the safety chain | T |
| ARM-INT-R06 | Precision interlock | arm parked and torque-held (or brakes) during PRS fine operations | T |
| ARM-INT-R07 | Driver | Python driver exposing move_to_pose, pick/place primitives, state, faults for SW-ORC | T |
| ARM-INT-R08 | Payload | heaviest tool + changer ≤ 0.6 kg (40 % of rated) | A |
<!-- /unit:ARM-INT -->

<!-- unit:ARM-ATC -->
#### 6.2.2 ARM-ATC · Automatic tool changer — MCORE-33
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ARM-ATC-R01 | Coupling | 3 locating pins + bayonet latch driven by a small servo; holds 0.6 kg at 2 g with safety factor 3 | T |
| ARM-ATC-R02 | Repeatability | tool-to-flange ≤ 0.05 mm | T |
| ARM-ATC-R03 | Pass-through | 12 spring pins (θ motor, θ encoder, contact sensor, vacuum sensor, ID; owner decision 2026-12-13) + 2 pneumatic ports (vacuum, air) | T |
| ARM-ATC-R04 | Tool ID | 1-wire EEPROM or resistor ID in each tool plate | T |
| ARM-ATC-R05 | Fail-safe | latch holds the tool on loss of power | T |
| ARM-ATC-R06 | Cycle life | ≥ 20 000 couple/decouple cycles | A |
| ARM-ATC-R07 | Envelope | master ≤ Ø60 mm over its bottom 40 mm (PRS dock corridor, ICD-02 §2.9, ICD-04 §4.3) | I |
<!-- /unit:ARM-ATC -->

<!-- unit:ARM-WEE -->
#### 6.2.3 ARM-WEE · Wafer end effector — MCORE-34
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ARM-WEE-R01 | Form | fork paddle, milled from 4 mm 6061 (Carvera), ≤ 3 mm thick at the tines, inner span 86 mm (DR-04) | I |
| ARM-WEE-R02 | Contact | 3 PEEK vacuum pads within the 3 mm edge exclusion; no other contact | I |
| ARM-WEE-R03 | Retention | vacuum ≥ 50 kPa; holds wafer at 1 g lateral with factor 3; vacuum loss detected ≤ 50 ms | T |
| ARM-WEE-R04 | Cleanliness | no particles added > 10 per wafer ≥ 1 µm (inspection under microscope) | T |
| ARM-WEE-R05 | Flatness | tine sag ≤ 0.3 mm loaded | T |
<!-- /unit:ARM-WEE -->

<!-- unit:ARM-RCK -->
#### 6.2.4 ARM-RCK · Tool rack — MCORE-35
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ARM-RCK-R01 | Slots | 5 slots: scribe, probe, dispense, nozzle, wafer fork (owner decision 2026-12-14: the spare tool is removed, [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)); each a kinematic cradle with presence sensor | T |
| ARM-RCK-R02 | Extras | dispense purge cup, nozzle cleaning brush, scribe tip inspection target | D |
| ARM-RCK-R03 | Build | SendCutSend base + printed cradles with steel vee inserts | I |
| ARM-RCK-R04 | Position | in the RCK zone x 155–395, y 185–435 **less the corner x < 260, y > 338** (CUR-HOT) (ICD-01 §1.3): 5 cradles at ≥ 80 mm pitch, ≤ 120 mm high, tool-plate tops at deck z 200; slot plate centres (195, 305), (275, 305), (355, 305), (355, 225), (275, 225) (v1.2 row 34; slot 6 dropped with the spare tool, [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)) | I |
<!-- /unit:ARM-RCK -->

### 6.3 Wafer I/O station (WIO)
Folder `stations/wafer-io-station/`. Plane epic MCORE-3.

<!-- unit:WIO-CAS -->
#### 6.3.1 WIO-CAS · Cassette load port — MCORE-36
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WIO-CAS-R01 | Cassette | standard 4-inch PP cassette, 25 slots (use 5 in MVP), horizontal wafers | I |
| WIO-CAS-R02 | Nest | printed kinematic nest (3-2-1), cassette seated detection | T |
| WIO-CAS-R03 | Mapping | slot mapping by reflective sensor swept by the arm; detects empty, present, cross-slotted | T |
| WIO-CAS-R04 | Access | loaded through the front door without reaching past the arm envelope | I |
| WIO-CAS-R05 | Arm clearance | the arm's pick/place path at the cassette, including a **110 mm** seat-sized retreat (or the seats raised by 20 mm), keeps ≥ 20 mm from every other station (the CUR-HOT lid: 23.1 mm), checked along the whole path (ICD-03 §3.4; v1.2 row 37) | A |
<!-- /unit:WIO-CAS -->

<!-- unit:WIO-PAL -->
#### 6.3.2 WIO-PAL · Prealigner — MCORE-37
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WIO-PAL-R01 | Spindle | Ø 60 mm vacuum chuck on NEMA 17 + MT6835 | I |
| WIO-PAL-R02 | Edge sensing | linear CCD (TSL1401 class) or through-beam sensor reads the edge over 360° | T |
| WIO-PAL-R03 | Output | centre offset ±0.1 mm, flat angle ±0.2°; wafer rotated flat-to-reference before pick | T |
| WIO-PAL-R04 | Cycle time | ≤ 20 s | T |
| WIO-PAL-R05 | Arm clearance | the arm's pick/place path at the prealigner, including a **90 mm** seat-sized retreat, keeps ≥ 20 mm from every other station (the CUR-HOT lid: 28.0 mm), checked along the whole path (ICD-03 §3.4; v1.2 row 37) | A |
<!-- /unit:WIO-PAL -->

### 6.4 Coat station (CTS)
Folder `stations/coat-station/`. Plane epic MCORE-4.

<!-- unit:CTS-SPN -->
#### 6.4.1 CTS-SPN · Spin coater — MCORE-38
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| CTS-SPN-R01 | Speed | 300–6000 rpm, ±1 % regulation, ramps to 3000 rpm/s, programmable multi-step | T |
| CTS-SPN-R02 | Chuck | Ø 60 mm vacuum chuck (DR-04), runout ≤ 0.05 mm, vacuum interlock (no spin without vacuum) | T |
| CTS-SPN-R03 | Bowl | PP bowl with drain and exhaust port; lid interlocked; no splash outside bowl | T |
| CTS-SPN-R04 | Dispense | resist by pneumatic syringe valve onto wafer centre, 1–3 ml ±5 %; EBR solvent (PGMEA-based edge-bead remover, ICD-07 V10; counts toward the SAF-HAZ-R05 1 L solvent limit) nozzle at edge | T |
| CTS-SPN-R05 | Uniformity | S1813-class film 1.3 µm ±3 % across Ø 70 mm | T |
| CTS-SPN-R06 | Motor | sensored BLDC + ESC with tach feedback to IOB | I |
<!-- /unit:CTS-SPN -->

#### 6.4.2 CTS-HOT · Soft-bake hotplate — MCORE-39 · **DELETED** (owner decision 38, ADR-0021)
The soft bake runs on CUR-HOT (6.6.1); there is no CTS hotplate unit. The IDs stay reserved and are not reused.
| ID | Requirement | Now |
|---|---|---|
| CTS-HOT-R01 | DELETED (plate 150 × 150 × 12, 3 proximity pins) | CUR-HOT-R01 |
| CTS-HOT-R02 | DELETED (range, ±0.5 °C stability, ±1 °C uniformity) | CUR-HOT-R05 |
| CTS-HOT-R03 | DELETED (2 × 24 V cartridge heaters ≤ 250 W, PT100, independent cutoff) | CUR-HOT-R06 (cutoff 215 °C, CUR-HOT-R01) |
| CTS-HOT-R04 | DELETED (25 → 115 °C ≤ 8 min) | CUR-HOT-R07 |
| CTS-HOT-R05 | DELETED (printed housing ≤ 50 °C outer surface) | CUR-HOT-R08 |

### 6.5 Wet station (WET) — single-wafer spin processor
Folder `stations/wet-station/`. Plane epic MCORE-5. **Design decision (ADR-0003):** instead of dipping
tanks the wet steps are done as **puddle + spray on a spinning wafer** (industry single-wafer
processing). It needs millilitres of chemistry per wafer, keeps the arm out of liquids and reuses the
spin coater design in chemical-resistant materials.

<!-- unit:WET-BNC -->
#### 6.5.1 WET-BNC · Spin-etch processor — MCORE-40
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WET-BNC-R01 | Chemistries | Au etch (KI/I₂, e.g. Transene TFA), Cr etch (ceric ammonium nitrate), resist strip (acetone then IPA), DI water | I |
| WET-BNC-R02 | Delivery | 4 dispense lines from sealed bottles via chemical-resistant solenoid valves + pressure-pot (N₂/air ≤ 0.5 bar); puddle volume 3–5 ml ±10 % | T |
| WET-BNC-R03 | Spin | 0–3000 rpm, PP/PTFE chuck Ø 60 mm, PVDF/PP bowl; drain diverter routes each chemistry to its waste bottle | T |
| WET-BNC-R04 | Rinse / dry | DI spray rinse to ≥ 1 MΩ·cm effluent (conductivity cell in drain), N₂/air knife spin-dry | T |
| WET-BNC-R05 | Etch control | etch-end detected by camera reflectance (Au → Cr colour change) or timed ±5 % | T |
| WET-BNC-R06 | Materials | all wetted parts per DR-05 | I |
| WET-BNC-R07 | Interlocks | no dispense unless lid closed, extraction airflow proven (hardware WET PERMIT, ELC-PWR-R03), leak sensor dry, waste bottle not full; after airflow loss, ≥ 30 s purge before spin motor or dispense re-enable (calc D5) | T |
| WET-BNC-R08 | Ignition sources | spin motor and ESC outside the bowl/exhaust vapour space or in a sealed housing; no heater in the wet sub-enclosure (a closed 5 ml acetone puddle exceeds the LEL, PR #1 C10) | I |
| WET-BNC-R09 | WET-EXH interfaces | bowl outer Ø ≤ 157 mm centred on the arm hand-off **(195, 690)**; bowl exhaust Ø50 hose to the WET-EXH plenum port at (118, 690, deck + 120), ≤ 30 m³/h (plenum suction ≈ 20–50 Pa); supply bottles (oxidiser, iodide, acetone, IPA, 250 ml each) in the under-deck cabinet drawers with their waste bottles, low-form ≤ 95 mm tall, keyed and colour-coded caps, one drain line per stream through the pass-through (150, 575); nothing powered inside the sub-enclosure except sealed ≤ 24 V sensors (WET-EXH-R10); DI supply and rinse waste outside the cell (WET-EXH-R17) (v1.2 row 47) | I |
<!-- /unit:WET-BNC -->

<!-- unit:WET-EXH -->
#### 6.5.2 WET-EXH · Extraction and containment — MCORE-41
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WET-EXH-R01 | Sub-enclosure | wet zone enclosed, kept ≥ 5 Pa below the cell; face velocity ≥ 0.4 m/s at the access opening | T |
| WET-EXH-R02 | Extraction (site interface, ADR-0022) | the buyer's extraction fan or house exhaust delivers ≥ 148 m³/h with ≥ 95 Pa suction at the cell outlet flange (Ø110, downstream of the airflow-switch orifice) plus its own duct losses; motor brushless or induction (no brushes), sealed ≥ IP54 (prototype IP44 accepted by the owner), at the discharge end; wetted parts resistant to acetone, IPA, PGMEA and iodine/NOx traces; metal duct parts bonded to PE; Ø 100 mm duct to outdoors. Airflow switch in the hardware safety chain (WET PERMIT), 30 s purge and LEL limits stay in the cell (ICD-07 §7.1). Was: "inline fan ≥ 120 m³/h, brushless with the motor outside the vapour stream" (owner decision 40) | T, A |
| WET-EXH-R03 | Containment | PP or welded-PP tray ≥ 110 % of all liquid stored in the cell; 2 leak sensors | I, T |
| WET-EXH-R04 | Waste | segregated waste bottles (iodide etch, Cr etch, solvent), level sensing, labelled per SDS | I |
| WET-EXH-R05 | Make-up air | the wet sub-enclosure draws its make-up air from the room through its own filtered grille on the wet side panel, not from the HEPA FFU (owner decision 2026-12-13); grille sized for ≥ the extraction flow | T |
| WET-EXH-R06 | Vapour | with extraction running, solvent vapour in the exhaust ≤ 25 % LEL at the worst-case evaporation rate (acetone 18.6 % LEL, PR #4 calc §3) | A, T |
| WET-EXH-R07 | Arm-side wall | the sub-enclosure wall facing the arm at **x ≤ 285** (was x ≤ 300, tightened, v1.2 row 35) and ≤ 400 mm above the deck for y 550–850, with the arm access opening in it; the shutter mechanism within x 285–304, ≤ 312 mm above the deck; arm ≥ 20 mm from both along the CTS-SPN hand-off path (ICD-01 §1.3, ICD-10 §10.5) | I, A |
<!-- /unit:WET-EXH -->

### 6.6 Cure station (CUR)
Folder `stations/cure-station/`. Plane epic MCORE-6. The cell's only hotplate: resist soft bake and epoxy cure
(owner decision 38, ADR-0021).

<!-- unit:CUR-HOT -->
#### 6.6.1 CUR-HOT · Hotplate (soft bake + cure) — MCORE-42
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| CUR-HOT-R01 | Design | the cell's one hotplate for resist soft bake and epoxy cure (ADR-0021): milled 6061, 150 × 150 × 12 mm, 3 proximity pins (0.1 mm gap) inside Ø 80 mm (DR-04; was CTS-HOT-R01); rated to 200 °C, 215 °C hardware cutoff (≥ 100 °C below the lowest auto-ignition temperature in the cell, SAF-HAZ-R10) | I |
| CUR-HOT-R02 | Profiles | ramp/soak/cool profiles, ±2 °C tracking; default H20E cure 150 °C / 10 min; default S1813 soft bake 115 °C / 60 s (ADR-0009) | T |
| CUR-HOT-R03 | Atmosphere | lidded, optional N₂ purge port; lid raised or purge on during a soft bake (ADR-0021 H7) | I |
| CUR-HOT-R04 | Cool-down | ≤ 60 °C before arm pick (fan-assisted) in ≤ 10 min; cure (150 °C) → soft-bake setpoint (115 °C, settled ±0.5 °C) in ≤ 5 min (ADR-0021 H3) | T |
| CUR-HOT-R05 | Range / stability | ambient + 10 → 200 °C; ±0.5 °C stability; ±1 °C uniformity across Ø 100 mm at 115 °C (was CTS-HOT-R02) | T |
| CUR-HOT-R06 | Heaters | 2 × 24 V cartridge heaters (≤ 250 W total), PT100 feedback, independent hardware cutoff per R01 (was CTS-HOT-R03) | T |
| CUR-HOT-R07 | Heat-up | 25 → 115 °C ≤ 8 min (was CTS-HOT-R04; ADR-0021 H4: 4.7 min without losses) | T |
| CUR-HOT-R08 | Insulation | housing outer surface ≤ 50 °C with the plate at 200 °C (DR-06; was CTS-HOT-R05; "printed" dropped 2026-12-14, CUR-HOT design review Q7, target unchanged) | T |
| CUR-HOT-R09 | Clean step | resist and epoxy share the plate: after every cure, ≥ 2 min at ≥ 150 °C with the lid raised and purge on before cooling for a soft bake; pins and lid underside wiped with IPA at every cassette change (SOP); no wafer contact except the 3 pins (ADR-0021) | I, D |
<!-- /unit:CUR-HOT -->

### 6.7 Feeder station (FDR)
Folder `stations/feeder-station/`. Plane epic MCORE-7.

<!-- unit:FDR-TAP -->
#### 6.7.1 FDR-TAP · Tape feeders — MCORE-43
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FDR-TAP-R01 | Lanes | 4 × 8 mm + 2 × 12 mm (SOIC-8) motorised feeders on a common printed rail | I |
| FDR-TAP-R02 | Indexing | pocket position repeat ±0.1 mm; cover-tape peel; optical sprocket sense | T |
| FDR-TAP-R03 | Bus | RS-485 multi-drop to IOB; feeder ID and part count | T |
| FDR-TAP-R04 | Build | printed body + N20 gear motor + small PCB (JLCPCB) | I |
<!-- /unit:FDR-TAP -->

<!-- unit:FDR-TRY -->
#### 6.7.2 FDR-TRY · Die / waffle tray holder — MCORE-44
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FDR-TRY-R01 | Holds | 2 × 2-inch waffle packs + 1 Gel-Pak, located ±0.1 mm | I |
| FDR-TRY-R02 | Fiducials | 2 fiducials for up-camera/arm registration | I |
<!-- /unit:FDR-TRY -->

<!-- unit:FDR-UPC -->
#### 6.7.3 FDR-UPC · Up-looking camera — MCORE-45
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FDR-UPC-R01 | Imaging | global-shutter mono ≥ 1.6 MP, ≤ 5 µm/px object side, FOV ≥ 5 × 4 mm, telecentric or fixed-focus lens | I |
| FDR-UPC-R02 | Light | ring + side light, amber/red | I |
| FDR-UPC-R03 | Measurement | part pose relative to nozzle axis ±3 µm, ±0.05° (3σ) | T |
| FDR-UPC-R04 | Cleanliness | cover glass, replaceable | I |
<!-- /unit:FDR-UPC -->

---

## 7. Platform

### 7.1 Frame and enclosure (FRM)
Folder `platform/frame-enclosure/`. Plane epic MCORE-8.

<!-- unit:FRM-BAS -->
#### 7.1.1 FRM-BAS · Base and frame — MCORE-46
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-BAS-R01 | Footprint | 850 × 1000 mm outer, 2020 slot-6 extrusion perimeter + cross members every ≤ 250 mm | I |
| FRM-BAS-R02 | Deck | 2 × 6.35 mm 6061 plates 500 × 850 mm (SendCutSend; within sheet limits), M6 tapped (or clearance + captive nut) on a 25 mm grid, datum corner | I |
| FRM-BAS-R03 | Flatness | deck flat to ≤ 0.3 mm after levelling (shims) | T |
| FRM-BAS-R04 | Feet | 12 shimmed metal feet through-bolted to the metal top, rated for the SYS-024 cell mass (≤ 170 kg) with factor ≥ 2 | I |
| FRM-BAS-R05 | Under-deck | 120 mm service space: DIN rail, PC, vacuum pump, air inlet and filter (compressor off the cell, ADR-0017), PSUs, waste bottles in containment | I |
| FRM-BAS-R06 | Arm pedestal | tied into the extrusion frame directly below the arm | I |
<!-- /unit:FRM-BAS -->

<!-- unit:FRM-ENC -->
#### 7.1.2 FRM-ENC · Enclosure, doors, interlocks, fan filter — MCORE-47
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-ENC-R01 | Envelope | 2020 cage to ≤ 1100 mm above bench; panels: 4 mm solid polycarbonate on the 2 front doors and the wet-side door window (SendCutSend), 6 mm two-wall polycarbonate on the other walls and the top, bought cut to size, flutes sealed (ADR-0017); amber-tinted film on viewing areas and on every panel that passes room light (DR-11) | I |
| FRM-ENC-R02 | Doors | 2 front doors + 1 wet-side chemical access door, coded non-contact safety switches (PL d class); front doors with guard locking (locked until the arm is parked, ADR-0019) | T |
| FRM-ENC-R03 | Air | top HEPA H13 fan filter unit (~300 × 300 mm), 0.1–0.3 m/s downflow, +2–5 Pa vs room; the wet sub-enclosure takes its make-up air from the room (WET-EXH-R05) and is excluded from the FFU balance | T |
| FRM-ENC-R04 | Environment | 3 temperature + 1 humidity sensors logged; alarm if precision zone > ±0.5 °C | T |
| FRM-ENC-R05 | Light | amber LED strip lighting, dimmable | I |
| FRM-ENC-R06 | Service | every station reachable with doors open; panels removable without tools in ≤ 2 min | D |
| FRM-ENC-R07 | Protrusions (gap G-01) | nothing of the cell (enclosure, skirt, handles, hinges, switches, FFU) beyond the 1000 × 850 mm footprint or above 1100 mm, with the deck at its nominal height **and** with the feet fully up (+10 mm, FRM-BAS C2), except the declared items: the WET-EXH Ø110 exhaust spigot and duct and its Ø50 cabinet branch (ICD-10 §10.4), the WET-EXH-R17 aqueous lines, and the mains/air/data entries at the right side panel (ICD-07). Door swing is not a protrusion, but its swept area is declared for the install guide | I |
| FRM-ENC-R08 | Thermal partition | partition between the PRS zone and the CUR hotplate, the PSUs and the PC, sized by a heat-load analysis so the precision zone meets SYS-013 (side-to-side change at the fine stage ≤ 0.89 K / 10 min, PRS-FST calcs §F; ICD-10 §10.7) | A, T |
| FRM-ENC-R09 | Noise | SYS-023 ≤ 60 dBA at 1 m during processing: dBA allocated to the FFU, the extraction fan and the vacuum pump (under-deck zone x 345–485, y 600–800, FRM-BAS-R15/R16); under-deck skirt or lining if needed (ICD-10 §10.6); sound-level test at M3 | A, T |
| FRM-ENC-R10 | Arm clearance | with the real enclosure parts (cage, panels, roof, FFU, hood, door hardware, sensors, lights) in the ARM-INT pose study: arm links and tool ≥ 30 mm from the enclosure inner faces and roof and ≥ 20 mm from every other enclosure part, along every hand-off path (approach, hand-off, release, retreat; 2–4 mm steps, continuous IK), for every target in ARM-INT `scene.py` with the station designs on main. Roof inner face ≥ 686 mm above the deck over the arm working volume (ICD-10 §10.1) and ≥ the ARM-INT allocation of 794 mm wherever the arm reaches (ARM-INT-R02 note) | A |
| FRM-ENC-R11 | Mass | Complete enclosure ≤ **28 kg**, including keys, panel facings, doors, PE and FFU. FFU ≤ 3.5 kg. Owner decision 2026-12-25 transfers 2 kg from FRM-BAS R12 (34 to 32 kg) for the shear-panel joints. Combined allowance remains 60 kg and SYS-024 remains 170 kg. | A, I |
| FRM-ENC-R12 | Fragment barrier (SAF-HAZ M-06) | every panel in a direct line from a spinning chuck (CTS-SPN, WET-BNC) to the operator side (front, wet side) is ≥ 4 mm solid polycarbonate and stops a wafer fragment thrown at the maximum spin speed with a factor ≥ 2 on energy (second barrier behind the bowl and locked lid, SF-04) | A |
| FRM-ENC-R13 | Flammability (SAF-HAZ F-03) | panels and partition parts have a UL 94 rating at their actual wall thickness (two-wall included) of HB or better; no heater surface within 30 mm of a panel (DR-06); metal (non-combustible) parts over the hotplate; IEC/UL 61010-1 clause 9 mapping in design.md | I, A |
| FRM-ENC-R14 | Strength (IEC/UL 61010-1 cl. 8) | panels, doors and their fixings withstand the clause 8.2.1 static test (30 N, Ø12 mm rod) and the clause 8.2.2 impact (5 J) without opening a gap ≥ the test finger or losing guard function; guard-locking holding force ≥ 1000 N (EN ISO 14119 hinged guard) and ≥ 2 × the arm's push force; roof members carry the FFU with ≤ 1 mm sag | A, T |
| FRM-ENC-R15 | Safety-function timing | door opening is detected and signalled to the ELC-PWR MAIN relay within the SAF-HAZ allocation (switch ≤ 30 ms of the 100 ms SF-02/SF-03 budget), **or** the door stays locked until every hazard it guards is already off (the allocation then does not apply to that door); guard-lock release only on the hardware "arm power off" state **and** with the MAIN motion and heater rails off (SF-11, ADR-0019; Project Manager decision Q2 on the FRM-ENC design, v1.2 row 42); manual emergency release from inside is not needed (no whole-body access) but an auxiliary release with a tool exists on every locked door | T, A |
| FRM-ENC-R16 | Wet interfaces (WET-EXH allocations, ICD-10 §10.4/10.5) | a flat sealing face at **x = 40** around y 552–808, z deck…deck + 400 for the WET-EXH collar gasket; the 200 × 180 mm make-up grille (y 580–780, z 200–380 above the deck, 50 % free, ISO coarse pad holder) on the wet side; Ø112 hole at (y 730, bench z 271) for the Ø110 spigot; 2 × Ø22 bulkhead holes at (y 600 / 630, deck + 40) (WET-EXH-R17); skirt opening for the chemical cabinet door x = 25, y 564–801, bench z 2–121 and a Ø52 hole at (y 780, bench z 100); the FFU can be commanded to high during a WET hand-off (≤ 20 s) | I |
| FRM-ENC-R17 | Electrical | everything on the enclosure is ≤ 24 V DC (DR-10): FFU fans, lights, sensors, door switches; every conductive cage part and every door bonded to PE with ≤ 0.1 Ω (IEC 61010-1 6.5.2; SAF-HAZ E-02, ET-01); FFU speed, lights and sensors on ELC-IOB (ICD-06, ICD-09) | T, I |
| FRM-ENC-R18 | Air-balance robustness | the FFU closed loop holds +2–5 Pa at the set point with the cell leakage up to 2 × the design estimate and the WET shutter closed; with the shutter open (WET hand-off) the cell does not fall below −1 Pa for more than the hand-off time (R03; risk R14) | A, T |
| FRM-ENC-R19 | Cost | the enclosure BOM is stated against the plan.md section 9 "Frame + enclosure" allocation ($900–1600, shared with FRM-BAS) and any overrun is flagged to the owner before ordering | A |
| FRM-ENC-R20 | Lateral restraint | Under the FRM-STD S9 200 N quasistatic load at each upper corner in either horizontal axis, each horizontal displacement and change of wall diagonal ≤0.80 mm relative to the deck. Reserve 0.20 mm for initial lateral alignment within the ±1 mm [PSENmlock mini limit](https://www.pilz.com/download/open/PSEN_mlm_1_ba_1_12_12_2_1005801-EN-05.pdf). Check vertical offset separately ≤0.25 mm. No release, permanent set, door contact or loss of the pressure seal. Test with doors open and closed. | A, T |
<!-- /unit:FRM-ENC -->

<!-- unit:FRM-STD -->
#### 7.1.3 FRM-STD · Cell stand (owner-built mobile wood bench) — MCORE-236
Site equipment: the bench the cell stands on (owner requirements 2026-12-15). Not part of the shipped cell (SYS-001 starts at the bench top); costed as program equipment.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FRM-STD-R01 | Top and footprint | the whole stand fits the owner's floor space **1400 (X) × 840 (Y) mm** in plan (owner direction 2026-12-15): top, feet, foot blocks, casters at any swivel angle, ballast and shelf contents; 2 mm aluminium over 35 mm bonded plywood 1400 × 840; the 840 mm back is a hard wall: the cell's back face is flush with the stand back and the cell front overhangs the stand front by 5.5 mm (owner decision 2026-12-15); the 404.5 mm of spare width is split between the WET side (cabinet drawers and door, exhaust, aqueous tray; WET-EXH-R17, FRM-ENC-R16, ICD-10 §10.4) and the right-side entries (ICD-07); owner-built from Ottawa-store SPF lumber and spruce plywood | I |
| FRM-STD-R02 | Height | top surface 762 ± 15 mm above the floor (about 30 in; cell deck ≈ 948 mm, enclosure top ≤ 1862 mm) | I |
| FRM-STD-R03 | Load path and location | Twelve M6 through bolts on one orthogonal grid through the machined metal plate per grid2020.py. Level by shims and verify top and beam compliance together with R10. Retain all four parked stand feet. | I, A |
| FRM-STD-R04 | Strength | design load = cell 170 kg (SYS-024) + 50 kg on the top outside the cell + a 100 kg person on any corner; every member and joint ≥ 2 × the design-load effect (CSA O86 specified strengths / NDS yield-limit values) | A |
| FRM-STD-R05 | Deflection | beams under the cell feet ≤ 1 mm under the cell; top and beams ≤ L/360 under the design load | A, T |
| FRM-STD-R06 | Dynamics | lowest natural frequency of the stand with the cell as a rigid 170 kg mass ≥ 18 Hz (1.5 × the 12 Hz top of the PRS isolator band; arm motion content ≤ 10 Hz, ARM-INT R03 ≥ 100 ms ramps), shown with factor ≥ 1.25 (≥ 22.5 Hz) on stiffnesses with a published source (PM, design review round 1) | A, T |
| FRM-STD-R07 | Racking and joints | glued and screwed plywood shear panels on 3 sides; bolted leg-to-beam joints (carriage bolts or lags); no joint relies on screws in withdrawal alone | I |
| FRM-STD-R08 | Casters and levelling | 4 casters that roll and, when parked, stand on 4 screw-down levelling feet with the wheels off the floor (no rocking, racking, sway or creep); every foot keeps ≥ 20 kg reaction in every design-load corner case (PM, design review round 1); each foot rated ≥ 2 × its share of the design load, each wheel ≥ 2 × its share of the rolling load | I, A |
| FRM-STD-R09 | Stability | complete cell on the stand: no tipping under a 200 N horizontal push at the enclosure top in any direction, parked and rolling, factor ≥ 1.5 on the overturning moment, static tip angle ≥ 10° (IEC 61010-1 cl. 7.3); threshold and slope limits for moving stated in the build guide | A |
| FRM-STD-R10 | Clearances | the stand blocks none of: the two front doors (105°), the wet-side door, the WET cabinet drawers, the Ø110 exhaust duct and branch (ICD-10 §10.4), the right-side mains / air / data entries (ICD-07) | I |
| FRM-STD-R11 | Spills | top sealed on every face and edge (oil-based polyurethane, 3 coats); no lip, groove or hole under the cell where liquid can pool | I |
| FRM-STD-R12 | Build guide | a numbered, illustrated build guide (cut list with cutting diagrams, shopping list with store / SKU / CAD price / link, tool list, a dimensioned drawing of every part, exploded and finished picture per step, levelling and cell placement, safety) in the repo and as a Plane page | I |
| FRM-STD-R13 | Mass | stand ≤ 110 kg (two people can tip it on its side for maintenance) | A, I |
| FRM-STD-R14 | Cost | bought parts stated in CAD with tax; the stand is site equipment (the bench, `gtm/docs/site-requirements.md` §1), costed as program equipment, not in the SYS-022 cell cost | A |
<!-- /unit:FRM-STD -->

### 7.2 Electronics (ELC)
Folder `platform/electronics/`. Plane epic MCORE-9. All PCBs in KiCad 9, fabricated and assembled by
JLCPCB (basic/extended parts preferred), each with a bring-up test plan.

<!-- unit:ELC-PWR -->
#### 7.2.1 ELC-PWR · Power and safety chain — MCORE-48
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-PWR-R01 | Inlet | IEC C20 (16 A) inlet, fused, switched, EMI filter, PE bonded to frame and deck (1.5 kW at 100 VAC ≈ 15.8 A > C14's 10 A, calc D3) | I, T |
| ELC-PWR-R02 | Rails | 24 V / 600 W (motion, arm), 24 V / 500 W (heaters: CUR-HOT 250 W + 250 W reserve; one hotplate since ADR-0021), 12 V / 100 W (fans, cell PC), 5 V / 50 W (logic); sum 1250 W DC; the valves and the WET valve rail are **24 V** from the control PSU (ICD-09 §9.1, v1.2 row 42) | T |
| ELC-PWR-R03 | Safety relay | dual-channel safety relay: e-stop (front) + door switches + heat/smoke detector (SAF-HAZ SF-13) → removes motor and heater power (STO-like), manual reset; arm power on a delayed (Cat 1) output after a controlled stop; front-door guard locking released only with the arm parked and its power off and the MAIN motion and heater rails off (SF-11, v1.2 row 42); enabling-device release runs a Cat 1 arm stop (no brakes); development-mode key switch (ADR-0019) inhibits WET PERMIT; second WET PERMIT output: extraction airflow proven + e-stop/doors OK → enables the wet valve rail and closes the pressure-pot vent (normally-open vent) | T |
| ELC-PWR-R04 | Response | power removed ≤ 100 ms after door open or e-stop | T |
| ELC-PWR-R05 | Status | safety state readable by IOB and orchestrator | T |
| ELC-PWR-R06 | Power budget | documented peak AC input ≤ 1.5 kW (SYS-018) including AC loads (vacuum pump, FFU, fan, PC; no compressor on the cell, ADR-0017; calc D3: plausible peak 1156 W, margin 344 W); one hotplate since ADR-0021 (CUR-HOT ≤ 250 W; plausible peak 878 W, ADR-0021 H6); mean draw ≤ 1.44 kW (80 % of a 15 A / 120 V branch) | A, T |
| ELC-PWR-R07 | Development-mode hardware | key switch (2-channel, key removable only in AUTO) and 3-position 2-channel enabling device are ELC-PWR hardware and in its BOM, wired per ICD-09 §9.8 (ARM-INT keeps the specification); arm branch on a delayed (≤ 0.5 s) output with its own fuse (ICD-09 §9.5) | I, T |
<!-- /unit:ELC-PWR -->

<!-- unit:ELC-MCB -->
#### 7.2.2 ELC-MCB · Motion controller boards — MCORE-49
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-MCB-R01 | Baseline | MicroManipulatorStepper v4 PCB (Pico 2/RP2350, 3 × TB6612, 3 × MT6835 on shared SPI) — order 2 now (M0) | I |
| ELC-MCB-R02 | Board A | fine stage, unchanged electrically | T |
| ELC-MCB-R03 | Board B | coarse X, coarse Y (NEMA 11, ≤ 0.6 A) and θ (NEMA 8) with 3 MT6835 linear/rotary encoders | T |
| ELC-MCB-R04 | Rev B (v1.0) | 24 V input + local buck, enable input from the safety chain, fault output, isolated USB, I²C header for the scribe Hall sensor | T |
| ELC-MCB-R05 | PWM jitter | output timing jitter ≤ 10 ns (keep TB6612; never DRV8833-class charge-pump drivers) | T |
<!-- /unit:ELC-MCB -->

<!-- unit:ELC-IOB -->
#### 7.2.3 ELC-IOB · Station I/O board — MCORE-50
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-IOB-R01 | MCU | RP2350 (shared toolchain with motion firmware) | I |
| ELC-IOB-R02 | Heaters | 3 channels: SSR/MOSFET drive, PT100 via MAX31865, independent comparator over-temp cutoff per channel | T |
| ELC-IOB-R03 | Spin | 2 ESC PWM outputs + tach inputs (coater, spin-etch) | T |
| ELC-IOB-R04 | Pneumatics | 16 × 24 V valve outputs (low-side, flyback), 6 pressure/vacuum sensor inputs | T |
| ELC-IOB-R05 | Inputs | doors, leak, level, airflow, tool presence (16 × 24 V isolated digital) | T |
| ELC-IOB-R06 | Bus | RS-485 to feeders, I²C/SPI expansion, USB-CDC to PC | T |
| ELC-IOB-R07 | Analog output | 1 DC analog output (no PWM, DR-11) for the PRS-OPT microscope LED driver DIM input (Mean Well LDD-1000HS on 24 V), referenced to the LDD −Vin, range per the LDD-H datasheet (≈ 0–6 V, UNVERIFIED); LED current 0–1.0 A, operating point 0.30 A held constant (PRS-OPT-R13); ICD-06 §6.3 `led/scope/current_a`; 24 V ≤ 0.5 A for the LDD from the station I/O side | T |
| ELC-IOB-R08 | Safety-chain I/O | 24 V isolated inputs (≤ 10 mA): ARM STOP (24 V = run, 1 ms filter, ≤ 20 ms to the arm driver), `main_ok`, `wet_permit`, `arm_power`, `heat_ok`, enclosure thermostat 55 °C, on top of the ICD-09 §9.6 contacts and the 3 FAULT returns (≥ 25 isolated inputs in total, ICD-09 09-3); outputs: ARM OFF request (24 V = keep the arm on, to safety-controller input I19), guard-unlock relay contact (lock supply passes K5A/K5B NC first), CUR-HOT heater SSR drive (24 V, ≤ 20 mA PWM); mating connectors to ELC-PWR Phoenix MC 1.5/10-ST-3.81 × 2 (v1.2 row 41) | T |
| ELC-IOB-R09 | Station I/O expansion | an expansion board on the I²C/SPI header (R06) carries what the M2/M3 designs added beyond R04/R05 (G-17): valve outputs V20 (CTS lid), V21 (CUR lid), V22 (WET shutter, unswitched 24 V); CTS lid-lock output with a **hardware zero-speed AND** (tach zero and ESC disabled), CTS lid/level/bolt inputs; CUR 2 × 24 V blower outputs (≈ 6 W each) and 2 lid reed inputs; WET `shutter_open`, `shutter_closed`, levels OX/IOD/SOL/AQ, `fan_run` relay output; 2 × SDP810 Δp on I²C (WET-EXH, FRM-ENC FFU loop) and the FFU fan PWM; final map in ICD-07 §7.5 and ICD-06 §6.3 (v1.2 row 41) | T |
<!-- /unit:ELC-IOB -->

<!-- unit:ELC-TMB -->
#### 7.2.4 ELC-TMB · Test and measurement board — MCORE-51
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-TMB-R01 | Source-measure | 1 SMU channel, ±10 V, current ranges 1 µA / 100 µA / 10 mA / 100 mA, compliance limit | T |
| ELC-TMB-R02 | Measurement | 24-bit ADC (AD7124/ADS1262 class), 4-wire R 0.1 Ω–10 MΩ ±1 %, isolation to 1 GΩ at 10 V ±10 % (SYS-009) | T |
| ELC-TMB-R03 | Switching | 16 × 4 reed-relay matrix (force/sense hi/lo to any probe needle), leakage ≤ 0.5 nA (half of the 10 % budget at 1 GΩ, calc D4) | T |
| ELC-TMB-R04 | Self-test | on-board reference resistors for daily verification | T |
<!-- /unit:ELC-TMB -->

### 7.3 Firmware (FW)
Folder `platform/firmware/`. Plane epic MCORE-10.

<!-- unit:FW-MOT -->
#### 7.3.1 FW-MOT · Motion firmware — MCORE-52
Fork `MicroManipulatorStepper/firmware/MotionControllerRP` into `platform/firmware/units/motion-firmware/04-build/src`
(keep upstream history as a git subtree or vendored copy with its LICENSE).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FW-MOT-R01 | Compatibility | board A runs upstream behaviour (delta kinematics, 30 kHz servo on core 1, G-code) | T |
| FW-MOT-R02 | Cartesian model | new `kinematic_model_cartesian` for X, Y (linear, mm) and θ (deg) on board B | T |
| FW-MOT-R03 | Linear encoders | calibration routine and lookup table for the linear magnet arrays vs. glass scale input | T |
| FW-MOT-R04 | Force loop | M-code to enable Z force control from the scribe Hall sensor (≥ 2 kHz loop), set-point and limits | T |
| FW-MOT-R05 | Safety | enable input disables output stages ≤ 1 ms; fault reported on USB | T |
| FW-MOT-R06 | Telemetry | position, following error and force streamed at ≥ 200 Hz | T |
| FW-MOT-R07 | CI | builds in GitHub Actions (PlatformIO) on every PR | T |
<!-- /unit:FW-MOT -->

<!-- unit:FW-IO -->
#### 7.3.2 FW-IO · Station I/O firmware — MCORE-53
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FW-IO-R01 | Protocol | JSON-lines over USB-CDC: get/set/run/stream/fault, schema in ICD-06 | T |
| FW-IO-R02 | Heaters | PID with auto-tune, profile runner, software limit below the hardware cutoff | T |
| FW-IO-R03 | Spin | closed-loop rpm with ramp tables; refuses to spin without vacuum | T |
| FW-IO-R04 | Watchdog | heater and valve outputs off if host silent > 2 s | T |
| FW-IO-R05 | Feeders | RS-485 master, advance/peel/status | T |
<!-- /unit:FW-IO -->

### 7.4 Software (SW)
Folder `platform/software/`. Plane epic MCORE-11. Python 3.12, `uv`, `pytest`, `ruff`; FastAPI;
OpenCV; SQLite. Each device has a simulator so software agents can work without hardware.

<!-- unit:SW-ORC -->
#### 7.4.1 SW-ORC · Orchestrator — MCORE-54
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-ORC-R01 | Drivers | async drivers + simulators for MCB-A, MCB-B, IOB, TMB, arm, cameras | T |
| SW-ORC-R02 | Recipes | versioned YAML recipes (step, station, parameters, preconditions, postconditions) | T |
| SW-ORC-R03 | State | wafer/tool/station state machine; refuses any step whose interlocks are not satisfied | T |
| SW-ORC-R04 | Recovery | pause/resume, abort to safe state, resume a run from the last completed step | T |
| SW-ORC-R05 | Logging | SYS-019 complete run record | T |
| SW-ORC-R06 | API | REST + WebSocket used by SW-UI and scripts | T |
| SW-ORC-R07 | Tests | ≥ 80 % line coverage, full TV-1 run in simulation in CI | T |
| SW-ORC-R08 | Docking | ICD-02 §2.9 rules at the PRS dock: latched descent ≤ 2 mm/s over the last 2 mm, unlatch only on SEATED, abort on NOT SEATED after 1 s, tool rails on only on SEATED, WP check after every docking, PRS wafer hand-off only on EMPTY with no tool ID | T |
| SW-ORC-R09 | Scribe tiles | after each coarse-stage tile move (`B G1 …` / `B M53`) read back the coarse encoder and add (target − actual) to every board-A XY of that tile, so the seam offset meets SW-CAM-R07 (≤ 1.0 µm 3σ: 0.82 µm with it, 1.02 µm without; SW-CAM calcs C) | T |
| SW-ORC-R10 | One hotplate | sequence the one CUR-HOT plate so that the soft bake of wafer N+1 runs before the cure of wafer N (cure → soft bake 11.4 min, soft bake → cure 2.9 min, CUR-HOT calcs T6); keep the arm out of the CUR zone while the air supply S2 is low (the open lid can fall closed); hotplate setpoints = recipe temperature + the PRC-RCP-R07 offset | T |
| SW-ORC-R11 | WET hand-off | FFU to high → open the WET shutter → wait for `shutter_open` → hand-off → SW-ORC closes shutter after arm clears x 285 → FFU back, all ≤ **30 s** ([MCORE-227](https://plane.raybello.com/voltpak/browse/MCORE-227/)); no dispense with the shutter open; daily fan-off proof test (10 s) of the airflow switch at start-up (WET-EXH design §10) | T |
| SW-ORC-R12 | Coat flow | re-prealign the wafer at WIO-PAL after the CUR-HOT soft bake (spin chucks return it within ±15° only); no PRS fine step while the coater spins above 1000 rpm (CTS-SPN review Q2, Q5) | T |
| SW-ORC-R37 | Collision bodies | The riser and every ARM-INT, FRM and ELC part are hard collision bodies in SW-ORC and SW-UI; own-station clearance rule is ≥ 10 mm (ARM-INT-R02). **Park cradle** (ARM-INT design §6.2, review.md items 24–31; [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)): *designed fit* on the seat and the fixed final 15 mm leg (≤ **20 mm/s**): only the seating links link3 and link6 touch, on their TPU pad faces; every other link and all tool states ≥ **1.0 mm** (exact BRep); worst-case stack 0.56 mm; the link6 vee opens into a 120° padded funnel lead-in (the link3 vee has no room for one: capture 1.0 mm ≥ the stack). *Cradle approach zone* (the volume within 60 mm of the pre-seat): ≥ **5 mm**; everywhere else ≥ 10 mm. *Sag rule* (uncontrolled power loss on the final leg): link3, including the link4 J4 housing (a body of revolution fixed to link3: link4 faces within 45 mm of the J4 axis that stay within 0.35 mm of the link4 surface over J4 park ±20°, measured rim runout 0.3 mm), and link6 may touch any surface of their own TPU head; every other pair ≥ 1.0 mm; the arm may rest friction-held off the seat; stop and report if J4 turns more than ±10°. The parked arm shows "seated (designed fit)"; on power restore SW-ORC holds, then re-seats slowly under the full rules before any other move. The floors belong to the cradle bodies and the real cell accepts them. Simulation-only exclusions (e.g. rck-slot5-fork-cradle) are logged per run; the real cell refuses all of them. | T |
<!-- /unit:SW-ORC -->

<!-- unit:SW-VIS -->
#### 7.4.2 SW-VIS · Vision and metrology — MCORE-55
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-VIS-R01 | Calibration | pixel scale, camera-stage rotation, tool working-point offsets, up-camera to arm/nozzle | T |
| SW-VIS-R02 | Tracking | sub-pixel fiducial location ≤ 20 nm noise on static target | T |
| SW-VIS-R03 | Registration | wafer fiducials found and transformed (x, y, θ, scale) to ≤ 1 µm | T |
| SW-VIS-R04 | Autofocus | Z sweep + sharpness metric, ≤ 1 µm repeat, ≤ 5 s | T |
| SW-VIS-R05 | Metrology | line width, gap, overlay vernier readout; defect detection on scribed lines | T |
| SW-VIS-R06 | Part pose | up-camera body/pad detection for 0402, SOT-23, SOIC-8, WLCSP | T |
<!-- /unit:SW-VIS -->

<!-- unit:SW-CAM -->
#### 7.4.3 SW-CAM · Design-to-toolpath — MCORE-56
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-CAM-R01 | Design kit | KiCad template: 4-inch wafer outline, 50 × 50 field, fiducials, DFT pad array footprint (ICD-05), thin-film DRC (min 20/20 µm, power ≥ 500 µm and sized by the R03 drop check, edge keep-out; 200 µm gives a 12 % drop at TV-1 current, calc D2) | T |
| SW-CAM-R02 | Scribe paths | Gerber/DXF copper → isolation outlines (offset polygons), path ordering, lead-in/out, force/speed per path | T |
| SW-CAM-R03 | Resistance check | computes trace resistance from sheet resistance; warns if a net drops > 5 % of supply | T |
| SW-CAM-R04 | Other jobs | dispense dots from paste layer, placement list from position file, probe test list from netlist + DFT map | T |
| SW-CAM-R05 | Preview | job preview image overlaid on the wafer map | D |
<!-- /unit:SW-CAM -->

<!-- unit:SW-UI -->
#### 7.4.4 SW-UI · Operator app — MCORE-57
Owner decision 2026-12-15 (PM item 25, v1.2 row 49): SW-UI is a **desktop app** (Electron + React + three.js) with a
real-time 3D twin of the cell, a guided and an advanced mode, also served as a web app. SW-ORC (7.4.1) stays the
headless engine on the cell PC and holds every authoritative check; the app never moves anything without it. The
interface the app builds on is SW-ORC design §10 (REST + WebSocket, the successor of ICD-06 §6.7). The layout follows
the language of industrial offline-programming tools (DELMIA Robotics and Machining, RoboDK, RobotStudio, ROBOGUIDE,
Process Simulate): process tree, 3D cell, player, joint/TCP and signal panels.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-UI-R01 | Views | live cameras, job queue, run progress, station status, alarms, manual jog with limits | D |
| SW-UI-R02 | Reports | per-run report (images, metrology, probe results, yield) exportable as PDF/HTML | D |
| SW-UI-R03 | Access | connects to SW-ORC on the cell PC over Ethernet, Wi-Fi or a direct USB-C network link; login (SW-ORC session token), roles viewer / operator / engineer; the same app also served as a web app from the cell PC | T |
| SW-UI-R04 | Platform | Electron + React + three.js desktop app for Windows, macOS and Linux; one codebase for the desktop and the web build | I |
| SW-UI-R05 | 3D twin | three.js scene built from SW-ORC `/twin/scene` (the same unit CAD exports and placements as `tools/assemble_cell.py`); arm joints, tool on the flange, stages, lids, shutter, valves and wafer locations mirrored from `/ws/state` at 30–60 Hz with ≤ 100 ms display latency on the LAN | T |
| SW-UI-R06 | Guided mode | the operator picks a workflow from the SW-ORC recipes; the app shows every PackML state and every step in order, with the current one highlighted, and offers only the commands SW-ORC allows in that state | D |
| SW-UI-R07 | Advanced mode | full control of actions, moves and sequences (Manual and Maintenance modes); every move and every sequence is sent to the SW-ORC dry run (`/plan`) and can only start after it passes | T |
| SW-UI-R08 | Validation display | problem steps highlighted in the process tree; in the 3D view colliding parts red and parts below their rule amber; the failing pairs with distance and rule listed per step | T |
| SW-UI-R09 | Layout | left: activities / process tree (recipe or sequence steps, tool changes as their own nodes); centre: 3D cell view; bottom: toolbar and player (play, pause, step, stop, timeline scrubber, speed); right or bottom panels: joint values and TCP, tool path or step info, machine and arm position, signal / IO monitor with watch lists and breakpoints; a camera-view inset | I |
| SW-UI-R10 | Visual standard | Lucide icons only; no emoji; no gradient colours anywhere; a clean modern design with light and dark themes from one token set | I |
| SW-UI-R11 | Sequence editing | React Flow node editor for visual sequences; JSON and script (SW-ORC MSL) import and export; every input validated against the SW-ORC published JSON Schemas, errors shown at the field path | T |
| SW-UI-R12 | Simulation | any recipe, sequence or manual action plays against a simulated SW-ORC through the same screens and the same live stream, at real time or faster | D |
| SW-UI-R13 | Control | one controlling client at a time (SW-ORC control lock): request, take-over and release in the app; other clients are read-only viewers | T |
| SW-UI-R14 | Tests | Playwright end-to-end tests on the Electron build drive the main flows (login, guided run, advanced sequence with a refused step, take-over) against the SW-ORC simulator in CI; unit tests for every input validator | T |
| SW-UI-R15 | Safety | the app cannot override the hardware safety chain or any IOB barrier; it sends SW-ORC commands only; development mode is shown but entered only with the hardware key switch | I |
<!-- /unit:SW-UI -->

### 7.5 Process (PRC)
Folder `platform/process/`. Plane epic MCORE-12.

<!-- unit:PRC-RCP -->
#### 7.5.1 PRC-RCP · Process recipes — MCORE-58
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRC-RCP-R01 | Coat | spin curve (thickness vs rpm) for the chosen resist; bake time/temp | T |
| PRC-RCP-R02 | Scribe | line width vs force and speed; chosen window gives SYS-004/005 | T |
| PRC-RCP-R03 | Etch | Au and Cr etch rate and over-etch; undercut ≤ 1 µm | T |
| PRC-RCP-R04 | Strip/clean | residue-free strip verified at 50× | T |
| PRC-RCP-R05 | Dispense/cure | dot size vs time/pressure; cured joint resistance ≤ 0.1 Ω (0402) and shear ≥ 5 N | T |
| PRC-RCP-R06 | Freeze | each recipe versioned, with DOE data and SPC limits, signed by the owner | I |
| PRC-RCP-R07 | Hotplate offsets | bake and cure recipes set the CUR-HOT plate setpoint + an offset for the wafer on 0.1 mm proximity pins (model: wafer 2.1 K below the plate at the soft bake, 2.6 K at the cure, 1.3 K spread over Ø100; CUR-HOT calcs), calibrated in 05 with a thermocouple bonded to a scrap wafer (CUR-HOT review Q5) | T |
<!-- /unit:PRC-RCP -->

<!-- unit:PRC-TVY -->
#### 7.5.2 PRC-TVY · Test vehicles and yield — MCORE-59
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRC-TVY-R01 | TV-0 | process coupon: combs and serpentines at 40/30/20/15/10 µm, line-width ladder, overlay verniers, Kelvin structures incl. a Kelvin joint structure per bonded terminal (split force/sense pads, for PRC-RCP-R05 joint resistance) and 1 × 1 mm etch-rate windows (for PRC-RCP-R03) | I |
| PRC-TVY-R02 | TV-1 | functional: 555-class LED blinker on 20/20 µm wiring, 0402 R/C, SOIC-8, 0603 LED, DFT pad array; fits 20 × 20 mm | D |
| PRC-TVY-R03 | TV-2 | 10/10 µm fan-out to a 0.4 mm pitch WLCSP placed face-down on epoxy | D |
| PRC-TVY-R04 | Yield | automatic yield report per run and trend chart over runs | T |
<!-- /unit:PRC-TVY -->

### 7.6 Safety and compliance (SAF)
Folder `platform/safety/`. Plane epic MCORE-13.

<!-- unit:SAF-HAZ -->
#### 7.6.1 SAF-HAZ · Hazard analysis, SOPs and compliance path — MCORE-60
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SAF-HAZ-R01 | Hazard analysis | FMEA covering motion, pinch, heat, chemicals (iodide etch, ceric ammonium nitrate, acetone, IPA), electrical, fire; every high risk mitigated by design | A |
| SAF-HAZ-R02 | SDS & SOPs | SDS library; SOPs for chemical loading, waste, spill, first aid; PPE list | I |
| SAF-HAZ-R03 | Interlock verification | test matrix covering every interlock, run at M3 and M5 | T |
| SAF-HAZ-R04 | Compliance path | first sale as a US R&D kit built to IEC/UL 61010-1 (laboratory equipment), no chemicals shipped (owner decision 2026-12-13); EU (Machinery Regulation 2023/1230, LVD, EMC) after a CE file; labelling; decision recorded as ADR | A |
| SAF-HAZ-R05 | Solvent safety | acetone, IPA and the EBR solvent ≤ 1 L in the cell including waste; no ignition sources in the wet sub-enclosure (heaters outside it, spin motor/ESC per WET-BNC-R08); solvent dispense only with extraction proven in hardware (ELC-PWR-R03 WET PERMIT) | I |
<!-- /unit:SAF-HAZ -->

### 7.7 Program units (no stage folders, tracked in `00-program/` and `gtm/`)
| Unit | Plane | Deliverable |
|---|---|---|
| PGM-REQ | MCORE-61 | `00-program/requirements/system-requirements.md` (section 4 baselined), ICD-01…08 |
| PGM-BOM | MCORE-62 | `00-program/bom/master-bom.csv`, long-lead list, cost roll-up, order log |
| PGM-RSK | MCORE-63 | `00-program/risks.md`, ADRs |
| GTM-DOC | MCORE-64 | `gtm/docs/` manuals |
| GTM-BIZ | MCORE-65 | `gtm/` pricing, beta, launch |

---

## 8. Interfaces (ICDs, owned by PGM-REQ, in `00-program/interfaces/`)
| ICD | Interface | Key content |
|---|---|---|
| ICD-01 | Station ↔ deck | M6 / 25 mm grid, datum corner, station footprints and keep-outs, 3-point kinematic station feet, max mass per station |
| ICD-02 | Tool ↔ PRS dock / rack | 3-ball geometry on a standard 56 × 56 tool ball plate, lead-in posts, preload 25.6 N, 12-pin tool connector pin-out (pin 4 = θ CS, buffered SIG lines), separate 20-pin probe connector, 2 utility ports, tool envelope, working point, docking rules, tool-plate offset 60 mm toward −Y |
| ICD-03 | Wafer hand-off | fork paddle 86 mm inner span, seats ≤ Ø 80 mm, approach heights, edge exclusion 3 mm |
| ICD-04 | Arm flange ↔ tool changer ↔ tools | pin pattern, latch, 12 spring pins, 2 air ports, tool ID |
| ICD-05 | Design-for-test pad array | 2 × 8 pads, 300 µm pitch, 150 × 150 µm, orientation mark, fiducial positions on the wafer |
| ICD-06 | Device protocols | G-code/M-code set for MCB-A/B, JSON-lines schema for IOB/TMB, camera config, orchestrator REST API |
| ICD-07 | Utilities | vacuum (−70 kPa), air (5 bar), N₂ (optional), exhaust, wet-zone make-up air from the room; quick-connect types per station |
| ICD-08 | Precision station stack (`ICD-08-prs-stack.md`) | station frame (optical axis at deck (790, 640)); stack heights (wafer ≈ 240 mm above granite); granite ↔ CXY base plate pattern; CXY ↔ fine stage pattern and cable passage; fine stage ↔ chuck seat; bridge microscope face (40 mm behind the axis, H_w + 55 … 175 mm); dock bar on the column front faces; bridge envelope |
| ICD-09 | Power and safety signals (`ICD-09-power-safety-signals.md`, **draft**) | 24 V motion rail, safety-OK level, fault return, arm Cat 1 stop and delayed output, SF-13 heat/smoke input, relay status to the IOB, key switch + enabling device (development mode) |
| ICD-10 | Frame ↔ enclosure (`ICD-10-frame-enclosure.md`, **draft**) | envelope, 40 mm perimeter band and M6 cage bolts, sealing for +2–5 Pa, exhaust through the wet-side panel, wet sub-enclosure walls, under-deck zone and noise, thermal partition |

---

## 9. Bill of materials and budget (estimate, replace with quotes in PGM-BOM)
| Area | Major items | Estimate (USD) |
|---|---|---|
| Arm | reBot B601-DM full kit + power adapter kit, Seeed US warehouse (ORD-001) | 1 754 |
| Precision station | granite plate, 2 × 50 mm stages, objective, tube lens, camera, illuminator, magnets, MT6835 × 6, stock, balls/pins, stage micrometer | 4 500 – 5 000 (long-lead items alone $4 509, PR #2) |
| Fine stage | v4 BOM (ball joints, bearings, magnets, motors, PCB) | 250 – 400 |
| Coat + wet + cure | 2 BLDC + ESC, bowls, valves (chem-resistant), bottles, pressure pot, one hotplate (heaters, PT100, ADR-0021), inline fan, duct, trays | 840 – 1 470 (was 900 – 1 600 with two hotplates; ADR-0021 H6). Design BOMs 2026-12-14: CTS-SPN $885 + WET-EXH $844 + CUR-HOT $496 + WET-BNC allowance $210 – 368 = **$2 435 – 2 592** (`cost-rollup.md`) |
| Feeders + up-camera | feeders × 6, camera + lens, ring light | 350 – 700 |
| Frame + enclosure | extrusion, deck plates, polycarbonate panels, doors, safety switches, HEPA FFU, feet | 900 – 1 600 |
| Electronics | ELC-PWR power and safety chain as designed (enclosure, 5 PSUs, safety controller + expansion, 6 contactors, operator panel, 2 SF-13 detectors: $2 955, ELC-PWR calcs M) + PC, ELC-IOB/TMB PCBs × 2 builds, USB hubs, cabling (allowance $490 – 1 030) | 3 445 – 3 985 (owner decision 39; was 1 000 – 1 800) |
| Utilities | vacuum pump, inlet lockout shut-off, 5 µm filter, supply sensor S2, PRS dispense precision regulator, fittings, tubing (compressor off the cell, ADR-0017: site supplies 5 bar(g) air) | 363 – 891 (PGM-BOM `calcs/allowances.md` A11; was 300 – 600 with the compressor) |
| Consumables (MVP program) | 10 bare Si wafers (CAD 459.90 = USD 320; 9 become batch 2, 1 kept bare for scribe trials) + batch 2 oxidation and Cr/Au services on 9 of them ($2 780 allowance), resist, etchants, solvents, H20E epoxy, diamond styli, probe needles, parts | ≈ 4 300 (wafers ≈ 3 100 + ≈ 1 200 other; calc W3; replace with the RFQ quotes). Excludes the later purchases of about 28 coated wafers (W4) and of more bare wafers for scribe trials (W5) |
| **Total, one cell + program consumables** | | **≈ 17 545 – 19 970** (`00-program/bom/cost-rollup.md`: design BOMs for coat/wet/cure and ELC-PWR, owner decision 39; was ≈ 14 300 – 18 050 from calc D11 + W3) |

SYS-022 target ≤ $12 000 per cell excluding labour and program consumables. The projection is
$13 271 – $15 697 (`00-program/bom/cost-rollup.md`, 2026-12-14: "Coat + wet + cure" now from the CTS-SPN, WET-EXH and
CUR-HOT design BOMs, $2 435 – $2 592 incl. a WET-BNC allowance, instead of the $840 – $1 470 estimate, CUR-HOT design review
Q8; "Electronics" $3 445 – $3 985 with ELC-PWR as designed, owner decision 39), so the target is missed even at the low end
(the ELC-PWR cost-down at gate MV is the first lever) and the $9 000 stretch is not
reachable with the current optics and stages (PGM-RSK to record this in an ADR). PGM-BOM tracks it weekly.
The M6 beta is kit-level: no beta cells are budgeted (owner decision 7).

**Wafers (owner decisions 24, 2026-12-13, and 25, 2026-12-14; supersede the 40-wafer order of decision 8):**
10 bare wafers bought now; 9 of them are oxidised and coated as batch 2, 1 stays bare.
Calcs: `00-program/bom/calcs/wafer_batches.py` (W0–W5).
* **Bare wafers (LL-08a), bought by the owner 2026-12-13:** 10 × 4-inch prime, N-type (phosphorus), <100>,
  single-side polished, low-resistivity Si (Amazon.ca, stonylab, **CAD 45.99** each, CAD 459.90 = USD 320.00 at
  the Bank of Canada rate of 1.4371 CAD per USD of 2026-12-11; W0). **9 go to batch 2; 1 stays bare** (batch 1,
  no oxide, no metal) for scribe-tool trials only (PRS-T1S force, tip wear, line width); no electrical test on it.
* **Batch 2 (LL-08b, ORD-007):** those 9 wafers get **0.5–1 µm thermal oxide from an oxidation service** (not
  bought oxidised wafers), then Cr 10 nm / Au 200 nm. The oxide is required: low-resistivity Si under the traces
  would short them (SYS-009 isolation). RFQs go to two routes (one vendor for oxidation + Cr/Au, RFQ-01; or an
  oxidation service, RFQ-02a, plus a separate Cr/Au deposition service, RFQ-02b); the owner chooses on the quotes
  (decision 17). Service allowance $2 780, $308.89 per wafer (W2).
* **Later purchases:** calc C13 (risk R20) needs about 37 coated wafers for the program. Batch 2's 9 cover the 10
  needed up to M2 less one (the CTS spin curve runs on one re-coated wafer); about 28 more (W4) are bought around
  M3–M4 once TV-0 yield is known. With a 35-day lead they must be ordered by 2027-02-15 to arrive for TV-1
  bring-up in S08 (risk R20). **More bare wafers** for the PRS-T1S scribe trials are bought too: quantity set by
  the PRS-T1S test plan, needed by **2027-01-25** (S04, scribe tool), order by 2027-01-11 on an assumed 14-day
  lead (W5).

**Long-lead orders at M0 (week 2):** reBot B601-DM (Seeed US warehouse), 2 × 50 mm ballscrew 0601 stages
rated ≥ 4.9 kg (+ 2 spare; PBC, owner to confirm by call), 10× objective + tube lens + camera, 12 × 12 × 2 in
granite plate, oxidation + Cr/Au services on 9 of the bare wafers already bought (batch 2), MT6835 × 8, 2 × v4 motion controller boards (JLCPCB PCB + partial
PCBA) + 5 encoder splitter PCBs, 50 mm / 0.1 mm stage micrometer, diamond styli, H20E epoxy, chemicals
(with SDS). Extrusion and deck plates are ordered after FRM-BAS freezes the cut list and DXF (S06).

---

## 10. Timeline, milestones and deliverables

### 10.1 Sprint calendar (Plane cycles)
| Sprint | Dates | Focus | Ends at gate |
|---|---|---|---|
| S01 | 12-14 → 12-27 | Baseline, ICDs, long-lead orders, repo + CI | **M0** |
| S02 | 12-28 → 01-10 | Fine stage build, frame/metrology design, firmware fork, vision core | |
| S03 | 01-11 → 01-24 | Precision station alpha assembly + calibration | **M1** |
| S04 | 01-25 → 02-07 | Dock, scribe tool, coat/wet by hand, CAM v0; design of the M4 units starts (MV) | |
| S05 | 02-08 → 02-21 | First scribed + etched coupon (TV-0); M4-unit designs (MV) | **M2** |
| S06 | 02-22 → 03-07 | Frame + enclosure + power, arm bring-up, remaining tools; every hardware unit's CAD exported, full cell model | **MV** |
| S07 | 03-08 → 03-21 | Cell integration, arm serves every station | **M3** |
| S08 | 03-22 → 04-04 | Dispense, place, probe, cure | |
| S09 | 04-05 → 04-18 | End-to-end TV-1 unattended | **M4** |
| S10 | 04-19 → 05-02 | Yield, repeatability, UI, docs start | |
| S11 | 05-03 → 05-16 | Reliability runs, safety sign-off, design freeze | **M5** |
| S12 | 05-17 → 05-30 | Beta kits from release bundle (kit-level beta), manuals | |
| S13 | 05-31 → 06-13 | Launch | **M6** |

### 10.2 Gates (exit criteria are binding; evidence links go in `00-program/gates/Mx.md`)
**M0 — Baseline (2026-12-27) · MCORE-15**
Deliverables: plan.md v1.1 signed; system-requirements.md; ICD-01…08 drafts; ADR-0001…0015; master BOM v0 with long-lead list; risk register; repo + gate CI green; all units scaffolded at stage `requirements`; long-lead orders placed (human).

**M1 — Precision station alpha (2027-01-24) · MCORE-16**
Deliverables: PRS-MFR, PRS-CXY, PRS-FST, PRS-CHK, PRS-OPT at ≥ verification; ELC-MCB boards A+B running; FW-MOT Cartesian + linear encoder; SW-VIS calibration + tracking. Evidence: 50 nm step plot, repeatability histograms (fine ≤ 0.5 µm, coarse ≤ 5 µm), USAF image, 60 min drift log.

**M2 — First coupon (2027-02-21) · MCORE-17**
Deliverables: PRS-DCK, PRS-T1S released; CTS-SPN, CUR-HOT (soft bake; ADR-0021), WET-EXH usable; WET-BNC manual mode; SW-CAM v0; TV-0 run. Evidence: dock repeatability data, force-control trace, TV-0 microscope images, comb isolation and serpentine continuity at 20/20 µm.
Schedule constraint: Chinese New Year is 2027-02-06 and Chinese suppliers and JLCPCB pause for about 1–2 weeks
(S04–S05). Every China-sourced order needed for M2/M3 is placed by **2027-01-15** (JLCPCB dock, scribe
and IOB boards by 2027-01-20); trigger: any such order not shipped by 2027-01-25 (risk R11).

**MV — Visual mock-up freeze (2027-03-07) · [MCORE-122](https://plane.raybello.com/voltpak/browse/MCORE-122/)** (design gate, owner decision 35; releases no unit)
Purpose: the whole cell exists as an accurate 3D model so marketing renders (Blender, SolidCraft) can be made while development continues.
Exit criteria: every hardware unit (`kind` hardware or electronics in `00-program/units.yaml`) has approved requirements (01-requirements gate passed) and committed CAD exported per ADR-0018; exterior-visible parts (frame, enclosure, arm, stations, tools) accurate in shape and position; internals of M4-gate units may be envelope-accurate (true outer size and mounting interfaces); the full cell assembles automatically into STEP + GLB (`tools/assemble_cell.py`, CI workflow `cell-render`) with 0 placement warnings; per-part material/colour data present (`00-program/layout/materials.yaml`); owner signs `00-program/gates/MV.md`.

**M3 — Cell integrated (2027-03-21) · MCORE-18**
Deliverables: FRM-BAS, FRM-ENC, ELC-PWR, ELC-IOB, FW-IO released; ARM-INT, ARM-ATC, ARM-WEE, ARM-RCK, WIO-CAS, WIO-PAL released; WET-BNC automated; SW-ORC runs transfer recipes. Evidence: 20 transfer cycles log, 50 tool swaps log, interlock test matrix pass.

**M4 — End-to-end v0 (2027-04-18) · MCORE-19**
Deliverables: PRS-T2P, PRS-T3D, PRS-T4N, CUR-HOT (cure profile verified), FDR-TAP/TRY/UPC, ELC-TMB released; PRC-RCP v1; TV-1 built unattended, meaning zero touches from cassette load to report **with an operator present** (owner decision 37); no unattended chemistry before the M5 safety sign-off (SAF-HAZ). Evidence: run record, placement error plot, probe report, cycle time.

**M5 — Freeze (2027-05-16) · MCORE-20**
Deliverables: all units Released; 10 consecutive TV-1 runs at ≥ 80 % net yield; TV-2 demonstrated; SAF-HAZ closed; BOM cost vs SYS-022; tag `v1.0-rc1`.

**M6 — Go-to-market (2027-06-13) · MCORE-21**
Deliverables: tag `v1.0` + release bundle; kit-level beta: ≥ 2 beta sites build or buy their own parts from the bundle (no budgeted beta cells, owner decision 7) and report against M4 acceptance; manuals; pricing, website, demo video, orders open.

### 10.3 Critical path
Long-lead parts → PRS-OPT + PRS-FST + PRS-CXY → SW-VIS calibration → PRS-DCK → PRS-T1S → PRC-RCP (scribe/etch window) → ARM-INT + SW-ORC → TV-1 unattended (M4) → reliability (M5). Arm delivery and the scribe process window are the two biggest schedule risks; both are started in S01/S02.
Off the critical path but dated: gate MV (2027-03-07) needs the design (02-design gate, CAD export) of every hardware unit, so the M4 units' designs (PRS-T2P, PRS-T3D, PRS-T4N, FDR-TAP/TRY/UPC, ELC-TMB) run in S04–S06 instead of S08; only their build stays in S08. Design work never takes priority over M2 inputs (risk R33).

---

## 11. Go-to-market
* **Offer (hypotheses to validate by S06 with ≥ 10 customer interviews):**
  1. *MCore Precision Station* kit — the micron stage + microscope + tools, standalone (largest market: labs already doing manual probing, alignment, scribing).
  2. *MCore Cell* — complete enclosed cell, assembled and tested.
  3. *Process kits* — pre-coated wafers, styli, probe cards (recurring revenue). **No chemicals are shipped**: resist, etchants, solvents and epoxy are bought by the customer from local distributors with the SDS (owner decision 2026-12-13).
* **Market and compliance:** first sale as a **US R&D kit** built to **IEC/UL 61010-1**; EU after a CE file (SAF-HAZ-R04).
* **Customers:** university microsystems/physics labs, hardware start-ups prototyping sensors and chiplet-style modules, MEMS/microfluidics groups, advanced makers.
* **Pricing rule:** price ≥ 2.5 × BOM for assembled, ≥ 1.8 × for kits; validate against interview data. Recorded in `gtm/pricing.md` as an ADR.
* **Launch assets:** website, 3-minute demo video (wafer in → working blinker out), datasheet, sample run reports, open-source release (ADR-0007).
* **Beta:** kit-level, ≥ 2 friendly labs in S12 build from the release bundle with their own parts; their build time and issues feed v1.0 docs.

---

## 12. Workflow: how a swarm of agents builds this (enforced by repository structure)

### 12.1 Repository layout
```
MCore/
├── plan.md                    ← this document
├── AGENTS.md / CLAUDE.md      ← rules every agent reads first
├── 00-program/                ← requirements, ICDs, ADRs, BOM, risks, gates, layout/ (cell placements, materials), units.yaml, people.yaml, fab-routes.yaml
├── stations/
│   ├── precision-station/units/{metrology-frame,coarse-xy-stage,fine-stage,vacuum-chuck,microscope,tool-dock,tool-scribe,tool-probe,tool-dispense,tool-nozzle}
│   ├── arm-station/units/{arm-integration,tool-changer,wafer-end-effector,tool-rack}
│   ├── wafer-io-station/units/{cassette-load-port,prealigner}
│   ├── coat-station/units/{spin-coater}
│   ├── wet-station/units/{wet-bench,extraction-containment}
│   ├── cure-station/units/{cure-hotplate}
│   └── feeder-station/units/{tape-feeders,die-tray-holder,up-camera}
├── platform/
│   ├── frame-enclosure/units/{base-frame,enclosure,cell-stand}
│   ├── electronics/units/{power-safety,motion-controllers,station-io-board,test-measurement-board}
│   ├── firmware/units/{motion-firmware,io-firmware}
│   ├── software/units/{orchestrator,vision,cam,operator-ui}
│   ├── process/units/{recipes,test-vehicles}
│   └── safety/units/{hazard-analysis}
├── gtm/                       ← docs, pricing, launch
├── templates/unit/            ← what scaffold.py copies
├── docs/img/                  ← mcore-cell.png, the CI-rendered cell (README image)
└── tools/                     ← scaffold.py, gate_check.py, unit.py, render.py, assemble_cell.py
```

### 12.2 Unit lifecycle (one folder per unit, one Plane item per unit)
```
<unit>/
├── unit.yaml              id, name, plane (MCORE-n), stage, owner, gate, fab routes, depends_on
├── README.md
├── 01-requirements/       requirements.md (copied from plan.md), GATE.md
├── 02-design/             design.md, cad/ (hardware: cad/export/<UNIT>.step + .glb, ADR-0018), calcs/, bom.csv, img/, GATE.md
├── 03-review/             review.md, GATE.md   ← human approval required
├── 04-build/              build-plan.md, print/, mill/, sendcutsend/, jlcpcb/, cots/, src/, orders/, build-log.md, GATE.md
├── 05-verification/       test-plan.md, results/, GATE.md
└── 06-release/            RELEASED.md
```
| Stage (`unit.yaml`) | Plane state | Gate to leave the stage | Who may pass it |
|---|---|---|---|
| requirements | Requirements | every requirement has ID, target, verification method; dependencies listed | agent |
| design | Design | design.md answers every requirement; CAD/schematic/code skeleton committed; bom.csv valid, every row has a legal fab route and fits that route's envelope | agent |
| review | Design Review | review.md lists findings and their resolution | **human only** (`approved_by` ∈ `00-program/people.yaml` humans) |
| build | Build | build-log.md complete; orders placed (human); parts made; code compiles | agent (human for physical work) |
| verification | Verification | test-plan.md covers **every** requirement ID; results for each, pass/fail; failures have an issue | agent drafts, human confirms physical measurements |
| released | Released | RELEASED.md with version, git tag, and pointer to the release bundle | owner |

`tools/gate_check.py` (pre-commit hook + GitHub Action) fails the build if:
1. a unit has content in a stage folder beyond its current stage;
2. any earlier stage's `GATE.md` is not `status: passed` with `approved_by`, `date` and `evidence`;
3. the review gate was approved by anyone not listed as a human;
4. `bom.csv` uses a fab route not in `00-program/fab-routes.yaml`, or a part exceeds that route's envelope;
5. verification does not trace every requirement ID;
6. `unit.yaml` is missing its Plane ID or has an unknown stage;
7. a PR title or branch lacks a `[MCORE-n]` reference (CI only).
8. a recipe in `platform/process/units/recipes/02-design/recipes/` or SW-ORC `mcore_orc/recipes/` has `status: frozen`
   without `signed_by` a human in `00-program/people.yaml` (PRC-RCP-R06; CODEOWNERS also requires the owner there).

### 12.3 Plane conventions
* **Modules** = stations/platform areas (14). **Epics** = `[EPIC]` parent items, one per module. **Units** = child items labelled `type:unit`; their **state is the unit stage**. **Gates** = `[GATE] Mx` items labelled `type:gate`, due on the gate date. **Tasks** = children of a unit, labelled `type:task`, sized to ≤ 1 day of agent work.
* **Cycles** S01–S13 hold the items planned for that sprint; at sprint end unfinished items are transferred to the next cycle.
* **Labels:** `disc:*` discipline, `fab:*` route, `agent:ready` (claimable), `agent:needs-human` (purchase, sign-off, physical work, measurement), `critical-path`.
* **Intake:** anything an agent discovers that is not its task (bug, risk, idea) goes to Plane Intake, not into its PR.
* **Suggested saved views (create in the UI):** *Agent-ready* `label = agent:ready AND stateGroup IN openStates() AND hasNoAssignee()`; *Needs human* `label = agent:needs-human AND stateGroup IN openStates()`; *Critical path* `label = critical-path AND stateGroup IN openStates()`; *This sprint* `cycle IN activeCycle()`; *Overdue* `isOverdue()`.

### 12.3a Owner action track (things only the owner can do)
Everything the owner must do personally lives in **one separate track** so it never mixes with agent work: the Plane module **`★ OWNER · My next actions`** (id `f183fed4-1898-46c0-842a-a6ec2556a4f6`). It holds only: placing orders and spending money, sending quote requests, supplier calls, physical work (printing, milling, assembly, measurement), signing `03-review` / `06-release` gates and `00-program/gates/Mx.md`, accepting ADRs, and go-aheads for sprints.

**When an agent needs the owner, it must:**
1. Create a new work item (do not reuse its unit item) with:
   * **Title:** `[YOU] <verb> <object>` — one action, imperative, e.g. `[YOU] Order granite plate 12x12x2 in (McMaster)`, `[YOU] Design review: fine stage (MCORE-24)`.
   * **Label:** `owner-action` (id `953cae9b-f19c-4668-a871-6a643edef8be`); add `critical-path` if a gate depends on it.
   * **Assignee:** Ray (member id `2941e479-6ca5-4e7c-8f11-8a6af8c2d34a`). **State:** Ready. **Priority** and **due date:** the latest date that keeps the schedule.
   * **Module:** add it to `★ OWNER · My next actions`. No parent; it is not part of any epic.
   * **Description:** what to do, the exact repo file(s) or link (order draft, design folder, RFQ text), any choice to make with the agent's recommendation, and **"Done when: …"**.
2. On its own unit item: set state **Blocked**, add `agent:needs-human`, and comment `Waiting on owner: MCORE-<n>` with the new item's ID.
3. Not duplicate: before creating, list the OWNER module and update an existing open item instead if it already covers the action.

**When the owner is done:** the owner comments the result (quote, answer, approval) on the `[YOU]` item and moves it to **Released** (or Cancelled). The agent (or the Project Manager bot) then reads the comment, applies it to the unit, and moves the unit item out of Blocked.

The owner works from that module alone; suggested saved view in the UI: *My actions* `label = owner-action AND stateGroup IN openStates()` sorted by due date.

### 12.4 GitHub ↔ Plane linking
* Branch: `MCORE-<n>-<slug>` (e.g. `MCORE-24-fine-stage-design`).
* Commits: subject starts with `[MCORE-<n>]`.
* PR title: `[MCORE-<n>] <unit> · <stage>: <summary>`; body links the Plane item URL. Plane's GitHub integration links PRs, branches and issues to the item from the `[MCORE-n]` reference.
* One PR per unit per stage transition (plus small fix PRs). The PR that passes a gate also updates `unit.yaml` stage and the agent moves the Plane item to the next state.
* `CODEOWNERS` makes the owner a required reviewer on every `03-review/GATE.md`, `06-release/`, `00-program/gates/` and `plan.md`.

### 12.5 Agent operating rules (summary; full text in `AGENTS.md`)
1. Claim an `agent:ready` item: assign yourself, move it to its stage state, comment the branch name.
2. Work only inside that unit's folder (plus `00-program/` for ICD changes via a separate PR).
3. Never place orders, spend money, approve a review gate or mark released.
4. Every claim in a design gets a number and a source or a calculation in `02-design/calcs/`.
5. Leave a Plane comment at least daily while working: what changed, what is next, blockers.
6. When blocked on a human, create a `[YOU]` item in the owner action track (12.3a), then set your item to Blocked, add `agent:needs-human`, and comment the `[YOU]` item's ID.

---

## 13. Top risks (full register in `00-program/risks.md`)
| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| R1 | reBot arm lead time or SDK gaps delay M3 | M | H | order at M0; simulator-first driver; fallback: manual hand-off fixtures keep M1/M2 independent |
| R2 | Scribe process window not reaching 20/20 µm yield | M | H | start DOE in S04 on TV-0; alternatives: harder resist, sharper tip, direct metal scribing of thin Au |
| R3 | Printed MVP fine stage drifts with temperature | H | M | PETG + enclosure + warm-up; milled version in S06–S10 |
| R4 | Cheap 50 mm stages have poor straightness/backlash | M | M | closed loop on linear encoders; vision correction; spare stages |
| R5 | Thin-film trace resistance too high for power nets | H | M | 200 nm Au, ≥ 500 µm power traces (200 µm gives 12 %, calc D2), CAM resistance check; plating in v1.2 |
| R6 | Chemical safety / compliance blocks sale | M | H | spin processing (ml volumes), extraction interlock, SAF-HAZ early; sell as research-use kit |
| R7 | Placement field limited by nozzle offset | H | L | TV designs within 20 × 20 mm; v1.1 100 mm stages |
| R8 | Six months is aggressive for a 45-unit system | H | H | strict gates; precision station first (sellable on its own); cut WIO prealigner/feeders to manual if behind at M3 |
| R9 | Agent output quality (wrong numbers, unverified claims) | M | H | gate checks, human design review, calcs required, measured verification |
| R10 | Carvera envelope smaller than a needed part | M | M | split parts with dowel registration; JLCPCB CNC fallback; the raised bridge columns (≈ 394 mm) go to JLCPCB CNC or SendCutSend, whichever is cheaper (decision 22) |
| R11 | Chinese New Year (2027-02-06) stops China-sourced parts for M2/M3 | H | M | place every China-sourced M2/M3 order by 2027-01-15, JLCPCB by 01-20; stock spares (10.2 M2) |
| R13 | Acetone vapour above the LEL in the wet sub-enclosure | M | H | solvent only with airflow proven in the hardware WET PERMIT chain, no ignition source in the vapour space, 30 s purge (WET-BNC-R07/R08, WET-EXH-R06) |

| R33 | Pulling the M4 units' design into S04–S06 (gate MV) takes agent and owner review time from M2/M3 | M | M | M2/M3 work first; M4 designs may be envelope-accurate inside; MV slips before M2/M3 do |

R11–R33 are in `00-program/risks.md` (PR #1); the three above are the ones that change this plan.

---

## 14. Owner decisions
| # | Decision | Status |
|---|---|---|
| 1 | Arm: reBot **B601-DM** (24 V) | **Decided 2026-12-13** |
| 2 | Wafer film stack: Cr 10 nm / **Au 200 nm** on 1 µm thermal oxide | **Decided 2026-12-13** |
| 3 | Resist: S1813-class positive resist used purely as a scribe mask | Default; change via ADR if PRC-RCP finds better |
| 4 | Long-lead order list and budget range in section 9 | **Approved 2026-12-13** (each order still placed by the owner) |
| 5 | Carvera Air work envelope: 300 × 200 × 130 mm | **Confirmed 2026-12-13** |
| 6 | **Open source** (ADR-0007): hardware CERN-OHL-W-2.0, firmware/software MIT (matches the upstream MicroManipulatorStepper licence), docs CC BY 4.0 | **Decided 2026-12-13** (licence split is the default; owner may change) |
| 7 | M6 beta is **kit-level**: beta sites buy or build their own parts (no budgeted beta cells) | **Decided 2026-12-13** |
| 8 | Wafer order raised from 25 to **40** (program needs ~37, see PR #1) | **Superseded 2026-12-13** by #24 |
| 9 | Fine-stage chuck seat sits ≈ 220 mm (ICD-08: 227 mm) above the granite: **raise the bridge** to fit the stack (PRS-MFR-R03, ICD-08) | **Decided 2026-12-13** |
| 10 | Tool dock and arm tool changer use a **12-pin** connector, plus a separate **20-pin** probe-card connector at the dock (PRS-DCK-R04, ARM-ATC-R03, PRS-T2P-R04, ICD-02, ICD-04) | **Decided 2026-12-13** |
| 11 | Cell power limit **1.5 kW** (was 1.2 kW) (SYS-018, ELC-PWR) | **Decided 2026-12-13** |
| 12 | Cell mass cap **130 kg** (was 90 kg) (SYS-024, FRM-BAS-R04) | **Decided 2026-12-13**; superseded 2026-12-14 by #34 |
| 13 | Isolation test accuracy relaxed to **±10 % at 1 GΩ** (SYS-009, ELC-TMB) | **Decided 2026-12-13** (default accepted) |
| 14 | First sale as a **US R&D kit to IEC/UL 61010-1**; **no chemicals shipped** (section 11, SAF-HAZ-R04) | **Decided 2026-12-13** (default accepted) |
| 15 | Compressed air supply **5 bar** (ICD-07) | **Decided 2026-12-13** (default accepted) |
| 16 | Wet-zone make-up air drawn **from the room**, not from the HEPA FFU (FRM-ENC-R03, WET-EXH-R05) | **Decided 2026-12-13** (default accepted) |
| 17 | Wafer RFQs sent to **two routes** (full-stack supplier; oxide wafers + separate Cr/Au deposition); choose on the quotes | **Decided 2026-12-13** |
| 18 | Arm bought from the **Seeed US warehouse** ($1 694.99 + $59 power adapter kit) | **Decided 2026-12-13** |
| 19 | Granite: custom **12 × 12 × 2 in** plate (PRS-MFR-R01) | **Decided 2026-12-13** |
| 20 | Stage micrometer: 50 mm with **0.1 mm** divisions, ≤ ±1 µm certificate | **Decided 2026-12-13** |
| 21 | Coarse stages must be **ballscrew 0601, 1 mm lead, rated ≥ 4.9 kg** (PRS-CXY); owner confirms with PBC by phone before ORD-002 | **Decided 2026-12-13** (order pending the call) |
| 22 | Raised PRS bridge columns (≈ 394 mm) made by **JLCPCB CNC or SendCutSend, whichever quotes cheaper**, not split on the Carvera (PRS-MFR-R03, section 5.1) | **Decided 2026-12-13** |
| 23 | PRS-MFR mass limit raised from 25 kg to **30 kg** (PRS-MFR-R07) | **Decided 2026-12-13** |
| 24 | Wafers **40 → 19, two batches** (supersedes #8; batch make-up changed by #25). Batch 1: 10 bare 4-inch prime N-type <100> SSP low-resistivity Si (bought, Amazon.ca, about $46 each), scribe-tool trials only. Batch 2: **9** wafers, one Cr/Au deposition lot (first set at 10), with 0.5–1 µm thermal oxide, then Cr 10 nm / Au 200 nm (RFQ-01, RFQ-02a/02b at qty 9). More wafers (about 28, calc W4) bought around M3–M4 once yield is known (section 9, R20) | **Decided 2026-12-13**; amended by #25 |
| 25 | Batch 2 is made from our own wafers (amends #24): its 0.5–1 µm oxide comes from a **thermal-oxidation service** on bare wafers, not bought oxidised wafers (RFQ-02a is an oxidation-service RFQ; RFQ-01, RFQ-02b, ORD-007 adjusted). **9 of the 10** stonylab wafers bought become batch 2; **1 stays bare** for scribe trials; more bare wafers are bought later for PRS-T1S (need-by 2027-01-25, W5). The $45.99 price is **CAD**: CAD 459.90 = USD 320.00 at 1.4371 CAD per USD (Bank of Canada, 2026-12-11; W0) | **Decided 2026-12-14** |
| 26 | **plan.md v1.1 signed** by the owner (Ray Bello): it is the baseline for gate M0; later changes go through a new plan version with a change-log row; SYS changes follow the change control in `00-program/requirements/system-requirements.md` | **Signed 2026-12-14** |
| 27 | PRS-CHK-R03: wafer **edge** located by fixed PEEK locators; the flat is not located mechanically, its angle comes from the prealigner chain (ADR-0016) | **Decided 2026-12-13** (PR #15 Q3) |
| 28 | PRS-CHK-R05: chuck fiducials on the **seat face** within the coarse-stage reach, not on the rim | **Decided 2026-12-13** (PR #15 Q4) |
| 29 | ICD-03: "≥ 8 mm proud" applies inside the paddle footprint only; paddle root bar at **y ≤ −44 mm** in Fp (binding on ARM-WEE) | **Decided 2026-12-13** (PR #15 Q1, Q2) |
| 30 | PRS hand-off: paddle enters along deck +Y from the front, **flat faces deck +Y**; tool dock empty during a wafer hand-off | **Decided 2026-12-13** (PR #15 Q5) |
| 31 | ICD-07: Ø 0.3 mm restrictor on the pump side of V1, V1 a 3/2 exhausting valve (wafer-present sensing and release) | **Decided 2026-12-13** (PR #15 Q8) |
| 32 | ICD-08: chuck magnet preload raised from ≈ 4 N to **8 N** (stiffness) | **Decided 2026-12-13** (PR #15 Q6) |
| 33 | PRS-CHK-R01 flatness verified by the microscope autofocus map; no optical flat bought | **Decided 2026-12-13** (PR #15 Q7) |
| 34 | Cell mass: adopt **scenario (c)** of `00-program/requirements/calcs/mass_reduction_study.md` (supersedes #12). SYS-024 raised **130 → 170 kg**; enclosure panels **4 mm solid PC** on the doors and wet-door window, **6 mm two-wall PC** elsewhere (FRM-ENC-R01); **compressor off the cell**, 5 bar(g) air supplied at the cell inlet (ICD-07); FRM-BAS feet ≥ 150 kg each (R04); design-to-mass caps FFU 3.5, arm riser 0.8, WET-EXH 7, PSUs 5, PC 1 kg. Alternatives (a) meet 130 kg (137.0 kg high, still over) and (b) keep every requirement (175.0 kg, 185 kg cap) rejected (ADR-0017) | **Decided 2026-12-14** |
| 35 | **Visual mock-up phase:** new design gate **MV** at the end of S06 (2027-03-07, [MCORE-122](https://plane.raybello.com/voltpak/browse/MCORE-122/)): all hardware requirements and 3D models confirmed so the full cell can be built in Blender or SolidCraft for marketing renders while development continues; the M4 units' design (not build) moves to S04–S06; CAD conventions ADR-0018 (mm, Z up, bench frame, per-unit STEP + GLB exports, `00-program/layout/placements.yaml` and `materials.yaml`); the assembled model, auto-rendered by CI, is the project image at the top of `README.md` | **Decided 2026-12-14** (owner request) |

| 36 | **Arm stop and development mode (SYS-016):** the arm alone gets a **Cat 1** stop; the front doors stay **locked until the arm is parked**; a **development mode**, selected in the desktop software but enabled only by a **hardware key switch**, lets the arm run with a door open at **≤ 250 mm/s** with a **hold-to-run** enabling button, every use **logged**, and the **wet/chemistry permit never available** in that mode (safety in hardware, ADR-0014). Recorded in ADR-0019 | **Decided 2026-12-14** (owner, SAF-HAZ design review) |
| 37 | M4 "TV-1 built unattended" = **zero touches with an operator present**; **no unattended chemistry before the M5 safety sign-off** (10.2) | **Decided 2026-12-14** (owner, SAF-HAZ design review) |
| 38 | **One hotplate:** CUR-HOT (rated 200 °C) does the resist soft bake and the epoxy cure; **CTS-HOT is dropped** (one station less, ≈ 3 kg and $60–130 saved; cure → soft-bake cool-down in the cycle; clean step between epoxy and resist). ADR-0021 | **Decided 2026-12-14** (owner, ARM-INT design review Q5, PR #34) |
| 39 | **ELC-PWR design accepted for the prototype** (≈ $2 705 and 9.48 kg at review; $2 955 and 9.50 kg after the Project Manager's Q3 second SF-13 detector and the CUR-HOT-owned SSR/bimetal): ELC-PWR mass cap 5 → 10 kg (ADR-0017 amendment note 1); section 9 Electronics updated; ELC-PWR listed first for the gate MV cost-down study | **Decided 2026-12-14** (owner, ELC-PWR design review Q1, PR #54, [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) |
| 40 | **Wet extraction is site-supplied to an MCore spec** (WET-EXH-R02 becomes a site interface: ≥ 148 m³/h at ≥ 95 Pa at the cell outlet flange, no brushes, ≥ IP54, at the discharge end, chemically resistant, bonded); the airflow switch, WET PERMIT, purge and LEL limits stay in the cell. Prototype fan AC Infinity Cloudline PRO S4 (IP44, plastic not published) accepted as a prototype risk with mitigations (identify the plastic, acetone coupon or 50-cycle inspection, quarterly inspection). ADR-0022 | **Decided 2026-12-14** (owner, WET-EXH design review Q3, PR #50) |

Decisions 11–13, 23, 27 and 34 relax targets; PGM-RSK (MCORE-63) records each in an ADR (27: ADR-0016; 34: ADR-0017). Decision 35 (CAD conventions, cell assembly) is recorded in ADR-0018. Decision 40 relaxes WET-EXH-R02 and is recorded in ADR-0022. Decision 36 is recorded in ADR-0019 (it relaxes SYS-016's Cat 0 for the arm only). Decision 38 is recorded in ADR-0021.

---

## Appendix A — Plane map
Project MCORE, id `0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c`.
Epics MCORE-1 … 14 · Gates MCORE-15 (M0) … 21 (M6) · Units MCORE-22 … 60 · Program units MCORE-61 … 65.
The authoritative unit ↔ Plane ↔ folder mapping is `00-program/units.yaml`.
