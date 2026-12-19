"""Load the cell geometry the way tools/assemble_cell.py does: units.yaml + placements.yaml + each unit's
`02-design/cad/export/<UNIT>.glb` (glTF metres Y-up -> bench millimetres Z-up), a committed tessellation cache for
units that only have a STEP (`twin/data/step_cache.npz`, made by calcs/twin_cache.py), else the envelope box.
Each part keeps its name, so a check can say which part collides (SW-ORC-R29).
"""
from __future__ import annotations

import fnmatch
import hashlib
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from .. import paths

HERE = Path(__file__).resolve().parent
CACHE = HERE / "data" / "step_cache.npz"
GLTF_TO_MM_ZUP = np.linalg.inv(np.array([[0.001, 0, 0, 0], [0, 0, 0.001, 0], [0, -0.001, 0, 0], [0, 0, 0, 1]]))


def transform(position=(0, 0, 0), rotation=(0, 0, 0)) -> np.ndarray:
    """Same convention as tools/render.py: rotate about X, then Y, then Z (fixed, degrees), then translate (mm)."""
    rx, ry, rz = (math.radians(a) for a in rotation)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    m = np.eye(4)
    m[:3, :3] = (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
                 @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))
    m[:3, 3] = position
    return m


def frame_matrix(name, frames, depth=0) -> np.ndarray:
    if not name:
        return np.eye(4)
    f = frames[name]
    return frame_matrix(f.get("frame"), frames, depth + 1) @ transform(f.get("position", [0, 0, 0]),
                                                                       f.get("rotation", [0, 0, 0]))


def tess_deviation(verts: np.ndarray) -> float:
    """Upper bound of the chord deviation tools/render.py tessellate() used for a part: clamp(0.003 × bbox diagonal,
    0.05, 2.0) mm. The true surface lies within this distance of the mesh."""
    if len(verts) == 0:
        return 0.0
    d = float(np.linalg.norm(verts.max(0) - verts.min(0)))
    return min(max(0.05, 0.003 * d), 2.0)


@dataclass
class Part:
    unit: str
    name: str
    verts: np.ndarray   # bench mm
    faces: np.ndarray
    deviation: float
    source: str         # glb | step-cache | envelope


@dataclass
class CellGeometry:
    parts: list[Part] = field(default_factory=list)
    sources: dict[str, str] = field(default_factory=dict)
    placements: dict = field(default_factory=dict)
    handoffs: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def box(lo, hi) -> tuple[np.ndarray, np.ndarray]:
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
                  [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return v, f


def _apply(m, v):
    return v @ m[:3, :3].T + m[:3, 3]


def load_glb(path: Path) -> list[tuple[str, np.ndarray, np.ndarray]]:
    import trimesh

    scene = trimesh.load(path, force="scene")
    out = []
    for node in scene.graph.nodes_geometry:
        m, gname = scene.graph[node]
        g = scene.geometry[gname]
        v = _apply(GLTF_TO_MM_ZUP @ m, np.asarray(g.vertices, float))
        out.append((node, v, np.asarray(g.faces, np.int64)))
    return out


def step_sources_hash(entries: dict) -> str:
    h = hashlib.sha256()
    for u in sorted(entries):
        p = paths.repo_root() / entries[u]
        h.update(u.encode())
        h.update(paths.text_bytes(p) if p.exists() else b"missing")   # LF on every OS (MCORE-271)
    return h.hexdigest()[:16]


def load_cell(with_cache: bool = True) -> CellGeometry:
    root = paths.repo_root()
    reg = yaml.safe_load(paths.units_registry().read_text())
    layout = yaml.safe_load(paths.placements().read_text())
    frames = layout.get("frames") or {}
    entries = layout.get("units") or {}
    unit_paths = {u["id"]: u["path"] for u in reg["units"]}
    geo = CellGeometry(placements=entries, handoffs=layout.get("handoffs") or {})
    cache = None
    if with_cache and CACHE.exists():
        cache = np.load(CACHE, allow_pickle=False)
        step_entries = {u: e["step"] for u, e in entries.items() if "step" in e}
        if str(cache["hash"]) != step_sources_hash(step_entries):
            geo.warnings.append("twin STEP cache is stale: re-run calcs/twin_cache.py")
    for uid, e in entries.items():
        m = frame_matrix(e.get("frame"), frames) @ transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))
        excl = e.get("exclude") or []
        glb = root / unit_paths.get(uid, "?") / "02-design" / "cad" / "export" / f"{uid}.glb"
        loaded = []
        if "step" not in e and glb.exists():
            loaded = [(n, v, f) for n, v, f in load_glb(glb)]
            src = "glb"
        elif cache is not None and f"{uid}::names" in cache.files:
            names = [str(s) for s in cache[f"{uid}::names"]]
            for i, n in enumerate(names):
                loaded.append((n, cache[f"{uid}::{i}::v"].astype(float), cache[f"{uid}::{i}::f"].astype(np.int64)))
            src = "step-cache"
        else:
            src = "envelope"
        if loaded:
            for n, v, f in loaded:
                short = n.split("/", 1)[-1]
                if any(fnmatch.fnmatch(short, x) for x in excl):
                    continue
                dev = float(cache["tol"]) if src == "step-cache" else tess_deviation(v)
                geo.parts.append(Part(uid, short, _apply(m, v), f, dev, src))
        elif e.get("envelope"):
            v, f = box(e["envelope"]["min"], e["envelope"]["max"])
            geo.parts.append(Part(uid, f"{uid} envelope", v, f, 0.0, src))
        else:
            continue
        geo.sources[uid] = src
    return geo
