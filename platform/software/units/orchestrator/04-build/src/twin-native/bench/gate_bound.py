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

**Per-pair bound for self pairs (coordinator, 2026-12-20, before Gen 3).** Both bodies of a self pair move, and the
global bound gives them 2 S. Only the joints between the two bodies move one relative to the other: in the frame of
the body nearer the base (chain index i_a; links 0-6, every tool body on link 6), an offset d moves the far body (index
i_b > i_a) by at most

    sum_{j = i_a + 1}^{i_b} r_j^B |d_j| <= S_pair |d|_inf,   r_j^B = (sum_{i=j}^{i_b - 1} |O_{i+1} - O_i|) + rho_B

with rho_B the far body's own largest vertex distance from O_{i_b} plus its deviation (every tool state): the same
chord inequality, applied to that body alone, over every configuration. Two bodies on the same link (link6 and the
fork neck) keep their distance under any offset: S_pair = 0. A pair the table does not name falls back to 2 S.
``check_pairs(n)`` measures it like ``check``: the far body's vertices in the near body's frame.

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


CHAIN = {"base_link": 0, "link1": 1, "link2": 2, "link3": 3, "link4": 4, "link5": 5, "link6": 6}


def chain_index(name: str) -> int:
    """Chain index of a moving body: links 0-6; every tool body is rigid on link 6."""
    return CHAIN.get(name, 6)


def body_rho(tw) -> dict[str, float]:
    """Per moving body: largest vertex distance from its link's frame origin + deviation, over every tool state."""
    q0 = [0.0] * 6
    rho: dict[str, float] = {}
    for tool, wafer in TOOL_STATES:
        frames, placed = _bodies(tw, q0, tool, wafer)
        for b, m in placed:
            k = chain_index(b.name)
            pts = b.local_verts @ m[:3, :3].T + m[:3, 3]
            r = float(np.linalg.norm(pts - frames[k][:3, 3], axis=1).max()) + float(b.deviation or 0.0)
            rho[b.name] = max(rho.get(b.name, 0.0), r)
    return rho


def _offsets(tw) -> dict[int, float]:
    frames, _ = _bodies(tw, [0.0] * 6, None, False)
    O = [f[:3, 3] for f in frames]
    return {i: float(np.linalg.norm(O[i + 1] - O[i])) for i in range(1, 6)}


def pair_S(a: str, b: str, rho: dict[str, float], c: dict[int, float]) -> float | None:
    """S_pair [mm/rad] of a self pair; None if the far body has no radius (fallback 2 S)."""
    ia, ib = chain_index(a), chain_index(b)
    if ia == ib:
        return 0.0
    _near, far = (a, b) if ia < ib else (b, a)
    lo, hi = min(ia, ib), max(ia, ib)
    if far not in rho:
        return None
    return float(sum(sum(c[i] for i in range(j, hi)) + rho[far] for j in range(lo + 1, hi + 1)))


def compute_pairs(tw=None) -> dict:
    """S_pair for every self pair of the twin (``SelfCheck`` pairs over every tool state), keyed "a|b"."""
    from mcore_orc.twin.validator import Twin
    tw = tw or Twin(checker="python")
    rho, c = body_rho(tw), _offsets(tw)
    names = set()
    for tool, wafer in TOOL_STATES:
        objs = tw.selfcheck._objects([0.0] * 6, tool, wafer)
        names |= set(tw.selfcheck.pairs(objs))
    out = {}
    for a, b in sorted(names):
        sp = pair_S(a, b, rho, c)
        if sp is not None:
            out[f"{a}|{b}"] = round(sp, 3)
    return out


def check_pairs(n: int = 400, seed: int = 274, tw=None, max_offset_deg: float = 2.0) -> dict:
    """Random poses and offsets: per self pair, the far body's largest vertex displacement in the near body's frame
    against S_pair |d|_inf (pairs at S_pair = 0: the displacement itself, which must be ~0)."""
    import mcore_orc.kinematics as K
    from mcore_orc.twin.validator import Twin
    tw = tw or Twin(checker="python")
    table = compute_pairs(tw)
    rng = np.random.default_rng(seed)
    lo, hi = K.Q_LO / K.D2R, K.Q_HI / K.D2R
    worst, worst_pair, rigid = 0.0, "", 0.0
    for i in range(n):
        tool, wafer = TOOL_STATES[i % len(TOOL_STATES)]
        q = rng.uniform(lo, hi)
        d = rng.uniform(-1.0, 1.0, 6) * np.radians(max_offset_deg) * rng.uniform(0.05, 1.0)
        fa, pa = _bodies(tw, list(q), tool, wafer)
        fb, pb = _bodies(tw, list(q + np.degrees(d)), tool, wafer)
        A = {b.name: (b, m) for b, m in pa}
        B = {b.name: (b, m) for b, m in pb}
        A["base_link"], B["base_link"] = (None, fa[0]), (None, fb[0])
        for key, sp in table.items():
            a, b = key.split("|")
            if a not in A or b not in A:
                continue
            near, far = (a, b) if chain_index(a) <= chain_index(b) else (b, a)
            if A[far][0] is None:
                continue
            v = A[far][0].local_verts

            def rel(P, near=near, far=far, v=v):
                mn, mf = P[near][1], P[far][1]
                return (v @ mf[:3, :3].T + mf[:3, 3] - mn[:3, 3]) @ mn[:3, :3]   # far vertices, near body frame

            disp = float(np.linalg.norm(rel(B) - rel(A), axis=1).max())
            if sp == 0.0:
                rigid = max(rigid, disp)
                continue
            ratio = disp / (sp * np.abs(d).max())
            if ratio > worst:
                worst, worst_pair = ratio, key
    return {"samples": n, "pairs": len(table), "max_offset_deg": max_offset_deg,
            "worst_ratio_to_S_pair_dinf": round(worst, 4), "worst_pair": worst_pair,
            "rigid_pairs_max_disp_mm": round(rigid, 6), "holds": bool(worst <= 1.0 and rigid < 1e-6)}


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
    res["pairs_S_mm_per_rad"] = compute_pairs()
    res["pairs_check"] = check_pairs(a.n)
    res["plane_item"] = "MCORE-266"
    res["method"] = ("r_j = max over bodies carried by link k >= j of (sum of the rigid link offsets |O_i+1 - O_i| "
                     "from joint j to link k) + (largest vertex distance of the body from O_k + surface deviation); "
                     "chord inequality: a point moves by <= sum_j r_j |d_j| <= S |d|_inf; bodies: links 1-6, fork, "
                     "neck, tines, wafer, docking tool, tool-none (SW-ORC twin, all tool states). Self pairs: "
                     "S_pair = sum over the joints between the two bodies of (rigid offsets from O_j to the far "
                     "body's link) + (the far body's vertex radius + deviation); 0 on the same link; fallback 2 S")
    a.json.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
