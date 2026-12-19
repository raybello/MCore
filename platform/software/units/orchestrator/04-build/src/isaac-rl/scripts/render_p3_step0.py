#!/usr/bin/env python3
"""Phase 3 Step 0 (MCORE-265): render the CTS-SPN / ARM-INT park-cradle overlap from the CAD exports.

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Loads both units' ADR-0018 exports (GLB) in the bench frame (placements.yaml, as the USD exporter does), intersects
every CTS-SPN part with every park-cradle part (manifold booleans), and draws plan and elevation views with the
intersections in red, plus the ICD-01 1.7 CTS zone outline. Writes ``img/p3_step0_cts_cradle_overlap.png`` and
``benchmarks/p3_step0_overlap.json``. The "after" renders and the lid stroke GIF follow the owner's choice of fix.

    C:\\venvs\\mcore-orc\\Scripts\\python.exe scripts\\render_p3_step0.py   (needs manifold3d for the booleans)
"""
from __future__ import annotations

import json
import sys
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
from matplotlib.collections import PolyCollection  # noqa: E402

from mcore_isaac_rl.cell_spec import load_cell_spec  # noqa: E402

CTS_ZONE = ((440.0, 620.0), (30.0, 330.0))      # ICD-01 1.7 (in effect), x and y bench mm


def bench_meshes(spec, unit_id: str) -> dict[str, trimesh.Trimesh]:
    u = next(u for u in spec.units if u.unit_id == unit_id)
    T = np.asarray(u.bench_transform_m)
    out = {}
    for n, v, f in E._load_unit_parts_local_m(u, spec.repo_root, None):
        try:   # GLB node names arrive as UTF-8 bytes read as Latin-1 ("Ã\x98" for "Ø")
            n = n.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
        out[n] = trimesh.Trimesh((v @ T[:3, :3].T + T[:3, 3]) * 1000.0, f)   # merged vertices: watertight parts
    return out


def main() -> None:
    spec = load_cell_spec()
    cts = bench_meshes(spec, "CTS-SPN")
    arm = {k: m for k, m in bench_meshes(spec, "ARM-INT").items() if "park cradle" in k}
    hits = []
    for a, ma in cts.items():
        for b, mb in arm.items():
            lo, hi = np.maximum(ma.bounds[0], mb.bounds[0]), np.minimum(ma.bounds[1], mb.bounds[1])
            if not np.all(hi > lo) or not (ma.is_volume and mb.is_volume):
                continue
            i = trimesh.boolean.intersection([ma, mb], engine="manifold")
            if not i.is_empty and i.volume > 1e-3:
                hits.append((a, b, float(i.volume), i))
    hits.sort(key=lambda h: -h[2])
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.4))
    for ax, (i0, i1), title in ((axes[0], (0, 1), "plan (bench x, y)"), (axes[1], (0, 2), "elevation (x, z)")):
        for meshes, col in ((cts, (0.25, 0.45, 0.75, 0.10)), (arm, (0.55, 0.55, 0.55, 0.22))):
            polys = [t[:, [i0, i1]] for m in meshes.values() for t in m.triangles]
            ax.add_collection(PolyCollection(polys, facecolors=[col], edgecolors="none"))
        for _a, _b, _v, i in hits:
            ax.add_collection(PolyCollection([t[:, [i0, i1]] for t in i.triangles], facecolors=["#d62728"],
                                             edgecolors="none"))
        if i0 == 0 and i1 == 1:
            (x0, x1), (y0, y1) = CTS_ZONE
            ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], "b--", lw=1.2, label="ICD-01 1.7 CTS zone")
            ax.set_xlim(420, 660)
            ax.set_ylim(40, 340)
            ax.legend(loc="upper left", fontsize=8)
        else:
            ax.set_xlim(420, 660)
            ax.set_ylim(180, 800)
        ax.set_aspect("equal")
        ax.set_title(title)
        ax.set_xlabel("x [mm]")
    axes[0].set_ylabel("y [mm]")
    axes[1].set_ylabel("z [mm]")
    txt = "\n".join(f"{a.split(' (')[0][:34]} x {b.replace('ARM-INT-', '').split(' (')[0][:34]}: {v:,.0f} mm3"
                    for a, b, v, _ in hits[:9])
    fig.text(0.5, 0.01, txt, ha="center", va="bottom", fontsize=7.5, family="monospace")
    fig.suptitle("MCORE-265 Step 0 · CTS-SPN (blue) vs ARM-INT park cradle (grey): intersections in red "
                 "(CAD exports in the bench frame)", fontsize=11)
    fig.tight_layout(rect=(0, 0.17, 1, 0.95))
    fig.savefig(PKG / "img" / "p3_step0_cts_cradle_overlap.png", dpi=100)
    (PKG / "benchmarks" / "p3_step0_overlap.json").write_text(json.dumps({
        "plane_item": "MCORE-265", "cts_zone_icd01_1_7": CTS_ZONE,
        "overlaps_mm3": [{"cts_part": a, "cradle_part": b, "volume_mm3": round(v, 2)} for a, b, v, _ in hits],
        "cradle_bounds_mm": [np.min([m.bounds[0] for m in arm.values()], 0).round(1).tolist(),
                             np.max([m.bounds[1] for m in arm.values()], 0).round(1).tolist()]}, indent=1))
    for a, b, v, _ in hits:
        print(f"{v:10.1f}  {a} x {b}")


if __name__ == "__main__":
    main()
