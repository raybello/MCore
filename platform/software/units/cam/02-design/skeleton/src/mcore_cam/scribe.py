"""Scribe job: tiling and seam stitching (R07), path ordering and lead-in/out (R02), estimates (R10).

The tool stays still on the optical axis; the wafer moves. The coarse stage parks once per tile and the fine stage
(+-3 mm, 50 nm) makes every scribe move inside the tile (design 4.5). A path that crosses a tile seam is cut there
and each half runs on past the seam by ``seam_overlap_factor x w``, so a small coarse step error leaves a jog but no
uncleared gap.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import LineString, box
from shapely.ops import linemerge

from .config import CamConfig
from .isolation import ScribePath, _lines


@dataclass
class Tile:
    ix: int
    iy: int
    bounds: tuple[float, float, float, float]   # nominal tile, um (Fw)
    paths: list[ScribePath] = field(default_factory=list)

    @property
    def target(self) -> tuple[float, float]:
        """Coarse target: middle of the tile's path extent, so every fine offset is <= half a tile + overlap."""
        pts = np.vstack([p.pts for p in self.paths])
        lo, hi = pts.min(0), pts.max(0)
        return float((lo[0] + hi[0]) / 2), float((lo[1] + hi[1]) / 2)

    def max_fine_offset(self) -> float:
        t = np.array(self.target)
        return float(max(np.abs(p.pts - t).max() for p in self.paths))


def seam_crossings(paths: list[ScribePath], tile: float, ox: float, oy: float) -> int:
    n = 0
    for p in paths:
        ix = np.floor((p.pts[:, 0] - ox) / tile)
        iy = np.floor((p.pts[:, 1] - oy) / tile)
        n += int(np.abs(np.diff(ix)).sum() + np.abs(np.diff(iy)).sum())
    return n


def best_grid_offset(paths: list[ScribePath], cfg: CamConfig, steps: int = 12) -> tuple[float, float]:
    """Grid origin (within one tile) with the fewest seam crossings: fewer stitches, fewer jogs."""
    t = cfg.tile_um
    cands = [i * t / steps for i in range(steps)]
    best = min((seam_crossings(paths, t, ox, 0.0), ox) for ox in cands)[1]
    besty = min((seam_crossings(paths, t, best, oy), oy) for oy in cands)[1]
    return best, besty


def tile_paths(paths: list[ScribePath], cfg: CamConfig, offset: tuple[float, float] | None = None) -> list[Tile]:
    t = cfg.tile_um
    e = cfg.scribe.seam_overlap_factor * cfg.scribe.line_width_um
    ox, oy = offset if offset is not None else best_grid_offset(paths, cfg)
    tiles: dict[tuple[int, int], Tile] = {}

    def tile(ix, iy) -> Tile:
        if (ix, iy) not in tiles:
            b = (ox + ix * t, oy + iy * t, ox + (ix + 1) * t, oy + (iy + 1) * t)
            tiles[(ix, iy)] = Tile(ix, iy, b)
        return tiles[(ix, iy)]

    for p in paths:
        ix = np.floor((p.pts[:, 0] - ox) / t).astype(int)
        iy = np.floor((p.pts[:, 1] - oy) / t).astype(int)
        if (ix == ix[0]).all() and (iy == iy[0]).all():
            tile(int(ix[0]), int(iy[0])).paths.append(p)
            continue
        ln = LineString(p.pts)
        for cx in range(ix.min(), ix.max() + 1):
            for cy in range(iy.min(), iy.max() + 1):
                b = (ox + cx * t, oy + cy * t, ox + (cx + 1) * t, oy + (cy + 1) * t)
                part = ln.intersection(box(b[0] - e, b[1] - e, b[2] + e, b[3] + e))
                if part.is_empty:
                    continue
                merged = linemerge(list(_lines(part))) if not isinstance(part, LineString) else part
                for seg in _lines(merged):
                    if seg.length < 2 * e and not seg.intersects(box(*b)):
                        continue
                    if seg.length <= 1e-6:
                        continue
                    tile(cx, cy).paths.append(ScribePath(np.asarray(seg.coords), False, p.kind, p.k))
    out = sorted((tl for tl in tiles.values() if tl.paths), key=lambda tl: (tl.iy, tl.ix if tl.iy % 2 == 0 else -tl.ix))
    return out


def order_tile(tile: Tile, start: tuple[float, float]) -> tuple[float, float]:
    """Greedy nearest neighbour from `start`; a closed ring starts at its vertex nearest the current point. Path
    direction is never reversed, so the scribe drag offset (PRS-T1S-R13) is the same on every pass of a channel."""
    todo = list(tile.paths)
    done: list[ScribePath] = []
    cur = np.array(start)
    while todo:
        best_i, best_d, best_j = 0, math.inf, 0
        for i, p in enumerate(todo):
            if p.closed:
                d = np.hypot(*(p.pts[:-1] - cur).T)
                j = int(d.argmin())
                dd = float(d[j])
            else:
                j, dd = 0, float(np.hypot(*(p.pts[0] - cur)))
            if dd < best_d:
                best_i, best_d, best_j = i, dd, j
        p = todo.pop(best_i)
        if p.closed and best_j:
            ring = p.pts[:-1]
            p = ScribePath(np.vstack([ring[best_j:], ring[:best_j], ring[best_j:best_j + 1]]), True, p.kind, p.k)
        done.append(p)
        cur = p.pts[-1]
    tile.paths = done
    return float(cur[0]), float(cur[1])


def with_overrun(p: ScribePath, length: float) -> np.ndarray:
    """Closed ring: continue past the start by `length` along the first segments (closing overrun, lead-out)."""
    if not p.closed or length <= 0:
        return p.pts
    extra = [p.pts[0]]
    acc = 0.0
    for a, b in zip(p.pts[:-1], p.pts[1:], strict=False):
        seg = float(np.hypot(*(b - a)))
        if acc + seg >= length:
            extra.append(a + (b - a) * (length - acc) / seg)
            break
        extra.append(b)
        acc += seg
    return np.vstack([p.pts, np.array(extra[1:])])


@dataclass
class ScribeJob:
    tiles: list[Tile]
    grid_offset: tuple[float, float]
    stats: dict


def touchdown_s(cfg: CamConfig) -> float:
    """Hover gap closed by the integral force loop at dz/dt = 2 pi f F/k (FW-MOT 3.4), then 4 tau settling."""
    sc = cfg.scribe
    rate = 2 * math.pi * 20.0 * (sc.force_mN * 1e-3 / sc.flexure_k_N_per_m) * 1e6   # um/s, FW-MOT 20 Hz gain
    tau = 1 / (2 * math.pi * sc.force_bw_hz)
    return sc.hover_um / rate + 4 * tau


def build_scribe_job(paths: list[ScribePath], cfg: CamConfig, offset=None) -> ScribeJob:
    offset = tuple(offset) if offset is not None else best_grid_offset(paths, cfg)
    tiles = tile_paths(paths, cfg, offset)
    cur = (0.0, 0.0)
    for tl in tiles:
        cur = order_tile(tl, cur)
    sc = cfg.scribe
    ov = 2 * sc.line_width_um
    length = travel = 0.0
    n_seg = n_paths = 0
    prev = None
    coarse_moves = 0.0
    prev_t = (0.0, 0.0)
    for tl in tiles:
        tt = tl.target
        coarse_moves += math.hypot(tt[0] - prev_t[0], tt[1] - prev_t[1])
        prev_t = tt
        prev = None
        for p in tl.paths:
            pts = with_overrun(p, ov)
            d = np.diff(pts, axis=0)
            length += float(np.hypot(d[:, 0], d[:, 1]).sum())
            n_seg += len(d)
            n_paths += 1
            if prev is not None:
                travel += float(np.hypot(*(pts[0] - prev)))
            prev = pts[-1]
    t_scribe = length / 1000 / sc.speed_mm_s
    t_stream = n_seg * cfg.cmd_time_s
    per_path_cmds = 6   # G0 travel, G1 hover, M100, G4, M101, G1 lift
    t_paths = n_paths * (touchdown_s(cfg) + per_path_cmds * cfg.cmd_time_s + 2 * (sc.lift_um / 1000) / 2.0)
    t_travel = travel / 1000 / sc.travel_mm_s
    t_tiles = len(tiles) * (cfg.coarse_settle_s + 10 * cfg.cmd_time_s) + coarse_moves / 1000 / cfg.coarse_speed_mm_s
    total = max(t_scribe, t_stream) + t_paths + t_travel + t_tiles
    stats = {
        "tiles": len(tiles), "paths": n_paths, "segments": n_seg,
        "scribe_length_mm": round(length / 1000, 3), "travel_mm": round(travel / 1000, 3),
        "max_fine_offset_um": round(max((tl.max_fine_offset() for tl in tiles), default=0.0), 1),
        "time_s": {"scribe": round(t_scribe, 1), "stream": round(t_stream, 1), "touchdowns": round(t_paths, 1),
                   "travel": round(t_travel, 1), "tiles": round(t_tiles, 1), "total": round(total, 1)},
        "tip_use_fraction": round(length / 1e6 / cfg.tip_life_m, 4),
    }
    return ScribeJob(tiles, offset, stats)


def checks(job: ScribeJob, cfg: CamConfig, is_tv1: bool = False) -> list[str]:
    msgs = []
    if job.stats["max_fine_offset_um"] > cfg.fine_limit_um:
        msgs.append(f"error: fine offset {job.stats['max_fine_offset_um']} um > {cfg.fine_limit_um} um (R07)")
    if is_tv1 and job.stats["time_s"]["total"] > cfg.tv1_time_warn_h * 3600:
        msgs.append(f"warning: TV-1 scribe {job.stats['time_s']['total'] / 3600:.2f} h > {cfg.tv1_time_warn_h} h (R17)")
    if job.stats["tip_use_fraction"] > 1.0:
        msgs.append("warning: job longer than one tip life (PRS-T1S-R07)")
    sc = cfg.scribe
    if not (1.0 <= sc.force_mN <= 20.0):
        msgs.append(f"error: force {sc.force_mN} mN outside 1-20 mN (R08)")
    if not (0.5 <= sc.speed_mm_s <= 5.0):
        msgs.append(f"error: speed {sc.speed_mm_s} mm/s outside 0.5-5 mm/s (R08)")
    return msgs
