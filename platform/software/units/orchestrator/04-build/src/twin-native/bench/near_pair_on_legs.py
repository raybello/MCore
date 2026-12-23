"""How close the near self pairs get on stored references, exact, against their certificate (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

For every planned reference of a store (``ref`` or ``ref_raw``; ``--status`` filters by the row status, e.g. the
``proof_failed`` rows of the interval proof before the near-pair certificate), the exact full-vendor-mesh distance of
each near pair over the path's samples (``sample_path``, 4 mm TCP / 1 deg), its minimum per leg, and the certified
minimum of ``config/near_pair_certificate.yaml``. The certificate bounds every guarded pose, so no leg inside the box
can come below it; this shows by how much the legs clear it.

    PYTHONPATH=<native build> python bench/near_pair_on_legs.py <store.jsonl> --status proof_failed --json out.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(ORCH / "02-design" / "calcs"))


def main() -> None:
    import near_pair_certificate as N
    from mcore_orc.twin.selfcol import near_pair_certificate
    from mcore_orc.twin.validator import load_config, sample_path
    ap = argparse.ArgumentParser()
    ap.add_argument("store", type=Path)
    ap.add_argument("--status", default=None)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    guard = float(load_config()["rules"]["joint_margin_deg"])
    cert = near_pair_certificate(guard)
    pairs = [N.Pair(x, y, guard) for x, y in N._pairs()]
    rows = [json.loads(x) for x in a.store.read_text().splitlines() if x.strip()]
    rows = [r for r in rows if (a.status is None or r["status"] == a.status) and (r.get("ref") or r.get("ref_raw"))]
    per = {f"{p.a}|{p.b}": [] for p in pairs}
    for r in rows:
        tool = None if r["tool"] in (None, "none") else r["tool"]
        qs = np.radians(np.asarray(sample_path(r.get("ref") or r["ref_raw"], tool), float))
        for p in pairs:
            d = min(p.dist((float(q[p.j[0]]), float(q[p.j[1]]))) for q in qs)
            per[f"{p.a}|{p.b}"].append((round(d, 3), r["id"]))
    out = {"plane_item": "MCORE-266", "store": a.store.name, "status": a.status, "legs": len(rows),
           "certificate_ok": cert["ok"], "pairs": {}}
    for k, v in per.items():
        ds = sorted(v)
        out["pairs"][k] = {"certified_min_mm": cert["pairs"].get(frozenset(k.split("|"))),
                           "leg_min_mm": ds[0][0] if ds else None, "leg_min_id": ds[0][1] if ds else None,
                           "p10_mm": float(np.percentile([d for d, _ in ds], 10)) if ds else None,
                           "median_mm": float(np.median([d for d, _ in ds])) if ds else None}
    print(json.dumps(out, indent=1))
    if a.json:
        a.json.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
