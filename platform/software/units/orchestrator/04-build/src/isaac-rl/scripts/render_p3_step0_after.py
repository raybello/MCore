#!/usr/bin/env python3
"""Phase 3 Step 0 (MCORE-265, ARM-INT MCORE-240 option A'): before/after and section views of the park cradle at the
CTS-SPN coater, from the CAD exports (never by hand).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC),
[MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT)

* ``img/p3_step0_before_after.png``: plan and elevation of the corner (CTS-SPN, FDR-TRY, the fork racked in RCK slot 5,
  the RCK slot 5 plate, the FRM-BAS arm pedestal and the cradle), the old cradle (``--before`` git ref, default
  ``origin/main``) beside the outboard one, intersections in red (manifold booleans, the CTS lid at 0 and 55 mm), the
  ICD-01 zones dashed.
* ``img/p3_step0_section.png``: vertical sections through the column along each cantilever (column -> link6 head,
  column -> link3 head), every part cut by the plane, the CTS lid at its full 55 mm stroke, nearest gaps noted.
* ``benchmarks/p3_step0_after.json``: the overlap volumes before and after.

    C:\\venvs\\mcore-orc\\Scripts\\python.exe scripts\\render_p3_step0_after.py   (needs manifold3d for the booleans)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import export_isaac_usd as E  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402

from mcore_isaac_rl.cell_spec import load_cell_spec  # noqa: E402

ARM_GLB = "stations/arm-station/units/arm-integration/02-design/cad/export/ARM-INT.glb"
ZONES = {"CTS zone (ICD-01 1.7)": ((440.0, 620.0), (30.0, 330.0), "tab:blue"),
         "FDR zone (ICD-01)": ((620.0, 1000.0), (0.0, 300.0), "tab:green"),
         "arm corridor (ICD-01 1.5)": ((250.0, 620.0), (0.0, 650.0), "tab:purple")}
COLOURS = {"CTS-SPN": (0.25, 0.45, 0.75), "FDR-TRY": (0.30, 0.62, 0.35), "ARM-WEE": (0.90, 0.55, 0.15),
           "ARM-RCK": (0.75, 0.40, 0.65), "FRM-BAS": (0.55, 0.50, 0.40), "ARM-INT": (0.30, 0.30, 0.30)}
LID = ("M07", "M08", "C15", "C02b")
LID_STROKE = 55.0
BOX = ((520.0, 700.0), (150.0, 480.0))
DECK_Z = 186.18                                  # bench z of the deck top (plan.md 3.1)


def _name(n: str) -> str:
    try:   # GLB node names arrive as UTF-8 bytes read as Latin-1
        return n.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return n


def unit_meshes(spec, uid: str, glb: Path | None = None) -> dict[str, trimesh.Trimesh]:
    u = next(u for u in spec.units if u.unit_id == uid)
    T = np.asarray(u.bench_transform_m)
    raw = E._load_glb_parts_m(glb) if glb is not None else E._load_unit_parts_local_m(u, spec.repo_root, CACHE)
    out = {}
    for n, v, f in raw:
        m = trimesh.Trimesh((v @ T[:3, :3].T + T[:3, 3]) * 1000.0, f)
        lo, hi = m.bounds
        if hi[0] < BOX[0][0] or lo[0] > BOX[0][1] or hi[1] < BOX[1][0] or lo[1] > BOX[1][1] or "deck_plate" in n:
            continue
        out[_name(n)] = m
    return out


def cradle(meshes: dict) -> dict:
    return {k: m for k, m in meshes.items() if "park cradle" in k}


def overlaps(cr: dict, others: dict) -> list:
    hits = []
    for (uid, a), ma in others.items():
        for dz in ((0.0, LID_STROKE) if (uid == "CTS-SPN" and a.split()[0] in LID) else (0.0,)):
            mm = ma.copy()
            mm.apply_translation([0, 0, dz])
            for b, mb in cr.items():
                lo, hi = np.maximum(mm.bounds[0], mb.bounds[0]), np.minimum(mm.bounds[1], mb.bounds[1])
                if not np.all(hi > lo) or not (mm.is_volume and mb.is_volume):
                    continue
                i = trimesh.boolean.intersection([mm, mb], engine="manifold")
                if not i.is_empty and i.volume > 1e-3:
                    hits.append((uid, a, b, dz, float(i.volume), i))
    return sorted(hits, key=lambda h: -h[4])


def nearest(cr: dict, others: dict) -> list:
    """Smallest distance per other unit to any cradle part (fcl, the CTS lid at 0 and 55 mm)."""
    import fcl

    def ob(m):
        b = fcl.BVHModel()
        b.beginModel(len(m.vertices), len(m.faces))
        b.addSubModel(np.asarray(m.vertices, float), np.asarray(m.faces, np.int64))
        b.endModel()
        return fcl.CollisionObject(b, fcl.Transform())
    co = {k: ob(m) for k, m in cr.items()}
    best = {}
    for (uid, a), ma in others.items():
        if ma.bounds[1][2] <= DECK_Z:      # under the deck plate (FRM-BAS members): not a neighbour of the cradle
            continue
        for dz in ((0.0, LID_STROKE) if (uid == "CTS-SPN" and a.split()[0] in LID) else (0.0,)):
            mm = ma.copy()
            mm.apply_translation([0, 0, dz])
            o = ob(mm)
            for k, c in co.items():
                d = fcl.distance(o, c, fcl.DistanceRequest(), fcl.DistanceResult())
                if d < best.get(uid, (9e9,))[0]:
                    best[uid] = (d, a, k)
    return sorted([(u, d, a, k) for u, (d, a, k) in best.items()], key=lambda r: r[1])


def draw(ax, others, cr, hits, i0, i1, title, col_xy=None):
    for (uid, _n), m in others.items():
        ax.add_collection(PolyCollection([t[:, [i0, i1]] for t in m.triangles], facecolors=[(*COLOURS[uid], 0.10)],
                                         edgecolors="none"))
    ax.add_collection(PolyCollection([t[:, [i0, i1]] for m in cr.values() for t in m.triangles],
                                     facecolors=[(*COLOURS["ARM-INT"], 0.30)], edgecolors="none"))
    for h in hits:
        ax.add_collection(PolyCollection([t[:, [i0, i1]] for t in h[5].triangles], facecolors=["#d62728"],
                                         edgecolors="none"))
    if i1 == 1:
        for lab, ((x0, x1), (y0, y1), c) in ZONES.items():
            ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], "--", color=c, lw=1.0, label=lab)
        ax.set_xlim(*BOX[0])
        ax.set_ylim(*BOX[1])
        if col_xy is not None:
            ax.plot(*col_xy, "k+", ms=14, mew=1.5)
            ax.annotate(f"column ({col_xy[0]:.0f}, {col_xy[1]:.0f})", col_xy, (col_xy[0] - 70, col_xy[1] + 60),
                        arrowprops={"arrowstyle": "->"}, fontsize=8)
    else:
        ax.set_xlim(*BOX[0])
        ax.set_ylim(180, 640)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("y [mm]" if i1 == 1 else "z [mm]")


def section(ax, groups, origin, direction, title, notes):
    d = np.array([direction[0], direction[1], 0.0])
    d /= np.linalg.norm(d)
    nrm = np.array([-d[1], d[0], 0.0])
    o = np.array([origin[0], origin[1], 0.0])
    for label, meshes, colour, ls in groups:
        segs = []
        for m in meshes:
            try:
                lines = trimesh.intersections.mesh_plane(m, nrm, o)
            except ValueError:
                continue
            if len(lines) == 0:
                continue
            s = (lines - o) @ d
            segs += [np.c_[s_[:, None], ln[:, 2:3]] for s_, ln in zip(s, lines)]
        if segs:
            ax.add_collection(LineCollection(segs, colors=[colour], linewidths=1.3, linestyles=ls, label=label))
    ax.set_aspect("equal")
    ax.autoscale()
    ax.set_xlabel("along the cantilever from the column axis [mm]")
    ax.set_ylabel("bench z [mm]")
    ax.set_title(title, fontsize=10)
    ax.text(0.01, 0.01, notes, transform=ax.transAxes, fontsize=7.5, family="monospace", va="bottom")
    ax.legend(loc="upper right", fontsize=7)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--before", default="origin/main")
    a = ap.parse_args(argv)
    spec = load_cell_spec()
    global CACHE
    CACHE = np.load(spec.repo_root / "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data"
                    / "step_cache.npz", allow_pickle=False)
    others = {}
    for uid in ("CTS-SPN", "FDR-TRY", "ARM-WEE", "ARM-RCK", "FRM-BAS"):
        for n, m in unit_meshes(spec, uid).items():
            others[(uid, n)] = m
    with tempfile.TemporaryDirectory(dir=spec.repo_root / ".work") as td:
        old = Path(td) / "ARM-INT_before.glb"
        old.write_bytes(subprocess.run(["git", "show", f"{a.before}:{ARM_GLB}"], cwd=spec.repo_root, check=True,
                                       capture_output=True).stdout)
        before = cradle(unit_meshes(spec, "ARM-INT", old))
    after = cradle(unit_meshes(spec, "ARM-INT"))
    hb, ha = overlaps(before, others), overlaps(after, others)
    sys.path.insert(0, str(spec.repo_root / "stations/arm-station/units/arm-integration/02-design/calcs"))
    import cradle_support as CS
    fig, axes = plt.subplots(2, 2, figsize=(13, 12.5))
    draw(axes[0, 0], others, before, hb, 0, 1, f"before ({a.before}): {len(hb)} intersections, "
         f"{sum(h[4] for h in hb):,.0f} mm³")
    draw(axes[0, 1], others, after, ha, 0, 1, f"after (outboard column): {len(ha)} intersections", CS.COL_XY)
    draw(axes[1, 0], others, before, hb, 0, 2, "before, elevation (x, z)")
    draw(axes[1, 1], others, after, ha, 0, 2, "after, elevation (x, z)")
    axes[0, 0].legend(loc="lower left", fontsize=7)
    fig.suptitle("MCORE-240 / MCORE-265 Step 0 · park cradle at the coater\nCTS-SPN blue, FDR-TRY green, fork in RCK "
                 "slot 5 orange, RCK slot 5 plate pink, FRM-BAS pedestal brown, cradle grey;\nintersections red "
                 "(CTS lid at 0 and 55 mm)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(PKG / "img" / "p3_step0_before_after.png", dpi=90)

    seats = json.loads((spec.repo_root / "stations/arm-station/units/arm-integration/02-design/calcs/data/park.json")
                       .read_text())["seats"]
    heads = {s["link"]: CS.head_centre(s)[0] for s in seats}
    cts_open = []
    for (uid, n), m in others.items():
        if uid == "CTS-SPN":
            mm = m.copy()
            if n.split()[0] in LID:
                mm.apply_translation([0, 0, LID_STROKE])
            cts_open.append(mm)
    gap = nearest(after, others)
    near = "\n".join(f"nearest {u}: {d:.1f} mm ({p[:24]} - {c.replace('ARM-INT-', '').split(' (')[0][:30]})"
                     for u, d, p, c in gap[:5])
    fig2, ax2 = plt.subplots(1, 2, figsize=(15, 7.5))
    for ax, link in ((ax2[0], "link6"), (ax2[1], "link3")):
        h = heads[link]
        L = float(np.hypot(h[0] - CS.COL_XY[0], h[1] - CS.COL_XY[1]))
        groups = [("ARM-INT cradle", list(after.values()), "k", "solid"),
                  (f"CTS-SPN, lid at {LID_STROKE:.0f} mm", cts_open, "tab:blue", "solid"),
                  ("FDR-TRY", [m for (u, _n), m in others.items() if u == "FDR-TRY"], "tab:green", "solid"),
                  ("ARM-WEE fork in RCK:5", [m for (u, _n), m in others.items() if u == "ARM-WEE"], "tab:orange",
                   "solid"),
                  ("FRM-BAS pedestal", [m for (u, _n), m in others.items() if u == "FRM-BAS"], "tab:brown", "solid")]
        section(ax, groups, CS.COL_XY, (h[0] - CS.COL_XY[0], h[1] - CS.COL_XY[1]),
                f"section along the {link} cantilever ({'P11' if link == 'link6' else 'P10'}, {L:.0f} mm)",
                near if link == "link6" else "cantilever 25 x 25 6061, column 1 x 1/8 in tube\n"
                "P10 43 mm under the head, head on a 61 mm C15 post\nP07 3/8 in on the deck grid")
    fig2.suptitle(f"MCORE-240 Step 0 · sections through the outboard column {CS.COL_XY} along each cantilever "
                  "(CAD exports, bench frame)", fontsize=11)
    fig2.tight_layout(rect=(0, 0, 1, 0.95))
    fig2.savefig(PKG / "img" / "p3_step0_section.png", dpi=90)
    (PKG / "benchmarks" / "p3_step0_after.json").write_text(json.dumps({
        "plane_items": ["MCORE-265", "MCORE-240"], "before_ref": a.before, "column_xy": CS.COL_XY,
        "before": [{"unit": u, "part": p, "cradle_part": c, "lid_dz_mm": dz, "volume_mm3": round(v, 2)}
                   for u, p, c, dz, v, _ in hb],
        "after_nearest_mm": [{"unit": u, "mm": round(d, 2), "part": p, "cradle_part": c} for u, d, p, c in gap],
        "after": [{"unit": u, "part": p, "cradle_part": c, "lid_dz_mm": dz, "volume_mm3": round(v, 2)}
                  for u, p, c, dz, v, _ in ha]}, indent=1))
    print(f"before: {len(hb)} intersections, {sum(h[4] for h in hb):,.1f} mm3; after: {len(ha)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
