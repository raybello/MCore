"""Data store operations (``mcore-rl data plan|near|band|reprove|summary|list|verify``).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Wraps ``twin-native/bench/p4_refs.py`` inside WSL via ``runtime.run_wsl_python`` so users
never type ``PYTHONPATH`` or invoke stale builds outside ``~/venvs/mcore-twin``. Every
store is stamped with ``(geometry, plan_rules)`` and registered with a content-addressed
``manifest.json`` under ``isaac-rl/data/<task>/<store-id>/``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..sources import find_repo_root
from .hashes import check_jsonl_hashes, current_twin_hashes
from .registries import StoreManifest, register_store, store_dir
from .runtime import run_wsl_python, wsl_path

PKG_ROOT = Path(__file__).resolve().parents[2]
BENCH_REL = Path("platform/software/units/orchestrator/04-build/src/twin-native/bench")


def _p4_refs_wsl(repo_root: Path) -> str:
    return wsl_path(repo_root / BENCH_REL / "p4_refs.py")


def _ref_zones_wsl(repo_root: Path) -> str:
    return wsl_path(repo_root / BENCH_REL / "ref_zones.py")


def zones_store(
    files: list[Path],
    *,
    log_path: Path | None = None,
    repo_root: Path | None = None,
) -> None:
    """Populate slow-zone arc intervals (``bench/ref_zones.py``) in place on store files."""
    root = (repo_root or find_repo_root()).resolve()
    paths = [Path(f).resolve() for f in files]
    check_jsonl_hashes(paths, current_twin_hashes(root))
    args = [_ref_zones_wsl(root), *[wsl_path(p) for p in paths]]
    run_wsl_python(args, repo_root=root, log_path=log_path)


def plan_store(
    *,
    task: str,
    store_id: str,
    split: str = "train",
    mode: str = "plan",
    n: int = 1200,
    seed: int = 266,
    workers: int = 2,
    for_gen: int | None = None,
    no_stored: bool = False,
    no_recipe: bool = False,
    out_file: Path | None = None,
    apply_band: bool = False,
    register: bool = True,
    log_path: Path | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[Path, StoreManifest | None]:
    """Plan a reference store in WSL (`gen0` or `plan`) and optionally register its manifest."""
    if mode not in ("gen0", "plan"):
        raise ValueError(f"Unsupported plan mode {mode!r}: expected 'gen0' or 'plan'")
    if not (1 <= workers <= 3):
        raise ValueError(f"workers must be 1..3 (RBPC resource rule), got {workers}")
    root = (repo_root or find_repo_root()).resolve()
    sdir = store_dir(task, store_id, pkg_root)
    sdir.mkdir(parents=True, exist_ok=True)
    target = out_file.resolve() if out_file is not None else (sdir / f"{split}.jsonl")

    args = [
        _p4_refs_wsl(root),
        mode,
        "--split",
        split,
        "--n",
        str(n),
        "--seed",
        str(seed),
        "--out",
        wsl_path(target),
        "--workers",
        str(workers),
    ]
    if mode == "plan":
        if for_gen is not None:
            args += ["--for-gen", str(for_gen)]
        if no_stored:
            args.append("--no-stored")
        if no_recipe:
            args.append("--no-recipe")

    run_wsl_python(args, repo_root=root, log_path=log_path)
    if apply_band:
        band_store([target], log_path=log_path, repo_root=root)
    if mode == "plan":
        zones_store([target], log_path=log_path, repo_root=root)

    manifest = None
    if register:
        manifest = register_store(
            task,
            store_id,
            [target],
            planner=f"p4_refs.py {mode} (split={split}, for_gen={for_gen}, zones={mode == 'plan'})",
            seeds={"seed": seed, "n": n, "split": split, "mode": mode, "for_gen": for_gen},
            pkg_root=pkg_root,
            repo_root=root,
        )
    return target, manifest


def near_store(
    *,
    task: str,
    store_id: str,
    heldout_file: Path,
    seed: int = 1266,
    per_anchor: int = 6,
    workers: int = 2,
    apply_band: bool = True,
    out_file: Path | None = None,
    register: bool = True,
    log_path: Path | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[Path, StoreManifest | None]:
    """Plan near-station training starts staying clear of ``heldout_file`` (and optionally band-filter)."""
    if not (1 <= workers <= 3):
        raise ValueError(f"workers must be 1..3 (RBPC resource rule), got {workers}")
    root = (repo_root or find_repo_root()).resolve()
    held = Path(heldout_file).resolve()
    check_jsonl_hashes([held], current_twin_hashes(root))
    sdir = store_dir(task, store_id, pkg_root)
    sdir.mkdir(parents=True, exist_ok=True)
    target = out_file.resolve() if out_file is not None else (sdir / "near.jsonl")

    args = [
        _p4_refs_wsl(root),
        "near",
        "--seed",
        str(seed),
        "--per-anchor",
        str(per_anchor),
        "--heldout",
        wsl_path(held),
        "--out",
        wsl_path(target),
        "--workers",
        str(workers),
    ]
    run_wsl_python(args, repo_root=root, log_path=log_path)
    if apply_band:
        band_store([target], log_path=log_path, repo_root=root)
    zones_store([target], log_path=log_path, repo_root=root)

    manifest = None
    if register:
        manifest = register_store(
            task,
            store_id,
            [target],
            planner=f"p4_refs.py near (per_anchor={per_anchor}, band={apply_band}, zones=True)",
            seeds={"seed": seed, "per_anchor": per_anchor, "heldout": str(held)},
            pkg_root=pkg_root,
            repo_root=root,
        )
    return target, manifest


def band_store(
    files: list[Path],
    *,
    log_path: Path | None = None,
    repo_root: Path | None = None,
) -> None:
    """Run ``p4_refs.py band`` in WSL on store files (verifying hashes first)."""
    root = (repo_root or find_repo_root()).resolve()
    paths = [Path(f).resolve() for f in files]
    check_jsonl_hashes(paths, current_twin_hashes(root))
    args = [_p4_refs_wsl(root), "band", *[wsl_path(p) for p in paths]]
    run_wsl_python(args, repo_root=root, log_path=log_path)


def reprove_store(
    files: list[Path],
    *,
    log_path: Path | None = None,
    repo_root: Path | None = None,
) -> None:
    """Re-run the native interval proof on planned store files in WSL (verifying hashes first)."""
    root = (repo_root or find_repo_root()).resolve()
    paths = [Path(f).resolve() for f in files]
    check_jsonl_hashes(paths, current_twin_hashes(root))
    args = [_p4_refs_wsl(root), "reprove", *[wsl_path(p) for p in paths]]
    run_wsl_python(args, repo_root=root, log_path=log_path)


def summarize_store(
    files: list[Path],
    *,
    json_out: Path | None = None,
    log_path: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Run ``p4_refs.py summary`` in WSL and return the parsed summary dict."""
    root = (repo_root or find_repo_root()).resolve()
    paths = [Path(f).resolve() for f in files]
    check_jsonl_hashes(paths, current_twin_hashes(root))
    args = [_p4_refs_wsl(root), "summary", *[wsl_path(p) for p in paths]]
    if json_out is not None:
        json_out = Path(json_out).resolve()
        json_out.parent.mkdir(parents=True, exist_ok=True)
        args += ["--json", wsl_path(json_out)]
    res = run_wsl_python(args, repo_root=root, log_path=log_path)
    if json_out is not None and json_out.is_file():
        return json.loads(json_out.read_text(encoding="utf-8"))
    # Parse last JSON object from stdout
    text = res.stdout.strip()
    idx = text.find("{")
    if idx < 0:
        raise RuntimeError(f"p4_refs.py summary returned no JSON: {text[-300:]}")
    return json.loads(text[idx:])
