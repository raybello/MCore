"""The twin hashes a reference store, a checkpoint or a gate report was made at, and the refusal of stale ones (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Two hashes decide whether a planned or proven path is still valid (SW-ORC design 8.3, ADR-0025):

* ``geometry``: ``mcore_orc.cell.geometry_hash()``: the planner version, ``placements.yaml``, ``twin.yaml`` and the
  twin's mesh caches. PR #129 (the detector keep-out boxes, ARM-ATC at the seated park, the native pruned-path fix)
  moved it from ``a4c935d2cd3b07d5`` to ``fbef6b459b9172db``.
* ``plan_rules``: ``mcore_orc.twin.validator.plan_rules_hash()``: what plan mode adds (rules version, tilt margin,
  plan margin, the plan clearance table). ``dede1cecd902ca7a`` is rules v4.

Every row ``p4_refs.py`` writes carries both. A store row without them, or at other hashes, is refused, never reused
silently: ``check_rows`` exits with the counts so the store is re-planned (or ``p4_refs.py reprove``-d where only the
proof changed, which does not change the planned-at hashes).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ORC = Path(__file__).resolve().parents[4] / "02-design" / "orc"
if str(ORC) not in sys.path:
    sys.path.insert(0, str(ORC))

KEYS = ("geometry", "plan_rules")


def current() -> dict[str, str]:
    """The hashes of this checkout."""
    from mcore_orc.cell import geometry_hash
    from mcore_orc.twin.validator import plan_rules_hash
    return {"geometry": geometry_hash(), "plan_rules": plan_rules_hash()}


def stale(rows: list[dict], want: dict[str, str]) -> Counter:
    """Rows whose (geometry, plan_rules) differ from ``want``, counted by the hashes they carry (``None`` = none)."""
    return Counter(tuple(r.get(k) for k in KEYS) for r in rows if any(r.get(k) != want[k] for k in KEYS))


def check_rows(rows: list[dict], where: str, want: dict[str, str] | None = None) -> dict[str, str]:
    """Exit when any row was planned at other hashes than ``want`` (default: this checkout's)."""
    want = want or current()
    bad = stale(rows, want)
    if bad:
        got = ", ".join(f"{n} rows at geometry {g} / rules {p}" for (g, p), n in bad.most_common())
        sys.exit(f"{where}: refused, planned at other twin hashes than geometry {want['geometry']} / rules "
                 f"{want['plan_rules']}: {got}. Re-plan it (p4_refs.py plan / near).")
    return want


def read_rows(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def check_files(paths, want: dict[str, str] | None = None) -> dict[str, str]:
    want = want or current()
    for p in paths:
        check_rows(read_rows(Path(p)), str(p), want)
    return want


if __name__ == "__main__":   # print this checkout's hashes, or check store files against them
    w = current()
    if len(sys.argv) > 1:
        check_files(sys.argv[1:], w)
        print(f"{len(sys.argv) - 1} store file(s) at geometry {w['geometry']} / rules {w['plan_rules']}")
    else:
        print(json.dumps(w))
