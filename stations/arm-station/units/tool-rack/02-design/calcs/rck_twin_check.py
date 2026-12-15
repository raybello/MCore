#!/usr/bin/env python3
"""ARM-RCK PM round 3 (SW-ORC finding F1, MCORE-226): every wafer hand-off, every rack / dock tool path and the fork's
own place into slot 5 on the SW-ORC digital twin (platform/software/units/orchestrator/02-design/orc; python-fcl,
conservative against BRepExtrema, SW-ORC design 8.4), with the default (real-cell) rules: arm and tool >= 20 mm to
other stations, links >= 10 mm and fork / wafer >= 3 mm to the station served, joint margin >= 10 deg.

Three columns: the slot 5 cradle where it was (440, 580) with the strict config and with the old simulation exclusion
`rck-slot5-fork-cradle` (cradle parts removed), and where it is now (720, 410), strict. Value = smallest distance
between any arm link, the tool, the fork or the wafer and any ARM-RCK part along the path (mm, conservative; "box"
= AABB gap, a lower bound, when the pair is > rule + 25 mm apart). Status = worst pair against every body of the cell.
The fork's own cradle is its designed fit at the bottom of the slot 5 path (exact seat and lift check:
../cad/rck_lift_check.py); its pairs are left out there, the links are not. Free transits between these paths are
planned and checked whole by the SW-ORC engine (TV-1 / e2e simulations, rck_twin_runs_output.txt).

    python3 rck_twin_check.py > rck_twin_check_output.txt        # ~6 min; shared CAD venv + SW-ORC dependencies
"""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "platform/software/units/orchestrator/02-design/orc"))
from mcore_orc import poses as P  # noqa: E402
from mcore_orc.twin.geometry import load_cell  # noqa: E402
from mcore_orc.twin.validator import Twin, load_config  # noqa: E402

OLD = ((440.0, 580.0), -120.0)
NEW, NEW_SEED = P.RACK[5], list(P.SEEDS["RCK:5"])
OLD_SEED = [60.0, -100.0, -40.0, 30.0, 0.0, 0.0]          # SW-ORC seed for the old slot 5 pose
FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
LID = {"CTS-SPN": {"CTS-SPN.lid": 1.0}, "WET-BNC": {"WET-BNC.lid": 1.0, "WET-EXH.shutter": 1.0},
       "CUR-HOT": {"CUR-HOT.lid": 1.0}}
RANK = {"ok": 0, "amber": 1, "red": 2}
OLD_EXCLUSION = {"unit": "ARM-RCK", "parts": ["* s5*"], "reason": "the old SW-ORC simulation exclusion (F1), removed "
                 "from the SW-ORC config in this change; recreated here only for the comparison column"}


def is_s5(p):
    return (p.unit == "ARM-RCK" and (" s5" in p.name or " base plate E" in p.name or " pads E" in p.name)) \
        or p.unit == "ARM-WEE"


def twin(old=False, exclude=False):
    geo = load_cell()
    if old:
        (x0, y0), _, yaw0 = P.RACK[5]
        a = math.radians(OLD[1] - yaw0)
        c, s = math.cos(a), math.sin(a)
        for p in geo.parts:
            if is_s5(p):
                q = p.verts - [x0, y0, 0]
                p.verts = np.column_stack([c * q[:, 0] - s * q[:, 1] + OLD[0][0], s * q[:, 0] + c * q[:, 1] + OLD[0][1],
                                           q[:, 2]])
    cfg = load_config()
    if exclude:
        cfg["provisional_exclusions"]["rck-slot5-fork-cradle"] = OLD_EXCLUSION
    return Twin(geo=geo, config=cfg, exclusions=("rck-slot5-fork-cradle",) if exclude else ())


def run(tw, plan, tool, own, locs, arts=None, contact="seat", own_cradle=False):
    tw.sync_tools(locs)
    for k in tw.articulation_values:
        tw.set_articulation(k, (arts or {}).get(k, 0.0))
    rck, viol, jm, prev = None, [], 180.0, None
    for seg in plan.segments:
        r = tw.check_path(seg.q, tool, seg.wafer, own, contact, q_start=prev)
        prev = seg.q[-1]
        jm = min(jm, r.joint_margin_deg)

        def mine(p):
            return own_cradle and p.b == "ARM-RCK" and not p.a.startswith("link") and " s5" in p.b_part
        for p in r.min_by_pair:
            if p.b == "ARM-RCK" and not mine(p) and (rck is None or p.distance_mm < rck.distance_mm):
                rck = p
        viol += [v for v in r.violations if not mine(v)]
    st = max([v.status for v in viol] + ["ok"], key=RANK.get)
    return st, rck, jm, viol


def paths():
    out = []
    for st in ("WIO-CAS", "WIO-PAL", "CTS-SPN", "WET-BNC", "CUR-HOT", "PRS-CHK"):
        for kind in ("place", "pick"):
            for s in ([1, 2, 3, 4, 5] if st == "WIO-CAS" else [None]):
                out.append((f"{kind} {st}" + (f" slot {s}" if s else ""), lambda st=st, kind=kind, s=s: P.wafer_path(st, kind, s),
                            "fork", P.twin_station(st), FORK, LID.get(st), "seat", False))
    for n, name in ((1, "scribe"), (2, "probe"), (3, "dispense"), (4, "nozzle")):
        loc = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4", name: "FLANGE"}
        out.append((f"{name} couple / release at RCK:{n} (fork parked)", lambda n=n: P.tool_path(f"RCK:{n}", "couple"),
                    "docking", "RCK", loc, None, "tool", False))
    loc = {"fork": "RCK:5", "scribe": "FLANGE", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
    out.append(("scribe couple / release at the PRS dock (fork parked)", lambda: P.tool_path("PRS-DCK", "couple"),
                "docking", "PRS", loc, None, "tool", False))
    out.append(("fork place / pick at RCK:5 (own cradle = designed fit)", lambda: P.tool_path("RCK:5", "release"),
                "fork", "RCK", FORK, None, "tool", True))
    return out


def fmt(res):
    st, rck, jm, viol = res
    if rck is None:
        return f"{'-':>8s} {st:5s}"
    d = f"{rck.distance_mm:.1f}" + (" box" if rck.bound else "")
    return f"{d:>10s} {st:5s}"


if __name__ == "__main__":
    cols = [("(440, 580) strict", dict(old=True)), ("(440, 580) + exclusion", dict(old=True, exclude=True)),
            ("(720, 410) strict", {})]
    twins = [twin(**kw) for _, kw in cols]
    print("ARM-RCK slot 5 fork cradle on the SW-ORC twin (F1, MCORE-226): smallest distance arm / tool / fork / wafer "
          "-> any ARM-RCK part (mm) and the worst status of the path against every body")
    print(f"  slot 5 now: plate {P.RACK[5][0]}, z {P.RACK[5][1]}, yaw {P.RACK[5][2]} (poses.RACK, rck_params.SLOTS)\n")
    print(f"{'path':58s}" + "".join(f"{c:>22s}" for c, _ in cols) + "   now: nearest ARM-RCK part / joint margin / other findings")
    worst_now, worst_other = 9e9, 9e9
    for label, mk, tool, own, locs, arts, contact, oc in paths():
        P.tool_path.cache_clear()
        res = []
        for i, tw in enumerate(twins):
            if label.startswith("fork place"):
                P.RACK[5] = NEW if i == 2 else (OLD[0], 200.0, OLD[1])
                P.SEEDS["RCK:5"] = NEW_SEED if i == 2 else OLD_SEED
                P.tool_path.cache_clear()
            plan = mk()
            res.append(run(tw, plan, tool, own, locs, arts, contact, oc) if plan.ok else ("no IK", None, 0.0, []))
        st, rck, jm, viol = res[2]
        if rck is not None:
            worst_now = min(worst_now, rck.distance_mm)
            if own != "RCK":
                worst_other = min(worst_other, rck.distance_mm)
        other = sorted({f"{v.a}->{v.b} {v.b_part[:22]} {v.distance_mm:.1f} {v.status}" for v in viol if v.b != "ARM-RCK"})[:2]
        print(f"{label:58s}" + "".join(f"{fmt(r):>22s}" for r in res) +
              f"   {(rck.b_part[:30] or 'box gap') if rck else '-'} / {jm:.1f} deg" + (f" / {'; '.join(other)}" if other else ""),
              flush=True)
    print(f"\nnow: smallest arm / tool / fork / wafer -> ARM-RCK distance on every other station's path (wafer hand-offs, "
          f"PRS dock) {worst_other:.1f} mm (rule 20); on the rack's own paths {worst_now:.1f} mm (links 10, docking "
          f"tool to its own cradle = designed fit, unchanged by this change)")
    print("amber / red entries not on ARM-RCK are other units' known findings (SW-ORC design 8.6: F2 WIO-CAS top plate "
          "on the 90 mm exit, F3 CTS lid vs the ARM-INT neck allocation); they do not involve the rack.")
