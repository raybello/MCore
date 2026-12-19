"""Load a twin pack (``scripts/export_twin_pack.py``) and build the evaluator's moving-body models (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

A pack is refused when it no longer matches the checkout: its ``twin.yaml`` hash and the SW-ORC transits geometry
hash (placements, twin.yaml, step and fork caches) are compared with the files on disk, both with LF line ends.

Moving-body models (``MovingModel``), each a grouped point set with covering radii (``surface_samples``):

* ``link1..link6`` (spheres): the ARM-INT link point model, radius ``max(r, 1)/0.93`` (the twin's icospheres); checked
  against every static body except the park-cradle parts;
* ``link1~v..link6~v`` (vendor): vertex + edge samples of the B601-DM vendor collision meshes (radius <= 0.25 mm),
  checked against the cradle parts only (the twin's exact link-mesh floor, SW-ORC-R37) and, with ``base_link~v``, in
  the self check; mesh-to-mesh pairs are queried in both directions (the evaluator adds edge samples of the cradle
  parts), which bounds the polyhedral distance from below;
* ``link1~f..link6~f`` (vendorface): face samples of the vendor meshes (radius <= 0.75 mm) against every other static
  body: the twin measures the vendor mesh on every link pair whose check hull is under the rule and takes the
  smaller of the point model and the vendor mesh (MCORE-271), so the evaluator does too;
* ``tool-fork``, ``tool-none``, ``tool-docking``, ``fork-neck`` (the ARM-WEE fork mesh), ``fork-tines`` (ICD-03 3.2
  boxes) and ``wafer`` (the true wafer, ``wee_params.WAFER_T_MAX`` = 0.550 mm, not the twin's 0.6 mm prism and not the
  1.0 mm PhysX contact hull).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .cell_spec import compute_transits_geometry_hash
from .sources import find_repo_root
from .surface_samples import GroupedPoints, group_points, sample_edges, sample_mesh, sphere_points, wafer_prism
from .twin_rules import TWIN_YAML_REL, TwinRules

DEFAULT_PACK_REL = "platform/software/units/orchestrator/04-build/src/isaac-rl/outputs/twin_pack/twin_pack.npz"
SAMPLE_RADIUS_MM = 0.5      # covering radius of the face samples of tool meshes (largest under-estimate per sample)
EDGE_SPACING_MM = 0.5       # vertex + edge samples of mesh-to-mesh pairs (vendor links, cradle): radius <= 0.25 mm
VENDOR_FACE_RADIUS_MM = 0.75  # face samples of the vendor links against every other static body (MCORE-271)
GROUP_CELL_MM = 8.0         # mesh sample groups
SPHERE_GROUP_CELL_MM = 15.0


class StalePackError(RuntimeError):
    """The pack was made from other geometry or rules than the checkout holds."""


@dataclass
class MovingModel:
    name: str
    report: str               # pair key ``a`` in the twin's results
    kind: str                 # link | tool | wafer
    model: str                # spheres | vendor | mesh
    frame: str                # fr0..fr6 | flange | paddle
    deviation: float          # subtracted from every distance (tessellation / decimation bound)
    groups: GroupedPoints
    aabb_verts: np.ndarray | None   # the twin's box vertices (walls, deck, prefilter); None for vendor models
    band_verts: np.ndarray | None   # the twin's in_band vertices


@dataclass
class TwinPack:
    meta: dict[str, Any]
    static_meta: list[dict[str, Any]]
    static_verts: list[np.ndarray]
    static_faces: list[np.ndarray]
    moving: list[MovingModel]
    vendor: dict[str, tuple[np.ndarray, np.ndarray, float]]   # self-check target meshes (link frame, mm)
    self_meta: dict[str, Any]
    band_box: np.ndarray       # [2,3]
    walls: dict[str, Any]
    kin: dict[str, Any]

    def model(self, name: str) -> MovingModel:
        return next(m for m in self.moving if m.name == name)


def _lf_sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def check_pack(meta: dict[str, Any], repo_root: Path) -> None:
    """Raise :class:`StalePackError` unless the pack matches ``twin.yaml`` and the transits geometry on disk."""
    want_yaml = _lf_sha16(repo_root / TWIN_YAML_REL)
    _full, geo = compute_transits_geometry_hash(repo_root)
    if meta.get("twin_yaml_sha16") != want_yaml or meta.get("geometry_hash16") != geo:
        raise StalePackError(f"twin pack is stale (pack twin.yaml {meta.get('twin_yaml_sha16')} / geometry "
                             f"{meta.get('geometry_hash16')}, checkout {want_yaml} / {geo}): re-run "
                             "scripts/export_twin_pack.py")


def _mesh_model(name, report, kind, frame, dev, v, f, aabb, band, radius) -> MovingModel:
    p, r = sample_mesh(v, f, radius)
    return MovingModel(name, report, kind, "mesh", frame, dev, group_points(p, r, GROUP_CELL_MM), aabb, band)


def build_models(z: Any, rules: TwinRules, radius: float = SAMPLE_RADIUS_MM) -> tuple[list[MovingModel], dict]:
    """Moving-body models from the pack arrays ``z`` (npz-like mapping)."""
    moving_meta = json.loads(str(z["moving_meta"]))
    self_meta = json.loads(str(z["self_meta"]))
    out: list[MovingModel] = []
    for mm in moving_meta:
        n = mm["name"]
        if mm["kind"] == "link":
            p, r = sphere_points(z[f"m:{n}::spheres"])
            out.append(MovingModel(n, n, "link", "spheres", mm["frame"], 0.0,
                                   group_points(p, r, SPHERE_GROUP_CELL_MM), z[f"m:{n}::aabb"], z[f"m:{n}::aabb"]))
        elif n == "wafer":
            v, f = wafer_prism(float(rules.wafer_t_max.value))
            out.append(_mesh_model(n, n, "wafer", mm["frame"], 0.0, v, f, v, v, radius))
        else:
            v, f = z[f"m:{n}::v"], z[f"m:{n}::f"]
            aabb = z[f"m:{n}::aabb"] if f"m:{n}::aabb" in z else v
            out.append(_mesh_model(n, n, "tool", mm["frame"], float(mm["deviation"]), v, f, aabb, v, radius))
    vendor = {}
    for i, ln in enumerate(self_meta["links"]):
        v, f, dev = z[f"v:{ln}::v"], z[f"v:{ln}::f"], float(z[f"v:{ln}::dev"])
        vendor[ln] = (v, f, dev)
        p, r = sample_edges(v, f, EDGE_SPACING_MM)
        out.append(MovingModel(f"{ln}~v", ln, "link", "vendor", f"fr{i}", dev, group_points(p, r, GROUP_CELL_MM),
                               None, None))
        if ln != "base_link":   # MCORE-271: the twin measures the vendor mesh against every static body
            p, r = sample_mesh(v, f, VENDOR_FACE_RADIUS_MM)
            out.append(MovingModel(f"{ln}~f", ln, "link", "vendorface", f"fr{i}", dev,
                                   group_points(p, r, GROUP_CELL_MM), None, None))
    return out, vendor


def load_twin_pack(path: Path | None = None, rules: TwinRules | None = None, repo_root: Path | None = None,
                   check: bool = True, radius: float = SAMPLE_RADIUS_MM, cache: bool = True) -> TwinPack:
    """Load and check a pack; the moving models are cached next to it (``samples_<hash>.npz``)."""
    from .twin_rules import load_twin_rules

    root = repo_root or find_repo_root()
    path = path or root / DEFAULT_PACK_REL
    rules = rules or load_twin_rules(root)
    z = np.load(path, allow_pickle=False)
    meta = json.loads(str(z["pack_meta"]))
    if check:
        check_pack(meta, root)
    static_meta = json.loads(str(z["static_meta"]))
    key = f"v3{VENDOR_FACE_RADIUS_MM}{meta}{radius}{EDGE_SPACING_MM}{rules.wafer_t_max.value}"
    tag = hashlib.sha256(key.encode()).hexdigest()[:12]
    cache_path = path.with_name(f"samples_{tag}.npz")
    moving, vendor = None, None
    if cache and cache_path.exists():
        moving, vendor = _load_models(cache_path, z)
    if moving is None:
        moving, vendor = build_models(z, rules, radius)
        if cache:
            _save_models(cache_path, moving)
    kin = json.loads(str(z["kin::scalars"]))
    kin.update({"mount": z["kin::mount"], "fixed": z["kin::fixed"], "zsign": z["kin::zsign"],
                "q_lo": z["kin::q_lo"], "q_hi": z["kin::q_hi"]})
    return TwinPack(meta=meta, static_meta=static_meta,
                    static_verts=[z[f"s{i}::v"] for i in range(len(static_meta))],
                    static_faces=[z[f"s{i}::f"] for i in range(len(static_meta))],
                    moving=moving, vendor=vendor, self_meta=json.loads(str(z["self_meta"])),
                    band_box=z["band_box"], walls=json.loads(str(z["walls"])), kin=kin)


_FIELDS = ("points", "radius", "start", "centre", "group_radius", "sub0", "sub_centre", "sub_radius")


def _save_models(path: Path, models: list[MovingModel]) -> None:
    arrays: dict[str, Any] = {"models": np.array(json.dumps([
        {"name": m.name, "report": m.report, "kind": m.kind, "model": m.model, "frame": m.frame,
         "deviation": m.deviation} for m in models]))}
    for i, m in enumerate(models):
        for fld in _FIELDS:
            arrays[f"{i}::{fld}"] = getattr(m.groups, fld)
        if m.aabb_verts is not None:
            arrays[f"{i}::aabb"] = m.aabb_verts
            arrays[f"{i}::band"] = m.band_verts
    np.savez(path, **arrays)


def _load_models(path: Path, z: Any) -> tuple[list[MovingModel], dict] | tuple[None, None]:
    c = np.load(path, allow_pickle=False)
    out = []
    for i, d in enumerate(json.loads(str(c["models"]))):
        g = GroupedPoints(*(c[f"{i}::{fld}"] for fld in _FIELDS))
        aabb = c[f"{i}::aabb"] if f"{i}::aabb" in c else None
        band = c[f"{i}::band"] if f"{i}::band" in c else None
        out.append(MovingModel(d["name"], d["report"], d["kind"], d["model"], d["frame"], d["deviation"], g, aabb,
                               band))
    self_meta = json.loads(str(z["self_meta"]))
    vendor = {ln: (z[f"v:{ln}::v"], z[f"v:{ln}::f"], float(z[f"v:{ln}::dev"])) for ln in self_meta["links"]}
    return out, vendor
