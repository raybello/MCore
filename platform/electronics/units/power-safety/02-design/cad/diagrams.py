#!/usr/bin/env python3
"""ELC-PWR schematic-level diagrams (matplotlib, deterministic): power block diagram, safety logic / wiring diagram
and the stop timing chart. Numbers from ../calcs/pwr_params.py. Run from the repo root:

    python3 platform/electronics/units/power-safety/02-design/cad/diagrams.py
Writes ../img/block_diagram.png, ../img/safety_wiring.png, ../img/stop_timing.png
"""
import math
import textwrap
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import pwr_params as P  # noqa: E402

IMG = HERE.parent / "img"
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})
C_AC, C_DC, C_SAF, C_SIG, C_EXT = "#f6d2cc", "#d6e4f7", "#fff1b8", "#e3f1df", "#eeeeee"


def blk(ax, x, y, w, h, text, fc, ec="#333", fs=7.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal",
            wrap=True)


def arrow(ax, x0, y0, x1, y1, c="#333", lw=1.1, txt=None, ls="-"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=c, lw=lw, ls=ls,
                                                                  shrinkA=0, shrinkB=0))
    if txt:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, txt, ha="center", va="bottom", fontsize=6.5, color=c)


# ============================================================================= 1. power block diagram
fig, ax = plt.subplots(figsize=(18, 9.5), dpi=130)
ax.set_xlim(0, 36)
ax.set_ylim(0, 19)
ax.axis("off")
ax.add_patch(plt.Rectangle((0.3, 0.6), 12.2, 17.8, fc="none", ec="#c0392b", ls="--", lw=1))
ax.text(0.5, 18.1, "MAINS compartment (earthed barrier, 61010-1 basic + reinforced spacing; calc G, CAD spacing table)",
        color="#c0392b", fontsize=7.5)
blk(ax, 0.6, 14.6, 2.6, 2.6, "X0 C20 inlet\nSchurter EF12\nfilter + 2-pole\nswitch + 16 A\nthermal CB", C_AC)
blk(ax, 4.0, 15.6, 2.2, 1.2, "L / N / PE bus\nXL XN XPE", C_AC)
arrow(ax, 3.2, 15.9, 4.0, 16.2)
ax.plot([3.7, 4.0], [15.6, 15.6], color='#333', lw=1.1)
fz = [("F1 10 A T", "PS1 HRP-600-24\nmotion + arm\n24 V 648 W, PFC"), ("F2 10 A T", "PS2 HRP-600-24\nheater\n24 V 648 W, PFC"),
      ("F3 6.3 A T", "PS3 HDR-150-24 control 24 V\nPS4 HDR-150-12  12 V\nPS5 MDR-60-5  5 V"),
      ("F4 4 A T", "XS1 C13 outlet\nvacuum pump 150 W"), ("F5 2 A T", "XS2 C13 outlet\nFFU 60 W")]
for i, (f, psu) in enumerate(fz):
    y = 13.6 - i * 2.8
    blk(ax, 4.0, y, 2.2, 1.1, f, C_AC)
    arrow(ax, 3.7, y + 0.55, 4.0, y + 0.55)
    blk(ax, 7.2, y - 0.4, 4.9, 1.9, psu, C_AC if i >= 3 else "#f0dcd8")
    arrow(ax, 6.2, y + 0.55, 7.2, y + 0.55)
ax.plot([3.7, 3.7], [15.6, 3.05], color="#333", lw=1.1)
ax.text(0.6, 13.6, "PE: inlet → enclosure stud → frame,\ndeck plates 1+2, each PSU, barrier,\nlid (≤ 0.1 Ω, calc G1)",
        fontsize=7)
ax.text(0.6, 1.0, "Leakage at 120 V: 2.6 mA incl. pump + FFU\n(≤ 3.5 mA); 240 V: 4.3 mA → Q4", fontsize=7, color="#c0392b")
# DC side
ax.text(13.0, 18.1, "SELV compartment, 24 V max outside the enclosure (DR-10)", color="#1f4e8c", fontsize=7.5)
blk(ax, 13.0, 14.9, 3.0, 1.6, "C1 4700 µF bus\n(ARM-INT R13 stop\nenergy: +3.4 V)", C_DC)
arrow(ax, 12.1, 14.15, 13.0, 15.4, txt="24 V")
blk(ax, 17.0, 15.9, 3.8, 1.6, "K1 + K2\n3RT2016 DC, Cat 0\n(MAIN, SO1)", C_SAF, bold=True)
blk(ax, 17.0, 13.5, 3.8, 1.6, "K5A + K5B\n3RT2016 DC, Cat 1\n(ARM, SO2 off-delay 400 ms)", C_SAF, bold=True)
arrow(ax, 16.0, 15.9, 17.0, 16.6)
arrow(ax, 16.0, 15.3, 17.0, 14.3)
blk(ax, 21.9, 16.6, 5.6, 1.6, "MOTION rail F11 MCB-A 2 A, F12 MCB-B 2 A,\nF13 CTS spin 7.5 A, F14 WET spin 7.5 A,\n"
    "F15 tool port 2 A; R1 10 Ω bleeder via K1 NC", C_DC)
blk(ax, 21.9, 13.6, 5.6, 1.4, "ARM rail F20 15 A → B601-DM\n(240 W peak) + Seeed discharge module", C_DC)
arrow(ax, 20.8, 16.7, 21.9, 17.3)
arrow(ax, 20.8, 14.3, 21.9, 14.3)
blk(ax, 13.0, 10.6, 3.0, 1.6, "PS2 out", C_DC)
arrow(ax, 12.1, 11.35, 13.0, 11.4, txt="24 V")
blk(ax, 17.0, 10.6, 3.8, 1.6, "K6 + K7 (HEAT, SO4)", C_SAF, bold=True)
arrow(ax, 16.0, 11.4, 17.0, 11.4)
blk(ax, 21.9, 10.6, 5.6, 1.6, "F30 15 A → CUR-HOT: 2 bimetals +\nDC SSR (IOB PWM) on the unit, ≤ 250 W\nF31 15 A reserve 250 W", C_DC)
arrow(ax, 20.8, 11.4, 21.9, 11.4)
blk(ax, 13.0, 6.6, 3.0, 2.4, "PS3 control 24 V\n(unswitched)\nsafety controller,\ncoils, sensors", C_DC)
arrow(ax, 12.1, 8.55, 13.0, 7.8)
blk(ax, 17.0, 7.9, 3.8, 1.3, "A1 PNOZmulti 2 m B0 + A2 EF 8DI\n28 in / 4 safety out", C_SAF, bold=True)
blk(ax, 17.0, 6.2, 3.8, 1.3, "K3 + K4 force-guided\n(WET PERMIT, SO3)", C_SAF, bold=True)
arrow(ax, 16.0, 8.4, 17.0, 8.5)
arrow(ax, 16.0, 7.0, 17.0, 6.85)
blk(ax, 21.9, 6.0, 5.6, 1.6, "WET valve rail 24 V F47 2 A: wet valves,\nV9/V10, pot supply; pot VENT normally\n"
    "open (de-energised = vented)", C_DC)
arrow(ax, 20.8, 6.85, 21.9, 6.85)
blk(ax, 21.9, 8.0, 5.6, 1.6, "F40-F46, F48: PNOZ, SAFETY-OK bus (K1+K2\naux NO, 4 × 50 mA PTC), IOB + 24 V\n"
    "valves, guard locks (via K5 NC), LED, fans", C_DC)
arrow(ax, 16.0, 8.0, 21.9, 8.8)
blk(ax, 13.0, 3.6, 3.0, 1.4, "PS4 12 V → F50 PC 5 A,\nF51 fans 3 A", C_DC)
blk(ax, 13.0, 1.6, 3.0, 1.4, "PS5 5 V → F60 logic,\nUSB hubs, cameras", C_DC)
arrow(ax, 12.1, 8.0, 13.0, 4.3)
arrow(ax, 12.1, 7.7, 13.0, 2.3)
# external
blk(ax, 28.4, 15.8, 5.8, 2.4, "Operator panel (SELV)\nS1 e-stop · S3 reset MAIN ·\nS4 reset WET · S10 key DEV/AUTO ·\n"
    "H1 SAFETY OK · S5 door request ·\nX10 M12 → S11 enabling device", C_EXT)
blk(ax, 28.4, 12.6, 5.8, 2.6, "Field safety inputs\nS2 wet-side e-stop · B10/B11 front door\n(coded, guard lock) · B12 wet door ·"
    "\nB13 smoke + B18 heat (SF-13) · B14 airflow\n(WET-EXH) · B15/B16 leaks · B17 WET lid", C_EXT)
blk(ax, 28.4, 9.4, 5.8, 2.6, "To ELC-IOB (≤ 10 mA each)\nmain_ok, wet_permit, arm_power,\nheat_ok, ARM STOP (SO1 tap),\n"
    "device aux contacts (ICD-09 9.6),\nFAULT MCB-A/B, arm", C_SIG)
blk(ax, 28.4, 6.2, 5.8, 2.6, "To ELC-MCB A/B\n24 V motion rail (20-28 V)\nSAFETY-OK 24 V = run (8 mA each)\nFAULT ← open collector", C_SIG)
arrow(ax, 28.4, 13.9, 20.8, 8.6, c="#8a6d00", ls="--")
arrow(ax, 28.4, 17.0, 20.8, 8.9, c="#8a6d00", ls="--")
arrow(ax, 27.5, 8.8, 28.4, 10.7, c="#2f7a2f")
arrow(ax, 27.5, 17.4, 28.4, 7.5, c="#2f7a2f")
ax.text(13.0, 0.7, f"Plausible peak AC 1026 W (≤ 1500, SYS-018); worst 1201 W, 1478 W with the unused 250 W heater reserve. "
        "calc A. Parts: bom.csv. Pin-outs: design.md §8.", fontsize=7.5)
ax.set_title("ELC-PWR power distribution, block diagram (schematic level)", fontsize=11, loc="left")
fig.tight_layout()
fig.savefig(IMG / "block_diagram.png")
plt.close(fig)

# ============================================================================= 2. safety logic / wiring
fig, ax = plt.subplots(figsize=(16, 10), dpi=130)
ax.set_xlim(0, 32)
ax.set_ylim(0, 20)
ax.axis("off")
inputs = [
    ("I0/I1", "S1 front e-stop + S2 wet e-stop, 2 × NC in series per channel, test pulses T0/T1", "2"),
    ("I2/I3", "B10 + B11 front doors L, R: coded guard-locking switches, OSSD pair (door closed AND locked), chained", "2"),
    ("I4/I5", "B12 wet-side door: coded switch OSSD pair", "2"),
    ("I6/I20", "SF-13 2 channels, diverse: B13 photoelectric smoke (relay NC) + B18 57 °C/ROR heat (NC), discrepancy", "2"),
    ("I7/I8", "S10 key switch, 2 × NO (DEV)", "2"),
    ("I9/I10", "S11 enabling device, 2 channels (position 2 = closed)", "2"),
    ("I11", "B14 airflow switch NO (closes on flow, Dwyer 1910) in series with S10 NC (AUTO)", "1"),
    ("I12", "B15 + B16 leak sensors + B17 WET lid closed, in series (single channel)", "1"),
    ("I13", "S3 RESET MAIN (falling edge, monitored)", "1"),
    ("I14", "S4 RESET WET (falling edge, monitored)", "1"),
    ("I15", "EDM K1/K2 mirror NC in series", "1"),
    ("I16", "EDM K5A/K5B mirror NC in series", "1"),
    ("I17", "EDM K3/K4 force-guided NC in series", "1"),
    ("I18", "EDM K6/K7 mirror NC in series", "1"),
    ("I19", "ARM OFF request from the IOB (24 V = keep on; low opens SO2 for a door request, safe direction)", "1"),
    ("I21-I27", "spare (A2 PNOZ m EF 8DI expansion, 8 inputs)", "7"),
]
ax.text(0.3, 19.4, "Safety controller A1 Pilz PNOZmulti 2 m B0: + A2 EF 8DI: inputs (21 of 28 used, 7 spare)", fontsize=9, weight="bold")
for i, (t, txt, n) in enumerate(inputs):
    y = 18.6 - i * 0.6
    ax.add_patch(plt.Rectangle((0.3, y - 0.25), 1.4, 0.5, fc=C_SAF, ec="#333", lw=0.6))
    ax.text(1.0, y, t, ha="center", va="center", fontsize=7)
    ax.text(1.9, y, txt, va="center", fontsize=7)
logic = [
    ("SO1  MOTION (Cat 0)", "= ESTOP ∧ SF13 ∧ WETDOOR ∧ FRONT(closed+locked) ∧ EDM1 ∧ RESET_MAIN latch",
     "K1, K2 → motion rail; SAFETY-OK via K1+K2 aux NO; ARM STOP = SO1 tapped (diode) to IOB"),
    ("SO2  ARM (Cat 1)", "= ESTOP ∧ SF13 ∧ WETDOOR ∧ ARM_ON_REQ ∧ [FRONT ∨ (KEY_DEV ∧ ENABLE)] ∧ EDM2 ∧ RESET_MAIN "
     "latch; off-delay 400 ms", "K5A, K5B → arm rail; K5 aux NC × 2 in the guard-lock solenoid supply (power-to-unlock)"),
    ("SO3  WET PERMIT", "= SO1 ∧ AIRFLOW∧KEY_AUTO (on-delay 30 s purge) ∧ LEAKS∧LID ∧ ¬KEY_DEV ∧ EDM3 ∧ RESET_WET latch",
     "K3, K4 → 24 V wet valve rail; pot vent normally open"),
    ("SO4  HEAT", "= SO1 ∧ SO3 ∧ EDM4 (RESET_WET latch)", "K6, K7 → heater rail F30 → CUR-HOT (2 bimetals 210 ± 5 °C + DC SSR on the unit, CUR-HOT design)"),
]
ax.text(16.6, 19.4, "Logic (PNOZmulti Configurator; each output: semiconductor, 2 contactors + feedback = Cat 3)", fontsize=9,
        weight="bold")
for i, (o, f, a) in enumerate(logic):
    y = 18.2 - i * 2.2
    blk(ax, 16.6, y - 0.75, 3.4, 1.5, o, C_SAF, bold=True, fs=8)
    ax.text(20.3, y + 0.35, f, fontsize=7, va="center", wrap=True)
    ax.text(20.3, y - 0.4, "→ " + a, fontsize=7, va="center", color="#1f4e8c", wrap=True)
ax.text(16.6, 9.0, "Behaviour", fontsize=9, weight="bold")
beh = [
    "E-stop / SF-13 (either detector, 1oo2) / wet door: SO1, SO3, SO4 off ≤ 20 ms (motion rail < 2.4 V at 79 ms, heater off at 44 ms); SO2 off "
    "after 400 ms (K5 open 403-448 ms) while the arm parks on ARM STOP (≤ 300 ms).",
    "Front door: locked while K5 is closed. Door request (S5 → IOB → SW-ORC) parks the arm, then drops I19 (ARM OFF "
    "request) so SO2 opens; with K5 open the IOB energises the lock solenoids; the door opens; SO1 stays off until closed + reset.",
    "Development mode: key S10 to DEV (removable only in AUTO) → I11 opens (no WET PERMIT, no heat); with a front door "
    "open SO2 runs only while S11 is held in position 2; release or panic → Cat 1 stop (ARM STOP + 400 ms).",
    "Airflow lost or leak: SO3 + SO4 off ≤ 20 ms after the contact opens (switch time constant ≤ 1 s, SF-05/06); "
    "return needs 30 s of continuous airflow and RESET WET.",
    "Mains dropout: all outputs off; on return nothing restarts until RESET MAIN (R22).",
    "Heater over-temperature (SF-08, CUR-HOT design): IOB comparator 210 °C disables the SSR (ch 1); a manual-reset "
    "bimetal 210 ± 5 °C in series with each heater breaks its current (ch 2).",
    "SF-13: B13 (smoke) and B18 (heat) on one 2-channel input with discrepancy monitoring; either opening trips SO1-SO4 "
    "and the arm Cat 1; a discrepancy (one channel open alone > 5 s after the other is back) latches a fault. Monthly "
    "test-button check of each detector separately, logged (SAF-HAZ SOP) = proof test.",
]
for i, b in enumerate(beh):
    ax.text(16.6, 8.3 - i * 1.25, textwrap.fill("• " + b, 118), fontsize=7, va="top")
ax.text(0.3, 8.6, "Wiring rules", fontsize=9, weight="bold")
rules = ["Dual-channel inputs on separate cables or with test-pulse cross-fault detection (T0/T1); e-stops chained ≤ 2 "
         "devices (ISO/TR 24119 masking: PL d kept).",
         "Contactor coils with varistor suppression (no diode: it would triple the drop-out time, calc C).",
         "SAFETY-OK: PS3 → F41 0.5 A → K1 aux NO → K2 aux NO → 4 branches with 50 mA PTC → MCB-A, MCB-B, 2 spare.",
         "Guard-lock solenoids: PS3 → F43 → K5A aux NC → K5B aux NC → IOB unlock relay → B10/B11 lock coils.",
         "Status to IOB: main_ok K1 aux NO, wet_permit K3 aux NO, arm_power K5A aux NO, heat_ok K6 aux NO; device aux "
         "contacts (e-stop 3rd contact, door/lock status outputs, key 4th contact, enable monitor) direct to the IOB.",
         "Ferrules on all stranded ends; AWG per calc B; SELV cables exit via M20 glands on the back wall."]
for i, r in enumerate(rules):
    ax.text(0.3, 7.9 - i * 1.15, textwrap.fill("• " + r, 100), fontsize=7, va="top")
ax.set_title("ELC-PWR safety logic and wiring (schematic level). PL: SF-01/02/03/13/14 reach PL d (calc I); SF-13 "
             "with 2 diverse detectors (PM decision Q3)", fontsize=10, loc="left")
fig.savefig(IMG / "safety_wiring.png")
plt.close(fig)

# ============================================================================= 3. stop timing chart
t = [i for i in range(0, 601, 2)]
k_open = P.T_PNOZ_MS + P.T_CONTACTOR_OPEN_MS[1] * P.VARISTOR_FACTOR + P.T_ARC_MS
tau = P.R_BLEED * P.C_MOTION_RAIL_UF * 1e-3


def motion_v(x):
    return 24.0 if x < k_open else 24.0 * math.exp(-(x - k_open) / tau)


def arm_v(x, a):
    td = P.ARM_DETECT_MS
    if x < td:
        return P.ARM_V_FREE * 1e3
    return max(0.0, P.ARM_V_FREE * 1e3 - a * (x - td))


k5 = P.T_OFF_DELAY_ARM_MS * (1 + P.TIMER_TOL) + k_open
fig, axs = plt.subplots(5, 1, figsize=(11, 8), dpi=130, sharex=True)
axs[0].step([0, 0, 600], [1, 0, 0], where="post", color="k")
axs[0].set_ylabel("trigger\n(e-stop)")
axs[1].step([0, P.T_PNOZ_MS, 600], [1, 0, 0], where="post", color="#b8860b", label="SO1 / ARM STOP / SO3 / SO4")
axs[1].step([0, P.T_OFF_DELAY_ARM_MS + P.T_PNOZ_MS, 600], [1.05, 0.05, 0.05], where="post", color="#8e44ad",
            label="SO2 (400 ms off-delay)")
axs[1].legend(loc="upper right", fontsize=7)
axs[1].set_ylabel("controller\noutputs")
axs[2].plot(t, [motion_v(x) for x in t], color="#1f77b4", label="motion rail (1500 µF, 10 Ω bleeder)")
axs[2].step([0, k_open, 600], [24, 0, 0], where="post", color="#d62728", label="heater rail")
axs[2].axhline(P.V_SAFE, ls=":", color="k")
axs[2].axvline(100, ls="--", color="r")
axs[2].text(102, 18, "R04 100 ms", color="r", fontsize=7)
axs[2].legend(loc="upper right", fontsize=7)
axs[2].set_ylabel("V")
axs[3].plot(t, [arm_v(x, P.ARM_A_NOWAFER) for x in t], label="arm TCP, no wafer (2 m/s²)")
axs[3].plot(t, [arm_v(x, P.ARM_A_WAFER) for x in t], label="arm TCP, wafer (1 m/s²)")
axs[3].legend(loc="upper right", fontsize=7)
axs[3].set_ylabel("mm/s")
axs[4].step([0, k5, 600], [24, 0, 0], where="post", color="#8e44ad", label="arm rail (K5A/K5B)")
axs[4].axvline(500, ls="--", color="r")
axs[4].axvline(P.ARM_DETECT_MS + P.ARM_V_FREE / P.ARM_A_WAFER * 1e3 + 100, ls=":", color="g")
axs[4].text(503, 15, "ADR-0019 500 ms", color="r", fontsize=7)
axs[4].text(405, 5, "stop + 100 ms", color="g", fontsize=7, ha="right")
axs[4].set_ylabel("V")
axs[4].set_xlabel("time after the trigger [ms]")
axs[4].legend(loc="upper right", fontsize=7)
fig.suptitle(f"ELC-PWR stop sequence (calc C, D): motion rail < 2.4 V at {k_open + tau * math.log(10):.0f} ms, heaters "
             f"off at {k_open:.0f} ms, arm stopped by 300 ms, K5 open at {k5:.0f} ms (max)", fontsize=10)
fig.tight_layout()
fig.savefig(IMG / "stop_timing.png")
plt.close(fig)
print("wrote block_diagram.png, safety_wiring.png, stop_timing.png")
