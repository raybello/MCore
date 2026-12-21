#!/usr/bin/env python3
"""PRC-RCP generated visuals (AGENTS.md 6a/6d: generated, never hand-made). Run from the repo root after prc_calcs.py:

    python3 platform/process/units/recipes/02-design/calcs/prc_visuals.py

Inputs: ../recipes/prc-tv1.yaml (flow), ../recipes/process-windows.yaml (windows), prc_results.json (calcs).
Outputs in ../img/: process_flow.png, spin_curve.png, scribe_window.png, etch_window.png, dispense_window.png,
cure_window.png. The recipe path and motion visuals come from tools/generate_doc_visuals.py (see design.md 9).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
D = HERE.parent
IMG = D / "img"
IMG.mkdir(exist_ok=True)
RES = json.loads((HERE / "prc_results.json").read_text())
REC = yaml.safe_load((D / "recipes/prc-tv1.yaml").read_text())
WIN = yaml.safe_load((D / "recipes/process-windows.yaml").read_text())["steps"]

INK, MUTED, GRID = "#1f2430", "#6b7280", "#e5e7eb"
C1, C2, C3, WARN, OK = "#2f6fdd", "#d9822b", "#2a9d8f", "#c0392b", "#3c8d3c"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "axes.grid": True, "grid.color": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 130})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMG / name, facecolor="white")
    plt.close(fig)
    print("wrote", (IMG / name).relative_to(D))


# ------------------------------------------------------------------ process flow (from the recipe flow)
STATION_OF = {"coat": "CTS-SPN", "soft_bake": "CUR-HOT", "scribe": "PRS-T1S", "wet_process": "WET-BNC",
              "inspect": "PRS-OPT", "dispense": "PRS-T3D", "place_parts": "PRS-T4N", "cure": "CUR-HOT",
              "probe_test": "PRS-T2P", "prs_scan": "PRS-OPT", "prealign": "WIO-PAL"}
COLOR_OF = {"CTS-SPN": "#dbe7fb", "CUR-HOT": "#fde3cf", "PRS-T1S": "#e3f2ef", "WET-BNC": "#fbe0e0",
            "PRS-OPT": "#eeeeee", "PRS-T3D": "#e3f2ef", "PRS-T4N": "#e3f2ef", "PRS-T2P": "#e3f2ef", "WIO-PAL": "#f3f0fa"}
HAZ = {"coat": "PGMEA flammable\nlid interlock", "soft_bake": "plate {sb:.1f} °C\nlid + purge",
       "wet_process": "KI/I₂, CAN/HNO₃,\nacetone, IPA\nWET PERMIT", "cure": "plate {cu:.1f} °C\n≤ 58 °C at pick",
       "dispense": "H20E sensitiser\nclosed syringe", "scribe": "amber light only\n(DR-11)"}


def label(step):
    a, g = step["action"], step.get("args", {})
    w = WIN
    if a == "coat":
        return f"Coat\n{g['spin_rpm']} rpm / {g['spin_s']} s\n1.30 µm S1813"
    if a == "soft_bake":
        return f"Soft bake\nwafer {w['soft_bake']['wafer_c']['nominal']} °C\n{g['time_s']} s on plate"
    if a == "scribe":
        sc = w["scribe"]
        return (f"Scribe\n{g['force_mn']} mN, {sc['speed_mm_s']['nominal']:g} mm/s\n{sc['passes']['nominal']} × "
                f"{sc['pitch_um']['nominal']} µm → 20 µm")
    if a == "wet_process":
        return (f"Etch + strip\nAu {g['etch_s']} s · Cr {w['wet']['cr_etch_s']['nominal']} s\nacetone 2 × 60 s, IPA")
    if a == "inspect":
        return f"Inspect\nline width + gap\n{g['sites']} sites"
    if a == "dispense":
        dp = w["dispense"]
        return f"Dispense H20E\n{dp['pressure_bar']['nominal']} bar, {dp['pulse_ms']['nominal']} ms\nØ{dp['dot_d_um']['nominal']} µm dots"
    if a == "place_parts":
        return f"Place\n{g['parts']} parts"
    if a == "cure":
        return f"Cure\nwafer {w['cure']['wafer_mean_c']['nominal']} °C\n{g['time_s'] // 60} min"
    if a == "probe_test":
        return f"Probe test\n{g['tests']} tests"
    if a == "prs_scan":
        return "Fiducial scan\n(bare wafer)"
    return a


proc = [s for s in REC["flow"] if s["action"] in STATION_OF and s["action"] != "prealign"]
fig, ax = plt.subplots(figsize=(17, 3.4))
ax.set_axis_off()
n = len(proc)
xs = np.linspace(0.5, n - 0.5, n)
for i, (x, s) in enumerate(zip(xs, proc)):
    st = STATION_OF[s["action"]]
    ax.add_patch(plt.Rectangle((x - 0.44, 0.35), 0.88, 0.5, fc=COLOR_OF[st], ec=MUTED, lw=1))
    ax.text(x, 0.6, label(s), ha="center", va="center", fontsize=7.6, color=INK)
    ax.text(x, 0.89, st, ha="center", va="bottom", fontsize=8, color=MUTED, weight="bold")
    hz = HAZ.get(s["action"])
    if hz:
        ax.text(x, 0.3, hz.format(sb=RES["cure"]["sb_set"], cu=RES["cure"]["set"]), ha="center", va="top",
                fontsize=7.4, color=WARN)
    if i < n - 1:
        ax.annotate("", xy=(xs[i + 1] - 0.45, 0.6), xytext=(x + 0.45, 0.6),
                    arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.2))
ax.set_xlim(0, n)
ax.set_ylim(0.08, 1.0)
ax.set_title(f"PRC-RCP process flow, recipe {REC['name']} {REC['version']} ({REC['status']}): process steps "
             "with starting values; red = hazard / interlock (transfers and prealigns omitted)", fontsize=10, loc="left")
save(fig, "process_flow.png")

# ------------------------------------------------------------------ spin curve
c = RES["coat"]
tab = np.array(c["tab"])
w = np.linspace(2500, 6500, 200)
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(w, c["k"] * w ** -c["n"], color=C1, label=f"fit t = {c['k']:.1f}·rpm^-{c['n']:.3f}")
ax.plot(tab[:, 0], tab[:, 1], "o", color=INK, label="S1813 table (UCR Nanofab / Kayaku)")
ax.axhspan(1.3 * 0.97, 1.3 * 1.03, color=C3, alpha=0.18, label="1.30 µm ±3 % (CTS-SPN-R05)")
ax.axvspan(c["w_lo"], c["w_hi"], color=C2, alpha=0.15, label=f"window {c['w_lo']:.0f}-{c['w_hi']:.0f} rpm")
for lv in (3000, 4000, 4640, 5500, 6000):
    ax.axvline(lv, color=MUTED, lw=0.6, ls=":")
ax.text(3020, 1.04, "D1 levels (dotted)", fontsize=8, color=MUTED)
ax.set_xlabel("final spin speed (rpm)")
ax.set_ylabel("film thickness after soft bake (µm)")
ax.set_title("R01 coat: spin curve and starting window (nominal 4640 rpm / 30 s)", loc="left", fontsize=10)
ax.legend(fontsize=8, loc="upper right")
save(fig, "spin_curve.png")

# ------------------------------------------------------------------ scribe window + gap budget
sc = RES["scribe_curves"]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 5.0), gridspec_kw={"width_ratios": [1.6, 1]})
for tip, col in (("R2", C1), ("R5", C2)):
    F = sc[tip]["F"]
    for H, ls in (("200.0", ":"), ("300.0", "-"), ("400.0", "--")):
        ax.plot(F, sc[tip][H], ls=ls, color=col, lw=1.4,
                label=f"{tip[1]} µm tip, resist H {float(H) / 1000:.1f} GPa")
    lo, nom, hi = sc[tip]["win"]
    ax.axvspan(lo, hi, color=col, alpha=0.08)
    ax.axvline(nom, color=col, lw=1.0)
    pl = sc[tip]["plough"]
    ax.axvspan(min(pl), max(pl), ymin=0.0, ymax=0.06, color=col, alpha=0.45)
    for f_, h_ in zip(pl, sc[tip]["h_au"]):
        if f_ < 24:
            ax.axvline(f_, color=col, lw=0.8, ls="-.")
            ax.text(f_ + 0.12, 2.6 if tip == "R2" else 2.0, f"Au {h_:g} GPa", color=col, fontsize=6.5, rotation=90,
                    va="bottom")
ax.axhspan(3, 8, color=C3, alpha=0.08)
ax.text(0.4, 7.6, "PRS-T1S-R06 3-8 µm", fontsize=8, color=C3)
ax.axvline(20, color=WARN, lw=1.2)
ax.text(19.6, 7.9, "tv1.yaml 20 mN (Q7)", color=WARN, fontsize=8, rotation=90, ha="right", va="top")
ax.set_xlabel("scribe force (mN)")
ax.set_ylabel("line width at the resist top (µm)")
ax.set_xlim(0, 24)
ax.set_title("R02: width vs force (model); band = window, solid = nominal, dash-dot = Au plough onset at Au H (GPa)",
             loc="left", fontsize=9)
ax.legend(fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False)
gb = RES["gap_budget"]
names = [k for k in gb if k != "rss"]
vals = [gb[k] for k in names]
bx.barh(range(len(names)), vals, color=C1)
bx.barh(len(names), gb["rss"], color=INK)
bx.axvline(2 / 3, color=WARN, ls="--", lw=1.2)
bx.text(2 / 3, len(names) + 0.45, "±2 µm 3σ limit (SYS-005)", color=WARN, fontsize=8, ha="right")
bx.set_yticks(range(len(names) + 1), [n.replace(", ", ",\n") for n in names] + ["RSS (3σ = %.2f µm)" % (3 * gb["rss"])],
              fontsize=8)
bx.set_xlabel("gap 1σ (µm)")
g = RES["gap"]
bx.set_title(f"gap 20 µm = ({g['N']}-1)×{g['p']:.2f} + {g['w']:.2f} + 2×{g['u']:.2f} µm, 1σ budget",
             loc="left", fontsize=9)
save(fig, "scribe_window.png")

# ------------------------------------------------------------------ etch window
e = RES["etch"]
t = np.linspace(0, 240, 300)
fig, ax = plt.subplots(figsize=(7.5, 4.2))
for rate, lab, col in ((e["r_au"], "TFA 2.8 nm/s (25 °C)", C1), (e["r_au"] * e["cold"], "70 % rate (cold puddle)", C2)):
    tc = e["t_au"] / rate
    u = np.where(t < tc, np.nan, e["t_au"] / 1000 + rate * (t - tc) / 1000)
    ax.plot(t, u, color=col, label=f"Au undercut, {lab}: clear {tc:.0f} s")
    ax.axvline(tc, color=col, lw=0.7, ls=":")
ax.axhline(1.0, color=WARN, ls="--", lw=1.2)
ax.text(236, 1.02, "R03 undercut ≤ 1 µm", color=WARN, fontsize=8, ha="right")
lo, hi = WIN["wet"]["au_etch_s"]["window"]
ax.axvspan(lo, hi, color=C3, alpha=0.12, label=f"DOE window {lo}-{hi} s")
ax.axvline(e["au_time"], color=INK, lw=1.2, label=f"start {e['au_time']:.0f} s (slow clear × 1.3)")
ax.axvline(60, color=WARN, lw=1.0, ls="-.", label="WET-BNC 4.3 default 60 s (Q8)")
ax.set_xlabel("Au etch time (s)")
ax.set_ylabel("undercut per edge (µm)")
ax.set_ylim(0, 1.2)
ax.set_title("R03 etch: Au clear time and undercut vs etch time (isotropic model)", loc="left", fontsize=10)
ax.legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(0.0, 0.93))
save(fig, "etch_window.png")

# ------------------------------------------------------------------ dispense window
dp = RES["dispense"]
tms = np.logspace(0.7, 3.1, 200)
fig, ax = plt.subplots(figsize=(7.5, 4.2))
for P, col in ((1.5, C2), (2.5, C1), (3.5, C3)):
    q = dp["q_ref"] * (P / dp["p_ref"]) ** (1 / dp["n"])
    d = 200 * (q * tms / 1000 / dp["v200"]) ** (1 / 3)
    ax.plot(tms, d, color=col, label=f"{P} bar(g)")
ax.axhspan(100, 300, color=GRID, alpha=0.6, label="PRS-T3D-R02 Ø100-300 µm")
ax.axhline(250, color=INK, lw=0.8, ls=":")
ax.text(6, 255, "0402 DOE centre Ø250", fontsize=8)
ax.plot([122], [200], "o", color=INK)
ax.text(130, 190, "nominal 2.5 bar / 122 ms", fontsize=8)
ax.set_xscale("log")
ax.set_xlabel("pulse time (ms)")
ax.set_ylabel("dot diameter (µm)")
ax.set_title("R05 dispense: H20E dot diameter vs pulse and pressure (PRS-T3D power-law model, 32 G)", loc="left",
             fontsize=9.5)
ax.legend(fontsize=8, loc="upper left")
save(fig, "dispense_window.png")

# ------------------------------------------------------------------ cure window
cu = RES["cure"]
Ea, R = cu["Ea"], 8.314
T = np.linspace(140, 160, 200)
tmin = 5.0 * np.exp(Ea / R * (1 / (T + 273.15) - 1 / 423.15))
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.plot(T, tmin, color=C1, label="H20E minimum cure (150/5, 120/15 fit)")
ax.axhline(cu["time"], color=INK, lw=1.0, label=f"recipe {cu['time']:.0f} min")
ax.axvspan(cu["cold"], cu["cold"] + cu["range"], color=C2, alpha=0.18,
           label=f"wafer {cu['cold']:.1f}-{cu['cold'] + cu['range']:.1f} °C at plate {cu['set']:.1f} °C")
ax.axvline(150 + 2.6 - cu["offset"] - cu["range"] / 2, color=WARN, ls="-.", lw=1,
           label="coldest point with today's SW-ORC default (150 + 2.6 K)")
ax.set_xlabel("wafer temperature (°C)")
ax.set_ylabel("minimum cure time (min)")
ax.set_ylim(0, 14)
ax.set_title(f"R05/R07 cure: plate setpoint = 151 °C wafer mean + {cu['offset']} K offset; spread {cu['range']} K",
             loc="left", fontsize=9.5)
ax.legend(fontsize=7.5, loc="upper right")
save(fig, "cure_window.png")
