"""Self-collision geometry of the reBot B601-DM for the SW-ORC twin (owner direction 2026-12-15; SW-ORC-R37).

Source: Seeed-Projects/reBot-DevArm @ 99255f66f2667e8dd6cf914a09253947290d26e3 (the commit the URDF joints in
`mcore_orc/kinematics.py` come from), `Rebot_Arm_description/DM/meshes/collision/<link>.STL` (CERN-OHL-W-2.0). Each
mesh is in its URDF link frame (visual and collision origins are zero), the frame `kinematics.fk_frames` gives.

Writes `orc/mcore_orc/twin/data/b601dm_collision.npz`: per link the vertices (mm, link frame) and faces decimated to
TARGET triangles, and the measured deviation `dev` = max distance from the original surface samples to the decimated
mesh (mm). The checker subtracts the deviations of both bodies, so a reported distance never exceeds the true one
(within the sampling of 20 000 surface points per link). Run with the shared venv:
    /Users/raybello/.venvs/mcore-cad/bin/python calcs/arm_selfcol_cache.py
Needs trimesh + fast_simplification; downloads ~20 MB into calcs/.rebot_cache/ (not committed).
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
import trimesh

SHA = "99255f66f2667e8dd6cf914a09253947290d26e3"
RAW = f"https://raw.githubusercontent.com/Seeed-Projects/reBot-DevArm/{SHA}/"
HERE = Path(__file__).resolve().parent
CACHE = HERE / ".rebot_cache"
OUT = HERE.parent / "orc" / "mcore_orc" / "twin" / "data" / "b601dm_collision.npz"
LINKS = ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]
TARGET = 16000  # triangles per link (deviation reported per link)
COARSE = 1500   # screening level: a pair clear on the coarse meshes (minus their deviations) is clear


def fetch(rel: str) -> Path:
    p = CACHE / rel
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(RAW + rel, timeout=60) as r:  # noqa: S310 - pinned public source
            p.write_bytes(r.read())
    return p


def point_mesh_max(mesh, pts) -> float:
    """Upper bound of the max distance from the points to the mesh surface: distance to the nearest of 400 000 dense
    samples of the mesh (KD-tree). It can only overestimate (by at most the sample spacing), so it is conservative."""
    from scipy.spatial import cKDTree

    dense, _ = trimesh.sample.sample_surface_even(mesh, 400_000, seed=3)
    d, _ = cKDTree(dense).query(pts)
    return float(np.max(d))


def main() -> None:
    arrays, report = {}, {}
    rng = np.random.default_rng(7)
    for ln in LINKS:
        src = trimesh.load(fetch(f"Rebot_Arm_description/DM/meshes/collision/{ln}.STL"), force="mesh")
        src.apply_scale(1000.0)
        dec = src.simplify_quadric_decimation(face_count=TARGET) if len(src.faces) > TARGET else src
        pts, _ = trimesh.sample.sample_surface(src, 20000, seed=int(rng.integers(1 << 30)))
        dev = point_mesh_max(dec, pts)
        arrays[f"{ln}::v"] = np.asarray(dec.vertices, np.float32)
        arrays[f"{ln}::f"] = np.asarray(dec.faces, np.int32)
        arrays[f"{ln}::dev"] = np.float32(dev)
        crs = src.simplify_quadric_decimation(face_count=COARSE) if len(src.faces) > COARSE else src
        arrays[f"{ln}::cv"] = np.asarray(crs.vertices, np.float32)
        arrays[f"{ln}::cf"] = np.asarray(crs.faces, np.int32)
        arrays[f"{ln}::cdev"] = np.float32(point_mesh_max(crs, pts))
        report[ln] = {"triangles_in": int(len(src.faces)), "triangles_out": int(len(dec.faces)), "dev_mm": round(dev, 3),
                      "coarse_dev_mm": round(float(arrays[f"{ln}::cdev"]), 3)}
    arrays["source"] = np.array(f"Seeed-Projects/reBot-DevArm@{SHA} meshes/collision, CERN-OHL-W-2.0")
    np.savez_compressed(OUT, **arrays)
    print(json.dumps({"out": str(OUT.name), "bytes": OUT.stat().st_size, "links": report}, indent=1))


if __name__ == "__main__":
    main()
