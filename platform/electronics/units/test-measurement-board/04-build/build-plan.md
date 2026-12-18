# ELC-TMB · Test and measurement board — Build Plan (Stage 04)

Plane: [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) (ELC-TMB). Gate: M4 (build scheduled in S08 after MV freeze).
Design baseline: [design.md](../02-design/design.md), [bom.csv](../02-design/bom.csv), [review.md](../03-review/review.md) (Q1–Q4 approved 2026-12-17 under PM delegation).

## 1. Build deliverables & route summary

| Route | Parts | Artifacts in `04-build/` | Lead / Time |
|---|---|---|---|
| `jlcpcb` | `TMB-PCB` (4-layer FR4 ENIG `170 × 124 × 1.6 mm`, driven guard rings, solder-mask relieved), `TMB-PCBA` (SMT assembly: RP2350B, AD7124-8, DAC80501, 4× OPA140, 2× OPA192, ISOUSB111, isolated `±15 V` / `5 V` DC-DC, 9× 74HC595 + TPL7407L, 0.1 % shunts & self-test refs) | `jlcpcb/` (KiCad 9 schematic/layout, Gerbers, BOM/CPL) | 12 d |
| `mill-carvera` | `TMB-BAS` (`6061-T6` 1/4 in base plate `184 × 140 × 6.35 mm`, 1 setup: 4× M4 bench holes, 4× M3 standoff taps, 1× M4 PE stud tap) | `mill/` (STEP/CAM from `02-design/cad/export/TMB-BAS.step`) | `0.52 h` (P9 queue) |
| `sendcutsend` | `TMB-COV` (`5052-H32` 1.5 mm bent Faraday U-cover, flat `257 × 140 × 1.5 mm` → bent `184 × 140 × 38 mm`, Q4) | `sendcutsend/` (DXF + bend callout from `TMB-COV.step`) | 7 d |
| `cots` | `TMB-RLY` (70× SIP-4 5 V 500 Ω reed relays `≥ 1 TΩ` IR; qualify bulk LCSC/Standex `$0.75–$0.95/ea` per Q1), `TMB-SHD` (RF shield can), `TMB-CONN` (20-pin shielded PTFE/FEP 1.5 m probe harness per Q3, USB-B, 24 V terminal), `TMB-STK` (6061 blank), `TMB-HDW` (standoffs, A2 fasteners, M4 PE stud + 16 AWG bond, 1 A T fuse) | `orders/` (draft orders; owner approves before spend) | 5–10 d |
| Firmware | RP2350B `ICD-06 §6.3` JSON-lines firmware (`hello`, `ping`, `smu/*`, `matrix/*`, `test/*`, `selftest/run`, 2.0 s watchdog) | `src/` | S08 |

## 2. Assembly & bring-up sequence

1. **KiCad 9 capture & JLC PCBA order:** Complete transistor-level schematic and 4-layer guarded PCB layout (ERC/DRC 0 errors; no fiberglass on Carvera); generate JLC Gerbers, BOM, and CPL; prepare draft order in `orders/`.
2. **Carvera milling (`TMB-BAS`):** Face/drill `187 × 143 × 6.35 mm` 6061-T6 blank (`1` setup, `0.52 h`), hand-tap 4× M3 standoff holes and 1× M4 PE stud hole.
3. **THT assembly & cleaning:** Solder 70× SIP-4 reed relays, RF shield can `TMB-SHD`, and connectors; ultrasonic/IPA wash + bake-out to eliminate flux residue on high-Z guard islands before testing.
4. **Uncovered bench bring-up (on `TMB-BAS`):** Verify `24 V` → `±15 V` / `5 V` rails, USB-CDC isolation (`2.5 kVrms`), `116 mA` hardware current clamp, `selftest/run` across `10 Ω / 10 kΩ / 10 MΩ / 100 MΩ`, and `≤ 0.30 nA` board leakage at `10 V`.
5. **Enclosure & cell integration:** Install `TMB-COV` (`5052-H32`) with serrated M3 lock washers, verify PE bond `≤ 0.10 Ω`, mount at bench `[555, 55, 0]`, wire `24 V` to `ELC-PWR` `PS3` fuse `F49` (Q2), and route `1.5 m` shielded probe harness through Top-Left `PRS` pass-through `(320, 500)` to `PRS-DCK` (Q3).
