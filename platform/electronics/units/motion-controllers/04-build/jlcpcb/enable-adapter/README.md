# EA rev A: safety enable adapter for the Rev A (v4) motion boards

Plane: [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/) (ELC-MCB) · unit [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/) (ELC-MCB, build)
Route: JLCPCB 2-layer + economic SMT assembly (PRD D2) · Quantity 5 (PRD D3)

**Status: reviewed, decisions applied, ready to order.** ERC 0 errors / 0 warnings, DRC 0 errors (JLC rules), netlist and schematic
parity clean, 0 mm³ interference on the v4 board. Not ordered: the owner places the order (JLC files in `fab/`). Bench tests T-EA-01…07 follow delivery.

## Summary
A small interposer between the Raspberry Pi Pico 2 and the v4 control board's Pico footprint (A1).
* All Pico pins pass straight through, except **GPIO18**: it reaches the v4 board (`/MotorEN` = STBY of all three
  TB6612 drivers) only through a 74LVC1G08 AND gate with the opto-isolated 24 V **SAFETY-OK** signal. Removing SAFETY-OK
  (e-stop, door, safety relay) forces STBY low in hardware within ≈ 63 µs worst case (≈ 35–40 µs at 25 °C), whatever the firmware does.
* SAFETY-OK is also read back on GPIO26.
* GPIO27 drives an isolated open-collector **FAULT** output (closed = healthy) for ELC-IOB.
* Both 24 V circuits sit on a 6 mm wing beside the Pico and are isolated from the Pico's ground: optos, ≥ 1 mm DRC
  clearance, no copper in the opto gaps.

The Pico sits on its own header rows 2.54 mm off the v4 A1 position. That way its GPIO18 pad can never touch the gated
STBY pin (design-notes §1).

| | |
|---|---|
| Board | 30.5 × 58.9 mm (notched), 2 layers, 1.6 mm FR4, 1 oz, HASL-LF, green/white |
| Heights above the v4 board | adapter bottom 2.54 mm, Pico top 10.4 mm, J1 top 11.1 mm (≤ 25 mm limit) |
| Safety loom | J1 JST XH 4-pin: 1 SAFETY_OK+ 24 V, 2 SAFETY_OK− 0 V, 3 FAULT_C, 4 FAULT_E |
| Input | 20–28 V, 5.0–7.6 mA (opto 3.9–6.0 mA + green status LED), reverse ±28 V, TVS SMF28CA |

![Adapter, top](img/render_top.png)
![Adapter on the v4 board](img/ea_on_v4.png)
*Adapter + Pico 2 on the v4 board. Heights above the v4 top: adapter bottom +2.54 mm, Pico +10.4 mm, J1 +11.1 mm.
0 mm³ interference with every v4 part (U4 modelled as a 4 mm envelope).*
![Schematic](img/schematic.png)

## Files
| What | Path |
|---|---|
| Brief | [PRD.md](PRD.md) |
| Requirement verification, calcs (R04, R05, R08, R19), single-fault table, part choices, **open questions** | [design-notes.md](design-notes.md) |
| Safety loom wiring | [wiring.md](wiring.md) |
| KiCad project | [kicad/enable_adapter.kicad_pro](kicad/enable_adapter.kicad_pro), [.kicad_sch](kicad/enable_adapter.kicad_sch), [.kicad_pcb](kicad/enable_adapter.kicad_pcb), project tables `kicad/sym-lib-table`, `kicad/fp-lib-table`, libraries in `kicad/lib/` |
| Schematic source (redraw with kicad_edit `plan_apply`) and expected netlist | `kicad/schematic_plan.json`, `kicad/expected.net` |
| Reports | [reports/erc.rpt](reports/erc.rpt), [reports/drc.rpt](reports/drc.rpt) |
| JLC files | [fab/enable_adapter_gerbers.zip](fab/enable_adapter_gerbers.zip), [fab/enable_adapter_bom_jlc.csv](fab/enable_adapter_bom_jlc.csv), [fab/enable_adapter_cpl_jlc.csv](fab/enable_adapter_cpl_jlc.csv) |
| Full BOM incl. hand-soldered parts | [fab/enable_adapter_bom_full.csv](fab/enable_adapter_bom_full.csv) |
| 3D | [cad/enable_adapter.step](cad/enable_adapter.step). `cad/ea_on_v4.step` (adapter + Pico 2 on the v4 board, 28 MB) is not in git (`.gitignore`): `python3 cad/build_ea_on_v4.py` regenerates it and re-runs the fit check |
| Images | [img/schematic.pdf](img/schematic.pdf), [img/schematic.png](img/schematic.png), [img/pcb_top.png](img/pcb_top.png), [img/pcb_bottom.png](img/pcb_bottom.png), [img/render_top.png](img/render_top.png), [img/render_bottom.png](img/render_bottom.png), [img/ea_on_v4.png](img/ea_on_v4.png) |
| Regenerate | `python3 kicad/export_fab.py` (reports, fab, 2D images; kicad-cli 10 + pdftoppm + Pillow); `python3 cad/build_ea_on_v4.py` (STEPs + fit check; CadQuery per `tools/requirements.txt`); renders: `python3 tools/render.py part|assembly <step> --unit EA` |

## Cost estimate: 5 boards, JLC economic SMT on all 5
| Item | Estimate (USD) | Basis |
|---|---|---|
| PCB, 5 pcs, 2-layer, 30.5 × 58.9 mm | 2–4 | JLC standard price for ≤ 100 × 100 mm |
| Assembly setup + stencil | 9.50 | economic PCBA $8 setup + $1.50 stencil |
| Extended-part fee | 3.00 | 1 extended part (U1 SN74LVC1G08DBVR) |
| SMD parts incl. JLC minimum quantities | 2–3 | `fab/enable_adapter_bom_full.csv` (1-pc tier prices 2026-12-13): $1.54 for 5 sets |
| Solder joints (41 × 5) | 0.35 | $0.0017 / joint |
| **JLC subtotal** | **≈ 17–20** | shipping shared with the motion-board order |
| Owner parts: Pico 2 × 2 needed now (× 5 for all), 4 × 1×20 headers + J1 per board, XH housings/crimps | 12 now (≈ 31 for 5) | Pico 2 $5 list; headers $0.15; B4B-XH-A $0.05; wiring.md |

Order before 2027-01-15 with the motion-board order (PRD §8). In the JLC CPL preview, check the polarised parts
U1, U2, U3, D1–D4 (design-notes §6).

## Review decisions (Project Manager, 2026-12-14; details in design-notes §9, PRD D5, D6)
| Q | Decision |
|---|---|
| Q1 | R6 (GPIO18 pull-down) 100 kΩ → **4.7 kΩ** (C17673, basic): RP2350 erratum E9, Raspberry Pi guidance ≤ 8.2 kΩ; GPIO18 high load 0.70 mA |
| Q2 | R9 (fault opto LED) 1 kΩ → **330 Ω** (C17630, basic), GPIO27 at 12 mA drive: I_F 4.62–7.04 mA, end-of-life sink ≥ 2.57 mA |
| Q3 | ICD-09 §9.3: load per consumer ≤ 8 mA, source sized ≥ 32 mA for 4 consumers |
| Q4 | (first: R8 DNP) overturned by Q8 |
| Q5 | Pico shift accepted |
| Q6 | U4 4 mm envelope accepted; check at first assembly |
| Q7 | Firmware variant `MCORE_REVA_EA` in FW-MOT ([MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/)) |
| Q8 | **R8 = 4.7 kΩ fitted** (C17673) ∥ R5: RP2350 erratum E9 on GPIO26, path 4.2 kΩ ≤ 8.2 kΩ; logic-high margin 1.88× at end of life; t_off ≤ 63 µs |

## Deviations from the PRD wording (all inside its limits)
* Pico on header rows offset by 2.54 mm instead of directly over the v4 pins (safety reason, design-notes §1).
* TVS SMF28CA (SOD-123FL, 200 W, bidirectional) instead of SMA SMAJ28A: it fits the wing and survives reverse polarity.
* Opto series resistor split into 3 × 1.5 kΩ 0805 (basic parts, 50 % power derating, tolerates one short).
* Added D4 (1N4148WS) in the FAULT collector against a reversed loom.
* R6 4.7 kΩ and R9 330 Ω instead of the PRD's first 100 kΩ / 1 kΩ (review decision, PRD D5); R8 4.7 kΩ fitted, SAFETY_OK_LOGIC pull-down 3.2 kΩ instead of 10 kΩ (PRD D6).
* Full title, date and J1 pinout on the bottom silkscreen; the top carries "EA rev A" and the pin-1 marks.
* Extra files in `kicad/` (plan, expected netlist, export script, DRC rules) and `cad/build_ea_on_v4.py` are the sources
  of the generated outputs.
