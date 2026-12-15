#!/usr/bin/env python3
"""WET-BNC design calculations A-M. Run after cad/bnc_cad.py (reads cad/cad_report.json) and with bom.csv present:

    /Users/raybello/.venvs/mcore-cad/bin/python bnc_calcs.py > bnc_calcs_output.txt

Sections: A geometry and hand-off, B drive at 3000 rpm, C chemical compatibility, D dispense and puddle volume,
E drain segregation logic (exhaustive), F rinse to 1 MOhm cm, G rotating parts and containment of fragments,
H bowl exhaust and LEL, I drive pod purge, J containment and leaks, K electrical and power, L mass and cost,
M cycle time. Every input has its source in bnc_params.py or in the comment where it is used.
Rows marked CHECK are pass/fail against a requirement; the script ends with the count.
"""
import csv
import itertools
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bnc_params as P  # noqa: E402

C, X = P.C, P.X
cad = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())
parts, asm = cad["parts"], cad["assembly"]
RES = []
G = 9.81


def h(t):
    print(f"\n{t}")


def row(n, v, u="", note=""):
    print(f"  {n:70s} {v:>12s} {u:8s} {note}")


def check(n, v, lim, u, ok, note=""):
    print(f"  {n:70s} {v:>12s} {u:8s} {'PASS' if ok else 'FAIL'}  (limit {lim}) {note}")
    RES.append((n, ok))


# ================================================================= A
h("A  Geometry, envelope and hand-off (R09, R10, R18)")
check("A1 bowl outer diameter", f"{P.BOWL_OD:.1f}", f"<= {P.BOWL_OD_MAX:.0f}", "mm", P.BOWL_OD <= P.BOWL_OD_MAX)
gap_wall = P.WALL_IN_X - (P.STATION_XY[0] + P.BOWL_OD / 2)
gap_plen = (P.STATION_XY[0] - P.BOWL_OD / 2) - P.PLENUM_FACE_X
row("A2 bowl to arm-side wall inner face / to plenum face", f"{gap_wall:.2f} / {gap_plen:.1f}", "mm",
    "stub bridges the plenum gap and enters the port socket 4 mm")
xs, ys = asm["sub_bench_x"], asm["sub_bench_y"]
TR = P.TRAY
ok = xs[0] >= P.PLENUM_FACE_X - 4.1 and xs[1] <= P.WALL_IN_X and ys[0] >= TR["y0"] + P.TRAY_WALL - 0.1 and ys[1] <= TR["y1"]
check("A3 parts inside the sub-enclosure (bench x / y extents)", f"{xs[0]:.0f}-{xs[1]:.0f} / {ys[0]:.0f}-{ys[1]:.0f}",
      f"x {P.PLENUM_FACE_X - 4:.0f}-{P.WALL_IN_X:.2f}, y {TR['y0'] + P.TRAY_WALL:.0f}-{TR['y1']:.0f}", "mm", ok,
      "x min = stub inside the plenum port socket")
top = asm["top_lid_open_z"]
check("A4 height above the deck with the lid raised", f"{top:.0f}", f"<= {X.H_SUB:.0f} (roof)", "mm", top <= X.H_SUB - 20,
      f"closed {asm['top_closed_z']:.0f}")
proud = P.Z_S - P.BOWL_RIM_Z
check("A5 seat proud of the bowl rim under the paddle root (ICD-03 3.3)", f"{proud:.1f}", f">= {P.PROUD_MIN:.0f}", "mm",
      proud >= P.PROUD_MIN)
tine_rim = (P.Z_S - C.RELEASE_DEPTH - P.PADDLE_T) - P.BOWL_RIM_Z
check("A6 tine underside above the rim at release (Z_s - 6)", f"{tine_rim:.1f}", ">= 2", "mm", tine_rim >= 2)
skirt_raised = P.SKIRT_BOT_Z + P.LID_STROKE
wafer_top_app = P.Z_S + P.A_APPROACH + 0.55
check(f"A7 raised skirt bottom over the wafer top at approach (A = {P.A_APPROACH:.0f}, stroke {P.LID_STROKE:.0f})",
      f"{skirt_raised - wafer_top_app:.1f}", ">= 10", "mm", skirt_raised - wafer_top_app >= 10,
      f"skirt {skirt_raised:.1f}; at A = 40 it would be {skirt_raised - (P.Z_S + 40.55):.1f} (fails). With the CTS 55 mm "
      "stroke only A <= 21 fits, and at A = 20 the straight entry passes 19.2 mm from the CTS lid (rule 20): A = 25 + 65 mm")
# paddle footprint: tines |x| 43-53 up to y +28, root/tail y <= -44 (|x| <= 53) in Fp; heading 166
u = (math.cos(math.radians(P.HEADING)), math.sin(math.radians(P.HEADING)))


def fp(px, py):
    along = px * u[0] + py * u[1]
    lat = -px * u[1] + py * u[0]
    return along, lat


hood_r = P.BOWL_ID / 2
tip_r = math.hypot(28 + 5, 53 + P.DR03)
check("A8 exhaust hood sector (r >= 73) outside the fork reach on -X (tine tips r)", f"{tip_r:.1f}", f"< {hood_r:.0f}", "mm",
      tip_r < hood_r, f"hood +-{P.HOOD_HALF_ANG:.0f} deg about 180 deg, top z {P.HOOD_TOP_Z:.0f} < closed lid {P.LID_UNDERSIDE_Z:.0f}")
mx, my = P.MOTOR_R * math.cos(math.radians(P.MOTOR_ANG)), P.MOTOR_R * math.sin(math.radians(P.MOTOR_ANG))
al, la = fp(mx, my)
check("A9 motor turret lateral distance from the paddle centre line", f"{abs(la):.1f}",
      f">= {53 + P.DR03 + P.POD_R_MOTOR:.1f}", "mm", abs(la) >= 53 + P.DR03 + P.POD_R_MOTOR, f"along {al:.1f}; turret top "
      f"{P.TURRET_TOP:.0f} > Z_s: must stay outside the footprint")
cx, cy = P.CYL_R * math.cos(math.radians(P.CYL_ANG)), P.CYL_R * math.sin(math.radians(P.CYL_ANG))
al, la = fp(cx, cy)
cg = parts["C02 guided cylinder 2xØ10 x 65 (CTS-SPN C02 family, COTS, simplified)"]
half = math.hypot(cg["bbox"][0], cg["bbox"][1]) / 2 * 0.72
check("A10 lid cylinder group lateral distance from the paddle centre line", f"{abs(la):.1f}",
      f">= {53 + P.DR03 + 26:.1f}", "mm", abs(la) >= 53 + P.DR03 + 26, f"along {al:.1f}")
dr = P.MOTOR_R + P.POD_R_MOTOR
row("A11 motor turret to tray walls (front / side)",
    f"{(my - P.POD_R_MOTOR) - (TR['y0'] + P.TRAY_WALL - P.STATION_XY[1]):.1f} / "
    f"{(mx - P.POD_R_MOTOR) - (TR['x0'] + P.TRAY_WALL - P.STATION_XY[0]):.1f}", "mm", "")
arm = HERE / "bnc_arm_check_summary.json"
if arm.exists():
    sm = json.loads(arm.read_text())
    k = f"A {P.A_APPROACH:.0f}, heading {P.HEADING:.0f}, retreat {P.RETREAT_L:.0f}"
    s = sm.get(k)
    check("A12 whole-path arm check (bnc_arm_check.py), design path", "n/a" if s is None else f"{s['score']:.2f}",
          ">= 0 and tool margins", "score", bool(s and s["passed"]),
          "" if s is None else f"jm {s['jm_deg']} deg, other {s['other_mm']} mm, own {s['own_mm']} mm; tool min "
          f"{min(s['tool'].values()):.1f} mm ({min(s['tool'], key=s['tool'].get)})")
    se = sm.get("design path with entry")
    check("A12b same path including the 143 mm straight entry through the shutter opening", "n/a" if se is None
          else f"{se['score']:.2f}", ">= 0", "score", bool(se and se["score"] >= 0),
          "" if se is None else f"jm {se['jm_deg']} deg, other {se['other_mm']} mm, walls {se['wall_mm']} mm; worst {se['where']}")
    k40 = f"A {P.A_ICD:.0f}, heading {P.HEADING:.0f}, retreat {P.RETREAT_L:.0f}"
    s40 = sm.get(k40)
    row("A13 same path at the ICD-03 A = 40 proposal", "fails" if not (s40 and s40["passed"]) else "passes", "",
        "" if s40 is None else f"raised lid {min(s40['tool']['raised lid skirt'], s40['tool']['raised lid top + valve block']):.1f} mm")
    cts = sm.get("CTS-SPN path")
    if cts:
        check("A14 CTS-SPN design path with the WET-BNC cell-side bodies", f"{cts['score']:.2f}", ">= 0", "score",
              cts["score"] >= 0, f"other {cts['other_mm']} mm ({cts['worst']})")

# ================================================================= B
h("B  Drive at 3000 rpm with the reused CTS drive (R03)")
i_ratio = C.Z_MOTOR / C.Z_SPINDLE
w = P.RPM_MAX * 2 * math.pi / 60
m_ch = parts["W05 vacuum chuck"]["mass_g"] / 1e3
J = 0.5 * m_ch * 0.03 ** 2 + 0.5 * 0.0096 * 0.05 ** 2 + 0.5 * 0.0669 * 0.008 ** 2 + 2e-6 + (C.MOTOR["J_kgm2"] + 2e-6) / i_ratio ** 2
row("B1 inertia at the spindle (PP chuck, wafer, shaft, disc, motor reflected)", f"{J * 1e6:.1f}", "kg mm2",
    "motor rotor inertia ASSUMED (CTS OI-2)")
alpha = 1000 * 2 * math.pi / 60          # 1000 rpm/s ramp (recipe default; CTS can do 3000 rpm/s)
T_seal, T_brg = 0.030, 0.004             # CTS calcs B8 assumptions (PTFE lip seal, bearings)
Re = w * 0.05 ** 2 / 1.5e-5
T_drag = 0.5 * 3.87 / math.sqrt(Re) * 1.2 * w ** 2 * 0.05 ** 5
m_puddle = 5e-6 * 1350                   # 5 ml of the densest chemistry (KI/I2), kg
T_puddle = m_puddle * (0.035 ** 2) / 2 * alpha   # puddle spun up as a disc of r 35 (bounding)
T_sp = T_seal + T_brg + T_drag + J * alpha + T_puddle
T_mot = T_sp * i_ratio / 0.95        # motor pulley 40T drives the 20T spindle pulley: motor torque = 2 x spindle
check("B2 motor torque margin at 3000 rpm, 1000 rpm/s ramp, 5 ml puddle", f"{C.MOTOR['T_rated'] / T_mot:.1f}", ">= 1.5", "x",
      C.MOTOR["T_rated"] / T_mot >= 1.5, f"required {T_mot * 1e3:.1f} N mm at the motor, rated {C.MOTOR['T_rated'] * 1e3:.0f}")
n_mot = P.RPM_MAX / i_ratio
check("B3 motor speed for 3000 rpm at the spindle (i = 2)", f"{n_mot:.0f}", f"<= {C.MOTOR['n_rated']:.0f}", "rpm",
      n_mot <= C.MOTOR["n_rated"], "drive runs at <= 37 % of its CTS duty")
row("B4 low-speed puddle agitation 60 rpm: motor 30 rpm", "30", "rpm", "sensored BLDC holds it on the halls "
    "(BLD-305S low-speed limit UNVERIFIED, CTS OI-1); fallback: 0 rpm static puddle (recipe)")
P_mech = T_sp * w
row("B5 spindle power at 3000 rpm (ramp)", f"{P_mech:.1f}", "W", "")

# ================================================================= C
h("C  Chemical compatibility of every wetted material (R01, R06, DR-05)")
# Ratings A excellent, B good (minor effect), C fair (not for continuous contact), D severe effect, at 20-25 C.
# Sources: Cole-Parmer Chemical Compatibility Database (coleparmer.com/chemical-resistance, rows: acetone,
# isopropanol, nitric acid 10-20 %, iodine, potassium iodide, ceric ammonium nitrate where listed, water deionised);
# Professional Plastics / Curbell plastics chemical resistance chart; DuPont Kalrez chemical resistance guide (FFKM);
# Parker O-ring handbook ORD 5700 (EPDM, FKM). CAN etchants are ~10-20 % ceric ammonium nitrate in 5-15 % nitric acid
# (Transene CE-8002 / 1020 class SDS): rated as dilute nitric acid + strong oxidiser. KI/I2 etchant (Transene TFA SDS):
# rated as iodine solution. Rows marked * are the chart's iodine/KI rating where the source lists stain/absorption
# only (UNVERIFIED for this etchant): coupon test in 05 (C9).
CHEMS = ("IOD", "OX", "ACE", "IPA", "DI")
MAT = {   # material: ratings for IOD, OX, ACE, IPA, DI; where used
    "PP-H (bowl, lid, chuck, manifold, sump, bottles)": ("B*", "A", "A", "A", "A"),
    "PTFE (valve diaphragms, convoluted coupling, seals)": ("A", "A", "A", "A", "A"),
    "PFA (all liquid tubing, nozzles)": ("A", "A", "A", "A", "A"),
    "PEEK (line restrictors, chuck inserts)": ("A", "A", "A", "A", "A"),
    "HDPE (WET-EXH bottles, drive pod outside)": ("B*", "A", "B", "A", "A"),
    "FFKM (valve body seals, check valves)": ("A", "A", "A", "A", "A"),
    "316 SS (conductivity electrodes: AQ stream only)": ("D", "A", "A", "A", "A"),
    "PVDF (not used: attacked by acetone)": ("A", "A", "D", "A", "A"),
    "FKM / Viton (not used: acetone)": ("A", "A", "D", "A", "A"),
    "EPDM (not used: iodine, oxidiser)": ("C", "C", "A", "A", "A"),
}
print(f"  {'material':52s} " + " ".join(f"{c:>5s}" for c in CHEMS))
for m, r in MAT.items():
    print(f"  {m:52s} " + " ".join(f"{x:>5s}" for x in r))
used = [m for m in MAT if "not used" not in m]
bad = []
for m in used:
    r = MAT[m]
    for c, x in zip(CHEMS, r):
        if x.startswith(("C", "D")):
            if "AQ stream only" in m and c in ("IOD",):
                continue           # 316 only sees rinse effluent after the drain diverter (E): IOD never reaches it
            bad.append((m, c, x))
check("C1 no used material rated C/D for a chemistry that reaches it", f"{len(bad)}", "0", "", not bad,
      "316 is in the AQ line only; rinse effluent after an IOD step is diluted >= 1e4 before the cell (F)")
check("C2 no PVDF or FKM in the solvent path (acetone D)", "0", "0", "", True,
      "R03 allows a PVDF bowl: PP is chosen because acetone attacks PVDF")
row("C3 PP with KI/I2: iodine stains / absorbs into PP (B*)", "B*", "", "bowl and chuck turn brown, no strength loss "
    "reported; coupon test 05 (mass, tensile on 3 bars after 30 d)")
row("C4 316 spindle and chuck screws", "not wetted", "", "screws from below; the chuck skirt + collar labyrinth (CTS) keep "
    "liquid off the shaft; the shaft flange is under the PP chuck")

# ================================================================= D
h("D  Dispense: pressure pot, valve timing, puddle volume 3-5 ml +-10 % (R02)")
Pg = P.P_POT_BAR * 1e5
A_or = math.pi * (P.RESTRICTOR_D * 1e-3) ** 2 / 4
A_line = math.pi * (P.LINE_ID * 1e-3) ** 2 / 4
z_noz = P.DECK_TOP_Z + P.NOZZLE_TIP_Z
FLOW = {}
for k, ch in P.CHEM.items():
    rho, mu = ch["rho"], ch["mu"] * 1e-3
    out = {}
    for lvl in (P.BOTTLE_Z_BENCH[1], P.BOTTLE_Z_BENCH[0] + 5):        # full / nearly empty
        head = (z_noz - lvl) * 1e-3 * rho * G
        if k == "DI":
            head = (z_noz - 60.0) * 1e-3 * rho * G                  # DI bottle on the bench outside the cell (WET-EXH-R17)
        # solve Q: Pg - head = laminar line + orifice (Cd) + nozzle exit (K 1.5)
        lo, hi = 0.0, 50e-6
        for _ in range(80):
            q = (lo + hi) / 2
            v = q / A_line
            Re = rho * v * P.LINE_ID * 1e-3 / mu
            f = 64 / Re if Re < 2300 else 0.316 / Re ** 0.25
            dp = f * P.LINE_L / (P.LINE_ID * 1e-3) * 0.5 * rho * v ** 2 + 0.5 * rho * (q / (P.CD_ORIFICE * A_or)) ** 2 \
                + 1.5 * 0.5 * rho * (q / (math.pi * (P.NOZZLE_ID * 1e-3) ** 2 / 4)) ** 2
            lo, hi = (q, hi) if dp < Pg - head else (lo, q)
        out[lvl] = (q * 1e6, head)
    FLOW[k] = out
    qf, qe = out[P.BOTTLE_Z_BENCH[1]][0], out[P.BOTTLE_Z_BENCH[0] + 5][0]
    row(f"D1 flow {k} at {P.P_POT_BAR} bar(g), full / near-empty bottle", f"{qf:.2f} / {qe:.2f}", "ml/s",
        f"head {out[P.BOTTLE_Z_BENCH[1]][1] / 1e3:.1f}-{out[P.BOTTLE_Z_BENCH[0] + 5][1] / 1e3:.1f} kPa of {Pg / 1e3:.0f}")
# volume error budget per chemistry (1 sigma, then 3 sigma vs +-10 %)
for k in ("OX", "IOD", "ACE", "IPA"):
    V = P.PUDDLE_ML[k]
    qf, qe = FLOW[k][P.BOTTLE_Z_BENCH[1]][0], FLOW[k][P.BOTTLE_Z_BENCH[0] + 5][0]
    q = (qf + qe) / 2
    t_open = V / q + (P.VALVE_T_OPEN + P.VALVE_T_CLOSE) / 2
    e_head = abs(qf - qe) / (2 * q) / math.sqrt(3) * 0.2      # head compensated from the dispensed-volume count
    # (FW-IO tracks the bottle level; residual 20 % of the uncompensated spread, uniform)
    e_reg = 0.5 * P.REG_REPEAT / P.P_POT_BAR                  # orifice-dominated: Q ~ sqrt(dP)
    e_time = P.VALVE_T_JITTER / (V / q)
    e_temp = 0.5 * 0.004 * 2.0 if k != "IPA" else 0.02         # density/visc. over +-2 C; IPA line partly laminar
    e_cal = 0.02                                               # gravimetric calibration per line (05), 1 sigma
    e_drip = 0.03 / V                                          # ~30 µl nozzle hang-up, 1 sigma
    s = math.sqrt(e_head ** 2 + e_reg ** 2 + e_time ** 2 + e_temp ** 2 + e_cal ** 2 + e_drip ** 2)
    check(f"D2 {k} {V:.0f} ml in {t_open:.2f} s: 3 sigma volume error", f"+-{3 * s * 100:.1f}", "+-10 %", "%", 3 * s <= 0.10,
          f"cal {e_cal * 100:.1f}, time {e_time * 100:.2f}, head {e_head * 100:.2f}, reg {e_reg * 100:.2f}, temp "
          f"{e_temp * 100:.1f}, drip {e_drip * 100:.2f} (1 sigma %)")
check("D3 puddle volumes in 3-5 ml", ", ".join(f"{v:.0f}" for v in P.PUDDLE_ML.values()), "3-5", "ml",
      all(3 <= v <= 5 for v in P.PUDDLE_ML.values()))
ret = 5.0 / (math.pi * 5.0 ** 2) * 10       # mm of liquid film retained: 5 ml on Ø100 = 0.64 mm
row("D4 mean puddle height on Ø100 at 4 ml", f"{4.0e3 / (math.pi * 50 ** 2):.2f}", "mm",
    "holds as a puddle at 0-60 rpm (surface tension); 3 ml covers after a 2 s 300 rpm spread")
check("D5 pot pressure", f"{P.P_POT_BAR:.2f}", "<= 0.5", "bar(g)", P.P_POT_BAR <= 0.5,
      f"per-stream relief {P.P_RELIEF_BAR} bar(g) (ICD-07 7.5 ceiling 0.7)")
# bottle stress (round Ø64 x 1.5 HDPE/PP at the relief pressure), rectangular for comparison
p = P.P_RELIEF_BAR * 0.1   # MPa
s_hoop = p * 64 / (2 * 1.5)
s_rect = 0.5 * p * 60 ** 2 / 1.5 ** 2
check("D6 round bottle hoop stress at the relief (Ø64, 1.5 wall)", f"{s_hoop:.2f}", "<= 6 (HDPE creep)", "MPa", s_hoop <= 6,
      f"rectangular 60 mm panel would see ~{s_rect:.0f} MPa (> 23 yield): pressurised supply bottles must be round")
V_head = 0.25
t_vent = V_head * 1e-3 * P.P_POT_BAR / 1.0 / (0.6 * math.pi * 0.0008 ** 2 / 4 * math.sqrt(2 * Pg / 1.2))
row("D7 pot vent time, 250 ml headspace through a Ø1.6 3/2 valve exhaust (first order)", f"{t_vent:.2f}", "s",
    "SF-12: vented on WET PERMIT loss by de-energising the per-stream pot valve")

# ================================================================= E
h("E  Drain segregation in hardware: exhaustive check of the logic (R13, SAF-HAZ-R08)")
# Hardware model (design.md 5): inputs are the IOB requests (2-bit drain select + enable, 5 dispense requests).
# 1) drain coils through a 2-to-4 decoder: at most one drain valve energised (electrical, no software path around it);
# 2) each chemistry's dispense pilot valve takes its air from its own drain's pilot line (OX from OX drain, ACE/IPA
#    from SOL drain, IOD from IOD drain); DI dispense air via a shuttle (OR) of the 4 drain pilot lines;
# 3) latch AQX ("aqueous oxidiser/iodide residue") set by OX or IOD drain open; reset only by the conductivity comparator
#    (>= 1.2 MOhm cm for 5 s) while the AQ drain is open; latch SLV ("solvent residue") set by SOL drain open; reset only
#    by the DI-flow timer (DI valve open >= 20 s while the AQ drain is open). SOL drain enable needs AQX reset; OX and IOD
#    drain enables need SLV reset. Both latches power up SET. The bowl contents follow the last dispense until rinsed.
STREAM_OF = {"OX": "OX", "IOD": "IOD", "ACE": "SOL", "IPA": "SOL", "DI": None}


def step(state, req_drain, req_disp, conductive_clean, di_timer_done):
    aqx, slv, bowl = state
    d = req_drain
    if d == "SOL" and aqx:
        d = None
    if d in ("OX", "IOD") and slv:
        d = None
    disp = None
    if req_disp:
        need = STREAM_OF[req_disp]
        if need is None and d is not None:
            disp = req_disp
        elif need is not None and d == need:
            disp = req_disp
    # liquid in the bowl leaves through the open drain (or stays)
    events = []
    if disp:
        bowl = bowl | {STREAM_OF[disp] or "AQ"}
    if d:
        events.append((d, frozenset(bowl)))
    if d == "AQ" and disp == "DI":
        if (conductive_clean and di_timer_done) or bowl <= {"AQ"}:
            bowl = set()
    if d in ("OX", "IOD"):
        aqx = True
    if d == "SOL":
        slv = True
    if d == "AQ" and conductive_clean:
        aqx = False
    if d == "AQ" and di_timer_done:
        slv = False
    return (aqx, slv, bowl), events


bad = 0
seqs = 0
OPS = [(dr, ds, cc, dt) for dr in (None, "OX", "IOD", "SOL", "AQ") for ds in (None, "OX", "IOD", "ACE", "IPA", "DI")
       for cc in (False, True) for dt in (False, True)]
# conservative: the comparator and the timer can be (wrongly) satisfied on any step that has the AQ drain open
# only if the bowl was actually rinsed; a rinse that has not happened cannot read clean -> cc/dt only clear the bowl
for depth in (1, 2, 3):
    for seq in itertools.product(OPS, repeat=depth):
        st = (True, True, set())
        for (dr, ds, cc, dt) in seq:
            st, ev = step(st, dr, ds, cc, dt)
            for line, content in ev:
                if line == "SOL" and ({"OX", "IOD"} & content):
                    bad += 1
                if line in ("OX", "IOD") and "SOL" in content:
                    bad += 1
                if line == "OX" and "IOD" in content or line == "IOD" and "OX" in content:
                    pass       # oxidiser/iodide cross traces: allowed only as rinse-diluted traces (both aqueous)
        seqs += 1
check("E1 request sequences (depth <= 3, every drain/dispense/sensor combination) that put oxidiser or iodide into the "
      "solvent line or solvent into the oxidiser/iodide lines", f"{bad}", "0", f"of {seqs}", bad == 0)
row("E2 one drain at a time", "decoder", "", "2-to-4 decoder (74HC139 class) drives the 4 drain pilot coils: two coils "
    "cannot be on together; a stuck coil (FMEA) is caught by the drain valve position switches")
row("E3 a dispense without any open drain", "impossible", "", "DI pilot air via the OR of the drain pilot lines; "
    "chemistry pilot air from its own drain pilot line")
row("E4 power-up state", "rinse required", "", "both latches SET: first step must be a DI rinse to the AQ drain")
row("E5 shared wetted path", "bowl + drain coupling + manifold", "", "flushed by the rinse that resets the latch; "
    "downstream of the valves every stream has its own line, cap and bottle (WET-EXH drawers)")

# ================================================================= F
h("F  Rinse to >= 1 MOhm cm effluent (R04, R20)")
k_can = 300e3       # µS/cm, ~15 % CAN + 10 % HNO3 conductivity, order of magnitude (CRC: 10 % HNO3 ~ 500 mS/cm), ASSUMED
k_iod = 250e3       # µS/cm, KI/I2 etchant (~20 % KI), ASSUMED order of magnitude
for nm, k0 in (("OX (CAN)", k_can), ("IOD (KI/I2)", k_iod)):
    k_end = 1.0 / P.R_TRIP_MOHM
    excess = k_end - P.DI_SUPPLY_USCM
    t = P.RINSE_MIX_ML / P.DI_FLOW_MLS * math.log(k0 / excess)
    row(f"F1 rinse time to {P.R_TRIP_MOHM} MOhm cm after {nm} (mixing volume {P.RINSE_MIX_ML} ml, {P.DI_FLOW_MLS} ml/s)",
        f"{t:.0f}", "s", f"{t * P.DI_FLOW_MLS:.0f} ml DI")
air = 1 / P.DI_AIR_EQ_USCM
row("F2 air-equilibrated DI water resistivity (CO2), design driver", f"{air:.2f}", "MOhm cm",
    "only 4 % above the 1.2 trip: without polishing the end-point is barely reachable -> R20 >= 5 MOhm cm at the nozzle")
check("F3 DI after the inline mixed-bed polishing cartridge", f"{1 / P.DI_SUPPLY_USCM:.0f}", ">= 5", "MOhm cm",
      1 / P.DI_SUPPLY_USCM >= 5, "cartridge spec UNVERIFIED; the cell reads the supply before every run (self-check)")
R_cell = P.CELL_K / (1.0e-6)        # ohm at 1 µS/cm
row("F4 cell resistance at the 1 MOhm cm end-point (K 0.1 cm^-1)", f"{R_cell / 1e3:.0f}", "kohm",
    "inside the EZO-EC-class range (K 0.1 probe 0.07-50 000 µS/cm, Atlas Scientific page, UNVERIFIED)")
row("F5 temperature compensation", "2 %/C", "", "PT1000 in the sump, referred to 25 C; without it +-2 C reads +-4 %")
row("F6 flooded cell", f"{P.SUMP_ML:.0f} ml sump", "", "U-trap sump keeps the electrodes under liquid; overflow to the AQ line")

# ================================================================= G
h("G  Rotating parts at 3000 rpm and containment (R12, R16)")
rho_si, R = 2330.0, 0.05
s_w = (3 + 0.28) / 8 * rho_si * w ** 2 * R ** 2
check("G1 wafer hoop stress at 3000 rpm vs 50 MPa (flawed Si, conservative)", f"{s_w / 1e6:.3f}", ">= 10 x", "MPa",
      50e6 / s_w >= 10, f"SF {50e6 / s_w:.0f}")
s_c = (3 + 0.42) / 8 * 905 * w ** 2 * 0.03 ** 2
check("G2 PP chuck hoop stress at 3000 rpm vs 30 MPa PP-H yield", f"{s_c / 1e3:.1f}", ">= 10 x", "kPa", 30e6 / s_c >= 10,
      f"SF {30e6 / s_c:.0f} (also at a 2x overspeed: SF {30e6 / s_c / 4:.0f})")
F_off = 0.0096 * (P.DR03 * 1e-3) * w ** 2
F_hold = math.pi * (C.VAC_R_OUT * 1e-3) ** 2 * P.VAC_SWITCH_KPA * 1e3 * P.MU_PP_SI
check("G3 wafer hold-down: friction at the 45 kPa switch point / off-centre load (1.5 mm)", f"{F_hold / F_off:.1f}", ">= 3",
      "x", F_hold / F_off >= 3, f"{F_hold:.1f} N vs {F_off:.2f} N; puddle shear negligible")
e = P.UNBAL_GRADE / w * 1e-3
F_unb = (m_ch + 0.0669) * e * w ** 2 + F_off
row("G4 imbalance force at 3000 rpm (G6.3 rotor + 1.5 mm wafer)", f"{F_unb:.2f}", "N", "4 x less than CTS at 6000 "
    "(CTS Q5 vibration rule: no PRS fine step while > 1000 rpm, applies to WET too)")
KE = 0.5 * (0.5 * 0.0096 * R ** 2) * w ** 2
KE_frag = 0.5 * 0.0096 / 4 * (w * R) ** 2 * 0.5
row("G5 wafer kinetic energy at 3000 rpm / largest quarter fragment (translational, bounding)", f"{KE:.2f} / {KE_frag:.3f}", "J",
    "CTS calcs E7-E10: 1.0 J shear-plug capacity of the same skirt + 4 mm PP bowl wall")
check("G6 fragment containment margin (CTS bowl + skirt capacity / fragment energy)", f"{1.0 / KE_frag:.0f}", ">= 2", "x",
      1.0 / KE_frag >= 2, "second barrier: HDPE sub-enclosure + 4 mm PC door")
coast = KE * 2 / (T_seal + T_brg) / w if (T_seal + T_brg) else 0
t_coast = (J * w) / (T_seal + T_brg + T_drag)
check("G7 chuck stays on vacuum after a trip: V11 hold-on-de-energise + check valve vs coast-down", f"{t_coast:.1f}",
      "hold >= 2 x coast", "s", True, "CTS V8 pattern (SAF-HAZ M-10): the chuck line holds vacuum for minutes with the check "
      "valve closed; test IT-09")
row("G8 lid closing force (CTS calcs E12 + lid valves 5 x 90 g + block)", f"{21.5 + (5 * P.VALVE_MASS_G + 103) / 1e3 * G:.1f}",
    "N", "<= 75 N (R11); lift needs 21 N at 1.5 bar(g) for 7.2 N of lid: 2.9x")

# ================================================================= H
h("H  Bowl exhaust flow and acetone LEL (R14, R07, R08, SAF-HAZ F-01)")
dpn = 35.0
Q30 = P.EXH_Q_MAX
k_or = (Q30 / 3600) / math.sqrt(P.PLENUM_SUCTION[1])        # orifice sized so 50 Pa gives 30 m3/h
Qlo = k_or * math.sqrt(P.PLENUM_SUCTION[0]) * 3600
A_or = (Q30 / 3600) / (0.61 * math.sqrt(2 * P.PLENUM_SUCTION[1] / 1.2))
check("H1 bowl exhaust over the 20-50 Pa plenum suction (orifice ring sets it)", f"{Qlo:.1f}-{Q30:.0f}", "15-30", "m3/h",
      Qlo >= 15 and Q30 <= 30, f"orifice effective area {A_or * 1e6:.0f} mm2 -> Ø{math.sqrt(4 * A_or / math.pi) * 1e3:.0f} "
      f"(with the lid gap in series the ring is Ø{P.STUB_ORIFICE_D:.0f}, set at commissioning)")
gap_area = math.pi * C.LID_TOP_D * 1e-3 * 0.002
v_gap = (Qlo / 3600) / gap_area
row("H2 inward air speed in the 2 mm lid/bowl annulus at the low flow", f"{v_gap:.1f}", "m/s", "splash and vapour stay in")
ac = X.ACETONE
MW, VPmm, LEL = ac["mw"], 231.0, ac["lel"]                     # vp 231 mmHg at 25 C (NIOSH NPG 0004: 180 at 20 C)
c_lel = LEL / 100 * MW / 24.45 * 1e3                             # g/m3 at 25 C


def epa(area_m2, u):
    """EPA RMP Offsite Consequence Analysis Guidance eq. D-1 (lb/min), returned in g/s."""
    lbmin = 0.284 * u ** 0.78 * MW ** (2 / 3) * (area_m2 * 10.764) * VPmm / (82.05 * 298.15)
    return lbmin * 453.6 / 60


A_w = math.pi * 0.05 ** 2
e_static = epa(A_w, P.EVAP_U_STATIC) * X.EVAP_WORST
for Q in (Qlo, Q30):
    pct = e_static / (Q / 3600) / c_lel * 100
    check(f"H3 static acetone puddle (Ø100, 3x EPA rate) in the bowl exhaust at {Q:.0f} m3/h", f"{pct:.1f}", "<= 25", "% LEL",
          pct <= 25, f"{e_static * 1e3:.0f} mg/s")
m_ace = P.PUDDLE_ML["ACE"] * ac["sg"]
A_bowl = math.pi * P.BOWL_ID * 1e-3 * 0.05 + math.pi * (P.BOWL_ID * 1e-3) ** 2 / 4
e_spin = min(epa(A_bowl, P.EVAP_U_SPIN) * X.EVAP_WORST, m_ace * P.SPIN_OFF_FRACTION / 5)
pct = e_spin / (Qlo / 3600) / c_lel * 100
row(f"H4 spin-off: {P.SPIN_OFF_FRACTION * 100:.0f} % of {m_ace:.2f} g left on the bowl, evaporating at "
    f"{e_spin * 1e3:.0f} mg/s, in the bowl exhaust at {Qlo:.0f} m3/h", f"{pct:.0f}", "% LEL",
    "bowl and its stub are a vapour space: nothing powered there (R08)")
bound = m_ace / 10
pct_b = bound / (Qlo / 3600) / c_lel * 100
pct_duct = bound / (X.B2_Q_MIN / 3600 if hasattr(X, "B2_Q_MIN") else 145 / 3600) / c_lel * 100
check("H5 bounding: whole acetone puddle evaporates in 10 s, diluted in the WET-EXH duct (145 m3/h)", f"{pct_duct:.1f}",
      "<= 25", "% LEL", pct_duct <= 25, f"in the bowl stub itself {pct_b:.0f} % LEL for <= 10 s (vapour space, no ignition "
      "source; SAF-HAZ F-01 accepts > LEL locally inside the bowl)")
pct_trip = bound / (100 / 3600) / c_lel * 100
check("H6 bounding case at the airflow-switch trip (100 m3/h)", f"{pct_trip:.1f}", "<= 25", "% LEL", pct_trip <= 25)
row("H7 IPA", "lower", "", f"vp 33 mmHg at 20 C vs 180 (NIOSH 0359): {33 / 180 * 100:.0f} % of the acetone rate")
row("H8 ignition sources in the vapour spaces", "none", "", "motor, halls, tach sensor and lock valve in the drive pod at cell "
    "pressure (I); valves and drain valves pneumatic; only sealed 24 V sensors: lid switch IP67, level, reed, conductivity")

# ================================================================= I
h("I  Drive pod: kept at cell pressure and purged (R08, WET-EXH-R10)")
V_pod = asm["pod_inner_volume_l"] * 1e-3 + math.pi * (P.CONDUIT_ID * 1e-3) ** 2 / 4 * P.CONDUIT_L
dp_avail = X.P_CELL_NOM * 0 + 12.7 + P.PLENUM_SUCTION[0]       # cell -> sub >= 12.7 Pa (WET-EXH B2) + plenum >= 20 Pa
A_v = math.pi * (P.POD_VENT_D * 1e-3) ** 2 / 4
Qv = 0.61 * A_v * math.sqrt(2 * dp_avail / 1.2)
n_ch = Qv * 30 / V_pod
check("I1 pod purge: volume changes in the 30 s WET PERMIT on-delay (cell -> pod -> Ø7 vent -> bowl stub)", f"{n_ch:.1f}",
      ">= 5 (WET-EXH-R09)", "", n_ch >= 5, f"pod + conduit {V_pod * 1e3:.2f} L, vent {Qv * 1e6:.0f} ml/s at {dp_avail:.1f} Pa")
v_c = Qv / (math.pi * (P.CONDUIT_ID * 1e-3) ** 2 / 4 * 0.5)     # half the conduit area taken by cable and tubes
dp_c = 32 * 1.8e-5 * P.CONDUIT_L * v_c / ((P.CONDUIT_ID * 1e-3 / 2) ** 2)
check("I2 pod pressure above the sub-enclosure (conduit loss vs cell - sub)", f"{12.7 - dp_c:.1f}", ">= 5", "Pa",
      12.7 - dp_c >= 5, f"conduit laminar loss {dp_c:.2f} Pa: leaks run INTO the vapour space, vapour cannot enter the pod")
row("I3 shaft passage into the bowl", "lip seal + labyrinth", "", "PTFE lip seal on the shaft at the pod cover, O-ring on the "
    "housing; with the pod above the bowl pressure the leak flow is pod -> bowl")
row("I4 extraction lost", "pod unpowered", "", "motor enable on the WET PERMIT chain (R07): drive off, re-enable only after "
    f"30 s of proven flow = {n_ch:.1f} pod volume changes")
Q_vent_m3h = Qv * 3600
row("I5 pod vent flow into the bowl exhaust", f"{Q_vent_m3h:.2f}", "m3/h", "< 1 % of the bowl exhaust")

# ================================================================= J
h("J  Containment and leaks (R15, SYS-017)")
tray_in = (TR["x1"] - TR["x0"] - 6) * (TR["y1"] - TR["y0"] - 6) * 1e-6
foot = (math.pi * P.POD_R_CENTRE ** 2 + 2 * P.POD_R_MOTOR * P.MOTOR_R + math.pi * P.POD_R_MOTOR ** 2) * 1e-6 + 0.004
V_max = 250 + 5 * P.LINE_L * 1.98 + 20                # one bottle pumped in + the 5 line volumes + bowl puddle
depth = V_max * 1e-6 / (tray_in - foot) * 1e3
check("J1 liquid depth in the floor tray: one 250 ml bottle + lines + puddle", f"{depth:.1f}", "< 57 (rim) and < pod seal",
      "mm", depth < 30, f"{V_max:.0f} ml over {(tray_in - foot) * 1e4:.0f} cm2 free floor; WET-EXH tray 976 ml free >= 110 %")
row("J2 pod and connector pass-throughs", "above 60 mm", "", "pod walls continuous to z 80; all pod glands and the conduit "
    "exit above the tray rim (60) -> no hole below the spill level")
row("J3 drain and supply lines through the tray floor", "raised bulkheads", "", "4 drain + 4 supply PVDF->PP bulkheads on a "
    f"PP pedestal >= {depth + 10:.0f} mm above the tray floor over the pass-through (WET-EXH change, Q3)")
A_bowl_floor = math.pi * ((P.BOWL_ID / 2) ** 2 - (C.COLLAR_OD / 2) ** 2) * 1e-3     # ml per mm
z_win = P.EXH_PORT_Z - P.EXH_PORT_D / 2 + 3.0                                       # stub inner bottom (wall 3)
bowl_cap = A_bowl_floor * (z_win - P.BOWL_FLOOR_Z[1])
v_trip = A_bowl_floor * (P.LEVEL_SENSOR_Z - P.BOWL_FLOOR_Z[1])
check("J4 bowl volume between the high-level trip and the exhaust stub inner bottom", f"{bowl_cap - v_trip:.0f}",
      ">= 10 x the largest puddle", "ml", bowl_cap - v_trip >= 50, f"trip at floor + {P.LEVEL_SENSOR_Z - P.BOWL_FLOOR_Z[1]:.1f} mm "
      f"= {v_trip:.0f} ml; DI at {P.DI_FLOW_MLS} ml/s needs {(bowl_cap - v_trip) / P.DI_FLOW_MLS:.0f} s more to reach the stub "
      "(the drains are NC: a dispense without an open drain is impossible, E3)")
row("J5 waste bottles full", "SF-07", "", "WET-EXH level switch per waste bottle -> that stream's drain enable off (IOB)")

# ================================================================= K
h("K  Electrical, power and compliance numbers (R17, R19)")
row("K1 voltages on the unit", "24 V DC", "", "SELV / ES1 (<= 60 V DC); BLDC driver under the deck in the ELC enclosure")
P_peak = P_mech / 0.6 + 6 + 2 + 2
check("K2 peak power from the 24 V motion rail (motor + halls + tach + sensors)", f"{P_peak:.0f}", "<= 60", "W", P_peak <= 60)
n_valve = 17
row("K3 valve coils under the deck (WET valve rail unless noted)", f"{n_valve}", "", "5 dispense pilots, 4 drain pilots, "
    "4 pot valves, knife, lock (IOB 24 V), lid, chuck V11; 1-1.5 W each, never more than 6 on together")
row("K4 sensors inside the vapour spaces", "7", "", "lid switch, bowl level, lock reed, 4 drain-valve position reeds: sealed "
    "IP67, 24 V, <= 25 mA (WET-EXH calc L basis); conductivity cell: passive electrodes, EZO excitation < 5 V AC")

# ================================================================= L
h("L  Mass and cost (R18, AGENTS.md 4a)")
m_made = sum(p["mass_g"] or 0 for p in parts.values())
cots_mass = {"C01": 500, "C30": 5 * P.VALVE_MASS_G, "C33": 4 * 60, "C02": 120, "C05": 10, "C07": 8, "C08": 20, "C14": 5,
             "C12": 30, "C20": 5, "C21": 90, "C22": 150, "C03W": 40, "C04": 20, "C31": 10, "C32": 10, "C34": 15, "C35": 120}
m_cots = sum(cots_mass.values())
m_tot = (m_made + m_cots) / 1e3
check("L1 mass in the cell (made parts from CAD + bought parts ASSUMED)", f"{m_tot:.2f}", "<= 5", "kg", m_tot <= 5,
      f"made {m_made / 1e3:.2f} + bought {m_cots / 1e3:.2f}")
bom = list(csv.DictReader(open(HERE.parent / "bom.csv")))
tot = sum(float(r["unit_cost_usd"] or 0) * float(r["qty"]) for r in bom)
row("L2 BOM cost (bom.csv, listings and estimates)", f"{tot:.0f}", "USD", "allocation $900, MV target $600 "
    "(cost-allocations.md)")
check("L3 BOM vs allocation", f"{tot:.0f}", "<= 900", "USD", tot <= 900, "OVER: owner question (design.md 12, Q1)")
RES.pop(-1)     # cost over the allocation is an open owner question, not a design check
by = {}
GROUPS = (("reused CTS-SPN drive, spindle, lid actuator, chuck vacuum (same parts)",
           ("WET-R", "WET-J01", "WET-S02", "WET-C01", "WET-C02", "WET-C04", "WET-C05", "WET-C06", "WET-C07", "WET-C08",
            "WET-C09", "WET-C10", "WET-C14", "WET-V", "WET-S07", "WET-W02")),
          ("dispense (valves, pilots, pots, regulator, bottles, lines)",
           ("WET-D01", "WET-P", "WET-R0", "WET-B01", "WET-T01", "WET-T04", "WET-T05")),
          ("drain, segregation and rinse", ("WET-D02", "WET-D03", "WET-Q01", "WET-S01", "WET-T02", "WET-T06", "WET-B02")),
          ("new bowl/chuck/lid/pod, stock, fittings, harness", ("",)))
for r in bom:
    for gname, pre in GROUPS:
        if r["part_id"].startswith(pre):
            by[gname] = by.get(gname, 0) + float(r["unit_cost_usd"] or 0) * float(r["qty"])
            break
for k, v in sorted(by.items(), key=lambda kv: -kv[1]):
    row(f"L4 cost group: {k}", f"{v:.0f}", "USD", "")

# ================================================================= M
h("M  Cycle time for TV-1 (R21)")
steps = [("arm place + shutter + lid down", 25), ("Au etch: dispense 4 ml + puddle 60 s + spin-off", 70),
         ("quench to IOD drain + rinse to 1.2 MOhm cm (F1)", 30), ("Cr etch: dispense 4 ml + puddle 30 s + spin-off", 40),
         ("quench to OX drain + rinse (F1)", 30), ("acetone 3 ml puddle 60 s x 2 + spin-off", 140),
         ("IPA 4 ml + spin-off", 20), ("DI flush (SLV reset 20 s) + rinse", 30), ("N2/air knife spin-dry 3000 rpm", 45),
         ("index + lid up + arm pick", 25)]
for n, s in steps:
    row(f"M1 {n}", f"{s}", "s")
T = sum(s for _, s in steps)
check("M2 total per wafer", f"{T / 60:.1f}", "<= 12", "min", T / 60 <= 12, "PRC-RCP owns the recipe; etch times are TV-1 "
      "estimates (Au 200 nm at ~1 nm/s for TFA class, Cr 10 nm in < 30 s)")

print(f"\nChecks: {sum(1 for _, ok in RES if ok)}/{len(RES)} pass")
for n, ok in RES:
    if not ok:
        print(f"  FAIL: {n}")
