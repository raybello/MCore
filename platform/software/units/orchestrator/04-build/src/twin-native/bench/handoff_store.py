"""Station hand-off motions as a reference store, to measure the slow-zone D at seat depth (MCORE-266, ADR-0025).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The slow-zone tracking displacement D (``calcs/plan_clearance_margin.py``, runs ``sag/vc_nom_0.03`` / ``0.10``) was
measured on slow held-out transits. The fork-to-seat need (0 + 0.5 + D_slow) holds at the seats only if D is no larger
in the hand-off poses (arm low and reaching, wafer on or off). This writes every station hand-off plan
(``poses.wafer_path`` place and pick, WIO-CAS slots 1 and 5; from the lead-in rest on) as held-out rows, split where
the wafer changes hands. Each row is one slow zone from its start (lead-in rest, then <= 0.1 m/s TCP, <= 0.12 rad/s).
The station's own units are absent on the GPU: the GPU check has no seat excuse, and the tracking error does not
depend on the scene. Lids and the WET shutter are open (the GPU interlock reads them). Run ``scripts/p4_eval.py --nominal 0.03|0.10 --track-stats`` on it (drive mode (c)).

    PYTHONPATH=<native build>:<orc> python bench/handoff_store.py --out <dir>/handoff.jsonl
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import itertools

from reteach import STATIONS, plans_of

LOC = {"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}


def cheb(ref) -> float:
    return sum(max(abs(math.radians(a - b)) for a, b in zip(p, q)) for p, q in itertools.pairwise(ref))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    import yaml
    from mcore_orc import poses as P
    from mcore_orc.cell import LIDS
    arts = {k: 1.0 for k in LIDS.values()}
    arts["WET-EXH.shutter"] = 1.0   # lids and the WET shutter open, as at a hand-off (the GPU interlock reads them)
    cfg = yaml.safe_load((ORCH / "02-design" / "orc" / "mcore_orc" / "config" / "twin.yaml").read_text())
    stations = cfg.get("stations", {})
    rows = []
    for st in STATIONS:
        own = P.twin_station(st)
        absent = sorted(u for u, s in stations.items() if s == stations.get(own, own) or u == own)
        for plan in plans_of(P, st):
            assert plan.ok, (plan.name, plan.error)
            segs = plan.segments
            k0 = next(i for i, s in enumerate(segs) if s.speed == "lead-in")
            parts, cur, w = [], [], None
            for s in segs[k0:]:
                if w is not None and s.wafer != w:
                    parts.append((w, cur))
                    cur = [cur[-1]]
                w = s.wafer
                for q in s.q:
                    if not cur or max(abs(x - y) for x, y in zip(q, cur[-1])) > 1e-6:
                        cur.append([round(float(x), 4) for x in q])
            parts.append((w, cur))
            for j, (wafer, ref) in enumerate(parts):
                if len(ref) < 2:
                    continue
                rid = f"handoff-{plan.name.replace(' ', '-')}-{j}"
                rows.append({"id": rid, "split": "heldout", "kind": "stored", "tool": "fork", "wafer": bool(wafer),
                             "loc": LOC, "own": [own], "arts": arts, "absent": absent, "q0": ref[0], "q1": ref[-1],
                             "status": "ok", "error": None, "ref": ref, "zones": [[0.0, round(cheb(ref), 6)]],
                             "station": st, "plan": plan.name})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(len(rows), "rows ->", a.out)


if __name__ == "__main__":
    main()
