"""The provable margin gate of the Phase 4 policy: S, the arm's largest point displacement per radian of joint offset.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The policy commands reference(s) + offset, |offset_j| <= b for every joint (Chebyshev). The gate keeps
``S x b <= the reference's margin``, so no offset can take any moving point further toward an obstacle than the
reference's clearance (coordinator decision 2026-12-20, option A).

**Bound, valid in every configuration.** Joint j rotates everything distal to it about an axis through the origin O_j
of link j's frame (``kinematics.fk_frames``). A rotation by d moves a point at distance rho from the axis by the chord
2 rho sin(d / 2) <= rho |d|. Changing the joints one at a time (telescoping), a point moves by at most
sum_j r_j |d_j| <= S |d|_inf, S = sum_j r_j, where r_j bounds the distance from O_j to any point joint j moves:

    r_j = max over bodies B carried by link k >= j of  (sum_{i=j}^{k-1} |O_{i+1} - O_i|)  +  rho_B

with rho_B the largest distance of B's vertices from its frame's origin O_k, plus the body's surface deviation. The
link offsets |O_{i+1} - O_i| and rho_B are rigid, so one pose gives them. The bodies are every link, and on link 6
every tool body of the twin: fork, neck, tines, wafer on the paddle, the docking-tool and tool-none cylinders.
(Distance to the axis <= distance to O_j by the triangle inequality.)

``check(n)`` measures it: random poses within the joint limits and random offsets up to 2 deg, every vertex of every
moving body (all tool states); the largest displacement never exceeds S |d|_inf.

    python bench/gate_bound.py --json <isaac-rl>/benchmarks/p4_gate_bound.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

TOOL_STATES = (("fork", True), ("fork", False), (None, False), ("docking", False))


def _bodies(tw, q_deg, tool, wafer):
    import mcore_orc.kinematics as K
    fr, placed = tw._placed_with_frames(q_deg, tool, wafer)
    dz = K.DECK_TOP_Z * 1000.0
    frames = []
    for i in range(7):
        m = fr[i].copy()
        m[:3, 3] *= 1000.0
        m[2, 3] += dz
        frames.append(m)
    return frames, placed


def compute(tw=None) -> dict:
    """r_j [mm] for joints 1..6 and S [mm/rad]."""
    from mcore_orc.twin.validator import Twin
    tw = tw or Twin(checker="python")
    q0 = [0.0] * 6
    frames, _ = _bodies(tw, q0, None, False)
    O = [f[:3, 3] for f in frames]                    # O_1 .. O_6 at index 1..6
    links = {b.name: i for i, b in enumerate(tw.links, start=1)}
    rho = {k: 0.0 for k in range(1, 7)}
    for tool, wafer in TOOL_STATES:
        frames, placed = _bodies(tw, q0, tool, wafer)
        for b, m in placed:
            k = links.get(b.name, 6)                  # every tool body is rigid on link 6
            pts = b.local_verts @ m[:3, :3].T + m[:3, 3]
            r = float(np.linalg.norm(pts - frames[k][:3, 3], axis=1).max()) + float(b.deviation or 0.0)
            rho[k] = max(rho[k], r)
    c = {i: float(np.linalg.norm(O[i + 1] - O[i])) for i in range(1, 6)}
    r_j = {}
    for j in range(1, 7):
        r_j[j] = max(sum(c[i] for i in range(j, k)) + rho[k] for k in range(j, 7))
    S = float(sum(r_j.values()))
    return {"r_mm": {f"J{j}": round(v, 3) for j, v in r_j.items()}, "S_mm_per_rad": round(S, 3),
            "S_mm_per_deg": round(S * np.pi / 180.0, 4), "link_offset_mm": {f"O{i}-O{i + 1}": round(v, 3)
                                                                       for i, v in c.items()},
            "rho_mm": {f"link{k}": round(v, 3) for k, v in rho.items()}}


def check(n: int = 400, seed: int = 266, tw=None, S: float | None = None, max_offset_deg: float = 2.0) -> dict:
    """Random poses and offsets: the largest vertex displacement against S |d|_inf (and sum_j r_j |d_j|)."""
    import mcore_orc.kinematics as K
    from mcore_orc.twin.validator import Twin
    tw = tw or Twin(checker="python")
    res = compute(tw)
    S = S or res["S_mm_per_rad"]
    r = np.array([res["r_mm"][f"J{j}"] for j in range(1, 7)])
    rng = np.random.default_rng(seed)
    lo, hi = K.Q_LO / K.D2R, K.Q_HI / K.D2R
    worst, worst_sum = 0.0, 0.0
    for i in range(n):
        tool, wafer = TOOL_STATES[i % len(TOOL_STATES)]
        q = rng.uniform(lo, hi)
        d = rng.uniform(-1.0, 1.0, 6) * np.radians(max_offset_deg) * rng.uniform(0.05, 1.0)
        _, a = _bodies(tw, list(q), tool, wafer)
        _, b = _bodies(tw, list(q + np.degrees(d)), tool, wafer)
        disp = max(float(np.linalg.norm((bb.local_verts @ mb[:3, :3].T + mb[:3, 3]) -
                                        (ba.local_verts @ ma[:3, :3].T + ma[:3, 3]), axis=1).max())
                   for (ba, ma), (bb, mb) in zip(a, b))
        worst = max(worst, disp / (S * np.abs(d).max()))
        worst_sum = max(worst_sum, disp / float((r * np.abs(d)).sum()))
    return {"samples": n, "max_offset_deg": max_offset_deg, "worst_ratio_to_S_dinf": round(worst, 4),
            "worst_ratio_to_sum_r_dj": round(worst_sum, 4), "holds": bool(worst <= 1.0 and worst_sum <= 1.0)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args()
    res = compute()
    res["check"] = check(a.n)
    res["plane_item"] = "MCORE-266"
    res["method"] = ("r_j = max over bodies carried by link k >= j of (sum of the rigid link offsets |O_i+1 - O_i| "
                     "from joint j to link k) + (largest vertex distance of the body from O_k + surface deviation); "
                     "chord inequality: a point moves by <= sum_j r_j |d_j| <= S |d|_inf; bodies: links 1-6, fork, "
                     "neck, tines, wafer, docking tool, tool-none (SW-ORC twin, all tool states)")
    a.json.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
