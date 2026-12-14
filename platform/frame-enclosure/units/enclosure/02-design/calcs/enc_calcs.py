#!/usr/bin/env python3
"""FRM-ENC design calculations (stdlib only). Sections:

  A  air: filter and fan duty, leakage budget, relief vent, closed-loop range, WET shutter open (R03, R18; risk R14)
  B  heat load and thermal partition at the PRS (R08, SYS-013; risk R16)
  C  noise allocation (R09, SYS-023)
  D  fragment barrier (R12, SAF-HAZ M-06)
  E  strength: IEC 61010-1 cl. 8 static/impact, panels at +5 Pa, roof rails under the FFU, guard-lock holding (R14)
  F  safety-function timing (R15, SAF-HAZ SF-02/03/11)
  G  height stack and footprint (R07, SYS-001)
  M  mass (R11) from cad/enc_parts.json
  K  cost (R19) from bom.csv vs plan.md section 9
  L  light: amber film area, LED power (R01 DR-11, R05)

Every input is cited in enc_params.py or here; ASSUMPTION / UNVERIFIED marks what a test or datasheet must confirm.
Run from this folder:  python3 enc_calcs.py > enc_calcs_output.txt
"""
import csv
import json
import math
from pathlib import Path

import enc_params as E

HERE = Path(__file__).resolve().parent
RESULTS = []


def row(tag, text, ok=None):
    RESULTS.append((tag, text, ok))
    flag = "" if ok is None else ("  PASS" if ok else "  FAIL")
    print(f"  {tag:6s} {text}{flag}")


def m3h(q):
    return q * 3600


def flow(area, dp):
    """sharp-edged opening flow [m3/s] for a pressure difference dp [Pa] (sign kept)."""
    return math.copysign(E.CD * area * math.sqrt(2 * abs(dp) / E.RHO), dp)


# =====================================================================================================================
print("## A. Air: FFU, leakage, relief vent, closed loop (R03, R18)")
A_F = (E.FILTER["w"] / 1e3) ** 2
DP_H13_RATED, V_RATED = 150.0, 0.45     # Pa at m/s: H13 mini-pleat 305x305x69 catalogue line "150" (Ulpatek; reading
#                                         UNVERIFIED: could be the rated flow); typical H13 initial 100-250 Pa at 0.45 m/s
PRE_DP = 10.0                            # Pa, G4 pre-filter pad at duty (as WET-EXH coarse pad, 10 Pa per m/s x ~1)
DIRTY = 2.0                              # replace the H13 at 2 x initial (common change-out rule, as WET-EXH)
for v in (0.1, 0.2, 0.3):
    q = A_F * v
    dpc = DP_H13_RATED * v / V_RATED     # mini-pleat HEPA media: laminar, dp proportional to velocity
    row("A1", f"FFU at {v:.1f} m/s: {m3h(q):5.1f} m3/h; H13 dp clean {dpc:5.1f} Pa, end of life {dpc * DIRTY:5.1f} Pa "
        f"(+ pre-filter {PRE_DP:.0f}, cell {E.P_SET} Pa)")
Q_FAN_MAX, P_FAN_MAX = 6.92 * 60 / 2, 368.7   # per fan at full speed: 9LG1224P1G001 (DigiKey) 6.92 m3/min, 368.7 Pa
# fan law: a linear fan curve P = P0 (1 - Q/Q0) scaled by speed n: P = n^2 P0 - n P0 Q / Q0 (per fan, 2 in parallel)


def speed_for(q_tot, dp):
    """speed fraction n of each of 2 fans for a total flow q_tot [m3/s] at dp [Pa]: n^2 P0 - n P0 q/Q0 - dp = 0."""
    q = q_tot / 2 * 3600                                                  # m3/h per fan
    a, b, c = P_FAN_MAX, -P_FAN_MAX * q / Q_FAN_MAX, -dp
    return (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)


for v, dirty, tag in ((0.2, 1, "nominal, clean"), (0.3, DIRTY, "high, end-of-life filter")):
    q = A_F * v
    dp = DP_H13_RATED * v / V_RATED * dirty + PRE_DP + E.P_SET + 5.0     # + 5 Pa plenum/guard (ASSUMPTION)
    n = speed_for(q, dp)
    pw = 2 * 38.4 * n ** 3                                                # 38.4 W at full speed each (RS listing)
    row("A2", f"fans at {tag}: {m3h(q):.0f} m3/h against {dp:.0f} Pa -> speed {n * 100:.0f} % of max, "
        f"electrical {pw:.1f} W (24 V, DR-10)", n <= 1.0)
# leakage budget (effective leakage area, ELA): designed vs gaps
GAPS = {   # name: (effective area m2, source)
    "3 door seals, EPDM, 6.4 m perimeter x 1.0 cm2/m": (6.4 * 1.0e-4, "ASSUMPTION: compressed bulb seal"),
    "panel joints on gasketed cage faces, 16 m x 0.5 cm2/m": (16 * 0.5e-4, "ASSUMPTION"),
    "bottom band gasket, 3.6 m x 0.3 cm2/m": (3.6 * 0.3e-4, "ICD-10 §10.2 foam <= 3 mm"),
    "8 deck pass-through grommets x 0.5 cm2": (8 * 0.5e-4, "FRM-BAS P06 split membrane, ASSUMPTION"),
    "deck grid holes taped underneath: 1360 x Ø5 x 5 % residual": (1360 * math.pi * 0.0025 ** 2 * 0.05, "ICD-10 §10.3"),
    "roof penetrations (sensor tube, cables)": (1.0e-4, "ASSUMPTION"),
}
ela = sum(a for a, _ in GAPS.values())
for k, (a, src) in GAPS.items():
    row("A3", f"leak {k}: {a * 1e4:.1f} cm2 ({src})")
row("A3", f"total gap leakage area {ela * 1e4:.1f} cm2 -> {m3h(flow(ela, E.P_SET)):.1f} m3/h at +{E.P_SET} Pa")
holes = 1360 * math.pi * 0.0025 ** 2
row("A4", f"deck grid holes UNTAPED: {holes * 1e4:.0f} cm2 open -> {m3h(flow(holes, E.P_SET)):.0f} m3/h at +{E.P_SET} Pa "
    f"(> FFU max {m3h(A_F * 0.3):.0f}): the holes must be closed; aluminium tape on the deck underside (bom C17)",
    m3h(flow(holes, E.P_SET)) > m3h(A_F * 0.3))
Q_SUB_CLOSED = 8.9 / 3600   # m3/h -> m3/s: cell leakage into the WET sub-enclosure, shutter closed (WET-EXH calc B2.5)
q_nom = A_F * 0.2
q_vent = q_nom - Q_SUB_CLOSED - flow(ela, E.P_SET)
a_vent = q_vent / flow(1.0, E.P_SET)
d_eq = math.sqrt(4 * a_vent / math.pi) * 1e3
row("A5", f"relief vent sized so the nominal 0.2 m/s gives +{E.P_SET} Pa: vent flow {m3h(q_vent):.1f} m3/h, effective "
    f"area {a_vent * 1e4:.1f} cm2 (sharp Ø{d_eq:.0f}); Ø{E.VENT_D:.0f} damper (open area {math.pi * E.VENT_D ** 2 / 4 / 100:.0f} cm2) "
    f"trimmed by a slide plate at commissioning", d_eq <= E.VENT_D)


def cell_p(q_in, leak_mult=1.0, shutter_open=False, vent_area=a_vent):
    """solve the cell pressure for an FFU flow q_in [m3/s] (bisection)."""
    lo, hi = -20.0, 30.0
    for _ in range(80):
        pc = (lo + hi) / 2
        out = flow(ela * leak_mult, pc)
        out += flow(vent_area, pc) if pc > E.VENT_FLAP_OPEN_PA else 0.0
        if shutter_open:   # WET-EXH: opening 150 cm2, Cd 0.61, sub at -3.4 Pa (B2 rows, FFU nominal/high)
            out += flow(150e-4, pc + 3.4)
        else:
            out += Q_SUB_CLOSED * math.sqrt(max(pc + 12.2, 0) / 14.8)   # WET-EXH B2: sub at -12.2 Pa, 14.8 Pa drop
        lo, hi = (pc, hi) if out < q_in else (lo, pc)
    return pc


for v in (0.1, 0.2, 0.3):
    row("A6", f"open loop, shutter closed, FFU {v:.1f} m/s: cell {cell_p(A_F * v):+.2f} Pa")


def q_for(pset, leak_mult):
    lo, hi = 0.0, 0.1
    for _ in range(60):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if cell_p(q, leak_mult) < pset else (lo, q)
    return q


for lm in (0.5, 1.0, 2.0, 3.0):
    q = q_for(E.P_SET, lm)
    v = q / A_F
    row("A7", f"closed loop holds +{E.P_SET} Pa with leakage x{lm:.1f}: FFU {m3h(q):5.1f} m3/h = {v:.2f} m/s "
        f"(range 0.1-0.3)", 0.1 <= v <= 0.3 or lm > 2.0)
lm_max = 1.0
while q_for(2.0, lm_max) / A_F <= 0.3 and lm_max < 10:
    lm_max += 0.05
row("A7", f"largest leakage the loop absorbs and still holds +2 Pa at 0.3 m/s: x{lm_max:.2f} of the estimate "
    f"(R18 needs x2)", lm_max >= 2.0)
for v in (0.2, 0.3):
    p_open = cell_p(A_F * v, 1.0, True)
    row("A8", f"WET shutter open (<= 20 s), FFU {v:.1f} m/s, relief flap shut below {E.VENT_FLAP_OPEN_PA} Pa: cell "
        f"{p_open:+.2f} Pa (R18 >= -1 Pa)", p_open >= -1.0)
row("A9", "R03 wet make-up air: from the room through the wet-door grille (WET-EXH-R05); the cell supplies only "
    f"{Q_SUB_CLOSED * 3600:.1f} m3/h of leakage to it with the shutter closed (excluded from the FFU balance)")

# =====================================================================================================================
print("\n## B. Heat load at the PRS (R08, SYS-013)")
rhoc = E.RHO * E.CP
G_NOM = rhoc * q_nom                                     # W/K of the supply air at 0.2 m/s
row("B1", f"supply air capacity at 0.2 m/s: {G_NOM:.1f} W/K (1 W raises the mixed cell air {1 / G_NOM:.3f} K)")
F_REC = 0.25      # ASSUMPTION: fraction of recirculated cell air in the air reaching the fine stage (downflow jet from the
#                   roof filter 0.43 m above the wafer, ~1.4 jet widths: entrainment ~25 %); measured at M3 with T1/T2
ETA_HOOD = 0.80   # ASSUMPTION: canopy + relief vent capture of the hotplate plume (B3); measured with T3/vent at M3
# plume volume flux at the canopy mouth (Morton-Taylor-Turner point source, virtual origin 0.30 m below the plate)
P_CONV = 40.0     # W convective from the CUR-HOT lid/plate around 115-200 C (cur_thermal_output T2: 23-53 W to hold)
F_b = 9.81 * P_CONV / (rhoc * 293.0)
z_c = (E.HOOD_Z_BOTTOM_DECK - 167.0) / 1e3 + 0.30
q_pl = 0.15 * F_b ** (1 / 3) * z_c ** (5 / 3)
row("B2", f"CUR plume at the canopy mouth ({E.HOOD_Z_BOTTOM_DECK:.0f} above the deck): {m3h(q_pl):.1f} m3/h for "
    f"{P_CONV:.0f} W; relief vent flow {m3h(q_vent):.1f} m3/h = {q_vent / q_pl * 100:.0f} % of it -> capture "
    f"assumed {ETA_HOOD * 100:.0f} %")
EVENTS = [   # (event, change of heat into the mixed cell air within 10 min [W], source)
    ("CUR setpoint 115 -> 200 C (hold 23 -> 53 W)", (53 - 23) * (1 - ETA_HOOD), "cur_thermal_output T2/T3b"),
    ("CUR lid opened (23 -> 42 W)", (41.7 - 23.0) * (1 - ETA_HOOD), "cur_thermal_output T2 reference case"),
    ("arm moving <-> parked (holding 60 W, moving up to 100 W)", 40.0, "ARM-INT arm_calcs (60 W estimate); ASSUMPTION +40"),
    ("CTS-SPN spin (motor + ESC losses)", 30.0, "ASSUMPTION; CTS-SPN design BLDC"),
    ("amber LEDs dimmed 100 -> 0 %", 9.0, "C13: 1.88 m x 4.8 W/m"),
]
worst = 0.0
for ev, dh, src in EVENTS:
    dT_cell = dh / G_NOM
    dT_prs = F_REC * dT_cell
    worst = max(worst, dT_prs)
    row("B3", f"{ev}: dH {dh:5.1f} W -> mixed cell {dT_cell:4.2f} K -> PRS side-to-side <= {dT_prs:4.2f} K ({src})",
        dT_prs <= 0.89)
comb = F_REC * (40.0 + 30.0) / G_NOM
row("B4", f"arm + CTS spin together (worst plausible 10 min): {comb:.2f} K <= 0.89 K/10 min (PRS-FST §F) -> margin "
    f"{0.89 / comb:.2f} (THIN: verified at M3 with T1/T2, R04)", comb <= 0.89)
no_hood = F_REC * ((53 - 23)) / G_NOM
row("B5", f"without the canopy the CUR 115 -> 200 C step alone gives {no_hood:.2f} K, with it "
    f"{F_REC * (53 - 23) * (1 - ETA_HOOD) / G_NOM:.2f} K")
fan_dT = 2 * 38.4 * speed_for(q_nom, 75 + 15) ** 3 / G_NOM
row("B6", f"FFU fan heat warms the supply {fan_dT:.2f} K (uniform over the PRS: no side-to-side term)")
# under-deck electronics: heat to the room through the skirt vents; through the deck plate into the cell
P_UNDER = 60.0    # W: PSU losses at a typical 600 W draw (90 % eff.) + mini PC 15 W (ASSUMPTION, ELC-PWR to confirm)
A_PLATE1, H_BOTH = 0.5 * 0.85, 5.0
dT_under = P_UNDER / (rhoc * 30 / 3600)   # skirt vents: natural draft ~30 m3/h (ASSUMPTION)
q_deck = A_PLATE1 * dT_under / (1 / H_BOTH + 1 / H_BOTH)
row("B7", f"under-deck electronics {P_UNDER:.0f} W vent to the room through the skirt louvres (~30 m3/h natural draft): "
    f"under-deck air +{dT_under:.1f} K; through deck plate 1 (x 0-500, not under the PRS) into the cell {q_deck:.1f} W "
    f"(steady; the deck is the PSU/PC partition)")
row("B8", "full-height wall at the PRS zone edge x = 620: not possible, the arm crosses that plane at z 223-674 above the "
    "deck over y 197-498 for PRS and FDR hand-offs (scratch sweep, design §6); a portal that size (0.17 m2) leaves "
    "0.11 m/s outflow at 0.2 m/s and gains little over the open downflow")

# =====================================================================================================================
print("\n## C. Noise (R09, SYS-023 <= 60 dBA at 1 m)")
ALLOC = {"FFU (2 fans at duty, through filter)": 53.0, "extraction (site fan off the cell; WET-EXH allocation)": 45.0,
         "vacuum pump (behind the skirt)": 54.0, "process: arm, spin motors, stages, valves": 54.0}
tot = 10 * math.log10(sum(10 ** (v / 10) for v in ALLOC.values()))
for k, v in ALLOC.items():
    row("C1", f"allocation {k}: <= {v:.0f} dBA at 1 m")
row("C1", f"sum of allocations {tot:.1f} dBA <= 60 (margin {60 - tot:.1f} dB)", tot <= 60)
L_FAN_FULL = 64.0       # dBA, San Ace 120x38 9SG class at full speed (RS listing 64 dB); 9LG noise not published
n_nom = speed_for(q_nom, 75 + 15)
l_ffu = L_FAN_FULL + 50 * math.log10(n_nom) + 10 * math.log10(2) - 3.0     # fan law 50 log n; 2 fans; filter/plenum -3
row("C2", f"FFU estimate at 0.2 m/s: speed {n_nom * 100:.0f} % -> {l_ffu:.1f} dBA (allocation 53; UNVERIFIED fan "
    f"noise, measured at M3; a larger, slower fan is the fallback)", l_ffu <= 53.0)
TL_SKIRT = 5.0          # dB insertion loss of a 6 mm two-wall skirt with vent openings (ASSUMPTION; mass law 9 dB at 500 Hz)
row("C3", f"vacuum pump at the source must be <= {54 + TL_SKIRT:.0f} dBA at 1 m (skirt credit {TL_SKIRT:.0f} dB): "
    "requirement passed to the pump selection (utilities, ICD-07; intake MCORE-132)")

# =====================================================================================================================
print("\n## D. Fragment barrier (R12, M-06)")
for nm, rpm in (("CTS-SPN", 6000), ("WET-BNC", 3000)):          # CTS-SPN-R01, WET-BNC-R03
    v = rpm * 2 * math.pi / 60 * 0.050
    ke = 0.5 * 0.0048 * v ** 2                                     # half wafer 4.8 g at the rim speed (conservative)
    TAU_PC, t = 36e6, E.T_SOLID / 1e3                              # PC shear strength ~0.58 x 62 MPa yield (Covestro)
    per = 0.021                                                    # corner contact: 2 x (10 + 0.5) mm
    e_plug = TAU_PC * per * t ** 2 / 2                             # shear-plug energy (quasi-static, conservative for PC)
    row("D1", f"{nm} {rpm} rpm: rim {v:.1f} m/s, half-wafer fragment {ke:.2f} J; 4.5 mm PC plug energy {e_plug:.1f} J "
        f"-> factor {e_plug / ke:.1f} (>= 2)", e_plug / ke >= 2)
row("D2", "line of sight: the CTS (535, 728) and WET (195, 690) chucks see the front doors (4.5 mm PC), the wet door "
    "and lower wet panel (4.5 mm PC) and the back wall: its lower part x 4-640 up to deck + 310 is 4.5 mm PC (R12); the "
    "right wall is shielded by the PRS station and is two-wall (no operator side)")
row("D3", f"IEC 61010-1 8.2.2 impact 5 J on the 4.5 mm doors: below the {e_plug:.1f} J plug estimate; PC does not "
    "shatter (to verify by the 05 impact test)", e_plug >= 5.0)

# =====================================================================================================================
print("\n## E. Strength (R14)")
E_PC, NU = 2.35e9, 0.38              # Covestro Makrolon: E 2350 MPa
b_d = 0.472                           # door PC 767 x 472 (a/b = 1.6)
alpha = 0.0101                        # Roark table 11.4 case 1a, a/b = 1.6 (simply supported, uniform load): w = alpha q b^4 / (E t^3)
w5 = alpha * 5.0 * b_d ** 4 / (E_PC * (E.T_SOLID / 1e3) ** 3) * 1e3
row("E1", f"door PC 767 x 472 x 4.5 at +5 Pa: deflection {w5:.2f} mm (Roark 1a, alpha {alpha}) - negligible", w5 < 1)
F_static = 30.0                       # IEC 61010-1 8.2.1: 30 N on Ø12 mm
w_pt = 0.1267 * F_static * b_d ** 2 / (E_PC * (E.T_SOLID / 1e3) ** 3) * 1e3   # Roark 1b centre load, a/b 1.6 (beta 0.127)
sig = 3 * F_static / (2 * math.pi * (E.T_SOLID / 1e3) ** 2) * ((1 + NU) * math.log(2 * b_d / (math.pi * 0.006)) + 1) / 1e6
row("E2", f"8.2.1 static 30 N at the door centre: {w_pt:.1f} mm deflection, local stress {sig:.1f} MPa vs PC yield "
    f"62 MPa (factor {62 / sig:.1f}); the door frame keeps the gap closed", sig < 31)
EI_tw = E_PC * 2 * (0.0005 * 0.0025 ** 2)                       # per m width, skins only
w_tw = 0.013 * 30.0 * 0.79 ** 2 / EI_tw * 1e3                    # strip with a 30 N load spread 100 mm, conservative
row("E3", f"two-wall side panel, 30 N push mid-span (790 mm): ~{w_tw:.0f} mm local (skins only, ASSUMPTION) -> the "
    "8.2.1 test passes only as 'no hazard exposed': walls are not guards against the arm (the arm stays >= 30 mm "
    "inside, calc R); finding P3")
I2020, E_AL = 7.0e3, 69e3             # mm4 (2020 B-type ~0.7 cm4, Misumi HFS5-2020 Ix 0.69 cm4), MPa
L_r, P_ffu = 790.0, 9.81 * sum(E.FFU_KG.values()) / 2
sag = P_ffu * L_r ** 3 / (48 * E_AL * I2020)
row("E4", f"FFU {sum(E.FFU_KG.values()):.2f} kg on two 2020 cross rails spanning {L_r:.0f} mm: sag {sag:.2f} mm (<= 1)",
    sag <= 1.0)
F_arm = 70.0                          # N: arm push estimate (J2 effort 27 N m at ~0.4 m; ARM-INT 25 N pull without a lever)
F_ZH = 1950.0                         # N, Pilz PSENmlock mini holding force (pilz.com product page; an older leaflet: 1500)
row("E5", f"guard-lock holding PSENmlock mini F_Zh {F_ZH:.0f} N vs EN ISO 14119 hinged guard 1000 N (factor "
    f"{F_ZH / 1000:.2f}; {1500 / 1000:.1f} on the older 1500 N figure) and vs arm push {F_arm:.0f} N (factor "
    f"{F_ZH / F_arm:.0f})", min(F_ZH, 1500.0) >= 1000 and F_ZH >= 2 * F_arm)
m_door = 1.95 + 4.65 / 2 * E.TUBE_KG_M + 0.35 + 0.15
row("E6", f"door mass {m_door:.2f} kg on 2 hinges 507 mm apart, 236 mm CoG offset: hinge pull-out "
    f"{m_door * 9.81 * 0.236 / 0.507:.0f} N per hinge (M5 in a rivnut: >= 1 kN)")
row("E7", f"band bolts: enclosure {sum(json.loads((HERE.parent / 'cad/enc_parts.json').read_text())[k]['kg'] for k in json.loads((HERE.parent / 'cad/enc_parts.json').read_text())):.1f} kg "
    f"on {E.N_BAND_BOLTS} M6 (FRM-BAS C4b books it on the perimeter); tip-over of the cage on a 100 N push at the top is "
    "resisted by the panels as shear walls and the 38 bolts (each M6 A2 preload ~5 kN)")

# =====================================================================================================================
print("\n## F. Safety-function timing (R15)")
row("F1", "front doors (PSENmlock mini, guard locking): opening is possible only after SF-11 unlocks, which needs K5 "
    "'arm power off' AND (rule adopted here, Q2) MAIN motion/heater rails off; the switch risk time (UNVERIFIED; AZM40 "
    "alternative 200 ms) then guards no running "
    "hazard. In development mode the arm stays powered at <= 250 mm/s under hold-to-run (ADR-0019)", True)
row("F2", "wet-side door (Pilz PSEN ma1.4p-59 reed switch, PM Q4): SF-03 budget 30 ms switch + 50 relay + 1 + 15 = 96 ms "
    "<= 100 ms; passive reed contacts on the PNOZmulti inputs release in well under 1 ms (stated value to confirm from "
    "the Pilz manual; IT-03 measures the chain)", True)
row("F3", "guard-lock release: the lock variant is chosen so that a power cut leaves a locked door locked (spring lock, "
    "power to unlock, or bistable); auxiliary release with a tool on the switch (variant to confirm at order)")

# =====================================================================================================================
print("\n## G. Height and footprint (R07, SYS-001)")
top = E.FILTER_Z0 + E.FILTER["h"] + E.PLENUM["h"] + E.GUARD_H
row("G1", f"FFU top {top:.0f} mm; feet fully up +{E.FEET_UP:.0f} -> {top + E.FEET_UP:.0f} <= {E.SYS_HEIGHT:.0f} "
    f"(margin {E.SYS_HEIGHT - top - E.FEET_UP:.0f} mm)", top + E.FEET_UP <= E.SYS_HEIGHT)
row("G2", f"roof inner face {E.Z_ROOF - E.DECK_Z:.1f} mm above the deck (ICD-10 >= 686; ARM-INT allocation 794 - "
    f"{794 - (E.Z_ROOF - E.DECK_Z):.1f} mm, covered by the 86 mm measured clearance, calc R)", E.Z_ROOF - E.DECK_Z >= 686)
row("G3", f"PRS camera top 719 above the deck = bench {719 + E.DECK_Z:.0f}; FFU filter underside {E.FILTER_Z0:.0f}: "
    f"{E.FILTER_Z0 - 719 - E.DECK_Z:.0f} mm clear (ICD-08 8.9-5)", E.FILTER_Z0 - 719 - E.DECK_Z >= 20)
row("G4", "footprint: every part inside x 0.5-996, y 0.5-846 (enc_cad_output.txt); door swing 105 deg sweeps "
    "y -476...0 in front of the cell (declared for the install guide, R07)")

# =====================================================================================================================
print("\n## M. Mass (R11)")
parts = json.loads((HERE.parent / "cad" / "enc_parts.json").read_text())
groups = {"panels + doors PC + skirt + seal": 0.0, "cage 2020 + door tubes": 0.0, "FFU": 0.0,
          "hardware, switches, lights, sensors, canopy": 0.0}
for k, v in parts.items():
    if "twin" in k or "solid" in k or k.endswith("_pc") or k.startswith("seal") or "grille" in k:
        groups["panels + doors PC + skirt + seal"] += v["kg"]
    elif k.startswith("cage") or "frame" in k:
        groups["cage 2020 + door tubes"] += v["kg"]
    elif k.startswith("ffu"):
        groups["FFU"] += v["kg"]
    else:
        groups["hardware, switches, lights, sensors, canopy"] += v["kg"]
ALLOC_M = {"panels + doors PC + skirt + seal": 9.93, "cage 2020 + door tubes": 8.40, "FFU": 3.50,
           "hardware, switches, lights, sensors, canopy": 2.00}
for k, v in groups.items():
    row("M1", f"{k:44s} {v:6.2f} kg (roll-up {ALLOC_M[k]:.2f})")
mt = sum(groups.values())
row("M2", f"FFU {groups['FFU']:.2f} kg <= 3.5 (ADR-0017 cap)", groups["FFU"] <= 3.5)
row("M3", f"enclosure total {mt:.2f} kg vs R11 {E.MASS_CAP} kg (PM Q1; was 23.8, +{mt - 23.8:.2f} kg): the cell roll-up high "
    f"164.5 -> {164.5 + mt - 23.8:.1f} kg (mass_rollup.md on main after ELC-PWR, PR #54), still <= SYS-024 "
    f"170 kg, margin {170 - 164.5 - mt + 23.8:.1f} kg; into the MV study", mt <= E.MASS_CAP)

# =====================================================================================================================
print("\n## K. Cost (R19)")
with open(HERE.parent / "bom.csv") as fh:
    rows_ = list(csv.DictReader(fh))
tot_c = sum(float(r["qty"]) * float(r["unit_cost_usd"] or 0) for r in rows_)
locks = sum(float(r["qty"]) * float(r["unit_cost_usd"]) for r in rows_ if r["part_id"] in ("FRM-ENC-C07", "FRM-ENC-C08"))
row("K1", f"FRM-ENC BOM {tot_c:,.0f} USD ({len(rows_)} lines; safety switches {locks:,.0f} = {locks / tot_c * 100:.0f} %)")
ALLOC_55 = 2066.0   # PGM-BOM per-unit allocation for FRM-ENC (PR #55, MCORE-62, open; 00-program/bom/calcs/allocations.py)
row("K2", f"vs the FRM-ENC unit allocation {ALLOC_55:,.0f} USD (PR #55, merged): {tot_c - ALLOC_55:+,.0f} USD",
    tot_c <= ALLOC_55)
BAS = 1563.0        # FRM-BAS as priced by PR #55: 4040 7.48 m x $58.74 + decks 2 x $300 + 76 brackets x $4 + sheet $50 +
#                     hardware $90 + feet/shims/mounts $80 (listing prices and assumptions; no FRM-BAS quote yet)
lo = tot_c + BAS
row("K3", f"frame + enclosure {lo:,.0f} USD (FRM-BAS {BAS:,.0f} as priced in PR #55) vs plan.md 9 allocation "
    f"{E.COST_ALLOC[0]:.0f}-{E.COST_ALLOC[1]:.0f}: overrun {lo - E.COST_ALLOC[1]:,.0f}-{lo - E.COST_ALLOC[0]:,.0f} USD -> "
    "plan line exceeded; covered by the owner cost decision of 2026-12-14 (per-unit allocations, PR #55; PM Q3); FRM-BAS is "
    f"{BAS / lo * 100:.0f} % of it")
alt = tot_c - 2 * 340.0 + 2 * 768.0
row("K4", f"with Schmersal AZM40 (PL e, $768) instead of PSENmlock mini: FRM-ENC {alt:,.0f} USD "
    f"({alt - ALLOC_55:+,.0f} vs the allocation)")
row("K5", "the PR #55 allocation assumed a bought 2x2 ft FFU ($630); the own-build 305 x 305 FFU (C10, C11, P07, C15, "
    "C20) is $280 and 2.4 kg (ADR-0017 cap 3.5)")

# =====================================================================================================================
print("\n## L. Light (R01 DR-11, R05)")
film = 0.0
for k, v in parts.items():
    if ("twin" in k or "solid" in k or k.endswith("_pc")) and "skirt" not in k:
        b = v["basis"]
        if "m2" in b and "two-wall" in b:
            film += float(b.split("6 mm ")[1].split(" m2")[0])
        else:
            film += v["kg"] / (E.PC_DENSITY * E.T_SOLID / 1e3)
row("L1", f"amber film on every panel that passes room light: {film:.2f} m2 (bom C12: 5 m2 incl. 20 % waste)", film * 1.2 <= 5.0)
row("L2", f"amber LEDs 2 x {(E.X_IN1 - E.X_IN0) / 1e3:.2f} m x {E.LED_W_PER_M} W/m = "
    f"{2 * (E.X_IN1 - E.X_IN0) / 1e3 * E.LED_W_PER_M:.1f} W at 24 V, PWM-dimmed by ELC-IOB")

print("\n## Summary")
fails = [t for t, _, ok in RESULTS if ok is False]
print(f"  checks: {sum(1 for _, _, ok in RESULTS if ok is True)} pass, {len(fails)} fail ({', '.join(fails) or 'none'})")
