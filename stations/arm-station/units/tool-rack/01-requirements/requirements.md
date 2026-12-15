# ARM-RCK · Tool rack — Requirements

| | |
|---|---|
| Unit | ARM-RCK, Plane: [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) (ARM-RCK), gate M3 |
| Source | plan.md v1.2 6.2.4 (R01–R04, controlled copy below, targets unchanged), refined here with R05–R19 |
| Interfaces | ICD-04 §4.3 (ATC-TP tool plate, interface T, Fm frame), §4.6 (rack interface), §4.7 (plate 60 mm from C on docking tools); ICD-02 §2.3 (tool envelope), §2.8 (rack cradle), §2.10; ICD-01 §1.3 (RCK zone), §1.4 (type P fixing), §1.5 (keep-outs); ICD-06 (IOB inputs); ICD-09 (5 V / 24 V) |
| Inputs | ARM-INT design (PR #34: model, rules, slot allocation); ARM-ATC design (PR #58: ATC-TP Ø50 + 3 lugs to Ø56, master Ø60 to z −6.1 under T with the lug inserts, keep-out Ø49 to z −7.0, release only on PRESENT, R16); ARM-WEE design (PR #61: fork collar with 3 rack vees r 40 at 40/140/230° in Fm, 10.8 mm under T, slot 5 at yaw 90, hanging bay; intake [MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/)); CUR-HOT design (PR #53: corner release, slots 4/5, hot lid); FRM-ENC scene (PR #56); PRS-DCK side slide-in redesign keeps the plate 60 mm from C and the 80 × 80 envelope (coordinator, 2026-12-14) |
| Author | agent:claude-arm-rck, 2026-12-14 |

Verification: T test, A analysis, I inspection, D demonstration. "Tool" = scribe (PRS-T1S), probe (PRS-T2P), dispense
(PRS-T3D), nozzle (PRS-T4N), wafer fork (ARM-WEE), spare. "Docking tool" = the four PRS tools and the spare.
Fm = the ARM-ATC tool-plate frame (origin at interface T on the plate axis, +Z up toward the master, +Y = pin-1 side =
toward C on docking tools and toward the hanging paddle on the fork).

## Requirements from plan.md 6.2.4 (targets unchanged)

| ID | Requirement | Target | Interface | Ver. |
|---|---|---|---|---|
| ARM-RCK-R01 | Slots | 6 slots: scribe, probe, dispense, nozzle, wafer fork, spare; each a kinematic cradle with presence sensor. **Owner decision 2026-12-14: 5 slots, the spare is removed** (scribe, probe, dispense, nozzle, wafer fork); plan.md 6.2.4 copy through PGM-REQ ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)) | ICD-02 §2.8, ICD-04 §4.6 | T |
| ARM-RCK-R02 | Extras | dispense purge cup, nozzle cleaning brush, scribe tip inspection target | — | D |
| ARM-RCK-R03 | Build | SendCutSend base + printed cradles with steel vee inserts | plan.md 5.1 | I |
| ARM-RCK-R04 | Position | in the RCK zone x 155–395, y 185–435 **less the corner x < 260, y > 338** (CUR-HOT) (ICD-01 §1.3): 5 cradles at ≥ 80 mm pitch, ≤ 120 mm high, tool-plate tops at deck z 200; slot plate centres (195, 305), (275, 305), (355, 305), (355, 225), (275, 225) (v1.2 row 34; slot 6 dropped with the spare tool, [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)). The design proposes new slots and plate heights (design Q1, Q2) | ICD-01 §1.3, §1.5 | I |

## Refinements added by this unit (no plan target weakened)

| ID | Requirement | Target | Source / interface | Ver. |
|---|---|---|---|---|
| ARM-RCK-R05 | Rack interface in the tool-plate frame | every cradle holds its tool only through features defined in Fm (never through a tool body): 3 radial 90° vees r 40 at 40/140/230° on collar tabs under the ATC-TP plate, collar underside at z −10.8 (the ARM-WEE pattern, one standard for all 6 tools). No cradle part inside the ARM-ATC master envelope (Ø60 down to z −6.1) plus 2 mm, or inside the Ø49 tool keep-out | ICD-04 §4.3, §4.6 (change proposed); ARM-WEE R16; coordinator rule 2026-12-14 | I, A |
| ARM-RCK-R06 | Re-seat repeatability | plate centre within ±0.1 mm and plate rotation within ±0.3° of its mean over 20 place / pick cycles | ICD-02 §2.8 (±0.1 mm); ARM-ATC-R13 capture ±1.5 mm / ±2° | T |
| ARM-RCK-R07 | Capture | passive lead-ins: a tool put down up to ±1.5 mm off in any horizontal direction and ±2° about its axis seats in its vees without binding | DR-03; ARM-INT worst hand-off error 0.78 mm / 0.36° | A, T |
| ARM-RCK-R08 | Retention | every parked tool stays seated (no vee lifts) under its own weight with factor ≥ 2 on tipping, and under a 0.5 g horizontal bump in any direction; for a docking tool of ≤ 250 g with its centre of mass up to 65 mm toward Fm +Y (ICD-02 §2.3, §2.10) | ICD-02 §2.3, §2.10; DR-02 (preload) | A, T |
| ARM-RCK-R09 | Pick and place forces | the arm lifts a tool out with ≤ 10 N axial (the ARM-ATC clamp holds ≥ 110 N; B601-DM rated payload 1.5 kg = 14.7 N); no rack actuator or unlatch step | ARM-ATC R01; ARM-INT-R08 | A, T |
| ARM-RCK-R10 | Presence sensing | each slot reports PRESENT without touching the tool, true when the tool is seated, false when its collar is ≥ 3 mm above the seat or the slot is empty; open-drain digital output at 5 V logic to ELC-IOB; ≤ 25 mA per slot | ARM-ATC R16 (unlatch only on PRESENT); ICD-06; ICD-09 | T |
| ARM-RCK-R11 | Arm reach and clearance | every pick and place path (master empty: approach 60 mm → T; with the tool: T → lift 60 mm; place is the reverse) at every slot meets the ARM-INT rules with the real rack bodies and all other tools parked: arm links ≥ 10 mm from the rack, master + carried tool ≥ 5 mm from the other slots' cradles and parked tool envelopes on the vertical pick path (ARM-INT leaves the tool's clearance within its own station to the ICDs; design Q2c), everything ≥ 20 mm from other stations, ≥ 30 mm from the walls, joint margin ≥ 10°, σ_min ≥ 0.10, 2 mm steps with continuous IK. Every other station's hand-off path keeps ≥ 20 mm from the rack and the parked tools | ARM-INT study rules; CTS-SPN review Q1 rule; ARM-ATC R11 | A |
| ARM-RCK-R12 | Parked tool envelopes | each parked tool (docking: 80 × 80 body around C 60 mm from the plate axis plus the working arm to 126 mm; fork: its ARM-WEE CAD) stays ≥ 5 mm from every other parked tool envelope and cradle (static; the carried tool keeps ≥ 10 mm along every path, R11), ≥ 20 mm from other stations and outside the r 100 arm-base keep-out | ICD-02 §2.3, §2.10; coordinator 2026-12-14 (scribe arm reaches the optical axis, 120 mm); ICD-01 §1.5 | A |
| ARM-RCK-R13 | Hot surfaces | rack parts and parked tools ≥ 43 mm from the CUR-HOT hot surfaces (lid closed and open, plate); no printed part within 30 mm of a surface > 60 °C | CUR-HOT design Q1 (PR #53); DR-06 | A |
| ARM-RCK-R14 | Mass | rack without tools ≤ 4.0 kg | ICD-01 §1.3 (TBD-ARM-RCK) | I |
| ARM-RCK-R15 | Station fixing | 3-2-1 per base plate on the deck grid: 1 locating pin, 2 M6 clamp bolts, 3 contact pads (PM review round 1, 2026-12-15, replaces full ICD-01 §1.4 type P on the small plates); a refitted plate gets its slot re-taught | ICD-01 §1.4; DR-02; ARM-INT-R04 | I, T |
| ARM-RCK-R16 | Electrical safety | ≤ 24 V DC everywhere on the rack (DR-10); sensors powered at 5 V from ELC-IOB, current-limited; no exposed live parts; magnets ≤ N52 Ø8 class with no pinch point that a hand can reach while the arm works (cell closed) | DR-10; IEC/UL 61010-1 (ADR-0020); ICD-09 | I |
| ARM-RCK-R17 | Fabrication (rev 1) | made parts milled on the owner's Carvera Air where they fit (route mill-carvera: 300 × 200 × 130 mm, 6061 / brass / POM / PEEK / HDPE, 1/8 in shank tools, pockets ≤ 4 × tool diameter); larger flat parts SendCutSend; PCBs JLCPCB; no fiberglass parts | AGENTS.md 3b (owner rule 2026-12-14); plan.md 5.1 | I |
| ARM-RCK-R18 | Extras positions | the purge cup, the nozzle brush and the scribe tip target are inside the rack, reachable with the tool on the arm under the R11 rules, ≥ 10 mm from the parked tools | R02; ARM-INT rules | A, D |
| ARM-RCK-R19 | Cost | BOM within the ARM-RCK allocation (`00-program/bom/cost-allocations.md`) or raised as an owner question | AGENTS.md 4a; SYS-022 | I |

## Dependencies

| On | What ARM-RCK needs | Status |
|---|---|---|
| ARM-ATC ([MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/)) | ATC-TP geometry, master envelope, unlatch only on PRESENT (R16) | design + review passed (PR #58), build |
| ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)) | fork collar vees, rack pose, hanging bay ([MCORE-187](https://plane.raybello.com/voltpak/browse/MCORE-187/)) | design + review passed (PR #61), build |
| PRS tools (PRS-T1S [MCORE-28](https://plane.raybello.com/voltpak/browse/MCORE-28/), PRS-T2P [MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/), T3D, T4N) | carry the R05 rack collar under their ATC-TP plate; keep the rack columns free | ICD-04 §4.6 change (design Q) |
| ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)) | model and rules; taught rack poses | design passed (PR #34) |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | 6 digital inputs, 5 V for 6 sensors | expansion-board intake (design Q) |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-01 §1.3 / §1.5, ICD-04 §4.6, ICD-02 §2.8, plan 6.2.4 copies | design Qs |

## Open questions

| # | Question | Raised as |
|---|---|---|
| RQ1 | R04 "≤ 120 mm high" and "plate tops at z 200" cannot both hold for a cradle that seats the tool under its plate: the seat is 10.8 mm under T (deck z 189). The rack body stays ≤ 120 mm except one post and yoke per slot that reach z 186.4 inside the slot. | design Q1 (PM), PGM-REQ intake [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) |
| RQ2 | R04 slot positions assumed tools centred under their plates (ARM-INT, before the 60 mm bracket of ICD-04 §4.7). With the bracket, docking tools hang 20–126 mm off their plate axes and the 6 slots do not fit at the listed positions. | design Q2 (PM), PGM-REQ intake [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) |
| RQ3 | R03 "printed cradles with steel vee inserts" is overtaken by the owner's Carvera rule (AGENTS.md 3b) and by R05 (vees on the tools, as ARM-WEE built them). | design Q3 (PM), PGM-REQ intake [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/) |

The requirements gate does not wait for these answers: each is raised as a Plane intake item for PGM-REQ and answered
in the design (`02-design/design.md` §11).
