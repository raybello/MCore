"""Thin-film DRC on the fabrication data (R01 rules, R12, R11). Every finding has a rule id, a severity and a location
in Fw (um) so the preview can mark it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from shapely.geometry import Point, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import nearest_points, unary_union

from .board import Board
from .config import CamConfig
from .isolation import local_fiducials


@dataclass
class Finding:
    rule: str
    severity: str        # "error" | "warning"
    where: tuple[float, float]
    text: str


def _pieces(g: BaseGeometry):
    return [] if g.is_empty else list(getattr(g, "geoms", [g]))


def check_width(board: Board, cfg: CamConfig) -> list[Finding]:
    """Morphological opening by the minimum width: what does not survive is narrower than the rule. Corner slivers
    of square pads (area <= 2 (1 - pi/4) r^2) and slivers thinner than 0.4 um are ignored (design 4.2)."""
    out = []
    r = cfg.min_trace_um / 2 - 0.1
    corner = 2 * (1 - 3.14159 / 4) * r * r
    for net, g in board.nets.items():
        opened = g.buffer(-r, quad_segs=cfg.quad_segs).buffer(r, quad_segs=cfg.quad_segs)
        thin = g.difference(opened).buffer(-0.2).buffer(0.2)
        for p in _pieces(thin):
            if p.area > corner:
                c = p.representative_point()
                out.append(Finding("W-MIN", "error", (c.x, c.y), f"{net}: copper narrower than {cfg.min_trace_um} um"))
    return out


def check_gap(board: Board, cfg: CamConfig) -> list[Finding]:
    out = []
    names = sorted(board.nets)
    for i, a in enumerate(names):
        ga = board.nets[a]
        for b in names[i + 1:]:
            gb = board.nets[b]
            d = ga.distance(gb)
            if d < cfg.min_gap_um - 0.05:
                pa, _ = nearest_points(ga, gb)
                sev = "error"
                out.append(Finding("G-MIN", sev, (pa.x, pa.y), f"{a}-{b}: gap {d:.1f} um < {cfg.min_gap_um} um"))
    return out


def check_power(board: Board, cfg: CamConfig) -> list[Finding]:
    """Power-net tracks >= power_trace_um; shorter necks into small pads are a warning (R03 then decides)."""
    out = []
    for o in board.copper:
        if o.kind != "track" or o.net not in cfg.power_nets or o.width >= cfg.power_trace_um - 0.5:
            continue
        (x0, y0), (x1, y1) = o.points
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        mid = ((x0 + x1) / 2, (y0 + y1) / 2)
        if length <= cfg.power_neck_max_len_um:
            out.append(Finding("P-NECK", "warning", mid, f"{o.net}: {o.width:.0f} um neck, {length:.0f} um long"))
        else:
            out.append(Finding("P-MIN", "error", mid, f"{o.net}: {o.width:.0f} < {cfg.power_trace_um} um power rule"))
    return out


def check_dft(board: Board, cfg: CamConfig) -> list[Finding]:
    """ICD-05 5.1 clearance and 5.3 net rules R1 (GND on 1/9) and R2 (VDD on 2/10 or unconnected)."""
    out = []
    for ref, pads in board.dft_arrays(cfg.dft_ref_prefix).items():
        if len(pads) != 16:
            out.append(Finding("D-PADS", "error", pads[0].centre, f"{ref}: {len(pads)} pads, ICD-05 needs 16"))
        own = {p.net for p in pads}
        others = unary_union([g for n, g in board.nets.items() if n not in own])
        for p in pads:
            if not others.is_empty and p.geom.distance(others) < cfg.dft_clearance_um - 0.05:
                out.append(Finding("D-CLR", "error", p.centre, f"{p.name}: copper within {cfg.dft_clearance_um} um"))
        byp = {int(p.pin): p.net for p in pads}
        if "GND" in board.nets and (byp.get(1) != "GND" or byp.get(9) != "GND"):
            out.append(Finding("D-R1", "error", pads[0].centre, f"{ref}: pads 1 and 9 must be GND (ICD-05 R1)"))
        vdd = byp.get(2), byp.get(10)
        if "VDD" in board.nets and any(v and not v.startswith("N$") and v != "VDD" for v in vdd):
            out.append(Finding("D-R2", "error", pads[0].centre, f"{ref}: pads 2 and 10 are VDD or unused (ICD-05 R2)"))
    return out


def keepouts(board: Board, cfg: CamConfig) -> list[BaseGeometry]:
    ko = []
    h = cfg.global_fid_keepout_um / 2
    ko += [box(x - h, y - h, x + h, y + h) for x, y in cfg.global_fiducials_um]
    h = cfg.local_fid_keepout_um / 2
    for pts in local_fiducials(board, cfg).values():
        ko += [box(x - h, y - h, x + h, y + h) for x, y in pts]
    return ko


def check_keepouts_and_field(board: Board, cfg: CamConfig) -> list[Finding]:
    out = []
    channel = board.all_copper.buffer(cfg.iso_width_um, quad_segs=8)
    for k in keepouts(board, cfg):
        if channel.intersects(k):
            c = k.centroid
            out.append(Finding("K-FID", "error", (c.x, c.y), "copper or channel in a fiducial keep-out"))
    h = cfg.field_um / 2
    fld = box(-h, -h, h, h)
    if not fld.contains(channel):
        c = channel.difference(fld).representative_point()
        out.append(Finding("F-FIELD", "error", (c.x, c.y), "copper or channel outside the 50 x 50 mm field"))
    return out


def place_field_from_geometry(nozzle_bench_mm=(0.0, -22.0), flat_dir_bench=(0.0, 1.0), coarse_half_mm=25.0,
                              field_mm=50.0) -> tuple[tuple[float, float], tuple[float, float]]:
    """Placement field in Fw from the machine geometry (Q4, design 3.1). The wafer moves, the nozzle is fixed.
    A wafer point P (Fw) sits at bench position c + R P, where c is the wafer centre relative to the optical axis
    (|c_x|, |c_y| <= coarse_half: the coarse travel centred on the axis, ICD-08 8.1, PRS-CXY-R01) and R turns Fw
    into the bench frame (Fw -Y points at the flat, ICD-03 3.1; the flat points along flat_dir_bench, decision 30).
    P is under the nozzle n when c = n - R P, so the reachable P form R^T (n - square); intersect with the field.
    Returns ((centre_x, centre_y), (size_x, size_y)) in um."""
    fx, fy = flat_dir_bench
    a = math.atan2(fy, fx) - math.atan2(-1.0, 0.0)          # rotation Fw -> bench
    ca, sa = round(math.cos(a), 12), round(math.sin(a), 12)
    nx, ny = nozzle_bench_mm
    rtn = (ca * nx + sa * ny, -sa * nx + ca * ny)  # R^T n; R^T(n - sq) = R^T n - sq (sq symmetric)
    h, f = coarse_half_mm, field_mm / 2
    reach = box(rtn[0] - h, rtn[1] - h, rtn[0] + h, rtn[1] + h)
    x0, y0, x1, y1 = reach.intersection(box(-f, -f, f, f)).bounds
    return (((x0 + x1) / 2 * 1000, (y0 + y1) / 2 * 1000), ((x1 - x0) * 1000, (y1 - y0) * 1000))


def place_field(cfg: CamConfig) -> BaseGeometry:
    (w, hgt), (cx, cy) = cfg.place_field_um, cfg.place_field_centre_um
    return box(cx - w / 2, cy - hgt / 2, cx + w / 2, cy + hgt / 2)


def probe_keepout(board: Board, cfg: CamConfig) -> BaseGeometry:
    """ICD-05 5.4: 3.0 mm on the needle-entry side (-Y of Fa) and 1.0 mm elsewhere around each array outline."""
    zones = []
    for pads in board.dft_arrays(cfg.dft_ref_prefix).values():
        x0, y0, x1, y1 = unary_union([p.geom for p in pads]).bounds
        e, o = cfg.probe_keepout_entry_um, cfg.probe_keepout_other_um
        zones.append(box(x0 - o, y0 - e, x1 + o, y1 + o))
    return unary_union(zones) if zones else box(0, 0, 0, 0)


def check_placement(board: Board, cfg: CamConfig) -> list[Finding]:
    out = []
    pf = place_field(cfg)
    ko = probe_keepout(board, cfg)
    for p in board.placements:
        if p.ref.startswith(cfg.dft_ref_prefix):
            continue
        pt = Point(p.x, p.y)
        if not pf.contains(pt):
            out.append(Finding("PL-FIELD", "error", (p.x, p.y), f"{p.ref} outside the 28 x 50 mm placement field"))
        if ko.contains(pt):
            out.append(Finding("PL-PROBE", "error", (p.x, p.y), f"{p.ref} inside the probe-card keep-out"))
    return out


def run_drc(board: Board, cfg: CamConfig) -> list[Finding]:
    return (check_width(board, cfg) + check_gap(board, cfg) + check_power(board, cfg) + check_dft(board, cfg)
            + check_keepouts_and_field(board, cfg) + check_placement(board, cfg))


def errors(findings: list[Finding]) -> list[Finding]:
    return [f for f in findings if f.severity == "error"]
