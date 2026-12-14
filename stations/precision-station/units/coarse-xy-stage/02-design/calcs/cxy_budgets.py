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
_INFO = json.loads((HERE.parent / "cad" / "parts.json").read_text())
_INFO_MGN = json.loads((HERE.parent / "cad" / "parts_mgn.json").read_text())
PARTS, STACK = _INFO["parts"], _INFO["stack_mm"]


def _params():
    """Read the few scalars needed from ../cad/stage_params.yaml without a YAML dependency."""
    import re
    t = (HERE.parent / "cad" / "stage_params.yaml").read_text()
    g = lambda k: re.search(rf"^\s*{k}:\s*\[?([0-9.]+)(?:,\s*([0-9.]+))?", t, re.M)
    mm = g("mass_kg")
    return {"stage_mass": (float(mm.group(1)), float(mm.group(2))), "rated": float(g("rated_load_kg").group(1)),
            "c0_kn": float(g("c0_kn").group(1)), "block_kg": float(g("block_mass_kg").group(1)),
            "rail_kg_m": float(g("rail_mass_kg_m").group(1)), "rail_l": float(g("rail_l").group(1))}


SP = _params()


def m(name, parts=None):  # made-part mass in kg from CAD (6061 at 2.70 g/cm3)
    return (parts or PARTS)[name]["mass_g"] / 1000.0


# ---------------------------------------------------------------- R03 load
WAFER = math.pi * 50**2 * 0.525 * 2.329e-3 / 1000   # kg: Ø100 x 0.525 mm Si, 2.329 g/cm3
MAG = 26 * 0.27e-3                                   # kg: 26 magnets, pi*1.5^2*5 mm3 * 7.5 g/cm3 = 0.27 g each
FST = (1.23, 1.433)   # kg PRS-FST incl. its base and top plate: MVP 1.23 / v1.0 worst case 1.433 (PRS-FST design R11, calcs §H)


def load_items(parts, mgn=False):
    """(name, kg_low, kg_high, carriage, source). Carriage X = moves with X (on the X carriage); Y = on the Y carriage."""
    it = [
        ("fine stage PRS-FST (incl. FST-BAS / FST-TOP)", FST[0], FST[1], "X", "PRS-FST design R11 / calcs §H: MVP 1.23 kg, v1.0 1.433 kg (task payload 1.43 kg)"),
        ("vacuum chuck PRS-CHK", 0.09, 0.09, "X", "PRS-CHK-R02 (<= 90 g; CAD 88.7 g)"),
        ("wafer Ø100 x 0.525 mm Si", WAFER, WAFER, "X", "calc: pi*50^2*0.525 mm3 * 2.329 g/cm3"),
        ("top plate Ø140, ICD-08 8.4 (CAD)", m("cxy_top_plate", parts), m("cxy_top_plate", parts), "X", "cad/parts.json"),
        ("X stop dog (CAD)", m("cxy_stop_dog_x", parts), m("cxy_stop_dog_x", parts), "X", "cad/parts.json"),
        ("X encoder holder + 26 magnets", m("cxy_encoder_holder", parts) + MAG, m("cxy_encoder_holder", parts) + MAG, "X", "cad/parts.json + magnets"),
        ("cables + drag-chain share on X carriage", 0.03, 0.06, "X", "UNVERIFIED estimate; weigh at build"),
        ("X stage PBC BE111S-B0601-50 (screw + nut + NEMA 11 [+ carriage])", *SP["stage_mass"], "Y", "UNVERIFIED: PBC publishes no mass we could read; weigh on receipt (R02)"),
        ("cross plate (CAD)", m("cxy_cross_plate", parts), m("cxy_cross_plate", parts), "Y", "cad/parts.json"),
        ("Y encoder holder + magnets", m("cxy_encoder_holder", parts) + MAG, m("cxy_encoder_holder", parts) + MAG, "Y", "cad/parts.json"),
        ("X sensor bracket + board, 2 X stop blocks", m("cxy_sensor_bracket", parts) + 0.005 + 2 * m("cxy_stop_block_x", parts),
         m("cxy_sensor_bracket", parts) + 0.005 + 2 * m("cxy_stop_block_x", parts), "Y", "cad/parts.json; board 5 g UNVERIFIED"),
        ("cables + drag-chain share on Y carriage", 0.03, 0.06, "Y", "UNVERIFIED estimate"),
    ]
    if mgn:
        rail = SP["rail_kg_m"] * SP["rail_l"] / 1000
        blk = 2 * SP["block_kg"] + m("cxy_nut_bracket", parts)
        it += [("MGN: X blocks (2 x MGN9H) + X nut bracket", blk, blk, "X", "HIWIN MG catalogue 26 g/block; cad/parts_mgn.json"),
               ("MGN: X rails (2 x MGN9 100 mm) + 2 riser bars", 2 * rail + 2 * m("cxy_riser_bar", parts), 2 * rail + 2 * m("cxy_riser_bar", parts), "Y", "HIWIN MG catalogue 0.38 kg/m; cad/parts_mgn.json"),
               ("MGN: Y blocks (2 x MGN9H) + Y nut bracket", blk, blk, "Y", "HIWIN MG catalogue; cad/parts_mgn.json")]
    return it


def sums(items):
    xl = sum(i[1] for i in items if i[3] == "X"); xh = sum(i[2] for i in items if i[3] == "X")
    yl = xl + sum(i[1] for i in items if i[3] == "Y"); yh = xh + sum(i[2] for i in items if i[3] == "Y")
    return xl, xh, yl, yh


def load_budget():
    R, lim = SP["rated"], SP["rated"] / 2
    items = load_items(PARTS)
    xl, xh, yl, yh = sums(items)
    r03_l = SP["stage_mass"][0] + FST[0] + 0.09   # "X stage + fine stage + chuck" as worded in R01-R10 v1.0
    r03_h = SP["stage_mass"][1] + FST[1] + 0.09
    lines = ["## 1. Moving load (PRS-CXY-R03)", "",
             f"R03 (plan.md v1.2): moving load on each carriage ≤ 50 % of the rated stage load; stages rated ≥ {R} kg "
             f"(PBC BE111S-B0601-50, owner decision 21, rating to be confirmed on the PBC call), so **≤ {lim:.2f} kg** (calc D8).", "",
             "### 1.1 Integral guide (what ORD-002 assumes)", "",
             "| item | kg (low) | kg (high) | carried by | source |", "|---|---|---|---|---|"]
    lines += [f"| {n} | {a:.3f} | {b:.3f} | {w} carriage | {s} |" for n, a, b, w, s in items]
    ok = lambda v: "PASS" if v <= lim else "FAIL"
    lines += ["",
              f"* **X carriage: {xl:.2f}–{xh:.2f} kg** → {100*xl/R:.0f}–{100*xh/R:.0f} % of {R} kg → {ok(xh)} at the high end.",
              f"* **Y carriage: {yl:.2f}–{yh:.2f} kg** → {100*yl/R:.0f}–{100*yh/R:.0f} % of {R} kg → "
              f"low end {ok(yl)}, high end {ok(yh)} (limit {lim:.2f} kg, {'margin' if yh <= lim else 'over by'} {abs(lim - yh)*1000:.0f} g).",
              f"* The new Ø140 top plate weighs {m('cxy_top_plate')*1000:.0f} g (PR #8 84 × 100 plate: 138 g): the flat on −X and the 3 mm "
              "underside lightening ring keep it level with the old plate, so the top plate is not what decides R03.",
              f"* The Y high end is set by the PRS-FST v1.0 worst case ({FST[1]} kg) and the unweighed PBC stage ({SP['stage_mass'][1]} kg). "
              f"With the MVP fine stage ({FST[0]} kg) and the low stage mass the Y carriage is {yl:.2f} kg.",
              f"* **Verdict.** M1 build (MVP fine stage {FST[0]} kg) with the stage at its {SP['stage_mass'][1]} kg high estimate: "
              f"Y = {yh - (FST[1] - FST[0]):.2f} kg → {ok(yh - (FST[1] - FST[0]))}. v1.0 metal fine stage ({FST[1]} kg): R03 is met only if the PBC stage "
              f"weighs ≤ {SP['stage_mass'][1] - (yh - lim):.3f} kg (weighed on receipt, R02); otherwise the v1.0 options are the MGN add-on (1.2, rule met "
              "on the rail rating) or {(yh - lim)*1000:.0f} g off the v1.0 FST-BAS (PRS-FST). Not waived.",
              f"* Earlier wording of R03 (X stage + fine stage + chuck ≤ 2.0 kg): {r03_l:.2f}–{r03_h:.2f} kg.",
              f"* Moment on the Y carriage: payload moves ±26.5 mm → M ≤ {xh*9.81*0.0265:.2f} N·m (pitch/roll); "
              "PBC moment rating to be asked on the call (MCORE-83).", ""]
    pm = _INFO_MGN["parts"]
    im = load_items(pm, mgn=True)
    mxl, mxh, myl, myh = sums(im)
    c0 = 2 * SP["c0_kn"] * 1000 / 9.81
    lines += ["### 1.2 MGN rail add-on option (if the BE111S has no guide)", "",
              "| item | kg (low) | kg (high) | carried by | source |", "|---|---|---|---|---|"]
    lines += [f"| {n} | {a:.3f} | {b:.3f} | {w} carriage | {s} |" for n, a, b, w, s in im if n.startswith("MGN") or "plate" in n]
    lines += ["",
              f"* X carriage {mxl:.2f}–{mxh:.2f} kg, **Y carriage {myl:.2f}–{myh:.2f} kg** (all other lines as in 1.1, cad/parts_mgn.json).",
              f"* The guide is then 2 × MGN9H per axis: static rating 2 × {SP['c0_kn']} kN = {c0:.0f} kg-force (HIWIN MG catalogue, "
              f"UNVERIFIED for the rail bought) → load ratio {100*myh/c0:.1f} %: the 50 % rule is met by a wide margin; the "
              "actuator then only pushes (thrust, section 2) and carries no weight.", ""]
    return lines, yh


# ---------------------------------------------------------------- R06 motion
LEAD = 1.0e-3            # m/rev; listing options 1/2/4 mm (design.md 2.1); 1 mm recommended (Q3)
T_HOLD = 0.07            # N·m NEMA 11 28 x 32 holding torque at rated current: UNVERIFIED (generic NEMA 11 listings 0.06-0.10; PBC curve not read)
I_FRAC = 0.6             # PBC motor rated 1.00 A (PBC listing); ELC-MCB-R03 drives NEMA 11 at <= 0.6 A -> torque ~ 0.6 x rated
T_SPEED_FRAC = 0.5       # torque left at 600 rpm on 12-15 V drive: UNVERIFIED (motor curve not published)
ETA = {"ballscrew 0601": 0.90}   # efficiency: ballscrew 0.9 (THK/HIWIN catalogue range 0.9-0.95), Tr6x1 ~0.3-0.4 (friction 0.15-0.2, lead angle 3 deg)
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
        f_av = 2 * math.pi * eta * T_HOLD * I_FRAC * T_SPEED_FRAC / LEAD
        f_req = m_y * A + F_FRIC
        lines.append(f"* {k} (η = {eta}), motor at {I_FRAC:.1f} A of its 1.0 A rating (ELC-MCB-R03): available thrust ≈ {f_av:.0f} N vs. required {f_req:.1f} N "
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
              "* T6 lead-screw stages are excluded (owner decision 21); the ballscrew 0601 has no stick-slip of a sliding nut. "
              "Closed loop on the linear encoder removes the nut backlash from the position.",
              f"* Deceleration load on the fine stage: 0.25 kg × {A} m/s² = {0.25*A:.3f} N → ≤ 0.25 µm deflection at "
              "PRS-FST-R05 stiffness (0.2 µm per 100 mN); FST sway does not limit settle.", ""]
    return lines


# ---------------------------------------------------------------- R04 / R05 / R08
Z_WAFER = 240.0   # mm: H_w, wafer surface above the granite (ICD-08 8.2: seat 227.4 + chuck 12.6); seat z 70.0 is a placeholder until the PBC stage is measured
Z_STRIP_Y = STACK["cross_plate_bottom"] - 10
Z_STRIP_X = STACK["top_plate_bottom"] - 10
NONREP_ANG = 5e-6      # rad, non-repeatable pitch/yaw = 10 % of the R02 50 urad limit: UNVERIFIED, measured in R02/R04 tests
NONREP_RUN = 1.0       # um, non-repeatable carriage runout (vertical and lateral): UNVERIFIED
GAP_SENS, LAT_SENS = 0.29, 0.16   # um error per um of gap / lateral change, calcs/encoder_field_results.md section 2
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
        ("LUT interpolation, 0.1 mm step", 0.084, "encoder_field_results.md section 5 (0.168 µm p-p at the 0.95 mm gap)"),
        ("scale alignment (cosine, ≤ 0.5 mrad after vision alignment)", 50e3 * (0.5e-3) ** 2 / 2, "50 mm × θ²/2"),
        ("thermal, 6061 strip vs. calibration temperature, ±0.5 °C", 23.6e-6 * 50e3 * 0.5, "CTE 23.6 µm/m/°C (ASM 6061-T6) × 50 mm × 0.5 °C (SYS-013)"),
        ("cross-axis coupling (Y error vs. X position, roll/yaw under moving load)", 1.0, "UNVERIFIED; checked by the 2D grid test, then 2D LUT if needed"),
        ("repeatability (R04 budget above)", r04, "RSS of section 3.1"),
    ]
    r05 = rss([v for _, v, _ in acc])
    lines = ["## 3. Error budgets", "",
             f"Abbe offsets: wafer plane H_w = {Z_WAFER:.0f} mm above the granite (ICD-08 8.2), Y strip at "
             f"{Z_STRIP_Y:.0f} mm, X strip at {Z_STRIP_X:.0f} mm → vertical offsets {abbe_y:.0f} / {abbe_x:.0f} mm. "
             f"The **repeatable** part of pitch/yaw (up to 50 µrad × {abbe_y:.0f} mm = {0.05*abbe_y:.1f} µm) is removed because the glass-scale "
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
