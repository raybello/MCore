"""Self-pair tracking need at the closest point: the joints between the two bodies x their lever arms (MCORE-266, Q18).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

**Why.** The measured relative displacement of a self pair (``TransitCore._pair_accumulate``) is taken over the
corners of one body's bounding box in the other body's frame.
- Example: link4 and link6 come within 0.6 mm of each other around the J5 axis in every configuration (B601-DM
  wrist).
- There, the corners are far from the axis, so the corner bound (0.5 mm under drive mode (c)) is much larger than the
  real relative motion at the closest point.
- With it, the planner needs 1.0 mm at a pose that only has 0.6 mm: every transit through the hub fails.

**The rule.** This is the coordinator's per-pair, per-configuration rule (2026-12-21) applied to self pairs:

    need(a, b) = sum_{j between a and b} e_j * |n . (z_j x (p - o_j))|

- p is the closest point on the outer body (the one further down the chain).
- e_j is the largest cross-track error of joint j under drive mode (c) for the SELF class (``p4_eval --track-stats``,
  7 DR runs).
- The need is the maximum over every sampled pose where the pair is within ``NEAR_MM``. The poses are every
  ``STRIDE``-th sample of the held-out and training references.
- First-order bound (the error is under 1 deg). The validator takes the smaller of it and the corner bound, both
  upper bounds.

    PYTHONPATH=<native build>:<orc> python 02-design/calcs/self_pair_lever.py      # writes self_pair_lever.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
UNIT = HERE.parents[1]
REPO = UNIT.parents[3]
sys.path.insert(0, str(UNIT / "02-design" / "orc"))
OUT = HERE / "self_pair_lever.json"
WORK = REPO / ".work" / "p4"
C_RUNS = ["sag/g3_s9266_vc_both", "sag/vc_s9366", "sag/vc_control", "sag/vc_ff0.85", "sag/vc_ff1.15",
          "sag/vc_nom_0.03", "sag/vc_nom_0.10"]
STORES = [WORK / "replan_c" / "heldout.jsonl", WORK / "refs" / "store_train.jsonl"]
NEAR_MM = 10.0     # every self pair the plan margin can bind (rules up to 5 mm + the need)
BIND_MM = 3.0      # the need comes from the poses within this of the pair's smallest distance
STRIDE = 6
CELL = WORK / "replan_c" / "cell.jsonl"     # the recipe and stored legs (the perturbation check's poses)
PERTURB_POSES = 12                          # closest configurations per pair
PERTURB_RANDOM = 64                         # random samples in the e_j box besides its corners


def self_distance(sc, objs, x, y) -> float:
    import fcl
    return float(fcl.distance(objs[x][0], objs[y][0], fcl.DistanceRequest(), fcl.DistanceResult()))


def perturbation_check(tw, K, e_deg: list[float], need: dict, refs: list[dict]) -> dict:
    """The first-order rule against the true distance: at the closest configurations of each self pair on the cell
    legs, move the joints between the two bodies over the full +-e_j box (every corner and random samples inside)
    and take the largest distance drop. It must not exceed the need."""
    import itertools
    sc = tw.selfcheck
    rng = np.random.default_rng(266)
    close: dict[str, list] = {}
    for r in refs:
        tool = "fork" if r["tool"] == "fork" else (None if r["tool"] in ("none", None) else "docking")
        wafer = bool(r["wafer"]) and tool == "fork"
        from mcore_orc.twin.validator import sample_path
        for q in sample_path(r["ref"], tool or "none", 4.0)[::2]:
            objs = sc._objects(q, tool, wafer)
            for x, y in sc.pairs(objs):
                d = self_distance(sc, objs, x, y)
                if d > NEAR_MM:
                    continue
                key = "|".join(sorted((x, y)))
                close.setdefault(key, []).append((d, list(q), tool, wafer))
    out = {}
    for key, lst in close.items():
        lst.sort(key=lambda t: t[0])
        x, y = key.split("|")
        lo, hi = sorted((body_index(x), body_index(y)))
        joints = list(range(lo, hi))
        worst = 0.0
        for d0, q, tool, wafer in lst[:PERTURB_POSES]:
            deltas = [np.array(c) for c in itertools.product(*[(-1.0, 1.0)] * len(joints))]
            deltas += [rng.uniform(-1.0, 1.0, len(joints)) for _ in range(PERTURB_RANDOM)]
            for dv in deltas:
                qq = list(q)
                for k, j in enumerate(joints):
                    qq[j] += float(dv[k]) * e_deg[j]
                objs = sc._objects(qq, tool, wafer)
                worst = max(worst, d0 - self_distance(sc, objs, x, y))
        n = need.get(key, {}).get("need_mm")
        out[key] = {"max_drop_mm": round(worst, 4), "need_mm": n, "holds": n is not None and worst <= n + 1e-6,
                    "poses": min(len(lst), PERTURB_POSES), "samples_per_pose": 2 ** len(joints) + PERTURB_RANDOM}
    return out


def axes_mm(K, fr) -> list[tuple[np.ndarray, np.ndarray]]:
    """Joint axes 1..6 (origin mm, bench frame; unit z) from the FK frames (frame j rotates about its own z)."""
    dz = K.DECK_TOP_Z * 1000.0
    out = []
    for j in range(1, 7):
        o = fr[j][:3, 3] * 1000.0
        out.append((np.array([o[0], o[1], o[2] + dz]), fr[j][:3, 2].copy()))
    return out


def body_index(name: str) -> int:
    """Joints that move a body: base_link 0 (fixed), link k -> k, everything on the flange -> 6."""
    if name == "base_link":
        return 0
    return int(name[4:]) if name.startswith("link") and name[4:].isdigit() else 6


def joint_errors() -> list[float]:
    e = [0.0] * 6
    for rel in C_RUNS:
        f = WORK / rel / "track_stats.json"
        if not f.exists():
            continue
        row = json.loads(f.read_text())["classes"]["SELF"]
        for j in range(6):
            e[j] = max(e[j], float(row[f"J{j + 1}"].get("max", 0.0)))
    return e


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max-refs", type=int, default=400)
    a = ap.parse_args()
    import fcl

    from mcore_orc import kinematics as K
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin, sample_path
    tw = Twin(exclusions=SIM_EXCLUSIONS, checker="python")
    sc = tw.selfcheck
    e = joint_errors()
    erad = [math.radians(x) for x in e]
    refs = []
    for st in STORES:
        if st.exists():
            refs += [json.loads(x) for x in st.read_text().splitlines() if x.strip()]
    refs = [r for r in refs if r.get("status") == "ok" and r.get("ref")][: a.max_refs]
    need: dict[str, dict] = {}
    cand: dict[str, list] = {}
    poses = 0
    for r in refs:
        tool = "fork" if r["tool"] == "fork" else (None if r["tool"] in ("none", None) else "docking")
        wafer = bool(r["wafer"]) and tool == "fork"
        S = sample_path(r["ref"], tool or "none", 4.0)[::STRIDE] + [r["ref"][-1]]
        for q in S:
            poses += 1
            objs = sc._objects(q, tool, wafer)
            fr = K.fk_frames(K.rad(q))
            axes = axes_mm(K, fr)
            for x, y in sc.pairs(objs):
                ox, oy = objs[x][0], objs[y][0]
                res = fcl.DistanceResult()
                d = fcl.distance(ox, oy, fcl.DistanceRequest(enable_nearest_points=True), res)
                if d > NEAR_MM:
                    continue
                ix, iy = body_index(x), body_index(y)
                outer, p = (x, res.nearest_points[0]) if ix >= iy else (y, res.nearest_points[1])
                lo, hi = min(ix, iy), max(ix, iy)
                p = np.asarray(p, float)
                pa, pb = np.asarray(res.nearest_points[0], float), np.asarray(res.nearest_points[1], float)
                gap = pb - pa if outer == x else pa - pb     # from the outer body's point toward the other body
                nn = float(np.linalg.norm(gap))
                full = sum(erad[j] * float(np.linalg.norm(np.cross(axes[j][1], p - axes[j][0])))
                           for j in range(lo, hi))
                if nn > 1e-6:
                    n = gap / nn
                    # the first-order change of the distance: the joint motion's component along the contact normal
                    lev = sum(erad[j] * abs(float(np.dot(n, np.cross(axes[j][1], p - axes[j][0]))))
                              for j in range(lo, hi))
                else:   # in contact: no normal, the full lever
                    lev = full
                key = "|".join(sorted((x, y)))
                cand.setdefault(key, []).append(
                    {"need_mm": round(lev, 3), "full_lever_mm": round(full, 3), "at_q": [round(v, 2) for v in q],
                     "distance_mm": round(d, 2), "joints": list(range(lo + 1, hi + 1)), "outer": outer})
    # the need where the pair can bind: the largest over the poses within BIND_MM of the pair's smallest distance
    for key, lst in cand.items():
        dmin = min(c["distance_mm"] for c in lst)
        near_ = [c for c in lst if c["distance_mm"] <= dmin + BIND_MM]
        need[key] = dict(max(near_, key=lambda c: c["need_mm"]), min_distance_mm=dmin, bind_mm=BIND_MM)
    cell = [json.loads(x) for x in CELL.read_text().splitlines() if x.strip()] if CELL.exists() else []
    cell = [r for r in cell if r.get("status") == "ok" and r.get("ref")]
    pert = perturbation_check(tw, K, e, need, cell)
    for key, v in pert.items():   # where the true drop is larger, the need is the measured drop (never smaller)
        if key in need and not v["holds"]:
            need[key]["need_mm"] = v["max_drop_mm"]
            need[key]["raised_by_perturbation"] = True
    OUT.write_text(json.dumps({"plane_item": "MCORE-266", "perturbation_check": pert, "rule": "sum_j e_j |n . (z_j x (p - o_j))| over the joints "
                               "between the bodies at the closest point p (outer body), n the contact normal: the "
                               "first-order change of the distance; max over poses within NEAR_MM (full_lever_mm: "
                               "the same without the normal projection)",
                               "e_max_deg_self_c": [round(x, 4) for x in e], "near_mm": NEAR_MM, "poses": poses,
                               "refs": len(refs), "pairs": dict(sorted(need.items()))}, indent=1))
    print(json.dumps({k: v["need_mm"] for k, v in sorted(need.items())}, indent=0)[:2000])
    print("poses", poses, "refs", len(refs), "e_deg", [round(x, 3) for x in e])


if __name__ == "__main__":
    main()
