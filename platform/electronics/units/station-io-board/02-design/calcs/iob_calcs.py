#!/usr/bin/env python3
"""ELC-IOB design calculations (MCORE-50). Every number in design.md comes from here or from iob_census.py.

    python3 iob_calcs.py > iob_calcs_output.txt

Values marked UNVERIFIED wait for a datasheet or a measurement; ASSUMPTION marks an engineering choice.
Sections: A inputs, B FAULT inputs, C spin tach / zero speed / overspeed, D SF-08 comparator, E analog out (LDD DIM),
F analog in, G tool ID, H timers (WET-BNC), I power budget, J fusing and limited energy, K thermal, L flyback,
M ARM STOP latency, N spacing (IEC 61010-1), O cost roll-up check.
"""
import math

P = print


def hdr(t):
    P("")
    P("=" * 78)
    P(t)
    P("=" * 78)


# ----------------------------------------------------------------------------------------------------------------
hdr("A. 24 V isolated input (DI24): series zener + resistor + opto LED (R05, R08, R17)")
V_MIN, V_NOM, V_MAX = 20.4, 24.0, 28.8   # 24 V -15 % / +20 % (PS3 HDR-150-24 adjustable 21.6-29 V, UNVERIFIED; ICD-09 9.2 20-28 V)
VZ, VF, R_IN = 8.2, 1.15, 8200.0         # BZT52C8V2 zener (+-5 %), opto LED Vf at 2 mA (UNVERIFIED), 8.2 k 1 %
CTR_1MA = 0.30                           # ASSUMPTION: TLP291-4(GB) class CTR at I_F = 1 mA >= 30 % (datasheet curve, UNVERIFIED)
R_PU = 47e3                              # logic-side pull-up to 3.3 V
i = {v: (v - VZ - VF) / R_IN for v in (V_MIN, V_NOM, V_MAX)}
for v, a in i.items():
    P(f"  input current at {v:4.1f} V: {a*1e3:5.2f} mA")
P(f"  max {i[V_MAX]*1e3:.2f} mA <= 3 mA (R17) and <= 10 mA (ICD-09): {'met' if i[V_MAX] <= 3e-3 else 'NOT MET'}")
P(f"  nominal {i[V_NOM]*1e3:.2f} mA <= 2 mA (WET-EXH float contacts 'about 2 mA'): {'met' if i[V_NOM] <= 2e-3 else 'NOT MET'}")
ic_need = 3.3 / R_PU
ic_have = CTR_1MA * i[V_MIN]
P(f"  logic side needs {ic_need*1e3:.3f} mA to pull low; opto gives >= {ic_have*1e3:.3f} mA at 20.4 V: margin {ic_have/ic_need:.1f}x")
v_on = VZ + VF + (ic_need / CTR_1MA) * R_IN
P(f"  switch-on voltage (worst CTR): {v_on:.1f} V; off below {VZ + VF:.1f} V (no LED current): off at 5 V, on at >= 15 V (IEC 61131-2 type 1 class)")
p_in = V_MAX * i[V_MAX]
P(f"  power per input at 28.8 V: {p_in*1e3:.0f} mW (resistor {(V_MAX-VZ-VF)*i[V_MAX]*1e3:.0f} mW in 0805/125 mW: "
  f"{(V_MAX-VZ-VF)*i[V_MAX]/0.125*100:.0f} % of rating)")
N_DI = 66
P(f"  all {N_DI} inputs on at 24 V: {N_DI*V_NOM*i[V_NOM]:.2f} W; at 28.8 V: {N_DI*p_in:.2f} W")
P("  filter: 22 nF on the logic side with the 47 k pull-up -> tau = 1.03 ms (R08 1 ms filter for arm_stop); "
  "the others add a 2-of-3 firmware debounce at 1 kHz")

hdr("B. MCB FAULT inputs (ICD-09 9.4, R05: on at <= 2 mA)")
I_SRC_EOL = 2.57e-3   # EA rev A adapter sinks >= 2.57 mA at end of life (ICD-09 9.4, EA design-notes 3.5)
P(f"  the IOB input draws {i[V_MAX]*1e3:.2f} mA max at 28.8 V < the {I_SRC_EOL*1e3:.2f} mA the adapter can sink: the open collector saturates")
P(f"  the input reads 'on' from {ic_need/CTR_1MA*1e3:.2f} mA LED current (worst CTR) <= 2 mA: R05 met")
P("  closed = healthy: an unpowered or hung MCB opens the transistor -> input off -> fault (fail-safe)")

# ----------------------------------------------------------------------------------------------------------------
hdr("C. Spin tach, zero speed (SF-04) and solvent overspeed trip (WET-BNC Q10)")
PPR = 35                 # CTS-SPN M09: 35 slots + 1 solid -> 35 pulses per spindle revolution
for rpm in (3.4, 60, 100, 120, 3000, 6000):
    P(f"  {rpm:6.1f} rpm -> {rpm*PPR/60:8.1f} Hz on the spindle tach")
T_ZS = 0.5               # zero-speed window (CTS-SPN 4.1: 'no tach edge for 0.5 s')
P(f"  zero-speed window {T_ZS} s: channel A (spindle tach) says 'zero' below {60/(PPR*T_ZS):.2f} rpm")
POLE_PAIRS = 4           # ASSUMPTION 42BLR83 (UNVERIFIED); FG = 3 x pole pairs pulses per motor rev (hall edges, UNVERIFIED)
FG_PPR = 3 * POLE_PAIRS
for name, ratio in (("CTS", 2.0), ("WET", 2.0)):   # spindle/motor = 2 (CTS-SPN B10, intake MCORE-211; WET motor <= 1500 at 3000)
    P(f"  {name}: channel B (motor FG, {FG_PPR} p/motor rev, ratio {ratio}) says 'zero' below "
      f"{60/(FG_PPR*T_ZS)/ratio:.2f} spindle rpm")
P("  lock releases only when A and B both quiet for 0.5 s AND the drive EN has been off >= 0.5 s AND the MCU requests it")
P("  single faults: open or stuck tach sensor -> A quiet but B still sees the turning motor; broken belt -> the motor"
  " may stop (B quiet) but A sees the coasting spindle; open FG wire -> B quiet, A active: the lock stays shut in each case")
# overspeed F-V (LM2907M-8): Vout = Vcc * f * C1 * R1
VCC, C1, R1 = 12.0, 10e-9, 301e3
f_trip = 120 * PPR / 60
v_trip = VCC * f_trip * C1 * R1
P(f"  overspeed F-V LM2907M-8: Vcc {VCC} V, C1 10 nF C0G, R1 301 k 1 %: {v_trip:.3f} V at 120 rpm ({f_trip:.1f} Hz)")
P(f"  comparator threshold = that voltage from a 1 % divider on the 2.5 V reference; tolerance C1 +-2 %, R1 +-1 %, "
  f"Vcc ratiometric -> trip 120 rpm +-{math.hypot(2, 1, 1):.1f} % = {120*(1-math.hypot(2,1,1)/100):.0f}-{120*(1+math.hypot(2,1,1)/100):.0f} rpm")
C2 = 1e-6
P(f"  ripple filter C2 1 uF with R1: tau {R1*C2:.2f} s -> 95 % in {3*R1*C2:.2f} s (trip latency <= 1 s; the LEL calc H4 "
  f"is a steady-state evaporation balance over tens of seconds)")
P(f"  firmware cap 100 rpm = {100*PPR/60:.1f} Hz -> {VCC*100*PPR/60*C1*R1:.3f} V: {(v_trip - VCC*100*PPR/60*C1*R1)/v_trip*100:.0f} % "
  "below the trip (no nuisance trip at the cap)")
P("  armed when SLV set OR SOL drain on OR a solvent pilot on (from the expansion, line SOLV_ARMED, pulled up on the main "
  "board: a missing expansion = armed, fail-safe); trip latched (74HC74), removes the WET EN opto current")

# ----------------------------------------------------------------------------------------------------------------
hdr("D. SF-08 over-temperature comparator (R02, CUR-HOT 4.1: 210 C, latched, <= 1 s)")
A_, B_ = 3.9083e-3, -5.775e-7       # IEC 60751 Callendar-Van Dusen (T >= 0 C)


def rpt(t):
    return 100 * (1 + A_ * t + B_ * t * t)


T_TRIP = 210.0
R_TRIP = rpt(T_TRIP)
P(f"  PT100 at {T_TRIP:.0f} C = {R_TRIP:.2f} ohm; slope {rpt(T_TRIP+1)-R_TRIP:.4f} ohm/K")
V_REF, R_BIAS = 2.5, 2490.0
v = lambda r: V_REF * r / (R_BIAS + r)
dvdt = v(rpt(T_TRIP + 1)) - v(R_TRIP)
P(f"  bridge: 2.5 V ref, 2.49 k bias in both legs (PT100 vs a 179.5 ohm 0.1 % 25 ppm reference): {dvdt*1e3:.4f} mV/K at the bridge")
G = 100.0
P(f"  OPA2333 class zero-drift amp, gain {G:.0f}: {dvdt*G*1e3:.1f} mV/K at the comparator; amp offset 10 uV -> "
  f"{10e-6/dvdt:.2f} K; LMV393 offset 7 mV / gain -> {7e-3/G/dvdt:.2f} K")
err_ref = 0.001 * R_TRIP / (rpt(T_TRIP + 1) - R_TRIP)
lead = 2 * 1.0 * 0.0787              # 2-wire, 1 m of 0.25 mm2 copper each way (0.0787 ohm/m)
err_lead = lead / (rpt(T_TRIP + 1) - R_TRIP)
err_cls = 0.3 + 0.005 * T_TRIP       # class B sensor tolerance (IEC 60751)
P(f"  errors: reference 0.1 % -> {err_ref:.2f} K; 2-wire lead {lead:.3f} ohm -> reads {err_lead:.2f} K hot (trips early, safe side); "
  f"class B sensor +-{err_cls:.2f} K")
tot_sf = math.sqrt(err_ref**2 + err_cls**2 + (10e-6/dvdt)**2 + (7e-3/G/dvdt)**2)
P(f"  trip = {T_TRIP:.0f} C - {err_lead:.1f} K +- {tot_sf:.1f} K (RSS) -> {T_TRIP-err_lead-tot_sf:.1f}-{T_TRIP-err_lead+tot_sf:.1f} C, "
  f"inside 205-215 C and <= 215 C (CUR-HOT-R01): {'met' if T_TRIP-err_lead+tot_sf <= 215 else 'NOT MET'}")
R_LOW = rpt(-20)
P(f"  sensor-fault window: below {R_LOW:.1f} ohm (-20 C, short) or above ~ 400 ohm (open) also trips -> no silent failure")
P("  response: comparator us + 10 ms RC filter << 1 s (SF-08); latch reset needs temperature below the trip (set-dominant) "
  "and the on-board reset button or the MCU reset line")
P("  heater channels 0 and 2 (spare) are fitted; a 100 ohm 0.1 % dummy (0 C) on the connector keeps them un-tripped")

# ----------------------------------------------------------------------------------------------------------------
hdr("E. LED DIM analog output (R07, ICD-06 led/scope/current_a)")
VREF_DAC, NBITS, GAIN = 2.048, 12, 5.0      # MCP4728 internal 2.048 V x2 gain -> 0-4.096 V; output amp gain 2.5 -> 10.24 V
v_fs = VREF_DAC * 2 * 2.5
lsb = v_fs / 2**NBITS
P(f"  MCP4728 (4.096 V FS) + difference amp gain 2.5 (OPA2196 class on 24 V): 0-{v_fs:.2f} V, LSB {lsb*1e3:.2f} mV")
DIM_FS, I_FS = 6.0, 1.0                     # LDD-H: about 0-6 V for 0-1 A (UNVERIFIED, R07)
P(f"  LDD-1000HS DIM about 0-{DIM_FS:.0f} V for 0-{I_FS:.1f} A (UNVERIFIED): {lsb/DIM_FS*I_FS*1e3:.2f} mA LED current per LSB; "
  f"0.30 A set to {lsb/DIM_FS*I_FS/0.30*100:.2f} %")
r_wire = 2 * 0.0345                         # 1 m of 0.5 mm2 each way
P(f"  remote sense: the difference amp references AO- (wired to LDD -Vin): the 0.5 A LDD return in {r_wire:.3f} ohm "
  f"({0.5*r_wire*1e3:.0f} mV, {0.5*r_wire/DIM_FS*I_FS/0.3*100:.1f} % of 0.30 A without it) is removed")
P("  DC only: DAC + amp, no PWM anywhere in the path (DR-11); output short-proof (op-amp current limit 50 mA, 100 ohm series)")

# ----------------------------------------------------------------------------------------------------------------
hdr("F. Pressure sensor inputs (R04, R16)")
P("  ADS7828 class 12-bit I2C ADC, 2.5 V internal reference, input divider 4:1 (39 k / 13 k, 0.1 %) -> 0-10 V range")
lsb_ai = 10.0 / 4096
for name, span_kpa in (("vacuum -101..0 kPa, 1-5 V", 101.3), ("air 0..1000 kPa, 1-5 V", 1000.0), ("pot 0..100 kPa, 1-5 V", 100.0)):
    P(f"  {name}: {4.0/span_kpa*1e3:.1f} mV/kPa -> {lsb_ai/(4.0/span_kpa):.3f} kPa/LSB")
P(f"  R16 resolution <= 0.1 kPa on vacuum: {lsb_ai/(4.0/101.3):.3f} kPa: met")
P("  sample rate: 8 channels x 1 kHz on I2C at 400 kHz (ADS7828 conversion 18 bit-times + addressing ~ 40 us/channel): "
  "S4 nozzle pick/release in 50 ms (PRS-T4N-R04) sampled 50x")
P("  sensor supply 24 V, 25 mA each (ZSE10 class, UNVERIFIED), PTC 0.5 A per group of 4")

hdr("G. Tool ID (ICD-02 2.7)")
P(f"  10 k pull-up to 3.3 V, read by the IOB-X ADS7828 with its reference on the same 3.3 V (ratiometric: supply error "
  f"cancels): LSB {3.3/4096*1e3:.2f} mV; with 9 effective bits {3.3/512*1e3:.1f} mV; minimum code step 0.295 V, "
  f"half window 147 mV: margin {0.1475/(3.3/512):.0f}x")

# ----------------------------------------------------------------------------------------------------------------
hdr("H. WET-BNC hardware timers (R12; WET-BNC 4.2)")
# continuous-on RC timer: comparator at fraction k of the supply; t = -RC ln(1-k)
k = 0.632
for name, t_nom, tol, limit, sense in (("DI-flow timer (SLV reset needs V23 on >= 20 s)", 24.0, 0.10, 20.0, "min"),
                                       ("solvent dispense limiter (<= 4.5 s)", 4.0, 0.10, 4.5, "max")):
    lo, hi = t_nom * (1 - tol), t_nom * (1 + tol)
    ok = lo >= limit if sense == "min" else hi <= limit
    P(f"  {name}: nominal {t_nom:.1f} s, RC 1 % R + 5 % C0G/film C + comparator 2 % -> {lo:.1f}-{hi:.1f} s "
      f"({'>=' if sense=='min' else '<='} {limit} s: {'met' if ok else 'NOT MET'})")
P("  both are 'continuous-on' timers: the RC charges only while the coil is commanded and discharges through a diode "
  "when it drops, so short pulses never add up")
P("  AQX reset = (DI-flow timer done with AQ drain open) AND (firmware EC >= 1.2 MOhm cm for 5 s): the hardware half "
  "is the timer, the EZO-EC is digital (CONFLICT-Q1)")

# ----------------------------------------------------------------------------------------------------------------
hdr("I. Power budget (24 V control rail PS3 via F42; WET rail via F47) — plausible / worst")
loads_m = [  # name, plausible W, worst W, source
    ("logic M: RP2350, USB isolator, MAX31865 x3, comparators, DAC, ADC (3.3/5 V via buck 85 %)", 1.6, 2.2, "ASSUMPTION"),
    ("isolated inputs M (34)", 34 * V_NOM * i[V_NOM] * 0.6, 34 * V_MAX * i[V_MAX], "calc A (60 % on)"),
    ("sensors S1-S8 (25 mA)", 8 * 0.6, 8 * 0.6 * 1.2, "ZSE10 class UNVERIFIED"),
    ("valves M (14 coils x 1.5 W): 6 / 14 on", 6 * 1.5, 14 * 1.5, "ELC-PWR allocation 1.5 W/valve"),
    ("CTS lock solenoid (energised only to unlock)", 0.0, 10.0, "CTS-SPN C03 UNVERIFIED"),
    ("V26 lock pilot", 1.5, 1.5, "1.5 W"),
    ("relays 2 x 0.36 W", 0.36, 0.72, "HF46F class"),
    ("SSR drives 3 x 15 mA, arm_off 10 mA, fan_run 15 mA", 0.6, 1.7, "R08"),
    ("RS-485 + FFU PWM/tach", 0.3, 0.5, "ASSUMPTION"),
]
loads_x = [
    ("logic X: shift registers, gates, timers, ADC, mux (5 V via buck 85 %)", 0.8, 1.2, "ASSUMPTION"),
    ("isolated inputs X (32)", 32 * V_NOM * i[V_NOM] * 0.6, 32 * V_MAX * i[V_MAX], "calc A"),
    ("sensor S9 + spares", 0.6, 2.4, ""),
    ("CUR blowers 2 x 6 W", 12.0, 12.0, "CUR-HOT C04, R09"),
    ("cell LED strips 9 W", 9.0, 9.0, "FRM-ENC 7"),
    ("dock +24 V (<= 1.0 A) / +5 V (<= 0.2 A)", 3.0, 25.0, "ICD-02 2.4"),
    ("ATC 5 V 0.75 A branch, RCK 5 V 55 mA (5 V buck 85 %)", 0.6, (0.75 * 5 + 0.055 * 5) / 0.85, "ARM-ATC 8; ARM-RCK R10"),
    ("I2C devices (EZO-EC 50 mA, SDP810 x2, TMP117 x3, SHT45, TMAG)", 0.3, 0.4, "datasheets UNVERIFIED"),
]
loads_w = [("WET rail coils (16 x 1.5 W): 6 on / one drain + 9 others", 6 * 1.5, 10 * 1.5, "decoder: one drain at a time")]
tot = {}
for label, L in (("main board feed M-J1", loads_m), ("expansion feed X-J1 control", loads_x), ("WET rail X-J1 (F47)", loads_w)):
    pl = sum(x[1] for x in L)
    wc = sum(x[2] for x in L)
    tot[label] = (pl, wc)
    P(f"  {label}:")
    for n, a, b, s in L:
        P(f"     {n:78s} {a:6.1f} / {b:6.1f} W  {s}")
    P(f"     {'subtotal':78s} {pl:6.1f} / {wc:6.1f} W  = {pl/V_NOM:.2f} / {wc/V_MIN:.2f} A")
pl_ctrl = tot["main board feed M-J1"][0] + tot["expansion feed X-J1 control"][0]
wc_ctrl = tot["main board feed M-J1"][1] + tot["expansion feed X-J1 control"][1]
P(f"  control rail total (F42): {pl_ctrl:.1f} W plausible / {wc_ctrl:.1f} W worst")
ELC_PWR_ALLOC = 5.0 + 15.0 + 20.0     # pwr_params: IOB logic 5 W + valves 15 W + fans (CUR cool-down, cell) 20 W
P(f"  ELC-PWR allocation for these loads: {ELC_PWR_ALLOC:.0f} W (IOB logic 5 + valves 15 + fans 20, pwr_params.py) -> "
  f"delta {pl_ctrl-ELC_PWR_ALLOC:+.1f} W plausible on PS3 (HDR-150-24, 150 W; ELC-PWR plausible 84 W -> {84+pl_ctrl-ELC_PWR_ALLOC:.0f} W, "
  f"{(84+pl_ctrl-ELC_PWR_ALLOC)/150*100:.0f} %)")
P(f"  F42 5 A carries {pl_ctrl/V_NOM:.2f} A plausible, {wc_ctrl/V_MIN:.2f} A worst; ELC-PWR assumed 1.2 A (CONFLICT none: within F42, "
  "reported to ELC-PWR; the worst sum is every load at once, not credible)")

# ----------------------------------------------------------------------------------------------------------------
hdr("J. Fusing and limited-energy circuits (IEC 61010-1 9.4; R19)")
UO = 29.0     # PSU adjustment ceiling (UNVERIFIED) as the open-circuit voltage Uo
I_OCPD_MAX = 100.0 / UO
P(f"  9.4 with an overcurrent device, 20 V < Uo <= 30 V: rated current <= 100/Uo = {I_OCPD_MAX:.2f} A (table values UNVERIFIED: "
  "standard text not in the repo, as ELC-PWR design 9)")
for label, f_a in (("main board input fuse F1 (M-J1)", 3.15), ("expansion input fuse F1 (X-J1 control)", 3.15),
                   ("expansion WET rail fuse F2 (X-J1 WET)", 2.0)):
    key = {"main board input fuse F1 (M-J1)": "main board feed M-J1",
           "expansion input fuse F1 (X-J1 control)": "expansion feed X-J1 control",
           "expansion WET rail fuse F2 (X-J1 WET)": "WET rail X-J1 (F47)"}[label]
    pl, wc = tot[key]
    P(f"  {label}: {f_a} A time-lag (Littelfuse 0154 class OMNI-BLOK) <= {I_OCPD_MAX:.2f} A: "
      f"{'met' if f_a <= I_OCPD_MAX else 'NOT MET'}, margin {(I_OCPD_MAX-f_a)/I_OCPD_MAX*100:.0f} %; load {pl/V_NOM:.2f} A plausible "
      f"= {pl/V_NOM/f_a*100:.0f} % of rating (<= 80 %), worst {wc/V_MIN:.2f} A = {wc/V_MIN/f_a*100:.0f} % "
      "(worst = every load at once incl. a 1 A tool on the dock and both blowers with the strips; not credible, time-lag "
      "fuse carries 100 % continuously)")
P("  every field output group behind its own PTC (0.5 A valve groups, 1.1 A dock 24 V TPS1H100 limit, 0.75 A ATC fuse), so a "
  "short in one harness opens only its group; every IOB field circuit is a limited-energy circuit -> no fire enclosure "
  "needed for the field wiring (9.4), the board enclosure is a metal enclosure anyway")
P("  reverse polarity: P-FET ideal diode (no 0.4 V loss); TVS SMBJ33A on each 24 V input (stand-off 33 V > 29 V)")

# ----------------------------------------------------------------------------------------------------------------
hdr("K. Thermal (R19, R22)")
diss_m = 34 * V_NOM * i[V_NOM] * 0.6 * 0.9 + 1.6 * 0.2 + 6 * (0.0625**2 * 1.0) + 0.36 + 0.4
diss_x = 32 * V_NOM * i[V_NOM] * 0.6 * 0.9 + 0.8 * 0.2 + 0.25**2 * 1.0 * 2 + 0.375**2 * 1.0 + 0.1 + 0.4
P(f"  board dissipation (inputs 90 % in R+Z, TPL7407L ~1 ohm/channel UNVERIFIED, buck loss, relays): M {diss_m:.1f} W, X {diss_x:.1f} W")
L_, W_, H_ = 0.226, 0.176, 0.072
A = 2 * (L_ * W_ + L_ * H_ + W_ * H_)
h = 6.0
dT = (diss_m + diss_x) / (A * h)
P(f"  milled 6061 enclosure {L_*1e3:.0f} x {W_*1e3:.0f} x {H_*1e3:.0f} mm, area {A:.3f} m2, h {h} W/m2K (natural + radiation, "
  f"ASSUMPTION): skin +{dT:.1f} K")
T_AMB = 35.0
P(f"  under-deck air {T_AMB:.0f} C (30 C room + 5 K next to ELC-PWR, ASSUMPTION) -> enclosure {T_AMB+dT:.0f} C, boards ~ {T_AMB+dT+10:.0f} C "
  "local; parts rated >= 85 C: margin > 25 K")

hdr("L. Flyback / clamp (R18)")
for name, I_, L_h in (("valve coil 1.5 W", 0.0625, 0.3), ("CTS lock solenoid", 0.42, 0.05), ("blower 6 W", 0.25, 0.005)):
    E = 0.5 * L_h * I_ * I_
    P(f"  {name}: I {I_*1e3:.0f} mA, L {L_h*1e3:.0f} mH (ASSUMPTION) -> {E*1e3:.2f} mJ into the clamp")
P("  TPL7407L outputs clamp to COM (rail) through internal diodes; locks and V26 on discrete 60 V MOSFETs with SS16 diodes; "
  "release slows to ~ 10-30 ms with a plain diode (acceptable: WET-BNC assumes 40 ms valve response, OI-1)")

hdr("M. ARM STOP latency (R08: <= 20 ms to the arm driver)")
P("  input RC 1.03 ms + GPIO IRQ < 0.05 ms + JSON event queued < 0.1 ms + USB FS frame <= 1 ms = <= 2.2 ms at the PC; "
  "SW-ORC -> rebot_driver stop() keeps >= 17.8 ms (SW-ORC budget, UNVERIFIED); 09-2 (hardware stop input on the arm) open")

hdr("N. Creepage and clearance (IEC/UL 61010-1, R20)")
P("  all circuits are SELV <= 30 V DC (< 60 V DC hazardous-live limit, 61010-1 6.3.1; UNVERIFIED clause text):")
P("  no clearance/creepage is required between them (functional insulation). Design rules chosen, with margins:")
rules = [("24 V nets to 3.3 V logic", 0.5, 0.0, "JLC minimum 0.1 mm; functional"),
         ("across opto / USB isolator barrier", 2.0, 0.0, "functional; ADuM3160 SOIC-16W internal 7.7 mm creepage UNVERIFIED"),
         ("field connector pins (3.81 pitch)", 1.6, 0.0, "header geometry"),
         ("24 V to the mounting holes (enclosure, PE)", 1.0, 0.0, "functional; holes isolated from 0 V, 0 V bonded to PE at ELC-PWR only (one star point)")]
for n, d, req, s in rules:
    P(f"  {n:45s} design >= {d:.1f} mm (required {req:.1f} mm) -- {s}")
P("  mains never enters the IOB (DR-10): the only AC item, the site fan, is switched by the outlet relay on a 24 V trigger")

hdr("O. Summary of margins")
P(f"  input current max {i[V_MAX]*1e3:.2f} mA vs 3 mA (R17) / 10 mA (ICD-09)")
P(f"  SF-08 trip {T_TRIP-err_lead-tot_sf:.1f}-{T_TRIP-err_lead+tot_sf:.1f} C vs <= 215 C")
P("  overspeed 117-123 rpm (120 rpm design trip) and 100 rpm firmware cap")
P(f"  input fuses 3.15 A vs {I_OCPD_MAX:.2f} A limited-energy ceiling")
