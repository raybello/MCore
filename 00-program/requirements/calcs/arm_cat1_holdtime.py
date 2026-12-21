#!/usr/bin/env python3
"""Arm Cat 1 stop vs the ELC-PWR delayed arm output, and what a mains drop does (PGM-REQ catch-up).

Plane: [MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/) (ELC-PWR / FW-MOT), hazard row for
[MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/) (SAF-HAZ). Raised by ARM-INT
([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)).

Question: does the hold time of the delayed arm output (K5A/K5B on SO2) cover detection plus the controlled ramp
from the highest commanded speed, with margin, including the 24 V rail behaviour? And what happens when the mains
drops, as opposed to the safety relay opening?

Inputs (every number with its source):
  ARM-INT design calcs F1 (arm_calcs_output.txt): detection <= 50 ms, decel 2 m/s^2, 1 m/s^2 with a wafer (R03, E),
      free-space speed <= 250 mm/s (ARM-INT-R03; development-mode jog also <= 250 mm/s, SF-14).
  ARM-INT calcs E/G: jerk limit 10 m/s^3 (acceleration ramp >= 100 ms) for ordinary moves.
  ELC-PWR design section 4 (calcs D1/D2/D3): K5 open 403-448 ms after the trigger, ARM STOP <= 20 ms, rail rise
      from the 0.54 J stop energy to 27.36 V <= 28 V (ARM-INT-R13).
  ELC-PWR pwr_params.py: PS1 Mean Well HRP-600-24 (648 W) carries motion + arm, 310 W plausible load; bulk 4700 uF
      ahead of K5 + PS1 output capacitance 2000 uF (ASSUMPTION there); arm 150 W moving / 240 W peak.
  Mean Well data sheets (series summaries, UNVERIFIED until the PDFs are read, same status as in pwr_params.py):
      HRP-600-24 hold-up 16 ms typ at full load; HDR-150-24 (PS3, safety controller supply) 12 ms typ at 115 VAC
      full load.
  ASSUMPTION: the B601-DM drives drop out below 18 V (Damiao undervoltage threshold not in the documents read).

    python3 00-program/requirements/calcs/arm_cat1_holdtime.py > 00-program/requirements/calcs/arm_cat1_holdtime.out.txt
"""
from __future__ import annotations

import math

V_MAX = 0.250            # m/s, ARM-INT-R03
T_DET = 0.050            # s, ARM-INT F1 (includes ARM STOP <= 20 ms, ELC-PWR section 4)
A_STOP = {"no wafer": 2.0, "wafer on paddle": 1.0}   # m/s^2, ARM-INT-R12 / calcs E
JERK = 10.0              # m/s^3, ARM-INT calcs E/G (ordinary moves)
K5_MIN, K5_MAX = 0.403, 0.448   # s, ELC-PWR D1/D2
ADR19_MARGIN = 0.100     # s, ELC-PWR D1 rule: K5 >= stop + 100 ms (ADR-0019)
HOLDUP_PS1_FULL = 0.016  # s at 648 W (HRP-600-24, UNVERIFIED)
PS1_RATED, PS1_LOAD = 648.0, 310.0
HOLDUP_PS3 = 0.012       # s at 115 VAC full load (HDR-150-24, UNVERIFIED)
C_BUS = 4700e-6 + 2000e-6
V_BUS, V_UV = 24.5, 18.0  # V: PS1 set point (ICD-09 9.2), driver undervoltage (ASSUMPTION)
P_ARM = {"moving": 150.0, "peak": 240.0}

rows = []


def row(label, value, unit="", note=""):
    rows.append(f"  {label:<70s} {value:>10s} {unit:<5s} {note}")


def stop_time(v, a, jerk=None):
    """Time from the start of the ramp to rest: constant decel, or a jerk-limited (trapezoid/triangle) ramp."""
    if jerk is None:
        return v / a
    if a * a / jerk >= v:           # triangle: the peak decel is never reached
        return 2 * math.sqrt(v / jerk)
    return v / a + a / jerk


def main() -> None:
    print("=== A  Safety-relay trip, mains present (e-stop, door, enabling release, SF-13) ===")
    worst = 0.0
    for case, a in A_STOP.items():
        for prof, j in (("constant decel (ARM-INT F1)", None), ("jerk-limited 10 m/s^3 (if the move ramp is reused)", JERK)):
            t = T_DET + stop_time(V_MAX, a, j)
            ok = t + ADR19_MARGIN <= K5_MIN
            if j is None:
                worst = max(worst, t)
            row(f"{case}, {prof}: detection + ramp from 250 mm/s", f"{t * 1000:.0f}", "ms",
                f"K5 opens >= {K5_MIN * 1000:.0f} ms: margin {(K5_MIN - t) * 1000:.0f} ms; "
                f"ADR-0019 rule (+100 ms) {'PASS' if ok else 'FAIL'}")
    print("\n".join(rows)); rows.clear()
    print(f"  -> A1 ramp completes inside the hold time with the ARM-INT F1 profile: PASS "
          f"(worst {worst * 1000:.0f} ms vs K5 >= {K5_MIN * 1000:.0f} ms, margin {(K5_MIN - worst) * 1000:.0f} ms)")
    print("  -> A2 condition: the Cat 1 stop ramp must not reuse the 100 ms jerk ramp of ordinary moves; with it the stop")
    print("     takes 366 ms (no wafer) / 400 ms (wafer) against K5 >= 403 ms: the ADR-0019 +100 ms rule fails in both.")
    print("  -> A3 rail: stop energy 0.54 J lifts the arm rail to 27.36 V <= 28 V (ELC-PWR D3); the Seeed discharge")
    print("     module (LL-23) is not credited here; IT-11 measures K5, ARM STOP and the rail with LL-23 fitted.")

    print("\n=== B  Mains drop (all PSUs lose input at once) ===")
    t_ps1 = HOLDUP_PS1_FULL * PS1_RATED / PS1_LOAD
    e_cap = 0.5 * C_BUS * (V_BUS ** 2 - V_UV ** 2)
    row("PS1 hold-up at full load (HRP-600-24, UNVERIFIED)", f"{HOLDUP_PS1_FULL * 1000:.0f}", "ms")
    row("PS1 hold-up scaled to the 310 W plausible load (bulk energy fixed, ASSUMPTION)", f"{t_ps1 * 1000:.0f}", "ms")
    row("bus capacitance 6700 uF from 24.5 V to the 18 V drive dropout", f"{e_cap:.2f}", "J")
    for k, p in P_ARM.items():
        row(f"  ... carries the arm alone at {p:.0f} W ({k}) for", f"{e_cap / p * 1000:.1f}", "ms")
    t_power = t_ps1 + e_cap / P_ARM["moving"]
    row("arm keeps drive power after the mains drops (upper estimate)", f"{t_power * 1000:.0f}", "ms")
    row("PS3 hold-up at 115 VAC (safety controller supply; then every SO output drops, K5 too)",
        f"{HOLDUP_PS3 * 1000:.0f}", "ms", "no 400 ms off-delay without controller power")
    need = max(T_DET + stop_time(V_MAX, a) for a in A_STOP.values())
    print("\n".join(rows)); rows.clear()
    print(f"  -> B1 a controlled stop needs {need * 1000:.0f} ms of drive power; a mains drop leaves <= {t_power * 1000:.0f} ms "
          f"and nobody asserts ARM STOP first: the stop is uncontrolled (Cat 0 in effect).")
    print("     The brakeless B601-DM coasts and sags under gravity from wherever it is (ADR-0019, SAF-HAZ M-03/M-11).")
    print("     The front-door guard locks are power-to-unlock (ICD-09 9.5): doors stay locked through the drop.")
    for k, p in P_ARM.items():
        e = p * need
        c = 2 * e / (V_BUS ** 2 - V_UV ** 2)
        row(f"buffer for a controlled stop at {p:.0f} W ({k}) over {need * 1000:.0f} ms", f"{e:.0f}", "J",
            f"= {c:.2f} F from 24.5 V to 18 V")
    print("\n".join(rows)); rows.clear()
    print("  -> B2 lever: a 24 V DC buffer on the arm rail of about 0.5 F class plus a mains-fail signal into the safety")
    print("     controller that starts the Cat 1 stop. Owner decision 2026-12-21: decided at M5 from the IT-11 sag and")
    print("     hold-up data (00-program/gates/M5.md); no buffer in rev 1; M-11 stays open to M5. Exposure until then:")
    print("     development mode with a door open, at <= 250 mm/s, during a mains failure.")


if __name__ == "__main__":
    main()
