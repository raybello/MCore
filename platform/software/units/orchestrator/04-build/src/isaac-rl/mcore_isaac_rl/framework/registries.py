"""Task, content-addressed data store, and model registries for ``mcore-rl``.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Three registries decouple experiments from hard-coded script paths:

* **Task registry** (``register_task``): maps task names (e.g. ``arm_transit`` /
  ``MCoreArmTransit-v0``) to their env factory, generation/exit-bar spec provider,
  gate runner, and report renderer.
* **Data store registry** (``data/<task>/<store-id>/``): content-addressed reference
  stores with a ``manifest.json`` recording planner, certificate, seeds, counts, file
  SHA-256 hashes, and ``(geometry, plan_rules)``. Stale stores are refused on load.
* **Model registry** (``models/<task>/gen<N>/<version>/``): small committed
  ``model_card.json`` files recording gate results, twin hashes, training time, parent
  model, and checkpoint SHA-256 (weights live outside plain git).
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import p4_spec as S
from .hashes import (
    StaleHashError,
    check_hashes,
    check_jsonl_hashes,
    current_twin_hashes,
    sha256_file,
)

PKG_ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_ENV = "MCORE_RL_ARTIFACTS_DIR"
DEFAULT_ARCHIVE_SUBDIR = Path("mcore-artifacts") / "isaac-rl"


def artifacts_archive_root() -> Path:
    """Durable host archive root outside any git worktree (override with ``MCORE_RL_ARTIFACTS_DIR``)."""
    env = os.environ.get(ARCHIVE_ENV, "").strip()
    if env:
        return Path(env).expanduser()
    return Path.home() / DEFAULT_ARCHIVE_SUBDIR


# ------------------------------------------------------------------ Task registry
@dataclass(frozen=True)
class TaskSpec:
    """Registered RL task specification."""

    name: str
    env_id: str
    env_factory: str | Callable[..., Any]
    spec_provider: Callable[[int, Path | None], dict[str, Any]]
    gates: tuple[str, ...] = ("gpu", "native", "split")
    report: str | Callable[..., Any] = "scripts/p4_report.py"
    aliases: tuple[str, ...] = ()
    description: str = ""


_TASK_REGISTRY: dict[str, TaskSpec] = {}
_TASK_ALIASES: dict[str, str] = {}


def register_task(
    name: str,
    env_factory: str | Callable[..., Any],
    spec: Callable[[int, Path | None], dict[str, Any]],
    gates: Iterable[str] = ("gpu", "native", "split"),
    report: str | Callable[..., Any] = "scripts/p4_report.py",
    *,
    env_id: str | None = None,
    aliases: Iterable[str] = (),
    description: str = "",
) -> TaskSpec:
    """Register a task so experiments and the CLI can target it by name."""
    if not name or not name.strip():
        raise ValueError("Task name must be a non-empty string")
    task = TaskSpec(
        name=name,
        env_id=env_id or name,
        env_factory=env_factory,
        spec_provider=spec,
        gates=tuple(gates),
        report=report,
        aliases=tuple(aliases),
        description=description,
    )
    _TASK_REGISTRY[name] = task
    for alias in task.aliases:
        _TASK_ALIASES[alias] = name
    return task


def get_task(name: str) -> TaskSpec:
    """Resolve a task by canonical name or alias."""
    canonical = _TASK_ALIASES.get(name, name)
    if canonical not in _TASK_REGISTRY:
        known = ", ".join(sorted(_TASK_REGISTRY))
        raise KeyError(f"Unknown task {name!r}. Registered tasks: {known}")
    return _TASK_REGISTRY[canonical]


def list_tasks() -> list[TaskSpec]:
    """Return all registered tasks sorted by canonical name."""
    return [_TASK_REGISTRY[k] for k in sorted(_TASK_REGISTRY)]


def _arm_transit_spec(gen: int, repo_root: Path | None = None) -> dict[str, Any]:
    g = S.generation(gen)
    return {
        "generation": g,
        "exit_bar": dict(S.GATES[gen]),
        "eval_episodes": int(S.EVAL_EPISODES[gen]),
        "ppo": dict(S.PPO),
        "lagrangian": dataclasses.asdict(S.Lagrangian()),
        "control_hz": float(S.CONTROL_HZ),
        "dr_ranges": {k: dataclasses.asdict(v) for k, v in S.dr_ranges(repo_root).items()},
    }


# Built-in task #1: MCoreArmTransit-v0
register_task(
    name="arm_transit",
    env_id="MCoreArmTransit-v0",
    env_factory="mcore_isaac_rl.rl.transit_env:MCoreArmTransitEnv",
    spec=_arm_transit_spec,
    gates=("gpu", "native", "split"),
    report="scripts/p4_report.py",
    aliases=("MCoreArmTransit-v0",),
    description="B601-DM arm transit motion control (Gen 0-4 CMDP curriculum, wafer-on-fork physics, twin rules).",
)


# ------------------------------------------------------------------ Data store registry
@dataclass(frozen=True)
class StoreManifest:
    """Content-addressed metadata for a registered reference store."""

    store_id: str
    task: str
    geometry: str
    plan_rules: str
    planner: str
    certificate: str
    seeds: dict[str, Any]
    counts: dict[str, Any]
    files: dict[str, dict[str, Any]]
    content_hash: str
    created_at: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> StoreManifest:
        return cls(
            store_id=str(data["store_id"]),
            task=str(data["task"]),
            geometry=str(data["geometry"]),
            plan_rules=str(data["plan_rules"]),
            planner=str(data.get("planner", "")),
            certificate=str(data.get("certificate", "")),
            seeds=dict(data.get("seeds") or {}),
            counts=dict(data.get("counts") or {}),
            files=dict(data.get("files") or {}),
            content_hash=str(data["content_hash"]),
            created_at=str(data.get("created_at", "")),
            notes=str(data.get("notes", "")),
        )


def data_root(pkg_root: Path | None = None) -> Path:
    return (pkg_root or PKG_ROOT) / "data"


def store_dir(task: str, store_id: str, pkg_root: Path | None = None) -> Path:
    return data_root(pkg_root) / task / store_id


def _content_hash(file_entries: Mapping[str, Mapping[str, Any]], geometry: str, plan_rules: str) -> str:
    h = hashlib.sha256()
    h.update(f"{geometry}:{plan_rules}\n".encode())
    for name in sorted(file_entries):
        h.update(f"{name}:{file_entries[name]['sha256']}\n".encode())
    return h.hexdigest()[:16]


def register_store(
    task: str,
    store_id: str,
    jsonl_files: Iterable[Path],
    *,
    planner: str = "mcore_orc.cell.Cell.plan_transit (empty transit store)",
    certificate: str = "mcore_twin_native interval proof (0.05 mm) + near-pair certificate",
    seeds: Mapping[str, Any] | None = None,
    notes: str = "",
    want_hashes: Mapping[str, str] | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> StoreManifest:
    """Validate twin hashes of ``jsonl_files`` and write a content-addressed ``manifest.json``."""
    target = dict(want_hashes) if want_hashes is not None else current_twin_hashes(repo_root)
    paths = [Path(p).resolve() for p in jsonl_files]
    check_jsonl_hashes(paths, target)

    sdir = store_dir(task, store_id, pkg_root)
    sdir.mkdir(parents=True, exist_ok=True)
    file_entries: dict[str, dict[str, Any]] = {}
    total_rows = 0
    ok_rows = 0
    by_status: dict[str, int] = {}
    for p in paths:
        rows = [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
        total_rows += len(rows)
        for r in rows:
            st = str(r.get("status", "unknown"))
            by_status[st] = by_status.get(st, 0) + 1
            if st == "ok":
                ok_rows += 1
        rel = p.name if p.parent == sdir.resolve() else str(p)
        file_entries[p.name] = {
            "path": rel,
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
            "rows": len(rows),
        }

    chash = _content_hash(file_entries, target["geometry"], target["plan_rules"])
    manifest = StoreManifest(
        store_id=store_id,
        task=task,
        geometry=target["geometry"],
        plan_rules=target["plan_rules"],
        planner=planner,
        certificate=certificate,
        seeds=dict(seeds or {}),
        counts={"total_rows": total_rows, "ok_rows": ok_rows, "by_status": by_status},
        files=file_entries,
        content_hash=chash,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        notes=notes,
    )
    (sdir / "manifest.json").write_text(json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
    return manifest


def resolve_store(
    task: str,
    store_id: str,
    *,
    want_hashes: Mapping[str, str] | None = None,
    verify_rows: bool = True,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[StoreManifest, list[Path]]:
    """Load a registered data store and refuse if hashes or file integrity do not match."""
    sdir = store_dir(task, store_id, pkg_root)
    mpath = sdir / "manifest.json"
    if not mpath.is_file():
        raise FileNotFoundError(
            f"Data store {task}/{store_id!r} not found at {mpath}. "
            f"Plan it with `mcore-rl data plan --task {task} --store-id {store_id} ...`."
        )
    data = json.loads(mpath.read_text(encoding="utf-8"))
    manifest = StoreManifest.from_dict(data)
    target = check_hashes(
        {"geometry": manifest.geometry, "plan_rules": manifest.plan_rules},
        want_hashes,
        what=f"data store '{task}/{store_id}'",
        hint=f"Re-plan it with `mcore-rl data plan --task {task} --store-id {store_id} ...`.",
        repo_root=repo_root,
    )
    resolved_files: list[Path] = []
    archive_root = artifacts_archive_root()
    for fname, meta in manifest.files.items():
        raw_p = Path(meta["path"])
        candidates: list[Path] = [raw_p if raw_p.is_absolute() else (sdir / raw_p)]
        if meta.get("archive_path"):
            candidates.append(Path(meta["archive_path"]))
        candidates.append(archive_root / "data" / task / store_id / fname)
        p = next((c for c in candidates if c.is_file()), candidates[0])
        if not p.is_file():
            tried = ", ".join(str(c) for c in candidates)
            raise FileNotFoundError(
                f"Data store '{task}/{store_id}' manifest references missing file {fname} (checked: {tried}). "
                f"Restore from {archive_root} or re-plan with "
                f"`mcore-rl data plan --task {task} --store-id {store_id} ...`."
            )
        got_sha = sha256_file(p)
        if got_sha != meta["sha256"]:
            raise StaleHashError(
                f"Data store '{task}/{store_id}' file {fname} SHA-256 mismatch: "
                f"disk={got_sha[:16]} vs manifest={meta['sha256'][:16]}. Re-register or re-plan."
            )
        resolved_files.append(p)
    if verify_rows:
        check_jsonl_hashes(resolved_files, target)
    return manifest, resolved_files


def list_stores(task: str | None = None, pkg_root: Path | None = None) -> list[StoreManifest]:
    """List all registered data store manifests."""
    root = data_root(pkg_root)
    if not root.is_dir():
        return []
    pattern = f"{task}/*/manifest.json" if task else "*/*/manifest.json"
    out: list[StoreManifest] = []
    for mp in sorted(root.glob(pattern)):
        out.append(StoreManifest.from_dict(json.loads(mp.read_text(encoding="utf-8"))))
    return out


# ------------------------------------------------------------------ Model registry
MODEL_STAGES: tuple[str, ...] = ("staging", "candidate", "production", "retired")


@dataclass(frozen=True)
class ModelCard:
    """Committed model card in ``models/<task>/gen<N>/<version>/model_card.json``."""

    model_id: str
    task: str
    generation: int
    version: str
    geometry: str
    plan_rules: str
    checkpoint_name: str
    checkpoint_sha256: str
    weights_uri: str
    schema_version: int = 1
    stage: str = "staging"
    legacy_pre_schema_v1: bool = False
    parent_model: str | None = None
    parent_checkpoint_sha256: str | None = None
    trained_at_hashes: dict[str, str] = field(default_factory=dict)
    gate_results: dict[str, Any] = field(default_factory=dict)
    training_gpu_hours: float = 0.0
    iterations: int = 0
    git_commit: str | None = None
    run_id: str | None = None
    run_manifest_uri: str | None = None
    experiment_config: str | None = None
    config_sha256: str | None = None
    lock_sha256: str | None = None
    isaac_versions: dict[str, Any] | None = None
    seeds: dict[str, int] | None = None
    hardware: dict[str, Any] | None = None
    usd_manifest_sha256: str | None = None
    input_stores: dict[str, Any] | None = None
    scorecard_uri: str | None = None
    scorecard_sha256: str | None = None
    created_at: str = ""
    notes: str = ""
    export_uri: str | None = None
    export: dict[str, Any] | None = None
    phase6_validation: dict[str, Any] | None = None
    plan_rules_compatibility: dict[str, Any] | None = None
    not_recorded: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        out = {
            "schema_version": self.schema_version,
            "model_id": self.model_id,
            "task": self.task,
            "generation": self.generation,
            "version": self.version,
            "stage": self.stage,
            "legacy_pre_schema_v1": self.legacy_pre_schema_v1,
            "geometry": self.geometry,
            "plan_rules": self.plan_rules,
            "trained_at_hashes": dict(self.trained_at_hashes),
            "checkpoint_name": self.checkpoint_name,
            "checkpoint_sha256": self.checkpoint_sha256,
            "weights_uri": self.weights_uri,
            "parent_model": self.parent_model,
            "parent_checkpoint_sha256": self.parent_checkpoint_sha256,
            "git_commit": self.git_commit,
            "run_id": self.run_id,
            "run_manifest_uri": self.run_manifest_uri,
            "experiment_config": self.experiment_config,
            "config_sha256": self.config_sha256,
            "lock_sha256": self.lock_sha256,
            "isaac_versions": dict(self.isaac_versions) if self.isaac_versions is not None else None,
            "seeds": dict(self.seeds) if self.seeds is not None else None,
            "hardware": dict(self.hardware) if self.hardware is not None else None,
            "usd_manifest_sha256": self.usd_manifest_sha256,
            "input_stores": dict(self.input_stores) if self.input_stores is not None else None,
            "gate_results": dict(self.gate_results),
            "scorecard_uri": self.scorecard_uri,
            "scorecard_sha256": self.scorecard_sha256,
            "training_gpu_hours": self.training_gpu_hours,
            "iterations": self.iterations,
            "created_at": self.created_at,
            "notes": self.notes,
            "export_uri": self.export_uri,
            "export": dict(self.export) if self.export is not None else None,
            "phase6_validation": dict(self.phase6_validation) if self.phase6_validation is not None else None,
            "not_recorded": dict(self.not_recorded),
        }
        if self.plan_rules_compatibility is not None:
            out["plan_rules_compatibility"] = dict(self.plan_rules_compatibility)
        return out

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ModelCard:
        return cls(
            schema_version=int(data.get("schema_version", 1)),
            model_id=str(data["model_id"]),
            task=str(data["task"]),
            generation=int(data["generation"]),
            version=str(data["version"]),
            stage=str(data.get("stage", "staging")),
            legacy_pre_schema_v1=bool(data.get("legacy_pre_schema_v1", False)),
            geometry=str(data["geometry"]),
            plan_rules=str(data["plan_rules"]),
            checkpoint_name=str(data["checkpoint_name"]),
            checkpoint_sha256=str(data["checkpoint_sha256"]),
            weights_uri=str(data.get("weights_uri", "")),
            parent_model=data.get("parent_model"),
            parent_checkpoint_sha256=data.get("parent_checkpoint_sha256"),
            trained_at_hashes=dict(data.get("trained_at_hashes") or {}),
            gate_results=dict(data.get("gate_results") or {}),
            training_gpu_hours=float(data.get("training_gpu_hours", 0.0)),
            iterations=int(data.get("iterations", 0)),
            git_commit=data.get("git_commit"),
            run_id=data.get("run_id"),
            run_manifest_uri=data.get("run_manifest_uri"),
            experiment_config=data.get("experiment_config"),
            config_sha256=data.get("config_sha256"),
            lock_sha256=data.get("lock_sha256"),
            isaac_versions=dict(data["isaac_versions"]) if data.get("isaac_versions") is not None else None,
            seeds=dict(data["seeds"]) if data.get("seeds") is not None else None,
            hardware=dict(data["hardware"]) if data.get("hardware") is not None else None,
            usd_manifest_sha256=data.get("usd_manifest_sha256"),
            input_stores=dict(data["input_stores"]) if data.get("input_stores") is not None else None,
            scorecard_uri=data.get("scorecard_uri"),
            scorecard_sha256=data.get("scorecard_sha256"),
            created_at=str(data.get("created_at", "")),
            notes=str(data.get("notes", "")),
            export_uri=data.get("export_uri"),
            export=dict(data["export"]) if data.get("export") is not None else None,
            phase6_validation=dict(data["phase6_validation"]) if data.get("phase6_validation") is not None else None,
            plan_rules_compatibility=(
                dict(data["plan_rules_compatibility"]) if data.get("plan_rules_compatibility") is not None else None
            ),
            not_recorded=dict(data.get("not_recorded") or {}),
        )


def models_root(pkg_root: Path | None = None) -> Path:
    return (pkg_root or PKG_ROOT) / "models"


def parse_model_id(model_id: str) -> tuple[str, int, str]:
    """Parse ``<task>/gen<N>/<version>`` into ``(task, gen, version)``."""
    parts = [p for p in model_id.strip("/").split("/") if p]
    if len(parts) != 3 or not parts[1].startswith("gen") or not parts[1][3:].isdigit():
        raise ValueError(f"Invalid model ID {model_id!r}: expected '<task>/gen<N>/<version>'")
    return parts[0], int(parts[1][3:]), parts[2]


def model_dir(model_id: str, pkg_root: Path | None = None) -> Path:
    task, gen, version = parse_model_id(model_id)
    return models_root(pkg_root) / task / f"gen{gen}" / version


def save_model_card(card: ModelCard, pkg_root: Path | None = None) -> Path:
    """Persist a ``ModelCard`` to ``models/<task>/gen<N>/<version>/model_card.json``."""
    mdir = model_dir(card.model_id, pkg_root)
    mdir.mkdir(parents=True, exist_ok=True)
    cpath = mdir / "model_card.json"
    cpath.write_text(json.dumps(card.to_dict(), indent=2) + "\n", encoding="utf-8")
    return cpath


def register_model(
    model_id: str,
    checkpoint_path: Path,
    *,
    gate_results: Mapping[str, Any],
    training_gpu_hours: float,
    iterations: int,
    parent_model: str | None = None,
    parent_checkpoint_sha256: str | None = None,
    weights_uri: str | None = None,
    trained_at_hashes: Mapping[str, str] | None = None,
    git_commit: str | None = None,
    stage: str = "staging",
    legacy_pre_schema_v1: bool = False,
    run_id: str | None = None,
    run_manifest_uri: str | None = None,
    experiment_config: str | None = None,
    config_sha256: str | None = None,
    lock_sha256_val: str | None = None,
    isaac_versions: Mapping[str, Any] | None = None,
    seeds: Mapping[str, int] | None = None,
    hardware: Mapping[str, Any] | None = None,
    usd_manifest_sha256: str | None = None,
    input_stores: Mapping[str, Any] | None = None,
    scorecard_uri: str | None = None,
    scorecard_sha256: str | None = None,
    export_uri: str | None = None,
    export: Mapping[str, Any] | None = None,
    phase6_validation: Mapping[str, Any] | None = None,
    not_recorded: Mapping[str, str] | None = None,
    notes: str = "",
    want_hashes: Mapping[str, str] | None = None,
    validate: bool = False,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> ModelCard:
    """Write a model card into ``models/<task>/gen<N>/<version>/model_card.json``."""
    if stage not in MODEL_STAGES:
        raise ValueError(f"Invalid stage {stage!r}: expected one of {MODEL_STAGES}")
    task, gen, version = parse_model_id(model_id)
    ckpt = Path(checkpoint_path).resolve()
    if not ckpt.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt}")
    target = dict(want_hashes) if want_hashes is not None else current_twin_hashes(repo_root)
    sha = sha256_file(ckpt)

    resolved_parent_sha = parent_checkpoint_sha256
    if parent_model and not resolved_parent_sha:
        try:
            pcard, _ = resolve_model(
                parent_model, allow_prior_hash=True, verify_weights=False, pkg_root=pkg_root, repo_root=repo_root
            )
            resolved_parent_sha = pcard.checkpoint_sha256
        except FileNotFoundError:
            resolved_parent_sha = None

    card = ModelCard(
        schema_version=1,
        model_id=model_id,
        task=task,
        generation=gen,
        version=version,
        stage=stage,
        legacy_pre_schema_v1=bool(legacy_pre_schema_v1),
        geometry=target["geometry"],
        plan_rules=target["plan_rules"],
        checkpoint_name=ckpt.name,
        checkpoint_sha256=sha,
        weights_uri=weights_uri or str(ckpt),
        parent_model=parent_model,
        parent_checkpoint_sha256=resolved_parent_sha,
        trained_at_hashes=dict(trained_at_hashes) if trained_at_hashes else dict(target),
        gate_results=dict(gate_results),
        training_gpu_hours=round(float(training_gpu_hours), 4),
        iterations=int(iterations),
        git_commit=git_commit,
        run_id=run_id,
        run_manifest_uri=run_manifest_uri,
        experiment_config=experiment_config,
        config_sha256=config_sha256,
        lock_sha256=lock_sha256_val,
        isaac_versions=dict(isaac_versions) if isaac_versions is not None else None,
        seeds=dict(seeds) if seeds is not None else None,
        hardware=dict(hardware) if hardware is not None else None,
        usd_manifest_sha256=usd_manifest_sha256,
        input_stores=dict(input_stores) if input_stores is not None else None,
        scorecard_uri=scorecard_uri,
        scorecard_sha256=scorecard_sha256,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        notes=notes,
        export_uri=export_uri or (str(export["uri"]) if export and export.get("uri") else None),
        export=dict(export) if export is not None else None,
        phase6_validation=dict(phase6_validation) if phase6_validation is not None else None,
        not_recorded=dict(not_recorded or {}),
    )
    if validate:
        from .schema import validate_model_manifest

        validate_model_manifest(card.to_dict())
    save_model_card(card, pkg_root=pkg_root)
    return card


def resolve_model(
    model_id: str,
    *,
    want_hashes: Mapping[str, str] | None = None,
    allow_prior_hash: bool = False,
    verify_weights: bool = True,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[ModelCard, Path | None]:
    """Load a registered model card and refuse if twin hashes or checkpoint SHA-256 mismatch."""
    mdir = model_dir(model_id, pkg_root)
    cpath = mdir / "model_card.json"
    if not cpath.is_file():
        raise FileNotFoundError(f"Model card not found for {model_id!r} at {cpath}")
    card = ModelCard.from_dict(json.loads(cpath.read_text(encoding="utf-8")))
    if not allow_prior_hash:
        check_hashes(
            {"geometry": card.geometry, "plan_rules": card.plan_rules},
            want_hashes,
            what=f"model '{model_id}'",
            hint="Re-gate or retrain at the current hashes (or pass allow_prior_parent_hash: true for warm-start).",
            repo_root=repo_root,
        )
    weights_path: Path | None = None
    if card.weights_uri and not card.weights_uri.startswith(("http://", "https://")):
        cand = Path(card.weights_uri)
        if not cand.is_absolute():
            root = (repo_root or PKG_ROOT.parents[6]).resolve()
            cand = (root / cand).resolve()
        task, gen, version = parse_model_id(model_id)
        archive_cand = artifacts_archive_root() / "models" / task / f"gen{gen}" / version / card.checkpoint_name
        chosen = cand if cand.is_file() else (archive_cand if archive_cand.is_file() else cand)
        if chosen.is_file():
            if verify_weights:
                got_sha = sha256_file(chosen)
                if got_sha != card.checkpoint_sha256:
                    raise StaleHashError(
                        f"Model '{model_id}' weights SHA-256 mismatch at {chosen}: "
                        f"got {got_sha[:16]}, expected {card.checkpoint_sha256[:16]}"
                    )
            weights_path = chosen
        elif verify_weights:
            raise FileNotFoundError(
                f"Model '{model_id}' weights not found locally at {cand} or {archive_cand} "
                f"(card weights_uri={card.weights_uri!r})."
            )
    return card, weights_path


def list_models(task: str | None = None, pkg_root: Path | None = None) -> list[ModelCard]:
    """List all committed model cards."""
    root = models_root(pkg_root)
    if not root.is_dir():
        return []
    pattern = f"{task}/gen*/*/model_card.json" if task else "*/gen*/*/model_card.json"
    return [ModelCard.from_dict(json.loads(p.read_text(encoding="utf-8"))) for p in sorted(root.glob(pattern))]
