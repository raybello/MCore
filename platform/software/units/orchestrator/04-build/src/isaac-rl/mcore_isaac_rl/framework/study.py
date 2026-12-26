"""Declarative parameter study runner (``mcore-rl study <sweep.yaml>``).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Replaces ad-hoc study shell scripts with a YAML sweep file listing a ``base_experiment``
and a list of named override sets (or Cartesian ``matrix``). Each variant is validated
against ``experiment.schema.json`` before anything runs.
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

import yaml

from .schema import load_experiment


def expand_sweep(sweep_path: Path) -> list[dict[str, Any]]:
    """Parse a sweep YAML and return the list of validated variant specs."""
    path = Path(sweep_path).resolve()
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise ValueError(f"{path}: sweep YAML must be a mapping")
    base_rel = doc.get("base_experiment")
    if not base_rel:
        raise ValueError(f"{path}: missing required 'base_experiment'")
    base_path = Path(base_rel)
    if not base_path.is_absolute():
        base_path = (path.parent / base_path).resolve()
    if not base_path.is_file():
        raise FileNotFoundError(f"{path}: base_experiment not found at {base_path}")

    variants_raw: list[tuple[str, list[str]]] = []
    if "runs" in doc and isinstance(doc["runs"], list):
        for idx, entry in enumerate(doc["runs"]):
            label = str(entry.get("name") or f"v{idx}")
            ov = [f"{k}={json.dumps(v)}" for k, v in (entry.get("set") or {}).items()]
            variants_raw.append((label, ov))
    elif "matrix" in doc and isinstance(doc["matrix"], dict):
        keys = sorted(doc["matrix"])
        vals = [doc["matrix"][k] for k in keys]
        for idx, combo in enumerate(itertools.product(*vals)):
            label = f"m{idx:03d}"
            ov = [f"{k}={json.dumps(v)}" for k, v in zip(keys, combo)]
            variants_raw.append((label, ov))
    else:
        raise ValueError(f"{path}: specify either 'runs' (list) or 'matrix' (mapping)")

    expanded: list[dict[str, Any]] = []
    for label, ov in variants_raw:
        resolved = load_experiment(base_path, overrides=ov)
        expanded.append({
            "label": label,
            "base_experiment": str(base_path),
            "overrides": ov,
            "resolved": resolved,
        })
    return expanded
