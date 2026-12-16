"""Tessellate the ARM-WEE fork for the SW-ORC twin's fork body (finding F3, design Q5; PM decision 2026-12-16, option
(a), ADR-0023; MCORE-38).

    /Users/raybello/.venvs/mcore-cad/bin/python calcs/fork_cache.py

Reads the ARM-WEE export STEP (frame Fm, MCORE-34) with tools/render.py, tessellates every part at TOL chord
deviation and writes orc/mcore_orc/twin/data/fork_cache.npz with a hash of the STEP. The twin places it in the flange
frame (kinematics.fork_fm_to_flange) and subtracts TOL from every distance. Why not the GLB: the export GLB is
tessellated at 0.003 x the part diagonal (0.69 mm for the 200 mm paddle), a bound the twin must subtract; at 0.1 mm the
fork body is within 0.1 mm of the B-rep (tine to CTS-SPN motor C01: 4.55 mm exact, CTS-SPN design 3D check).
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402

TOL = 0.1
STEP = "stations/arm-station/units/wafer-end-effector/02-design/cad/export/ARM-WEE.step"
OUT = HERE.parent / "orc" / "mcore_orc" / "twin" / "data" / "fork_cache.npz"


def main() -> int:
    src = ROOT / STEP
    data: dict[str, np.ndarray] = {"hash": np.array(hashlib.sha256(src.read_bytes()).hexdigest()[:16]),
                                   "tol": np.array(TOL), "step": np.array(STEP)}
    names, total = [], 0
    for p in R.read_step(src):
        v, f = R.tessellate(p.shape, tol=TOL)
        if len(f) == 0:
            continue
        k = len(names)
        data[f"{k}::v"] = v.astype(np.float64)
        data[f"{k}::f"] = f.astype(np.int32)
        names.append(p.name)
        total += len(f)
        print(f"{p.name:70s} {len(f):7d} triangles  bbox {np.round(v.min(0), 1).tolist()} .. {np.round(v.max(0), 1).tolist()}")
    data["names"] = np.array(names)
    np.savez_compressed(OUT, **data)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB, {len(names)} parts, {total} triangles, "
          f"tol {TOL} mm, hash {data['hash']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
