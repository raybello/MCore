"""Board model: copper objects grouped into nets, pads, paste apertures and placements, all in the wafer frame Fw (um).

Inputs (design 4.1): copper Gerber X2, paste Gerber, KiCad ASCII position file (.pos), and the board's cam.yaml
(load currents, functional tests, overrides). Gerber and .pos coordinates are relative to the template's
auxiliary origin; ``CamConfig.design_origin_um`` is where Fw's origin lies in those coordinates.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from shapely import affinity
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from .config import CamConfig
from .gerber import GerberLayer, GerberObject, parse


@dataclass
class Pad:
    ref: str
    pin: str
    net: str
    centre: tuple[float, float]
    geom: BaseGeometry

    @property
    def name(self) -> str:
        return f"{self.ref}.{self.pin}"


@dataclass
class Placement:
    ref: str
    value: str
    package: str
    x: float
    y: float
    rot_deg: float
    side: str = "top"


@dataclass
class Board:
    name: str
    copper: list[GerberObject]
    nets: dict[str, BaseGeometry]
    pads: list[Pad]
    paste: list[GerberObject] = field(default_factory=list)
    placements: list[Placement] = field(default_factory=list)
    extra: dict = field(default_factory=dict)   # cam.yaml content: loads, tests

    @property
    def all_copper(self) -> BaseGeometry:
        return unary_union(list(self.nets.values()))

    def pad(self, name: str) -> Pad:
        for p in self.pads:
            if p.name == name:
                return p
        raise KeyError(name)

    def dft_arrays(self, prefix: str = "DFT") -> dict[str, list[Pad]]:
        out: dict[str, list[Pad]] = {}
        for p in self.pads:
            if p.ref.startswith(prefix):
                out.setdefault(p.ref, []).append(p)
        for v in out.values():
            v.sort(key=lambda p: int(p.pin))
        return out


def parse_pos(text: str) -> list[Placement]:
    """KiCad ASCII footprint position file: '# Ref Val Package PosX PosY Rot Side', mm."""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        f = s.split()
        if len(f) < 7:
            raise ValueError(f"bad .pos line: {line}")
        out.append(Placement(f[0], f[1], f[2], float(f[3]) * 1000, float(f[4]) * 1000, float(f[5]), f[6]))
    return out


def _shift(geom: BaseGeometry, dx: float, dy: float) -> BaseGeometry:
    return affinity.translate(geom, dx, dy) if (dx or dy) else geom


def build_board(name: str, copper: GerberLayer | str, paste: GerberLayer | str | None = None,
                pos: str | None = None, extra: dict | None = None, cfg: CamConfig | None = None) -> Board:
    cfg = cfg or CamConfig()
    if isinstance(copper, str):
        copper = parse(copper, cfg.quad_segs)
    if isinstance(paste, str):
        paste = parse(paste, cfg.quad_segs)
    dx, dy = -cfg.design_origin_um[0], -cfg.design_origin_um[1]
    objs: list[GerberObject] = []
    for o in copper.objects:
        o.geom = _shift(o.geom, dx, dy)
        o.points = [(px + dx, py + dy) for px, py in o.points]
        objs.append(o)
    dark = [o for o in objs if o.polarity == "D"]
    clear = unary_union([o.geom for o in objs if o.polarity == "C"]) if any(o.polarity == "C" for o in objs) else None
    nets: dict[str, list[BaseGeometry]] = {}
    unnamed: list[GerberObject] = []
    for o in dark:
        if o.net:
            nets.setdefault(o.net, []).append(o.geom)
        else:
            unnamed.append(o)
    merged = {k: unary_union(v) for k, v in nets.items()}
    if unnamed:  # no X2 net attribute: connected components become nets N$1, N$2 ...
        comp = unary_union([o.geom for o in unnamed])
        parts = list(getattr(comp, "geoms", [comp]))
        for i, g in enumerate(sorted(parts, key=lambda g: (g.bounds[0], g.bounds[1])), 1):
            merged[f"N${i}"] = g
        for o in unnamed:
            c = o.geom.representative_point()
            o.net = next(k for k, g in merged.items() if k.startswith("N$") and g.intersects(c))
    if clear is not None:
        merged = {k: g.difference(clear) for k, g in merged.items()}
    pads = []
    for o in dark:
        if o.kind == "flash" and o.pad:
            pads.append(Pad(o.pad[0], o.pad[1], o.net or "", o.points[0], o.geom))
    paste_objs = []
    if paste is not None:
        for o in paste.objects:
            o.geom = _shift(o.geom, dx, dy)
            o.points = [(px + dx, py + dy) for px, py in o.points]
            paste_objs.append(o)
    places = []
    for p in parse_pos(pos) if pos else []:
        p.x, p.y = p.x + dx, p.y + dy
        places.append(p)
    return Board(name, objs, merged, pads, paste_objs, places, dict(extra or {}))


def nearest_pad(board: Board, xy: tuple[float, float]) -> Pad | None:
    pt = Point(xy)
    best = min(board.pads, key=lambda p: p.geom.distance(pt), default=None)
    return best


def bbox_um(geom: BaseGeometry) -> np.ndarray:
    return np.array(geom.bounds)
