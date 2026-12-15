#!/usr/bin/env python3
"""FW-IO design calculations A-K (Plane: MCORE-53 (FW-IO)). Every number in design.md that is not a datasheet
value comes from here.

    python3 fw_io_calcs.py      # writes fw_io_calcs.out.md next to this file; exit 1 if a check fails

Sources (repo paths): CUR-HOT design §4.1, §5 [T3, T4, T8]; CTS-SPN design §4, §4.1, §8 and calcs C8; WET-BNC design
§4.2, §9; ELC-IOB design §3-§5 and calcs/iob_calcs_output.txt (C, D, F); FRM-ENC design §A (open-loop Δp);
ICD-06 §6.3, §6.6; SAF-HAZ interlocks.md SF-10. UNVERIFIED marks values that wait for a datasheet or measurement.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

OUT = Path(__file__).with_suffix(".out.md")
lines: list[str] = []
fails: list[str] = []


def h(t: str) -> None:
    lines.append(f"\n## {t}\n")


def row(name: str, value: str, note: str = "") -> None:
    lines.append(f"| {name} | {value} | {note} |")


def table() -> None:
    lines.append("| Quantity | Value | Source / note |")
    lines.append("|---|---|---|")


def check(cond: bool, what: str) -> None:
    lines.append(f"\n**{'PASS' if cond else 'FAIL'}**: {what}")
    if not cond:
        fails.append(what)


# ---------------------------------------------------------------- A watchdog (R04, SF-10, HB8)
h("A. Host watchdog and HB8 (FW-IO-R04, SF-10)")
table()
ping_s, timeout_s, tick_s = 1.0, 2.0, 0.001
trip_max = timeout_s + tick_s
row("Host ping period", f"{ping_s} s", "ICD-06 §6.3 (host sends at least every 1.0 s)")
row("Firmware timeout", f"> {timeout_s} s", "R04")
row("Control tick", f"{tick_s * 1e3:.0f} ms", "R21")
row("Outputs off after the last host line", f"{timeout_s:.3f}-{trip_max:.3f} s", "trip in the tick that sees > 2.0 s; outputs written in the same tick")
row("SF-10 response limit", "2.1 s", "SAF-HAZ interlocks.md SF-10")
row("Missed pings tolerated", f"{int(timeout_s / ping_s) - 1}", "one late ping does not trip")
row("HB8 TPS3431 window timeout", "1.6 s (UNVERIFIED)", "ELC-IOB §5; kicked every completed 1 ms tick")
check(trip_max <= 2.1, f"watchdog trips by {trip_max:.3f} s <= 2.1 s (SF-10)")

# ---------------------------------------------------------------- B tach, speed loop, index (R03, R10)
h("B. Tach resolution, speed loop and index stop (FW-IO-R03, R10)")
table()
ppr = 35
cap_us = 1.0  # edge timestamp resolution (micros(); PIO counter in 04-build is 1/150 MHz)
for rpm in (60, 100, 300, 3000, 6000):
    f = rpm * ppr / 60
    per_us = 1e6 / f
    res = rpm * cap_us / per_us  # rpm change for a 1-count change of the period
    row(f"{rpm} rpm", f"{f:.1f} Hz, period {per_us:.0f} us, resolution {res:.4f} rpm ({res / rpm * 100:.4f} %)", "35 slots/rev (CTS-SPN M09; ELC-IOB calc C1)")
f_max = 6000 * ppr / 60
row("Highest tach frequency", f"{f_max:.0f} Hz", "ELC-IOB calc C: TACH input 0-10 kHz")
check(f_max < 10000, "6000 rpm tach inside the 10 kHz TACH input")
check(1.0 * 1e-6 * (300 * ppr / 60) * 100 < 1.0, "speed measurement resolution << the 1 % regulation band at 300 rpm")
# speed PI: SIMC on a first-order plant (UNVERIFIED: BLD-305S full-scale and motor time constant, OI-1)
K_rpm, tau_m = 8000.0, 0.25
tau_c = 0.30
kc = tau_m / (K_rpm * tau_c)
ti = min(tau_m, 4 * tau_c)
row("Spin plant", f"K = {K_rpm:.0f} rpm/duty, tau = {tau_m} s", "ASSUMPTION (BLD-305S speed input full scale x pulley 2, CTS-SPN OI-1); measured in 04-build")
row("Spin PI (SIMC, tau_c 0.3 s)", f"Kc = {kc:.2e} duty/rpm, Ti = {ti:.2f} s; feedforward rpm/K", "config spin_gains; re-tuned on the real drive")
# index stop: creep 60 rpm, brake on the index edge
creep = 60.0
deg_s = creep * 6
t_lat = 0.001 + 0.005  # 1 ms tick + 5 ms brake input (UNVERIFIED)
coast_deg = deg_s * 0.05  # 50 ms braked stop at creep (UNVERIFIED, tau 0.05 s in the sim)
stop_deg = deg_s * t_lat + coast_deg
row("Index creep", f"{creep:.0f} rpm = {deg_s:.0f} deg/s", "CTS-SPN §8")
row("Systematic stop angle after the index edge", f"{stop_deg:.1f} deg", "repeatable: trimmed by the commissioning offset (CTS-SPN §8 'index edge + offset')")
scatter = deg_s * 0.001 + coast_deg * 0.20  # +-1 ms tick jitter, +-20 % braked-coast variation (ASSUMPTION)
row("Stop scatter (tick jitter +-1 ms, coast +-20 %)", f"+-{scatter:.1f} deg", "R10 needs +-15 deg (CTS-SPN-R08)")
check(scatter < 15, "index stop scatter inside +-15 deg after the offset trim")

# ---------------------------------------------------------------- C heater plant, tuning, limits (R02, R12)
h("C. CUR-HOT plant, PI tuning and the software limits (FW-IO-R02, R12)")
table()
P, Ta = 250.0, 25.0
G = 53.0 / (200.0 - Ta)                       # CUR-HOT T3: 53 W holds 200 degC
t_heat = 3.9 * 60                             # CUR-HOT T3: 25 -> 115 in 3.9 min at 250 W
dT_inf = P / G
C = t_heat * G / -math.log(1 - (115 - Ta) / dT_inf)
tau = C / G
t_150_200 = tau * math.log((dT_inf - (150 - Ta)) / (dT_inf - (200 - Ta)))
row("Loss conductance G", f"{G:.3f} W/K", "CUR-HOT T3: 53 W at 200 degC")
row("Heat capacity C", f"{C:.0f} J/K", "fit to CUR-HOT T3 (25 -> 115 degC in 3.9 min)")
row("Time constant C/G", f"{tau:.0f} s", "")
row("Check: 150 -> 200 degC", f"{t_150_200 / 60:.2f} min", "CUR-HOT T3 says 2.5 min")
check(abs(t_150_200 / 60 - 2.5) < 0.15, "one-node model reproduces CUR-HOT T3 within 0.15 min")
K_h = P / G
theta = 3.0  # 1 Hz SSR (0.5 s) + RTD 10 Hz sampling + sensor lag (ASSUMPTION)
tc = 30.0
kc_h = tau / (K_h * (tc + theta))
ti_h = min(tau, 4 * (tc + theta))
row("PI (SIMC, tau_c 30 s, theta 3 s)", f"Kc = {kc_h:.3f} /K, Ti = {ti_h:.0f} s", "config heater_gains 0.074 /K, 132 s; integral band 3 K")
row("Feedforward", "duty = (G (sp - Ta) + C dsp/dt) / P", "uses the model above")


def sim_profile(ramp_k_min: float, target: float, soak_s: float, lid_factor: float = 1.0) -> tuple[float, float]:
    """Simulates the firmware loop (10 Hz PI + FF, 1 Hz SSR) on the one-node plant; returns (ramp err, soak err)."""
    T, i_term, sp = Ta, 0.0, Ta
    slope = ramp_k_min / 60.0
    ramp_s = (target - Ta) / slope
    worst_r = worst_s = 0.0
    duty = 0.0
    g_plant = G * lid_factor
    t = 0.0
    dt = 0.001
    next_ctrl = 0.0
    while t < ramp_s + soak_s:
        if t >= next_ctrl:
            next_ctrl += 0.1
            sp = min(target, Ta + slope * t)
            s = slope if t < ramp_s else 0.0
            e = sp - T
            ff = max(0.0, (G * (sp - Ta) + C * s) / P)
            u_unsat = kc_h * e + i_term + ff
            u = min(1.0, max(0.0, u_unsat))
            di = kc_h * e * 0.1 / ti_h
            if abs(e) <= 3.0 and not (u_unsat >= 1 and di > 0) and not (u_unsat <= 0 and di < 0):
                i_term += di
            duty = u
        on = (t % 1.0) < duty
        T += ((P if on else 0.0) - g_plant * (T - Ta)) * dt / C
        if 60 < t < ramp_s:
            worst_r = max(worst_r, abs(T - sp))
        if t > ramp_s + 300:
            worst_s = max(worst_s, abs(T - target))
        t += dt
    return worst_r, worst_s


r1, s1 = sim_profile(10.0, 115.0, 600.0)
r2, s2 = sim_profile(10.0, 150.0, 600.0)
r3, s3 = sim_profile(10.0, 115.0, 600.0, lid_factor=1.6)
row("10 degC/min to 115 degC, soak (lid closed)", f"ramp error {r1:.2f} K, soak error {s1:.3f} K", "R12 / CUR-HOT-R02 +-2 K, R05 +-0.5 K")
row("10 degC/min to 150 degC, soak", f"ramp error {r2:.2f} K, soak error {s2:.3f} K", "cure profile")
row("same, lid open (losses x 1.6, FF model wrong)", f"ramp error {r3:.2f} K, soak error {s3:.3f} K", "integral corrects the model error")
check(max(r1, r2, r3) < 2.0 and max(s1, s2, s3) < 0.5, "tracking < 2 K and soak < 0.5 K in all three cases")
sw_max, sw_trip, hw_min, hw_max, bimetal = 200.0, 205.0, 208.1, 211.0, 210.0
rate_200 = (P - G * (200 - Ta)) / C
t_to_trip = (sw_trip - sw_max) / rate_200
row("Setpoint limit / software trip", f"{sw_max:.0f} / {sw_trip:.0f} degC", "R12")
row("HB3 comparator trip", f"{hw_min}-{hw_max} degC", "ELC-IOB calc D")
row("Runaway rate at 200 degC, full power", f"{rate_200:.3f} K/s; 200 -> 205 in {t_to_trip:.1f} s", "a stuck SSR; CUR-HOT T8: 200 -> 210 in 31 s")
row("Margin software trip -> hardware trip", f"{hw_min - sw_trip:.1f} K", "the software trip acts first, the hardware stays the barrier")
check(sw_trip < hw_min and sw_max < sw_trip, "200 < 205 < 208.1 degC (software below hardware)")

# ---------------------------------------------------------------- D WET limits (R11)
h("D. WET-BNC limits (FW-IO-R11)")
table()
cap, trip_lo = 100.0, 117.0
row("Solvent rpm cap / HB6 trip", f"{cap:.0f} / {trip_lo:.0f}-123 rpm", "WET-BNC 4.3, ELC-IOB HB6")
row("Cap + 1 % regulation", f"{cap * 1.01:.0f} rpm; margin to the trip {trip_lo / (cap * 1.01):.2f}x", "")
check(cap * 1.01 < trip_lo, "regulated solvent speed stays below the hardware trip")
pulse, lim_lo = 3.5, 3.6
row("Solvent pulse limit / HB7 limiter", f"{pulse} s / {lim_lo}-4.4 s", "ELC-IOB HB7")
row("Pulse timing error", "<= 1 ms (1 kHz tick)", "")
check(pulse + 0.001 < lim_lo, "firmware pulse ends before the hardware limiter")
row("DI-flow timer (hardware) vs model", "21.6-26.4 s vs 24.0 s nominal; mismatch alarm after 3.0 s", "ELC-IOB HB5 / WET-BNC E1a")
check(3.0 > 26.4 - 24.0, "mismatch debounce longer than the timer tolerance")
row("EC-OK rule", ">= 1.2 MOhm cm (25 degC, 2 %/K) for 5 s with the AQ drain open", "ELC-IOB Q1 (PM approved)")
row("DI inlet check", ">= 5 MOhm cm", "WET-BNC 4.2, site requirements")
row("Airflow loss hold-off", "30 s", "WET-BNC-R07 (calc D5)")

# ---------------------------------------------------------------- E lids and shutter (R13)
h("E. Lid and shutter timeouts (FW-IO-R13)")
table()
row("CTS/WET lid travel", "55 mm at ~50 mm/s = 1.1 s", "CTS-SPN §4 (meter-out flow controls)")
row("Lid timeout", "3.0 s (2.7x travel)", "")
row("Lock bolt timeout", "1.0 s", "solenoid, UNVERIFIED")
row("Shutter timeout / max open", "2.0 s / 20 s", "WET-EXH-R16")
check(3.0 > 2 * 1.1, "lid timeout > 2x the travel time")

# ---------------------------------------------------------------- F FFU loop (R14)
h("F. FFU Δp loop (FW-IO-R14)")
table()
# FRM-ENC open loop: +0.66 / +3.47 / +8.40 Pa at 0.1 / 0.2 / 0.3 m/s; fan duty -> face velocity 0.33 m/s at 100 %
a = 3.47 / 0.2**2
d_op = 0.2 / 0.33
k_ffu = 2 * a * 0.33**2 * d_op
tau_f, tc_f = 2.0, 2.0
kc_f = tau_f / (k_ffu * tc_f)
row("Δp model", f"dp = {a:.1f} v^2, v = 0.33 duty (UNVERIFIED fan curve)", "FRM-ENC design: 3.47 Pa at 0.2 m/s open loop")
row("Operating duty / gain", f"{d_op:.2f} / {k_ffu:.1f} Pa per duty", "")
row("PI (SIMC, tau 2 s, tau_c 2 s)", f"Kc = {kc_f:.3f} /Pa, Ti = {tau_f:.0f} s", "config ffu_gains 0.09, 2 s")
row("High mode", "duty 0.91 (0.30 m/s), back to the loop after 20 s", "FRM-ENC-R16")

# ---------------------------------------------------------------- G RS-485 (R05)
h("G. Feeder bus timing (FW-IO-R05, ICD-06 §6.6)")
table()
baud = 115200
char_us = 11 * 1e6 / baud
req = 8 * char_us
resp_rd = (5 + 2 * 2) * char_us
t35 = 1750
row("Character (8N1 + parity slot, 11 bit)", f"{char_us:.1f} us", "Modbus RTU")
row("Request / read-2 response", f"{req / 1e3:.2f} / {resp_rd / 1e3:.2f} ms", "")
row("t3.5 above 19200 Bd", f"{t35} us", "Modbus over serial line spec")
turn = 5.0
tx = req / 1e3 + t35 / 1e3 + turn + resp_rd / 1e3
row("Transaction with a 5 ms feeder turnaround (ASSUMPTION)", f"{tx:.1f} ms; timeout 20 ms, 2 retries", "")
row("Six feeders polled once", f"{6 * tx:.0f} ms", "")
check(tx < 20, "transaction fits the 20 ms timeout")

# ---------------------------------------------------------------- H host link (R01, R17, R21)
h("H. Host link budget (FW-IO-R01, R17, R21)")
table()
line_b = 110
streams, rate = 16, 100
bw = streams * rate * line_b
usb_fs_cdc = 64 * 1000  # one 64-byte bulk packet per 1 ms frame: the guaranteed floor
row("Worst stream load (16 streams x 100 Hz x ~110 B)", f"{bw / 1e3:.0f} kB/s", "")
row("USB FS CDC floor (one 64 B packet per frame)", f"{usb_fs_cdc / 1e3:.0f} kB/s", "practical TinyUSB CDC is higher (UNVERIFIED, measure at bring-up)")
row("Typical load (SW-ORC: 6 streams at 10 Hz)", f"{6 * 10 * line_b / 1e3:.1f} kB/s", "")
check(6 * 10 * line_b < usb_fs_cdc, "typical stream load inside the USB floor")
lines.append("\nThe worst case exceeds the guaranteed floor: design.md Q5 caps the total stream rate at 400 lines/s.")
arm = 1 + 1 + 1
row("arm_stop to host", f"<= {arm} ms (1 ms filter + 1 ms tick + 1 ms USB frame)", "R17 <= 20 ms (ELC-IOB-R08)")
check(arm <= 20, "arm_stop reaches the host within 20 ms")

# ---------------------------------------------------------------- I tick budget (R21)
h("I. Control tick budget (FW-IO-R21)")
table()
sr = (6 + 7 + 4 + 5) * 8 / 8e6 * 1e6 + 4 * 5
row("Shift chains in + out at 8 MHz (22 bytes + CS/latch)", f"{sr:.0f} us", "ELC-IOB §3 (SPI0, SPI1)")
rtd = 3 * 3 * 8 / 1e6 * 1e6 / 100
row("MAX31865 x 3 at 1 MHz, every 100 ms", f"{rtd:.2f} us per tick (averaged)", "read in the 10 Hz slot in 04-build")
row("Core logic (host profile, scaled)", "< 50 us", "ASSUMPTION; measured with a GPIO toggle at bring-up")
row("Tick total", f"~{sr + rtd + 50:.0f} us of 1000 us", "I2C sensor reads run as a non-blocking state machine (04-build)")
check(sr + rtd + 50 < 500, "tick < 50 % of the 1 ms period")

# ---------------------------------------------------------------- K memory (R20)
h("K. Target build (FW-IO-R20)")
table()
row("pio run -e iob (2026-12-15)", "RAM 25 644 B (4.9 %), flash 114 484 B (0.7 %)", "calcs/target_build_check.md")

text = "# FW-IO calculations (generated by fw_io_calcs.py)\n\nPlane: [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO).\n" + "\n".join(lines)
text += f"\n\n## Result\n\n{'PASS' if not fails else 'FAIL'}: {len(fails)} failed checks.\n"
OUT.write_text(text)
print(text)
sys.exit(1 if fails else 0)
