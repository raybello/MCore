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
"""
from __future__ import annotations

import math

R_ON = 0.5          # ohm per output switch, TB6612FNG datasheet (typ.)
TB6612_IAVG = 1.2   # A per channel, TB6612FNG datasheet absolute max (average)
VM_MAX_OP = 13.5    # V, TB6612FNG operating max (Pololu summary of Toshiba datasheet)

# name, board, VM [V], coil R [ohm], rated current per phase [A], source of R / rating
AXES = [
    ("fine stage NEMA 17 (x3)", "A", 5.5, 2.0, 1.5,
     "UNVERIFIED typical 38 mm NEMA 17 (e.g. 17HS13-1504S class: 1.5 A, ~2 ohm); upstream README powers it at 5-6 V"),
    ("coarse X NEMA 11", "B", 12.0, 5.6, 0.6,
     "UNVERIFIED typical NEMA 11 28 mm body 0.6-0.67 A, ~5.6 ohm; plan.md R03 limit 0.6 A"),
    ("coarse Y NEMA 11", "B", 12.0, 5.6, 0.6, "as X"),
    ("theta NEMA 8", "B", 12.0, 6.0, 0.5,
     "UNVERIFIED typical NEMA 8 20 mm body 0.5-0.6 A, ~6 ohm (hollow-shaft variants similar)"),
]


def main() -> None:
    print(f"{'axis':26} {'bd':2} {'VM':>5} {'R':>5} {'I_rat':>5} {'I_full':>6} {'A_max':>6} {'I_pk@A':>6} {'P_Cu':>5} {'P_in':>5}")
    totals: dict[str, float] = {}
    for name, board, vm, r, i_rated, _src in AXES:
        assert vm <= VM_MAX_OP, f"{name}: VM {vm} V above TB6612 operating max"
        r_loop = r + 2 * R_ON
        i_full = vm / r_loop                         # peak current at amplitude 1.0
        i_pk_allowed = min(i_rated * math.sqrt(2), TB6612_IAVG)   # rated is RMS per phase
        # TB6612 1.2 A is an *average* limit per channel; peak of the sine may reach it, mean is lower.
        a_max = min(1.0, i_pk_allowed / i_full)
        i_pk = a_max * i_full
        p_cu = i_pk ** 2 * r                         # both windings, W
        p_in = i_pk ** 2 * r_loop                    # incl. driver switches, W (from VM rail)
        mult = 3 if "(x3)" in name else 1
        totals[board] = totals.get(board, 0.0) + mult * p_in
        print(f"{name:26} {board:2} {vm:5.1f} {r:5.1f} {i_rated:5.2f} {i_full:6.2f} {a_max:6.3f} {i_pk:6.2f} {p_cu:5.2f} {p_in:5.2f}")
    print()
    for board, p in sorted(totals.items()):
        print(f"Board {board}: worst-case standstill VM power {p:.1f} W (all axes holding at the amplitude cap)")
    # Rev B VM buck sizing: board B at 12 V, board A at 6 V; size for the larger with 2x margin.
    p_b = totals.get("B", 0.0)
    print(f"Rev B VM buck: {p_b:.1f} W at 12 V = {p_b / 12:.2f} A -> specify >= {2 * p_b / 12:.1f} A continuous (2x margin)")
    p_a = totals.get("A", 0.0)
    print(f"Rev B VM buck on board A (6 V setting): {p_a:.1f} W = {p_a / 6:.2f} A -> specify >= {min(2 * p_a / 6, 3.0):.1f} A (capped by 3 A buck)")
    # 24 V input current at 90 % buck efficiency (UNVERIFIED typical for a 24->12 V synchronous buck)
    eta = 0.90
    logic_w = 5.0 * 0.25   # Pico 2 + 3 MT6835 + isolator, 250 mA at 5 V budget (UNVERIFIED, measure at bring-up)
    for board, p in sorted(totals.items()):
        print(f"Board {board}: 24 V input {(p + logic_w) / eta:.1f} W = {(p + logic_w) / eta / 24:.2f} A")


if __name__ == "__main__":
    main()
