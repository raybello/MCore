#!/usr/bin/env python3
"""Deterministic CLI-driven CAD-to-USD pipeline for MCore (Phase 1, MCORE-263).

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)

Converts MCore's authoritative layout (00-program/layout/placements.yaml,
00-program/layout/materials.yaml, 00-program/units.yaml, all 30/30 hardware/electronics
unit CAD exports, reBot B601-DM URDF/meshes, and SW-ORC twin.yaml) into layered
OpenUSD assets (metersPerUnit=1.0, upAxis="Z", Deck Frame D):

  1. wafer_100mm.usd   - 100.0 x 0.525 mm, 9.6 g Si wafer with thin-disk inertia (visual 0.525 mm,
                         collision hull 1.0 mm grown upward from the underside, see physics_spec)
  2. arm_wee_fork.usd  - ARM-WEE paddle, neck, 3 ESD-PEEK pads, pad_center (Fp)
  3. arm_b601dm.usd    - Articulated 6-DOF reBot B601-DM + ARM-ATC + ARM-WEE
  4. prs_tools.usd     - PRS-T1S, PRS-T2P, PRS-T3D, PRS-T4N with CAD & masses
  5. mcore_cell.usd    - Full 30-unit articulated cell in Deck Frame D + walls

Also emits ``benchmarks/p1_usd_manifest.json`` with embedded ``mcore_git_sha`` and
``transits_geometry_hash`` for drift detection. Heavy USD files are written into a
gitignored output directory (default: ``outputs/usd``).

Usage (RBPC):
  set CUDA_VISIBLE_DEVICES=0
  C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts/export_isaac_usd.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from mcore_isaac_rl.cell_spec import (  # noqa: E402
    ArticulationSpec,
    CellSpec,
    MaterialSpec,
    UnitPlacementSpec,
    load_cell_spec,
    resolve_material,
)
from mcore_isaac_rl.kinematics_ref import (  # noqa: E402
    ATC_MASTER_MASS_KG,
    FLANGE_Z6_M,
    LINK_NAMES,
    MOUNT_DECK_POS_M,
    MOUNT_YAW_RAD,
    PRS_TOOLS,
    SOFT_MARGIN_RAD,
    URDF_COM_M,
    URDF_JOINTS,
    URDF_MASS_KG,
    WAFER_100MM,
    WEE_CG_FM_M,
    WEE_PADS_FP_M,
    WEE_TOTAL_MASS_KG,
    axis_angle_to_rot,
    fk_frames_deck,
    fm_from_fp_m,
    fork_fm_to_flange_m,
    make_transform,
    rot_to_quat_wxyz,
    rpy_to_rot,
)
from mcore_isaac_rl.mechanism_spec import DESIGNED_FITS, MechanismDrive, load_mechanism_drives  # noqa: E402
from mcore_isaac_rl.physics_spec import WAFER_COLLISION_THICKNESS_M  # noqa: E402

# glTF (metres, Y-up) -> MCore local frame (metres, Z-up): exact match to mcore_orc.twin.geometry
GLTF_TO_M_ZUP = np.array(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ],
    dtype=float,
)


def _sanitize_prim_name(name: str, used: set[str] | None = None) -> str:
    clean = re.sub(r"[^A-Za-z0-9_]", "_", name.strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    if not clean:
        clean = "part"
    if clean[0].isdigit():
        clean = f"p_{clean}"
    if used is not None:
        base = clean
        idx = 2
        while clean in used:
            clean = f"{base}_{idx}"
            idx += 1
        used.add(clean)
    return clean


def _apply_transform(M: np.ndarray, verts: np.ndarray) -> np.ndarray:
    return verts @ M[:3, :3].T + M[:3, 3]


def _load_glb_parts_m(path: Path) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Load a unit GLB (glTF metres Y-up) into local Z-up metres."""
    scene = trimesh.load(str(path), force="scene")
    out: list[tuple[str, np.ndarray, np.ndarray]] = []
    for node in scene.graph.nodes_geometry:
        mat, gname = scene.graph[node]
        g = scene.geometry[gname]
        v = _apply_transform(GLTF_TO_M_ZUP @ mat, np.asarray(g.vertices, dtype=float))
        f = np.asarray(g.faces, dtype=np.int64)
        short = node.split("/", 1)[-1]
        out.append((short, v, f))
    return out


def _load_step_cache_parts_m(cache_npz: Any, unit_id: str) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Load a unit from mcore_orc step_cache.npz (local mm Z-up) into local metres Z-up."""
    names = [str(s) for s in cache_npz[f"{unit_id}::names"]]
    out: list[tuple[str, np.ndarray, np.ndarray]] = []
    for i, name in enumerate(names):
        v = cache_npz[f"{unit_id}::{i}::v"].astype(float) * 1e-3
        f = cache_npz[f"{unit_id}::{i}::f"].astype(np.int64)
        short = name.split("/", 1)[-1]
        out.append((short, v, f))
    return out


def _load_stl_parts_m(path: Path, unit_id: str) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Load an STL mesh (local mm Z-up) into local metres Z-up."""
    mesh = trimesh.load(str(path), force="mesh")
    v = np.asarray(mesh.vertices, dtype=float) * 1e-3
    f = np.asarray(mesh.faces, dtype=np.int64)
    return [(path.stem, v, f)]


def _load_unit_parts_local_m(
    unit: UnitPlacementSpec,
    repo_root: Path,
    step_cache: Any,
) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Load filtered local-frame (metres, Z-up) meshes for one unit."""
    if unit.source_kind == "glb":
        assert unit.source_relpath is not None
        raw = _load_glb_parts_m(repo_root / unit.source_relpath)
    elif unit.source_kind == "step_cache":
        raw = _load_step_cache_parts_m(step_cache, unit.unit_id)
    elif unit.source_kind == "stl":
        assert unit.source_relpath is not None
        raw = _load_stl_parts_m(repo_root / unit.source_relpath, unit.unit_id)
    else:
        raise RuntimeError(f"Unit {unit.unit_id} has no CAD source (source_kind={unit.source_kind})")

    filtered: list[tuple[str, np.ndarray, np.ndarray]] = []
    for name, v, f in raw:
        if any(fnmatch.fnmatch(name, pat) for pat in unit.exclude_patterns):
            continue
        if any(fnmatch.fnmatch(name, pat) for pat in unit.ignore_part_patterns):
            continue
        if len(v) == 0 or len(f) == 0:
            continue
        filtered.append((name, v, f))
    return filtered


def _wafer_prism_m(n: int = 64, thickness_m: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Build the 100 mm wafer prism with SEMI flat at +Y = 47.29 mm, z in [0, thickness] (default 0.525 mm)."""
    r = WAFER_100MM.radius_m / math.cos(math.pi / n)
    flat_y = WAFER_100MM.flat_dist_m
    t = WAFER_100MM.thickness_m if thickness_m is None else thickness_m
    ring = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)]
    poly: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if y0 <= flat_y:
            poly.append((x0, y0))
        if (y0 - flat_y) * (y1 - flat_y) < 0.0:
            s = (flat_y - y0) / (y1 - y0)
            poly.append((x0 + s * (x1 - x0), flat_y))
    k = len(poly)
    verts = np.array([(x, y, 0.0) for x, y in poly] + [(x, y, t) for x, y in poly], dtype=float)
    faces: list[tuple[int, int, int]] = []
    for i in range(1, k - 1):
        faces.append((0, i + 1, i))
        faces.append((k, k + i, k + i + 1))
    for i in range(k):
        j = (i + 1) % k
        faces.append((i, j, k + j))
        faces.append((i, k + j, k + i))
    return verts, np.array(faces, dtype=np.int64)


# ------------------------------------------------------------------ USD helpers (require pxr)
def _init_stage(path: Path, default_prim_name: str, spec: CellSpec):
    from pxr import Usd, UsdGeom

    path.parent.mkdir(parents=True, exist_ok=True)
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    root_xform = UsdGeom.Xform.Define(stage, f"/{default_prim_name}")
    stage.SetDefaultPrim(root_xform.GetPrim())
    layer = stage.GetRootLayer()
    layer.customLayerData = {
        "plane_item": "MCORE-263",
        "mcore_git_sha": spec.mcore_git_sha,
        "transits_geometry_sha256": spec.transits_geometry_sha256,
        "transits_geometry_hash16": spec.transits_geometry_hash16,
        "deck_top_z_m": float(spec.deck_top_z_m),
        "coordinate_frame": "D (deck origin, Z=0 deck top, X right, Y back, Z up)",
    }
    return stage, root_xform


def _set_xform_matrix(prim, M: np.ndarray) -> None:
    """Set translate + orient (double-precision quaternion) xformOps from a rigid 4x4 matrix."""
    from pxr import Gf, UsdGeom

    xf = UsdGeom.Xformable(prim)
    xf.ClearXformOpOrder()
    t = M[:3, 3]
    q = rot_to_quat_wxyz(M[:3, :3])
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(float(t[0]), float(t[1]), float(t[2])))
    xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q[0], Gf.Vec3d(q[1], q[2], q[3])))


def _get_or_create_material(stage, mat_cache: dict[str, Any], mat_spec: MaterialSpec, scope_path: str = "/Materials"):
    from pxr import Gf, Sdf, UsdGeom, UsdShade

    key = (
        f"{mat_spec.colour_hex}_{mat_spec.metallic:.2f}_{mat_spec.roughness:.2f}_{mat_spec.opacity:.2f}"
    )
    if key in mat_cache:
        return mat_cache[key]

    if not stage.GetPrimAtPath(scope_path):
        UsdGeom.Scope.Define(stage, scope_path)
    mat_name = _sanitize_prim_name(f"mat_{mat_spec.colour_hex.lstrip('#')}_{len(mat_cache)}")
    mat_path = f"{scope_path}/{mat_name}"
    material = UsdShade.Material.Define(stage, mat_path)
    shader = UsdShade.Shader.Define(stage, f"{mat_path}/PreviewSurface")
    shader.CreateIdAttr("UsdPreviewSurface")
    r, g, b = mat_spec.rgb_linear
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(float(r), float(g), float(b)))
    shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(float(mat_spec.metallic))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(float(mat_spec.roughness))
    shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(float(mat_spec.opacity))
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    mat_cache[key] = material
    return material


def _write_mesh_prim(
    stage,
    prim_path: str,
    verts: np.ndarray,
    faces: np.ndarray,
    mat_cache: dict[str, Any],
    mat_spec: MaterialSpec | None = None,
    collision: str | None = None,  # "triangle_mesh" | "convex_decomposition" | "convex_hull" | None
    unit_id: str | None = None,
    part_name: str | None = None,
    mat_scope: str = "/Materials",
):
    from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdPhysics, UsdShade, Vt

    mesh = UsdGeom.Mesh.Define(stage, prim_path)
    pts = [Gf.Vec3f(float(x), float(y), float(z)) for x, y, z in verts]
    mesh.CreatePointsAttr(Vt.Vec3fArray(pts))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(faces)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(faces.reshape(-1).astype(np.int32).tolist()))
    lo = verts.min(axis=0)
    hi = verts.max(axis=0)
    mesh.CreateExtentAttr(
        Vt.Vec3fArray(
            [
                Gf.Vec3f(float(lo[0]), float(lo[1]), float(lo[2])),
                Gf.Vec3f(float(hi[0]), float(hi[1]), float(hi[2])),
            ]
        )
    )
    mesh.CreateSubdivisionSchemeAttr("none")
    prim = mesh.GetPrim()

    if unit_id:
        prim.CreateAttribute("mcore:unitId", Sdf.ValueTypeNames.String).Set(unit_id)
    if part_name:
        prim.CreateAttribute("mcore:partName", Sdf.ValueTypeNames.String).Set(part_name)

    if mat_spec is not None:
        material = _get_or_create_material(stage, mat_cache, mat_spec, scope_path=mat_scope)
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(material)

    if collision == "triangle_mesh":
        UsdPhysics.CollisionAPI.Apply(prim)
        mc = UsdPhysics.MeshCollisionAPI.Apply(prim)
        mc.CreateApproximationAttr("none")
    elif collision == "convex_decomposition":
        UsdPhysics.CollisionAPI.Apply(prim)
        mc = UsdPhysics.MeshCollisionAPI.Apply(prim)
        mc.CreateApproximationAttr("convexDecomposition")
        cd = PhysxSchema.PhysxConvexDecompositionCollisionAPI.Apply(prim)
        cd.CreateHullVertexLimitAttr(64)
        cd.CreateMaxConvexHullsAttr(16)
        cd.CreateVoxelResolutionAttr(500000)
        cd.CreateShrinkWrapAttr(True)
    elif collision == "convex_hull":
        UsdPhysics.CollisionAPI.Apply(prim)
        mc = UsdPhysics.MeshCollisionAPI.Apply(prim)
        mc.CreateApproximationAttr("convexHull")

    return mesh


def _apply_mass(
    prim,
    mass_kg: float,
    com_m: tuple[float, float, float] | None = None,
    diag_inertia: tuple[float, float, float] | None = None,
) -> None:
    from pxr import Gf, UsdPhysics

    mass_api = UsdPhysics.MassAPI.Apply(prim)
    mass_api.CreateMassAttr(float(mass_kg))
    if com_m is not None:
        mass_api.CreateCenterOfMassAttr(Gf.Vec3f(float(com_m[0]), float(com_m[1]), float(com_m[2])))
    if diag_inertia is not None:
        ix, iy, iz = (float(v) for v in diag_inertia)
        mass_api.CreateDiagonalInertiaAttr(Gf.Vec3f(ix, iy, iz))


# ------------------------------------------------------------------ Asset 1: wafer_100mm.usd
def export_wafer_usd(out_dir: Path, spec: CellSpec) -> dict[str, Any]:
    from pxr import UsdGeom, UsdPhysics

    usd_path = out_dir / "wafer_100mm.usd"
    stage, root = _init_stage(usd_path, "Wafer_100mm", spec)
    mat_cache: dict[str, Any] = {}

    UsdPhysics.RigidBodyAPI.Apply(root.GetPrim())
    _apply_mass(
        root.GetPrim(),
        mass_kg=WAFER_100MM.mass_kg,
        com_m=(0.0, 0.0, 0.5 * WAFER_100MM.thickness_m),
        diag_inertia=WAFER_100MM.inertia_diag_kg_m2,
    )

    verts, faces = _wafer_prism_m(n=64)
    wafer_mat = resolve_material(spec.materials_raw, "PRS-CHK", "WAFER_100mm")
    _write_mesh_prim(
        stage,
        "/Wafer_100mm/wafer_mesh",
        verts,
        faces,
        mat_cache,
        mat_spec=wafer_mat,
        collision=None,
        unit_id="WAFER-100MM",
        part_name="Si_wafer_100mm_oxidized",
        mat_scope="/Wafer_100mm/Materials",
    )
    # Collision hull: PhysX convex cooking flattens hulls thinner than 0.7 mm (they fall through the pads), so the
    # collider is WAFER_COLLISION_THICKNESS_M thick with its bottom face at the real underside (contact dynamics only).
    c_verts, c_faces = _wafer_prism_m(n=64, thickness_m=WAFER_COLLISION_THICKNESS_M)
    col = _write_mesh_prim(
        stage,
        "/Wafer_100mm/wafer_collider",
        c_verts,
        c_faces,
        mat_cache,
        mat_spec=None,
        collision="convex_hull",
        unit_id="WAFER-100MM",
        part_name="Si_wafer_100mm_collision_hull",
        mat_scope="/Wafer_100mm/Materials",
    )
    UsdGeom.Imageable(col.GetPrim()).CreatePurposeAttr(UsdGeom.Tokens.guide)
    stage.GetRootLayer().Save()
    return {
        "file": usd_path.name,
        "default_prim": "/Wafer_100mm",
        "diameter_m": WAFER_100MM.diameter_m,
        "thickness_m": WAFER_100MM.thickness_m,
        "mass_kg": WAFER_100MM.mass_kg,
        "inertia_diag_kg_m2": list(WAFER_100MM.inertia_diag_kg_m2),
        "collider": "convexHull",
        "collision_thickness_m": WAFER_COLLISION_THICKNESS_M,
        "vertices": int(len(verts)),
        "triangles": int(len(faces)),
    }


# ------------------------------------------------------------------ Asset 2: arm_wee_fork.usd
def export_arm_wee_fork_usd(out_dir: Path, spec: CellSpec) -> dict[str, Any]:
    from pxr import UsdGeom, UsdPhysics

    usd_path = out_dir / "arm_wee_fork.usd"
    stage, root = _init_stage(usd_path, "ARM_WEE", spec)
    mat_cache: dict[str, Any] = {}

    UsdPhysics.RigidBodyAPI.Apply(root.GetPrim())
    _apply_mass(root.GetPrim(), mass_kg=WEE_TOTAL_MASS_KG, com_m=WEE_CG_FM_M)

    # Prefer 0.1 mm high-res fork_cache.npz when present, else ARM-WEE.glb
    fork_cache_path = (
        spec.repo_root
        / "platform"
        / "software"
        / "units"
        / "orchestrator"
        / "02-design"
        / "orc"
        / "mcore_orc"
        / "twin"
        / "data"
        / "fork_cache.npz"
    )
    parts: list[tuple[str, np.ndarray, np.ndarray]] = []
    if fork_cache_path.exists():
        with np.load(fork_cache_path, allow_pickle=False) as z:
            for i, name in enumerate(z["names"]):
                parts.append((str(name), z[f"{i}::v"].astype(float) * 1e-3, z[f"{i}::f"].astype(np.int64)))
        src_used = "fork_cache.npz"
    else:
        u_wee = next(u for u in spec.units if u.unit_id == "ARM-WEE")
        assert u_wee.source_relpath is not None
        parts = _load_glb_parts_m(spec.repo_root / u_wee.source_relpath)
        src_used = u_wee.source_relpath

    used_names: set[str] = set()
    pad_count = 0
    total_tris = 0
    for pname, v, f in parts:
        is_pad = "WEE-P0" in pname
        if is_pad:
            pad_count += 1
        col_mode = "convex_hull" if is_pad else "convex_decomposition"
        mat_spec = resolve_material(spec.materials_raw, "ARM-WEE", pname)
        prim_name = _sanitize_prim_name(pname, used_names)
        _write_mesh_prim(
            stage,
            f"/ARM_WEE/{prim_name}",
            v,
            f,
            mat_cache,
            mat_spec=mat_spec,
            collision=col_mode,
            unit_id="ARM-WEE",
            part_name=pname,
            mat_scope="/ARM_WEE/Materials",
        )
        total_tris += len(f)

    # Explicit Fp wafer pad-center frame (matches wee_arm_check.py & arm_model.py to < 1e-12 m)
    pad_center = UsdGeom.Xform.Define(stage, "/ARM_WEE/pad_center")
    _set_xform_matrix(pad_center.GetPrim(), fm_from_fp_m())
    for pad_id, xyz in WEE_PADS_FP_M:
        pm = UsdGeom.Xform.Define(stage, f"/ARM_WEE/pad_center/{_sanitize_prim_name(pad_id)}")
        _set_xform_matrix(pm.GetPrim(), make_transform(np.eye(3), xyz))

    stage.GetRootLayer().Save()
    return {
        "file": usd_path.name,
        "default_prim": "/ARM_WEE",
        "source": src_used,
        "mass_kg": WEE_TOTAL_MASS_KG,
        "cg_fm_m": list(WEE_CG_FM_M),
        "parts": len(parts),
        "esd_peek_pads": pad_count,
        "triangles": int(total_tris),
        "pad_center_prim": "/ARM_WEE/pad_center",
    }


# ------------------------------------------------------------------ Asset 3: arm_b601dm.usd
def _glb_material_to_spec(g: Any, fallback_name: str) -> MaterialSpec:
    m = getattr(g.visual, "material", None)
    rgba = getattr(m, "baseColorFactor", None)
    if rgba is None or len(rgba) < 3:
        srgb = (0.45, 0.46, 0.48)
        opacity = 1.0
    else:
        vals = [float(x) / 255.0 if float(x) > 1.0 else float(x) for x in rgba]
        srgb = (vals[0], vals[1], vals[2])
        opacity = vals[3] if len(vals) > 3 else 1.0
    lin = tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)
    met = float(getattr(m, "metallicFactor", 0.2) or 0.2)
    rough = float(getattr(m, "roughnessFactor", 0.55) or 0.55)
    hex_c = "#{:02X}{:02X}{:02X}".format(
        int(round(srgb[0] * 255)), int(round(srgb[1] * 255)), int(round(srgb[2] * 255))
    )
    return MaterialSpec(
        name=fallback_name,
        colour_hex=hex_c,
        rgb_linear=(lin[0], lin[1], lin[2]),
        rgb_srgb=srgb,
        opacity=opacity,
        metallic=met,
        roughness=rough,
    )


def export_arm_b601dm_usd(out_dir: Path, spec: CellSpec) -> dict[str, Any]:
    """Export articulated 6-DOF reBot B601-DM with ARM-ATC master & referenced ARM-WEE fork."""
    from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdPhysics

    usd_path = out_dir / "arm_b601dm.usd"
    stage, root = _init_stage(usd_path, "reBot_B601_DM", spec)
    mat_cache: dict[str, Any] = {}

    # ArticulationRootAPI on /reBot_B601_DM
    UsdPhysics.ArticulationRootAPI.Apply(root.GetPrim())
    physx_art = PhysxSchema.PhysxArticulationAPI.Apply(root.GetPrim())
    physx_art.CreateEnabledSelfCollisionsAttr(True)
    physx_art.CreateSolverPositionIterationCountAttr(32)
    physx_art.CreateSolverVelocityIterationCountAttr(1)

    # Load high-detail visual meshes from operator-ui rebot-b601-dm.glb (already link-local mm Z-up)
    vis_glb = (
        spec.repo_root
        / "platform"
        / "software"
        / "units"
        / "operator-ui"
        / "02-design"
        / "app"
        / "public"
        / "models"
        / "rebot-b601-dm.glb"
    )
    vis_scene = trimesh.load(str(vis_glb), force="scene")
    vis_by_link: dict[str, list[tuple[str, np.ndarray, np.ndarray, MaterialSpec]]] = {n: [] for n in LINK_NAMES}
    for node in vis_scene.graph.nodes_geometry:
        mat, gname = vis_scene.graph[node]
        g = vis_scene.geometry[gname]
        link_name = node.split("/", 1)[0]
        if link_name not in vis_by_link:
            continue
        # rebot-b601-dm.glb vertices are in link-local mm Z-up
        v = _apply_transform(mat, np.asarray(g.vertices, dtype=float)) * 1e-3
        f = np.asarray(g.faces, dtype=np.int64)
        vis_by_link[link_name].append((node, v, f, _glb_material_to_spec(g, node)))

    # Load authoritative collision meshes from b601dm_collision.npz (link-local mm Z-up)
    col_npz_path = (
        spec.repo_root
        / "platform"
        / "software"
        / "units"
        / "orchestrator"
        / "02-design"
        / "orc"
        / "mcore_orc"
        / "twin"
        / "data"
        / "b601dm_collision.npz"
    )
    col_npz = np.load(col_npz_path, allow_pickle=False)

    # Compute q=0 transforms in base_link frame so initial link poses match joint origins exactly
    T_in_base: dict[str, np.ndarray] = {"base_link": np.eye(4, dtype=float)}
    cur = np.eye(4, dtype=float)
    for j in URDF_JOINTS:
        cur = cur @ make_transform(rpy_to_rot(*j.origin_rpy), j.origin_xyz)
        T_in_base[j.child] = cur.copy()

    # Create flat sibling rigid-body links under /reBot_B601_DM
    link_tri_counts: dict[str, int] = {}
    for idx, lname in enumerate(LINK_NAMES):
        lpath = f"/reBot_B601_DM/{lname}"
        lxf = UsdGeom.Xform.Define(stage, lpath)
        _set_xform_matrix(lxf.GetPrim(), T_in_base[lname])
        UsdPhysics.RigidBodyAPI.Apply(lxf.GetPrim())
        _apply_mass(lxf.GetPrim(), mass_kg=URDF_MASS_KG[idx], com_m=URDF_COM_M[idx])

        # Visual submeshes (no collision on visual meshes)
        vis_scope = UsdGeom.Xform.Define(stage, f"{lpath}/visuals")
        used_vis: set[str] = set()
        for node_name, v, f, mspec in vis_by_link[lname]:
            sub = _sanitize_prim_name(node_name.split("/", 1)[-1], used_vis)
            _write_mesh_prim(
                stage,
                f"{vis_scope.GetPath()}/{sub}",
                v,
                f,
                mat_cache,
                mat_spec=mspec,
                collision=None,
                unit_id="ARM-INT",
                part_name=node_name,
                mat_scope="/reBot_B601_DM/Materials",
            )

        # Collision mesh (invisible guide purpose, convexDecomposition for dynamic body)
        cv = col_npz[f"{lname}::cv"].astype(float) * 1e-3
        cf = col_npz[f"{lname}::cf"].astype(np.int64)
        cmesh = _write_mesh_prim(
            stage,
            f"{lpath}/collision",
            cv,
            cf,
            mat_cache,
            mat_spec=None,
            collision="convex_decomposition",
            unit_id="ARM-INT",
            part_name=f"{lname}_collision",
            mat_scope="/reBot_B601_DM/Materials",
        )
        cmesh.CreatePurposeAttr(UsdGeom.Tokens.guide)
        link_tri_counts[lname] = int(len(cf))

    col_npz.close()

    # Fixed base joint attaching base_link to /reBot_B601_DM (relocatable world anchor!)
    fixed_base = UsdPhysics.FixedJoint.Define(stage, "/reBot_B601_DM/root_fixed_joint")
    fixed_base.CreateBody0Rel().SetTargets(["/reBot_B601_DM"])
    fixed_base.CreateBody1Rel().SetTargets(["/reBot_B601_DM/base_link"])
    fixed_base.CreateLocalPos0Attr(Gf.Vec3f(0.0, 0.0, 0.0))
    fixed_base.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
    fixed_base.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
    fixed_base.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))

    # 6 URDF revolute joints (handling negative Z axis on joint2 via 180 deg X-flip on both localRot0 & localRot1)
    R_flip_x = np.diag([1.0, -1.0, -1.0])
    joints_manifest = []
    for j in URDF_JOINTS:
        jpath = f"/reBot_B601_DM/joints/{j.name}"
        rj = UsdPhysics.RevoluteJoint.Define(stage, jpath)
        rj.CreateBody0Rel().SetTargets([f"/reBot_B601_DM/{j.parent}"])
        rj.CreateBody1Rel().SetTargets([f"/reBot_B601_DM/{j.child}"])
        rj.CreateAxisAttr("Z")

        R0 = rpy_to_rot(*j.origin_rpy)
        R1 = np.eye(3, dtype=float)
        if j.axis[2] < 0.0:
            # R_flip @ Rz(+q) @ R_flip^T = Rz(-q), preserving exact URDF sign & limits
            R0 = R0 @ R_flip_x
            R1 = R_flip_x

        q0 = rot_to_quat_wxyz(R0)
        q1 = rot_to_quat_wxyz(R1)
        rj.CreateLocalPos0Attr(Gf.Vec3f(float(j.origin_xyz[0]), float(j.origin_xyz[1]), float(j.origin_xyz[2])))
        rj.CreateLocalRot0Attr(Gf.Quatf(float(q0[0]), Gf.Vec3f(float(q0[1]), float(q0[2]), float(q0[3]))))
        rj.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        rj.CreateLocalRot1Attr(Gf.Quatf(float(q1[0]), Gf.Vec3f(float(q1[1]), float(q1[2]), float(q1[3]))))

        lo_deg = math.degrees(j.lower_rad)
        hi_deg = math.degrees(j.upper_rad)
        soft_lo_deg = math.degrees(j.lower_rad + SOFT_MARGIN_RAD)
        soft_hi_deg = math.degrees(j.upper_rad - SOFT_MARGIN_RAD)
        rj.CreateLowerLimitAttr(float(lo_deg))
        rj.CreateUpperLimitAttr(float(hi_deg))

        jprim = rj.GetPrim()
        jprim.CreateAttribute("mcore:softLowerLimitDeg", Sdf.ValueTypeNames.Float).Set(float(soft_lo_deg))
        jprim.CreateAttribute("mcore:softUpperLimitDeg", Sdf.ValueTypeNames.Float).Set(float(soft_hi_deg))
        jprim.CreateAttribute("mcore:effortLimitNm", Sdf.ValueTypeNames.Float).Set(float(j.effort_nm))
        jprim.CreateAttribute("mcore:velocityLimitRadS", Sdf.ValueTypeNames.Float).Set(float(j.velocity_rad_s))

        drive = UsdPhysics.DriveAPI.Apply(jprim, "angular")
        drive.CreateTypeAttr("force")
        drive.CreateMaxForceAttr(float(j.effort_nm))
        drive.CreateStiffnessAttr(400.0)
        drive.CreateDampingAttr(40.0)
        drive.CreateTargetPositionAttr(0.0)

        pjoint = PhysxSchema.PhysxJointAPI.Apply(jprim)
        pjoint.CreateMaxJointVelocityAttr(float(math.degrees(j.velocity_rad_s)))

        joints_manifest.append(
            {
                "name": j.name,
                "parent": j.parent,
                "child": j.child,
                "axis_urdf": list(j.axis),
                "limits_rad": [j.lower_rad, j.upper_rad],
                "soft_limits_rad": [round(j.lower_rad + SOFT_MARGIN_RAD, 6), round(j.upper_rad - SOFT_MARGIN_RAD, 6)],
                "effort_nm": j.effort_nm,
                "velocity_rad_s": j.velocity_rad_s,
            }
        )

    # Explicit wrist flange frame on link6 at FLANGE_Z6 = 0.053 m
    flange_T_link6 = make_transform(np.eye(3), (0.0, 0.0, FLANGE_Z6_M))
    flange_xf = UsdGeom.Xform.Define(stage, "/reBot_B601_DM/link6/flange")
    _set_xform_matrix(flange_xf.GetPrim(), flange_T_link6)

    # Mount ARM-ATC master (18 master parts, excluding ATC-TP which belongs to ARM-WEE) rigidly on link6/flange
    T_fl_fm = fork_fm_to_flange_m()
    atc_xf = UsdGeom.Xform.Define(stage, "/reBot_B601_DM/link6/flange/arm_atc_master")
    _set_xform_matrix(atc_xf.GetPrim(), T_fl_fm)
    u_atc = next(u for u in spec.units if u.unit_id == "ARM-ATC")
    assert u_atc.source_relpath is not None
    atc_parts = [
        (n, v, f)
        for n, v, f in _load_glb_parts_m(spec.repo_root / u_atc.source_relpath)
        if "ATC-TP" not in n
    ]
    used_atc: set[str] = set()
    for pname, v, f in atc_parts:
        mat_spec = resolve_material(spec.materials_raw, "ARM-ATC", pname)
        _write_mesh_prim(
            stage,
            f"/reBot_B601_DM/link6/flange/arm_atc_master/{_sanitize_prim_name(pname, used_atc)}",
            v,
            f,
            mat_cache,
            mat_spec=mat_spec,
            collision="convex_decomposition",
            unit_id="ARM-ATC",
            part_name=pname,
            mat_scope="/reBot_B601_DM/Materials",
        )
    # Add ATC master mass into link6 + master combined inertia cleanly (or on link6 MassAPI)
    _apply_mass(
        stage.GetPrimAtPath("/reBot_B601_DM/link6"),
        mass_kg=URDF_MASS_KG[6] + ATC_MASTER_MASS_KG,
        com_m=URDF_COM_M[6],
    )

    # Reference arm_wee_fork.usd as a rigid articulation body attached via FixedJoint to link6
    T_link6_to_fm = flange_T_link6 @ T_fl_fm
    T_base_to_wee = T_in_base["link6"] @ T_link6_to_fm
    wee_prim = stage.DefinePrim("/reBot_B601_DM/arm_wee_fork", "Xform")
    wee_prim.GetReferences().AddReference("./arm_wee_fork.usd")
    _set_xform_matrix(wee_prim, T_base_to_wee)

    wee_joint = UsdPhysics.FixedJoint.Define(stage, "/reBot_B601_DM/joints/flange_to_wee_fixed")
    wee_joint.CreateBody0Rel().SetTargets(["/reBot_B601_DM/link6"])
    wee_joint.CreateBody1Rel().SetTargets(["/reBot_B601_DM/arm_wee_fork"])
    q_l6_fm = rot_to_quat_wxyz(T_link6_to_fm[:3, :3])
    t_l6_fm = T_link6_to_fm[:3, 3]
    wee_joint.CreateLocalPos0Attr(Gf.Vec3f(float(t_l6_fm[0]), float(t_l6_fm[1]), float(t_l6_fm[2])))
    wee_joint.CreateLocalRot0Attr(
        Gf.Quatf(float(q_l6_fm[0]), Gf.Vec3f(float(q_l6_fm[1]), float(q_l6_fm[2]), float(q_l6_fm[3])))
    )
    wee_joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
    wee_joint.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))

    stage.GetRootLayer().Save()
    return {
        "file": usd_path.name,
        "default_prim": "/reBot_B601_DM",
        "dof": 6,
        "flange_z6_m": FLANGE_Z6_M,
        "mount_deck_pos_m": list(MOUNT_DECK_POS_M),
        "mount_yaw_deg": round(math.degrees(MOUNT_YAW_RAD), 3),
        "joints": joints_manifest,
        "link_collision_triangles": link_tri_counts,
        "atc_master_parts": len(atc_parts),
        "attached_end_effector": "arm_wee_fork.usd",
    }


# ------------------------------------------------------------------ Asset 4: prs_tools.usd
def export_prs_tools_usd(out_dir: Path, spec: CellSpec, step_cache: Any) -> dict[str, Any]:
    from pxr import UsdGeom, UsdPhysics

    usd_path = out_dir / "prs_tools.usd"
    stage, _root = _init_stage(usd_path, "PRS_Tools", spec)

    tools_manifest: dict[str, Any] = {}
    for tspec in PRS_TOOLS:
        u = next(x for x in spec.units if x.unit_id == tspec.unit_id)
        parts = _load_unit_parts_local_m(u, spec.repo_root, step_cache)
        tname = _sanitize_prim_name(tspec.unit_id)
        tpath = f"/PRS_Tools/{tname}"
        txf = UsdGeom.Xform.Define(stage, tpath)
        UsdPhysics.RigidBodyAPI.Apply(txf.GetPrim())
        _apply_mass(txf.GetPrim(), mass_kg=tspec.mass_kg, com_m=tspec.cg_local_m)

        # Keep materials inside each tool's own prim scope so sub-prim references
        # from mcore_cell.usd resolve cleanly without out-of-scope binding warnings.
        tool_mat_cache: dict[str, Any] = {}
        used: set[str] = set()
        tris = 0
        for pname, v, f in parts:
            mat_spec = resolve_material(spec.materials_raw, tspec.unit_id, pname)
            _write_mesh_prim(
                stage,
                f"{tpath}/{_sanitize_prim_name(pname, used)}",
                v,
                f,
                tool_mat_cache,
                mat_spec=mat_spec,
                collision="convex_decomposition",
                unit_id=tspec.unit_id,
                part_name=pname,
                mat_scope=f"{tpath}/Materials",
            )
            tris += len(f)

        tools_manifest[tspec.unit_id] = {
            "prim_path": tpath,
            "role": tspec.role,
            "default_slot": tspec.default_slot,
            "mass_kg": tspec.mass_kg,
            "cg_local_m": list(tspec.cg_local_m),
            "parts": len(parts),
            "triangles": int(tris),
            "collider": "convexDecomposition",
            "source": tspec.source,
        }

    stage.GetRootLayer().Save()
    return {
        "file": usd_path.name,
        "default_prim": "/PRS_Tools",
        "tools": tools_manifest,
    }


# ------------------------------------------------------------------ Asset 5: mcore_cell.usd
def _add_enclosure_walls(stage, spec: CellSpec) -> None:
    """Create invisible exact FRM-ENC inner wall collider slabs matching twin.yaml walls."""
    from pxr import Gf, UsdGeom, UsdPhysics

    w = spec.walls
    x0, x1 = w.x_bounds_m
    y0, y1 = w.y_bounds_m
    z0, z1 = w.deck_z_deck_m, w.roof_z_deck_m
    t = 0.010  # 10 mm slab thickness outward from the exact inner face

    UsdGeom.Scope.Define(stage, "/World/EnclosureWalls")
    slabs = [
        ("wall_x_min", (t, y1 - y0, z1 - z0), (x0 - 0.5 * t, 0.5 * (y0 + y1), 0.5 * (z0 + z1))),
        ("wall_x_max", (t, y1 - y0, z1 - z0), (x1 + 0.5 * t, 0.5 * (y0 + y1), 0.5 * (z0 + z1))),
        ("wall_y_min", (x1 - x0, t, z1 - z0), (0.5 * (x0 + x1), y0 - 0.5 * t, 0.5 * (z0 + z1))),
        ("wall_y_max", (x1 - x0, t, z1 - z0), (0.5 * (x0 + x1), y1 + 0.5 * t, 0.5 * (z0 + z1))),
        ("wall_roof", (x1 - x0, y1 - y0, t), (0.5 * (x0 + x1), 0.5 * (y0 + y1), z1 + 0.5 * t)),
        ("wall_deck", (x1 - x0, y1 - y0, t), (0.5 * (x0 + x1), 0.5 * (y0 + y1), z0 - 0.5 * t)),
    ]
    for name, size, center in slabs:
        cube = UsdGeom.Cube.Define(stage, f"/World/EnclosureWalls/{name}")
        cube.CreateSizeAttr(1.0)
        cube.CreatePurposeAttr(UsdGeom.Tokens.guide)
        xf = UsdGeom.Xformable(cube.GetPrim())
        xf.ClearXformOpOrder()
        xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*center))
        xf.AddScaleOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*size))
        UsdPhysics.CollisionAPI.Apply(cube.GetPrim())


def _build_articulated_station(
    stage,
    unit: UnitPlacementSpec,
    art: ArticulationSpec,
    parts: list[tuple[str, np.ndarray, np.ndarray]],
    mat_cache: dict[str, Any],
    spec: CellSpec,
    drive_spec: MechanismDrive,
) -> dict[str, Any]:
    """Place a unit with an articulated lid/shutter (exact twin.yaml stroke & hinge, sourced mass and actuator)."""
    from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdPhysics

    M_deck = np.array(unit.deck_transform_m, dtype=float)
    unit_prim_name = _sanitize_prim_name(unit.unit_id)
    upath = f"/World/Units/{unit_prim_name}"
    uxf = UsdGeom.Xform.Define(stage, upath)

    static_parts: list[tuple[str, np.ndarray, np.ndarray]] = []
    moving_parts: list[tuple[str, np.ndarray, np.ndarray]] = []
    for pname, v, f in parts:
        # Bake into Deck Frame D so pivot/axis match twin.yaml bench/deck axes verbatim
        v_deck = _apply_transform(M_deck, v)
        if any(fnmatch.fnmatch(pname, pat) for pat in art.part_patterns):
            moving_parts.append((pname, v_deck, f))
        else:
            static_parts.append((pname, v_deck, f))

    if not moving_parts:
        raise RuntimeError(f"Articulation {art.key} matched 0 parts in {unit.unit_id}")

    # Static station body (triangle mesh colliders)
    used_s: set[str] = set()
    UsdGeom.Xform.Define(stage, f"{upath}/static")
    fit_pats = [pat for pat, _rel, _needle in DESIGNED_FITS.get(art.key, ())]
    fit_paths: list[str] = []
    for pname, v_deck, f in static_parts:
        mat_spec = resolve_material(spec.materials_raw, unit.unit_id, pname)
        spath = f"{upath}/static/{_sanitize_prim_name(pname, used_s)}"
        if any(fnmatch.fnmatch(pname, pat) for pat in fit_pats):
            fit_paths.append(spath)
        _write_mesh_prim(
            stage,
            spath,
            v_deck,
            f,
            mat_cache,
            mat_spec=mat_spec,
            collision="triangle_mesh",
            unit_id=unit.unit_id,
            part_name=pname,
            mat_scope="/World/Materials",
        )

    # Articulated mechanism root
    mech_name = _sanitize_prim_name(art.key)
    mroot_path = f"{upath}/{mech_name}"
    mroot = UsdGeom.Xform.Define(stage, mroot_path)
    UsdPhysics.ArticulationRootAPI.Apply(mroot.GetPrim())
    part_api = PhysxSchema.PhysxArticulationAPI.Apply(mroot.GetPrim())
    part_api.CreateEnabledSelfCollisionsAttr(False)
    part_api.CreateSolverPositionIterationCountAttr(16)
    part_api.CreateSolverVelocityIterationCountAttr(1)

    # Compute pivot in Deck Frame D
    all_mov_v = np.vstack([v for _, v, _ in moving_parts])
    if art.joint_type == "revolute":
        assert art.hinge_z_bench_mm is not None and art.rotate_y_deg is not None
        # Same rule as mcore_orc.twin.validator.hinge_x: edge on hinge_side, moved out by hinge_offset (CUR-HOT pin)
        off_m = art.hinge_offset_mm * 1e-3
        x_piv = (
            float(all_mov_v[:, 0].max()) + off_m if art.hinge_side == "max" else float(all_mov_v[:, 0].min()) - off_m
        )
        y_piv = float(0.5 * (all_mov_v[:, 1].min() + all_mov_v[:, 1].max()))
        z_piv = float(art.hinge_z_bench_mm * 1e-3 - spec.deck_top_z_m)
        pivot_deck = np.array([x_piv, y_piv, z_piv], dtype=float)
    else:
        pivot_deck = np.mean(all_mov_v, axis=0)

    # Anchor body (fixed to world at pivot_deck)
    base_path = f"{mroot_path}/base"
    base_xf = UsdGeom.Xform.Define(stage, base_path)
    _set_xform_matrix(base_xf.GetPrim(), make_transform(np.eye(3), pivot_deck))
    UsdPhysics.RigidBodyAPI.Apply(base_xf.GetPrim())
    _apply_mass(base_xf.GetPrim(), mass_kg=1.0, diag_inertia=(1e-3, 1e-3, 1e-3))

    base_fix = UsdPhysics.FixedJoint.Define(stage, f"{mroot_path}/base_fixed_joint")
    base_fix.CreateBody0Rel().SetTargets([mroot_path])
    base_fix.CreateBody1Rel().SetTargets([base_path])
    base_fix.CreateLocalPos0Attr(Gf.Vec3f(float(pivot_deck[0]), float(pivot_deck[1]), float(pivot_deck[2])))
    base_fix.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
    base_fix.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
    base_fix.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))

    # Moving body expressed relative to pivot_deck so at q=0 it sits identically at closed pose
    mover_path = f"{mroot_path}/mover"
    mover_xf = UsdGeom.Xform.Define(stage, mover_path)
    _set_xform_matrix(mover_xf.GetPrim(), make_transform(np.eye(3), pivot_deck))
    UsdPhysics.RigidBodyAPI.Apply(mover_xf.GetPrim())
    # Sourced moving mass (mechanism_spec); centre of mass and inertia computed by PhysX from the colliders so the
    # CUR-HOT lid carries its real gravity torque about the hinge.
    _apply_mass(mover_xf.GetPrim(), mass_kg=drive_spec.mass_kg)

    # Designed sliding fits (rod in its cylinder, retracted lock pin): filter exactly these pairs (mechanism_spec).
    unmatched = [pat for pat in fit_pats if not any(fnmatch.fnmatch(n, pat) for n, _v, _f in static_parts)]
    if unmatched:
        raise RuntimeError(f"{art.key}: designed fits {unmatched} match no static part of {unit.unit_id}")
    if fit_paths:
        UsdPhysics.FilteredPairsAPI.Apply(mover_xf.GetPrim()).CreateFilteredPairsRel().SetTargets(fit_paths)

    used_m: set[str] = set()
    for pname, v_deck, f in moving_parts:
        v_local = v_deck - pivot_deck
        mat_spec = resolve_material(spec.materials_raw, unit.unit_id, pname)
        _write_mesh_prim(
            stage,
            f"{mover_path}/{_sanitize_prim_name(pname, used_m)}",
            v_local,
            f,
            mat_cache,
            mat_spec=mat_spec,
            collision="convex_decomposition",
            unit_id=unit.unit_id,
            part_name=pname,
            mat_scope="/World/Materials",
        )

    joint_path = f"{mroot_path}/joint"
    if art.joint_type == "prismatic":
        assert art.translate_mm is not None
        stroke_m = float(np.linalg.norm(art.translate_mm) * 1e-3)
        pj = UsdPhysics.PrismaticJoint.Define(stage, joint_path)
        pj.CreateBody0Rel().SetTargets([base_path])
        pj.CreateBody1Rel().SetTargets([mover_path])
        pj.CreateAxisAttr("Z")
        pj.CreateLocalPos0Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        pj.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        pj.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        pj.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        pj.CreateLowerLimitAttr(0.0)
        pj.CreateUpperLimitAttr(stroke_m)
        drv = UsdPhysics.DriveAPI.Apply(pj.GetPrim(), "linear")
        drv.CreateTypeAttr("force")
        drv.CreateMaxForceAttr(float(drive_spec.actuator_max))
        drv.CreateStiffnessAttr(float(drive_spec.stiffness))
        drv.CreateDampingAttr(float(drive_spec.damping))
        drv.CreateTargetPositionAttr(0.0)
        pj.GetPrim().CreateAttribute("mcore:articulationKey", Sdf.ValueTypeNames.String).Set(art.key)
        stroke_info = {"type": "prismatic", "axis": "+Z", "range_m": [0.0, stroke_m]}
    else:
        assert art.rotate_y_deg is not None
        rj = UsdPhysics.RevoluteJoint.Define(stage, joint_path)
        rj.CreateBody0Rel().SetTargets([base_path])
        rj.CreateBody1Rel().SetTargets([mover_path])
        rj.CreateAxisAttr("Y")
        rj.CreateLocalPos0Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        rj.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        rj.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        rj.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        rj.CreateLowerLimitAttr(0.0)
        rj.CreateUpperLimitAttr(float(art.rotate_y_deg))
        drv = UsdPhysics.DriveAPI.Apply(rj.GetPrim(), "angular")
        drv.CreateTypeAttr("force")
        # USD angular drive gains are per degree (UsdPhysics convention); mechanism_spec works in radians.
        drv.CreateMaxForceAttr(float(drive_spec.actuator_max))
        drv.CreateStiffnessAttr(float(drive_spec.stiffness) * math.pi / 180.0)
        drv.CreateDampingAttr(float(drive_spec.damping) * math.pi / 180.0)
        drv.CreateTargetPositionAttr(0.0)
        rj.GetPrim().CreateAttribute("mcore:articulationKey", Sdf.ValueTypeNames.String).Set(art.key)
        stroke_info = {
            "type": "revolute",
            "axis": "+Y (hinge along +X edge)",
            "range_deg": [0.0, float(art.rotate_y_deg)],
            "hinge_z_bench_mm": float(art.hinge_z_bench_mm),
        }

    uxf.GetPrim().CreateAttribute("mcore:unitId", Sdf.ValueTypeNames.String).Set(unit.unit_id)
    return {
        "unit_id": unit.unit_id,
        "articulation_root": mroot_path,
        "mover_prim": mover_path,
        "joint_prim": joint_path,
        "pivot_deck_m": [round(float(x), 6) for x in pivot_deck],
        "drive": drive_spec.as_dict(),
        "filtered_designed_fits": fit_paths,
        "static_parts": len(static_parts),
        "moving_parts": [n for n, _, _ in moving_parts],
        **stroke_info,
    }


def export_mcore_cell_usd(
    out_dir: Path, spec: CellSpec, step_cache: Any, dock_state: str = "empty"
) -> dict[str, Any]:
    from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdLux, UsdPhysics

    usd_path = out_dir / "mcore_cell.usd"
    stage, _world = _init_stage(usd_path, "World", spec)
    mat_cache: dict[str, Any] = {}

    # Physics scene
    scene = UsdPhysics.Scene.Define(stage, "/World/PhysicsScene")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0.0, 0.0, -1.0))
    scene.CreateGravityMagnitudeAttr(9.81)
    pscene = PhysxSchema.PhysxSceneAPI.Apply(scene.GetPrim())
    pscene.CreateEnableGPUDynamicsAttr(True)
    pscene.CreateBroadphaseTypeAttr("GPU")
    pscene.CreateSolverTypeAttr("TGS")

    # Studio lighting for clear RTX inspection renders
    UsdGeom.Scope.Define(stage, "/World/Lighting")
    dome = UsdLux.DomeLight.Define(stage, "/World/Lighting/DomeLight")
    dome.CreateIntensityAttr(650.0)
    dome.CreateColorAttr(Gf.Vec3f(0.96, 0.97, 1.0))

    key = UsdLux.DistantLight.Define(stage, "/World/Lighting/KeyLight")
    key.CreateIntensityAttr(1800.0)
    key.CreateAngleAttr(2.0)
    key.CreateColorAttr(Gf.Vec3f(1.0, 0.98, 0.94))
    _set_xform_matrix(
        key.GetPrim(),
        make_transform(rpy_to_rot(math.radians(-45.0), math.radians(30.0), math.radians(-35.0)), (0.0, 0.0, 0.0)),
    )

    # Exact FRM-ENC inner wall colliders
    _add_enclosure_walls(stage, spec)

    # All 30/30 hardware/electronics units
    UsdGeom.Scope.Define(stage, "/World/Units")
    art_by_unit = {a.unit_id: a for a in spec.articulations}
    mech_drives = load_mechanism_drives(spec.repo_root)
    prs_tool_ids = {t.unit_id for t in PRS_TOOLS}

    units_manifest: dict[str, Any] = {}
    art_manifest: dict[str, Any] = {}

    for unit in spec.units:
        uid = unit.unit_id
        M_deck = np.array(unit.deck_transform_m, dtype=float)
        u_prim_name = _sanitize_prim_name(uid)
        upath = f"/World/Units/{u_prim_name}"

        # ARM-ATC and ARM-WEE are mounted live on the articulated arm (avoiding park-pose ghosts)
        if uid == "ARM-ATC":
            units_manifest[uid] = {
                "source_kind": unit.source_kind,
                "placement_mode": "mounted_on_arm_flange",
                "prim_path": "/World/Arm/link6/flange/arm_atc_master",
            }
            continue
        if uid == "ARM-WEE":
            units_manifest[uid] = {
                "source_kind": unit.source_kind,
                "placement_mode": "mounted_on_arm_flange_ref",
                "prim_path": "/World/Arm/arm_wee_fork",
            }
            continue

        # PRS exchangeable tools referenced from prs_tools.usd at exact placements.yaml poses
        if uid in prs_tool_ids:
            tref = stage.DefinePrim(upath, "Xform")
            tref.CreateAttribute("mcore:unitId", Sdf.ValueTypeNames.String).Set(uid)

            def _place_tool(prim=tref, name=u_prim_name, M=M_deck) -> None:
                prim.GetReferences().AddReference("./prs_tools.usd", f"/PRS_Tools/{name}")
                _set_xform_matrix(prim, M)
                # Parked tools are kinematic so they rest stably in the dock / rack
                UsdPhysics.RigidBodyAPI.Apply(prim).CreateKinematicEnabledAttr(True)

            entry: dict[str, Any] = {
                "source_kind": unit.source_kind,
                "placement_mode": "referenced_prs_tool",
                "prim_path": upath,
                "deck_pos_m": [round(float(x), 6) for x in M_deck[:3, 3]],
            }
            if uid in spec.docked_tool_units:
                # placements.yaml draws this tool docked (tool frame Tt = dock frame: stylus tip ON the focal plane,
                # i.e. touching a wafer at focus). That is the in-use pose, not the hand-off state: PRS-DCK-R15 needs
                # the dock EMPTY for a PRS wafer hand-off. Both states are a USD variant; the default is the selection
                # below (SW-ORC twin: tool drawn only while its location is DOCK, twin.yaml tool_units).
                vset = tref.GetVariantSets().AddVariantSet("dockState")
                vset.AddVariant("empty")
                vset.AddVariant("docked")
                vset.SetVariantSelection("docked")
                with vset.GetVariantEditContext():
                    _place_tool()
                vset.SetVariantSelection(dock_state)
                entry.update({"placement_mode": "referenced_prs_tool_dock_variant", "dock_state_default": dock_state,
                              "dock_state_variants": ["empty", "docked"]})
            else:
                _place_tool()
            units_manifest[uid] = entry
            continue

        parts = _load_unit_parts_local_m(unit, spec.repo_root, step_cache)
        if uid in art_by_unit:
            art = art_by_unit[uid]
            ainfo = _build_articulated_station(stage, unit, art, parts, mat_cache, spec, mech_drives[art.key])
            art_manifest[art.key] = ainfo
            units_manifest[uid] = {
                "source_kind": unit.source_kind,
                "placement_mode": "articulated_station",
                "prim_path": upath,
                "parts": len(parts),
                "articulation_key": art.key,
            }
            continue

        uxf = UsdGeom.Xform.Define(stage, upath)
        _set_xform_matrix(uxf.GetPrim(), M_deck)
        uxf.GetPrim().CreateAttribute("mcore:unitId", Sdf.ValueTypeNames.String).Set(uid)

        used: set[str] = set()
        tris = 0
        for pname, v, f in parts:
            mat_spec = resolve_material(spec.materials_raw, uid, pname)
            # FRM-ENC transparent panels are visual-only (exact wall colliders live in /World/EnclosureWalls)
            col_mode = None if (uid == "FRM-ENC" and mat_spec.opacity < 0.5) else "triangle_mesh"
            _write_mesh_prim(
                stage,
                f"{upath}/{_sanitize_prim_name(pname, used)}",
                v,
                f,
                mat_cache,
                mat_spec=mat_spec,
                collision=col_mode,
                unit_id=uid,
                part_name=pname,
                mat_scope="/World/Materials",
            )
            tris += len(f)

        units_manifest[uid] = {
            "source_kind": unit.source_kind,
            "placement_mode": "static_station",
            "prim_path": upath,
            "parts": len(parts),
            "triangles": int(tris),
            "deck_pos_m": [round(float(x), 6) for x in M_deck[:3, 3]],
        }

    # Mount articulated reBot B601-DM (+ ARM-ATC + ARM-WEE) on the 200 mm riser on FRM-BAS pedestal
    arm_prim = stage.DefinePrim("/World/Arm", "Xform")
    arm_prim.GetReferences().AddReference("./arm_b601dm.usd")
    M_mount = make_transform(axis_angle_to_rot((0.0, 0.0, 1.0), MOUNT_YAW_RAD), MOUNT_DECK_POS_M)
    _set_xform_matrix(arm_prim, M_mount)

    # Reference 100 mm Si wafer seated on the ARM-WEE paddle pad_center (at q=0 initial pose)
    fr0 = fk_frames_deck(np.zeros(6, dtype=float))
    wafer_prim = stage.DefinePrim("/World/Wafer", "Xform")
    wafer_prim.GetReferences().AddReference("./wafer_100mm.usd")
    _set_xform_matrix(wafer_prim, fr0["wee_pad_center"])

    stage.GetRootLayer().Save()
    return {
        "file": usd_path.name,
        "default_prim": "/World",
        "units": units_manifest,
        "articulations": art_manifest,
    }


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

    parser = argparse.ArgumentParser(description="Export MCore 30-unit CAD cell to layered OpenUSD assets.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=PACKAGE_ROOT / "outputs" / "usd",
        help="Gitignored output directory for generated .usd binaries (default: outputs/usd)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PACKAGE_ROOT / "benchmarks" / "p1_usd_manifest.json",
        help="Path to write JSON build manifest (default: benchmarks/p1_usd_manifest.json)",
    )
    parser.add_argument(
        "--dock-state",
        choices=("empty", "docked"),
        default="empty",
        help="default dockState variant of the docked PRS tool (empty = hand-off ready, PRS-DCK-R15; docked = "
        "placements.yaml in-use pose, stylus tip on the focal plane). Stages can switch it at run time.",
    )
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    spec = load_cell_spec()
    print(
        f"[export_isaac_usd] Loaded CellSpec: {len(spec.units)} hardware/electronics units, "
        f"{len(spec.articulations)} articulated mechanisms, "
        f"transits_hash16={spec.transits_geometry_hash16}, git_sha={spec.mcore_git_sha[:12]}",
        flush=True,
    )

    from isaaclab.app import AppLauncher

    app_launcher = AppLauncher({"headless": True})
    sim_app = app_launcher.app
    try:
        step_cache_path = (
            spec.repo_root
            / "platform"
            / "software"
            / "units"
            / "orchestrator"
            / "02-design"
            / "orc"
            / "mcore_orc"
            / "twin"
            / "data"
            / "step_cache.npz"
        )
        step_cache = np.load(step_cache_path, allow_pickle=False)
        out_dir = args.out_dir.resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        wafer_info = export_wafer_usd(out_dir, spec)
        print(f"[export_isaac_usd] Wrote {out_dir / 'wafer_100mm.usd'}", flush=True)

        wee_info = export_arm_wee_fork_usd(out_dir, spec)
        print(f"[export_isaac_usd] Wrote {out_dir / 'arm_wee_fork.usd'}", flush=True)

        arm_info = export_arm_b601dm_usd(out_dir, spec)
        print(f"[export_isaac_usd] Wrote {out_dir / 'arm_b601dm.usd'}", flush=True)

        tools_info = export_prs_tools_usd(out_dir, spec, step_cache)
        print(f"[export_isaac_usd] Wrote {out_dir / 'prs_tools.usd'}", flush=True)

        cell_info = export_mcore_cell_usd(out_dir, spec, step_cache, dock_state=args.dock_state)
        print(f"[export_isaac_usd] Wrote {out_dir / 'mcore_cell.usd'}", flush=True)

        step_cache.close()

        cad_units = sum(1 for u in spec.units if u.source_kind != "envelope")
        manifest = {
            "schema_version": "1.0",
            "plane_item": "MCORE-263",
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "mcore_git_sha": spec.mcore_git_sha,
            "transits_geometry_sha256": spec.transits_geometry_sha256,
            "transits_geometry_hash16": spec.transits_geometry_hash16,
            "build_wall_clock_s": round(time.perf_counter() - t0, 3),
            "stage": {
                "meters_per_unit": 1.0,
                "up_axis": "Z",
                "coordinate_frame": "D (deck origin, Z=0 deck top, bench Z = deck Z + 0.18618 m)",
                "deck_top_z_m": spec.deck_top_z_m,
                "enclosure_walls_bench_mm": {
                    "x": [spec.walls.x_min_mm, spec.walls.x_max_mm],
                    "y": [spec.walls.y_min_mm, spec.walls.y_max_mm],
                    "roof_z": spec.walls.roof_z_bench_mm,
                    "deck_z": spec.walls.deck_z_bench_mm,
                },
            },
            "units_summary": {
                "total_units": len(spec.units),
                "cad_units": cad_units,
                "envelope_units": len(spec.units) - cad_units,
                "by_source_kind": {
                    kind: sum(1 for u in spec.units if u.source_kind == kind)
                    for kind in sorted({u.source_kind for u in spec.units})
                },
            },
            "assets": {
                "wafer_100mm.usd": wafer_info,
                "arm_wee_fork.usd": wee_info,
                "arm_b601dm.usd": arm_info,
                "prs_tools.usd": tools_info,
                "mcore_cell.usd": {
                    "file": cell_info["file"],
                    "default_prim": cell_info["default_prim"],
                    "units_placed": len(cell_info["units"]),
                    "articulations_count": len(cell_info["articulations"]),
                },
            },
            "articulations": cell_info["articulations"],
            "units": cell_info["units"],
        }

        manifest_path = args.manifest.resolve()
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"[export_isaac_usd] Wrote manifest {manifest_path}", flush=True)
        return 0
    except Exception:
        # Kit's close() ends the process with code 0 and drops pending output: report before closing.
        import traceback

        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    finally:
        sim_app.close()


if __name__ == "__main__":
    sys.exit(main())
