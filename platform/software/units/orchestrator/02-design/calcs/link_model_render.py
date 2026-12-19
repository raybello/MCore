"""Before/after render of the twin's link model against the B601-DM vendor mesh (MCORE-271).

    python calcs/link_model_render.py [link2]      # writes 04-build/img/twin_link_model_<link>.png

Before (left): the twin's old link check bodies, the hull grown radially from the centroid and the ARM-INT point
spheres (inscribed radius max(r, 1 mm)), with the vendor surface coloured by how far it lies outside every sphere.
After (right): the check hull of mcore_orc/twin/linkmodel.py (convex hull of the icospheres and the vendor vertices),
which encloses both. Plan (x-y) and side (x-z) projections in the link frame, mm.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from scipy.spatial import ConvexHull, cKDTree  # noqa: E402

HERE = Path(__file__).resolve().parent
ORC = HERE.parent / "orc"
sys.path.insert(0, str(ORC))

from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc.twin import linkmodel  # noqa: E402
from mcore_orc.twin.selfcol import DATA as VENDOR  # noqa: E402

OUT = HERE.parents[1] / "04-build" / "img"


def old_hull(P: np.ndarray) -> np.ndarray:
    """The pre-MCORE-271 link hull: convex hull of the point centres grown radially by the largest point radius."""
    import trimesh

    h = trimesh.convex.convex_hull(P[:, :3] * 1000.0)
    v = np.asarray(h.vertices)
    d = v - v.mean(0)
    return v + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) * float(P[:, 3].max()) * 1000.0


def main() -> None:
    ln = sys.argv[1] if len(sys.argv) > 1 else "link2"
    P = K.link_points()[ln]
    c, r = P[:, :3] * 1000.0, np.maximum(P[:, 3] * 1000.0, 1.0)
    z = np.load(VENDOR)
    v, f = z[f"{ln}::v"].astype(float), z[f"{ln}::f"].astype(np.int64)
    lm = linkmodel.load()
    H = lm[f"{ln}::hull_v"]
    s = linkmodel.surface_samples(v, f, 1.0)
    dd, ii = cKDTree(c).query(s, k=min(32, len(c)))
    ex = (dd - r[ii]).min(1)
    out = ex > 0
    G = float(lm[f"{ln}::gap"])
    oh = old_hull(P)
    fig, axes = plt.subplots(2, 2, figsize=(15, 9.5))
    for row, (i0, i1, name) in enumerate(((0, 1, "plan x-y"), (0, 2, "side x-z"))):
        for col in (0, 1):
            ax = axes[row, col]
            tri = v[f][:, :, [i0, i1]]
            ax.add_collection(PolyCollection(tri, facecolors=[(0.35, 0.45, 0.6, 0.06)], edgecolors="none"))
            for (x, y_), rr in zip(c[:, [i0, i1]], r):
                ax.add_patch(plt.Circle((x, y_), rr, fill=False, lw=0.3, color="0.55"))
            if col == 0:
                p2 = oh[:, [i0, i1]]
                hv = p2[ConvexHull(p2).vertices]
                ax.fill(hv[:, 0], hv[:, 1], fill=False, ec="#e8a317", lw=1.6, label="old check hull (grown radially)")
                sc = ax.scatter(s[out, i0], s[out, i1], c=ex[out], cmap="Reds", vmin=0, vmax=max(1.0, ex.max()), s=2)
                if row == 0:
                    fig.colorbar(sc, ax=ax, label="vendor surface outside every point sphere [mm]")
                k = int(np.argmax(ex))
                ax.plot(s[k, i0], s[k, i1], "kx", ms=10, mew=2, label=f"worst {ex[k]:.1f} mm")
            else:
                p2 = H[:, [i0, i1]]
                hv = p2[ConvexHull(p2).vertices]
                ax.fill(hv[:, 0], hv[:, 1], fill=False, ec="#2b8a3e", lw=1.8,
                        label="new check hull (spheres + vendor vertices)")
            ax.set_aspect("equal")
            ax.autoscale_view()
            ax.set_xlabel(f"{'xyz'[i0]} [mm]")
            ax.set_ylabel(f"{'xyz'[i1]} [mm]")
            ax.set_title(f"{'before' if col == 0 else 'after'} · {name}", fontsize=10)
            ax.legend(fontsize=7, loc="upper right")
    fig.suptitle(f"MCORE-271 · twin {ln}: point spheres (grey), vendor mesh (blue). Vendor surface outside the spheres\n"
                 f"up to {ex.max():.1f} mm (gap incl. sampling and {float(lm[f'{ln}::dev']):.2f} mm decimation: "
                 f"{G:.1f} mm).\nAfter: the check hull encloses both; wherever it is under the rule the point model and the "
                 "vendor mesh are both measured.", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"twin_link_model_{ln}.png", dpi=95)
    print(f"wrote {OUT / f'twin_link_model_{ln}.png'}: {int(out.sum())} of {len(s)} samples outside, worst {ex.max():.2f}")


if __name__ == "__main__":
    main()
