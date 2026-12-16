# ICD-04 · Arm flange ↔ tool changer ↔ tools

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Arm flange: ARM-INT (MCORE-32, reBot B601-DM). Changer master and tool plate: ARM-ATC (MCORE-33). Tools: ARM-WEE, PRS-T1S, PRS-T2P, PRS-T3D, PRS-T4N |
| Satisfies | DR-02, DR-03, DR-09, DR-12; ARM-ATC-R01…R06; ARM-INT-R08; PRS-T4N-R05 |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` sections C3, C4 |

## 4. Definition

### 4.1 Stack
```
   reBot B601-DM wrist flange      (interface F, owned by the arm vendor)
        │  adapter plate (milled 6061), ARM-ATC
   ┌────┴──────────────┐
   │  MASTER (arm side) │  servo bayonet ring, 3 locating pins, 12 (or 8) spring pins, 2 air ports
   └────┬──────────────┘
        │  interface T (this ICD, identical on every tool)
   ┌────┴──────────────┐
   │  TOOL PLATE        │  3 radial slots, bayonet lugs, contact pads, 2 port bosses, ID resistor
   └────┬──────────────┘
        tool body (fork paddle / scribe / probe / dispense / nozzle)
```
Every tool that the arm carries, the rack holds or the dock receives carries the same tool plate (ICD-02 §2.3 mass ≤ 250 g includes it).

### 4.2 Interface F: arm flange
| Item | Value | Status |
|---|---|---|
| Flange bolt pattern, pilot, thread | **TBD-ARM-INT. UNVERIFIED.** No public drawing was found in the Seeed wiki or datasheet search on 2026-12-13. Verify from the reBot-DevArm CAD (open source) or by measuring the delivered arm. | open |
| Gripper | The stock B601-DM gripper is removed, or the adapter clamps to its mount. Decision TBD-ARM-INT once the flange is known. | open |
| Cable routing | changer cable clipped to the arm, service loop ≥ 1 M cycles (DR-12) | binding |

### 4.3 Interface T: master ↔ tool plate
| Item | Value | Source |
|---|---|---|
| Plate | Ø60 mm, 6061, 4 mm thick (proposal) | TBD-ARM-ATC |
| Location | 3 × Ø4 h6 hardened pins on the master at 120° on an Ø40 mm circle, with 1.5 mm × 30° conical lead-in tips. The tool plate has 3 **radial** slots 4 H7 wide. Each slot constrains only the tangential direction, so the in-plane location is exactly constrained (DR-02). | ARM-ATC-R01; proposal |
| Z / tilt | 3 lapped contact pads (Ø6 mm) on the tool plate, between the slots | proposal |
| Repeatability | tool-to-flange ≤ 0.05 mm. The slot fit is H7/h6, which gives ≤ 20 µm tangential clearance per pin at Ø4 (ISO 286-2: H7 0/+12, h6 0/−8). | ARM-ATC-R02 |
| Capture | ±1.5 mm, ±2° from the pin lead-ins plus a chamfered plate rim | DR-03 |
| Latch | bayonet ring on the master driven by a small servo, 3 lugs, rotation ≤ 60° (proposal). Clamp force ≥ 3 × 0.6 kg × 2 g × 9.81 = **35 N**. | ARM-ATC-R01 (0.6 kg at 2 g, SF 3) |
| Fail-safe | self-locking: the ring cannot back-drive, through a worm or an over-centre detent, so it holds the tool with servo power off | ARM-ATC-R05 |
| Cycle life | ≥ 20 000 couple/decouple cycles | ARM-ATC-R06 |
| Mass | master + adapter ≤ 350 g, so that the heaviest tool (250 g) + changer ≤ 0.6 kg | ARM-INT-R08 |
| Master outline | **≤ Ø60 mm over its bottom 40 mm** (the PRS dock approach corridor, ICD-02 §2.9 rule 7) | PRS-DCK Q2, decided 2026-12-14 |

```
 Tool plate, view from the master side (Ø60)
                 slot 1 (90°)
                   ║
             ○ pad   ○ pad
        ⟋                     ⟍
   slot 2 ═══     ⊙ ports      ═══ slot 3     slots radial, 4 H7 wide, on Ø40 circle
   (210°)      U1 ● ● U2          (330°)
             ▪▪▪▪▪▪▪▪▪▪▪▪  contact pads 1–12 (pitch 2.54, proposal)
             ○ pad
        bayonet lugs ×3 on the rim (between slots)
```

### 4.4 Electrical pass-through
* **Decided (owner decision 10, ARM-ATC-R03):** a **12-position** pass-through with the ICD-02 §2.4 pin-out (pin 4 = θ_CS, pin 2 the long GND). A tool's signals appear on the same pin numbers on the arm and in the dock. The tool-port buffer rule of ICD-02 §2.4 applies to whichever board drives the changer's θ lines.
* The spring pins are on the master; flat gold pads are on the tool plate. The pins make contact after the locating pins engage.
* The ID pin and the resistor table are as in ICD-02 §2.7. The reader on the arm side is board B or the IOB analog input, TBD-ARM-ATC.

### 4.5 Pneumatic pass-through
* 2 ports: **U1 vacuum** (−70 kPa(g)), **U2 air** (≤ 4 bar(g)). Face seals as in ICD-02 §2.5, effective seal diameter ≤ Ø3 mm.
* The wafer fork uses U1 (paddle vacuum, ARM-WEE-R03). The nozzle uses U1 (pick) and U2 (blow-off) while on the arm, before it is docked.
* Arm-side supply tubing: 4 mm OD PU, clipped along the arm, to the ARM utility block (ICD-07).

### 4.6 Rack interface
Each tool plate also carries the ICD-02 ball set (docking tools) or simple vee pads (wafer fork). This
lets it sit in its ARM-RCK cradle (ICD-02 §2.8) — fitted with the **RCK-M05 collar**: Ø48 × 6.5 mm disc, 3 tabs with 2.0 mm vee inserts at 15°/165°/270°, collar underside at z −10.8 mm below plate top ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/), [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)) — with the master able to couple from above. Pick-from-rack
sequence: master approaches along −Z with pins aligned, couples, latches, the vacuum and ID checks pass, then it lifts.

### 4.7 Tool plate position on docking tools
On the four docking tools (scribe, probe, dispense, nozzle) the tool plate is centred **60 mm toward deck −Y from the
dock ball-circle centre C** (ICD-02 §2.10), carried on a bracket from the tool's ball plate, so the B601-DM wrist stays
28 mm clear of the PRS-OPT envelope at the dock (Project Manager decision on ARM-INT Q1, PR #34,
[MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)). The wafer fork (ARM-WEE) is not affected. Docking
motion rules: ICD-02 §2.9. Side slide-in approach is also available ([MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/), PRS-DCK PR #65): descend to Fz×−34, slide +X 34 mm with 4.5 mm lift, drop 4.5 mm; corridor is stadium-shaped (semi-circles radius 32 mm — Ø64 column — at each end of the ±X travel arc; [MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/), PRS-DCK PR #65, ICD-08 §8.7).

## 5. Verification
| Item | Method |
|---|---|
| Repeatability ≤ 0.05 mm | T: 50 couple/decouple cycles, dial indicator or camera on a tool feature |
| Clamp 35 N, fail-safe | T: pull test with the servo unpowered |
| Life ≥ 20 k | A: servo and pin datasheets; T: 2 000-cycle sample |
| Pass-through | T: continuity and ID read for each of the 6 tool codes |

## 6. Open items
| # | Item | Owner |
|---|---|---|
| 04-1 | reBot B601-DM flange drawing (UNVERIFIED) | ARM-INT |
| 04-2 | 8 → 12 pins: **closed** (owner decision 10, §4.4) | — |
| 04-3 | Bayonet servo choice and self-locking mechanism | ARM-ATC |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §4.6 RCK-M05 collar details ([MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/), [MCORE-204](https://plane.raybello.com/voltpak/browse/MCORE-204/)). §4.7 side slide-in approach note added ([MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/)). | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §4.3 master ≤ Ø60 over its bottom 40 mm; §4.4 12-pin decided, ICD-02 §2.4 pin-out; §4.7 docking-tool plate 60 mm toward −Y from C (ARM-INT Q1, PR #34; [MCORE-114](https://plane.raybello.com/voltpak/browse/MCORE-114/), [MCORE-116](https://plane.raybello.com/voltpak/browse/MCORE-116/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-13 | First full draft: stack, interface T geometry, latch, pass-through | agent:claude-pgm-req (MCORE-61) |
