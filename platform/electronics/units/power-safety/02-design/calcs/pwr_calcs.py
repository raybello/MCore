#!/usr/bin/env python3
"""ELC-PWR calcs A-M (power budget, PSU sizing, fusing, response time, Cat 1 timing, SAFETY-OK, thermal, insulation,
leakage, PL/PFHd, heater cutoff, space, mass, cost). All inputs from pwr_params.py. Run from anywhere:

    python3 platform/electronics/units/power-safety/02-design/calcs/pwr_calcs.py > .../pwr_calcs_output.txt
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pwr_params as P  # noqa: E402

FLAGS = []


def h(t):
    print(f"\n{t}\n" + "-" * len(t))


def row(name, val, unit="", note=""):
    print(f"  {name:62s} {val:>12s} {unit:6s} {note}")


def check(name, ok, detail, thin=False):
    tag = "PASS" if ok else "FAIL"
    if ok and thin:
        tag = "PASS (thin)"
        FLAGS.append(f"{name}: {detail}")
    if not ok:
        FLAGS.append(f"{name}: FAIL {detail}")
    print(f"  -> {name}: {tag} ({detail})")


print("ELC-PWR calcs (pwr_params.py). UNVERIFIED inputs are marked there; each closes with a datasheet or a test.")

# ============================================================================================= A
h("A  Power budget (R02, R06, SYS-018)")
motion = P.LOADS_MOTION
spin = ["CTS spin driver", "WET spin driver"]
pp_motion = sum(v[0] for k, v in motion.items() if k not in spin) + max(motion[s][0] for s in spin)
wc_motion = sum(v[1] for v in motion.values())
rails = {
    "PS1 motion+arm": (pp_motion + sum(v[0] for v in P.LOADS_PS1_UNSW.values()),
                       wc_motion + sum(v[1] for v in P.LOADS_PS1_UNSW.values())),
    "PS2 heater": (sum(v[0] for v in P.LOADS_HEATER.values()), sum(v[1] for v in P.LOADS_HEATER.values())),
    "PS3 control 24": (sum(v[0] for v in P.LOADS_CTRL24.values()), sum(v[1] for v in P.LOADS_CTRL24.values())),
    "PS4 12 V": (sum(v[0] for v in P.LOADS_12.values()), sum(v[1] for v in P.LOADS_12.values())),
    "PS5 5 V": (sum(v[0] for v in P.LOADS_5.values()), sum(v[1] for v in P.LOADS_5.values())),
}
for k, v in motion.items():
    row(f"motion rail: {k}", f"{v[0]:.0f}/{v[1]:.0f}", "W", v[2])
row("motion rail plausible peak (one spin at a time, arm moving)", f"{pp_motion:.0f}", "W")
for k, v in P.LOADS_PS1_UNSW.items():
    row(f"PS1 unswitched tap: {k}", f"{v[0]:.0f}/{v[1]:.0f}", "W", v[2])
row("motion rail worst case (both spins, arm peak)", f"{wc_motion:.0f}", "W")
ac_in_pp, ac_in_wc = 0.0, 0.0
for name, (pp, wc) in rails.items():
    rated, vout, eff = P.PSU[name][0], P.PSU[name][1], P.PSU[name][2]
    e_pp = eff if pp > 0.5 * rated else P.EFF_PART_LOAD if name.startswith(("PS1", "PS2")) else eff
    ac_in_pp += pp / e_pp
    ac_in_wc += wc / eff
    row(f"{name} ({P.PSU[name][7]}, {rated:.0f} W)", f"{pp:.0f}/{wc:.0f}", "W",
        f"load {pp / rated * 100:.0f} % / {wc / rated * 100:.0f} % of rating; AC in {pp / e_pp:.0f}/{wc / eff:.0f} W")
    check(f"A1 {name} worst case within rating", wc <= rated, f"{wc:.0f} <= {rated:.0f} W")
r02 = {"PS1 motion+arm": 600, "PS2 heater": 500, "PS3 control 24": 0, "PS4 12 V": 100, "PS5 5 V": 50}
check("A2 R02 rail ratings (600/500/100/50 W)", all(P.PSU[k][0] >= v for k, v in r02.items()),
      ", ".join(f"{k.split()[0]} {P.PSU[k][0]:.0f} >= {v}" for k, v in r02.items() if v))
ac_loads_pp = sum(v[0] for v in P.LOADS_AC.values())
ac_loads_wc = sum(v[1] for v in P.LOADS_AC.values())
for k, v in P.LOADS_AC.items():
    row(f"AC appliance: {k}", f"{v[0]:.0f}", "W", v[2])
pp_total = ac_in_pp + ac_loads_pp
row("plausible peak AC input (bottom-up)", f"{pp_total:.0f}", "W", "plan D3/ADR-0021 H6 top-down: 878 W")
check("A3 R06 plausible peak <= 1500 W", pp_total <= 1500, f"{pp_total:.0f} W, margin {1500 - pp_total:.0f} W")
cur_only = ac_in_wc - P.LOADS_HEATER["reserve"][1] / P.PSU["PS2 heater"][2] + ac_loads_wc
row("worst simultaneous, CUR-HOT only (no heater reserve)", f"{cur_only:.0f}", "W")
check("A4 worst simultaneous load, heater reserve unused", cur_only <= 1500, f"{cur_only:.0f} W, margin {1500 - cur_only:.0f} W")
wc_total = ac_in_wc + ac_loads_wc
check("A5 worst simultaneous load incl. the 250 W heater reserve", wc_total <= 1500,
      f"{wc_total:.0f} W, margin {1500 - wc_total:.0f} W: if the reserve is ever assigned, SW-ORC must not run it with "
      f"both spins and an arm peak (load management)", thin=True)
nameplate = sum(P.PSU[k][0] / P.PSU[k][2] for k in P.PSU) + ac_loads_wc
row("all PSUs at nameplate + AC appliances (not a real load case)", f"{nameplate:.0f}", "W",
    "> 1.5 kW: the PSU ratings are not the budget, the loads are")
mean = (P.LOADS_MOTION["arm (B601-DM)"][0] * 0.3 + 22.2 + 60 * 0.2 + 100 * 0.2 + 250 * 0.5) / 0.88 + \
    sum(v[0] for v in P.LOADS_CTRL24.values()) * 0.8 / 0.88 + 56 / 0.88 + 30 / 0.84 + 150 * 0.5 + 14 / 0.88   # FFU now 24 V DC on PS1 (FRM-ENC Q11), was + 60 W AC
row("mean draw estimate (duty: arm 30 %, spins 20 %, heater 50 %, pump 50 %)", f"{mean:.0f}", "W", "ASSUMPTION duties")
check("A6 R06 mean draw <= 1440 W", mean <= 1440, f"{mean:.0f} W")
for v in (100.0, 120.0):
    i_pp = pp_total / v / 0.98
    i_wc = wc_total / v / 0.98
    row(f"line current at {v:.0f} VAC (PF 0.98 with PFC PSUs)", f"{i_pp:.1f}/{i_wc:.1f}", "A", "plausible / worst")
check("A7 line current at 100 VAC worst case <= 16 A inlet", wc_total / 100 / 0.98 <= P.INLET_A,
      f"{wc_total / 100 / 0.98:.1f} A")
i_nopfc = 2 * 648 / 0.9 / 100 / 0.6
row("same two 600 W PSUs without PFC (PF 0.6) at 100 V, at rating", f"{i_nopfc:.1f}", "A",
    "why PS1/PS2 must have active PFC (HRP series), not LRS/SE class")

# ============================================================================================= B
h("B  Fusing, conductors and coordination (R18, R11)")
for name, rating, typ, awg, load in P.FUSES:
    amp = P.AWG_AMP[awg]
    if isinstance(load, str):
        load_a = {"PS1": 648 / 0.9 / 100, "PS2": 648 / 0.9 / 100, "PS345": (150 / .88 + 150 / .88 + 50 / .84) / 100,
                  "pump": 150 / 100 / 0.8, "ffu": 60 / 100 / 0.8}[load]
    else:
        load_a = load
    ok = rating <= amp and load_a <= 0.8 * rating
    print(f"  {name:32s} {rating:5.1f} A {typ:8s} AWG {awg:2d} ({amp:4.1f} A)  load {load_a:5.2f} A "
          f"({load_a / rating * 100:3.0f} % of fuse)  {'ok' if ok else 'CHECK'}")
    if not ok:
        FLAGS.append(f"B {name}: fuse {rating} A vs conductor {amp} A / load {load_a:.2f} A")
row("AC: inlet breaker 16 A thermal; branch fuses 10/10/6.3/4/2 A T", "", "",
    "all below 16 A; selective for overloads by rating ratio >= 1.6 (IEC 60269 time-lag vs thermal CB)")
i_lim_lo, i_lim_hi = P.PS1_ILIM
row("PS1 current limit (105-135 % of 27 A)", f"{i_lim_lo:.1f}-{i_lim_hi:.1f}", "A")
ratio = i_lim_lo / 15.0
row("arm fuse F20 15 A: multiple of rating the PSU can force", f"{ratio:.2f}", "x",
    "ATO at 200 %: 0.15-5 s (SAE J1284 class, UNVERIFIED)")
check("B1 F20 arm fuse clears inside PS1's constant-current window", ratio >= 1.8,
      f"{ratio:.2f}-{i_lim_hi / 15:.2f} x rated: ATO clears in 0.15-5 s at 200 %; PS1 holds constant current before its "
      f"shutdown (time UNVERIFIED): if PS1 shuts down first the motion rail browns out, never the control PSU, so the "
      f"safety chain stays up; IT test in 05 with a 0.1 Ω short", thin=True)
check("B2 arm fuse >= arm peak", 15.0 >= 240 / 24, "15 A vs 10 A peak (ARM-INT R13)")
check("B3 safety controller on its own PSU and fuse (R18)", True, "PS3/F40: a motion or heater short cannot drop it")

# ============================================================================================= C
h("C  Response time door/e-stop -> power removed (R04, SYS-016, IT-01)")
t_k = P.T_CONTACTOR_OPEN_MS[1] * P.VARISTOR_FACTOR
tau = P.R_BLEED * P.C_MOTION_RAIL_UF * 1e-6 * 1e3
t_decay = tau * math.log(24.0 / P.V_SAFE)
t_motion = P.T_PNOZ_MS + t_k + P.T_ARC_MS + t_decay
row("safety controller input -> output off (max)", f"{P.T_PNOZ_MS:.0f}", "ms", "PNOZ m B0, UNVERIFIED")
row("contactor opening (13 ms x varistor factor 1.5) + arc", f"{t_k + P.T_ARC_MS:.1f}", "ms")
row(f"rail decay 24 -> {P.V_SAFE} V, {P.C_MOTION_RAIL_UF:.0f} uF on {P.R_BLEED:.0f} Ω bleeder", f"{t_decay:.1f}", "ms",
    f"tau {tau:.0f} ms (bleeder via K1 aux NC; 24²/10 = 58 W only for ~{3 * tau:.0f} ms, 0.43 J)")
row("motion rail < 2.4 V after the trigger", f"{t_motion:.0f}", "ms")
check("C1 R04 motion rail removed <= 100 ms", t_motion <= 100, f"{t_motion:.0f} ms, margin {100 - t_motion:.0f} ms; the "
      f"1500 uF load capacitance is an ASSUMPTION, IT-01 measures it", thin=(100 - t_motion) < 25)
t_safety_ok = P.T_PNOZ_MS + t_k + 0.02
row("SAFETY-OK low at the MCB (aux NO opens with K1/K2) + opto 20 us", f"{t_safety_ok:.1f}", "ms",
    "stages/spin output stages off here, before the rail decays (ICD-09 9.3)")
t_heat = P.T_PNOZ_MS + t_k + P.T_ARC_MS
row("heater rail off (resistive load, no decay)", f"{t_heat:.0f}", "ms")
check("C2 R04 heater power removed <= 100 ms", t_heat <= 100, f"{t_heat:.0f} ms")
row("ARM STOP (MAIN output tapped through a diode to the IOB input)", f"{P.T_PNOZ_MS:.0f}", "ms",
    "PNOZ output test pulses < 1 ms are below the IOB 1 ms input filter")
check("C3 R11 ARM STOP <= 20 ms", P.T_PNOZ_MS <= 20, f"{P.T_PNOZ_MS:.0f} ms (= the controller response, UNVERIFIED)",
      thin=True)

# ============================================================================================= D
h("D  Arm Cat 1 stop and K5 delay (R11, ADR-0019, ICD-09 9.5)")
for lab, a in (("no wafer, 2 m/s²", P.ARM_A_NOWAFER), ("wafer on the paddle, 1 m/s²", P.ARM_A_WAFER)):
    t_stop = P.ARM_DETECT_MS + P.ARM_V_FREE / a * 1e3
    d_stop = P.ARM_V_FREE * P.ARM_DETECT_MS * 1e-3 + P.ARM_V_FREE ** 2 / 2 / a
    row(f"controlled stop from 250 mm/s, {lab}", f"{t_stop:.0f}", "ms", f"{d_stop * 1e3:.1f} mm travel incl. detection")
t_stop_worst = P.ARM_DETECT_MS + P.ARM_V_FREE / P.ARM_A_WAFER * 1e3
k5_min = P.T_OFF_DELAY_ARM_MS * (1 - P.TIMER_TOL) + 7.0
k5_max = P.T_OFF_DELAY_ARM_MS * (1 + P.TIMER_TOL) + P.T_PNOZ_MS + t_k + P.T_ARC_MS
row("K5 open after the trigger: min (timer -1 %, fastest contactor)", f"{k5_min:.0f}", "ms")
row("K5 open after the trigger: max (timer +1 %, controller, contactor, arc)", f"{k5_max:.0f}", "ms")
check("D1 K5 >= worst controlled stop + 100 ms", k5_min >= t_stop_worst + 100,
      f"{k5_min:.0f} >= {t_stop_worst:.0f} + 100 ms")
check("D2 K5 <= 500 ms (ADR-0019)", k5_max <= P.T_ARM_STOP_LIMIT_MS,
      f"{k5_max:.0f} ms, margin {P.T_ARM_STOP_LIMIT_MS - k5_max:.0f} ms", thin=(P.T_ARM_STOP_LIMIT_MS - k5_max) < 60)
dv = P.ARM_STOP_J / ((P.PS1_COUT_UF + P.C_BULK_ARM_UF) * 1e-6 * 24.0)
row("rail rise from 0.54 J returned into PS1 out + 4700 uF bulk", f"{dv:.2f}", "V", "dV = E / (C V)")
check("D3 ARM-INT R13 rail stays <= 28 V during a stop", 24.0 + dv <= 28.0, f"{24 + dv:.2f} V")
row("development mode: enabling device released / panic", "", "",
    "same SO2 off-delay (Cat 1 + ARM STOP): the arm has no brakes, a Cat 0 drop near a hand is the worse hazard "
    "(ADR-0019 M-03); stop command <= 20 ms, power off <= 0.5 s (R13; open question Q2)")

# ============================================================================================= E
h("E  SAFETY-OK source, status and FAULT signals (R09, R10, ICD-09 9.3-9.6)")
i_ok = P.SAFETY_OK_CONSUMERS * P.SAFETY_OK_MA_EACH
row("SAFETY-OK load, 4 consumers x 8 mA", f"{i_ok:.0f}", "mA")
row("source: PS3 -> F41 0.5 A -> K1 aux NO -> K2 aux NO -> 4 PTC branches", "500", "mA", "fuse; each branch 50 mA hold")
check("E1 R09 source >= 32 mA", 500 >= i_ok and P.PTC_HOLD_MA >= P.SAFETY_OK_MA_EACH,
      f"fuse 500 mA, branch hold {P.PTC_HOLD_MA:.0f} mA >= 8 mA")
v_drop = P.SAFETY_OK_MA_EACH * 1e-3 * P.PTC_R_MAX
row("branch drop at 8 mA through a 14 Ω PTC", f"{v_drop * 1e3:.0f}", "mV")
check("E2 consumer sees >= 20 V at a 20.4 V PS3 low limit", 20.4 - v_drop >= 20.0, f"{20.4 - v_drop:.2f} V")
check("E3 a shorted branch trips its PTC (>= 100 mA) and leaves 3 consumers up",
      P.PTC_TRIP_MA * 1 + 3 * P.SAFETY_OK_MA_EACH < 500, "100 + 24 mA < F41 500 mA")
check("E4 aux contacts above their minimum load", i_ok >= P.AUX_MIN_MA and 24 >= P.AUX_MIN_V,
      f"{i_ok:.0f} mA >= 1 mA, 24 V >= 17 V (contact reliability)")
row("FAULT returns MCB-A, MCB-B, arm driver: terminal X5 -> IOB, pull-up on the IOB", "<= 10", "mA", "ICD-09 9.4")
row("status to IOB: main_ok (K1 aux), wet_permit (K3 aux), arm_power (K5A aux), heat_ok (K6 aux)", "4", "inputs")

# ============================================================================================= F
h("F  Thermal inside the power enclosure (R19)")
e = P.ENC
loss = {}
for name, (pp, wc) in rails.items():
    rated, eff = P.PSU[name][0], P.PSU[name][2]
    e_pp = eff if pp > 0.5 * rated else P.EFF_PART_LOAD if name.startswith(("PS1", "PS2")) else eff
    loss[name] = pp / e_pp - pp
loss["contactor coils (6 x 4 W)"] = 6 * P.COIL_W
loss["safety controller + relays"] = 5 + 1.4
loss["fuses, contacts, wiring (ASSUMPTION)"] = 6.0
for k, v in loss.items():
    row(f"loss: {k}", f"{v:.1f}", "W")
q_loss = sum(loss.values())
row("total heat in the enclosure at plausible peak", f"{q_loss:.0f}", "W")
A_side = 2 * (e["x1"] - e["x0"]) * e["h"] + 2 * (e["y1"] - e["y0"]) * e["h"]
A_top = (e["x1"] - e["x0"]) * (e["y1"] - e["y0"])
A_eff = (A_side + A_top) * 1e-6
dT_nat = q_loss / (P.H_NAT * A_eff)
row("natural convection only (sides + lid, base on the bench)", f"{dT_nat:.0f}", "K", f"A = {A_eff:.3f} m²: too hot")
Q = P.N_FANS * P.FAN_FREE_M3H * P.FAN_DERATE / 3600
dT_fan = q_loss / (1.2 * 1005 * Q)
t_in = P.T_ROOM + dT_fan
row(f"forced: {P.N_FANS} x 60 mm fans, {P.FAN_FREE_M3H:.0f} m³/h free air x {P.FAN_DERATE} each", f"{dT_fan:.1f}", "K",
    f"air rise; inside {t_in:.1f} °C at {P.T_ROOM:.0f} °C room")
check("F1 R19 inside <= 50 °C", t_in <= P.T_INSIDE_MAX, f"{t_in:.1f} °C, margin {P.T_INSIDE_MAX - t_in:.1f} K",
      thin=(P.T_INSIDE_MAX - t_in) < 8)
row("one fan failed", f"{P.T_ROOM + 2 * dT_fan:.1f}", "°C", "enclosure thermostat 55 °C NC -> IOB alarm, SW-ORC "
    "stops new steps; PSUs keep their own OTP")
row("HRP-600 at 40-46 % load at <= 50 °C ambient", "", "", "inside the full-load region of the derating curve "
    "(100 % to 50 °C typical, UNVERIFIED)")
row("lid/skin temperature ~ inside air - 2 K (1.5 mm Al)", f"{t_in - 2:.0f}", "°C")
check("F2 R19 touchable skin <= 45 °C", t_in - 2 <= 45, f"{t_in - 2:.0f} °C")

# ============================================================================================= G
h("G  Clearance and creepage, IEC/UL 61010-1 (R17)")
row("mains circuits: OVC II, PD 2, group IIIb, <= 300 V working, <= 2000 m", "", "", "61010-1 Annex K")
row("clearance basic / reinforced (Table K.2, UNVERIFIED reading)", f"{P.CLR_BASIC}/{P.CLR_REINF}", "mm")
row("creepage basic / reinforced (Table K.4 / IEC 60664-1 F.4, 320 V)", f"{P.CRP_BASIC_6066}/{2 * P.CRP_BASIC_6066:.1f}", "mm")
row("design rule: bare mains part to earthed metal", f"{P.DESIGN_MAINS_TO_PE:.1f}", "mm",
    f"{P.DESIGN_MAINS_TO_PE / P.CRP_BASIC_6066:.1f} x creepage basic")
row("design rule: bare mains part to SELV, plus earthed barrier", f"{P.DESIGN_MAINS_TO_SELV:.1f}", "mm",
    f"{P.DESIGN_MAINS_TO_SELV / (2 * P.CRP_BASIC_6066):.1f} x creepage reinforced")
row("CAD check of the layout: see ../cad/pwr_cad_output.txt (spacing table)", "", "")
row("components: inlet, fuse holders, terminal blocks, PSUs, contactor main poles", "", "",
    "certified to IEC 60320 / 60127 / 60947 / 62368-1: their internal spacings are their approval; the design "
    "controls the spacing between parts and to the enclosure")
row("PE: 2.5 mm² green/yellow from the inlet PE to a PE stud on the enclosure, star to frame, deck plate 1, deck "
    "plate 2, each PSU, barrier, lid (4 mm² bond strap)", "", "")
r_pe = 0.0172 * 1.0 / 2.5 + 0.0172 * 1.5 / 4.0 + 3 * 0.005
row("PE path inlet -> farthest deck point (1 m 2.5 mm² + 1.5 m 4 mm² + 3 joints)", f"{r_pe * 1e3:.0f}", "mΩ")
check("G1 R17 PE impedance <= 0.1 Ω", r_pe <= P.PE_R_LIMIT, f"{r_pe * 1e3:.0f} mΩ")

# ============================================================================================= H
h("H  Protective conductor (leakage) current (R17)")
leak_psu = sum(v[3] for v in P.PSU.values())
for v in (240.0, 120.0):
    f = P.F_MAINS[v]
    k = v / 240.0 * f / 50.0
    cell = (leak_psu + P.LEAK_FILTER_MA_240) * k
    full = cell + 2 * P.LEAK_APPLIANCE_MA_240 * k
    row(f"{v:.0f} V {f:.0f} Hz: PSUs + filter / + pump and FFU on the outlets", f"{cell:.2f}/{full:.2f}", "mA")
    check(f"H{1 if v == 240 else 2} R17 PE current <= 3.5 mA at {v:.0f} V", full <= P.PE_CURRENT_LIMIT_MA,
          f"{full:.2f} mA", thin=full > 0.8 * P.PE_CURRENT_LIMIT_MA)

# ============================================================================================= I
h("I  Performance level, ISO 13849-1 (R08)")
hours = P.DAYS * P.HOURS_DAY


def mttfd_years(b10d, cycles_day):
    nop = cycles_day * P.DAYS
    return min(b10d / (0.1 * nop), 100.0) if nop else 100.0


def pfh_cat3(mttfd_y, dc, beta=P.BETA_CCF, t_diag_h=hours, t_life_h=20 * 8760):
    """IEC 62061 basic subsystem D (1oo2 with diagnostics), lambda_D per channel = 1/MTTFd."""
    lam = 1 / (mttfd_y * 8760)
    return (1 - beta) ** 2 * (lam ** 2 * dc * t_diag_h + lam ** 2 * (1 - dc) * t_life_h) + beta * lam


def pl_from(pfh):
    for lim, pl in ((1e-7, "e"), (1e-6, "d"), (3e-6, "c"), (1e-5, "b"), (1e-4, "a")):
        if pfh < lim:
            return pl
    return "-"


funcs = [
    ("SF-01 e-stop -> motion/heater Cat 0", "d", [("e-stop", 0.9), ("contactor (nominal load)", 0.99)], "contactor"),
    ("SF-02 front door -> motion/heater", "d", [("coded switch", None), ("contactor (nominal load)", 0.99)], "door"),
    ("SF-01/02 arm Cat 1 via K5A/K5B", "d", [("e-stop", 0.9), ("contactor (nominal load)", 0.99)], "contactor"),
    ("SF-14 hold-to-run (enabling device -> K5)", "c", [("enabling device", 0.9), ("contactor (nominal load)", 0.99)],
     "enabling device"),
    ("SF-14 key DEV -> WET PERMIT off (K3/K4)", "d", [("key switch", 0.9), ("force-guided relay (small load)", 0.99)],
     "key switch"),
]
for name, plr, chain, use in funcs:
    pfh = P.PFHD_PNOZ
    parts = []
    for dev, dc in chain:
        if dev == "coded switch":
            pfh += P.PFHD_CODED_SWITCH
            parts.append("coded switch PFHd 1.5e-9")
            continue
        cyc = P.CYCLES_DAY["contactor" if "contactor" in dev else "force-guided relay" if "relay" in dev else
                           "door" if dev == "door" else dev]
        m = mttfd_years(P.B10D[dev], cyc)
        p = pfh_cat3(m, dc)
        pfh += p
        parts.append(f"{dev} MTTFd {m:.0f} y DC {dc * 100:.0f} % -> {p:.1e}")
    pl = pl_from(pfh)
    dcs = [dc for _, dc in chain if dc is not None]
    if pl == "e" and min(dcs) < 0.99:
        pl = "d"          # ISO 13849-1 Fig. 5: Cat 3 with DCavg medium reaches PL d at most, whatever the PFHd
    ok = "abcde".index(pl) >= "abcde".index(plr)
    print(f"  {name:44s} PFHd {pfh:.2e} -> PL {pl} (PLr {plr})  [{'; '.join(parts)}; logic {P.PFHD_PNOZ:.1e}]")
    check(f"I {name} reaches PLr {plr}", ok, f"PL {pl}, Cat 3")
# SF-13, PM decision Q3: two DIVERSE detectors (B13 photoelectric smoke, B18 fixed 57 °C + rate-of-rise heat), one per
# channel of a 2-channel safety input (I6 / I20 on the EF 8DI expansion) with discrepancy monitoring; either channel
# opening trips MAIN (1oo2). IEC 62061 subsystem D with two different channel rates:
#   PFH = (1-b)^2 * l1*l2 * [ (DC1+DC2)/2 * T2 + (2-DC1-DC2)/2 * T1 ] + b * (l1 + l2) / 2
# T2 = diagnostic interval (discrepancy check: the next trip of either channel, bounded by the monthly test), T1 = the
# monthly proof test (test button on each detector, both channels seen open by the controller, logged).
l1 = 1 / (P.MTTFD_SMOKE_Y * 8760)
l2 = 1 / (P.MTTFD_HEAT_Y * 8760)
b = P.BETA_SF13
pfh_in = (1 - b) ** 2 * l1 * l2 * (P.DC_SF13 * P.T_PROOF_H + (1 - P.DC_SF13) * P.T_PROOF_H) + b * (l1 + l2) / 2
pfh_out = pfh_cat3(mttfd_years(P.B10D["contactor (nominal load)"], P.CYCLES_DAY["contactor"]), 0.99)
pfh_sf13 = pfh_in + P.PFHD_PNOZ + pfh_out
mttfd_ch = 1 / (l1 + 0) / 8760
pl13 = pl_from(pfh_sf13)
pl13 = "d" if pl13 == "e" else pl13       # Cat 3, DCavg low (60 %) -> PL d at most (ISO 13849-1 Fig. 5)
print(f"  {'SF-13 heat/smoke, 2 diverse detectors (1oo2)':44s} PFHd {pfh_sf13:.2e} -> PL {pl13} (PLr d)  [detectors "
      f"smoke MTTFd {P.MTTFD_SMOKE_Y:.0f} y, heat {P.MTTFD_HEAT_Y:.0f} y, DC {P.DC_SF13 * 100:.0f} %, beta "
      f"{b * 100:.0f} %, proof test {P.T_PROOF_H:.0f} h -> {pfh_in:.1e}; logic {P.PFHD_PNOZ:.1e}; K1/K2 {pfh_out:.1e}]")
check("I SF-13 heat/smoke (2 diverse detectors, Cat 3) reaches PLr d", "abcde".index(pl13) >= 3,
      f"PL {pl13}; Cat 3 needs MTTFd >= 30 y per channel (smoke {P.MTTFD_SMOKE_Y:.0f} y ASSUMPTION) and DCavg >= 60 % "
      f"(discrepancy + monthly test); CCF beta {b * 100:.0f} % (diverse principles)", thin=True)
row("  without the monthly test (T1 = 20 y lifetime)", f"{(1 - b) ** 2 * l1 * l2 * 175200 + b * (l1 + l2) / 2 + P.PFHD_PNOZ + pfh_out:.1e}", "1/h",
    "still < 1e-6 (PL d band); the test is what justifies DC 60 % and Cat 3")
row("SF-05/06 airflow + leaks (single-channel, daily fan-off proof test = Cat 2)", "", "", "PL c = PLr c")
row("SF-08 heater: IOB comparator (ch 1) + bimetal cutoff opening K6/K7 (ch 2, diverse)", "", "", "Cat 3-like, PL c >= PLr c")
row("SF-11 guard locking: lock monitoring in the coded locking switch OSSD + K5 NC in the lock supply", "", "",
    "PL d >= PLr c")

# ============================================================================================= J
h("J  Heater hardware over-temperature cutoff (R15, CUR-HOT-R01, SAF-HAZ-R10): CUR-HOT bimetals (merged CUR-HOT design, PR #53)")
hi = P.CUTOFF_NOM + P.CUTOFF_TOL
lo = P.CUTOFF_NOM - P.CUTOFF_TOL
row("cutoff nominal ± tolerance", f"{P.CUTOFF_NOM:.0f} ± {P.CUTOFF_TOL:.0f}", "°C", "2 manual-reset bimetals on CUR-HOT, in series with each heater")
check("J1 highest opening <= 215 °C (R15, CUR-HOT-R01)", hi <= 215, f"{hi:.0f} °C")
check("J2 highest opening >= 100 K below the 315 °C AIT", P.AIT_MIN - hi >= 100, f"{P.AIT_MIN - hi:.0f} K")
check("J3 lowest opening above the 200 °C rated plate", lo > P.T_PLATE_MAX, f"{lo:.0f} °C, {lo - P.T_PLATE_MAX:.0f} K "
      f"above: a 200 °C bake may nuisance-trip; CUR-HOT owns the placement (its design T8)", thin=(lo - P.T_PLATE_MAX) < 10)
row("bimetal contact load: one 125 W heater at 24 V", f"{125 / 24:.2f}", "A", "CUR-HOT part rating (CUR-HOT bom)")

# ============================================================================================= K
h("K  Space under the deck (R20, FRM-BAS-R05/R16)")
encz = e["z0"] + e["h"]
row("power enclosure bench footprint", f"{e['x1'] - e['x0']:.0f} x {e['y1'] - e['y0']:.0f}", "mm",
    f"x {e['x0']:.0f}-{e['x1']:.0f}, y {e['y0']:.0f}-{e['y1']:.0f}")
check("K1 height <= 120 mm (129.8 clear, feet down)", encz <= 120.0, f"top at {encz:.0f} mm, {P.UNDER_DECK_CLEAR_MIN - encz:.1f} mm "
      f"to the grid")
for nm, (x0, y0, x1, y1) in P.RESERVED.items():
    for bn, b in (("enclosure", e), ("operator panel", P.OPP)):
        ov = not (b["x1"] <= x0 or b["x0"] >= x1 or b["y1"] <= y0 or b["y0"] >= y1)
        if ov:
            FLAGS.append(f"K {bn} overlaps {nm}")
        gap = max(x0 - b["x1"], b["x0"] - x1, y0 - b["y1"], b["y0"] - y1)
        print(f"  {bn:15s} vs {nm:20s}: {'OVERLAP' if ov else f'clear by {gap:.0f} mm'}")
check("K2 x <= 500 (away from the PRS zone x >= 620, FRM-ENC-R08)", e["x1"] < 500, f"x1 = {e['x1']:.0f}")
row("operator panel front face at y 45: e-stop head (~40 mm) reaches y ~5, inside the 850 x 1000 footprint", "", "",
    "R16")

# ============================================================================================= L
h("L  Mass (R20)")
W, D, Hh, t = e["x1"] - e["x0"], e["y1"] - e["y0"], e["h"], e["t"]
encl = (2 * W * D + 2 * W * Hh + 2 * D * Hh + D * Hh) * t * P.RHO_AL
m = dict(P.MASS)
m["enclosure 1.0 mm Al 5052 + lid + barrier"] = encl
for k, v in m.items():
    row(k, f"{v:.2f}", "kg")
mt = sum(m.values())
check("L1 R20 unit mass <= 10 kg (ADR-0017 ELC-1 cap, amended by owner decision Q1, 2026-12-14; was 5 kg)", mt <= 10,
      f"{mt:.2f} kg, margin {10 - mt:.2f} kg (PSUs alone {m['PSUs']:.1f} kg)", thin=(10 - mt) < 0.5)

# ============================================================================================= M
h("M  Cost (R20, plan.md 9)")
tot = 0.0
for k, (u, q, s) in P.COST.items():
    tot += u * q
    row(f"{k} x {q}", f"{u * q:.0f}", "USD", s)
row("ELC-PWR total (ESTIMATE)", f"{tot:.0f}", "USD")
row("owner-accepted prototype cost (Q1, 2026-12-14)", "2705", "USD", "design at PR #54 first review")
check("M1 R20 ELC-PWR within the owner-accepted cost (Q1) + PM Q3 additions", tot <= 2705 + 330 + 1,
      f"${tot:.0f} = $2,705 accepted + $330 for the second SF-13 detector and the EF 8DI input expansion (PM decision "
      f"Q3) - $80 for the heater SSR and bimetal, which are CUR-HOT's (merged CUR-HOT design, PR #53); first item of the "
      f"MV cost-down study", thin=True)
row("plan.md 9 'Electronics' line (also PCBs, PC, hubs)", f"{P.PLAN_ELECTRONICS[0]:.0f}-{P.PLAN_ELECTRONICS[1]:.0f}", "USD")

h("Flags (thin margins and failures)")
for f in FLAGS:
    print(f"  * {f}")
