"""Search the wafer transit hub: a level-paddle pose near the transit hub (MCORE-266 Step 0b, owner tilt bound).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

`kinematics.HUB_DEG` (ARM-INT, MCORE-240) is the planner's mid-point between stations and the hold pose with a wafer;
the paddle is tilted 65 deg there, so no wafer transit through it meets the owner's paddle tilt bound. This searches
TCP positions on a grid around the hub's TCP (x, y +-100 mm, z 0..+150 mm, 50 mm steps) and paddle headings every
15 deg, the hand-off flange orientation (`R_flange_fork`, paddle level), IK seeded from the hub. A candidate must pass
the strict twin with the fork and a wafer (stations served: RCK), keep a joint margin of 20 deg and the ARM-INT
singularity floor; the pick maximises the smallest clearance margin over its rule (every rule but the contact-only
self rule of links one apart; box-gap and hull values count as the lower bounds they are), then the joint margin.

    python bench/wafer_hub.py --json bench/wafer_hub.json
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

import mcore_orc.kinematics as K
from mcore_orc.twin.validator import Twin

TOOLS_AT = {"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
SIGMA_MIN = 0.10   # m/rad, ARM-INT calcs/study.py:15 (twin_rules sigma_min)


def tilt_deg(q) -> float:
    R = K.flange_from_frames(K.fk_frames(K.rad(q)))[:3, :3] @ K.R_FLANGE_PADDLE
    return math.degrees(math.acos(max(-1.0, min(1.0, R[2, 2]))))


def sigma_min(q) -> float:
    """Smallest singular value of the fork TCP position Jacobian [m/rad] (ARM-INT study.py, p3_parity_states)."""
    qr = K.rad(q)
    fr = K.fk_frames(qr)
    p = K.tcp_from_flange(K.flange_from_frames(fr), K.tool_model("fork"))[0]
    J = np.zeros((3, 6))
    for i in range(6):
        z = fr[i + 1][:3, 2] * K.URDF_JOINTS[i][2][2]
        J[:, i] = np.cross(z, p - fr[i + 1][:3, 3])
    return float(np.linalg.svd(J, compute_uv=False)[-1])


def exact_margin(tw: Twin, q) -> dict:
    """The strict twin's smallest clearance margin at q (fork with a wafer, stations served RCK, lids closed), exact.

    `check_pose` reports some pairs as lower bounds: a static pair beyond rule + 25 mm as its box gap, a self pair whose
    convex hull clears the rule as the hull distance. Here every self pair is measured on the exact meshes (vendor link
    BVH and the tool bodies, deviations subtracted, no hull pre-check); a static pair keeps the twin's value, exact
    below rule + 25 mm. The minimum over every rule but the contact-only self rule of links one apart is exact when every
    pair still given as a lower bound lies above it (`exact` = True)."""
    import fcl

    for k in tw.articulation_values:
        tw.set_articulation(k, 0.0)
    r = tw.check_pose(q, "fork", True, ("RCK",))
    rows = []
    for p in r.min_by_pair:
        if p.rule_mm < -1e8 or p.b == "SELF":
            continue
        rows.append({"pair": [p.a, p.b], "distance_mm": p.distance_mm, "rule_mm": p.rule_mm,
                     "margin_mm": round(p.distance_mm - p.rule_mm, 2), "lower_bound": p.bound})
    sc = tw.selfcheck
    objs = sc._objects(q, "fork", True)
    req = fcl.DistanceRequest()
    rules = {(p.a, p.b_part): p.rule_mm for p in r.min_by_pair if p.b == "SELF"}
    for a, b in sc.pairs(objs):
        rule = rules.get((a, b))
        if rule is None or rule == 0.0:   # contact-only self rule (links one apart) or not reported
            continue
        d = float(fcl.distance(objs[a][0], objs[b][0], req, fcl.DistanceResult())) - objs[a][1] - objs[b][1]
        rows.append({"pair": [a, f"SELF:{b}"], "distance_mm": round(d, 2), "rule_mm": rule,
                     "margin_mm": round(d - rule, 2), "lower_bound": False})
    rows.sort(key=lambda x: x["margin_mm"])
    exact = [x for x in rows if not x["lower_bound"]]
    best = exact[0] if exact else None
    bounds_above = all(x["margin_mm"] >= best["margin_mm"] for x in rows if x["lower_bound"]) if best else False
    return {"model": "strict twin (mcore_orc.twin), exact meshes", "smallest": best, "exact": bounds_above,
            "five_smallest": rows[:5]}


def hold_clearance(tw: Twin, q) -> dict:
    """At the wafer hub (the hold pose with a wafer): the nearest park-cradle part and the nearest CTS-SPN part (its
    lid at 0 and 1, the other lids closed; and every lid and the shutter open), fork with a wafer, strict twin."""
    out = {"q_deg": [round(v, 3) for v in q], "tilt_deg": round(tilt_deg(q), 3)}
    scenes = {"CTS lid closed": {}, "CTS lid raised": {"CTS-SPN.lid": 1.0},
              "every lid and the shutter open": {k: 1.0 for k in tw.articulation_values}}
    for name, arts in scenes.items():
        for k in tw.articulation_values:
            tw.set_articulation(k, arts.get(k, 0.0))
        r = tw.check_pose(q, "fork", True, ("RCK",))
        pairs = [p for p in r.min_by_pair if p.rule_mm > -1e8]
        cradle = [p for p in pairs if "park cradle" in p.b]
        cts = [p for p in pairs if p.b.startswith("CTS-SPN")]
        lid = [p for p in cts if "lid" in p.b.lower()]

        def best(ps):
            if not ps:
                return None
            p = min(ps, key=lambda x: x.distance_mm)
            return {"pair": [p.a, p.b], "distance_mm": p.distance_mm, "rule_mm": p.rule_mm, "bound": p.bound,
                    "margin_mm": round(p.distance_mm - p.rule_mm, 2)}
        out[name] = {"status": r.status, "cradle": best(cradle), "cts_spn": best(cts), "cts_lid": best(lid)}
    for k in tw.articulation_values:
        tw.set_articulation(k, 0.0)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=Path(__file__).with_name("wafer_hub.json"))
    a = ap.parse_args()
    tw = Twin(checker="python")
    tw.sync_tools(TOOLS_AT)
    tm = K.tool_model("fork")
    hub = list(K.HUB_DEG)
    p0 = K.tcp(K.rad(hub), tm)[0]
    rows = []
    for dx, dy, dz, h in itertools.product((-0.1, -0.05, 0.0, 0.05, 0.1), (-0.1, -0.05, 0.0, 0.05, 0.1),
                                          (0.0, 0.05, 0.10, 0.15), range(0, 360, 15)):
        try:
            q = K.deg(K.ik(p0 + np.array([dx, dy, dz]), K.R_flange_fork(h), tm, K.rad(hub))[0])
        except Exception:  # noqa: BLE001, S112 - unreachable or no converged solution
            continue
        jm = K.joint_margin_deg(K.rad(q))
        if jm < 20.0 or tilt_deg(q) > 0.5:
            continue
        r = tw.check_pose(q, "fork", True, ("RCK",))
        if not r.ok:
            continue
        sm = sigma_min(q)
        if sm < SIGMA_MIN:
            continue
        # score on every rule but the contact-only self rule of links one apart (selfcol.NEAR_RULE_MM = 0: their
        # closest approach is structural, ~7.4 mm in every candidate, and would decide nothing)
        # bound pairs (box gap, or a hull clear of its rule) are lower bounds: counted too, which is conservative
        scored = [x for x in r.min_by_pair if x.rule_mm > -1e8 and not (x.b == "SELF" and x.rule_mm == 0.0)]
        worst = min(scored, key=lambda x: x.distance_mm - x.rule_mm, default=None)
        m = worst.distance_mm - worst.rule_mm if worst else 99.0
        rows.append({"q_deg": [round(v, 3) for v in q], "tcp_offset_mm": [dx * 1e3, dy * 1e3, dz * 1e3],
                     "heading_deg": h, "margin_mm": round(m, 2), "joint_margin_deg": round(jm, 2),
                     "sigma_min_m_rad": round(sm, 4), "tilt_deg": round(tilt_deg(q), 3),
                     "worst_pair": [worst.a, worst.b if worst.b != "SELF" else f"SELF:{worst.b_part}", worst.distance_mm,
                                    worst.rule_mm, "lower bound" if worst.bound else "exact"] if worst else None})
    rows.sort(key=lambda r: (-r["margin_mm"], -r["joint_margin_deg"]))
    out = {"plane_item": "MCORE-266", "hub_deg": hub, "hub_tilt_deg": round(tilt_deg(hub), 2),
           "candidates": len(rows), "pick": rows[0] if rows else None, "top": rows[:15],
           # the pose in kinematics.HUB_WAFER_DEG: one of the best (ties broken by the joint margin, then the order)
           "hub_wafer_deg_row": next((r for r in rows if hasattr(K, "HUB_WAFER_DEG") and
                                      max(abs(a - b) for a, b in zip(r["q_deg"], K.HUB_WAFER_DEG)) < 0.01), None),
           "hold": hold_clearance(tw, list(getattr(K, "HUB_WAFER_DEG", rows[0]["q_deg"] if rows else hub))),
           "exact_margin": exact_margin(tw, list(getattr(K, "HUB_WAFER_DEG", rows[0]["q_deg"] if rows else hub)))}
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "top"}, indent=1))
    for r in rows[:8]:
        print(r)


if __name__ == "__main__":
    main()
