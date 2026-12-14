"""Dispense, placement and probe jobs (R04, R11). These are position lists in Fw (um); SW-ORC sequences them
(dispense valve and nozzle vacuum are IOB commands, ICD-06 6.3, not G-code), applying the same registration.
"""
from __future__ import annotations

import math
from itertools import combinations

from shapely.geometry import Point

from .board import Board
from .config import CamConfig
from .drc import place_field, probe_keepout
from .resistance import network


def dispense_dots(board: Board, cfg: CamConfig) -> list[dict]:
    """Dots on every paste aperture: one centred dot if the aperture holds one, else a grid at dot_pitch_factor x d
    inset by d/2 from the aperture edge (PRS-T3D-R02: 100-300 um)."""
    d = cfg.dot_um
    if not 100.0 <= d <= 300.0:
        raise ValueError(f"dot {d} um outside PRS-T3D-R02 100-300 um")
    pitch = cfg.dot_pitch_factor * d
    dots = []
    for o in board.paste:
        x0, y0, x1, y1 = o.geom.bounds
        w, h = x1 - x0, y1 - y0
        nx = max(1, math.floor((w - d) / pitch) + 1)
        ny = max(1, math.floor((h - d) / pitch) + 1)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for i in range(nx):
            for j in range(ny):
                x = cx + (i - (nx - 1) / 2) * pitch
                y = cy + (j - (ny - 1) / 2) * pitch
                if o.geom.contains(Point(x, y)):
                    dots.append({"x_um": round(x, 1), "y_um": round(y, 1), "d_um": d})
    return sorted(dots, key=lambda q: (round(q["y_um"], -2), q["x_um"]))


def placement_list(board: Board, cfg: CamConfig) -> list[dict]:
    pf = place_field(cfg)
    ko = probe_keepout(board, cfg)
    out = []
    for p in board.placements:
        if p.ref.startswith(cfg.dft_ref_prefix):
            continue
        pt = Point(p.x, p.y)
        out.append({"ref": p.ref, "value": p.value, "package": p.package, "x_um": round(p.x, 1),
                    "y_um": round(p.y, 1), "rot_deg": p.rot_deg, "in_field": pf.contains(pt),
                    "clear_of_probe": not ko.contains(pt)})
    return out


def dft_map(board: Board, cfg: CamConfig) -> dict:
    """ICD-05 R7 dft_map.yaml: pad -> net, role; and the test list for SW-ORC / ELC-TMB."""
    arrays = {}
    for ref, pads in board.dft_arrays(cfg.dft_ref_prefix).items():
        fa = [sum(p.centre[0] for p in pads) / len(pads), sum(p.centre[1] for p in pads) / len(pads)]
        entries = []
        for p in pads:
            n = int(p.pin)
            col = (n - 1) % 8 + 1
            role = "guard" if col == 8 else ("force" if n <= 8 else "sense")
            used = bool(p.net) and not p.net.startswith("N$")
            entries.append({"pad": n, "net": p.net if used else None, "role": role})
        nets = sorted({e["net"] for e in entries if e["net"]})
        tests = []
        for a, b in combinations(nets, 2):
            tests.append({"test": "isolation", "nets": [a, b], "v": 10.0, "min_ohm": 1.0e7})
        for net in nets:
            npads = [e["pad"] for e in entries if e["net"] == net]
            forces = [q for q in npads if q <= 8]
            if len(forces) >= 2:   # two columns on one net: 4-wire resistance between them
                f1, f2 = forces[:2]
                nw = network(board, net, cfg=cfg)
                r = nw.resistance(f"{ref}.{f1}", f"{ref}.{f2}")
                tests.append({"test": "r4w", "net": net, "force": [f1, f2], "sense": [f1 + 8, f2 + 8],
                              "expect_ohm": round(r, 2), "tol": 0.2})
            elif len(npads) >= 2:
                tests.append({"test": "continuity", "net": net, "pads": npads, "max_ohm": 10.0})
        for f in board.extra.get("functional", []):
            tests.append({"test": "functional", **f})
        arrays[ref] = {"fa_um": [round(fa[0], 1), round(fa[1], 1)], "rotation_deg": 0, "pads": entries,
                       "tests": tests}
    return {"schema": "mcore.dft_map/1", "arrays": arrays}
