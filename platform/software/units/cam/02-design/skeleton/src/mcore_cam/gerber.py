"""Gerber RS-274X reader (the subset KiCad 8 writes for a single copper / paste layer) and a small writer used by the
synthetic boards. Reference: Ucamco, "The Gerber Layer Format Specification", revision 2023.08.

Supported: %FS (leading-zero omission, absolute), %MO (MM / IN), %AD with C, R, O standard apertures, D01/D02/D03,
G01/G02/G03 with G75 (multi-quadrant arcs), G36/G37 regions, %LPD/%LPC polarity, X2 object attributes %TO.N (net)
and %TO.P (pad: reference, pin), %TD. Aperture macros (%AM, KiCad round-rect pads) raise ``GerberError``; they are
04-build work (design 4.1). Coordinates are returned in micrometres.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.base import BaseGeometry


class GerberError(ValueError):
    pass


@dataclass
class Aperture:
    kind: str                 # C, R, O
    params: tuple[float, ...]  # um

    def flash(self, x: float, y: float, quad_segs: int = 24) -> BaseGeometry:
        if self.kind == "C":
            return Point(x, y).buffer(self.params[0] / 2, quad_segs=quad_segs)
        w, h = self.params[0], self.params[1]
        if self.kind == "R":
            return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        r = min(w, h) / 2  # obround
        if w >= h:
            return LineString([(x - w / 2 + r, y), (x + w / 2 - r, y)]).buffer(r, quad_segs=quad_segs)
        return LineString([(x, y - h / 2 + r), (x, y + h / 2 - r)]).buffer(r, quad_segs=quad_segs)

    @property
    def width(self) -> float:
        return self.params[0] if self.kind == "C" else min(self.params[0], self.params[1])


@dataclass
class GerberObject:
    kind: str                       # "track", "flash", "region"
    geom: BaseGeometry              # filled shape, um
    polarity: str = "D"             # D dark, C clear
    net: str | None = None
    pad: tuple[str, str] | None = None   # (reference, pin)
    points: list[tuple[float, float]] = field(default_factory=list)  # track: [start, end]; flash: [centre]
    width: float = 0.0              # track width (um)


@dataclass
class GerberLayer:
    objects: list[GerberObject]
    attributes: dict[str, str]


_COORD = re.compile(r"([XYIJ])([+-]?\d+)")


def _arc_points(p0, p1, centre, cw: bool, tol_um: float = 0.02):
    cx, cy = centre
    a0 = math.atan2(p0[1] - cy, p0[0] - cx)
    a1 = math.atan2(p1[1] - cy, p1[0] - cx)
    r = math.hypot(p0[0] - cx, p0[1] - cy)
    if cw:
        while a1 >= a0:
            a1 -= 2 * math.pi
    else:
        while a1 <= a0:
            a1 += 2 * math.pi
    sweep = abs(a1 - a0)
    if r <= tol_um:
        return [p1]
    step = 2 * math.acos(max(-1.0, 1 - tol_um / r))
    n = max(2, math.ceil(sweep / step))
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n))
            for k in range(1, n + 1)]


def parse(text: str, quad_segs: int = 24) -> GerberLayer:
    """Parse Gerber text into filled objects (um)."""
    fmt = None
    scale = None  # um per unit
    apertures: dict[int, Aperture] = {}
    cur_ap: int | None = None
    x = y = 0.0
    interp = "G01"
    polarity = "D"
    attrs: dict[str, str] = {}
    obj_net: str | None = None
    obj_pad: tuple[str, str] | None = None
    in_region = False
    region_pts: list[tuple[float, float]] = []
    regions: list[list[tuple[float, float]]] = []
    objs: list[GerberObject] = []

    def num(s: str) -> float:
        if fmt is None or scale is None:
            raise GerberError("coordinate before %FS/%MO")
        return int(s) / 10 ** fmt * scale

    # split into extended (%...%) and word (...*) commands
    tokens = re.findall(r"%[^%]*%|[^%*\s][^%*]*\*", text)
    for tok in tokens:
        if tok.startswith("%"):
            for body in [b for b in tok.strip("%").split("*") if b.strip()]:
                b = body.strip()
                if b.startswith("FS"):
                    m = re.match(r"FSLAX(\d)(\d)Y(\d)(\d)", b)
                    if not m:
                        raise GerberError(f"unsupported format {b}")
                    fmt = int(m.group(2))
                elif b.startswith("MO"):
                    scale = {"MOMM": 1000.0, "MOIN": 25400.0}.get(b)
                    if scale is None:
                        raise GerberError(f"unsupported unit {b}")
                elif b.startswith("AD"):
                    m = re.match(r"ADD(\d+)([A-Za-z_]+),?([\dX.]*)", b)
                    if not m:
                        raise GerberError(f"bad aperture {b}")
                    kind = m.group(2)
                    if kind not in ("C", "R", "O"):
                        raise GerberError(f"aperture macro {kind} not supported (design 4.1)")
                    vals = tuple(float(v) * (scale or 1000.0) for v in m.group(3).split("X") if v)
                    apertures[int(m.group(1))] = Aperture(kind, vals)
                elif b.startswith("AM"):
                    raise GerberError("aperture macros not supported (design 4.1)")
                elif b.startswith("LP"):
                    polarity = b[2]
                elif b.startswith("TO.N"):
                    obj_net = b.split(",", 1)[1] if "," in b else None
                elif b.startswith("TO.P"):
                    parts = b.split(",")
                    obj_pad = (parts[1], parts[2]) if len(parts) >= 3 else None
                elif b.startswith("TD"):
                    obj_net, obj_pad = None, None
                elif b.startswith("TF."):
                    k, _, v = b[3:].partition(",")
                    attrs[k] = v
            continue
        w = tok[:-1].strip()
        if w.startswith("G04") or w == "":
            continue
        if w in ("M02", "M00"):
            break
        if w == "G36":
            in_region, region_pts = True, []
            continue
        if w == "G37":
            if len(region_pts) >= 3:
                regions.append(region_pts)
            for pts in regions:
                objs.append(GerberObject("region", Polygon(pts).buffer(0), polarity, obj_net, obj_pad))
            in_region, regions, region_pts = False, [], []
            continue
        if w == "G75" or w == "G74":
            continue
        m = re.match(r"^(G0[123])", w)
        if m:
            interp = m.group(1)
            w = w[3:]
            if not w:
                continue
        m = re.match(r"^D(\d+)$", w)
        if m and int(m.group(1)) >= 10:
            cur_ap = int(m.group(1))
            continue
        coords = dict((k, num(v)) for k, v in _COORD.findall(w))
        dm = re.search(r"D0([123])$", w)
        if not dm:
            raise GerberError(f"unsupported word {w}")
        op = int(dm.group(1))
        nx, ny = coords.get("X", x), coords.get("Y", y)
        if op == 2:
            if in_region and len(region_pts) >= 3:
                regions.append(region_pts)
            region_pts = [(nx, ny)] if in_region else []
        elif op == 1:
            if interp == "G01":
                seg = [(nx, ny)]
            else:
                c = (x + coords.get("I", 0.0), y + coords.get("J", 0.0))
                seg = _arc_points((x, y), (nx, ny), c, cw=(interp == "G02"))
            if in_region:
                if not region_pts:
                    region_pts = [(x, y)]
                region_pts.extend(seg)
            else:
                if cur_ap is None:
                    raise GerberError("D01 without aperture")
                ap = apertures[cur_ap]
                pts = [(x, y)] + seg
                geom = LineString(pts).buffer(ap.width / 2, quad_segs=quad_segs)
                objs.append(GerberObject("track", geom, polarity, obj_net, obj_pad, [pts[0], pts[-1]], ap.width))
        else:  # D03 flash
            if cur_ap is None:
                raise GerberError("D03 without aperture")
            objs.append(GerberObject("flash", apertures[cur_ap].flash(nx, ny, quad_segs), polarity, obj_net,
                                     obj_pad, [(nx, ny)]))
        x, y = nx, ny
    return GerberLayer(objs, attrs)


class GerberWriter:
    """Minimal RS-274X X2 writer (mm, 4.6 format) for synthetic boards and tests."""

    def __init__(self, function: str = "Copper,L1,Top"):
        self._ap: dict[tuple, int] = {}
        self._body: list[str] = []
        self._head = ["%TF.GenerationSoftware,MCore,SW-CAM synth,0.1*%", f"%TF.FileFunction,{function}*%",
                      "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%"]
        self._attr: tuple | None = None

    @staticmethod
    def _c(v_um: float) -> str:
        return str(round(v_um * 1000))  # um -> 1e-6 mm units

    def _aperture(self, kind: str, *dims_um: float) -> int:
        key = (kind, *[round(d, 4) for d in dims_um])
        if key not in self._ap:
            code = 10 + len(self._ap)
            self._ap[key] = code
            dims = "X".join(f"{d / 1000:.6f}" for d in dims_um)
            self._head.append(f"%ADD{code}{kind},{dims}*%")
        self._body.append(f"D{self._ap[key]}*")
        return self._ap[key]

    def _attrs(self, net: str | None, pad: tuple[str, str] | None):
        key = (net, pad)
        if key == self._attr:
            return
        self._body.append("%TD*%")
        if pad:
            self._body.append(f"%TO.P,{pad[0]},{pad[1]}*%")
        if net:
            self._body.append(f"%TO.N,{net}*%")
        self._attr = key

    def track(self, pts, width_um: float, net: str | None = None):
        self._attrs(net, None)
        self._aperture("C", width_um)
        (x0, y0), rest = pts[0], pts[1:]
        self._body.append(f"X{self._c(x0)}Y{self._c(y0)}D02*")
        for x1, y1 in rest:
            self._body.append(f"X{self._c(x1)}Y{self._c(y1)}D01*")

    def flash(self, x: float, y: float, kind: str, dims_um, net: str | None = None, pad=None):
        self._attrs(net, pad)
        self._aperture(kind, *dims_um)
        self._body.append(f"X{self._c(x)}Y{self._c(y)}D03*")

    def region(self, pts, net: str | None = None):
        self._attrs(net, None)
        self._body.append("G36*")
        self._body.append(f"X{self._c(pts[0][0])}Y{self._c(pts[0][1])}D02*")
        for x1, y1 in list(pts[1:]) + [pts[0]]:
            self._body.append(f"G01X{self._c(x1)}Y{self._c(y1)}D01*")
        self._body.append("G37*")

    def text(self) -> str:
        return "\n".join(self._head + self._body + ["%TD*%", "M02*"]) + "\n"
