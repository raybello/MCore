#!/usr/bin/env python3
"""PRS-CXY load, motion and error budgets (R03, R04, R05, R06, R08).

    python3 cxy_budgets.py      # reads ../cad/parts.json, writes cxy_budgets_results.md

Every input carries its source. Values marked UNVERIFIED are estimates; the line says what verifies them.
Pure Python (no dependencies) so it runs in CI or anywhere.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = json.loads((HERE.parent / "cad" / "parts.json").read_text())["parts"]
STACK = json.loads((HERE.parent / "cad" / "parts.json").read_text())["stack_mm"]


def m(name):  # made-part mass in kg from CAD (6061 at 2.70 g/cm3)
    return PARTS[name]["mass_g"] / 1000.0


# ---------------------------------------------------------------- R03 load
WAFER = math.pi * 50**2 * 0.525 * 2.329e-3 / 1000   # kg: Ø100 x 0.525 mm Si, 2.329 g/cm3
LOAD_ITEMS = [
    # (name, kg_low, kg_high, moves_with, source)
    ("fine stage PRS-FST (3 x NEMA 17 <= 38 mm + PETG parts + PCB)", 0.95, 1.25, "X", "UNVERIFIED estimate: 3 x 0.22-0.28 kg NEMA17 (34-40 mm body, upstream BOM 'body <= 38 mm') + ~0.3 kg parts; PRS-FST to weigh"),
    ("vacuum chuck PRS-CHK", 0.09, 0.09, "X", "PRS-CHK-R02 (<= 90 g)"),
    ("wafer Ø100 x 0.525 mm Si", WAFER, WAFER, "X", "calc: pi*50^2*0.525 mm3 * 2.329 g/cm3"),
    ("top plate (CAD)", m("cxy_top_plate"), m("cxy_top_plate"), "X", "cad/parts.json"),
    ("X encoder holder + 26 magnets", m("cxy_encoder_holder") + 26 * 0.27e-3, m("cxy_encoder_holder") + 26 * 0.27e-3, "X", "cad/parts.json; magnet pi*1.5^2*5 mm3 * 7.5 g/cm3 = 0.27 g"),
    ("cables + drag-chain share on X carriage", 0.03, 0.06, "X", "UNVERIFIED estimate; weigh at build"),
    ("X stage (body + rail + screw + NEMA 11)", 0.35, 0.50, "Y", "UNVERIFIED: no listing gives mass; weigh on receipt (R02)"),
    ("cross plate (CAD)", m("cxy_cross_plate"), m("cxy_cross_plate"), "Y", "cad/parts.json"),
    ("Y encoder holder + magnets", m("cxy_encoder_holder") + 26 * 0.27e-3, m("cxy_encoder_holder") + 26 * 0.27e-3, "Y", "cad/parts.json"),
    ("X sensor bracket + board, 2 X stop blocks", m("cxy_sensor_bracket") + 0.005 + 2 * m("cxy_stop_block_x"), m("cxy_sensor_bracket") + 0.005 + 2 * m("cxy_stop_block_x"), "Y", "cad/parts.json; board 5 g UNVERIFIED"),
    ("cables + drag-chain share on Y carriage", 0.03, 0.06, "Y", "UNVERIFIED estimate"),
]
RATED = (2.5, 3.0)   # kg horizontal, generic listings (design.md 2.1): 2.5 kg (Amazon listings), 3 kg (vxb.com)


def load_budget():
    xl = sum(i[1] for i in LOAD_ITEMS if i[3] == "X"); xh = sum(i[2] for i in LOAD_ITEMS if i[3] == "X")
    yl = xl + sum(i[1] for i in LOAD_ITEMS if i[3] == "Y"); yh = xh + sum(i[2] for i in LOAD_ITEMS if i[3] == "Y")
    r03_l = 0.35 + 1.04 + 0.10   # "X stage + fine stage + chuck" as worded in R03, low
    r03_h = 0.50 + 1.34 + 0.10
    lines = ["## 1. Moving load (PRS-CXY-R03)", "",
             "| item | kg (low) | kg (high) | carried by | source |", "|---|---|---|---|---|"]
    lines += [f"| {n} | {a:.3f} | {b:.3f} | {w} carriage | {s} |" for n, a, b, w, s in LOAD_ITEMS]
    lines += ["",
              f"* **X stage moving load: {xl:.2f}–{xh:.2f} kg** → {100*xl/RATED[1]:.0f}–{100*xh/RATED[0]:.0f} % of a 2.5–3 kg rating.",
              f"* **Y stage moving load: {yl:.2f}–{yh:.2f} kg** → {100*yl/RATED[1]:.0f}–{100*yh/RATED[0]:.0f} % of a 2.5–3 kg rating.",
              f"* R03 as worded (X stage + fine stage + chuck): about {r03_l:.2f}–{r03_h:.2f} kg → meets ≤ 2.0 kg.",
              f"* **R03 50 % rule: NOT met with a 2.5–3 kg stage** (Y axis {100*yl/RATED[1]:.0f}–{100*yh/RATED[0]:.0f} %). "
              f"Meeting it needs a stage rated ≥ {2*yh:.1f} kg. Raised as Q2 (requirements.md); not waived here.",
              f"* Moment on the Y carriage: X stage centre of mass sits on the carriage centre, the payload moves ±26.5 mm "
              f"→ M ≤ {xh*9.81*0.0265:.2f} N·m (pitch/roll). No moment rating is published for the generic carriage "
              "(UNVERIFIED); MGN9H, the closest catalogue block, is rated in the N·m range (HIWIN MG catalogue) — check on receipt "
              "with the R02 pitch/yaw measurement under load.", ""]
    return lines, yh


# ---------------------------------------------------------------- R06 motion
LEAD = 1.0e-3            # m/rev; listing options 1/2/4 mm (design.md 2.1); 1 mm recommended (Q3)
T_HOLD = 0.07            # N·m NEMA 11 holding torque (vxb.com listing "0.07 Nm")
T_SPEED_FRAC = 0.5       # torque left at 600 rpm on 12-15 V drive: UNVERIFIED (motor curve not published)
ETA = {"ballscrew": 0.90, "T6 lead screw": 0.35}   # efficiency: ballscrew 0.9 (THK/HIWIN catalogue range 0.9-0.95), Tr6x1 ~0.3-0.4 (friction 0.15-0.2, lead angle 3 deg)
F_FRIC = 5.0             # N preload + seal friction of a miniature stage: UNVERIFIED, measure on receipt (spring scale)
V = 10e-3                # m/s (R06)
A = 0.5                  # m/s^2 planned acceleration (reaches 10 mm/s in 20 ms)
K_SCREW_E = 200e9        # Pa steel
D_ROOT = 4.8e-3          # m root diameter of a 6 mm screw: UNVERIFIED (catalogue 0601: ~4.8-5.2 mm)
L_SCREW = 0.06           # m bearing -> nut at mid travel
K_NUT_BRG = (4e6, 12e6)  # N/m nut + support bearing axial stiffness of a miniature stage: UNVERIFIED


def motion_budget(m_y):
    rev_s = V / LEAD
    lines = ["## 2. Speed, thrust and settle (PRS-CXY-R06)", "",
             f"* 10 mm/s with a {LEAD*1e3:.0f} mm lead = {rev_s:.0f} rev/s = {rev_s*60:.0f} rpm; "
             f"motor electrical frequency {rev_s*50:.0f} Hz (50 pole pairs, hw_config.h upstream) — far below the 30 kHz servo rate."]
    for k, eta in ETA.items():
        f_av = 2 * math.pi * eta * T_HOLD * T_SPEED_FRAC / LEAD
        f_req = m_y * A + F_FRIC
        lines.append(f"* {k} (η = {eta}): available thrust ≈ {f_av:.0f} N vs. required {f_req:.1f} N "
                     f"({m_y:.2f} kg × {A} m/s² + {F_FRIC:.0f} N friction) → margin ×{f_av/f_req:.0f}.")
    k_screw = K_SCREW_E * math.pi * (D_ROOT / 2) ** 2 / L_SCREW
    fs = []
    for k_nb in K_NUT_BRG:
        k = 1 / (1 / k_screw + 1 / k_nb)
        fs.append(math.sqrt(k / m_y) / (2 * math.pi))
    bw = min(fs) / 5
    tau = 1 / (2 * math.pi * bw)
    t_settle = 5 * tau + 4 / min(fs)
    lines += [f"* Axial stiffness: screw E·A/L = {k_screw/1e6:.0f} N/µm in series with nut + bearing "
              f"{K_NUT_BRG[0]/1e6:.0f}–{K_NUT_BRG[1]/1e6:.0f} N/µm (UNVERIFIED) → first axial mode "
              f"{min(fs):.0f}–{max(fs):.0f} Hz with {m_y:.2f} kg.",
              f"* Position-loop bandwidth ≤ 1/5 of that mode: {bw:.0f} Hz → τ = {tau*1e3:.1f} ms. Settle to ±2 µm "
              f"≈ 5τ + 4 mode periods = **{t_settle*1e3:.0f} ms** vs. 300 ms required (margin ×{0.3/t_settle:.0f}).",
              "* Lead screw (if the T6 variant is delivered, Q3): stick-slip and 20–50 µm backlash (UNVERIFIED) make the "
              "last micrometres limit-cycle; mitigation = always finish moves in the same direction (+X/+Y approach), "
              "which FW-MOT implements as a 50 µm overshoot-and-return.",
              f"* Deceleration load on the fine stage: 0.25 kg × {A} m/s² = {0.25*A:.3f} N → ≤ 0.25 µm deflection at "
              "PRS-FST-R05 stiffness (0.2 µm per 100 mN); FST sway does not limit settle.", ""]
    return lines


# ---------------------------------------------------------------- R04 / R05 / R08
Z_WAFER = STACK["fst_seat"] + 110   # mm: FST height + chuck + wafer ~110 mm above its seat: UNVERIFIED (PRS-FST CAD)
Z_STRIP_Y = STACK["cross_plate_bottom"] - 10
Z_STRIP_X = STACK["top_plate_bottom"] - 10
NONREP_ANG = 5e-6      # rad, non-repeatable pitch/yaw = 10 % of the R02 50 urad limit: UNVERIFIED, measured in R02/R04 tests
NONREP_RUN = 1.0       # um, non-repeatable carriage runout (vertical and lateral): UNVERIFIED
GAP_SENS, LAT_SENS = 0.29, 0.17   # um error per um of gap / lateral change, calcs/encoder_field_results.md section 2
PERIOD_NM = 6e6
NOISE = PERIOD_NM * 0.0015 / 360 / 1000   # um rms (MT6835 TN)
HYST = PERIOD_NM * 0.011 / 360 / 1000     # um (MT6835 Hyst typ)


def rss(xs):
    return math.sqrt(sum(x * x for x in xs))


def error_budget():
    abbe_y = (Z_WAFER - Z_STRIP_Y)
    abbe_x = (Z_WAFER - Z_STRIP_X)
    rep = [
        ("encoder noise, 3σ", 3 * NOISE, "MT6835 TN 0.0015° rms over 6 mm"),
        ("encoder hysteresis (bidirectional)", HYST, "MT6835 Hyst 0.011° typ"),
        ("servo in-position window", 0.5, "FW-MOT setting (UNVERIFIED achievable; measured in R04 test)"),
        ("gap change from non-repeatable runout", GAP_SENS * NONREP_RUN, f"{GAP_SENS} µm/µm × {NONREP_RUN} µm"),
        ("lateral change from non-repeatable runout", LAT_SENS * NONREP_RUN, f"{LAT_SENS} µm/µm × {NONREP_RUN} µm"),
        ("Abbe, vertical (worst axis Y)", NONREP_ANG * abbe_y * 1000, f"{NONREP_ANG*1e6:.0f} µrad × {abbe_y:.0f} mm"),
        ("Abbe, lateral", NONREP_ANG * 29 * 1000, f"{NONREP_ANG*1e6:.0f} µrad × 29 mm strip offset"),
        ("thermal drift during the 100-move test (~10 min)", 0.5, "SYS-013 ≤ 1 µm / 10 min, half allotted"),
    ]
    r04 = rss([v for _, v, _ in rep])
    acc = [
        ("glass stage micrometer uncertainty", 1.0, "purchase spec ≤ ±1 µm with certificate (Q5) — UNVERIFIED until bought"),
        ("graduation-line finding (3σ)", 0.06, "PRS-OPT-R07 ≤ 20 nm rms"),
        ("LUT interpolation, 0.1 mm step", 0.12, "encoder_field_results.md section 5 (0.24 µm p-p)"),
        ("scale alignment (cosine, ≤ 0.5 mrad after vision alignment)", 50e3 * (0.5e-3) ** 2 / 2, "50 mm × θ²/2"),
        ("thermal, 6061 strip vs. calibration temperature, ±0.5 °C", 23.6e-6 * 50e3 * 0.5, "CTE 23.6 µm/m/°C (ASM 6061-T6) × 50 mm × 0.5 °C (SYS-013)"),
        ("cross-axis coupling (Y error vs. X position, roll/yaw under moving load)", 1.0, "UNVERIFIED; checked by the 2D grid test, then 2D LUT if needed"),
        ("repeatability (R04 budget above)", r04, "RSS of section 3.1"),
    ]
    r05 = rss([v for _, v, _ in acc])
    lines = ["## 3. Error budgets", "",
             f"Abbe offsets: wafer plane ≈ {Z_WAFER:.0f} mm above the granite (FST height UNVERIFIED), Y strip at "
             f"{Z_STRIP_Y:.0f} mm, X strip at {Z_STRIP_X:.0f} mm → vertical offsets {abbe_y:.0f} / {abbe_x:.0f} mm. "
             "The **repeatable** part of pitch/yaw (up to 50 µrad × 158 mm = 7.9 µm) is removed because the glass-scale "
             "calibration is done at the wafer plane through the microscope; only the non-repeatable part enters below.", "",
             "### 3.1 Bidirectional repeatability (PRS-CXY-R04, ≤ 5 µm 3σ)", "", "| contribution | µm | basis |", "|---|---|---|"]
    lines += [f"| {n} | {v:.2f} | {s} |" for n, v, s in rep]
    lines += [f"| **RSS** | **{r04:.2f}** | margin ×{5/r04:.1f} to 5 µm |", "",
              "Backlash does not appear: the loop is closed on the linear encoder, not on the motor.", "",
              "### 3.2 Accuracy after calibration (PRS-CXY-R05, ≤ ±3 µm over 50 mm)", "", "| contribution | ± µm | basis |", "|---|---|---|"]
    lines += [f"| {n} | {v:.2f} | {s} |" for n, v, s in acc]
    lines += [f"| **RSS** | **{r05:.2f}** | margin {3 - r05:.2f} µm to ±3 µm |", "",
              "### 3.3 Home repeatability (PRS-CXY-R08, ≤ 2 µm)", "",
              "Homing drives to the hard stop at low current (upstream HOMING_CURRENT = 0.15), backs off 0.5 mm and takes the "
              "encoder angle. The stop only has to select the right 6 mm period: it must repeat within ±3 mm (half a "
              "period); the design allots ±1.5 mm, met ×150 over by a screw stop repeating to ~10 µm (UNVERIFIED). The home position is then "
              f"the encoder reading itself: repeatability ≈ 3σ noise + hysteresis = {3*NOISE + HYST:.2f} µm ≪ 2 µm. "
              "Because each 6 mm period is identified, the LUT is absolute over the travel after homing.", ""]
    return lines


def main():
    out = ["# PRS-CXY budgets (generated by cxy_budgets.py)", ""]
    lb, yh = load_budget()
    out += lb
    out += motion_budget(yh)
    out += error_budget()
    text = "\n".join(out)
    (HERE / "cxy_budgets_results.md").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
