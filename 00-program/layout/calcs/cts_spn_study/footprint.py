"""Top-view footprint of every part above the deck (convex hull of its xy points), per unit, for a layout."""
import sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull
import lib
from mcore_orc.twin import geometry as G

COL = {"CTS-SPN": "tab:blue", "CUR-HOT": "tab:red", "WET-EXH": "tab:cyan", "WET-BNC": "tab:green", "ARM-INT": "k",
       "ARM-RCK": "tab:purple", "ARM-WEE": "tab:pink", "WIO-CAS": "tab:olive", "WIO-PAL": "tab:olive"}

def parts(layout):
    geo = G.load_cell()
    tfs = {u: lib.rigid(*s) for u, s in (layout.get("move") or {}).items()}
    for p in geo.parts:
        if p.unit in tfs:
            m = tfs[p.unit]; p.verts = p.verts @ m[:3, :3].T + m[:3, 3]
    import fnmatch
    rm = layout.get("remove") or {}
    geo.parts = [p for p in geo.parts if not any(fnmatch.fnmatch(p.name, x) for x in rm.get(p.unit, []))]
    for unit, name, lo, hi in layout.get("add") or []:
        v, f = G.box(lo, hi); geo.parts.append(G.Part(unit, name, v, f, 0, "box"))
    return geo.parts

def draw(ax, layout, title, label=True):
    seen = set()
    for p in parts(layout):
        if p.unit in ("FRM-ENC", "FRM-BAS", "ELC-PWR", "ELC-IOB", "ELC-MCB", "ELC-TMB", "ARM-ATC") or p.verts[:, 2].max() < 187:
            continue
        xy = p.verts[:, :2]
        try:
            h = ConvexHull(xy); poly = xy[h.vertices]
        except Exception:
            continue
        c = COL.get(p.unit, "0.5")
        ax.fill(poly[:, 0], poly[:, 1], color=c, alpha=0.25, lw=0.3, ec=c)
        if label and p.unit not in seen:
            seen.add(p.unit); cx, cy = np.median(xy, 0)
    for st, h in lib.P.handoffs().items():
        x, y = h["xy"]; hd = float(h["heading"])
        ax.plot(x, y, "k*", ms=8)
        ax.arrow(x - 60 * np.cos(np.radians(hd)), y - 60 * np.sin(np.radians(hd)), 50 * np.cos(np.radians(hd)), 50 * np.sin(np.radians(hd)), width=3, color="k")
        ax.text(x + 8, y + 8, st, fontsize=7)
    ax.add_patch(plt.Circle((480, 400), 100, fill=False, ls="--"))
    ax.plot([30, 970, 970, 30, 30], [30, 30, 820, 820, 30], "k-", lw=0.8)
    ax.set_xlim(0, 1000); ax.set_ylim(0, 850); ax.set_aspect("equal"); ax.set_title(title, fontsize=9)
    ax.grid(alpha=0.3)

if __name__ == "__main__":
    layouts = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"today": {}}
    out = sys.argv[2] if len(sys.argv) > 2 else str(lib.OUT / "footprint.png")
    fig, axs = plt.subplots(1, len(layouts), figsize=(8 * len(layouts), 7))
    axs = np.atleast_1d(axs)
    for ax, (name, lay) in zip(axs, layouts.items()):
        lib.set_handoffs(lay.get("handoffs") or {})
        draw(ax, lay, name)
    fig.tight_layout(); fig.savefig(out, dpi=110)
    print(out)
