# PRD · Rev A safety enable adapter ("EA") for the motion controller boards

Plane: [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/) (ELC-MCB) · unit [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/) (ELC-MCB, stage build)
Author: Project Manager, 2026-12-14 · Status: **open for design** · Reviewer: Project Manager, then the owner

This document is the complete brief for the PCB design agent (KiCad + SolidCraft). Read it fully, then read the
sources in section 3 before drawing anything. Where this PRD and a source disagree, stop and write the conflict in
`design-notes.md` section "Open questions" instead of guessing.

---

## 1. Why this board exists

The cell's safety chain (e-stop, door interlocks, safety relays in ELC-PWR) drops a 24 V **SAFETY-OK** signal when
it trips. Project rule ADR-0014 puts safety in hardware, so every motion controller board must stop its motors
when SAFETY-OK drops, without relying on firmware.

M1 uses **Rev A** motion boards: the upstream Open Micro-Manipulator v4 control board (64 × 85 mm, 2 layers) with a
Raspberry Pi Pico 2 module, three TB6612FNG driver breakouts whose STBY pins are all on net `/MotorEN` = Pico
GPIO18. Rev A has **no enable input and no fault output**. Rev B (later) has both on board.

The enable adapter gives Rev A the same safety behaviour as Rev B (ELC-MCB `revb_power_io.md` §2–§3, ICD-09 §9.3–§9.4).

## 2. Decisions already made (do not reopen)

| # | Decision | Source |
|---|---|---|
| D1 | Architecture: **Pico interposer.** The adapter sits between the Pico 2 and the v4 board's Pico footprint (A1). All 40 Pico pins pass straight through **except GPIO18**, which is replaced by `AND(GPIO18, SAFETY_OK_LOGIC)` so a dropped SAFETY-OK forces STBY low in hardware. This extends owner decision Q1 ("opto adapter on Pico GPIO26") to match Rev B and ADR-0014. | Project Manager, 2026-12-14 |
| D2 | **Fabrication: JLCPCB**, 2-layer FR4, with JLC SMT assembly for the SMD parts (basic parts preferred), shipped with the consolidated motion-board JLC order. The owner hand-solders the through-hole headers and the Pico. Carvera Air milling is **not** the route (reasons in section 8); keep the design JLC-only. | Project Manager, 2026-12-14 |
| D3 | Quantity: **5 boards** (2 needed: MCB-A and MCB-B, 3 spares); assemble SMD on all 5. | Project Manager |
| D4 | The v4 control board itself is not changed. The Pico is soldered to the adapter instead of to the v4 board. | Project Manager |
| D5 | Design review of the first layout (design-notes §9): GPIO18 pull-down **4.7 kΩ** instead of 100 kΩ (RP2350 erratum E9); fault-opto LED resistor **330 Ω** instead of 1 kΩ, GPIO27 at 12 mA drive strength; R8 stays DNP and is fitted only if bench test T-EA-03 fails (superseded by D6). EA-R03 and EA-R07 below carry the new values. | Project Manager review, 2026-12-14 |
| D6 | RP2350 erratum E9 also on GPIO26 (SAFETY_OK_LOGIC readback): **R8 = 4.7 kΩ fitted** in parallel with R5, so the SAFETY_OK_LOGIC pull-down is 3.2 kΩ and GPIO26 sees 4.2 kΩ ≤ 8.2 kΩ. Overturns the R8 part of D5. | Project Manager, 2026-12-14 |

## 3. Sources to read first (read-only)

| What | Path |
|---|---|
| v4 board facts (outline, holes, Pico GPIO map, nets) | `platform/electronics/units/motion-controllers/02-design/calcs/v4_board_facts.md` |
| v4 control board KiCad (component positions around A1, keep-outs) | `/Users/raybello/Github/MicroManipulatorStepper/electronics/control_board/ControlBoard_v1.kicad_pcb` (outside this repo, read-only; if you cannot reach it, say so and use the facts file plus the standard Pico 2 footprint) |
| Rev B enable/fault circuit this adapter copies | `platform/electronics/units/motion-controllers/02-design/calcs/revb_power_io.md` §2, §3 |
| SAFETY-OK and FAULT signal definitions | `00-program/interfaces/ICD-09-power-safety-signals.md` §9.3, §9.4 |
| Firmware pin use (GPIO18 STBY, GPIO26 enable readback, GPIO27 fault) | `platform/firmware/units/motion-firmware/04-build/src/firmware/mcore/board_config.h` |
| Board tray (stand-offs, under-board clearance) | `platform/electronics/units/motion-controllers/02-design/cad/mcb_tray.py` |
| Repo rules (stages, PRs, visuals, Plane links) | `AGENTS.md` (sections 3, 3a, 6a), `00-program/fab-routes.yaml` |
| Design rules | `plan.md` section 5.2 (DR-10: 24 V max outside the power enclosure) |

## 4. Requirements

Every requirement needs a verification line in `design-notes.md` (analysis, ERC/DRC result, or a bench test for later).

### Electrical
| ID | Requirement |
|---|---|
| EA-R01 | **Pass-through:** Pico 2 pins 1–40 connect 1:1 to the v4 A1 footprint pins 1–40, except pin 24 (GPIO18). All 8 GND pins connected and stitched. |
| EA-R02 | **STBY gating:** v4 pin 24 (`/MotorEN`, all TB6612 STBY) = `AND(Pico GPIO18, SAFETY_OK_LOGIC)` using a single-gate 74LVC1G08 (SOT-23-5 or SC-70) powered from Pico 3V3 (pin 36), 100 nF decoupling at the gate. |
| EA-R03 | **Fail-safe defaults:** GPIO18 input of the gate has a 4.7 kΩ pull-down (Pico in reset or unflashed → STBY low; was 100 kΩ, changed by D5 for RP2350 erratum E9). `SAFETY_OK_LOGIC` has a 3.2 kΩ pull-down, R5 10 kΩ ∥ R8 4.7 kΩ (was 10 kΩ, changed by D6; 24 V absent, cable unplugged or opto dead → low). No single open or missing part may enable the motors. |
| EA-R04 | **SAFETY-OK input:** 24 V nominal, **20–28 V** range (ICD-09 §9.3), drives an optocoupler LED (PC817/EL357 class, SOP-4) through a series resistor sized for **≥ 3.5 mA at 20 V and ≤ 8 mA at 28 V**; resistor power derated to ≤ 50 % of rating at 28 V. Opto transistor pulls `SAFETY_OK_LOGIC` to 3V3. Check worst-case CTR (datasheet minimum, end-of-life) still gives a logic high ≥ 0.8 × 3V3 into 10 kΩ. |
| EA-R05 | **Input protection:** reverse-polarity protection on SAFETY-OK (series diode or anti-parallel diode across the LED string) and a TVS (SMAJ28A class) across the input; withstands −28 V and +30 V continuous without damage. |
| EA-R06 | **Readback:** `SAFETY_OK_LOGIC` also goes to Pico GPIO26 (pin 31) through 1 kΩ. GPIO26 is not connected on the v4 board (check), so it does not pass through to it. |
| EA-R07 | **Fault output:** Pico GPIO27 (pin 32) drives a second optocoupler LED through 330 Ω (was 1 kΩ, changed by D5; GPIO27 at 12 mA drive strength, I_F ≈ 4.6–7.0 mA). Its transistor is an isolated open-collector output, **closed = healthy**, rated ≤ 30 V, ≤ 10 mA sink (ICD-09 §9.4). GPIO27 does not pass through to the v4 board. |
| EA-R08 | **Timing:** SAFETY-OK falling to STBY low ≤ **100 µs** worst case (opto t_off + gate). Show the calc. |
| EA-R09 | **Status LED:** one green 0805 LED lit while SAFETY-OK is present, powered from the 24 V side, not from 3V3, and not able to keep the opto on if it fails short. Optional only if it costs no safety margin; say which you chose. |
| EA-R10 | **Test points:** 24 V in, `SAFETY_OK_LOGIC`, gate output (STBY), GPIO18 pre-gate, GND. Probe-able with the board installed. |

### Connector and wiring
| ID | Requirement |
|---|---|
| EA-R11 | One locking 4-pin wire-to-board connector for the safety loom, rated ≥ 30 V / 1 A, polarised: pin 1 SAFETY_OK+ (24 V), pin 2 SAFETY_OK− (0 V return), pin 3 FAULT_C, pin 4 FAULT_E. JST XH (2.50 mm) is the default; choose another only with a reason. Same pinout on both boards. |
| EA-R12 | Provide a wiring table `wiring.md` for the harness from ELC-PWR (SAFETY-OK) and to ELC-IOB (FAULT): wire gauge, colours, crimp part, length placeholder. |

### Mechanical
| ID | Requirement |
|---|---|
| EA-R13 | Bottom side: two 1×20 2.54 mm male pin rows on the standard Pico pitch (17.78 mm between rows, 2.54 mm pin pitch) that solder into the v4 A1 footprint. Top side: the Pico 2 solders directly (castellated or header), pin 1 orientation identical to the v4 silkscreen. |
| EA-R14 | Outline as small as practical; must not collide with any v4 component, connector or mating plug around A1 (check against the v4 KiCad PCB and the TB6612 breakouts' height), keep the Pico's USB connector reachable for a cable, and not overhang the v4 board edge. |
| EA-R15 | Total added height above the v4 board ≤ 25 mm including the Pico; nothing below the adapter may touch v4 parts. |
| EA-R16 | Two mounting or retention points if the pin rows alone are not rigid enough for cable pull on the connector; otherwise justify why not. |

### Manufacturing and compliance
| ID | Requirement |
|---|---|
| EA-R17 | JLCPCB 2-layer, 1.6 mm FR4 (UL 94 V-0), 1 oz copper, HASL lead-free, green mask, white silk. Use JLC's current standard capabilities (no special processes): trace/space ≥ 0.15 mm, via ≥ 0.3 mm drill. Run KiCad DRC with JLC's rules. |
| EA-R18 | SMD parts from JLC's assembly library with LCSC numbers, **basic parts preferred**; every extended part justified. 0805 or larger passives (hand-reworkable). Through-hole headers, connector and Pico are hand-soldered and marked "owner" in the BOM. |
| EA-R19 | 24 V side and 3V3 side separated on the board: ≥ 1.0 mm creepage across each optocoupler (SELV, ≤ 30 V; keep the opto's own body gap clear of copper and silk). |
| EA-R20 | Silkscreen: "MCore EA rev A · MCORE-101", connector pin names, "24 V SELV", pin-1 marks, the board's date code. |

## 5. Folder structure and file placement (strict)

Work **only** inside this folder. Do not create, edit or delete files anywhere else in the repository, except the
one image line in section 6 step 9. Create exactly this layout; empty folders get a `.gitkeep`.

```
platform/electronics/units/motion-controllers/04-build/jlcpcb/enable-adapter/
├── PRD.md                      ← this file (do not edit; write questions in design-notes.md)
├── README.md                   ← status, one-paragraph summary, links to every output below
├── design-notes.md             ← requirement-by-requirement verification table, calcs (R04, R08, R19), part choices, open questions
├── wiring.md                   ← harness table (EA-R12)
├── kicad/
│   ├── enable_adapter.kicad_pro
│   ├── enable_adapter.kicad_sch
│   ├── enable_adapter.kicad_pcb
│   ├── sym-lib-table           ← project-local only
│   ├── fp-lib-table            ← project-local only
│   └── lib/                    ← any custom symbols (.kicad_sym) and footprints (.pretty/)
├── reports/
│   ├── erc.rpt                 ← KiCad ERC, 0 errors (warnings explained in design-notes.md)
│   └── drc.rpt                 ← KiCad DRC with JLC rules, 0 errors
├── fab/
│   ├── enable_adapter_gerbers.zip   ← JLC-ready Gerbers + drill
│   ├── enable_adapter_bom_jlc.csv   ← JLC BOM format (Comment, Designator, Footprint, LCSC)
│   ├── enable_adapter_cpl_jlc.csv   ← JLC pick-and-place, rotations checked against JLC preview
│   └── enable_adapter_bom_full.csv  ← every part incl. hand-soldered ones (ref, value, MPN, LCSC, qty/board, qty for 5, unit $, source)
├── cad/
│   ├── enable_adapter.step          ← 3D of the assembled adapter from KiCad
│   └── ea_on_v4.step                ← the adapter + Pico 2 seated on the v4 board (SolidCraft or KiCad 3D)
└── img/
    ├── schematic.pdf                ← plotted schematic
    ├── schematic.png
    ├── pcb_top.png, pcb_bottom.png  ← 2D layer views
    ├── render_top.png, render_bottom.png  ← 3D renders
    └── ea_on_v4.png                 ← adapter installed on the v4 board, isometric, with key heights in the caption
```

Names are fixed. If a tool forces another file name, rename it to the one above.

## 6. Steps

1. Read sections 1–4 and the sources. Write the requirement table in `design-notes.md` first.
2. Choose parts (LCSC numbers, stock checked). Record the choice and the reason for each.
3. Do the calcs for EA-R04, R08, R19 in `design-notes.md`, from datasheet minimum/maximum values, with links.
4. Draw the schematic. Run ERC until clean. Plot `schematic.pdf` and `.png`.
5. Lay out the PCB. Check fit against the v4 board (EA-R13…R16). Run DRC with JLC rules until clean.
6. Generate the JLC Gerbers, drill, BOM and CPL. Open them in a Gerber viewer and check the CPL rotations.
7. Export the 3D STEP, build `ea_on_v4.step` with the v4 board and the Pico 2, render the images (use `tools/render.py` if it fits, see AGENTS.md 6a).
8. Fill `README.md`: status, summary, links, estimated JLC cost for 5 boards with assembly, and every open question.
9. Branch `MCORE-101-enable-adapter`, commits starting `[MCORE-49]`. Open a **draft** PR titled `[MCORE-49] ELC-MCB · build: Rev A safety enable adapter (MCORE-101)`; body links the Plane item as `Plane: [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/) (ELC-MCB)` and embeds `render_top.png`, `schematic.png` and `ea_on_v4.png` from raw.githubusercontent.com at the commit sha. Run `python3 tools/gate_check.py` (0 violations). No AI/Claude attribution anywhere.
10. Stop. Do **not** merge, place orders, edit the master BOM, change firmware or touch other units. The Project Manager reviews the PR with the owner.

## 7. Acceptance (what the review checks)

- Every EA requirement has a passing verification line or an explained open question.
- ERC and DRC reports show 0 errors.
- STBY cannot be high unless GPIO18 is high **and** 24 V SAFETY-OK is present (check on the schematic, all failure cases).
- The adapter fits on the v4 board without collision, with the stated height.
- JLC files load in JLC's Gerber viewer and the CPL preview matches the footprints.
- BOM cost for 5 boards with assembly is stated.

## 8. Fabrication route: why JLCPCB and not the Carvera Air

| | JLCPCB (chosen) | Carvera Air, two-sided milling |
|---|---|---|
| Plated vias / through-holes | Yes | No: every via and header pin needs a rivet or a wire soldered on both sides |
| Solder mask | Yes, so SOT-23-5 and SOP-4 parts don't bridge | No; bridging risk on the gate and the optos |
| Repeatability for a safety part | Identical boards, electrically tested | Hand-made, each board different |
| SMD assembly | JLC places the SMD parts | Owner hand-places everything |
| Cost for 5 | about $2–5 PCB + about $10–20 assembly, shipping shared with the motion-board order | Copper-clad stock and end mills only, but hours of machine and rework time |
| Lead time | about 1–2 weeks with the board order (before Chinese New Year, order by 2027-01-15) | Same day |

The adapter carries the safety enable for the motors, so repeatability and a solder mask matter more than the
few days saved. Carvera milling stays a fallback only if the JLC order slips and M1 bench tests would otherwise wait.

## 9. After this design (for the Project Manager, not the design agent)

- Firmware: build a Rev A + adapter variant that drives GPIO27 "healthy" and reads GPIO26 (today Rev A has `kPinFaultOut = -1`).
- ELC-MCB build plan: the Pico is soldered to the adapter, not to the v4 board.
- Master BOM and the JLC order draft get the adapter line; the owner places the order.
- ICD-09 §9.2 "Rev A" row points to this design.
