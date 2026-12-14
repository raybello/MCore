#!/usr/bin/env python3
"""ADR-0021 one hotplate (CUR-HOT does soft bake and cure; CTS-HOT dropped): the numbers quoted in the ADR.

Run: python3 00-program/decisions/calcs/adr0021_one_hotplate.py > 00-program/decisions/calcs/adr0021_one_hotplate.out.txt
Labels H1..H7 are cited in ADR-0021, plan.md v1.2 change log row 31, CUR-HOT requirements and ICD-01.
Every input is a requirement ID, a cited source or an ASSUMPTION (UNVERIFIED) stated on its line.
"""
import math


def h(t):
    print(f"\n## {t}")


def row(name, val, unit="", note=""):
    print(f"  {name:<62} {val:>10} {unit:<6} {note}")


# ---------------------------------------------------------------------------------------------
h("H1 Plate thermal mass (CUR-HOT-R01, was CTS-HOT-R01)")
L, W, T = 0.150, 0.150, 0.012           # m, milled 6061 plate (CTS-HOT-R01, now CUR-HOT-R01)
rho, cp = 2700.0, 896.0                 # kg/m3, J/kgK 6061-T6 (MatWeb, see README sources)
m = L * W * T * rho
C_plate = m * cp
K_EXTRA = 1.2                           # ASSUMPTION: pins, heaters, sensor block, clamp add 20 % thermal mass
C = C_plate * K_EXTRA
row("plate mass", f"{m:.3f}", "kg")
row("plate heat capacity", f"{C_plate:.0f}", "J/K")
row("effective heat capacity (x1.2, ASSUMPTION)", f"{C:.0f}", "J/K")

# ---------------------------------------------------------------------------------------------
h("H2 Cooling time constant set by CUR-HOT-R04 (fan-assisted)")
T_amb = 25.0                            # °C, ASSUMPTION cell air (SYS-013 zone is elsewhere; CUR zone near ambient)
T_cure = 150.0                          # °C, H20E cure (CUR-HOT-R02)
T_pick, t_pick = 60.0, 600.0            # CUR-HOT-R04: <= 60 °C in <= 10 min
tau_fan = t_pick / math.log((T_cure - T_amb) / (T_pick - T_amb))
row("tau that just meets R04 (150 -> 60 °C in 10 min)", f"{tau_fan:.0f}", "s", "lumped, exponential; the fan must give tau <= this")
A_top_edges = L * W + 2 * (L + W) * T   # m2, bottom insulated by the housing (CUR-HOT-R08)
h_nat = 10.0                            # W/m2K, ASSUMPTION free convection + radiation, horizontal plate, lid open
tau_nat = C / (h_nat * A_top_edges)
row("tau fan off (h = 10 W/m2K on top + edges, ASSUMPTION)", f"{tau_nat:.0f}", "s", "for comparison: fan is required")


def cool(t_from, t_to, tau):
    return tau * math.log((t_from - T_amb) / (t_to - T_amb))


# ---------------------------------------------------------------------------------------------
h("H3 Cure -> soft-bake changeover (one plate)")
T_sb = 115.0                            # °C, S1813 soft bake 115 °C / 60 s (ADR-0009, Kayaku S1800 datasheet)
t_cool = cool(T_cure, T_sb, tau_fan)
t_cool_nat = cool(T_cure, T_sb, tau_nat)
t_settle = 120.0                        # s, ASSUMPTION PID settling to ±0.5 °C after the fan stops (verified in 05)
t_purge = 120.0                         # s, clean step CUR-HOT-R09: lid raised + purge at >= 150 °C after every cure
row("cool 150 -> 115 °C with the fan at the R04 tau", f"{t_cool:.0f}", "s", f"= {t_cool/60:.1f} min")
row("same with the fan off", f"{t_cool_nat:.0f}", "s", f"= {t_cool_nat/60:.1f} min")
row("settle to ±0.5 °C (ASSUMPTION)", f"{t_settle:.0f}", "s")
row("clean step: lid-open purge after the cure (R09)", f"{t_purge:.0f}", "s")
t_c2s = t_purge + t_cool + t_settle
row("cure end -> plate ready for soft bake", f"{t_c2s:.0f}", "s", f"= {t_c2s/60:.1f} min")

h("H4 Soft-bake -> cure changeover")
P = 250.0                               # W, CUR-HOT-R06 (was CTS-HOT-R03) <= 250 W
t_heat = C * (T_cure - T_sb) / P
row("heat 115 -> 150 °C at 250 W, no losses", f"{t_heat:.0f}", "s", f"= {t_heat/60:.1f} min")
t_heat0 = C * (T_sb - T_amb) / P
row("cold start 25 -> 115 °C at 250 W, no losses (R07 <= 8 min)", f"{t_heat0:.0f}", "s",
    f"= {t_heat0/60:.1f} min, {'PASS' if t_heat0 <= 480 else 'FAIL'}")

# ---------------------------------------------------------------------------------------------
h("H5 Effect on SYS-010 (TV-1 cycle <= 8 h)")
sys010 = 8 * 3600.0
added = t_c2s + t_heat
row("worst case per wafer, plate on the critical path", f"{added/60:.1f}", "min",
    f"= {100*added/sys010:.1f} % of 8 h (only when wafer N+1 waits for the plate)")
# One wafer at a time: between wafer N's cure and wafer N+1's soft bake the cell unloads N, loads N+1, prealigns,
# scans fiducials and spin-coats; those steps take longer than t_c2s, so the cooldown runs in parallel.
row("single-wafer flow (cool-down runs during unload/load/prealign/coat)", "0", "min", "no added time")

# ---------------------------------------------------------------------------------------------
h("H6 Power, mass and cost saved")
peak_dc_two = 500 + 150 + 60 + 40 + 20  # W, plan_v1_1_calcs D3: heaters 500, arm 150, stages 60, fans/valves 40, logic 20
peak_dc_one = 250 + 150 + 60 + 40 + 20
eff = 0.90                              # D3 ASSUMPTION
ac = 30 + 150 + 60 + 60                 # D3 AC loads without the compressor (PC, vacuum pump, fan, FFU)
row("plausible peak AC, two hotplates (D3)", f"{peak_dc_two/eff + ac:.0f}", "W")
row("plausible peak AC, one hotplate", f"{peak_dc_one/eff + ac:.0f}", "W", f"margin {1500 - peak_dc_one/eff - ac:.0f} W to 1.5 kW")
m_cts_zone_old = 8.0                    # kg, ICD-01 §1.3 CTS zone (coater + bake hotplate)
m_hot = 3.0                             # kg, ASSUMPTION bake hotplate share: plate 0.73 kg + housing, PEEK standoffs,
                                        # insulation, heaters, cutoff, wiring (CUR zone allows 5 kg for a lidded, fan-cooled plate)
row("CTS zone budget, coater + hotplate (ICD-01)", f"{m_cts_zone_old:.1f}", "kg")
row("CTS zone budget, coater only", f"{m_cts_zone_old - m_hot:.1f}", "kg", "mass saved 3.0 kg (ASSUMPTION)")
parts = {                               # USD, ALLOWANCE (no listings read in this session; UNVERIFIED)
    "6061 plate stock 150x150x12": (15, 30),
    "2 x 24 V cartridge heaters": (15, 30),
    "PT100 + thermal cutoff": (12, 25),
    "SSR + wiring": (10, 25),
    "printed housing, PEEK standoffs, insulation": (8, 20),
}
lo = sum(v[0] for v in parts.values())
hi = sum(v[1] for v in parts.values())
for k, v in parts.items():
    row(k, f"{v[0]}-{v[1]}", "USD", "ALLOWANCE")
row("cost saved (one hotplate fewer)", f"{lo}-{hi}", "USD", "ALLOWANCE, UNVERIFIED")
row("plan.md 9 'Coat + wet + cure' 900-1600 becomes", f"{900 - lo}-{1600 - hi}", "USD")

# ---------------------------------------------------------------------------------------------
h("H7 Solvent from a soft bake on the lidded plate (CUR-HOT-R03)")
d_film = 1.3e-6                         # m, CTS-SPN-R05 film
A_wafer = math.pi * 0.050 ** 2          # m2, 100 mm wafer
rho_film = 1.1e3                        # kg/m3, ASSUMPTION spun film density
f_solvent = 0.20                        # ASSUMPTION residual solvent fraction in the as-spun film before soft bake
m_solv = d_film * A_wafer * rho_film * f_solvent * 1e6   # mg
row("PGMEA left in an as-spun 1.3 µm film (ASSUMPTION 20 %)", f"{m_solv:.2f}", "mg")
V_m = 24.47e-3                          # m3/mol at 25 °C
M_pgmea = 132.16e-3                     # kg/mol PGMEA
LEL = 0.015                             # 1.5 % v/v PGMEA LEL, typical SDS value (ASSUMPTION, UNVERIFIED)
V_lid = 0.17 * 0.17 * 0.03              # m3, ASSUMPTION lid volume over a 150 x 150 plate, 30 mm high
conc = (m_solv * 1e-6 / M_pgmea * V_m) / V_lid
row("mean concentration if all of it stays under a closed lid", f"{100*conc:.3f}", "% v/v",
    f"= {100*conc/LEL:.1f} % of LEL; still: lid raised or purge on for soft bake (R03)")
row("heater cutoff 215 °C vs PGMEA AIT 315 °C (SAF-HAZ calc 4)", f"{315-215:.0f}", "K", "PASS (>= 100 K)")
