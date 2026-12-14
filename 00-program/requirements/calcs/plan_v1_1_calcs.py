"""plan.md v1.1 calculations (PGM-REQ, MCORE-61).

Every number that plan.md v1.1 changed or added and that is not a datasheet value or an owner
decision is computed here.  Inputs cite their source: a plan.md requirement, an S01 PR calc
(PR #1 = 00-program/decisions/calcs/pgm_rsk_calcs.py, PR #4 = SAF-HAZ 02-design/calcs/safety_calcs.py,
PR #5 = PRS-OPT design.md, PR #7 = PRS-MFR design.md, PR #8 = PRS-CXY design.md,
PR #10 = PRS-FST design.md) or a datasheet.

Run:  python3 plan_v1_1_calcs.py > plan_v1_1_calcs.out.txt
"""
import math


def h(t):
    print(f"\n## {t}")


def row(label, value, unit="", note=""):
    print(f"  {label:<58} {value:>10} {unit:<6} {note}")


# ------------------------------------------------------------------------------------------
h("D1 Placement field position (SYS-003, plan 1.3; same as PR #1 C2)")
field = 50.0                 # patterning field, centred (SYS-003)
nozzle_offset = 22.0         # plan 6.1 tool geometry, PRS-T4N-R07
stage = 50.0                 # coarse travel (PRS-CXY-R01)
pat = (-field / 2, field / 2)
# wafer points the stage (±25 mm) can bring under a nozzle that sits +22 mm from the optical axis
reach = (nozzle_offset - stage / 2, nozzle_offset + stage / 2)
lo, hi = max(pat[0], reach[0]), min(pat[1], reach[1])
row("patterning field along the offset axis", f"[{pat[0]:.0f}, {pat[1]:.0f}]", "mm")
row("wafer points the nozzle can reach along the offset axis", f"[{reach[0]:.0f}, {reach[1]:.0f}]", "mm")
row("placement field = intersection", f"{hi - lo:.0f} x {field:.0f}", "mm", f"centre {(lo + hi) / 2:+.0f} mm from wafer centre, toward the nozzle")

# ------------------------------------------------------------------------------------------
h("D2 Power-trace width rule (SW-CAM-R01/R03; PR #1 C6)")
rho = 3.0e-8                 # Ω·m, thin-film Au upper bound (PR #1 C6; bulk 2.44e-8)
t = 200e-9                   # Au thickness, owner decision 2 (section 14)
rs = rho / t
L = 20e-3                    # TV-1 power run length, one way (PR #1 C6)
I = 20e-3                    # TV-1 load current (PR #1 C6, UNVERIFIED until TV-1 design)
V = 5.0                      # TV-1 supply
row("Au sheet resistance (ρ = 3.0e-8 Ω·m, 200 nm)", f"{rs:.3f}", "Ω/sq")
for w_um in (200, 300, 500):
    r = rs * L / (w_um * 1e-6)
    drop = 2 * r * I / V * 100
    row(f"supply + return, {w_um} µm x 20 mm each, 20 mA", f"{drop:.1f}", "%", "of 5 V; SW-CAM-R03 limit 5 %")
w_min = 2 * rs * L * I / (0.05 * V) * 1e6
row("minimum width for ≤ 5 % drop over 2 x 20 mm at 20 mA", f"{w_min:.0f}", "µm", "→ rule: power ≥ 500 µm and R03 check")

# ------------------------------------------------------------------------------------------
h("D3 Power budget vs SYS-018 1.5 kW (owner decision 2026-12-13; PR #1 C8; compressor off the cell, ADR-0017)")
rails = {"24 V motion + arm": 600, "24 V heaters": 500, "12 V fans/valves": 100, "5 V logic": 50}
dc = sum(rails.values())
eff = 0.90                   # ASSUMPTION, DIN-rail PSU at full load (PR #1 C8)
row("v1.0 rail sum (heater rail 480 W)", "1230", "W", "1230/0.9 = 1367 W AC > 1.2 kW (PR #1 C8)")
row("v1.1 rail sum (heater rail 500 W = 2 x 250 W hotplates)", f"{dc}", "W")
row("AC input if every rail at nameplate", f"{dc / eff:.0f}", "W", "≤ 1500 W")
ac_v11 = {"PC": 30, "vacuum pump": 150, "compressor": 300, "extraction fan": 60, "FFU": 60}  # PR #1 C8 ASSUMPTION
# v1.2: compressor off the cell (owner decision 34, ADR-0017, ICD-07 7.1): site air at 5.0 bar(g); no compressor load.
ac = {k: v for k, v in ac_v11.items() if k != "compressor"}
peak_dc = 500 + 150 + 60 + 40 + 20  # heaters, arm moving, stages, fans/valves, logic (PR #1 C8)
peak_v11 = peak_dc / eff + sum(ac_v11.values())
peak = peak_dc / eff + sum(ac.values())
row("v1.1 plausible peak, compressor 300 W on the cell", f"{peak_v11:.0f}", "W", f"margin {1500 - peak_v11:.0f} W (v1.1 record)")
row("  of which DC loads / 0.9", f"{peak_dc / eff:.0f}", "W", f"{peak_dc} W DC: heaters 500, arm 150, stages 60, fans/valves 40, logic 20")
row("  of which AC loads without the compressor", f"{sum(ac.values())}", "W", " + ".join(f"{k} {v}" for k, v in ac.items()))
row("plausible simultaneous peak, compressor off (ADR-0017)", f"{peak:.0f}", "W",
    f"margin {1500 - peak:.0f} W ({(1500 - peak) / 1500 * 100:.0f} %) to 1.5 kW")
row("  same peak vs the 1.44 kW mean-draw limit (R06)", f"{peak:.0f}", "W", f"{1440 - peak:.0f} W below even as a mean")
row("all rails at nameplate + all AC loads (no compressor)", f"{dc / eff + sum(ac.values()):.0f}", "W",
    f"> 1.5 kW by {dc / eff + sum(ac.values()) - 1500:.0f} W: ELC-PWR-R06 load management still needed")
pf = 0.95                    # ASSUMPTION, active-PFC PSUs
for v in (100, 120, 230):
    row(f"line current at 1.5 kW, {v} VAC, PF {pf}", f"{1500 / v / pf:.1f}", "A")
row("IEC C14 inlet rating (IEC 60320)", "10", "A", "too small at 100-120 VAC → C20 (16 A)")
row("US 15 A branch, 80 % continuous (NEC 210.19)", f"{0.8 * 15 * 120:.0f}", "W", "continuous mean must stay below this")

# ------------------------------------------------------------------------------------------
h("D4 Isolation accuracy 10 % at 1 GΩ (SYS-009, owner decision; PR #1 C7, PR #3 G-06)")
i_meas = 10.0 / 1e9
row("current through 1 GΩ at 10 V", f"{i_meas * 1e9:.0f}", "nA")
for leak in (1.0, 0.5):
    row(f"error from {leak} nA switch leakage", f"{leak / (i_meas * 1e9) * 100:.0f}", "%")
row("allocation: leakage ≤ 0.5 nA (5 %) + ADC/range/ref ≤ 5 %", "10", "%", "→ ELC-TMB-R03 ≤ 0.5 nA")

# ------------------------------------------------------------------------------------------
h("D5 Acetone vapour and interlocked extraction (PR #1 C10 vs PR #4 §3)")
rho_ac, M_ac, Vm, LEL = 0.784, 58.08, 24.47, 0.025   # g/ml, g/mol, L/mol at 25 °C, NIOSH LEL
vap = 5.0 * rho_ac / M_ac * Vm
for zone_h in (0.4, 0.6):
    vol = 0.33 * 0.30 * zone_h * 1000     # L, WET zone 330 x 300 mm footprint (plan 3.1)
    row(f"5 ml puddle in a CLOSED zone 330x300x{zone_h * 1000:.0f} mm", f"{vap / vol * 100:.1f}", "% v/v", f"= {vap / vol / LEL * 100:.0f} % LEL")
q = 120 / 3600                            # m³/s, WET-EXH-R02
row("5 ml in 60 s into 120 m³/h (PR #1 C10: 0.08 % v/v)", f"{vap / 1000 / 60 / q / LEL * 100:.1f}", "% LEL", "PR #4: 3.3 % LEL (same case)")
row("worst evaporation, 3x pool rate (PR #4 §3)", "18.6", "% LEL", "≤ 25 % LEL → WET-EXH-R06")
row("250 ml acetone spilled, extraction failed, whole cell (PR #4 §3)", "8.7", "% v/v", "flammable → interlock, not dilution")
zone = 0.33 * 0.30 * 0.6
n_changes = 5
row(f"purge time for {n_changes} zone volumes at 120 m³/h (0.6 m zone)", f"{n_changes * zone / q:.0f}", "s", "→ purge ≥ 30 s before motor/heater re-enable")
print("  Settled: PR #1 and PR #4 agree within 0.1 % LEL for the normal case; PR #1 shows a closed zone exceeds")
print("  LEL from one puddle, PR #4 shows the spill case.  Rule: solvent only with airflow proven in the")
print("  hardware WET PERMIT chain, no ignition source in the vapour space, purge before re-enable.")

# ------------------------------------------------------------------------------------------
h("D6 PRS stack heights above the granite top (ICD-08)")
z_base_top = 10.0            # PR #8: CXY base plate top (10 mm plate on granite)
z_fst_if = 70.0              # PR #8: fine-stage interface plane (stage height 22 mm UNVERIFIED)
fst_if_to_seat = 157.4       # PR #10: FST-BAS underside to FST-TOP seat plane, neutral
z_seat = z_fst_if + fst_if_to_seat
chuck = 12.6                 # ALLOCATION to PRS-CHK: seat plane to wafer top (balls protrude 3.5 mm)
H_w = z_seat + chuck
row("CXY base plate top", f"{z_base_top:.1f}", "mm", "PR #8")
row("fine-stage interface plane", f"{z_fst_if:.1f}", "mm", "PR #8 (placeholder stage height)")
row("chuck seat plane (fine stage neutral)", f"{z_seat:.1f}", "mm", "PR #8 + PR #10 157.4; owner: 'about 220 mm'")
row("wafer surface H_w (chuck allocation 12.6 mm)", f"{H_w:.1f}", "mm", "fine-stage Z work zone ±6 mm")
row("objective front (WD 34.0)", f"{H_w + 34:.1f}", "mm", "PR #5")
row("microscope mount face, bottom / top", f"{H_w + 55:.0f} / {H_w + 175:.0f}", "mm", "PR #5: H_w+55 … H_w+175")
row("camera top (+30 mm cable bend)", f"{H_w + 346.2:.0f} (+30)", "mm", "PR #5")
row("bridge underside ≥ H_w + 30 (paddle passes below H_w + 25, PR #5)", f"{H_w + 30:.0f}", "mm")
tol = 6.0                    # ALLOCATION: unverified stage heights (PR #8) + chuck (PRS-CHK)
row("same, over H_w ± 6 mm", f"{H_w + 30 - tol:.0f}–{H_w + 30 + tol:.0f}", "mm", "→ PRS-MFR-R03 adjustable 260–310 mm (50 mm span as in v1.0)")
row("v1.0 clear height 90–140 mm: shortfall at H_w", f"{H_w + 30 - 140:.0f}", "mm", "bridge raised by 170 mm (both ends of the range)")

h("D7 Consequences of the taller bridge")
col_extra = 170.0            # mm added per column (90–140 → 260–310)
m_col = 25.4 * 101.6 * col_extra * 2.70e-3 / 1000   # kg, 1 x 4 in 6061 bar (PR #7 MFR-101)
row("added mass, 2 columns x 170 mm of 1x4 in 6061", f"{2 * m_col:.2f}", "kg", "PRS-MFR 24.30 kg (PR #7) + this")
row("PRS-MFR mass with taller columns", f"{24.30 + 2 * m_col:.2f}", "kg", "vs R07 30 kg (owner decision 23): margin %.2f kg" % (30 - 24.30 - 2 * m_col))
row("column length with 260–310 mm clear height", f"{310 + 1 + 82.5:.0f}", "mm", "> 300 mm Carvera X → JLCPCB CNC or SendCutSend (decision 22)")
deck_top = 196.0             # PR #9: deck top 186–196 mm above bench
granite_top = deck_top + 95  # ASSUMPTION: seats + balls + tray + 25 mm isolators + 50.8 mm granite (PR #7 2.4)
row("granite top above bench (assumption)", f"{granite_top:.0f}", "mm")
row("camera top + cable above bench", f"{granite_top + H_w + 346.2 + 30:.0f}", "mm", "SYS-001 ≤ 1100 incl. FFU (FRM-ENC to check)")

# ------------------------------------------------------------------------------------------
h("D8 Coarse stage rating (owner: ballscrew 0601, 1 mm lead, rated ≥ 4.9 kg)")
for load in (1.9, 2.4):
    row(f"Y carriage load {load} kg (PR #8)", f"{load / 4.9 * 100:.0f}", "%", "of 4.9 kg; PRS-CXY-R03 ≤ 50 %")
row("max moving load at 50 % of 4.9 kg", f"{4.9 / 2:.2f}", "kg", "→ PRS-CXY-R03 ≤ 2.45 kg")

# ------------------------------------------------------------------------------------------
h("D9 Air supply 5 bar (ICD-07, owner decision; PR #3 Q-04)")
row("dispense regulator max (PRS-T3D-R01)", "4.0", "bar(g)")
row("headroom above regulator setting", f"{5.0 - 4.0:.1f}", "bar", "precision regulators need ≥ ~0.5-1 bar drop")

# ------------------------------------------------------------------------------------------
h("D10 Wafer budget (PR #1 C13, owner decision 8)")
need = 2 + 8 + 5 + 13 + 2 + 4 + 3
row("program need", f"{need}", "wafers", "ordered 40 → 3 spare")

# ------------------------------------------------------------------------------------------
h("D11 Section 9 roll-up (PR #2 cost-rollup.md; USD)")
rows = {
    "Arm (Seeed US warehouse + adapter, ORD-001)": (1754, 1754),
    "Precision station (long-lead items $4 509, PR #2)": (4500, 5000),
    "Fine stage": (250, 400),
    "Coat + wet + cure": (900, 1600),
    "Feeders + up-camera": (350, 700),
    "Frame + enclosure": (900, 1600),
    "Electronics": (1000, 1800),
    "Utilities (no compressor, ADR-0017; PGM-BOM allowances.md A11)": (363, 891),
}
lo = sum(a for a, _ in rows.values()); hi = sum(b for _, b in rows.values())
row("one cell excl. labour and program consumables", f"{lo}–{hi}", "USD", "cost-rollup.md v0.3 projection 9 850–13 078 (different category basis)")
cons = 9700
row("program consumables (40 wafers at $212.50 allowance)", f"≈ {cons}", "USD", "PR #2; replace with RFQ quotes")
row("total, one cell + program consumables", f"{lo + cons}–{hi + cons}", "USD")
