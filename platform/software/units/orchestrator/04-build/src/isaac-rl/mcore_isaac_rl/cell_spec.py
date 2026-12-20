"""Authoritative MCore cell layout, material lookup, articulation specs, and drift hashes.

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)

Reads ``00-program/units.yaml``, ``00-program/layout/placements.yaml``,
``00-program/layout/materials.yaml``, and ``mcore_orc/config/twin.yaml`` without
requiring Isaac Sim, CadQuery, or FCL so both RBPC USD exports and Linux/macOS CI
tests consume the exact same geometry placement and drift-hash contract.
"""

from __future__ import annotations

import fnmatch
import hashlib
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from .kinematics_ref import DECK_TOP_Z_M

HW_KINDS = ("hardware", "electronics")
PLANNER_VERSION = "3"  # mcore_orc.cell.PLANNER_VERSION (3: MCORE-266 Step 0b)

# FRM-STD (cell stand, MCORE-236) is site equipment supporting the bench from z <= 0.
# Per platform/frame-enclosure/units/cell-stand/02-design/design.md §3:
# bench origin (0, 0, 0) sits on the 762 mm stand top at stand (294, -6, 762) mm.
FRM_STD_BENCH_POSITION_MM = (-294.0, 6.0, -762.0)
FRM_STD_BENCH_ROTATION_DEG = (0.0, 0.0, 0.0)


@dataclass(frozen=True)
class MaterialSpec:
    """Resolved PBR surface appearance from 00-program/layout/materials.yaml."""

    name: str
    colour_hex: str
    rgb_linear: tuple[float, float, float]
    rgb_srgb: tuple[float, float, float]
    opacity: float
    metallic: float
    roughness: float


@dataclass(frozen=True)
class UnitPlacementSpec:
    """Resolved placement and CAD source for one hardware/electronics unit."""

    unit_id: str
    kind: str
    unit_path: str
    group: str
    station: str
    source_kind: str  # "glb" | "step_cache" | "stl" | "envelope"
    source_relpath: str | None
    bench_transform_m: tuple[tuple[float, ...], ...]  # 4x4 in bench frame [m]
    deck_transform_m: tuple[tuple[float, ...], ...]   # 4x4 in Deck Frame D [m]
    exclude_patterns: tuple[str, ...]
    ignore_unit: bool
    ignore_part_patterns: tuple[str, ...]
    envelope_min_mm: tuple[float, float, float] | None
    envelope_max_mm: tuple[float, float, float] | None


@dataclass(frozen=True)
class ArticulationSpec:
    """Articulated station mechanism specification from twin.yaml."""

    key: str
    unit_id: str
    joint_type: str  # "prismatic" | "revolute"
    part_patterns: tuple[str, ...]
    translate_mm: tuple[float, float, float] | None = None
    rotate_y_deg: float | None = None
    hinge_z_bench_mm: float | None = None
    hinge_side: str | None = None
    hinge_offset_mm: float = 0.0  # hinge axis outboard of the moving parts' edge (twin.yaml hinge_offset)
    overhead: bool = False


@dataclass(frozen=True)
class EnclosureWallsSpec:
    """FRM-ENC inner wall boundaries from twin.yaml (bench mm and deck m)."""

    x_min_mm: float
    x_max_mm: float
    y_min_mm: float
    y_max_mm: float
    roof_z_bench_mm: float
    deck_z_bench_mm: float

    @property
    def x_bounds_m(self) -> tuple[float, float]:
        return (self.x_min_mm * 1e-3, self.x_max_mm * 1e-3)

    @property
    def y_bounds_m(self) -> tuple[float, float]:
        return (self.y_min_mm * 1e-3, self.y_max_mm * 1e-3)

    @property
    def roof_z_deck_m(self) -> float:
        return (self.roof_z_bench_mm - self.deck_z_bench_mm) * 1e-3

    @property
    def deck_z_deck_m(self) -> float:
        return 0.0


@dataclass(frozen=True)
class CellSpec:
    """Complete parsed MCore cell specification for USD export and drift verification."""

    repo_root: Path
    deck_top_z_m: float
    bench_size_mm: tuple[float, float, float]
    units: tuple[UnitPlacementSpec, ...]
    articulations: tuple[ArticulationSpec, ...]
    walls: EnclosureWallsSpec
    materials_raw: dict[str, Any]
    transits_geometry_sha256: str
    transits_geometry_hash16: str
    mcore_git_sha: str
    # Units drawn at the PRS dock in the as-designed state (twin.yaml tool_units ``at: DOCK``): exported with a
    # ``dockState`` variant (docked | empty) because a PRS wafer hand-off needs the dock EMPTY (PRS-DCK-R15).
    docked_tool_units: tuple[str, ...] = ()


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the MCore repository root containing 00-program/units.yaml."""
    cur = (start or Path(__file__)).resolve()
    if cur.is_file():
        cur = cur.parent
    for cand in (cur, *cur.parents):
        if (cand / "00-program" / "units.yaml").exists():
            return cand
    raise FileNotFoundError(f"Could not find MCore repo root from {start or __file__}")


def transform_mm(
    position_mm: tuple[float, float, float] | list[float] = (0.0, 0.0, 0.0),
    rotation_deg: tuple[float, float, float] | list[float] = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """Fixed-axis X -> Y -> Z rotation (degrees) then translation (mm), matching tools/render.py."""
    rx, ry, rz = (math.radians(float(a)) for a in rotation_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=float)
    Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=float)
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=float)
    m = np.eye(4, dtype=float)
    m[:3, :3] = Rz @ Ry @ Rx
    m[:3, 3] = np.asarray(position_mm, dtype=float)
    return m


def frame_matrix_mm(name: str | None, frames: dict[str, Any], depth: int = 0) -> np.ndarray:
    """Resolve a possibly nested named frame in placements.yaml to a 4x4 bench-mm matrix."""
    if not name:
        return np.eye(4, dtype=float)
    if depth > 8 or name not in frames:
        raise KeyError(f"placements.yaml: unknown or cyclic frame {name!r}")
    f = frames[name]
    return frame_matrix_mm(f.get("frame"), frames, depth + 1) @ transform_mm(
        f.get("position", (0.0, 0.0, 0.0)),
        f.get("rotation", (0.0, 0.0, 0.0)),
    )


def _mm_to_m_matrix(m_mm: np.ndarray) -> np.ndarray:
    out = np.array(m_mm, dtype=float, copy=True)
    out[:3, 3] *= 1e-3
    return out


def _bench_to_deck_matrix(m_bench_m: np.ndarray, deck_top_z_m: float = DECK_TOP_Z_M) -> np.ndarray:
    out = np.array(m_bench_m, dtype=float, copy=True)
    out[2, 3] -= deck_top_z_m
    return out


def _hex_to_srgb(hex_colour: str) -> tuple[float, float, float]:
    c = hex_colour.strip().lstrip("#")
    if len(c) != 6:
        return (0.62, 0.64, 0.66)
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def resolve_material(materials_raw: dict[str, Any], unit_id: str, part_name: str) -> MaterialSpec:
    """Resolve material appearance for ``<unit_id>/<part_name>`` matching materials.yaml rules."""
    lib = materials_raw.get("library") or {}
    base = dict(materials_raw.get("default") or {})
    if part_name.endswith(" envelope"):
        base.update(materials_raw.get("envelope") or {})
    else:
        full_key = f"{unit_id}/{part_name}"
        for pattern, spec in (materials_raw.get("parts") or {}).items():
            if fnmatch.fnmatchcase(full_key, pattern):
                if isinstance(spec, str):
                    base.update(lib.get(spec, {}))
                elif isinstance(spec, dict):
                    base.update(spec)
                break
    colour_hex = str(base.get("colour", "#9EA3A8"))
    srgb = _hex_to_srgb(colour_hex)
    linear = (_srgb_to_linear(srgb[0]), _srgb_to_linear(srgb[1]), _srgb_to_linear(srgb[2]))
    return MaterialSpec(
        name=str(base.get("material", "unspecified")),
        colour_hex=colour_hex,
        rgb_linear=linear,
        rgb_srgb=srgb,
        opacity=float(base.get("opacity", 1.0)),
        metallic=float(base.get("metallic", 0.0)),
        roughness=float(base.get("roughness", 0.6)),
    )


def articulation_transform_m(
    spec: ArticulationSpec,
    value: float,
    pivot_deck_m: tuple[float, float, float] | None = None,
) -> np.ndarray:
    """Compute the 4x4 Deck-Frame-D delta transform [m] for an articulation at value in [0, 1].

    Matches ``mcore_orc.twin.validator.Twin.articulation_matrix`` verbatim.
    """
    m = np.eye(4, dtype=float)
    if spec.joint_type == "prismatic":
        assert spec.translate_mm is not None
        m[:3, 3] = np.asarray(spec.translate_mm, dtype=float) * (1e-3 * float(value))
        return m
    if spec.joint_type == "revolute":
        assert spec.rotate_y_deg is not None
        if pivot_deck_m is None:
            raise ValueError(f"Revolute articulation {spec.key} requires pivot_deck_m")
        ang = math.radians(spec.rotate_y_deg * float(value))
        c, s = math.cos(ang), math.sin(ang)
        R = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=float)
        piv = np.asarray(pivot_deck_m, dtype=float)
        m[:3, :3] = R
        m[:3, 3] = piv - R @ piv
        return m
    raise ValueError(f"Unsupported articulation joint_type: {spec.joint_type!r}")


def compute_transits_geometry_hash(repo_root: Path) -> tuple[str, str]:
    """Compute the SHA-256 geometry hash matching ``mcore_orc.cell.geometry_hash()``.

    Normalizes CRLF -> LF on YAML files so Windows (RBPC) and Linux/macOS CI produce
    the exact same digest as ``transits.json["geometry"]``.
    Returns ``(full_sha256_hex, short_16_hex)``.
    """
    orc_root = repo_root / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc" / "mcore_orc"
    h = hashlib.sha256(PLANNER_VERSION.encode("utf-8"))
    for text_path in (
        repo_root / "00-program" / "layout" / "placements.yaml",
        orc_root / "config" / "twin.yaml",
    ):
        h.update(text_path.read_bytes().replace(b"\r\n", b"\n"))
    for bin_name in ("step_cache.npz", "fork_cache.npz", "link_model.npz"):
        bin_path = orc_root / "twin" / "data" / bin_name
        if bin_path.exists():
            h.update(bin_path.read_bytes())
    full = h.hexdigest()
    return full, full[:16]


def get_git_sha(repo_root: Path) -> str:
    """Return the current git HEAD SHA (or 'unknown' outside a git checkout)."""
    try:
        out = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        return out.strip()
    except Exception:
        return "unknown"


def _step_cache_units(repo_root: Path) -> set[str]:
    cache_path = (
        repo_root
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
    if not cache_path.exists():
        return set()
    with np.load(cache_path, allow_pickle=False) as z:
        return {k.split("::", 1)[0] for k in z.files if "::" in k}


def load_cell_spec(repo_root: Path | None = None) -> CellSpec:
    """Load the full 30-unit MCore cell specification from authoritative YAML files."""
    root = find_repo_root(repo_root)
    reg = yaml.safe_load((root / "00-program" / "units.yaml").read_text(encoding="utf-8"))
    layout = yaml.safe_load((root / "00-program" / "layout" / "placements.yaml").read_text(encoding="utf-8"))
    materials_raw = yaml.safe_load((root / "00-program" / "layout" / "materials.yaml").read_text(encoding="utf-8"))
    twin_path = (
        root
        / "platform"
        / "software"
        / "units"
        / "orchestrator"
        / "02-design"
        / "orc"
        / "mcore_orc"
        / "config"
        / "twin.yaml"
    )
    twin_cfg = yaml.safe_load(twin_path.read_text(encoding="utf-8"))

    deck_top_z_m = float(layout["bench"]["deck_top_z"]) * 1e-3
    bench_size = tuple(float(v) for v in layout["bench"]["size"])
    frames = layout.get("frames") or {}
    entries = layout.get("units") or {}
    stations_map = twin_cfg.get("stations") or {}
    ignore_units = set(twin_cfg.get("ignore") or [])
    ignore_parts_map = twin_cfg.get("ignore_parts") or {}
    sc_units = _step_cache_units(root)

    hw_units = [u for u in reg["units"] if u["kind"] in HW_KINDS]
    unit_specs: list[UnitPlacementSpec] = []
    for u in hw_units:
        uid = str(u["id"])
        upath = str(u["path"])
        entry = entries.get(uid)
        if entry is not None:
            m_mm = frame_matrix_mm(entry.get("frame"), frames) @ transform_mm(
                entry.get("position", (0.0, 0.0, 0.0)),
                entry.get("rotation", (0.0, 0.0, 0.0)),
            )
            group = str(entry.get("group", uid))
            excl = tuple(str(x) for x in (entry.get("exclude") or ()))
            env = entry.get("envelope")
            env_min = tuple(float(x) for x in env["min"]) if env else None
            env_max = tuple(float(x) for x in env["max"]) if env else None
        elif uid == "FRM-STD":
            m_mm = transform_mm(FRM_STD_BENCH_POSITION_MM, FRM_STD_BENCH_ROTATION_DEG)
            group = "container"
            excl = ()
            env_min, env_max = None, None
        else:
            raise KeyError(f"Hardware unit {uid} has no entry in placements.yaml")

        m_bench_m = _mm_to_m_matrix(m_mm)
        m_deck_m = _bench_to_deck_matrix(m_bench_m, deck_top_z_m)

        # Resolve CAD mesh source (prefer GLB export -> step_cache.npz -> sibling STL -> envelope)
        glb_rel = f"{upath}/02-design/cad/export/{uid}.glb"
        if (entry is None or "step" not in entry) and (root / glb_rel).exists():
            src_kind, src_rel = "glb", glb_rel
        elif uid in sc_units:
            src_kind = "step_cache"
            src_rel = str(entry["step"]) if (entry and "step" in entry) else "step_cache.npz"
        elif entry and "step" in entry and (root / Path(entry["step"]).with_suffix(".stl")).exists():
            stl_rel = Path(entry["step"]).with_suffix(".stl").as_posix()
            src_kind, src_rel = "stl", stl_rel
        elif (root / glb_rel).exists():
            src_kind, src_rel = "glb", glb_rel
        else:
            src_kind, src_rel = "envelope", None

        unit_specs.append(
            UnitPlacementSpec(
                unit_id=uid,
                kind=str(u["kind"]),
                unit_path=upath,
                group=group,
                station=str(stations_map.get(uid, uid)),
                source_kind=src_kind,
                source_relpath=src_rel,
                bench_transform_m=tuple(tuple(float(v) for v in row) for row in m_bench_m),
                deck_transform_m=tuple(tuple(float(v) for v in row) for row in m_deck_m),
                exclude_patterns=excl,
                ignore_unit=uid in ignore_units,
                ignore_part_patterns=tuple(str(p) for p in ignore_parts_map.get(uid, ())),
                envelope_min_mm=env_min,
                envelope_max_mm=env_max,
            )
        )

    # Parse articulated station mechanisms from twin.yaml
    art_specs: list[ArticulationSpec] = []
    for key, cfg in (twin_cfg.get("articulations") or {}).items():
        if "translate" in cfg:
            art_specs.append(
                ArticulationSpec(
                    key=str(key),
                    unit_id=str(cfg["unit"]),
                    joint_type="prismatic",
                    part_patterns=tuple(str(p) for p in cfg["parts"]),
                    translate_mm=tuple(float(v) for v in cfg["translate"]),
                    overhead=bool(cfg.get("overhead", False)),
                )
            )
        elif "rotate_y_deg" in cfg:
            art_specs.append(
                ArticulationSpec(
                    key=str(key),
                    unit_id=str(cfg["unit"]),
                    joint_type="revolute",
                    part_patterns=tuple(str(p) for p in cfg["parts"]),
                    rotate_y_deg=float(cfg["rotate_y_deg"]),
                    hinge_z_bench_mm=float(cfg["hinge_z"]),
                    hinge_side=str(cfg.get("hinge_side", "max")),
                    hinge_offset_mm=float(cfg.get("hinge_offset", 0.0)),
                    overhead=bool(cfg.get("overhead", False)),
                )
            )
        else:
            raise ValueError(f"Unsupported articulation config for {key!r}: {cfg}")

    w = twin_cfg["walls"]
    walls = EnclosureWallsSpec(
        x_min_mm=float(w["x"][0]),
        x_max_mm=float(w["x"][1]),
        y_min_mm=float(w["y"][0]),
        y_max_mm=float(w["y"][1]),
        roof_z_bench_mm=float(w["roof_z"]),
        deck_z_bench_mm=float(w["deck_z"]),
    )

    sha_full, sha16 = compute_transits_geometry_hash(root)
    return CellSpec(
        repo_root=root,
        deck_top_z_m=deck_top_z_m,
        bench_size_mm=(bench_size[0], bench_size[1], bench_size[2]),
        units=tuple(unit_specs),
        articulations=tuple(art_specs),
        walls=walls,
        materials_raw=materials_raw,
        transits_geometry_sha256=sha_full,
        transits_geometry_hash16=sha16,
        mcore_git_sha=get_git_sha(root),
        docked_tool_units=tuple(
            str(tu["unit"]) for tu in (twin_cfg.get("tool_units") or {}).values() if tu.get("at") == "DOCK"
        ),
    )
