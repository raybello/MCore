"""Multi-pass isolation channels (R02, R06) and scribed fiducials (R01, ICD-05 5.2 / 5.5).

Pass k of a channel is the boundary of the copper grown by d_k = w/2 + k p (k = 0 .. n-1): every point of that
contour is exactly d_k from the nearest copper, so pass k clears the band [d_k - w/2, d_k + w/2] and the passes
together clear [0, W_iso]. Where two nets are closer than 2 W_iso the grown regions merge and the contours vanish
inside the gap, so the whole design gap is cleared. DFT pads get the wider ICD-05 channel. As a guard, any part of a
contour closer than w/2 - tolerance to copper is cut away (it can only occur next to DFT pads, design 4.3).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from .board import Board
from .config import CamConfig


@dataclass
class ScribePath:
    pts: np.ndarray          # (N, 2) um, Fw
    closed: bool
    kind: str                # "iso" or "fid"
    k: int = 0               # pass index inside its channel

    @property
    def length(self) -> float:
        d = np.diff(self.pts, axis=0)
        return float(np.hypot(d[:, 0], d[:, 1]).sum())


def _rings(geom: BaseGeometry):
    polys = getattr(geom, "geoms", [geom])
    for p in polys:
        if isinstance(p, Polygon) and not p.is_empty:
            yield p.exterior
            yield from p.interiors


def _lines(geom: BaseGeometry):
    if geom.is_empty:
        return
    if isinstance(geom, LineString):
        yield geom
    elif isinstance(geom, MultiLineString) or hasattr(geom, "geoms"):
        for g in geom.geoms:
            yield from _lines(g)


def dft_copper(board: Board, cfg: CamConfig) -> BaseGeometry:
    pads = [p.geom for p in board.pads if p.ref.startswith(cfg.dft_ref_prefix)]
    return unary_union(pads) if pads else Polygon()


def isolation_passes(board: Board, cfg: CamConfig) -> list[ScribePath]:
    w = cfg.scribe.line_width_um
    tol = cfg.geom_tol_um
    copper = board.all_copper
    dft = dft_copper(board, cfg)
    n_std, p_std = cfg.pass_count(cfg.iso_width_um)
    n_dft, p_dft = cfg.pass_count(cfg.iso_width_dft_um)
    guard = copper.buffer(w / 2 - 0.1, quad_segs=cfg.quad_segs)
    out: list[ScribePath] = []
    for k in range(max(n_std, n_dft if not dft.is_empty else 0)):
        parts = []
        d_std = w / 2 + min(k, n_std - 1) * p_std
        parts.append(copper.buffer(d_std, quad_segs=cfg.quad_segs))
        if not dft.is_empty and k < n_dft:
            parts.append(dft.buffer(w / 2 + k * p_dft, quad_segs=cfg.quad_segs))
        if k >= n_std and dft.is_empty:
            break
        region = unary_union(parts)
        for ring in _rings(region):
            ring = LineString(ring.coords)
            if k >= n_std:  # outer DFT passes: keep only the parts that do not repeat the last standard pass
                ring = ring.difference(copper.buffer(d_std + p_dft / 2, quad_segs=cfg.quad_segs))
            hit = ring.intersects(guard)
            pieces = _lines(ring.difference(guard)) if hit else _lines(ring)
            for ln in pieces:
                ln = ln.simplify(tol, preserve_topology=False)
                if ln.length < w:
                    continue
                pts = np.asarray(ln.coords, dtype=float)
                closed = bool(np.allclose(pts[0], pts[-1]))
                if closed and LineString(pts).is_ring and _signed_area(pts) < 0:
                    pts = pts[::-1]
                out.append(ScribePath(pts, closed, "iso", k))
    return out


def _signed_area(pts: np.ndarray) -> float:
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


def cross_passes(centre: tuple[float, float], arm_um: float, cfg: CamConfig) -> list[ScribePath]:
    """A scribed cross: two bars of length 2*arm and width fid_line_um, each filled with parallel passes."""
    n, p = cfg.pass_count(cfg.fid_line_um)
    w = cfg.scribe.line_width_um
    cx, cy = centre
    offs = [-(cfg.fid_line_um - w) / 2 + i * p for i in range(n)]
    half = arm_um - w / 2
    out = []
    for i, o in enumerate(offs):
        out.append(ScribePath(np.array([[cx - half, cy + o], [cx + half, cy + o]]), False, "fid", i))
    for i, o in enumerate(offs):
        out.append(ScribePath(np.array([[cx + o, cy - half], [cx + o, cy + half]]), False, "fid", i))
    return out


def local_fiducials(board: Board, cfg: CamConfig) -> dict[str, list[tuple[float, float]]]:
    """F1 = Fa + (+1500, -400) um, F2 = Fa + (-1500, +400) um (ICD-05 5.2); Fa = centre of the 16 pads (0 deg)."""
    out = {}
    for ref, pads in board.dft_arrays(cfg.dft_ref_prefix).items():
        c = np.mean([p.centre for p in pads], axis=0)
        out[ref] = [(c[0] + 1500.0, c[1] - 400.0), (c[0] - 1500.0, c[1] + 400.0)]
    return out


def fiducial_passes(board: Board, cfg: CamConfig, include_global: bool = True) -> list[ScribePath]:
    out: list[ScribePath] = []
    if include_global:
        for c in cfg.global_fiducials_um:
            out += cross_passes(c, cfg.global_fid_arm_um, cfg)
    for pts in local_fiducials(board, cfg).values():
        for c in pts:
            out += cross_passes(c, cfg.local_fid_arm_um, cfg)
    return out
