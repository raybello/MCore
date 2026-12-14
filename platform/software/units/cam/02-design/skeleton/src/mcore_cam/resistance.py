"""Trace resistance and supply drop (R03).

Each track segment is a resistor R = Rs L / w (Rs = sheet resistance, calc D2). Nodes are segment end points merged
within 1 um; an end point inside a pad or a region joins that pad's node (a pad is treated as an ideal conductor:
its own resistance is a few squares at most, design 4.6). Node voltages come from the nodal equations G v = i with
the supply or return pad as reference.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from shapely.geometry import Point

from .board import Board
from .config import CamConfig


@dataclass
class Network:
    net: str
    nodes: list[tuple[float, float]]
    pad_node: dict[str, int]
    edges: list[tuple[int, int, float]]   # (a, b, ohm)

    def solve(self, ref: str, injections: dict[str, float]) -> dict[str, float]:
        """Voltage of each named pad relative to pad `ref` when current (A) is drawn out of each injection pad
        and supplied at `ref`. Returns volts (positive = below ref for a sink)."""
        n = len(self.nodes)
        g = np.zeros((n, n))
        for a, b, r in self.edges:
            if a == b:
                continue
            c = 1.0 / max(r, 1e-9)
            g[a, a] += c
            g[b, b] += c
            g[a, b] -= c
            g[b, a] -= c
        i = np.zeros(n)
        for pad, amps in injections.items():
            i[self.pad_node[pad]] -= amps
        r0 = self.pad_node[ref]
        keep = [k for k in range(n) if k != r0]
        v = np.zeros(n)
        sub = g[np.ix_(keep, keep)]
        v[keep] = np.linalg.lstsq(sub, i[keep], rcond=None)[0]
        return {p: float(-v[k]) for p, k in self.pad_node.items()}

    def resistance(self, a: str, b: str) -> float:
        return self.solve(a, {b: 1.0})[b]


def network(board: Board, net: str, tol_um: float = 1.0, cfg: CamConfig | None = None) -> Network:
    cfg = cfg or CamConfig()
    rs = cfg.sheet_res_ohm
    nodes: list[tuple[float, float]] = []
    pads = [p for p in board.pads if p.net == net]
    regions = [o for o in board.copper if o.kind == "region" and o.net == net]
    pad_node: dict[str, int] = {}
    for p in pads:
        pad_node[p.name] = len(nodes)
        nodes.append(p.centre)
    region_node = []
    for o in regions:
        region_node.append(len(nodes))
        c = o.geom.representative_point()
        nodes.append((c.x, c.y))

    def node(xy) -> int:
        pt = Point(xy)
        for p in pads:
            if p.geom.buffer(tol_um).contains(pt):
                return pad_node[p.name]
        for o, k in zip(regions, region_node, strict=False):
            if o.geom.buffer(tol_um).contains(pt):
                return k
        for k, q in enumerate(nodes):
            if abs(q[0] - xy[0]) <= tol_um and abs(q[1] - xy[1]) <= tol_um:
                return k
        nodes.append(tuple(xy))
        return len(nodes) - 1

    tracks = [o for o in board.copper if o.kind == "track" and o.net == net]
    ends = [np.array(pt) for o in tracks for pt in o.points]
    edges = []
    for o in tracks:
        p0, p1 = np.array(o.points[0]), np.array(o.points[1])
        d = p1 - p0
        seg_len = float(np.hypot(*d))
        # split at T-junctions: other end points lying on this segment's centre line (within half its width)
        ts = {0.0: tuple(p0), 1.0: tuple(p1)}
        if seg_len > 0:
            for q in ends:
                t = float(np.dot(q - p0, d) / seg_len**2)
                if 1e-6 < t < 1 - 1e-6 and np.hypot(*(p0 + t * d - q)) <= o.width / 2:
                    ts[t] = tuple(q)
        order = sorted(ts)
        for ta, tb in zip(order[:-1], order[1:], strict=False):
            a, b = node(ts[ta]), node(ts[tb])
            edges.append((a, b, rs * seg_len * (tb - ta) / o.width))
    return Network(net, nodes, pad_node, edges)


def drop_check(board: Board, cfg: CamConfig) -> dict:
    """Supply drop at every load pin: VDD from the supply pad to each sink plus GND from each source to the return
    pad, worst case against drop_limit x supply (R03). Load currents come from the board's cam.yaml `loads`."""
    loads = board.extra.get("loads")
    if not loads:
        return {"checked": False, "reason": "no loads in cam.yaml"}
    vdd = network(board, board.pad(loads["supply"]).net, cfg=cfg)
    gnd = network(board, board.pad(loads["return"]).net, cfg=cfg)
    dv = vdd.solve(loads["supply"], loads["sinks"])
    dg = gnd.solve(loads["return"], loads["sources"])
    worst_vdd = max(dv[p] for p in loads["sinks"])
    worst_gnd = max(dg[p] for p in loads["sources"])
    total = worst_vdd + worst_gnd
    frac = total / cfg.supply_v
    return {"checked": True, "vdd_drop_v": round(worst_vdd, 4), "gnd_rise_v": round(worst_gnd, 4),
            "total_v": round(total, 4), "fraction": round(frac, 4), "ok": frac <= cfg.drop_limit}
