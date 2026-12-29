"""Checkout twin hashes (geometry + plan rules), lock hashes, and strict refusal rules.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Computes the exact same ``geometry`` and ``plan_rules`` hashes as
``mcore_orc.cell.geometry_hash()`` and ``mcore_orc.twin.validator.plan_rules_hash()``
without importing ``fcl`` or ``torch``, so refusal checks work identically on Windows
Isaac venvs, WSL native-twin venvs, and CPU-only CI runners.
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import yaml

from ..sources import find_repo_root

HASH_KEYS: tuple[str, str] = ("geometry", "plan_rules")

ORC_REL = Path("platform/software/units/orchestrator/02-design/orc/mcore_orc")
PLACEMENTS_REL = Path("00-program/layout/placements.yaml")
TWIN_YAML_REL = ORC_REL / "config/twin.yaml"
PLAN_CLEARANCE_REL = ORC_REL / "config/plan_clearance.yaml"
CELL_PY_REL = ORC_REL / "cell.py"
VALIDATOR_PY_REL = ORC_REL / "twin/validator.py"
TWIN_DATA_REL = ORC_REL / "twin/data"
CACHE_FILES: tuple[str, ...] = ("step_cache.npz", "fork_cache.npz", "link_model.npz")


class StaleHashError(RuntimeError):
    """Raised when a store, model, export, or run does not match the checkout's twin hashes."""


def _lf_bytes(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def _ast_const(path: Path, name: str, class_name: str | None = None) -> Any:
    """Read a literal module-level or class-level constant without importing the module."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    nodes = tree.body
    if class_name is not None:
        cls = next(
            (n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name),
            None,
        )
        if cls is None:
            raise KeyError(f"class {class_name!r} not found in {path}")
        nodes = cls.body
    for node in nodes:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == name:
                    return ast.literal_eval(node.value)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            if node.value is not None:
                return ast.literal_eval(node.value)
    scope = f"{class_name}.{name}" if class_name else name
    raise KeyError(f"constant {scope!r} not found in {path}")


def geometry_hash(repo_root: Path | None = None) -> str:
    """Compute ``mcore_orc.cell.geometry_hash()`` (16 hex chars) without requiring ``fcl``."""
    root = (repo_root or find_repo_root()).resolve()
    planner_version = str(_ast_const(root / CELL_PY_REL, "PLANNER_VERSION"))
    h = hashlib.sha256(planner_version.encode())
    for rel in (PLACEMENTS_REL, TWIN_YAML_REL):
        h.update(_lf_bytes(root / rel))
    for cache in CACHE_FILES:
        c = root / TWIN_DATA_REL / cache
        if c.exists():
            h.update(c.read_bytes())
    return h.hexdigest()[:16]


def plan_rules_hash(repo_root: Path | None = None) -> str:
    """Compute ``mcore_orc.twin.validator.plan_rules_hash()`` (16 hex chars) without requiring ``fcl``."""
    root = (repo_root or find_repo_root()).resolve()
    val_py = root / VALIDATOR_PY_REL
    version = str(_ast_const(val_py, "PLAN_RULES_VERSION"))
    tilt_margin = float(_ast_const(val_py, "TILT_PLAN_MARGIN_DEG", class_name="Twin"))
    tilt_dense = float(_ast_const(val_py, "TILT_PLAN_DENSE_DEG", class_name="Twin"))
    joint_margin = float(_ast_const(val_py, "JOINT_PLAN_MARGIN_DEG", class_name="Twin"))
    rules = (yaml.safe_load((root / TWIN_YAML_REL).read_text(encoding="utf-8")) or {})["rules"]
    payload = {
        "v": version,
        "tilt_margin": tilt_margin,
        "tilt_dense": tilt_dense,
        "joint_margin": joint_margin,
        "plan_margin_mm": rules.get("plan_margin_mm"),
        "tilt_bound": rules.get("wafer_paddle_tilt_deg"),
    }
    h = hashlib.sha256(json.dumps(payload, sort_keys=True).encode())
    pc = root / PLAN_CLEARANCE_REL
    h.update(_lf_bytes(pc) if pc.exists() else b"no-plan-clearance")
    return h.hexdigest()[:16]


def current_twin_hashes(repo_root: Path | None = None) -> dict[str, str]:
    """Return ``{"geometry": <16 hex>, "plan_rules": <16 hex>}`` for the current checkout."""
    root = (repo_root or find_repo_root()).resolve()
    return {"geometry": geometry_hash(root), "plan_rules": plan_rules_hash(root)}


def check_hashes(
    got: Mapping[str, Any],
    want: Mapping[str, str] | None = None,
    *,
    what: str = "artifact",
    hint: str = "Re-plan or re-generate it with `mcore-rl data plan` / `mcore-rl pipeline run`.",
    repo_root: Path | None = None,
) -> dict[str, str]:
    """Verify ``got`` carries both twin hashes matching ``want``; raise ``StaleHashError`` otherwise."""
    target = dict(want) if want is not None else current_twin_hashes(repo_root)
    got_g = got.get("geometry")
    got_p = got.get("plan_rules")
    if got_g != target["geometry"] or got_p != target["plan_rules"]:
        raise StaleHashError(
            f"{what}: refused — recorded hashes are geometry={got_g!r} / plan_rules={got_p!r}, "
            f"but this checkout requires geometry={target['geometry']!r} / plan_rules={target['plan_rules']!r}. "
            f"{hint}"
        )
    return target


def stale_row_counts(rows: Iterable[Mapping[str, Any]], want: Mapping[str, str]) -> Counter:
    """Count rows whose ``(geometry, plan_rules)`` differ from ``want``."""
    return Counter(
        (r.get("geometry"), r.get("plan_rules"))
        for r in rows
        if r.get("geometry") != want["geometry"] or r.get("plan_rules") != want["plan_rules"]
    )


def check_jsonl_hashes(
    paths: Iterable[Path],
    want: Mapping[str, str] | None = None,
    *,
    repo_root: Path | None = None,
) -> dict[str, str]:
    """Verify every JSONL row in ``paths`` was stamped at ``want`` twin hashes."""
    target = dict(want) if want is not None else current_twin_hashes(repo_root)
    for p in paths:
        path = Path(p)
        rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not rows:
            raise StaleHashError(f"{path}: store file is empty; plan it with `mcore-rl data plan`.")
        bad = stale_row_counts(rows, target)
        if bad:
            got_str = ", ".join(f"{n} rows at geometry={g!r} / plan_rules={r!r}" for (g, r), n in bad.most_common())
            raise StaleHashError(
                f"{path}: refused — planned at other twin hashes than geometry={target['geometry']} / "
                f"plan_rules={target['plan_rules']}: {got_str}. "
                "Re-plan with `mcore-rl data plan` or `mcore-rl data near`."
            )
    return target


def sha256_file(path: Path) -> str:
    """Return full SHA-256 hex digest of a file's raw bytes."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_lf_file(path: Path) -> str:
    """Return full LF-normalized SHA-256 hex digest of a text file (CRLF-invariant across OSes)."""
    return hashlib.sha256(_lf_bytes(path)).hexdigest()


def lock_sha256(pkg_root: Path | None = None) -> str | None:
    """Return LF-normalized SHA-256 hex digest of ``isaac-rl/requirements-lock.txt``."""
    root = pkg_root or Path(__file__).resolve().parents[2]
    lock = root / "requirements-lock.txt"
    if not lock.is_file():
        return None
    return hashlib.sha256(_lf_bytes(lock)).hexdigest()


def git_info(repo_root: Path | None = None) -> dict[str, Any]:
    """Return current git HEAD SHA and dirty status (best-effort)."""
    root = (repo_root or find_repo_root()).resolve()
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = bool(
            subprocess.run(
                ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True
            ).stdout.strip()
        )
        return {"sha": sha, "dirty": dirty}
    except Exception:  # noqa: BLE001
        return {"sha": None, "dirty": None}
