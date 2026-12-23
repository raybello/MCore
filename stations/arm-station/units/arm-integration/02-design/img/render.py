#!/usr/bin/env python3
"""ARM-INT visuals (AGENTS.md 6a), generated from the design sources, never drawn by hand.

    .venv/bin/python render.py          # needs numpy, matplotlib, pillow, cadquery (same venv as ../cad)

Inputs: ../calcs (B601-DM URDF model, bench scene, poses_draft.yaml, data/park.json) and ../cad/*.step, with the
riser and the park cradle from the export ../cad/export/ARM-INT.step (ADR-0018 local frame, placed by
00-program/layout/placements.yaml). The park pose, the pre-seat pose and the seat apexes come from data/park.json
(calcs/park_cradle.py, MCORE-240): the arm is drawn seated in the cradle, never at the old P04 park rest.
Outputs (this folder):
  bench_top.png        top view: zones, station bodies, park cradle, every hand-off pose of the arm, insertion arrows
  bench_iso.png        isometric: PRS chuck hand-off and PRS dock poses over the bench (riser and cradle drawn)
  arm_paths.gif        approach -> hand-off -> retreat at each station, then pre-seat -> seated park in the cradle
  dock_offset.png      PRS dock: ICD-04 plate over C (PRS-DCK as designed) vs 60 mm in front of C
  riser_and_parts.png  riser + park cradle (CAD export) with the arm seated in the park pose, and every ARM-INT
                       made part (CAD, P01-P11; P04 park rest was replaced by the cradle)
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.animation import FuncAnimation, PillowWriter  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

HERE = Path(__file__).resolve().parent
CALCS = HERE.parent / "calcs"
CAD = HERE.parent / "cad"
sys.path.insert(0, str(CALCS))
import arm_model as AM  # noqa: E402
import scene as S  # noqa: E402
import study  # noqa: E402
from arm_model import D2R, TOOLS, Mount, clearances, world_points  # noqa: E402

MOUNT = Mount(riser=S.RISER)
BOX = S.boxes()
COL = {"PRS": "#7a8ca8", "WET": "#6fb0c8", "CTS": "#c8a46f", "CUR": "#c86f6f", "WIO": "#8fc86f", "RCK": "#b08fc8",
       "FDR": "#c8c86f", "ARM": "#888888"}
ZONES = {"WET": (0, 550, 330, 850), "CTS": (330, 650, 620, 850), "PRS": (620, 300, 1000, 850),
         "CUR": (0, 300, 250, 550), "RCK": (0, 150, 250, 300), "WIO": (0, 0, 300, 150), "FDR": (620, 0, 1000, 300)}


def load_poses():
    import re
    poses, cur = {}, None
    for line in (CALCS / "poses_draft.yaml").read_text().splitlines():
        m = re.match(r"^  (\w[\w-]*):$", line)
        if m:
            cur = m.group(1).replace("_", " ")
            poses[cur] = {}
            continue
        m = re.match(r"^    ([\w-]+): \[(.*)\]$", line)
        if m and cur:
            poses[cur][m.group(1)] = np.array([float(v) for v in m.group(2).split(",")]) * D2R
        m = re.match(r"^park: \[(.*)\]$", line)
        if m:
            poses["PARK"] = {"park": np.array([float(v) for v in m.group(1).split(",")]) * D2R}
    return poses


POSES = load_poses()
PARK = json.loads((CALCS / "data" / "park.json").read_text())
PS = PARK["summary"]
# one source for the park pose: park.json (poses_draft.yaml keeps a copy for the study tables)
if not np.allclose(POSES.get("PARK", {}).get("park", np.zeros(6)) / D2R, PARK["q_deg"], atol=1e-6):
    print(f"note: poses_draft.yaml park differs from data/park.json; drawing park.json {PARK['q_deg']}")
POSES["PARK"] = {"park": np.array(PARK["q_deg"]) * D2R}
Q_PRESEAT = np.array(PARK["preseat_deg"]) * D2R


def _cell_renderer():
    """tools/render.py under another name (this script is also called render.py)."""
    spec = importlib.util.spec_from_file_location("cell_render", HERE.parents[5] / "tools" / "render.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cell_render"] = mod   # dataclasses look the module up while it loads
    spec.loader.exec_module(mod)
    return mod


def export_meshes():
    """Riser and park cradle parts of cad/export/ARM-INT.step in this study's deck frame (mm, deck top z = 0).

    The ARM-INT local origin is the arm axis at the FRM-BAS pedestal top (placements.yaml); the study frame puts
    the same point at Mount (x, y, z) with z from the deck top, so the shift is checked against the placement.
    """
    import yaml
    R = _cell_renderer()
    pl = yaml.safe_load((HERE.parents[5] / "00-program/layout/placements.yaml").read_text())["units"]["ARM-INT"]
    pos, rot = pl.get("position", [0, 0, 0]), pl.get("rotation", [0, 0, 0])
    shift = np.array([MOUNT.x, MOUNT.y, MOUNT.z]) * 1e3
    if np.abs(np.array(pos[:2]) - shift[:2]).max() > 0.01 or abs(pos[2] - S_DECK_TOP - shift[2]) > 0.01 or any(rot):
        raise SystemExit(f"ARM-INT placement {pos} {rot} no longer matches the study mount {shift}: update render.py")
    out = {"riser": [], "cradle": []}
    for p in R.read_step(CAD / "export" / "ARM-INT.step"):
        nm = p.name.split("/")[-1]
        grp = "cradle" if "park cradle" in nm else "riser" if "riser" in nm else None
        if grp:
            v, f = R.tessellate(p.shape, 0.6)
            out[grp].append((nm, (v + shift)[f]))
    return out


S_DECK_TOP = 186.18   # deck top in the bench frame (plan.md 3.1, placements.yaml)
EXP = export_meshes()
CRADLE_TRIS = np.vstack([t for _, t in EXP["cradle"]])
APEX = np.array([s["apex_deck"] for s in PARK["seats"]])   # seat apexes, deck x, y and z above the deck top
TGT = {t["name"]: t for t in S.TARGETS}
TL = {"fork": TOOLS["fork"], "T": TOOLS["T"], "nozzle": TOOLS["nozzle"]}


def arm_pts(q, tool):
    wp = world_points(q, MOUNT, tool)
    return [(n, w) for n, w, _ in wp]


def box_faces(b):
    x0, y0, z0 = [v * 1e3 for v in b.lo]
    x1, y1, z1 = [v * 1e3 for v in b.hi]
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1],
                  [x0, y1, z1]])
    f = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]]
    return [v[i] for i in f]


def draw_bench3d(ax, alpha=0.18):
    for b in BOX:
        ax.add_collection3d(Poly3DCollection(box_faces(b), facecolor=COL.get(b.station, "#999"), edgecolor="#444",
                                             linewidths=0.3, alpha=alpha))
    # riser and park cradle (CAD export)
    ax.add_collection3d(Poly3DCollection(np.vstack([t for _, t in EXP["riser"]]), facecolor="#555", edgecolor="none",
                                         alpha=0.6))
    ax.add_collection3d(Poly3DCollection(CRADLE_TRIS, facecolor="#e07b00", edgecolor="none", alpha=0.8))
    ax.set_xlim(0, 1000); ax.set_ylim(0, 850); ax.set_zlim(0, 800)
    ax.set_box_aspect((1000, 850, 800))
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.set_zlabel("z (mm)")


def scatter_arm3d(ax, q, tool, color, s=1.2, alpha=0.5):
    for n, w in arm_pts(q, tool):
        ax.scatter(w[:, 0] * 1e3, w[:, 1] * 1e3, w[:, 2] * 1e3, s=s, c=color if "body" not in n else "#d62728",
                   alpha=alpha, depthshade=False)


def result_of(name):
    """Recompute the worst score over the stored sequence of a station (OK / FAIL, worst clearance)."""
    t = TGT[name]
    tool = TL[t["kind"]]
    worst = (9, "", 9.0)
    for k, q in POSES[name].items():
        e = study.evaluate(q, MOUNT, tool, t["station"])
        s = study.score(e)
        if s < worst[0]:
            worst = (s, f"{k}: {e['worst']}", min(e["own"], e["oth"], e["wall"]))
    return worst


# ---------------------------------------------------------------- bench_top.png
fig, ax = plt.subplots(figsize=(11, 9.5))
for z, (x0, y0, x1, y1) in ZONES.items():
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc=COL[z], alpha=0.12, ec=COL[z], lw=1))
    ax.text(x0 + 6, y1 - 18, z, fontsize=9, color="#333", weight="bold")
for b in BOX:
    ax.add_patch(plt.Rectangle((b.lo[0] * 1e3, b.lo[1] * 1e3), (b.hi[0] - b.lo[0]) * 1e3, (b.hi[1] - b.lo[1]) * 1e3,
                               fc=COL.get(b.station, "#999"), alpha=0.35, ec="#444", lw=0.5))
ax.add_patch(plt.Rectangle((40, 40), 920, 770, fill=False, ls="--", ec="#c00", lw=1))
ax.text(45, 815, "enclosure inner faces (allocation)", color="#c00", fontsize=8)
ax.add_patch(plt.Circle((480, 400), 100, fill=False, ls=":", ec="#555"))
results = {}
for name, poses in POSES.items():
    if name == "PARK":
        continue
    t = TGT[name]
    res = result_of(name)
    results[name] = res
    ok = res[0] >= 0
    q = poses["hand-off"]
    for n, w in arm_pts(q, TL[t["kind"]]):
        ax.scatter(w[:, 0] * 1e3, w[:, 1] * 1e3, s=0.15, c="#1f77b4" if ok else "#d62728", alpha=0.08)
    p = np.array(t["p"]) * 1e3
    ax.plot(p[0], p[1], "o", ms=5, color="#2ca02c" if ok else "#d62728", mec="k", mew=0.5)
    if t["kind"] == "fork":
        d = t["dir"] if t["station"] == "PRS" else None
        if d is None:
            # heading actually used: from the hand-off flange
            f = AM.flange(q, MOUNT)
            zf = f[:3, 2]
            d = math.degrees(math.atan2(zf[1], zf[0])) - AM.FORK_CRANK / D2R
        ax.annotate("", xy=p[:2], xytext=p[:2] - 60 * np.array([math.cos(d * D2R), math.sin(d * D2R)]),
                    arrowprops=dict(arrowstyle="->", color="k", lw=1))
qp = POSES["PARK"]["park"]
for n, w in arm_pts(qp, TOOLS["fork"]):
    ax.scatter(w[:, 0] * 1e3, w[:, 1] * 1e3, s=0.3, c="#555", alpha=0.3)
from matplotlib.collections import PolyCollection  # noqa: E402
ax.add_collection(PolyCollection(CRADLE_TRIS[:, :, :2], fc="#e07b00", ec="none", alpha=0.5, zorder=3))
ax.plot(APEX[:, 0], APEX[:, 1], "kx", ms=6, zorder=4)
ax.annotate("park cradle (P07-P11):\narm seated, grey", xy=(CRADLE_TRIS[:, :, 0].max(), CRADLE_TRIS[:, :, 1].min()),
            xytext=(CRADLE_TRIS[:, :, 0].max() + 40, CRADLE_TRIS[:, :, 1].min() - 60), fontsize=8, color="#a35a00",
            arrowprops=dict(arrowstyle="->", color="#a35a00", lw=0.8))
n_ok = sum(1 for r in results.values() if r[0] >= 0)
ax.set_title(f"ARM-INT pose study, top view: {n_ok}/{len(results)} hand-offs pass the full approach / release / retreat "
             f"sequence\n(blue = arm at hand-off, red = fails; green dot = hand-off point; arrow = paddle insertion; "
             f"riser {S.RISER * 1e3:.0f} mm, PRS axis {S.PRS_AX[0] * 1e3:.0f}, {S.PRS_AX[1] * 1e3:.0f})\n"
             f"orange = park cradle (CAD export), x = seat apex, grey = arm seated at park "
             f"{[round(v, 1) for v in PARK['q_deg']]} deg (data/park.json)\n"
             f"zones and station boxes are the design-stage study scene (calcs/scene.py)", fontsize=9)
ax.set_xlim(-10, 1010); ax.set_ylim(-10, 860); ax.set_aspect("equal")
ax.set_xlabel("deck x (mm)"); ax.set_ylabel("deck y (mm)")
fig.tight_layout()
fig.savefig(HERE / "bench_top.png", dpi=110)
plt.close(fig)

# ---------------------------------------------------------------- bench_iso.png
fig = plt.figure(figsize=(12, 6.5))
for i, (name, title) in enumerate([("PRS chuck", "PRS chuck hand-off (paddle +Y, crank -30°, pitch 30°)"),
                                   ("PRS dock", "PRS dock hand-off (plate 60 mm in front of C)")]):
    ax = fig.add_subplot(1, 2, i + 1, projection="3d")
    draw_bench3d(ax)
    t = TGT[name]
    scatter_arm3d(ax, POSES[name]["hand-off"], TL[t["kind"]], "#1f77b4", s=0.8)
    r = results[name]
    ax.set_title(f"{title}\nmin clearance {r[2] * 1e3:.0f} mm", fontsize=9)
    ax.view_init(elev=28, azim=-120)
fig.tight_layout()
fig.savefig(HERE / "bench_iso.png", dpi=100)
plt.close(fig)

# ---------------------------------------------------------------- arm_paths.gif
seq_names = ["WIO cassette slot 1", "WIO prealigner", "CTS coater", "WET spin-etch", "CUR hotplate", "PRS chuck",
             "PRS dock", "RCK slot 2", "FDR feeder lane 3", "FDR up-camera"]
frames = []
q_prev = qp
for name in seq_names:
    ps = POSES[name]
    order = [k for k in ("approach", "hand-off", "release", "retreat") if k in ps]
    for k in order:
        for s in np.linspace(0, 1, 4)[1:]:
            frames.append((name, k, q_prev + s * (ps[k] - q_prev), TL[TGT[name]["kind"]]))
        q_prev = ps[k]
for s in np.linspace(0, 1, 4)[1:]:
    frames.append(("PARK", "pre-seat", q_prev + s * (Q_PRESEAT - q_prev), TOOLS["fork"]))
for s in np.linspace(0, 1, 3)[1:]:   # the 15 mm seating leg (park.json approach_mm)
    frames.append(("PARK", "seated", Q_PRESEAT + s * (qp - Q_PRESEAT), TOOLS["fork"]))
fig = plt.figure(figsize=(6.4, 5.2))
ax = fig.add_subplot(111, projection="3d")


def draw(i):
    ax.cla()
    draw_bench3d(ax, alpha=0.12)
    name, k, q, tool = frames[i]
    st = TGT[name]["station"] if name in TGT else "ARM"
    c = clearances(q, MOUNT, tool, BOX, S.WALLS, st)
    cm = min(c.values())
    scatter_arm3d(ax, q, tool, "#1f77b4" if cm > 0.01 else "#d62728", s=1.0, alpha=0.6)
    # park frames: side view square to the arm (base -> seats heads toward deck -57 deg), so the seating shows
    ax.view_init(*((20, 30) if name == "PARK" else (32, -115 + 0.6 * i)))
    ax.set_title(f"{name}: {k}   (min clearance {cm * 1e3:.0f} mm to {min(c, key=c.get)}; joint path is a\n"
                 f"straight line in joint space between solved poses, for illustration)", fontsize=8)


anim = FuncAnimation(fig, draw, frames=len(frames), interval=180)
anim.save(HERE / "arm_paths.gif", writer=PillowWriter(fps=5), dpi=60)
plt.close(fig)

# ---------------------------------------------------------------- dock_offset.png
study.MAP = study.sample_map(n_batches=3)
ax_, ay_ = S.PRS_AX
zT = S.Z_GRANITE + S.H_W + 0.0495
fig = plt.figure(figsize=(12, 6))
for i, dy in enumerate((0.0, S.DOCK_PLATE_DY)):
    t = dict(name="dock", station="PRS", kind="T", p=(ax_, ay_ - .060 - dy, zT), A=.02, dir=0, slot=False)
    b = study.best_pose(t, MOUNT)
    q = b[1]
    e = b[4]
    ax = fig.add_subplot(1, 2, i + 1, projection="3d")
    for bb in BOX:
        if bb.station == "PRS":
            ax.add_collection3d(Poly3DCollection(box_faces(bb), facecolor=COL["PRS"], edgecolor="#444",
                                                 linewidths=0.3, alpha=0.25))
    ok = min(e["own"], e["oth"]) > 0.01
    scatter_arm3d(ax, q, TOOLS["T"], "#1f77b4" if ok else "#d62728", s=1.2, alpha=0.6)
    ax.set_xlim(ax_ * 1e3 - 250, ax_ * 1e3 + 250); ax.set_ylim(ay_ * 1e3 - 350, ay_ * 1e3 + 150)
    ax.set_zlim(200, 700); ax.set_box_aspect((500, 500, 500)); ax.view_init(elev=18, azim=-150)
    ax.set_title(f"ICD-04 plate {dy * 1e3:.0f} mm in front of C: min clearance "
                 f"{min(e['own'], e['oth']) * 1e3:.0f} mm ({e['worst']})", fontsize=9)
fig.suptitle("PRS dock, vertical changer descent: the B601-DM wrist hangs ~90 mm beside the flange (URDF 54 + 37.5 mm)",
             fontsize=10)
fig.tight_layout()
fig.savefig(HERE / "dock_offset.png", dpi=100)
plt.close(fig)

# ---------------------------------------------------------------- CAD renders
import cadquery as cq  # noqa: E402


def mesh(step, loc=(0, 0, 0)):
    shp = cq.importers.importStep(str(step)).val()
    vs, tris = shp.tessellate(0.5, 0.3)
    v = np.array([[p.x + loc[0], p.y + loc[1], p.z + loc[2]] for p in vs])
    return [v[list(t)] for t in tris]


rep = json.loads((CAD / "cad_report.json").read_text())
names = sorted(n for n in rep if n.startswith("ARM-INT-P"))
fig = plt.figure(figsize=(15, 9))
gs = fig.add_gridspec(5, 4, width_ratios=[1.3, 1.6, 0.9, 0.9])
LINK_COL = {"link2": "#7f7f7f", "link3": "#2ca02c", "link4": "#17becf", "link5": "#bcbd22", "link6": "#9467bd"}
sc = PS["seat_clearance"]
for k, (span, lim, view, s_pt, al) in enumerate([
        (gs[:, 0], ((380, 730), (100, 450), (0, 700)), (14, -35), 0.6, 0.25),
        (gs[:, 1], ((550, 700), (130, 300), (290, 470)), (18, -35), 3.0, 0.55)]):
    ax = fig.add_subplot(span, projection="3d")
    if k == 0:
        ax.add_collection3d(Poly3DCollection(np.vstack([t for _, t in EXP["riser"]]), facecolor="#9aa7b8",
                                             edgecolor="#333", linewidths=0.05, alpha=0.9))
    tris = CRADLE_TRIS
    if k == 1:   # 3D axes do not clip: keep the triangles inside the close-up box
        lo_, hi_ = np.array([l for l, _ in lim]), np.array([h for _, h in lim])
        tris = tris[((tris >= lo_) & (tris <= hi_)).all(axis=(1, 2))]
    ax.add_collection3d(Poly3DCollection(tris, facecolor="#e07b00", edgecolor="#333", linewidths=0.05,
                                         alpha=0.9 if k == 0 else 0.35))
    for n, w in arm_pts(qp, TOOLS["fork"]):
        w = w * 1e3
        if k == 1:   # close-up: only the points inside the box, links coloured
            (x0, x1), (y0, y1), (z0, z1) = lim
            w = w[(w[:, 0] > x0) & (w[:, 0] < x1) & (w[:, 1] > y0) & (w[:, 1] < y1) & (w[:, 2] > z0) & (w[:, 2] < z1)]
        c = "#d62728" if "body" in n else LINK_COL.get(n, "#1f77b4") if k == 1 else "#1f77b4"
        ax.scatter(w[:, 0], w[:, 1], w[:, 2], s=s_pt, c=c, alpha=al, depthshade=False, label=n if k == 1 else None)
    ax.scatter(APEX[:, 0], APEX[:, 1], APEX[:, 2], marker="x", s=60, c="k", depthshade=False)
    for sd in PARK["seats"]:
        ax.text(*sd["apex_deck"], f"  {sd['link']} seat", fontsize=7)
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect(tuple(h - l for l, h in lim))
    ax.view_init(*view)
    ax.set_title("riser + park cradle, arm seated" if k == 0 else
                 "close-up of the two seats: link6 in P09 (low), link3 in P08 (high)", fontsize=9)
    if k == 1:
        ax.legend(fontsize=7, markerscale=3, loc="upper left")
fig.suptitle(f"ARM-INT riser 90x90x3 x {S.RISER * 1e3:.0f} mm on the FRM-BAS pedestal and park cradle (orange, CAD "
             f"export): column at deck (618, 346), P10/P11 cantilevers, P08/P09 vee heads.\nArm (URDF points) seated "
             f"at park {[round(v, 1) for v in PARK['q_deg']]} deg from data/park.json; x = seat apex; seat clearance "
             f"{sc[0]:.2f} mm ({sc[1]} to {sc[2]}); pre-seat {PARK['approach_mm']:.0f} mm above the seats",
             fontsize=9)
for i, n in enumerate(names):
    a2 = fig.add_subplot(gs[i % 5, 2 + i // 5], projection="3d")
    step = min(CAD.glob(f"{n[:11]}_*.step"))
    m = mesh(step)
    a2.add_collection3d(Poly3DCollection(m, facecolor="#c8a46f", edgecolor="#333", linewidths=0.05))
    allv = np.vstack(m)
    lo, hi = allv.min(0), allv.max(0)
    c = (lo + hi) / 2
    r = max(hi - lo) / 2
    a2.set_xlim(c[0] - r, c[0] + r); a2.set_ylim(c[1] - r, c[1] + r); a2.set_zlim(c[2] - r, c[2] + r)
    a2.set_axis_off()
    bb = rep[n]["bbox"]
    a2.set_title(f"{step.stem}\n{bb[0]:.0f} x {bb[1]:.0f} x {bb[2]:.0f} mm, {rep[n]['mass']:.0f} g", fontsize=7)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(HERE / "riser_and_parts.png", dpi=110)
plt.close(fig)
print("written: bench_top.png, bench_iso.png, arm_paths.gif, dock_offset.png, riser_and_parts.png")
for n, r in results.items():
    print(f"{n:22s} {'OK' if r[0] >= 0 else 'FAIL'}  worst {r[1]}  min clearance {r[2] * 1e3:.0f} mm")
