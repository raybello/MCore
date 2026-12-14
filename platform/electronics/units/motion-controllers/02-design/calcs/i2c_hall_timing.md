# I²C Hall sensor read rate and bus capacitance (ELC-MCB-R04, FW-MOT-R04 ≥ 2 kHz force loop)

## Sources
* v4 board: J5 (JST-PH 4p) = GND, net "SDA" (GPIO17), net "SCL" (GPIO16), +3.3 V; optional 4.7 kΩ pull-ups R1/R2
  (`calcs/v4_board_facts.md`). **The net names are swapped against the RP2350:** the I2C0 function is SDA on GPIO16 and
  SCL on GPIO17, so on Rev A the sensor SDA goes to the J5 pin labelled SCL; Rev B names the nets correctly
  ([MCORE-97](https://plane.raybello.com/voltpak/browse/MCORE-97/), review 2026-12-14).
* I²C-bus specification UM10204 (NXP): Fast-mode 400 kHz, max bus capacitance 400 pF, t_r ≤ 300 ns;
  Fast-mode Plus 1 MHz, 550 pF, t_r ≤ 120 ns. https://www.nxp.com/docs/en/user-guide/UM10204.pdf
* TMAG5273 (TI) 3-axis Hall, I²C up to 1 MHz (UNVERIFIED — check TI datasheet SLYS046), 16-bit X/Y/Z.

## Read time per sample
One burst read of X, Y, Z (6 data bytes) with register address write and repeated start:
`S + addr/W + reg + Sr + addr/R + 6 data + P` = 9 bytes × 9 bit = **81 bit clocks** (+ ~2 for S/Sr/P).

| Bus clock | t_read | Max loop rate (read only) | Margin vs 2 kHz |
|---|---|---|---|
| 400 kHz | 83 / 400e3 = **208 µs** | 4.8 kHz | 2.4× |
| 1 MHz | 83 / 1e6 = **83 µs** | 12 kHz | 6× |

Reading only the Z axis (2 bytes) at 400 kHz: 5 bytes × 9 = 45 bits → 113 µs → 8.8 kHz.
Conversion time of the sensor itself (averaging setting) adds to this: UNVERIFIED, set in PRS-T1S.

## Bus capacitance with the dock cable
Cable ~30–60 pF/m for unshielded twisted pair (typical, UNVERIFIED for the chosen cable) and ~10 pF per
device pin and per spring-pin contact (UNVERIFIED).
Path: board A → 1.5 m cable → dock spring pins → tool PCB: 1.5 × 60 + 3 × 10 = **≈ 120 pF**.
Pull-up for t_r ≤ 300 ns (Fast-mode): R ≤ t_r / (0.8473 · C) = 300e-9 / (0.8473 × 120e-12) = **2.95 kΩ**.
→ the optional 4.7 kΩ R1/R2 are too weak for a 1.5 m run at 400 kHz; use 2.2 kΩ on Rev A (owner fits
0603 2.2 kΩ in R1/R2 positions) or run at 100 kHz.
→ Rev B: I²C header with 2.2 kΩ pull-ups fitted plus footprint for a PCA9615 differential I²C buffer
(dI²C over 2 twisted pairs) so the bus can cross the dock reliably if measurement shows edge problems.
