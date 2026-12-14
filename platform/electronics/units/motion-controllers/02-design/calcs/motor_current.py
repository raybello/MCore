#!/usr/bin/env python3
"""Phase current, amplitude cap and power budget for the v4 voltage-mode TB6612 drive (ELC-MCB-R06/R07, R04).

The upstream firmware drives each winding with a PWM *voltage* (TB6612MotorDriver::set_pwm,
slow decay, no current sensing). Steady-state phase current at standstill is therefore

    I_peak = A * VM / (R_coil + 2 * R_on)          A = firmware amplitude 0..1

R_on = 0.5 ohm typical per switch (TB6612FNG datasheet, Toshiba; JLC part page C88224 lists 500 mOhm).
Back-EMF only lowers the current when moving, so standstill is the worst case for heating.
Sine/cosine commutation puts I_peak*sin and I_peak*cos in the two windings, so copper loss per motor
is I_peak^2 * R_coil (constant over the electrical angle) and RMS per phase = I_peak / sqrt(2).

Inputs marked UNVERIFIED are typical catalogue values; replace with the measured coil resistance of the
delivered motors (PRS-CXY LL-02 stages, PRS-T4N NEMA 8, PRS-FST NEMA 17) and re-run.

Review revision 2026-12-14 (MCORE-49): the fine stage runs at a FIXED amplitude 0.4 (PRS-FST design section F,
FW-MOT-R18) instead of the cap; its motor is fixed to the 17HS3401 class (PRS-FST review D4), R = 2.8 ohm as in
PRS-FST calcs section F. MCB-A is checked at VM 5 V (Rev A, DDR-15G-5) and 6 V (Rev B divider). The NEMA 11 coil
data come from the PBC call (MCORE-83): re-run on receipt. The sum is checked against the D3 power budget
("stages 60 W" DC, 00-program/requirements/calcs/plan_v1_1_calcs.py).
"""
from __future__ import annotations

import math

R_ON = 0.5          # ohm per output switch, TB6612FNG datasheet (typ.)
TB6612_IAVG = 1.2   # A per channel, TB6612FNG datasheet absolute max (average)
VM_MAX_OP = 13.5    # V, TB6612FNG operating max (Pololu summary of Toshiba datasheet)

# name, board, VM [V], coil R [ohm], rated current per phase [A], fixed amplitude (None = use the cap), source
AXES = [
    ("fine stage NEMA 17 (x3)", "A", 5.0, 2.8, 1.3, 0.4,
     "17HS3401 class (PRS-FST review D4): 1.3 A listing, R 2.8 ohm as PRS-FST calcs F, UNVERIFIED; fixed factor 0.4 (FW-MOT-R18)"),
    ("coarse X NEMA 11", "B", 12.0, 5.6, 0.6, None,
     "UNVERIFIED typical NEMA 11 28 mm body 0.6-0.67 A, ~5.6 ohm; plan.md R03 limit 0.6 A; PBC data via MCORE-83"),
    ("coarse Y NEMA 11", "B", 12.0, 5.6, 0.6, None, "as X"),
    ("theta NEMA 8", "B", 12.0, 6.0, 0.5, None,
     "UNVERIFIED typical NEMA 8 20 mm body 0.5-0.6 A, ~6 ohm (hollow-shaft variants similar)"),
]
VM_REVB_A = 6.0      # Rev B board A VM divider variant (design.md Rev B block diagram)
D3_STAGES_W = 60.0   # D3 DC allocation "stages" (plan_v1_1_calcs.py D3, plausible peak 1156 W)
ETA = 0.90           # buck / DC-DC efficiency, UNVERIFIED typical
LOGIC_W = 5.0 * 0.25 # Pico 2 / RP2350 + 3 MT6835 + isolator, 250 mA at 5 V budget (UNVERIFIED, measure at bring-up)


def axis_row(name, vm, r, i_rated, fixed):
    r_loop = r + 2 * R_ON
    i_full = vm / r_loop                         # peak current at amplitude 1.0
    i_pk_allowed = min(i_rated * math.sqrt(2), TB6612_IAVG)   # rated is RMS per phase
    # TB6612 1.2 A is an *average* limit per channel; peak of the sine may reach it, mean is lower.
    a_max = min(1.0, i_pk_allowed / i_full)
    a = a_max if fixed is None else fixed
    assert a <= a_max + 1e-9, f"{name}: fixed amplitude {a} above the cap {a_max:.3f}"
    i_pk = a * i_full
    return r_loop, i_full, a_max, a, i_pk, i_pk ** 2 * r, i_pk ** 2 * r_loop


def main() -> None:
    print(f"{'axis':26} {'bd':2} {'VM':>5} {'R':>5} {'I_rat':>5} {'I_full':>6} {'A_max':>6} {'A_run':>6} {'I_pk':>5} {'P_Cu':>5} {'P_in':>5}")
    totals: dict[str, float] = {}
    for name, board, vm, r, i_rated, fixed, _src in AXES:
        assert vm <= VM_MAX_OP, f"{name}: VM {vm} V above TB6612 operating max"
        r_loop, i_full, a_max, a, i_pk, p_cu, p_in = axis_row(name, vm, r, i_rated, fixed)
        mult = 3 if "(x3)" in name else 1
        totals[board] = totals.get(board, 0.0) + mult * p_in
        print(f"{name:26} {board:2} {vm:5.1f} {r:5.1f} {i_rated:5.2f} {i_full:6.2f} {a_max:6.3f} {a:6.3f} {i_pk:5.2f} {p_cu:5.2f} {p_in:5.2f}")
    print()
    for board, p in sorted(totals.items()):
        print(f"Board {board}: worst-case standstill VM power {p:.1f} W (all axes holding at the run amplitude)")
    # Board A on Rev B at the 6 V divider variant, same fixed factor 0.4
    name, _b, _vm, r, i_rated, fixed, _s = AXES[0]
    _rl, _if, a_max6, _a, i_pk6, _pcu6, p_in6 = axis_row(name, VM_REVB_A, r, i_rated, fixed)
    p_a6 = 3 * p_in6
    print(f"Board A at Rev B VM {VM_REVB_A:.0f} V: I_pk {i_pk6:.2f} A (cap {a_max6:.3f}), VM power {p_a6:.1f} W")
    p_b = totals.get("B", 0.0)
    print(f"Rev B VM buck board B: {p_b:.1f} W at 12 V = {p_b / 12:.2f} A -> specify >= {2 * p_b / 12:.1f} A continuous (2x margin)")
    print(f"Rev B VM buck board A: {p_a6:.1f} W at {VM_REVB_A:.0f} V = {p_a6 / VM_REVB_A:.2f} A -> specify >= {2 * p_a6 / VM_REVB_A:.1f} A (2x margin)")
    p24 = {}
    for board, p in sorted(totals.items()):
        p24[board] = (p + LOGIC_W) / ETA
        print(f"Board {board}: 24 V input {p24[board]:.1f} W = {p24[board] / 24:.2f} A")
    p24_a6 = (p_a6 + LOGIC_W) / ETA
    worst = max(p24["A"], p24_a6) + p24["B"]
    print(f"Both boards, worst case (board A at {VM_REVB_A:.0f} V): {worst:.1f} W of the D3 'stages' {D3_STAGES_W:.0f} W "
          f"-> margin {D3_STAGES_W - worst:.1f} W ({'OK' if worst <= D3_STAGES_W else 'OVER'})")
    print(f"MCB-A board heat at Rev A (driver switches only, VM power minus copper): "
          f"{3 * axis_row(*AXES[0][0:1], *AXES[0][2:6])[4] ** 2 * 2 * R_ON:.2f} W")


if __name__ == "__main__":
    main()
