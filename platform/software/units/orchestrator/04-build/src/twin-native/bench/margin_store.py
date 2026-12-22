"""A held-out store whose references all carry the plan clearance margin (MCORE-266, SW-ORC Q18, coordinator item 4).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The rows are:
- the references that pass the margin as planned (``replan_clearance.py`` check);
- the ones re-planned to it (the ``<store>.replan.jsonl`` rows with status ok).

Every other row is dropped. The Gen 3 policy is evaluated on it under the same DR to check that the twin violations
left under drive mode (c) were the references' missing margin.

    python bench/margin_store.py --check <check.json> --store <store.jsonl> --replan <store.replan.jsonl> --out <out.jsonl>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", type=Path, required=True)
    ap.add_argument("--store", type=Path, required=True)
    ap.add_argument("--replan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rows = [json.loads(x) for x in a.store.read_text().splitlines() if x.strip()]
    ok = {c["id"] for c in list(json.loads(a.check.read_text())["stores"].values())[0]["checks"] if c["ok"]}
    rep = {}
    if a.replan.exists():
        for x in a.replan.read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                if r.get("status") == "ok":
                    rep[r["id"]] = r
    out = [rep[r["id"]] if r["id"] in rep else r for r in rows if r["id"] in ok or r["id"] in rep]
    a.out.write_text("".join(json.dumps(r) + "\n" for r in out))
    print(f"{len(out)} references with the margin: {len([r for r in out if r['id'] in ok])} as planned, "
          f"{len([r for r in out if r['id'] in rep])} re-planned")


if __name__ == "__main__":
    main()
