# EA rev A: safety loom wiring (EA-R12)

Plane: [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/) (ELC-MCB). The pinout is identical on both boards (MCB-A, MCB-B).

## Adapter end: J1 (JST XH, 2.50 mm, 4 way)

| J1 pin | Signal | From / to | Level (ICD-09) | Wire | Colour (IEC 60204-1 §13.2.4) |
|---|---|---|---|---|---|
| 1 | SAFETY_OK+ | ELC-PWR safety-relay output contact (MAIN), SAFETY-OK feed | 24 V nominal, 20–28 V; 5.0–7.6 mA per board (≤ 8 mA per consumer, ICD-09 §9.3) | AWG 24, UL1007 stranded, 300 V | orange (interlock circuit fed from another unit) |
| 2 | SAFETY_OK− | ELC-PWR 24 V return (0 V) | 0 V | AWG 24 | orange/white |
| 3 | FAULT_C | ELC-IOB isolated input, high side (IOB pull-up to 24 V) | ≤ 30 V, ≤ 10 mA, closed = healthy; adapter sinks ≥ 2.5 mA at end of life, IOB input "on" ≤ 2 mA (§9.4) | AWG 24 | violet |
| 4 | FAULT_E | ELC-IOB isolated input, return | — | AWG 24 | violet/white |

Run pins 1+2 as one twisted pair and pins 3+4 as another (one 4-core cable or 2 twisted pairs). Both pairs end in the
same XH housing at the adapter. Strain relief: cable tie at the MCB tray tie slot next to the board (`mcb_tray.py`).
The other ends follow the ELC-PWR and ELC-IOB connectors (still TBD there).

## Parts per harness

| Item | Part | LCSC | Qty per board | Qty for 2 boards + 1 spare |
|---|---|---|---|---|
| Housing at J1 | JST XHP-4 | TBD (not in JLC stock snapshot; LCSC/Digi-Key) | 1 | 3 |
| Crimp contacts | JST SXH-001T-P0.6 (AWG 28–22) | C140573 | 4 | 12 (+5 spare for crimp practice) |
| Cable | 2 × 2 × AWG 24 twisted, or 4 single UL1007 AWG 24 wires | — | — | — |
| Far-end connectors | per ELC-PWR (SAFETY-OK) and ELC-IOB (FAULT) | TBD | — | — |

## Lengths (placeholders until the cell layout fixes the routes)

| Harness | From | To | Length |
|---|---|---|---|
| H-EA-A | ELC-PWR SAFETY-OK terminal + IOB input n (MCB-A FAULT) | MCB-A adapter J1 | TBD_mm (route via the tray, + 100 mm service loop) |
| H-EA-B | ELC-PWR SAFETY-OK terminal + IOB input n+1 (MCB-B FAULT) | MCB-B adapter J1 | TBD_mm (as above) |

Check after crimping: pin 1 to the SAFETY-OK terminal, pin 2 to 0 V; with 24 V applied, D3 (green, next to J1) lights
and TP2 reads ≥ 2.8 V against TP5.
