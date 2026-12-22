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
`--fetch-only` only fetches and verifies the seven meshes (SHA-256 pins): CI and the cell PC run it so the twin can
re-measure close link distances on the full-resolution mesh (L1b, `twin/selfcol.full_links`).
The `::dev` / `::cdev` values written here are sampled; `arm_link_hausdorff.py` replaces them with rigorous bounds
(run it after this script).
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


# SHA-256 of the full-resolution collision meshes at SHA: the twin's exact link refinement (L1b, selfcol.full_links)
# and the Hausdorff bounds (arm_link_hausdorff.py) use exactly these files
PINS = {
    "base_link": "14d98e291f5eb20ce50886fcbc99427606a46ea5cc60fe3e89326e7c45b3d73f",
    "link1": "33fc9ebe2654cc27d47edd97fb90b13d2611ed2eba734332b9110d93c24cc25d",
    "link2": "3dc33c484f02966f43c37b38d848669d31018140a56e3ac5c9366add36cc3fa0",
    "link3": "783383016dbe0a258bd94e7fffb66c7056c9aa9dd42b61e5abb24cb228a99035",
    "link4": "95364d6a7008b62fe173f447219c2ce2cd2e6f0882997374cb1d8f60652c5848",
    "link5": "19ea62cabf41394d4de0ce4437298484227f37fe5e0f99c20cea2d260ede45e8",
    "link6": "6315a8ae1c03a2806f9e3ade2ca7e8740f34dfe05898fc02b620b0a2e459546a",
}


def fetch(rel: str) -> Path:
    p = CACHE / rel
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(RAW + rel, timeout=60) as r:  # noqa: S310 - pinned public source
            p.write_bytes(r.read())
    return p


def fetch_meshes() -> None:
    """Fetch (or verify) the seven full-resolution collision meshes into calcs/.rebot_cache (not committed, ~20 MB)."""
    import hashlib
    for ln in LINKS:
        f = fetch(f"Rebot_Arm_description/DM/meshes/collision/{ln}.STL")
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        if h != PINS[ln]:
            f.unlink()
            raise SystemExit(f"{ln}.STL: sha256 {h} != pinned {PINS[ln]}")
    print("vendor meshes ok:", CACHE)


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
    import sys
    fetch_meshes() if "--fetch-only" in sys.argv else main()
