"""SW-CAM design calculations (MCORE-56). Runs the design skeleton (../skeleton) on the synthetic TV-0 / TV-1 boards.

Run from this folder:  python cam_calcs.py   (needs numpy, shapely, PyYAML, matplotlib)
Writes cam_calcs_results.md and the plots in ../img/.
Inputs cite their source; values marked UNVERIFIED are listed in design.md section 9.
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skeleton" / "src"))
IMG = HERE.parent / "img"
IMG.mkdir(exist_ok=True)

from shapely.geometry import LineString, Point  # noqa: E402

from mcore_cam import synth  # noqa: E402
from mcore_cam.config import CamConfig  # noqa: E402
from mcore_cam.isolation import isolation_passes  # noqa: E402
from mcore_cam.pipeline import run  # noqa: E402
from mcore_cam.preview import plot  # noqa: E402
from mcore_cam.scribe import touchdown_s  # noqa: E402

OUT: list[str] = []
TV1_AT = (-12_000.0, 11_000.0)   # site 1 of 2 in the placement field (SYS-003, D1)
C1, C2, C3, C4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"   # categorical slots 1-4 (dataviz default palette)


def h(t):
    OUT.append(f"\n## {t}\n")


def table(head, rows):
    OUT.append("| " + " | ".join(head) + " |")
    OUT.append("|" + "---|" * len(head))
    for r in rows:
        OUT.append("| " + " | ".join(str(c) for c in r) + " |")


def note(t):
    OUT.append(f"\n{t}\n")


cfg = CamConfig()

# ------------------------------------------------------------------------------------------------------------------
h("A Passes per isolation channel (R06; ADR-0008, calc C5)")
rows = []
for w in (3.0, 4.0, 5.0, 6.0, 8.0):
    c = CamConfig.from_dict({"scribe": {"line_width_um": w}})
    n20, p20 = c.pass_count(20.0)
    n50, p50 = c.pass_count(50.0)
    rows.append((f"{w:.0f}", n20, f"{p20:.2f}", f"{100 * (1 - p20 / w):.0f} %", n50, f"{p50:.2f}"))
table(["w (um)", "passes, 20 um", "pitch (um)", "overlap", "passes, 50 um (DFT)", "pitch (um)"], rows)
note("n = ceil((W - w) / (0.7 w)) + 1, pitch = (W - w)/(n - 1), so the overlap is >= 30 % and the outer pass edges sit "
     "exactly at 0 and W. 3 um -> 10 passes and 8 um -> 4 passes, as calc C5 and ADR-0008.")

# ------------------------------------------------------------------------------------------------------------------
h("B Geometric error the CAM adds to a channel edge (R06 <= 0.1 um)")
r_max = cfg.iso_width_dft_um - cfg.scribe.line_width_um / 2
sag = r_max * (1 - math.cos(math.pi / (4 * cfg.quad_segs)))
quant = 0.005   # half of the 10 nm output step (R08)
budget = sag + cfg.geom_tol_um + quant
table(["term", "value (um)", "source"], [
    ("arc chord sagitta, quad_segs 24, r = 47.5 um (largest offset)", f"{sag:.4f}", "r (1 - cos(pi / 96))"),
    ("polyline simplification tolerance", f"{cfg.geom_tol_um:.3f}", "config geom_tol_um"),
    ("output quantisation (10 nm step)", f"{quant:.3f}", "R08"),
    ("worst case sum", f"{budget:.3f}", "<= 0.1 um"),
])
sb1 = synth.tv1(TV1_AT)
res1 = run(sb1.name, sb1.copper, sb1.paste, sb1.pos, sb1.extra)
board1 = res1.board
iso = isolation_passes(board1, cfg)
cu = board1.all_copper
dft_cu = [p.geom for p in board1.pads if p.ref.startswith("DFT")]
n, p = cfg.pass_count(20.0)
d_std = np.array([2.5 + k * p for k in range(n)])
errs, closest = [], []
for sp in iso:
    pts = sp.pts
    mids = (pts[1:] + pts[:-1]) / 2
    for x, y in np.vstack([pts, mids])[::3]:
        pt = Point(x, y)
        if min(g.distance(pt) for g in dft_cu) < 60:
            continue   # DFT channel uses its own pitch; checked by the unit test
        d = cu.distance(pt)
        errs.append(np.abs(d_std - d).min())
        closest.append(d)
errs = np.array(errs)
note(f"Measured on the TV-1 isolation passes ({len(errs)} vertices and segment mid-points, DFT surroundings "
     f"excluded): max |distance to copper - nominal d_k| = **{errs.max():.3f} um**, 99.9th percentile "
     f"{np.percentile(errs, 99.9):.3f} um; closest approach to copper {min(closest):.3f} um (w/2 = 2.5 um). "
     "Where two channels merge, a pass contour can end between two nominal offsets; those points are within the "
     "cleared band by construction and are excluded by taking the nearest nominal offset.")

# ------------------------------------------------------------------------------------------------------------------
h("C Tiles, fine stroke and seam offset (R07)")
e = cfg.scribe.seam_overlap_factor * cfg.scribe.line_width_um
table(["item", "value", "source"], [
    ("fine stage stroke", "+-3.0 mm", "PRS-FST-R01"),
    ("tile size", f"{cfg.tile_um / 1000:.1f} mm", "config"),
    ("seam overlap e (each side)", f"{e:.0f} um = 4 w", "R07 >= 2 w"),
    ("max fine offset by construction (tile/2 + e)", f"{(cfg.tile_um / 2 + e) / 1000:.3f} mm", "<= 2.5 mm (R07)"),
    ("max fine offset, TV-1 job", f"{res1.scribe.stats['max_fine_offset_um'] / 1000:.3f} mm", "skeleton"),
    ("margin to the +-3 mm stroke", f"{3.0 - (cfg.tile_um / 2 + e) / 1000:.2f} mm", "for registration and WP offset"),
])
# seam offset: the same Fw point is scribed from two coarse positions with fine offsets of opposite sign
enc = 0.05                       # coarse encoder noise, um RMS (PRS-CXY calibration step 1; SW-VIS calcs)
lut = 0.24 / (2 * math.sqrt(2))  # LUT residual 0.24 um p-p as a sine -> 0.085 um RMS (SW-VIS calcs)
inpos = 0.25 / math.sqrt(3)      # FW-MOT in-position window +-0.25 um, uniform
fine = 0.5 / 3                   # fine-stage residual after the SW-VIS linear map: 0.5 um 3 sigma (PRS-FST-R03, UNVERIFIED)
yaw = 50e-6 * cfg.tile_um / 50_000 * (cfg.tile_um / 2)  # PRS-CXY-R02 yaw <= 50 urad over 50 mm, per tile step x lever


def rss3(terms):
    return 3 * math.sqrt(sum(t * t for t in terms))


note("Seam offset: one Fw point scribed from two coarse positions, with fine offsets of opposite sign.")
both = [math.sqrt(2) * enc, math.sqrt(2) * lut, math.sqrt(2) * fine, yaw / 3]
seam_corr = rss3(both)
seam_raw = rss3(both + [math.sqrt(2) * inpos])
table(["term (1 sigma, um)", "value", "source"], [
    ("coarse encoder noise, two positions", f"{math.sqrt(2) * enc:.3f}", "0.05 um RMS, PRS-CXY cal. step 1"),
    ("coarse LUT residual, two positions", f"{math.sqrt(2) * lut:.3f}", "0.24 um p-p, PRS-CXY EF 5"),
    ("fine stage residual at +-2.4 mm, two positions", f"{math.sqrt(2) * fine:.3f}", "0.5 um 3s, UNVERIFIED"),
    ("coarse yaw change between adjacent tiles x lever", f"{yaw / 3:.4f}", "50 urad / 50 mm, PRS-CXY-R02"),
    ("in-position error, two positions (no read-back)", f"{math.sqrt(2) * inpos:.3f}", "FW-MOT 3.2 window 0.25 um"),
    ("**seam offset 3 sigma, coarse read-back corrected**", f"**{seam_corr:.2f}**", "R07 <= 1.0 um"),
    ("seam offset 3 sigma, no read-back", f"{seam_raw:.2f}", "fails R07: read-back needed (design 4.5)"),
])

# ------------------------------------------------------------------------------------------------------------------
h("D Gap-width budget against SYS-005 (+-2 um 3 sigma)")
w = cfg.scribe.line_width_um
gap_terms = [
    ("single-line width: tip wear (PRS-T1S-R07 <= 20 % growth) after re-measuring w each wafer", 0.2 * w / 2 / 3 * 2,
     "residual half of 20 % of w per edge, 1 sigma"),
    ("single-line width: force regulation +-4.2 % (PRS-T1S [F]) -> width ~ sqrt(F) +-2.1 %", 0.021 * w / 3 * math.sqrt(2),
     "both edges"),
    ("pass placement, first and last pass (fine stage local repeat 0.5 um 3s)", math.sqrt(2) * 0.5 / 3, "UNVERIFIED"),
    ("etch undercut variation +-0.1 um per side (bias 0.2-0.3 compensated)", math.sqrt(2) * 0.1 / 3, "ADR-0008"),
    ("CAM geometry (section B), per edge", math.sqrt(2) * budget / 3, "section B"),
]
tot = rss3([t[1] for t in gap_terms])
tot_seam = rss3([t[1] for t in gap_terms] + [seam_corr / 3])
table(["term", "1 sigma (um)", "note"], [(a, f"{b:.3f}", c) for a, b, c in gap_terms] +
      [("**gap width 3 sigma, away from seams**", f"**{tot:.2f}**", "SYS-005 +-2 um"),
       ("gap width 3 sigma at a tile seam", f"{tot_seam:.2f}", "SYS-005 +-2 um")])
note("A seam never narrows the channel: both halves are full width and overlap for 2 e = 40 um, so the jog widens the "
     "gap locally by the seam offset and narrows the neighbouring trace by the same amount (<= 1 um on a >= 20 um "
     "trace). The dominant term is tip wear; SW-CAM therefore re-plans pass pitch from the measured w (SW-VIS-R05) "
     "for every wafer (design 4.3).")

# ------------------------------------------------------------------------------------------------------------------
h("E Touchdown and dwell (R02 lead-in; FW-MOT 3.4, PRS-T1S R02)")
sc = cfg.scribe
rate = 2 * math.pi * 20.0 * (sc.force_mN * 1e-3 / sc.flexure_k_N_per_m) * 1e6
tau = 1 / (2 * math.pi * sc.force_bw_hz)
table(["item", "value", "source"], [
    ("flexure deflection at set-point F/k", f"{sc.force_mN / sc.flexure_k_N_per_m * 1000:.1f} um",
     "2 mN / 105.5 N/m"),
    ("approach rate of the integral loop 2 pi 20 Hz F/k", f"{rate / 1000:.2f} mm/s", "FW-MOT 3.4 Ki_f"),
    ("hover gap closed", f"{sc.hover_um:.0f} um in {sc.hover_um / rate * 1000:.0f} ms", "config hover_um"),
    ("settling 4 tau at 10 Hz", f"{4 * tau * 1000:.0f} ms", "PRS-T1S loop <= 10 Hz"),
    ("dwell G4 per touchdown", f"{math.ceil(touchdown_s(cfg) * 1000)} ms", "skeleton"),
    ("Z travel after contact limit", "|dz| <= 0.5 mm", "FW-MOT 3.4; hover 50 um + 19 um deflection"),
])

# ------------------------------------------------------------------------------------------------------------------
h("F Cycle time and tip use (R10; risk R17)")
rows, bars = [], []
for w_ in (3.0, 5.0, 8.0):
    for v in (1.0, 2.0, 5.0):
        c = CamConfig.from_dict({"scribe": {"line_width_um": w_, "speed_mm_s": v}})
        r = run(sb1.name, sb1.copper, sb1.paste, sb1.pos, sb1.extra, cfg=c)
        s = r.record["scribe"]
        t = s["time_s"]
        rows.append((f"{w_:.0f}", f"{v:.0f}", c.pass_count(20.0)[0], s["paths"], f"{s['scribe_length_mm'] / 1000:.2f}",
                     f"{t['total'] / 60:.0f}", f"{max(t['scribe'], t['stream']) / 60:.1f}",
                     f"{(t['touchdowns'] + t['travel'] + t['tiles']) / 60:.1f}", f"{100 * s['tip_use_fraction']:.1f} %",
                     f"{1 / s['tip_use_fraction']:.0f}"))
        bars.append((f"w{w_:.0f} v{v:.0f}", t))
table(["w (um)", "v (mm/s)", "passes", "paths", "scribed (m)", "total (min)", "scribe/stream (min)",
       "touchdown+travel+tiles (min)", "tip use", "TV-1 per tip"], rows)
s1 = res1.record["scribe"]
note(f"Default (w 5 um, 2 mm/s): {s1['segments']} G1 segments, mean segment "
     f"{s1['scribe_length_mm'] * 1000 / s1['segments']:.0f} um; streaming at 2 ms per command "
     f"({s1['time_s']['stream']:.0f} s) stays below the scribe time ({s1['time_s']['scribe']:.0f} s), so the one-command"
     " handshake of ICD-06 does not limit speed up to 5 mm/s for TV-1. Every case is below the 2 h R17 trigger; the "
     "worst (3 um line at 1 mm/s) is the R17 upper case. The synthetic TV-1 has about "
     f"{s1['scribe_length_mm'] / 6 / 1000:.2f} m of outline per pass, below the 600 mm assumed in calc C5; the real "
     "TV-1 layout (PRC-TVY) sets the final number, and C5's 2.4-6.0 m still fits the 2 h trigger at >= 2 mm/s.")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

fig, ax = plt.subplots(figsize=(8, 4.2))
keys = [("scribe", "scribing", C1), ("touchdowns", "touchdowns + lifts", C2), ("travel", "travel moves", C3),
        ("tiles", "coarse tile steps", C4)]
x = np.arange(len(bars))
bottom = np.zeros(len(bars))
for k, label, col in keys:
    vals = np.array([max(t[k], t["stream"]) if k == "scribe" else t[k] for _, t in bars]) / 60
    ax.bar(x, vals, bottom=bottom, color=col, label=label, width=0.7, edgecolor="white", linewidth=1)
    bottom += vals
for xi, b in zip(x, bottom, strict=False):
    ax.text(xi, b + 1, f"{b:.0f}", ha="center", fontsize=8, color="#333")
ax.axhline(120, color="#555", lw=1, ls="--")
ax.text(len(bars) - 0.5, 122, "R17 trigger 2 h", ha="right", fontsize=8, color="#333")
ax.set_xticks(x, [b[0] for b in bars], fontsize=8)
ax.set_ylabel("estimated scribe time per TV-1 site (min)")
ax.set_title("TV-1 scribe time vs single-line width w (um) and speed v (mm/s)", fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", color="#ddd", lw=0.6)
ax.set_axisbelow(True)
ax.legend(fontsize=8, frameon=False, loc="upper right", bbox_to_anchor=(1.0, 0.92))
fig.tight_layout()
fig.savefig(IMG / "tv1_cycle_time.png", dpi=150)
plt.close(fig)

# ------------------------------------------------------------------------------------------------------------------
h("G Supply drop on TV-1 (R03; calc D2)")
rows = []
for pw in (200.0, 300.0, 500.0):
    sbp = synth.tv1(TV1_AT, power_um=pw)
    rp = run(sbp.name, sbp.copper, sbp.paste, sbp.pos, sbp.extra, force=True)
    d = rp.record["resistance"]
    rows.append((f"{pw:.0f}", f"{d['vdd_drop_v'] * 1000:.0f}", f"{d['gnd_rise_v'] * 1000:.0f}",
                 f"{100 * d['fraction']:.1f} %", "pass" if d["ok"] else "**warn (> 5 %)**"))
table(["power width (um)", "VDD drop (mV)", "GND rise (mV)", "of 5 V", "R03"], rows)
note("Loads (cam.yaml of the synthetic TV-1): 12 mA into U1.8, 10 mA LED + 2 mA IC back through GND. 200 um fails "
     "as calc D2 predicts (its 12 % used 2 x 20 mm at 20 mA); 500 um passes with margin. Necks <= 1 mm into the "
     "DFT pads (150 um) are included in the network.")

# ------------------------------------------------------------------------------------------------------------------
h("H Run time (R13 <= 60 s for a TV-1 job)")
t0 = time.perf_counter()
run(sb1.name, sb1.copper, sb1.paste, sb1.pos, sb1.extra)
t_tv1 = time.perf_counter() - t0
sb0 = synth.tv0()
t0 = time.perf_counter()
res0 = run(sb0.name, sb0.copper, sb0.paste, sb0.pos, sb0.extra)
t_tv0 = time.perf_counter() - t0
table(["job", "this machine (s)", "N100 estimate x3 (s)", "R13"], [
    ("TV-1 site (all four jobs)", f"{t_tv1:.1f}", f"{3 * t_tv1:.0f}", "<= 60 s"),
    ("TV-0 coupon", f"{t_tv0:.1f}", f"{3 * t_tv0:.0f}", "(no target)"),
])
note("The x3 factor for the Intel N100 against the development machine is the SW-VIS assumption (SW-VIS calcs, "
     "UNVERIFIED); it is measured on the cell PC in 04-build.")
s0 = res0.record["scribe"]
note(f"TV-0 coupon (synthetic, 5 sizes): {s0['paths']} paths, {s0['scribe_length_mm'] / 1000:.2f} m, "
     f"est. {s0['time_s']['total'] / 60:.0f} min, tip use {100 * s0['tip_use_fraction']:.1f} %.")

# ------------------------------------------------------------------------------------------------------------------
h("I Placement-field centre in Fw (Q4; plan.md 1.3, calc D1, ICD-08 8.1/8.9, ICD-03 3.1, decision 30)")
from mcore_cam.drc import place_field_from_geometry  # noqa: E402

rows = []
for label, flat in (("flat toward bench +Y (decision 30): Fw = bench turned 180 deg", (0.0, 1.0)),
                    ("sign check only: flat toward bench -Y (Fw = bench)", (0.0, -1.0))):
    (cx, cy), (sx, sy) = place_field_from_geometry(nozzle_bench_mm=(0.0, -22.0), flat_dir_bench=flat,
                                                   coarse_half_mm=25.0, field_mm=50.0)
    rows.append((label, f"({cx / 1000:+.1f}, {cy / 1000:+.1f})", f"{sx / 1000:.0f} x {sy / 1000:.0f}"))
table(["case", "centre in Fw (mm)", "size X x Y (mm)"], rows)
note("Nozzle n = (0, -22) mm in the station frame; wafer centre c within +-25 mm of the optical axis (coarse travel "
     "centred); P under the nozzle when c + R P = n with R = -I, so P = c - n: P_y in [-3, 47] mm, "
     "intersected with the 50 x 50 mm field: Y [-3, 25], centre +11 mm. Matches CamConfig.place_field_centre_um.")

# ------------------------------------------------------------------------------------------------------------------
# plots of the jobs
plot(res1, str(IMG / "tv1_wafer.png"), title="TV-1 site 1 on the wafer map (R05 preview)")
fa = res1.record["dft_map"]["arrays"]["DFT1"]["fa_um"]
plot(res1, str(IMG / "tv1_site.png"), zoom_um=(TV1_AT[0] - 10_000, TV1_AT[1] - 6_000, TV1_AT[0] + 8_500,
                                               TV1_AT[1] + 6_500), title="TV-1 site: copper, passes, tiles, parts")
plot(res1, str(IMG / "tv1_dft_zoom.png"), zoom_um=(fa[0] - 1800, fa[1] - 900, fa[0] + 1800, fa[1] + 900),
     show_tiles=False, title="TV-1 DFT array: 50 um channels (14 passes at w 5 um), F1/F2 crosses")
plot(res1, str(IMG / "tv1_soic_zoom.png"), zoom_um=(TV1_AT[0] - 3600, TV1_AT[1] + 2265, TV1_AT[0] - 3380,
                                                    TV1_AT[1] + 2465), show_tiles=False,
     title="TV-1: 6 passes (w 5 um, 3 um pitch) around the 30 um OUT trace leaving U1 pin 3")
plot(res0, str(IMG / "tv0_coupon.png"), zoom_um=(-9_500, -9_500, 9_500, 9_500), title="TV-0 coupon (synthetic)")
y10 = 7200.0 - 4 * 3600.0
plot(res0, str(IMG / "tv0_comb10_zoom.png"), zoom_um=(-3_600, y10 + 300, -3_350, y10 + 450), show_tiles=False,
     title="TV-0 10 um comb: gaps fully cleared by merged channels")

# seam stitch: find a TV-1 path piece that ends inside a seam overlap
seam_pic = None
for tl in res1.scribe.tiles:
    x0, y0, x1, y1 = tl.bounds
    for sp in tl.paths:
        if not sp.closed and sp.kind == "iso":
            px, py = sp.pts[-1]
            if abs(px - x1) < 25 and y0 + 50 < py < y1 - 50:
                seam_pic = (px - e, py)
                break
    if seam_pic:
        break
if seam_pic:
    fig, ax = plt.subplots(figsize=(6, 4.2))
    cols = [C1, C2, C3, C4, "#e87ba4", "#008300"]
    for i, tl in enumerate(res1.scribe.tiles):
        for sp in tl.paths:
            ln = LineString(sp.pts)
            if ln.distance(Point(seam_pic)) < 120:
                ax.plot(sp.pts[:, 0] - seam_pic[0], sp.pts[:, 1] - seam_pic[1], color=cols[i % len(cols)], lw=3,
                        alpha=0.6, solid_capstyle='butt')
        x0, y0, x1, y1 = tl.bounds
        if abs(x1 - seam_pic[0]) < 30:
            ax.axvline(x1 - seam_pic[0], color="#555", ls="--", lw=1)
    ax.set_xlim(-80, 80)
    ax.set_ylim(-60, 60)
    ax.set_aspect("equal")
    ax.set_xlabel("um from the seam")
    ax.set_ylabel("um")
    ax.set_title("Tile seam (dashed): each half runs 20 um (4 w) past it; colour = tile, 6 passes", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMG / "tv1_seam.png", dpi=150)
    plt.close(fig)

# channel cross-section
fig, axs = plt.subplots(3, 1, figsize=(7, 3.8), sharex=True)
for ax, w_ in zip(axs, (3.0, 5.0, 8.0), strict=False):
    c = CamConfig.from_dict({"scribe": {"line_width_um": w_}})
    n_, p_ = c.pass_count(20.0)
    ax.axvspan(-15, 0, color="#d4a017", alpha=0.6)
    ax.axvspan(20, 35, color="#d4a017", alpha=0.25)
    for k in range(n_):
        cx = w_ / 2 + k * p_
        ax.add_patch(plt.Rectangle((cx - w_ / 2, 0.15 + 0.7 * (k % 2) / 2), w_, 0.35, color=C1, alpha=0.75, lw=0))
    ax.set_yticks([])
    ax.set_ylabel(f"w {w_:.0f} um\n{n_} passes", rotation=0, ha="right", va="center", fontsize=8)
    ax.spines[["top", "right", "left"]].set_visible(False)
axs[-1].set_xlabel("um from the copper edge (net copper left, floating island right)")
axs[0].set_title("20 um isolation channel built from overlapping passes (>= 30 % overlap)", fontsize=9)
fig.tight_layout()
fig.savefig(IMG / "channel_passes.png", dpi=150)
plt.close(fig)

# tile order map
fig, ax = plt.subplots(figsize=(6, 5))
tg = np.array([tl.target for tl in res1.scribe.tiles]) / 1000
for tl in res1.scribe.tiles:
    b = np.array(tl.bounds) / 1000
    ax.add_patch(plt.Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec="#999", lw=0.6))
ax.plot(tg[:, 0], tg[:, 1], "-o", color=C1, ms=3, lw=1)
for i, (x_, y_) in enumerate(tg):
    ax.annotate(str(i + 1), (x_, y_), fontsize=7, xytext=(3, 3), textcoords="offset points", color="#333")
for g in res1.board.nets.values():
    for poly in getattr(g, "geoms", [g]):
        xs, ys = poly.exterior.xy
        ax.fill(np.array(xs) / 1000, np.array(ys) / 1000, color="#d4a017", alpha=0.4, lw=0)
ax.set_aspect("equal")
ax.set_xlabel("Fw X (mm)")
ax.set_ylabel("Fw Y (mm)")
ax.set_title("TV-1: coarse targets in run order (serpentine over occupied tiles, 4.8 mm grid)", fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(IMG / "tv1_tile_order.png", dpi=150)
plt.close(fig)

(HERE / "cam_calcs_results.md").write_text(
    "# SW-CAM calcs: results\n\nGenerated by `cam_calcs.py` (do not edit by hand). Skeleton version "
    "0.1.0; synthetic boards from `mcore_cam.synth`.\n" + "\n".join(OUT) + "\n")
print("\n".join(OUT))
