"""The re-plan table for the owner: unplannable legs under the plan clearance margin, with a slow-zone proposal.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Input: a ``replan_clearance.py --replan`` result, the margin table (``config/plan_clearance.yaml``), and the
slow-zone study (``02-design/calcs/plan_clearance_margin.data.json`` ``slow_zone``).

For each leg the planner could not re-plan, every pair of its old reference that misses the margin is listed with:
- its commanded clearance over the rule, and the need at transit speed (0.5 mm + D);
- its speed class (transits run at the free class or faster: every class applies);
- the proposed slow zone: a speed cap of 100 mm/s near that obstacle with the settle integral kept on below the slow
  joint speed. The measured D at that speed gives the need inside the zone. The verdict says whether the zone would
  let the leg pass.

    python bench/replan_report.py --replan .work/p4/replan/replan_cell.json --out bench/replan_clearance_report.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

ORCH = Path(__file__).resolve().parents[4]
CFG = ORCH / "02-design" / "orc" / "mcore_orc" / "config" / "plan_clearance.yaml"
PROPOSED = ORCH / "02-design" / "calcs" / "plan_clearance_margin.proposed.yaml"   # until the owner ships the table
DATA = ORCH / "02-design" / "calcs" / "plan_clearance_margin.data.json"
SLOW_RUN = "track4/nom_0.10_s1"   # the slow-zone runs: 100 mm/s class, first second of each episode skipped


def d_transit(pc: dict, a: str, b: str, part: str) -> float:
    rows = pc["body_mm"]
    if b == "SELF":
        if "base_link" in (a, part):
            other = part if a == "base_link" else a
            return max(r.get(other, 0.0) for r in rows.values())
        key = "|".join(sorted((a, part)))
        vals = [r.get(key) for r in (pc.get("pair_mm") or {}).values() if r.get(key) is not None]
        if vals:
            return max(vals)
        return max(r.get(a, 0.0) for r in rows.values()) + max(r.get(part, 0.0) for r in rows.values())
    return max(r.get(a, max(r.values())) for r in rows.values())


def d_slow(sz: dict, a: str, b: str, part: str) -> float | None:
    if not sz:
        return None
    body = sz["with_integral_mm"]
    pairs = sz.get("with_integral_pair_mm", {})
    if b == "SELF":
        if "base_link" in (a, part):
            return body.get(part if a == "base_link" else a)
        return pairs.get("|".join(sorted((a, part))))
    return body.get(a)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--replan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    pc = yaml.safe_load((CFG if CFG.exists() else PROPOSED).read_text())
    data = json.loads(DATA.read_text()) if DATA.exists() else {}
    sz = (data.get("slow_zone") or {}).get(SLOW_RUN)
    res = json.loads(a.replan.read_text())
    rows, summ = [], []
    base = float(pc["base_mm"])
    for store, st in res["stores"].items():
        checks = {c["id"]: c for c in st["checks"]}
        replanned = "unplannable" in st
        un = st["unplannable"] if replanned else [  # check only: every reference that misses the margin as planned
            {"id": c["id"], "tool": c["tool"], "wafer": c["wafer"]} for c in st["checks"] if not c["ok"]]
        fixed = 0
        for u in un:
            c = checks[u["id"]]
            vs = [v for v in c.get("violations", []) if v["kind"] == "clearance"] or \
                ([c["worst"]] if c.get("worst") and c["worst"].get("kind") == "clearance" else [])
            leg_ok = bool(vs)
            for v in vs:
                part = v.get("part") or v.get("class") or ""
                dt = d_transit(pc, v["a"], v["b"], part)
                rule = v["need_mm"] - (base + dt)
                ds = d_slow(sz, v["a"], v["b"], part)
                need_s = None if ds is None else rule + base + ds
                ok = need_s is not None and v["distance_mm"] >= need_s
                leg_ok = leg_ok and ok
                rows.append({"leg": u["id"], "tool": u["tool"], "wafer": u["wafer"], "body": v["a"],
                             "obstacle": part if v["b"] == "SELF" else v["b"], "rule_mm": round(rule, 2),
                             "commanded_mm": v["distance_mm"], "over_rule_mm": round(v["distance_mm"] - rule, 2),
                             "need_transit_mm": round(base + dt, 2), "speed_class": "free / transit (all classes)",
                             "need_slow_mm": None if ds is None else round(base + ds, 2),
                             "slow_zone_fixes": ok})
            fixed += leg_ok
        summ.append({"store": store, "references": st["references"], "pass_as_is": st["pass"],
                     "replanned_ok": st.get("replanned_ok") if replanned else "not re-planned",
                     "unplannable": len(un) if replanned else f"{len(un)} fail as planned", "slow_zone_fixes": fixed})
    L = ["# Re-plan under the plan clearance margin (generated by bench/replan_report.py)", "",
         f"Margin table: plan rules {res.get('plan_rules')}; slow zone: {SLOW_RUN} (100 mm/s cap, settle integral on)."
         if sz else "Slow-zone data: not available.", "",
         "| Store | References | Pass as planned | Re-planned OK | Unplannable | Of those, a slow zone fixes |",
         "|---|---|---|---|---|---|"]
    for s in summ:
        L.append(f"| {s['store']} | {s['references']} | {s['pass_as_is']} | {s['replanned_ok']} | {s['unplannable']} | "
                 f"{s['slow_zone_fixes']} |")
    L += ["", ("| Leg | Tool | Wafer | Body | Obstacle | Rule [mm] | Commanded [mm] | Over rule [mm] | Need, transit [mm] "
          "| Speed class | Need in slow zone [mm] | Slow zone fixes |"), "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['leg']} | {r['tool']} | {r['wafer']} | {r['body']} | {r['obstacle']} | {r['rule_mm']} | "
                 f"{r['commanded_mm']} | {r['over_rule_mm']} | {r['need_transit_mm']} | {r['speed_class']} | "
                 f"{r['need_slow_mm']} | {'yes' if r['slow_zone_fixes'] else 'no'} |")
    a.out.write_text("\n".join(L) + "\n")
    a.out.with_suffix(".json").write_text(json.dumps({"summary": summ, "rows": rows}, indent=1))
    print("\n".join(L[:12]))


if __name__ == "__main__":
    main()
