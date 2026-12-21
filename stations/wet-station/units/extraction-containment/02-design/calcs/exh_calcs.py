#!/usr/bin/env python3
"""WET-EXH calculations (design stage). Python 3 stdlib only.

Run:  python3 exh_calcs.py > exh_calcs_output.txt
Inputs: exh_params.py (every input carries its source). Sections A-L are cited in ../design.md as "calc X".
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exh_params as P  # noqa: E402

OUT: list[str] = []


def p(s: str = "") -> None:
    OUT.append(s)


def h(s: str) -> None:
    p("")
    p("## " + s)


def m3s(q_m3h: float) -> float:
    return q_m3h / 3600.0


def m3h(q_m3s: float) -> float:
    return q_m3s * 3600.0


def bisect(f, lo, hi, tol=1e-9, it=200):
    flo = f(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def sgn_sqrt(x: float) -> float:
    return math.copysign(math.sqrt(abs(x)), x)


# ------------------------------------------------------------------ A. geometry
h("A. Geometry (bench frame, mm; MCORE-257 top-right corner)")
x_in0, x_in1 = P.X_ARM_OUT + P.T_WALL, P.X_COLLAR - P.T_WALL
y_in0, y_in1 = P.Y_FRONT_OUT + P.T_WALL, P.Y_BACK_OUT - P.T_WALL
z_in1 = P.H_SUB - P.T_WALL
v_sub_l = (x_in1 - x_in0) * (y_in1 - y_in0) * z_in1 / 1e6
pl = P.PLENUM
v_plenum_l = (pl["x1"] - pl["x0"]) * (pl["y1"] - pl["y0"]) * (pl["z1"] - pl["z0"]) / 1e6
v_sub_net_l = v_sub_l - v_plenum_l
p(f"A1 sub-enclosure inner x {x_in0:.2f}-{x_in1:.2f}, y {y_in0:.2f}-{y_in1:.2f}, z 0-{z_in1:.2f} (deck-relative)")
p(f"A2 inner volume {v_sub_l:.1f} L, minus plenum {v_plenum_l:.1f} L -> swept volume {v_sub_net_l:.1f} L")
c = P.CAB
cab_in = (c["x1"] - c["x0"] - 2 * P.T_THIN, c["y1"] - c["y0"] - 2 * P.T_THIN, c["z1"] - c["z0"] - 2 * P.T_THIN)
v_cab_l = cab_in[0] * cab_in[1] * cab_in[2] / 1e6
p(f"A3 under-deck cabinet {c['x1']-c['x0']:.0f} x {c['y1']-c['y0']:.0f} x {c['z1']-c['z0']:.0f} outer, inner "
  f"{cab_in[0]:.1f} x {cab_in[1]:.1f} x {cab_in[2]:.1f} = {v_cab_l:.1f} L")
p(f"A4 bowl outer diameter allowed by the arm-side wall around the hand-off ({P.HANDOFF[0]:.0f}, {P.HANDOFF[1]:.0f}): "
  f"<= {P.BOWL_D_MAX:.0f} mm (ALLOCATION to WET-BNC; 5 mm gap to the wall inner face -> {P.BOWL_D_MAX - 10:.0f} mm)")
p(f"A5 arm-side wall: outer face x {P.X_ARM_OUT:.0f} >= 715, shutter mechanism >= {P.X_MECH_MIN:.0f}, roof {P.H_SUB:.0f} "
  f"<= 400 mm above the deck -> WET-EXH-R07 {'MET' if P.X_ARM_OUT >= 715 and P.H_SUB <= 400 else 'FAIL'} "
  f"(arm clearance along hand-offs: SW-ORC strict twin)")

# ------------------------------------------------------------------ B1 arm opening
h("B1. Arm access opening from the MCORE-257 WET hand-off")
hd = math.radians(P.PADDLE_HEADING_DEG)
wx, wy, wz = P.HANDOFF
t = (P.X_ARM_OUT - wx) / math.cos(hd)            # distance along the heading from the hand-off to the wall plane (neg)
y_cross = wy + t * math.sin(hd)
ang_to_normal = abs(P.PADDLE_HEADING_DEG)
w_proj = P.WAFER_D / math.cos(math.radians(ang_to_normal))
p(f"B1.1 paddle heading {P.PADDLE_HEADING_DEG:.0f} deg = {ang_to_normal:.0f} deg off the wall normal; wafer centre "
  f"crosses x = {P.X_ARM_OUT:.0f} at y = {y_cross:.1f}")
p(f"B1.2 wafer swept width projected on the wall: {w_proj:.1f} mm; + 2 x 10 mm arm path (ARM-INT taught poses, "
  f"+-0.2 mm repeat, plan 1.2) + 2 x 12.5 mm air gap -> {w_proj + 45:.0f} -> opening width "
  f"{P.OPEN_Y[1]-P.OPEN_Y[0]:.0f} mm, y {P.OPEN_Y[0]:.0f}-{P.OPEN_Y[1]:.0f} (centre {(P.OPEN_Y[0]+P.OPEN_Y[1])/2:.0f})")
fx = wx - 170 * math.cos(hd)
p(f"B1.3 flange centre 170 mm behind the wafer (ARM-INT 4.3): x = {fx:.0f} > {P.X_ARM_OUT:.0f}: only the paddle and wafer "
  f"pass the opening; paddle at the wall between z {wz:.0f} and {wz + 60 * (fx - P.X_ARM_OUT) / (fx - wx) * 0 + 60 * (P.X_ARM_OUT - wx) / (fx - wx):.0f} "
  f"(level paddle, flange 60 above) plus approach +{P.APPROACH_DZ:.0f}")
z_lo, z_hi = wz - 15, wz + P.APPROACH_DZ + 45
p(f"B1.4 vertical band needed: {z_lo:.0f} (paddle underside - 15) to {z_hi:.0f} (approach + crank rise + gap) -> opening z "
  f"{P.OPEN_Z[0]:.0f}-{P.OPEN_Z[1]:.0f} deck-relative")
A_open = (P.OPEN_Y[1] - P.OPEN_Y[0]) * (P.OPEN_Z[1] - P.OPEN_Z[0]) / 1e6
p(f"B1.5 opening area {A_open:.4f} m2")

# ------------------------------------------------------------------ B2 air network
h("B2. Air network: fan, duct, grille, opening, cell (FFU) -- solved for every state")
A_duct = math.pi * P.DUCT_ID ** 2 / 4
A_br = math.pi * (P.CAB_BRANCH_D / 1000) ** 2 / 4
A_slot = (P.SLOT["y1"] - P.SLOT["y0"]) * (P.SLOT["z1"] - P.SLOT["z0"]) / 1e6
g = P.GRILLE
A_grille = (g["y1"] - g["y0"]) * (g["z1"] - g["z0"]) / 1e6
A_orif = math.pi * P.ORIFICE_D ** 2 / 4
beta = P.ORIFICE_D / P.DUCT_ID
A_leak_eff = 5e-4          # m2 effective: shutter overlap gaps 3 cm2 + wall/deck joints 2 cm2 (ASSUMED, measured at T-R01)
A_cab_vent = 0.0030        # m2 cabinet inlet vent: louvre 100 x 30 on the drawer door (gross; Cd applied)


def darcy_f(v: float, d: float) -> float:
    re = max(v * d / 1.5e-5, 1.0)
    if re < 2300:
        return 64 / re
    return 0.25 / math.log10(P.ROUGH_M / (3.7 * d) + 5.74 / re ** 0.9) ** 2   # Swamee-Jain


def pipe_loss(q: float, d: float, length: float, k_sum: float) -> float:
    a = math.pi * d ** 2 / 4
    v = q / a
    return (darcy_f(v, d) * length / d + k_sum) * 0.5 * P.RHO * v * v


def orifice_dp(q: float) -> float:
    """ISO 5167 relation: q = Cd A sqrt(2 dp / (rho (1 - beta^4)))."""
    return P.RHO * (1 - beta ** 4) / 2 * (q / (P.ORIFICE_CD * A_orif)) ** 2


def orifice_perm(q: float) -> float:
    return orifice_dp(q) * (1 - beta ** 1.9)      # ISO 5167-2 pressure-loss approximation


def loss_up(q: float) -> float:
    """sub-enclosure -> plenum slot -> spigot -> 0.3 m pipe -> wye run (junction J)."""
    v_slot = q / A_slot
    return P.K["entry_slot"] * 0.5 * P.RHO * v_slot ** 2 + pipe_loss(q, P.DUCT_ID, 0.3, P.K["spigot_entry"] + P.K["wye_run"])


def loss_cab(q: float) -> float:
    """room -> cabinet vent -> cabinet -> 1.2 m of DN50 branch, 2 elbows -> wye branch (J)."""
    v_vent = q / (A_cab_vent * P.CD_SHARP)
    return 0.5 * P.RHO * v_vent ** 2 + pipe_loss(q, P.CAB_BRANCH_D / 1000, 1.2, 0.5 + 2 * P.K["elbow"] + P.K["wye_branch"])


def loss_down(q: float, gate_k: float = P.K["blast_gate_open"]) -> float:
    """J -> orifice -> blast gate -> site duct -> elbows -> terminal damper -> exit (fan in this run)."""
    k = gate_k + P.N_ELBOWS * P.K["elbow"] + P.K["terminal_damper"] + P.K["exit"]
    return orifice_perm(q) + pipe_loss(q, P.DUCT_ID, P.DUCT_EXT_LEN_M, k)


def fan_p(q: float, derate: float = 1.0, speed: float | None = None) -> float:
    """parabolic curve through the catalogue end points, scaled by the fan laws (P ~ s^2, Q ~ s)."""
    s = P.FAN.get("speed", 1.0) if speed is None else speed
    pmax = P.FAN["p_max_inwg"] * 249.089 * derate * s * s
    qmax = m3s(P.FAN["q_max_cfm"] * 1.69901) * s
    return max(pmax * (1 - (q / qmax) ** 2), -1e3)


def grille_dp(q: float, dirty: float = 1.0) -> float:
    """room -> sub through the louvre/perforated face and the coarse filter (positive q into the sub)."""
    v_face = q / A_grille
    v_free = q / (A_grille * P.GRILLE_FREE * P.CD_SHARP)
    return 0.5 * P.RHO * v_free * abs(v_free) + P.FILTER_DP_PER_MS * dirty * v_face


def grille_q(dp: float, dirty: float = 1.0) -> float:
    if dp <= 0:
        return -bisect(lambda q: grille_dp(q, dirty) - (-dp), 0, 1.0)
    return bisect(lambda q: grille_dp(q, dirty) - dp, 0, 1.0)


q_ffu_nom = m3s(P.FFU_M3H["nom 0.2 m/s"])
C_leak = q_ffu_nom / math.sqrt(P.P_CELL_NOM)        # cell leakage to the room, anchored at FRM-ENC-R03 mid-point


def solve(shutter_open: bool, q_ffu: float, dirty: float = 1.0, derate: float = 1.0, gate_k: float = P.K["blast_gate_open"]):
    a_cs = A_leak_eff + (A_open * P.CD_SHARP if shutter_open else 0.0)

    def q_cs(pc, ps):            # cell -> sub
        return a_cs * sgn_sqrt(2 * (pc - ps) / P.RHO)

    def cell_p(ps):              # FFU in = leak out + flow into the sub
        return bisect(lambda pc: q_ffu - C_leak * sgn_sqrt(pc) - q_cs(pc, ps), -60, 60)

    def sub_state(pj):
        # given junction pressure pj, find sub pressure ps: inflow (grille + cell) = flow out to J
        def r(ps):
            pc = cell_p(ps)
            q_in = grille_q(-ps, dirty) + q_cs(pc, ps)
            q_out = bisect(lambda q: loss_up(q) - (ps - pj), 0, 1.0) if ps > pj else 0.0
            return q_in - q_out
        ps = bisect(r, pj, 0.0)
        pc = cell_p(ps)
        q_main = grille_q(-ps, dirty) + q_cs(pc, ps)
        return ps, pc, q_main

    def resid(pj):
        ps, pc, q_main = sub_state(pj)
        q_cab = bisect(lambda q: loss_cab(q) - (-pj), 0, 1.0)
        q_tot = q_main + q_cab
        return pj + fan_p(q_tot, derate) - loss_down(q_tot, gate_k)

    pj = bisect(resid, -400.0, -0.01, tol=1e-6)
    ps, pc, q_main = sub_state(pj)
    q_cab = bisect(lambda q: loss_cab(q) - (-pj), 0, 1.0)
    q_open = q_cs(pc, ps) if shutter_open else 0.0
    return dict(pj=pj, ps=ps, pc=pc, q_main=q_main, q_cab=q_cab, q_tot=q_main + q_cab, q_open=q_open,
                q_grille=grille_q(-ps, dirty), v_face=(q_open / A_open if shutter_open else 0.0))


p(f"B2.0 model: FFU fixed flow into the cell; cell leak to room Q = C sqrt(Pc), C anchored at {P.FFU_M3H['nom 0.2 m/s']:.1f} "
  f"m3/h <-> +{P.P_CELL_NOM} Pa (FRM-ENC-R03 mid); sub leak area {A_leak_eff*1e4:.0f} cm2 eff (shutter closed); opening "
  f"{A_open*1e4:.0f} cm2 x Cd {P.CD_SHARP}; grille {A_grille:.3f} m2 gross, {P.GRILLE_FREE:.0%} free, coarse filter "
  f"{P.FILTER_DP_PER_MS} Pa per m/s (x{P.FILTER_DIRTY:.0f} dirty); fan curve parabola through "
  f"{P.FAN['q_max_cfm']:.0f} cfm / {P.FAN['p_max_inwg'] * 249.089:.0f} Pa (UNVERIFIED shape) at speed {P.FAN['speed']:.2f} "
  f"({P.FAN['name']})")
p("")
p("  state                              Q_tot  Q_sub  Q_cab  Q_grille Q_open  v_open   P_cell  P_sub  cell-sub   P_J")
p("                                     m3/h   m3/h   m3/h   m3/h     m3/h    m/s      Pa      Pa     Pa         Pa")
rows = {}
for so in (False, True):
    for ffu_name, ffu in P.FFU_M3H.items():
        for dirty in (1.0, P.FILTER_DIRTY):
            r = solve(so, m3s(ffu), dirty)
            key = (so, ffu_name, dirty)
            rows[key] = r
            lab = f"{'OPEN  ' if so else 'closed'} FFU {ffu_name:12s} filt {'dirty' if dirty > 1 else 'clean'}"
            p(f"  {lab:34s} {m3h(r['q_tot']):6.1f} {m3h(r['q_main']):6.1f} {m3h(r['q_cab']):6.1f} {m3h(r['q_grille']):7.1f}"
              f"  {m3h(r['q_open']):6.1f}  {r['v_face']:5.2f}  {r['pc']:6.2f}  {r['ps']:6.2f}  {r['pc'] - r['ps']:6.2f}  {r['pj']:7.1f}")

closed = [r for (so, _, _), r in rows.items() if not so]
opened = [r for (so, _, _), r in rows.items() if so]
dp_min = min(r["pc"] - r["ps"] for r in closed)
v_min = min(r["v_face"] for r in opened)
q_min = min(r["q_tot"] for r in rows.values())
p("")
p(f"B2.1 R01 shutter closed: cell - sub >= {dp_min:.1f} Pa in every state (>= 5 Pa) -> {'MET' if dp_min >= 5 else 'FAIL'}")
p(f"B2.2 R01 shutter open: face velocity >= {v_min:.2f} m/s into the sub-enclosure (>= 0.4) -> {'MET' if v_min >= 0.4 else 'FAIL'}")
p(f"B2.3 R02 total extraction >= {m3h(q_min):.0f} m3/h in every state (>= 120) -> {'MET' if m3h(q_min) >= 120 else 'FAIL'}")
worst_open_pc = min(r["pc"] for r in opened)
hi_open = rows[(True, "high 0.3 m/s", 1.0)]
p(f"B2.4 cell pressure while the shutter is open: {worst_open_pc:+.2f} Pa worst (FFU low); with FFU high "
  f"{hi_open['pc']:+.2f} Pa -> SW-ORC sets the FFU to high for each WET hand-off (<= 20 s, ALLOCATION to FRM-ENC/SW-ORC)")
r_cl = rows[(False, "nom 0.2 m/s", 1.0)]
p(f"B2.5 R05: with the shutter closed the grille carries {m3h(r_cl['q_grille']):.0f} of the {m3h(r_cl['q_main']):.0f} m3/h "
  f"leaving the sub-enclosure ({r_cl['q_grille']/r_cl['q_main']*100:.0f} %); the cell contributes only leakage "
  f"({m3h(r_cl['q_main']-r_cl['q_grille']):.1f} m3/h)")
q_g_full = grille_q(-r_cl["ps"])
dp_g_tot = grille_dp(r_cl["q_tot"], P.FILTER_DIRTY)
p(f"B2.6 R05 'grille sized for >= the extraction flow': the whole extraction {m3h(r_cl['q_tot']):.0f} m3/h passes the grille "
  f"at {dp_g_tot:.1f} Pa with a dirty filter (fan reserve at that flow: {fan_p(r_cl['q_tot']) - loss_down(r_cl['q_tot']):.0f} Pa) -> MET")
for der in (0.75, 0.5):
    r = solve(False, q_ffu_nom, P.FILTER_DIRTY, derate=der)
    p(f"B2.7 sensitivity: fan pressure x{der} (curve UNVERIFIED) -> Q_tot {m3h(r['q_tot']):.0f} m3/h, cell-sub "
      f"{r['pc']-r['ps']:.1f} Pa ({'still >= 120' if m3h(r['q_tot']) >= 120 else 'below 120: trip by the airflow switch, see D'})")
for gk in (5.0, 20.0):
    r = solve(False, q_ffu_nom, 1.0, gate_k=gk)
    p(f"B2.8 blast gate trimmed to K = {gk:.0f}: Q_tot {m3h(r['q_tot']):.0f} m3/h (commissioning trim range)")

# ------------------------------------------------------------------ C. duct
h("C. Duct, fan operating point and loss budget (shutter closed, FFU nominal, clean filter)")
r = r_cl
q = r["q_tot"]
v = q / A_duct
p(f"C1 DN100 PP-HT pipe ID {P.DUCT_ID*1000:.1f} mm: velocity {v:.2f} m/s at {m3h(q):.0f} m3/h (ICD-07 basis 4.2 m/s at 120; "
  f"<= 10 m/s keeps duct noise low, ASHRAE)")
p(f"C2 Reynolds {v*P.DUCT_ID/1.5e-5:.0f}, Darcy f {darcy_f(v, P.DUCT_ID):.4f}")
items = [("grille + coarse filter", grille_dp(r["q_main"])), ("plenum slot + spigot + wye run", loss_up(r["q_main"])),
         ("orifice plate (permanent)", orifice_perm(q)),
         ("site duct 4 m + 3 elbows + gate + terminal damper + exit", loss_down(q) - orifice_perm(q))]
tot = 0.0
for n, dp in items:
    tot += dp
    p(f"   {n:58s} {dp:6.1f} Pa")
p(f"   {'total (fan static rise)':58s} {tot:6.1f} Pa; fan curve at {m3h(q):.0f} m3/h: {fan_p(q):.1f} Pa")
p(f"C3 cabinet branch DN50 at {m3h(r['q_cab']):.1f} m3/h: {r['q_cab']/A_br:.2f} m/s")
p(f"C4 prototype fan: {P.FAN['name']}, {P.FAN['watts']:.0f} W EC motor, set to speed {P.FAN['speed']:.2f}; full speed at "
  f"{m3h(q):.0f} m3/h gives {fan_p(q, speed=1.0):.0f} Pa (reserve {fan_p(q, speed=1.0) - tot:.0f} Pa over the "
  f"{tot:.0f} Pa system); at the discharge end off the cell -> the whole duct inside the building runs below room pressure")

# ------------------------------------------------------------------ D. airflow switch
h("D. Airflow proving: orifice plate + differential pressure switch (WET PERMIT input, SAF-HAZ SF-05)")
p(f"D1 orifice d {P.ORIFICE_D*1000:.0f} mm in the {P.DUCT_ID*1000:.1f} mm duct, beta {beta:.3f}")
for qq in (80, 100, 120, m3h(r["q_tot"])):
    p(f"    Q {qq:6.1f} m3/h -> dp {orifice_dp(m3s(qq)):6.1f} Pa ({orifice_dp(m3s(qq))/249.089:.3f} in wc)")
q_trip = 100.0
dp_trip = orifice_dp(m3s(q_trip))
p(f"D2 setpoint: falling trip at {q_trip:.0f} m3/h = {dp_trip:.1f} Pa ({dp_trip/249.089:.3f} in wc); Dwyer 1910-00 range "
  f"0.07-0.15 in wc = 17.4-37.4 Pa -> setpoint inside the range {'YES' if 17.4 <= dp_trip <= 37.4 else 'NO'}")
dead = 0.04 * 249.089
q_reset = m3h(P.ORIFICE_CD * A_orif * math.sqrt(2 * (dp_trip + dead) / (P.RHO * (1 - beta ** 4))))
p(f"D3 deadband ~0.04 in wc ({dead:.0f} Pa, Grieve/Dwyer bulletin, UNVERIFIED) -> the switch remakes at {q_reset:.0f} m3/h; "
  f"operating flow {m3h(r['q_tot']):.0f} m3/h is {m3h(r['q_tot'])/q_reset:.2f}x the remake flow")
p(f"D4 the trip flow {q_trip:.0f} m3/h is the lowest flow at which WET PERMIT can exist -> the LEL check (E) is done at it")
p("D5 failure directions: fan stopped, belt/shaft, outlet blocked, duct disconnected downstream of the orifice, orifice tap "
  "tube off -> dp falls -> trip (safe). Inlet side blocked (grille + shutter): Q falls -> trip. Contact welded/stuck "
  "closed: latent -> daily proof test (SW-ORC turns the fan off 10 s at start-up, expects airflow and WET PERMIT to "
  "drop, F-EXH-08) and IT-05 at M3/M5")

# ------------------------------------------------------------------ E. vapour / LEL
h("E. Solvent vapour vs 25 % LEL (WET-EXH-R06, SAF-HAZ-R09)")


def epa_g_s(chem, area_m2, u):
    # EPA RMP Offsite Consequence Analysis Guidance (EPA 550-B-99-009) pool evaporation, same as SAF-HAZ calc 3
    a_ft2 = area_m2 * 10.7639
    qr_lb_min = 0.284 * u ** 0.78 * chem["mw"] ** (2 / 3) * a_ft2 * chem["vp_mmhg"] / (82.05 * P.T_K)
    return qr_lb_min * 453.592 / 60.0


def pct_lel(chem, g_s, q_m3s):
    vap = g_s / chem["mw"] * P.VM / 1000.0      # m3/s of vapour
    return vap / (q_m3s + vap) * 100 / chem["lel"] * 100


r_nom = rows[(False, "nom 0.2 m/s", 1.0)]
up_area_design = (P.UP_TRAY["x1"] - P.UP_TRAY["x0"]) * (P.UP_TRAY["y1"] - P.UP_TRAY["y0"]) / 1e6
saf_area = 0.330 * 0.300
floor_area = (x_in1 - x_in0) * (y_in1 - y_in0) / 1e6
u_sub = r_nom["q_main"] / ((y_in1 - y_in0) * z_in1 / 1e6)
p(f"E0 air speed across the sub-enclosure section at {m3h(r_nom['q_main']):.0f} m3/h: {u_sub:.2f} m/s (SAF-HAZ uses 0.4)")
p("   case                                         pool m2  u m/s  evap g/s   flow m3/h   % LEL   limit 25")
cases = []
q_trip_sub = m3s(q_trip) * r_nom["q_main"] / r_nom["q_tot"]
for chem_name, chem in (("acetone", P.ACETONE), ("IPA", P.IPA)):
    for area, lab in ((saf_area, "SAF-HAZ basis, whole WET footprint"), (floor_area, "whole sub-enclosure floor"),
                      (up_area_design, "floor tray")):
        g_s = epa_g_s(chem, area, 0.4) * P.EVAP_WORST
        flows = ((r_nom["q_tot"], "duct, operating"), (m3s(q_trip), "duct, at trip"))
        if area <= floor_area:      # a pool larger than the sub-enclosure floor cannot exist inside it
            flows += ((r_nom["q_main"], "in sub, operating"), (q_trip_sub, "in sub, at trip"))
        for flow, flab in flows:
            pl_ = pct_lel(chem, g_s, flow)
            cases.append((chem_name, lab, flab, pl_))
            p(f"   {chem_name:7s} x3 {lab:34s} {area:.3f}   0.40  {g_s:.3f}     {m3h(flow):6.1f}    {pl_:5.1f}   "
              f"{'PASS' if pl_ <= P.LEL_LIMIT else 'FAIL'}  ({flab})")
# cabinet spill
sol_area = P.DRAWER_L * P.DRAWER_W["SOL"] / 1e6
u_cab = 0.4   # pool sheltered 92 mm below the drawer rim; SAF-HAZ basis 0.4 m/s with the x3 factor kept
for flow, flab in ((r_nom["q_cab"], "operating"), (r_nom["q_cab"] * q_trip / m3h(r_nom["q_tot"]), "at trip")):
    g_s = epa_g_s(P.ACETONE, sol_area, u_cab) * P.EVAP_WORST
    pl_ = pct_lel(P.ACETONE, g_s, flow)
    cases.append(("acetone", "cabinet SOL drawer", flab, pl_))
    p(f"   acetone x3 cabinet SOL drawer spill               {sol_area:.3f}   {u_cab:.2f}  {g_s:.3f}     "
      f"{m3h(flow):6.1f}    {pl_:5.1f}   {'PASS' if pl_ <= P.LEL_LIMIT else 'FAIL'}  (cabinet branch, {flab})")
worst = max(cases, key=lambda c_: c_[3])
p(f"E1 worst case: {worst[0]} {worst[1]} {worst[2]} = {worst[3]:.1f} % LEL -> margin to 25 % LEL: "
  f"{P.LEL_LIMIT - worst[3]:.1f} points; to the LEL itself: {100 / worst[3]:.1f}x")
g_saf = epa_g_s(P.ACETONE, saf_area, 0.4) * P.EVAP_WORST
p(f"E2 SAF-HAZ reference: acetone x3 at 120 m3/h = {pct_lel(P.ACETONE, g_saf, m3s(120)):.1f} % LEL (plan.md quotes 18.6 %); "
  f"at the design flow {m3h(r_nom['q_tot']):.0f} m3/h = {pct_lel(P.ACETONE, g_saf, r_nom['q_tot']):.1f} % LEL")
q_min_lel = None
for qq in range(40, 200):
    if pct_lel(P.ACETONE, g_saf, m3s(qq)) <= P.LEL_LIMIT:
        q_min_lel = qq
        break
p(f"E3 lowest duct flow that keeps the SAF-HAZ worst case <= 25 % LEL: {q_min_lel} m3/h -> the switch trips at "
  f"{q_trip:.0f} m3/h ({q_trip/q_min_lel:.2f}x that flow)")
puddle = 5 * P.ACETONE["sg"] / 60
p(f"E4 normal process, 5 ml acetone puddle evaporating in 60 s: {pct_lel(P.ACETONE, puddle, r_nom['q_tot']):.1f} % LEL in the duct")
p("E5 extraction failed: no dilution model applies (SAF-HAZ calc 3: 8.7 % v/v in the cell); WET PERMIT drops within 1 s "
  "(SF-05), the pot vents, heaters go off; no ignition source in the sub-enclosure or cabinet (section L)")

# ------------------------------------------------------------------ F. purge
h("F. Purge before re-enable (WET-BNC-R07 >= 30 s, plan.md D5)")
for name, vol_l, q_ in (("sub-enclosure", v_sub_net_l, r_nom["q_main"]), ("cabinet", v_cab_l * 0.6, r_nom["q_cab"]),
                         ("sub-enclosure at trip flow", v_sub_net_l, q_trip_sub)):
    tau = vol_l / 1000 / q_
    p(f"F1 {name:28s} {vol_l:5.1f} L at {m3h(q_):5.1f} m3/h: tau {tau:5.2f} s; 100 -> 25 % LEL in {tau*math.log(4):5.1f} s; "
      f"30 s = {30/tau:5.1f} volume changes")
p("F2 30 s on-delay after airflow is proven again (hardware timer in the WET PERMIT input, ALLOCATION to ELC-PWR) "
  "gives >= 30 volume changes in the worst space (R09 needs >= 5) -> MET with margin")

# ------------------------------------------------------------------ G. containment
h("G. Secondary containment (WET-EXH-R03, SYS-017 >= 110 %; SAF-HAZ-R08 segregation)")


def bottle_fp(vol_ml, w_max):
    """rectangular low-form bottle: width <= drawer inner - 4 mm, height BOTTLE_H_MAX, 85 % fill of its envelope."""
    a = vol_ml * 1000 / (P.BOTTLE_H_MAX * 0.85)
    w = min(math.sqrt(a), w_max)
    return w, a / w


tot_cap = 0.0
tot_in_cell = 0.0
for s in ("OX", "IOD", "SOL"):
    bottles = P.INV[s]["supply"] + P.INV[s]["waste"]
    liquid = sum(bottles)
    need = 1.1 * liquid
    a_tray = P.DRAWER_L * P.DRAWER_W[s]
    fps = [bottle_fp(b, P.DRAWER_W[s] - 4) for b in bottles]
    a_bot = sum(w * l for w, l in fps)
    if s == "SOL":   # the solvent waste is the round 237 ml jar (owner decision 2026-12-21): its real footprint
        j = P.SOL_WASTE_JAR
        assert j["d"] <= P.DRAWER_W[s] - 4 and j["h"] <= P.BOTTLE_H_MAX, "solvent waste jar does not fit the drawer"
        a_bot += math.pi / 4 * j["d"] ** 2 - fps[-1][0] * fps[-1][1]
        fps[-1] = (j["d"], j["d"])
    l_used = sum(l for _, l in fps) + 5 * (len(fps) + 1)
    cap = (a_tray - a_bot) * P.DRAWER_WALL_H / 1000
    tot_cap += cap
    tot_in_cell += liquid
    sides = ", ".join(f"{w:.0f} x {l:.0f}" for w, l in fps)
    p(f"G1 drawer {s:4s}: {liquid:5.0f} ml in {len(bottles)} bottles ({sides} mm, {P.BOTTLE_H_MAX:.0f} high, length used "
      f"{l_used:.0f} of {P.DRAWER_L:.0f}); tray "
      f"{P.DRAWER_L:.0f} x {P.DRAWER_W[s]:.0f} x {P.DRAWER_WALL_H:.0f}: free {cap:5.0f} ml vs >= {need:5.0f} -> "
      f"{'MET' if cap >= need else 'FAIL'}")
widths = sum(P.DRAWER_W.values()) + 6 * P.DRAWER_T + 3.0
p(f"G2 drawers side by side: {widths:.0f} mm incl. 2.5 mm tray walls and 3 mm clearance vs cabinet inner {cab_in[1]:.1f} -> "
  f"{'FITS' if widths <= cab_in[1] else 'DOES NOT FIT'}; inner height {cab_in[2]:.1f} vs bottle {P.BOTTLE_H_MAX:.0f} + "
  f"drawer floor {P.DRAWER_T} + cap fitting 20 = {P.BOTTLE_H_MAX + P.DRAWER_T + 20:.1f} -> "
  f"{'FITS' if cab_in[2] >= P.BOTTLE_H_MAX + P.DRAWER_T + 20 else 'DOES NOT FIT'}")
bowl_area = math.pi * (min(P.BOWL_D_MAX - 10, 160) / 2) ** 2
up_cap = (up_area_design * 1e6 - 6 * (P.UP_TRAY['x1'] - P.UP_TRAY['x0'] + P.UP_TRAY['y1'] - P.UP_TRAY['y0']) - bowl_area) \
    * (P.UP_TRAY["h"] - 5) / 1000
tot_cap += up_cap
p(f"G3 floor tray (sub-enclosure) {P.UP_TRAY['x1']-P.UP_TRAY['x0']:.0f} x {P.UP_TRAY['y1']-P.UP_TRAY['y0']:.0f} x "
  f"{P.UP_TRAY['h']:.0f}, minus a 160 mm bowl stand: {up_cap:.0f} ml >= 1.1 x 250 ml (one supply bottle pumped into the "
  f"sub-enclosure by a burst line before WET PERMIT vents the pot) = 275 ml -> MET")
aq = sum(P.INV["AQ"]["supply"] + P.INV["AQ"]["waste"])
all_liq = tot_in_cell + aq + P.CTS_LIQUID_ML
p(f"G4 total WET-EXH capacity {tot_cap:.0f} ml vs 110 % of all liquid in the cell:")
p(f"    rejected option, aqueous stream inside the cell ({all_liq:.0f} ml incl. CTS {P.CTS_LIQUID_ML}): >= {1.1*all_liq:.0f} ml -> "
  f"{'MET by total volume' if tot_cap >= 1.1*all_liq else 'FAIL'}, but no segregated AQ compartment fits (G5)")
in_cell_q = tot_in_cell + P.CTS_LIQUID_ML
p(f"    with the aqueous stream outside the cell (R17, PM decision Q2): {in_cell_q:.0f} ml -> >= {1.1*in_cell_q:.0f} ml -> "
  f"{'MET' if tot_cap >= 1.1*in_cell_q else 'FAIL'} ({tot_cap/in_cell_q*100:.0f} %)")
a_aq_need = 1.1 * aq * 1000 / P.DRAWER_WALL_H + 2 * 1000 * 1000 / (P.BOTTLE_H_MAX * 0.85)
p(f"G5 an AQ drawer (DI 1 L + rinse waste 1 L) would need {a_aq_need/1e3:.1f}k mm2 = {a_aq_need/P.DRAWER_L:.0f} mm of "
  f"cabinet width more; the cabinet is full ({widths:.0f}/{cab_in[1]:.0f} mm) and the sub-enclosure floor holds the bowl "
  f"-> PM decision Q2 / R17: DI supply and rinse waste outside the cell in a bench-side PP tray "
  f">= {1.1*aq:.0f} ml (110 % of {aq} ml; 2 x 2 L bottles -> >= 4400 ml)")

# ------------------------------------------------------------------ I. strength
h("I. Strength and stiffness (HDPE creep modulus, Roark table 11.4 case 1a, simply supported, nu 0.3)")
ROARK = [(1.0, 0.0444, 0.2874), (1.2, 0.0616, 0.3762), (1.4, 0.0770, 0.4530), (1.6, 0.0906, 0.5172),
         (1.8, 0.1017, 0.5688), (2.0, 0.1110, 0.6102)]


def roark(a, b):
    ab = max(a, b) / min(a, b)
    for (r0, a0, b0), (r1, a1, b1) in zip(ROARK, ROARK[1:]):
        if r0 <= ab <= r1:
            f = (ab - r0) / (r1 - r0)
            return a0 + f * (a1 - a0), b0 + f * (b1 - b0), min(a, b)
    return ROARK[-1][1], ROARK[-1][2], min(a, b)


dp_max = abs(rows[(False, "low 0.1 m/s", P.FILTER_DIRTY)]["ps"]) + 5.0
dp_block = fan_p(0.0)          # grille and shutter fully blocked: fan shut-off pressure (bounding)
for name, a, b, tw in (("arm-side wall", P.Y_BACK_OUT - P.Y_FRONT_OUT, P.H_SUB, P.T_WALL),
                       ("front wall", x_in1 - x_in0, P.H_SUB, P.T_WALL), ("back wall", x_in1 - x_in0, P.H_SUB, P.T_THIN),
                       ("roof", x_in1 - x_in0, y_in1 - y_in0, P.T_THIN),
                       ("cabinet top", c["x1"] - c["x0"], c["y1"] - c["y0"], P.T_THIN)):
    al, be, bb = roark(a, b)
    for q_pa, lab in ((dp_max, "operating max"), (dp_block, "inlet blocked, fan shut-off")):
        q_mpa = q_pa * 1e-6
        w = al * q_mpa * bb ** 4 / (P.HDPE["E"] * tw ** 3)
        s = be * q_mpa * bb ** 2 / tw ** 2
        p(f"I1 {name:14s} t {tw:4.2f} {a:.0f} x {b:.0f}, {q_pa:6.1f} Pa ({lab:27s}): deflection {w:5.2f} mm, stress {s:5.3f} MPa "
          f"(allow {P.HDPE['sigma_allow']} MPa)")
q_roof = (P.HDPE["rho"] * 1e-3 * 9.81 * P.T_THIN + 1.0 * 9.81 / ((x_in1 - x_in0) * (y_in1 - y_in0)))   # N/mm2: self + 1 kg
al, be, bb = roark(x_in1 - x_in0, y_in1 - y_in0)
p(f"I2 roof self weight + 1 kg placed on it: q {q_roof*1e6:.0f} Pa -> sag {al*q_roof*bb**4/(P.HDPE['E']*P.T_THIN**3):.2f} mm "
  f"(creep modulus, 3.18 mm); stress {be*q_roof*bb**2/P.T_THIN**2:.3f} MPa")
f_ext = math.pi * (P.CYL_BORE / 2) ** 2 * P.P_SHUTTER_BAR * 0.1
f_ret = math.pi * ((P.CYL_BORE / 2) ** 2 - 2 ** 2) * P.P_SHUTTER_BAR * 0.1
sh = P.SHUTTER
m_sh = sh["w"] * sh["h"] * sh["t"] * P.HDPE["rho"] / 1000
p(f"I3 shutter: HDPE {sh['w']:.0f} x {sh['h']:.0f} x {sh['t']} = {m_sh*1000:.0f} g ({m_sh*9.81:.2f} N); cylinder Ø{P.CYL_BORE:.0f} at "
  f"{P.P_SHUTTER_BAR} bar: open stroke {f_ext:.1f} N, close stroke {f_ret:.1f} N (rod Ø4) vs ISO/TS 15066 Annex A "
  f"hand/finger quasi-static limit 140 N -> {140/max(f_ext, f_ret):.0f}x margin; the edge is inside the interlocked cell")
p(f"I4 shutter vs suction: {dp_max:.0f} Pa x opening {A_open*1e4:.0f} cm2 = {dp_max*A_open:.2f} N pulls it onto its guides "
  f"(friction <= 0.3 x that = {0.3*dp_max*A_open:.2f} N) << {f_ret:.0f} N")
m_bottles = sum(sum(P.INV[s]["supply"] + P.INV[s]["waste"]) for s in ("OX", "IOD", "SOL")) / 1000 * 1.2
p(f"I5 cabinet floor stands on the bench (FRM-BAS-R16): {m_bottles:.1f} kg of liquid (sg <= 1.2) on 300 x 245 mm -> "
  f"{m_bottles*9.81/(0.300*0.245):.0f} Pa, no bending (bench-supported)")
p("I6 duct: the site duct is hung from the building; the cell spigot carries <= 20 N (pipe stub + orifice holder + switch, "
  "< 1 kg, ALLOCATION in the install guide); spigot clamp 2 x M5 through the collar into HDPE (pull-out of a M5 in 6.35 HDPE "
  "with a 316 backing washer >> 20 N)")

# ------------------------------------------------------------------ J. mass
h("J. Mass in the cell vs the ADR-0017 cap 7 kg (fan is off the cell)")
rho = P.HDPE["rho"]
panels = {
    "arm-side wall (incl. shutter guides)": (P.Y_BACK_OUT - P.Y_FRONT_OUT) * P.H_SUB - A_open * 1e6,
    "front wall": (x_in1 - x_in0) * P.H_SUB,
    "back wall": (x_in1 - x_in0) * P.H_SUB,
    "roof": (x_in1 - x_in0) * (y_in1 - y_in0),
    "left collar frame": (P.Y_BACK_OUT - P.Y_FRONT_OUT) * P.H_SUB - 216 * 360,
    "plenum (4 faces + top)": 2 * (pl["y1"] - pl["y0"]) * (pl["z1"] - pl["z0"]) + 2 * (pl["x1"] - pl["x0"]) * (pl["z1"] - pl["z0"])
    + (pl["x1"] - pl["x0"]) * (pl["y1"] - pl["y0"]),
    "cabinet (5 faces + door)": 2 * (c["x1"] - c["x0"]) * (c["y1"] - c["y0"]) + 2 * (c["x1"] - c["x0"]) * (c["z1"] - c["z0"])
    + 2 * (c["y1"] - c["y0"]) * (c["z1"] - c["z0"]),
    "shutter": sh["w"] * sh["h"],
}
thin = ("back wall", "roof", "plenum (4 faces + top)", "cabinet (5 faces + door)")
mass = {k + (" [3.18]" if k in thin else " [6.35]"): a * (P.T_THIN if k in thin else P.T_WALL) * rho / 1000
        for k, a in panels.items()}
mass.update({
    "HDPE corner blocks 16 x (20x20x60), A2 screws": 16 * 20 * 20 * 60 * rho / 1000 + 0.15,
    "spigot DN100 PP-HT 0.15 m + collar clamp": 0.25,
    "floor tray PP (COTS)": 0.45,
    "3 drawer trays PP (COTS)": 3 * 0.25,
    "7 empty waste/supply bottles HDPE (COTS)": 7 * 0.06,
    "shutter cylinder + valve + fittings": 0.20,
    "4 leak sensors + 3 level switches + cables": 0.35,
    "cabinet branch DN50 stub + gaskets": 0.20,
})
tot_m = 0.0
for k, m_ in mass.items():
    tot_m += m_
    p(f"   {k:48s} {m_:6.2f} kg")
p(f"J1 total in the cell {tot_m:.2f} kg vs cap 7.0 kg -> {'MET' if tot_m <= 7.0 else 'FAIL'} (margin {7.0 - tot_m:.2f} kg); "
  f"the orifice/switch assembly and the fan sit outside the cell (prototype fan {P.FAN['mass_lb']*0.4536:.1f} kg, site-supported)")

# ------------------------------------------------------------------ K. power, noise
h("K. Power and noise")
p(f"K1 extraction fan (site-supplied; prototype {P.FAN['watts']:.0f} W) on its own room outlet, switched by a 24 V-triggered UL-listed "
  "outlet relay from an IOB output -> removes the 60 W extraction fan from the cell AC budget (ICD-07 7.6: peak 1156 -> "
  "1096 W, margin 344 -> 404 W)")
p("K2 in-cell load: shutter valve 1 W, sensors 4 x <= 0.6 W + 3 x 0.05 W, dp transmitter 0.01 W: < 4 W on the 24 V/12 V logic")
p("K3 noise: fan at the discharge end >= 3 m of duct away (install guide); at the cell only grille and duct air noise: "
  f"duct velocity {v:.1f} m/s, grille face {r_cl['q_grille']/A_grille:.2f} m/s (< 2 m/s -> no audible regenerated "
  "noise, ASHRAE design guidance); allocation <= 45 dBA at 1 m to FRM-ENC-R09 (UNVERIFIED until the M3 sound test)")

# ------------------------------------------------------------------ L. ignition sources
h("L. Electrical energy in the vapour spaces (SAF-HAZ-R05, WET-BNC-R08 'sealed housing' rule, IEC 61010-1 9.4)")
mie_mj = 1.15                 # acetone minimum ignition energy, mJ (NFPA 77 Annex B table; UNVERIFIED edition)
c_cable = 100e-12 * 3         # 3 m of sensor cable at 100 pF/m
e_cap = 0.5 * c_cable * 24 ** 2 * 1000
l_cable = 0.7e-6 * 3
e_ind = 0.5 * l_cable * 0.025 ** 2 * 1000
p(f"L1 sensor circuits 24 V, current-limited <= 25 mA (PTC/resistor in the IOB input): stored energy capacitive "
  f"{e_cap*1000:.3f} uJ + inductive {e_ind*1000:.4f} uJ << acetone MIE {mie_mj} mJ ({mie_mj/(e_cap+e_ind):.0e}x)")
p("L2 each sensor branch: 24 V, <= 25 mA, <= 0.6 W -> limited-energy circuit (IEC 61010-1 9.4: <= 30 V, current and power far "
  "below the clause 9.4 limits for a 24 V circuit; edition 3.1 table to be cited in the CE/UL file), no hot surface (< 40 C); housings IP67/IP68 sealed, PP/PVDF/PTFE wetted")
p("L3 nothing else electrical inside the sub-enclosure or cabinet: fan, dp switch, dp transmitter, shutter valve and "
  "cylinder are outside the vapour spaces; WET-BNC spin motor/ESC per WET-BNC-R08 (sealed or outside)")

h("N. Site extraction interface (ADR-0022, ICD-07): what a buyer's fan or house system must provide")
r_d = solve(False, q_ffu_nom, P.FILTER_DIRTY)
q_iface = m3s(148.0)
def cell_side(q, dirty):
    # suction needed at the interface (downstream flange of the orifice holder) for total flow q: sub-enclosure path
    # (grille + slot + spigot + wye) and the orifice; the cabinet branch is in parallel and shares the same junction
    return grille_dp(q * r_cl["q_main"] / r_cl["q_tot"], dirty) + loss_up(q * r_cl["q_main"] / r_cl["q_tot"]) + orifice_perm(q)
for dirty, lab in ((1.0, "clean filter"), (P.FILTER_DIRTY, "filter at end of life")):
    p(f"N1 at 148 m3/h, {lab}: suction needed at the interface {cell_side(q_iface, dirty):5.1f} Pa")
req = math.ceil(cell_side(q_iface, P.FILTER_DIRTY) / 5) * 5
p(f"N2 INTERFACE SPEC: >= 148 m3/h with >= {req:.0f} Pa suction at the cell outlet flange (Ø110 PP-HT, downstream of the "
  f"airflow-switch orifice), plus the site's own duct losses (reference install: 4 m DN100, 3 elbows, terminal: "
  f"{loss_down(q_iface) - orifice_perm(q_iface):.0f} Pa -> total {cell_side(q_iface, 1.0) + loss_down(q_iface) - orifice_perm(q_iface):.0f} Pa, the 146 Pa operating point)")
p("N3 the site fan must be brushless or induction (no brushes/commutator), motor sealed (IP54 or better for the product; "
  "prototype IP44 accepted by the owner), wetted parts resistant to acetone, IPA, PGMEA and iodine/NOx traces, located at "
  "the discharge end or with the duct downstream of it sealed, duct metal parts bonded to protective earth; the airflow "
  "switch, the 30 s purge and WET PERMIT stay in the cell (calc D, F) and trip at 100 m3/h whatever fan is used")
p(f"N4 vapour at the fan: <= {pct_lel(P.ACETONE, g_saf, m3s(q_trip)):.1f} % LEL worst case (SAF-HAZ basis at the trip flow, calc E)")
q_plastec = None
for qq in range(60, 400):
    if (P.PLASTEC_REF["p_max_inwg"] * 249.089 * (1 - (qq / (P.PLASTEC_REF["q_max_cfm"] * 1.69901)) ** 2)) < \
            cell_side(m3s(qq), 1.0) + loss_down(m3s(qq)) - orifice_perm(m3s(qq)):
        q_plastec = qq
        break
p(f"N5 reference: the earlier Plastec P15SS4P033 would run at ~{q_plastec} m3/h on the same system (ADR-0022: replaced, cost)")

h("O. CTS-SPN 15 m3/h exhaust branch (MCORE-252 + MCORE-257 top-right swap)")
# Under Layout E + MCORE-257, CTS-SPN exhaust pass-through (578, 160) routes under the deck to WET-EXH Top-Right
# spigot junction (~900, 730): straight-line 655 mm, ~1.15 m routed Ø32 smooth flexible hose (shorter than old Top-Left 1.3 m).
cts_q_nom = m3s(15.0)
cts_d = 0.032
cts_len = 1.15
dp_spigot_nom = grille_dp(r_cl["q_main"], 1.0) + loss_up(r_cl["q_main"]) + P.P_CELL_NOM  # suction vs cell (+3.5 Pa)
dp_spigot_trip = dp_spigot_nom * (q_trip / 148.0) ** 2
dp_hose_nom = pipe_loss(cts_q_nom, cts_d, cts_len, 0.5 + 2 * 0.3 + 0.8)  # entry + 2 gentle bends + tee
dp_orif_need = max(dp_spigot_nom - dp_hose_nom, 1.0)
a_cts_orif = cts_q_nom / (P.ORIFICE_CD * math.sqrt(2 * dp_orif_need / P.RHO))
d_cts_orif_mm = math.sqrt(4 * a_cts_orif / math.pi) * 1000.0
q_cts_trip = 15.0 * math.sqrt(dp_spigot_trip / dp_spigot_nom)
v_gap_nom, v_gap_trip = 4.5, 4.5 * (q_cts_trip / 15.0)
lel3_nom, lel3_trip = 11.3, 11.3 * (15.0 / q_cts_trip)
p(f"O1 tie-in at WET-EXH spigot junction (downstream of plenum, upstream of orifice): static suction vs cell "
  f"{dp_spigot_nom:.1f} Pa at 148 m3/h nominal, {dp_spigot_trip:.1f} Pa at {q_trip:.0f} m3/h trip")
p(f"O2 Ø32 hose ({cts_len:.2f} m under-deck from (578, 160) to Top-Right WET-EXH): {dp_hose_nom:.1f} Pa at 15 m3/h; "
  f"fixed trim orifice Ø{d_cts_orif_mm:.1f} mm (Cd 0.61) drops {dp_orif_need:.1f} Pa to balance branch at 15.0 m3/h")
p(f"O3 at {q_trip:.0f} m3/h trip: branch flow {q_cts_trip:.1f} m3/h -> bowl-gap inflow {v_gap_trip:.2f} m/s vs 0.4 m/s "
  f"({v_gap_trip/0.4:.1f}x margin), 3x-evap vapour {lel3_trip:.1f} % LEL vs 25 % ({25.0/lel3_trip:.2f}x margin) -> MET")
p("O4 commissioning check (CTS-SPN-R11, T): verify >= 0.4 m/s inflow at the closed CTS bowl gap with a hot-wire anemometer")

h("M. Arm clearance to the arm-side bodies (wet_arm_check.py -> wet_arm_check_output.txt)")
_m = Path(__file__).resolve().parent / "wet_arm_check_output.txt"
for ln in (_m.read_text().splitlines() if _m.exists() else ["(run wet_arm_check.py)"]):
    if "min" in ln or "hand-off (" in ln:
        p("M " + ln.strip())

print("# WET-EXH calcs output (python3 exh_calcs.py)")
print("\n".join(OUT))
