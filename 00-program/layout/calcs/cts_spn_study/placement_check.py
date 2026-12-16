"""Layout E as placed (placement PR, MCORE-38): every ICD-03 wafer hand-off and every tool change on the SW-ORC strict
twin as it is on this branch (placements.yaml with CTS-SPN at (528, 140) turned -90 and ARM-RCK plate C moved, the
ARM-RCK export re-made, the ARM-WEE fork as the fork body, no exclusion), each with the taught seed only (exactly the
path SW-ORC runs, poses.SEEDS). Per path: the smallest clearance per rule class and the pair that sets it; for the CTS
hand-offs and the RCK slot 3 tool change, every pair within 15 mm of its rule; the F3 pair (fork to the raised CTS
lid). Writes out/placement_E.json.   ./run.sh placement_check.py"""
import json
import time

import lib
from mcore_orc import poses as P

ROWS = lib.HANDOFFS
TOOLS = ["RCK:1", "RCK:2", "RCK:3", "RCK:4", "RCK:5", "PRS-DCK"]
DETAIL = {"place CTS-SPN", "pick CTS-SPN", "couple RCK:3", "release RCK:3"}


def pairs_of(tw, plan_or_path, st=None, where=None, kind=None):
    """every pair minimum over the path (CheckResult.min_by_pair merged over the segments)."""
    out = {}
    if st is not None:
        own = P.twin_station(st)
        tw.sync_tools(lib.TOOLS)
        for k in tw.articulation_values:
            tw.set_articulation(k, lib.LIDS.get(st, {}).get(k, 0.0))
        prev = None
        for seg in plan_or_path.segments:
            r = tw.check_path(seg.q, "fork", seg.wafer, own, "seat", q_start=prev)
            prev = seg.q[-1]
            for p in r.min_by_pair:
                if p.rule_mm < -1e8:
                    continue
                k = (p.a, p.b, p.b_part if p.b == "SELF" else "")
                if k not in out or p.distance_mm < out[k][0]:
                    out[k] = (p.distance_mm, p.rule_mm, p.b_part, lib.classify(tw, p, own))
    return out


if __name__ == "__main__":
    t0 = time.time()
    tw = lib.make_twin()
    res, detail = {}, {}
    for st, slot in ROWS:
        for kind in ("place", "pick"):
            key = f"{kind} {st}" + (f" {slot}" if slot else "")
            r = lib.eval_station(tw, st, kind, slot, seeds=[lib.SEEDS0[st]])
            pl = r.pop("plan", None)
            res[key] = r
            print(f"  {key:22s} {lib.summary(r)}", flush=True)
            if key in DETAIL and pl is not None:
                pp = pairs_of(tw, pl, st)
                detail[key] = sorted([[a, b.split("|")[0] + ((" : " + part[:44]) if part else ""), d, rule, c]
                                      for (a, b, _), (d, rule, part, c) in pp.items() if d - rule < 15.0],
                                     key=lambda x: x[2] - x[3])
                lid = [v for (a, b, _), v in pp.items() if b == "CTS-SPN|CTS-SPN.lid"]
                if lid:
                    worst = min(lid, key=lambda v: v[0])
                    res[key]["F3_lid"] = {"d": worst[0], "rule": worst[1], "part": worst[2],
                                          "per_body": {a: d for (a, b, _), (d, *_r) in pp.items() if b == "CTS-SPN|CTS-SPN.lid"}}
                    print(f"      F3 fork/wafer -> raised CTS lid: {worst[0]:.2f} / {worst[1]:.0f} ({worst[2][:30]})")
    for where in TOOLS:
        for kind in ("couple", "release"):
            r = lib.eval_tool(tw, where, kind)
            res[f"{kind} {where}"] = r
            print(f"  {kind + ' ' + where:22s} {lib.summary(r)}", flush=True)
    fit = {u: lib.fit(tw, u) for u in ("CTS-SPN",)}
    json.dump(dict(handoffs=res, detail=detail, fit=fit, seeds={k: P.SEEDS[k] for k in ("CTS-SPN", "RCK:3")},
                   rack3=P.RACK[3], cts=P.handoffs()["CTS-SPN"]), open(lib.OUT / "placement_E.json", "w"),
              indent=1, default=str)
    print(f"{time.time() - t0:.0f} s")
