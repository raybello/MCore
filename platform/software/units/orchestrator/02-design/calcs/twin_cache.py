"""Tessellate the STEP-only units of placements.yaml for the SW-ORC twin (SW-ORC-R27).

    /Users/raybello/.venvs/mcore-cad/bin/python calcs/twin_cache.py

Units whose placement maps a STEP (`step:`; the PRS units, built before ADR-0018) have no GLB export yet. This script
reads those STEPs with tools/render.py (the renderer every unit uses), tessellates each part at 0.3 mm chord deviation
in the unit's local frame, and writes orc/mcore_orc/twin/data/step_cache.npz with a hash of the STEP files, so the
twin can run in CI without OpenCascade and warns when the cache is stale. It goes away when those units write their
own `cad/export/<UNIT>.glb` (design Q7).
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402

TOL = 0.3
OUT = HERE.parent / "orc" / "mcore_orc" / "twin" / "data" / "step_cache.npz"
SKIP = {"ELC-MCB"}  # under the deck, out of the arm's reach (placements.yaml)


def main() -> int:
    layout = yaml.safe_load((ROOT / "00-program/layout/placements.yaml").read_text())
    entries = {u: e["step"] for u, e in layout["units"].items() if "step" in e}
    h = hashlib.sha256()
    for u in sorted(entries):
        h.update(u.encode())
        h.update((ROOT / entries[u]).read_bytes().replace(b"\r\n", b"\n"))   # as geometry.step_sources_hash
    data: dict[str, np.ndarray] = {"hash": np.array(h.hexdigest()[:16]), "tol": np.array(TOL)}
    total = 0
    for u, step in sorted(entries.items()):
        if u in SKIP:
            continue
        parts = R.read_step(ROOT / step)
        names = []
        for i, p in enumerate(parts):
            v, f = R.tessellate(p.shape, tol=TOL)
            if len(f) == 0:
                continue
            k = len(names)
            data[f"{u}::{k}::v"] = v.astype(np.float32)
            data[f"{u}::{k}::f"] = f.astype(np.int32)
            names.append(p.name)
            total += len(f)
        data[f"{u}::names"] = np.array(names)
        print(f"{u}: {len(names)} parts")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, **data)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB, {total} triangles, hash {data['hash']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
