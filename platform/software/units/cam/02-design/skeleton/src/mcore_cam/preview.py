"""Job preview on the wafer map (R05): wafer outline and flat, 50 x 50 field, placement field, tiles, passes,
fiducials, dispense dots, parts and DFT arrays; optional zoom window. Needs matplotlib (extra `plots`)."""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, box

from .drc import keepouts, place_field
from .pipeline import CamResult

WAFER_R_UM = 50_000.0
FLAT_Y_UM = -47_500.0   # SEMI 100 mm primary flat 32.5 mm long -> chord at ~47.3 mm; drawn at -47.5 mm (illustrative)


def _wafer_outline():
    a = np.linspace(0, 2 * math.pi, 721)
    x, y = WAFER_R_UM * np.cos(a), WAFER_R_UM * np.sin(a)
    y = np.maximum(y, FLAT_Y_UM)
    return x / 1000, y / 1000


def plot(result: CamResult, path: str, zoom_um: tuple[float, float, float, float] | None = None,
         title: str | None = None, show_tiles: bool = True, dpi: int = 160):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    cfg, job, rec = result.cfg, result.scribe, result.record
    fig, ax = plt.subplots(figsize=(8, 8))
    if zoom_um is None:
        ax.plot(*_wafer_outline(), color="#888", lw=1)
        h = cfg.field_um / 2000
        ax.add_patch(Rectangle((-h, -h), 2 * h, 2 * h, fill=False, ec="#1f77b4", lw=1, ls="--",
                               label="patterning field 50 x 50"))
        x0, y0, x1, y1 = place_field(cfg).bounds
        ax.add_patch(Rectangle((x0 / 1000, y0 / 1000), (x1 - x0) / 1000, (y1 - y0) / 1000, fill=False,
                               ec="#2ca02c", lw=1, ls=":", label="placement field 50 x 28"))
    # copper
    for g in result.board.nets.values():
        for poly in getattr(g, "geoms", [g]):
            xs, ys = poly.exterior.xy
            ax.fill(np.array(xs) / 1000, np.array(ys) / 1000, color="#d4a017", alpha=0.55, lw=0)
    if show_tiles:
        for tl in job.tiles:
            b = tl.bounds
            ax.add_patch(Rectangle((b[0] / 1000, b[1] / 1000), (b[2] - b[0]) / 1000, (b[3] - b[1]) / 1000,
                                   fill=False, ec="#999", lw=0.4))
    lw = 0.25 if zoom_um is None else 0.5
    view = box(*zoom_um) if zoom_um is not None else None
    half = cfg.scribe.line_width_um / 2
    for tl in job.tiles:
        for p in tl.paths:
            c = "#c0392b" if p.kind == "iso" else "#6a1b9a"
            if view is not None and len(p.pts) > 1:   # zoom: draw the cleared band (true line width)
                band = LineString(p.pts).buffer(half, quad_segs=8).intersection(view)
                for poly in getattr(band, "geoms", [band]):
                    if poly.geom_type == "Polygon" and not poly.is_empty:
                        xs, ys = poly.exterior.xy
                        ax.fill(np.array(xs) / 1000, np.array(ys) / 1000, color=c, alpha=0.22, lw=0)
            ax.plot(p.pts[:, 0] / 1000, p.pts[:, 1] / 1000, color=c, lw=lw)
    for k in keepouts(result.board, cfg):
        x0, y0, x1, y1 = k.bounds
        ax.add_patch(Rectangle((x0 / 1000, y0 / 1000), (x1 - x0) / 1000, (y1 - y0) / 1000, fill=False,
                               ec="#6a1b9a", lw=0.6))
    dots = rec["dispense"]
    if dots:
        ax.scatter([d["x_um"] / 1000 for d in dots], [d["y_um"] / 1000 for d in dots], s=4, c="#7f8c8d",
                   label="dispense dots", zorder=3)
    for p in rec["placement"]:
        ax.plot(p["x_um"] / 1000, p["y_um"] / 1000, "+", color="#2ca02c", ms=6)
        if zoom_um is not None:
            ax.annotate(p["ref"], (p["x_um"] / 1000, p["y_um"] / 1000), fontsize=7, color="#2ca02c")
    for f in rec["drc"]:
        if f["severity"] == "error":
            ax.plot(f["where_um"][0] / 1000, f["where_um"][1] / 1000, "x", color="k", ms=8)
    if zoom_um is not None:
        ax.set_xlim(zoom_um[0] / 1000, zoom_um[2] / 1000)
        ax.set_ylim(zoom_um[1] / 1000, zoom_um[3] / 1000)
    ax.set_aspect("equal")
    ax.set_xlabel("Fw X (mm)")
    ax.set_ylabel("Fw Y (mm), primary flat at -Y")
    s = rec["scribe"]
    cap = (f"{s['tiles']} tiles, {s['paths']} paths, {s['scribe_length_mm'] / 1000:.2f} m scribed, "
           f"est. {s['time_s']['total'] / 60:.0f} min, tip use {100 * s['tip_use_fraction']:.1f} %, "
           f"max fine offset {s['max_fine_offset_um'] / 1000:.2f} mm")
    ax.set_title((title or f"SW-CAM job {rec['board']}") + "\n" + cap, fontsize=9)
    if zoom_um is None:
        ax.legend(loc="upper right", fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    return path
