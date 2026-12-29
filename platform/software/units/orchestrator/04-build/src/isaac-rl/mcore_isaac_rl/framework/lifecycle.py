"""Model lifecycle, schema validation, append-only promotion/rollback, archiving, and reproducibility.

Plane: [MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) (SW-ORC)

Key invariants:
* Every committed ``model_card.json`` is validated against ``model_manifest.schema.json`` (Draft 2020-12).
* ``legacy_pre_schema_v1: true`` cards may leave unrecorded historical provenance fields ``null`` only when
  every such field is explained in ``not_recorded``; ``schema_version: 1`` cards require full provenance.
* Promoting a model to ``candidate`` or ``production`` is a **registry state only** — it never alters
  ``mcore_orc.timing.DEFAULT`` (``"classic"``) or switches what ``SW-ORC`` executes.
* ``models/<task>/registry_state.json`` history is strictly append-only; rollbacks append a new entry and
  never rewrite or delete prior audit records.
* Archiving copies and SHA-256 verifies only; it never deletes files and refuses to overwrite any
  destination whose SHA-256 differs.
"""
from __future__ import annotations

import dataclasses
import json
import os
import platform
import re
import shutil
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..sources import find_repo_root
from .export import (
    deterministic_probe_sha256,
    export_checkpoint,
    verify_exported_policy,
)
from .hashes import (
    StaleHashError,
    check_hashes,
    current_twin_hashes,
    lock_sha256,
    sha256_file,
    sha256_lf_file,
)
from .registries import (
    PKG_ROOT,
    ModelCard,
    artifacts_archive_root,
    list_models,
    model_dir,
    models_root,
    parse_model_id,
    resolve_model,
    save_model_card,
    store_dir,
)
from .runtime import query_gpu
from .schema import SchemaValidationError, load_experiment, validate_model_manifest, validate_phase6_scorecard

LEGACY_NULLABLE_PROVENANCE_FIELDS: tuple[str, ...] = (
    "run_id",
    "experiment_config",
    "config_sha256",
    "lock_sha256",
    "isaac_versions",
    "seeds",
    "hardware",
    "usd_manifest_sha256",
    "input_stores",
    "scorecard_uri",
    "scorecard_sha256",
)

MAX_COMMITTED_EXPORT_BYTES = 5 * 1024 * 1024  # 5 MiB repository limit

SW_ORC_DEFAULT_TIMING_NOTE = (
    "Registry promotion is a registry state only and never changes mcore_orc.timing.DEFAULT ('classic') "
    "or what SW-ORC runs. Switching the cell to rl-policy requires an explicit owner/coordinator decision."
)


class PromotionError(RuntimeError):
    """Raised when a model fails lifecycle promotion or rollback guardrails."""


class ArchiveConflictError(RuntimeError):
    """Raised when archiving would overwrite an existing file with a different SHA-256."""


class ReproduceError(RuntimeError):
    """Raised when model manifest verification or reproduction fails."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ Provenance helpers
def parse_lockfile_versions(pkg_root: Path | None = None) -> dict[str, Any] | None:
    """Extract exact pinned Isaac Sim / Isaac Lab / RSL-RL / PyTorch / Warp versions from ``requirements-lock.txt``."""
    pkg = (pkg_root or PKG_ROOT).resolve()
    lock = pkg / "requirements-lock.txt"
    if not lock.is_file():
        return None
    text = lock.read_text(encoding="utf-8")
    versions: dict[str, Any] = {
        "isaac_sim": None,
        "isaac_lab": None,
        "rsl_rl": None,
        "torch": None,
        "warp": None,
        "source": f"requirements-lock.txt (sha256 {lock_sha256(pkg)[:16]})",
    }
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# Editable Isaac Lab "):
            m = re.search(r"Isaac Lab\s+([^\s]+(?:\s+\([0-9a-f]+\))?)", s)
            if m:
                versions["isaac_lab"] = m.group(1)
        elif s.startswith("isaacsim=="):
            versions["isaac_sim"] = s.split("==", 1)[1]
        elif s.startswith("rsl-rl-lib=="):
            versions["rsl_rl"] = s.split("==", 1)[1]
        elif s.startswith("torch=="):
            versions["torch"] = s.split("==", 1)[1]
        elif s.startswith("warp-lang=="):
            versions["warp"] = s.split("==", 1)[1]
    if not all(versions[k] for k in ("isaac_sim", "isaac_lab", "rsl_rl", "torch")):
        return None
    return versions


def usd_manifest_sha256(pkg_root: Path | None = None) -> str | None:
    """Return LF-normalized SHA-256 of ``benchmarks/p1_usd_manifest.json`` if present."""
    pkg = (pkg_root or PKG_ROOT).resolve()
    p = pkg / "benchmarks" / "p1_usd_manifest.json"
    if not p.is_file():
        return None
    return sha256_lf_file(p)


def capture_hardware_info() -> dict[str, Any] | None:
    """Capture live GPU/driver/OS/Python telemetry via ``nvidia-smi``; returns ``None`` if no GPU query succeeds."""
    gpu = query_gpu()
    if not gpu.get("ok"):
        return None
    return {
        "gpu_name": str(gpu["name"]),
        "driver_version": str(gpu["driver_version"]),
        "memory_total_mib": float(gpu["memory_total_mib"]),
        "os": platform.platform(),
        "python": platform.python_version(),
    }


def build_export_metadata(
    export_dir: Path,
    *,
    pkg_root: Path | None = None,
    want_hashes: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Build schema-compliant ``ModelCard.export`` metadata from an exported policy directory."""
    pkg = (pkg_root or PKG_ROOT).resolve()
    edir = Path(export_dir).resolve()
    mpath = edir / "policy_export.json"
    if not mpath.is_file():
        raise FileNotFoundError(f"policy_export.json not found in {edir}")
    man = json.loads(mpath.read_text(encoding="utf-8"))
    wpath = edir / man["weights_file"]
    if not wpath.is_file():
        raise FileNotFoundError(f"weights file not found: {wpath}")
    w_sha = sha256_file(wpath)
    if w_sha != man["weights_sha256"]:
        raise StaleHashError(f"weights.npz SHA-256 mismatch in {edir}")
    probe_sha = deterministic_probe_sha256(edir, want_hashes=want_hashes, repo_root=repo_root)

    def _rel(p: Path) -> str:
        try:
            return p.relative_to(pkg).as_posix()
        except ValueError:
            return p.as_posix()

    return {
        "format": str(man["format"]),
        "slot": str(man["slot"]),
        "uri": _rel(mpath),
        "manifest_sha256": sha256_lf_file(mpath),
        "weights_uri": _rel(wpath),
        "weights_sha256": w_sha,
        "weights_bytes": int(wpath.stat().st_size),
        "deterministic_probe_sha256": probe_sha,
    }


# ------------------------------------------------------------------ Registry state (append-only)
def registry_state_path(task: str, pkg_root: Path | None = None) -> Path:
    return models_root(pkg_root) / task / "registry_state.json"


def default_registry_state(task: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "task": task,
        "active": {
            "candidate": None,
            "production": None,
        },
        "sw_orc_default_timing_note": SW_ORC_DEFAULT_TIMING_NOTE,
        "history": [],
    }


def load_registry_state(task: str, pkg_root: Path | None = None) -> dict[str, Any]:
    path = registry_state_path(task, pkg_root)
    if not path.is_file():
        return default_registry_state(task)
    return json.loads(path.read_text(encoding="utf-8"))


def save_registry_state(task: str, state: Mapping[str, Any], pkg_root: Path | None = None) -> Path:
    path = registry_state_path(task, pkg_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(state), indent=2) + "\n", encoding="utf-8")
    return path


def _append_history(
    state: dict[str, Any],
    *,
    action: str,
    model_id: str,
    from_stage: str,
    to_stage: str,
    previous_active: str | None,
    card: ModelCard,
    actor: str,
    reason: str,
) -> dict[str, Any]:
    history: list[dict[str, Any]] = list(state.get("history") or [])
    next_seq = (int(history[-1]["seq"]) + 1) if history else 1
    entry = {
        "seq": next_seq,
        "timestamp": _now_iso(),
        "action": action,
        "model_id": model_id,
        "from_stage": from_stage,
        "to_stage": to_stage,
        "previous_active": previous_active,
        "geometry": card.geometry,
        "plan_rules": card.plan_rules,
        "checkpoint_sha256": card.checkpoint_sha256,
        "actor": actor,
        "reason": reason,
    }
    history.append(entry)
    state["history"] = history
    state["sw_orc_default_timing_note"] = SW_ORC_DEFAULT_TIMING_NOTE
    return entry


# ------------------------------------------------------------------ Validation
def _resolve_pkg_path(rel_or_abs: str, pkg: Path) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (pkg / p)


def validate_model_card(
    model_id: str,
    *,
    want_hashes: Mapping[str, str] | None = None,
    check_hashes_fresh: bool = False,
    verify_weights: bool = False,
    verify_export: bool = True,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Validate a registered model card against ``model_manifest.schema.json``, lineage, and export integrity."""
    pkg = (pkg_root or PKG_ROOT).resolve()
    root = (repo_root or find_repo_root()).resolve()
    cpath = model_dir(model_id, pkg) / "model_card.json"
    if not cpath.is_file():
        raise FileNotFoundError(f"Model card not found for {model_id!r} at {cpath}")

    raw = json.loads(cpath.read_text(encoding="utf-8"))
    errors: list[str] = []
    try:
        validate_model_manifest(raw)
    except SchemaValidationError as exc:
        errors.extend(exc.errors)

    card = ModelCard.from_dict(raw)
    task, gen, ver = parse_model_id(model_id)
    if card.model_id != model_id or card.task != task or card.generation != gen or card.version != ver:
        errors.append(
            f"model_id/task/generation/version mismatch with directory path {model_id!r}: "
            f"{card.model_id!r}, {card.task!r}, gen{card.generation}, {card.version!r}"
        )

    # Condition 1: legacy_pre_schema_v1 null-field provenance audit
    if card.legacy_pre_schema_v1:
        for fname in LEGACY_NULLABLE_PROVENANCE_FIELDS:
            if raw.get(fname) is None:
                reason = card.not_recorded.get(fname, "")
                if not isinstance(reason, str) or not reason.startswith("not_recorded"):
                    errors.append(
                        f"legacy card {model_id!r}: null field {fname!r} must have a "
                        "'not_recorded...' explanation in not_recorded"
                    )
        for fname in card.not_recorded:
            if raw.get(fname) is not None:
                errors.append(
                    f"legacy card {model_id!r}: field {fname!r} is non-null but also listed in not_recorded"
                )
    elif card.not_recorded:
        errors.append(f"non-legacy card {model_id!r}: not_recorded must be empty")

    # Parent lineage check
    if card.parent_model is not None:
        if not card.parent_checkpoint_sha256:
            errors.append(f"{model_id!r}: parent_model={card.parent_model!r} requires parent_checkpoint_sha256")
        else:
            p_cpath = model_dir(card.parent_model, pkg) / "model_card.json"
            if not p_cpath.is_file():
                errors.append(f"{model_id!r}: parent_model {card.parent_model!r} card not found at {p_cpath}")
            else:
                pcard = ModelCard.from_dict(json.loads(p_cpath.read_text(encoding="utf-8")))
                if pcard.checkpoint_sha256 != card.parent_checkpoint_sha256:
                    errors.append(
                        f"{model_id!r}: parent_checkpoint_sha256 mismatch against {card.parent_model!r} "
                        f"({card.parent_checkpoint_sha256[:16]} vs {pcard.checkpoint_sha256[:16]})"
                    )
    elif card.parent_checkpoint_sha256 is not None:
        errors.append(f"{model_id!r}: parent_checkpoint_sha256 set but parent_model is null")

    # Durable archive path hygiene (never temporary worktrees)
    norm_uri = card.weights_uri.replace("\\", "/")
    if "orca/workspaces/" in norm_uri or norm_uri.startswith(".work/"):
        errors.append(f"{model_id!r}: weights_uri points inside a temporary worktree ({card.weights_uri!r})")

    # Twin hash freshness & plan-rules compatibility certificate (MCORE-268)
    target = dict(want_hashes) if want_hashes is not None else current_twin_hashes(root)
    trained_geom = (card.trained_at_hashes or {}).get("geometry")
    trained_rules = (card.trained_at_hashes or {}).get("plan_rules")
    hashes_fresh = card.geometry == target["geometry"] and card.plan_rules == target["plan_rules"]
    if check_hashes_fresh and not hashes_fresh:
        errors.append(
            f"{model_id!r}: stale twin hashes geometry={card.geometry!r}/plan_rules={card.plan_rules!r} "
            f"vs checkout geometry={target['geometry']!r}/plan_rules={target['plan_rules']!r}"
        )
    if trained_rules and card.plan_rules != trained_rules:
        compat = card.plan_rules_compatibility
        if not isinstance(compat, dict):
            errors.append(
                f"{model_id!r}: plan_rules={card.plan_rules!r} differs from trained_at_hashes.plan_rules="
                f"{trained_rules!r} without a verified plan_rules_compatibility certificate"
            )
        else:
            cert_p = _resolve_pkg_path(str(compat.get("certificate_uri", "")), pkg)
            if not cert_p.is_file():
                errors.append(
                    f"{model_id!r}: plan_rules_compatibility certificate not found at {cert_p}"
                )
            elif sha256_lf_file(cert_p) != compat.get("certificate_sha256"):
                errors.append(
                    f"{model_id!r}: plan_rules_compatibility certificate_sha256 mismatch for "
                    f"{compat.get('certificate_uri')}"
                )
            elif (
                compat.get("geometry") != card.geometry
                or (trained_geom and compat.get("geometry") != trained_geom)
                or compat.get("from_plan_rules") != trained_rules
                or compat.get("to_plan_rules") != card.plan_rules
                or compat.get("strict_subset") is not True
            ):
                errors.append(
                    f"{model_id!r}: plan_rules_compatibility metadata does not bridge "
                    f"{trained_rules!r} -> {card.plan_rules!r} on geometry {card.geometry!r}"
                )
            else:
                try:
                    cert_doc = json.loads(cert_p.read_text(encoding="utf-8"))
                    if (
                        cert_doc.get("model_id") != model_id
                        or cert_doc.get("geometry") != card.geometry
                        or cert_doc.get("from_plan_rules") != trained_rules
                        or cert_doc.get("to_plan_rules") != card.plan_rules
                        or cert_doc.get("strict_subset") is not True
                        or cert_doc.get("certified") is not True
                    ):
                        errors.append(
                            f"{model_id!r}: plan_rules_compatibility certificate content invalid or not certified"
                        )
                except (json.JSONDecodeError, TypeError) as exc:
                    errors.append(
                        f"{model_id!r}: plan_rules_compatibility certificate JSON error: {exc}"
                    )

    # Scorecard file hash check
    if card.scorecard_uri:
        sc_p = _resolve_pkg_path(card.scorecard_uri, pkg)
        if not sc_p.is_file():
            errors.append(f"{model_id!r}: scorecard_uri not found at {sc_p}")
        elif card.scorecard_sha256 and sha256_lf_file(sc_p) != card.scorecard_sha256:
            errors.append(f"{model_id!r}: scorecard_sha256 mismatch for {card.scorecard_uri}")

    # Phase 6 scorecard check when present
    if card.phase6_validation is not None:
        p6 = card.phase6_validation
        p6_p = _resolve_pkg_path(p6["scorecard_uri"], pkg)
        if not p6_p.is_file():
            errors.append(f"{model_id!r}: phase6_validation scorecard not found at {p6_p}")
        elif sha256_lf_file(p6_p) != p6["scorecard_sha256"]:
            errors.append(f"{model_id!r}: phase6_validation scorecard_sha256 mismatch for {p6['scorecard_uri']}")
        else:
            try:
                p6_doc = json.loads(p6_p.read_text(encoding="utf-8"))
                if isinstance(p6_doc, dict) and (
                    p6_doc.get("plane_item") == "MCORE-268" or p6_doc.get("schema_version") == 1
                ):
                    validate_phase6_scorecard(p6_doc)
                    if bool(p6_doc.get("verdict", {}).get("passed")) != bool(p6["passed"]):
                        errors.append(
                            f"{model_id!r}: phase6_validation.passed disagrees with scorecard verdict"
                        )
            except (json.JSONDecodeError, SchemaValidationError) as exc:
                errors.append(f"{model_id!r}: phase6_validation scorecard schema check failed: {exc}")

    # Export bundle verification
    export_check: dict[str, Any] | None = None
    if card.export is not None and verify_export:
        exp = card.export
        if card.export_uri and card.export_uri != exp["uri"]:
            errors.append(f"{model_id!r}: export_uri ({card.export_uri!r}) != export.uri ({exp['uri']!r})")
        mpath = _resolve_pkg_path(exp["uri"], pkg)
        wpath = _resolve_pkg_path(exp["weights_uri"], pkg)
        if not mpath.is_file():
            errors.append(f"{model_id!r}: export manifest not found at {mpath}")
        elif not wpath.is_file():
            errors.append(f"{model_id!r}: export weights not found at {wpath}")
        else:
            if sha256_lf_file(mpath) != exp["manifest_sha256"]:
                errors.append(f"{model_id!r}: export.manifest_sha256 mismatch for {exp['uri']}")
            w_size = wpath.stat().st_size
            if w_size != exp["weights_bytes"]:
                errors.append(f"{model_id!r}: export.weights_bytes mismatch ({w_size} vs {exp['weights_bytes']})")
            if w_size > MAX_COMMITTED_EXPORT_BYTES:
                errors.append(f"{model_id!r}: export weights exceed 5 MiB limit ({w_size} bytes)")
            if sha256_file(wpath) != exp["weights_sha256"]:
                errors.append(f"{model_id!r}: export.weights_sha256 mismatch for {exp['weights_uri']}")
            if exp["format"] == "mcore-rl-numpy-mlp-v1":
                exp_hashes = {"geometry": card.geometry, "plan_rules": card.plan_rules}
                try:
                    probe = deterministic_probe_sha256(mpath.parent, want_hashes=exp_hashes, repo_root=root)
                    if probe != exp["deterministic_probe_sha256"]:
                        errors.append(
                            f"{model_id!r}: deterministic_probe_sha256 mismatch "
                            f"({probe[:16]} vs {exp['deterministic_probe_sha256'][:16]})"
                        )
                    ver_res = verify_exported_policy(mpath.parent, want_hashes=exp_hashes, repo_root=root)
                    export_check = {
                        "ok": ver_res["ok"],
                        "slot": ver_res["slot"],
                        "default_timing": ver_res["default_timing"],
                        "deterministic_probe_sha256": probe,
                    }
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{model_id!r}: export verification failed: {exc}")

    # Optional raw checkpoint verification (requires RBPC archive or local .pt)
    weights_status = "skipped"
    if verify_weights:
        try:
            _, wpath = resolve_model(
                model_id,
                want_hashes=target,
                allow_prior_hash=not check_hashes_fresh,
                verify_weights=True,
                pkg_root=pkg,
                repo_root=root,
            )
            weights_status = f"verified:{wpath}"
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{model_id!r}: checkpoint verification failed: {exc}")
            weights_status = "failed"

    return {
        "ok": not errors,
        "model_id": model_id,
        "stage": card.stage,
        "legacy_pre_schema_v1": card.legacy_pre_schema_v1,
        "hashes_fresh": hashes_fresh,
        "weights_status": weights_status,
        "export_check": export_check,
        "errors": errors,
    }


def validate_registry(
    task: str | None = None,
    *,
    verify_weights: bool = False,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Validate every committed model card and every task ``registry_state.json``."""
    pkg = (pkg_root or PKG_ROOT).resolve()
    root = (repo_root or find_repo_root()).resolve()
    cards = list_models(task, pkg_root=pkg)
    card_results: list[dict[str, Any]] = []
    errors: list[str] = []
    by_id: dict[str, ModelCard] = {}

    for card in cards:
        by_id[card.model_id] = card
        res = validate_model_card(
            card.model_id,
            check_hashes_fresh=(card.stage in ("candidate", "production")),
            verify_weights=verify_weights,
            verify_export=True,
            pkg_root=pkg,
            repo_root=root,
        )
        card_results.append(res)
        errors.extend(res["errors"])

    # Validate registry_state.json per task
    tasks = sorted({c.task for c in cards}) if not task else [task]
    state_results: dict[str, Any] = {}
    for tname in tasks:
        spath = registry_state_path(tname, pkg)
        if not spath.is_file():
            state_results[tname] = {"present": False, "ok": True}
            continue
        state = json.loads(spath.read_text(encoding="utf-8"))
        st_errors: list[str] = []
        if state.get("task") != tname:
            st_errors.append(f"registry_state.json task mismatch: {state.get('task')!r} != {tname!r}")
        active = state.get("active") or {}
        for st_name in ("candidate", "production"):
            mid = active.get(st_name)
            if mid is not None:
                if mid not in by_id:
                    st_errors.append(f"registry_state active[{st_name!r}] references unknown model {mid!r}")
                elif by_id[mid].stage != st_name:
                    st_errors.append(
                        f"registry_state active[{st_name!r}]={mid!r} disagrees with card stage {by_id[mid].stage!r}"
                    )
        history = state.get("history") or []
        for idx, rec in enumerate(history, start=1):
            if rec.get("seq") != idx:
                st_errors.append(f"registry_state history[{idx - 1}] seq={rec.get('seq')!r} expected {idx}")
            if rec.get("action") not in ("promote", "rollback", "retire"):
                st_errors.append(f"registry_state history[{idx - 1}] invalid action {rec.get('action')!r}")
        state_results[tname] = {
            "present": True,
            "ok": not st_errors,
            "active": active,
            "history_len": len(history),
            "errors": st_errors,
        }
        errors.extend(st_errors)

    return {
        "ok": not errors,
        "models_checked": len(card_results),
        "cards": card_results,
        "registry_states": state_results,
        "errors": errors,
    }


# ------------------------------------------------------------------ Promotion & Rollback
def promote_model(
    model_id: str,
    target_stage: str,
    *,
    reason: str = "",
    actor: str = "operator",
    verify_weights: bool = False,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Promote or retire a registered model card with strict guardrails and append-only audit history.

    Registry promotion is a metadata state transition only: it never alters
    ``mcore_orc.timing.DEFAULT`` (``"classic"``) or switches what ``SW-ORC`` runs.
    """
    if target_stage not in ("candidate", "production", "retired"):
        raise PromotionError(
            f"Unsupported target stage {target_stage!r}: expected 'candidate', 'production', or 'retired'"
        )
    pkg = (pkg_root or PKG_ROOT).resolve()
    root = (repo_root or find_repo_root()).resolve()
    cpath = model_dir(model_id, pkg) / "model_card.json"
    if not cpath.is_file():
        raise FileNotFoundError(f"Model card not found for {model_id!r} at {cpath}")
    card = ModelCard.from_dict(json.loads(cpath.read_text(encoding="utf-8")))
    from_stage = card.stage

    if target_stage == "retired":
        if from_stage == "production":
            raise PromotionError(
                f"Cannot retire active production model {model_id!r} directly; roll back production first."
            )
        state = load_registry_state(card.task, pkg)
        prev_active = state["active"].get(from_stage) if from_stage in ("candidate", "production") else None
        if from_stage == "candidate" and state["active"].get("candidate") == model_id:
            state["active"]["candidate"] = None
        updated = dataclasses.replace(card, stage="retired")
        save_model_card(updated, pkg)
        entry = _append_history(
            state,
            action="retire",
            model_id=model_id,
            from_stage=from_stage,
            to_stage="retired",
            previous_active=prev_active,
            card=updated,
            actor=actor,
            reason=reason or "Retired model card.",
        )
        save_registry_state(card.task, state, pkg)
        return {"ok": True, "model_id": model_id, "stage": "retired", "history_entry": entry}

    if from_stage == "retired":
        raise PromotionError(f"Model {model_id!r} is retired and cannot be promoted.")
    if target_stage == "candidate" and from_stage != "staging":
        raise PromotionError(f"Promoting to 'candidate' requires stage 'staging' (got {from_stage!r}).")
    if target_stage == "production" and from_stage != "candidate":
        raise PromotionError(
            f"Promoting to 'production' requires stage 'candidate' (got {from_stage!r}); "
            "promote staging -> candidate first."
        )

    # Full manifest, lineage, fresh-hash, and export validation
    val = validate_model_card(
        model_id,
        check_hashes_fresh=True,
        verify_weights=verify_weights,
        verify_export=True,
        pkg_root=pkg,
        repo_root=root,
    )
    if not val["ok"]:
        raise PromotionError(f"Promotion refused for {model_id!r}: " + "; ".join(val["errors"]))

    if not card.gate_results.get("passed"):
        raise PromotionError(f"Promotion refused for {model_id!r}: Phase 4 gate_results.passed is not True.")
    if card.gate_results.get("allow_smoke_bar"):
        raise PromotionError(f"Promotion refused for {model_id!r}: smoke-bar runs cannot be promoted.")

    if target_stage == "production":
        if card.export is None:
            raise PromotionError(
                f"Production promotion refused for {model_id!r}: committed SW-ORC export bundle required."
            )
        p6 = card.phase6_validation
        if p6 is None or not p6.get("passed"):
            raise PromotionError(
                f"Production promotion refused for {model_id!r}: verified Phase 6 validation scorecard "
                "(MCORE-268, phase6_validation.passed == true) is required before production."
            )
        check_hashes(
            p6,
            current_twin_hashes(root),
            what=f"phase6_validation for '{model_id}'",
            hint="Re-run Phase 6 validation at the current checkout hashes.",
            repo_root=root,
        )

    state = load_registry_state(card.task, pkg)
    prev_active = state["active"].get(target_stage)
    if prev_active and prev_active != model_id:
        prev_cpath = model_dir(prev_active, pkg) / "model_card.json"
        if prev_cpath.is_file():
            prev_card = ModelCard.from_dict(json.loads(prev_cpath.read_text(encoding="utf-8")))
            demoted_stage = "staging" if target_stage == "candidate" else "candidate"
            save_model_card(dataclasses.replace(prev_card, stage=demoted_stage), pkg)

    updated = dataclasses.replace(card, stage=target_stage)
    save_model_card(updated, pkg)
    state["active"][target_stage] = model_id
    if target_stage == "production" and state["active"].get("candidate") == model_id:
        state["active"]["candidate"] = None
    entry = _append_history(
        state,
        action="promote",
        model_id=model_id,
        from_stage=from_stage,
        to_stage=target_stage,
        previous_active=prev_active,
        card=updated,
        actor=actor,
        reason=reason or f"Promoted {model_id} from {from_stage} to {target_stage}.",
    )
    save_registry_state(card.task, state, pkg)
    return {
        "ok": True,
        "model_id": model_id,
        "from_stage": from_stage,
        "stage": target_stage,
        "previous_active": prev_active,
        "history_entry": entry,
        "sw_orc_default_timing_note": SW_ORC_DEFAULT_TIMING_NOTE,
    }


def rollback_model(
    task: str,
    stage: str,
    *,
    to_model_id: str | None = None,
    reason: str = "",
    actor: str = "operator",
    verify_weights: bool = False,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Roll back ``candidate`` or ``production`` to a previous model and append an immutable audit entry."""
    if stage not in ("candidate", "production"):
        raise PromotionError(f"Rollback stage must be 'candidate' or 'production', got {stage!r}")
    pkg = (pkg_root or PKG_ROOT).resolve()
    root = (repo_root or find_repo_root()).resolve()
    state = load_registry_state(task, pkg)
    current_id = state["active"].get(stage)
    if current_id is None:
        raise PromotionError(f"No active {stage!r} model for task {task!r} to roll back.")

    target_id = to_model_id
    if target_id is None:
        for rec in reversed(state.get("history") or []):
            if rec.get("to_stage") == stage and rec.get("model_id") == current_id and rec.get("previous_active"):
                target_id = str(rec["previous_active"])
                break
    if target_id is None:
        raise PromotionError(
            f"No previous active {stage!r} model found in history for {current_id!r}; pass --to <model_id> explicitly."
        )
    if target_id == current_id:
        raise PromotionError(f"Target rollback model {target_id!r} is already the active {stage!r} model.")

    # Verify rollback target still passes manifest, fresh-hash, and stage integrity checks
    val = validate_model_card(
        target_id,
        check_hashes_fresh=True,
        verify_weights=verify_weights,
        verify_export=True,
        pkg_root=pkg,
        repo_root=root,
    )
    if not val["ok"]:
        raise PromotionError(f"Rollback target {target_id!r} failed validation: " + "; ".join(val["errors"]))
    target_card = ModelCard.from_dict(
        json.loads((model_dir(target_id, pkg) / "model_card.json").read_text(encoding="utf-8"))
    )
    if target_card.stage == "retired":
        raise PromotionError(f"Cannot roll back to retired model {target_id!r}.")
    if stage == "production" and not (target_card.phase6_validation and target_card.phase6_validation.get("passed")):
        raise PromotionError(f"Cannot roll back production to {target_id!r}: verified phase6_validation required.")

    cur_card = ModelCard.from_dict(
        json.loads((model_dir(current_id, pkg) / "model_card.json").read_text(encoding="utf-8"))
    )
    demoted_stage = "staging" if stage == "candidate" else "candidate"
    save_model_card(dataclasses.replace(cur_card, stage=demoted_stage), pkg)

    restored_from = target_card.stage
    restored_card = dataclasses.replace(target_card, stage=stage)
    save_model_card(restored_card, pkg)
    state["active"][stage] = target_id
    entry = _append_history(
        state,
        action="rollback",
        model_id=target_id,
        from_stage=restored_from,
        to_stage=stage,
        previous_active=current_id,
        card=restored_card,
        actor=actor,
        reason=reason or f"Rolled back {stage} from {current_id} to {target_id}.",
    )
    save_registry_state(task, state, pkg)
    return {
        "ok": True,
        "stage": stage,
        "rolled_back_from": current_id,
        "active_model": target_id,
        "history_entry": entry,
        "sw_orc_default_timing_note": SW_ORC_DEFAULT_TIMING_NOTE,
    }


# ------------------------------------------------------------------ Non-destructive Archiving
def _safe_copy_and_verify(src: Path, dst: Path) -> dict[str, Any]:
    """Copy ``src`` -> ``dst`` with SHA-256 verification; never delete or overwrite a differing SHA-256."""
    src_p = src.resolve()
    if not src_p.is_file():
        raise FileNotFoundError(f"Source file not found for archiving: {src_p}")
    src_sha = sha256_file(src_p)
    dst_p = dst.resolve()
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    if dst_p.exists():
        if not dst_p.is_file():
            raise ArchiveConflictError(f"Archive destination exists and is not a file: {dst_p}")
        dst_sha = sha256_file(dst_p)
        if dst_sha != src_sha:
            raise ArchiveConflictError(
                f"Refusing to overwrite {dst_p}: existing sha256={dst_sha[:16]} "
                f"differs from source {src_p} sha256={src_sha[:16]}."
            )
        return {
            "dst": str(dst_p),
            "bytes": dst_p.stat().st_size,
            "sha256": dst_sha,
            "verified": True,
            "status": "already_archived",
        }
    tmp_dst = dst_p.with_name(dst_p.name + ".tmp")
    if tmp_dst.exists():
        raise ArchiveConflictError(f"Stale temporary archive file exists at {tmp_dst}; inspect manually.")
    shutil.copy2(src_p, tmp_dst)
    got_sha = sha256_file(tmp_dst)
    if got_sha != src_sha:
        raise ArchiveConflictError(
            f"SHA-256 verification failed after copying {src_p} -> {tmp_dst}: "
            f"got {got_sha[:16]} vs expected {src_sha[:16]}"
        )
    os.replace(tmp_dst, dst_p)
    return {
        "dst": str(dst_p),
        "bytes": dst_p.stat().st_size,
        "sha256": got_sha,
        "verified": True,
        "status": "copied",
    }


def archive_model(
    model_id: str,
    *,
    checkpoint_path: Path | None = None,
    run_dir: Path | None = None,
    archive_root: Path | None = None,
    update_card_uri: bool = True,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Copy and SHA-256 verify a model checkpoint (and optional run logs) into the durable archive.

    Never deletes any file and refuses to overwrite any archive destination whose SHA-256 differs.
    """
    pkg = (pkg_root or PKG_ROOT).resolve()
    root = (repo_root or find_repo_root()).resolve()
    arch = (archive_root or artifacts_archive_root()).resolve()
    task, gen, version = parse_model_id(model_id)
    card, resolved_ckpt = resolve_model(
        model_id, allow_prior_hash=True, verify_weights=checkpoint_path is None, pkg_root=pkg, repo_root=root
    )
    src_ckpt = Path(checkpoint_path).resolve() if checkpoint_path is not None else resolved_ckpt
    if src_ckpt is None or not src_ckpt.is_file():
        raise FileNotFoundError(f"No checkpoint found to archive for {model_id!r}")
    ckpt_sha = sha256_file(src_ckpt)
    if ckpt_sha != card.checkpoint_sha256:
        raise StaleHashError(
            f"Checkpoint {src_ckpt} SHA-256 ({ckpt_sha[:16]}) does not match model card ({card.checkpoint_sha256[:16]})"
        )

    rel_ckpt = f"models/{task}/gen{gen}/{version}/{card.checkpoint_name}"
    dst_ckpt = arch / Path(rel_ckpt)
    entries: list[dict[str, Any]] = []
    rec = _safe_copy_and_verify(src_ckpt, dst_ckpt)
    rec["rel"] = rel_ckpt
    entries.append(rec)

    if run_dir is not None:
        rdir = Path(run_dir).resolve()
        run_id = card.run_id or rdir.name
        exp_name = Path(card.experiment_config).stem if card.experiment_config else rdir.parent.name
        for fname in ("manifest.json", "metrics.jsonl", "state.json", "config.resolved.yaml", "events.log"):
            src_f = rdir / fname
            if src_f.is_file():
                rel_f = f"runs/{task}/{exp_name}/{run_id}/{fname}"
                r_rec = _safe_copy_and_verify(src_f, arch / Path(rel_f))
                r_rec["rel"] = rel_f
                entries.append(r_rec)

    # Non-destructively merge into archive_manifest.json (never drops prior entries)
    man_path = arch / "archive_manifest.json"
    if man_path.is_file():
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
        existing = list(manifest.get("files") or [])
    else:
        manifest = {"plane_item": "MCORE-267", "archive_root": str(arch), "files": []}
        existing = []
    by_rel: dict[str, dict[str, Any]] = {str(e["rel"]): dict(e) for e in existing}
    for e in entries:
        prev = by_rel.get(e["rel"])
        if prev is not None and prev.get("sha256") != e["sha256"]:
            raise ArchiveConflictError(
                f"archive_manifest.json conflict for {e['rel']}: existing {prev.get('sha256', '')[:16]} "
                f"vs new {e['sha256'][:16]}"
            )
        by_rel[e["rel"]] = {
            "dst": e["dst"],
            "rel": e["rel"],
            "bytes": e["bytes"],
            "sha256": e["sha256"],
            "verified": True,
        }
    manifest["archived_at"] = _now_iso()
    manifest["archive_root"] = str(arch)
    manifest["files"] = list(by_rel.values())
    man_path.parent.mkdir(parents=True, exist_ok=True)
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if update_card_uri and card.weights_uri != str(dst_ckpt):
        save_model_card(dataclasses.replace(card, weights_uri=str(dst_ckpt)), pkg)

    return {
        "ok": True,
        "model_id": model_id,
        "archive_root": str(arch),
        "archive_manifest": str(man_path),
        "entries": entries,
    }


# ------------------------------------------------------------------ Reproducibility
def _estimate_repro_cost(card: ModelCard, pkg: Path) -> dict[str, Any]:
    cpu_h = 0.0
    ref_summary = pkg / "benchmarks" / "p4_refs_summary_pr2.json"
    if ref_summary.is_file() and card.input_stores:
        try:
            rs = json.loads(ref_summary.read_text(encoding="utf-8"))
            groups = rs.get("groups") or {}
            if "train_s266" in card.input_stores:
                cpu_h += float((groups.get("train:random") or {}).get("cpu_h", 0.0))
            if "near_s1266" in card.input_stores:
                cpu_h += float((groups.get("train:near") or {}).get("cpu_h", 0.0))
            if any(v.get("role") == "heldout" for v in card.input_stores.values()):
                for gk in ("heldout:random", "heldout:recipe", "heldout:stored"):
                    cpu_h += float((groups.get(gk) or {}).get("cpu_h", 0.0))
        except Exception:  # noqa: BLE001
            cpu_h = 0.0
    return {
        "training_gpu_hours": round(float(card.training_gpu_hours), 3),
        "store_planning_cpu_hours": round(cpu_h, 3) if cpu_h > 0 else None,
        "note": (
            "Store planning CPU-h is skipped when reusing archived/registered stores; "
            "each paired split gate adds ~0.8 GPU-h + ~2.0 WSL CPU-h on RBPC."
        ),
    }


def reproduce_model(
    model_id: str,
    *,
    execute: bool = False,
    export_only: bool = False,
    require_checkpoint: bool = False,
    run_id: str | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Verify or rebuild a registered model card from its manifest and check every hash.

    * ``execute=False`` (``--verify-only``, default): CPU-only, CI-safe verification of manifest schema,
      twin/lock/USD/config/scorecard/store/lineage/export hashes, and deterministic export probe.
    * ``execute=True`` (``--execute``): manual RBPC execution only — explicitly refused in CI.
    """
    pkg = (pkg_root or PKG_ROOT).resolve()
    root = (repo_root or find_repo_root()).resolve()

    if execute and (os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS")):
        raise ReproduceError(
            "mcore-rl reproduce --execute is a manual RBPC command and is refused in CI; "
            "use --verify-only in CI."
        )

    cpath = model_dir(model_id, pkg) / "model_card.json"
    if not cpath.is_file():
        raise FileNotFoundError(f"Model card not found for {model_id!r} at {cpath}")
    card = ModelCard.from_dict(json.loads(cpath.read_text(encoding="utf-8")))

    checks: dict[str, Any] = {}
    errors: list[str] = []

    # 1. Schema, lineage, scorecard, and export validation
    val = validate_model_card(
        model_id,
        check_hashes_fresh=(card.stage in ("candidate", "production") or execute),
        verify_weights=require_checkpoint,
        verify_export=True,
        pkg_root=pkg,
        repo_root=root,
    )
    checks["manifest_validation"] = val
    errors.extend(val["errors"])

    # 2. Lockfile hash check
    cur_lock = lock_sha256(pkg)
    if card.lock_sha256 is not None:
        lock_ok = cur_lock == card.lock_sha256
        checks["lock_sha256"] = {"ok": lock_ok, "recorded": card.lock_sha256, "current": cur_lock}
        if not lock_ok:
            errors.append(f"lock_sha256 mismatch: card={card.lock_sha256[:16]} vs checkout={str(cur_lock)[:16]}")
    else:
        checks["lock_sha256"] = {"ok": True, "status": "not_recorded_legacy"}

    # 3. USD manifest hash check
    cur_usd = usd_manifest_sha256(pkg)
    if card.usd_manifest_sha256 is not None:
        usd_ok = cur_usd == card.usd_manifest_sha256
        checks["usd_manifest_sha256"] = {"ok": usd_ok, "recorded": card.usd_manifest_sha256, "current": cur_usd}
        if not usd_ok:
            errors.append(
                f"usd_manifest_sha256 mismatch: card={card.usd_manifest_sha256[:16]} vs checkout={str(cur_usd)[:16]}"
            )
    else:
        checks["usd_manifest_sha256"] = {"ok": True, "status": "not_recorded_legacy"}

    # 4. Experiment YAML validation
    if card.experiment_config:
        exp_p = _resolve_pkg_path(card.experiment_config, pkg)
        if not exp_p.is_file():
            errors.append(f"experiment_config not found: {exp_p}")
            checks["experiment_config"] = {"ok": False, "path": str(exp_p)}
        else:
            try:
                resolved_exp = load_experiment(exp_p, repo_root=root)
                checks["experiment_config"] = {
                    "ok": True,
                    "path": card.experiment_config,
                    "generation": resolved_exp["generation"],
                    "task": resolved_exp["_resolved"]["task_canonical"],
                }
            except Exception as exc:  # noqa: BLE001
                errors.append(f"experiment_config validation failed: {exc}")
                checks["experiment_config"] = {"ok": False, "error": str(exc)}
    else:
        checks["experiment_config"] = {"ok": True, "status": "not_recorded_legacy"}

    # 5. Registered input store manifest content_hash check
    store_checks: dict[str, Any] = {}
    if card.input_stores:
        for sid, smeta in card.input_stores.items():
            s_mpath = store_dir(card.task, sid, pkg) / "manifest.json"
            if not s_mpath.is_file():
                errors.append(f"input store manifest missing: {s_mpath}")
                store_checks[sid] = {"ok": False, "error": "manifest missing"}
                continue
            sm = json.loads(s_mpath.read_text(encoding="utf-8"))
            ch_ok = sm.get("content_hash") == smeta.get("content_hash")
            store_checks[sid] = {
                "ok": ch_ok,
                "role": smeta.get("role"),
                "recorded_content_hash": smeta.get("content_hash"),
                "current_content_hash": sm.get("content_hash"),
            }
            if not ch_ok:
                errors.append(
                    f"input store {sid!r} content_hash mismatch: "
                    f"card={smeta.get('content_hash')} vs manifest={sm.get('content_hash')}"
                )
    checks["input_stores"] = store_checks

    # 6. Checkpoint availability check (optional unless require_checkpoint=True)
    if not require_checkpoint:
        try:
            _, wpath = resolve_model(
                model_id, allow_prior_hash=True, verify_weights=True, pkg_root=pkg, repo_root=root
            )
            checks["checkpoint"] = {"ok": True, "status": "verified_on_host", "path": str(wpath)}
        except FileNotFoundError:
            checks["checkpoint"] = {"ok": True, "status": "not_on_host_skipped"}
        except StaleHashError as exc:
            errors.append(str(exc))
            checks["checkpoint"] = {"ok": False, "error": str(exc)}

    # Build deterministic command plan
    repro_cmds: list[str] = []
    if card.experiment_config:
        seed_flags = ""
        if card.seeds:
            seed_flags = f" --set training.seed={card.seeds['train']} --set gate.seed={card.seeds['gate']}"
        rid = run_id or f"repro_{card.task}_gen{card.generation}_{card.version}"
        repro_cmds.append(
            f"mcore-rl pipeline run {card.experiment_config} --run-id {rid}{seed_flags}"
        )
    if card.export is not None:
        repro_cmds.append(
            f"mcore-rl export --model {card.model_id} --out .work/repro/{card.model_id.replace('/', '_')} --verify"
        )

    result: dict[str, Any] = {
        "ok": not errors,
        "mode": "execute" if execute else "verify-only",
        "model_id": model_id,
        "stage": card.stage,
        "checks": checks,
        "estimated_cost": _estimate_repro_cost(card, pkg),
        "reproduce_commands": repro_cmds,
        "errors": errors,
    }

    if not execute:
        return result

    if errors:
        raise ReproduceError(f"Pre-execution verification failed for {model_id!r}: " + "; ".join(errors))
    if card.stage == "retired":
        raise ReproduceError(f"Cannot execute reproduction of retired model {model_id!r} on current geometry.")

    # Manual RBPC execution mode
    if export_only:
        if card.export is None:
            raise ReproduceError(f"Model {model_id!r} has no export bundle to rebuild.")
        _, ckpt = resolve_model(model_id, verify_weights=True, pkg_root=pkg, repo_root=root)
        if ckpt is None:
            raise ReproduceError(f"Checkpoint for {model_id!r} is not available locally or in archive.")
        tmp_out = root / ".work" / "repro_export" / model_id.replace("/", "_")
        export_checkpoint(
            ckpt, tmp_out, model_id=model_id, slot=card.export["slot"], repo_root=root
        )
        rebuilt_probe = deterministic_probe_sha256(tmp_out, repo_root=root)
        rebuilt_w_sha = sha256_file(tmp_out / "weights.npz")
        probe_match = rebuilt_probe == card.export["deterministic_probe_sha256"]
        result["execution"] = {
            "export_only": True,
            "out_dir": str(tmp_out),
            "rebuilt_weights_sha256": rebuilt_w_sha,
            "rebuilt_probe_sha256": rebuilt_probe,
            "probe_matches_card": probe_match,
        }
        if not probe_match:
            result["ok"] = False
            raise ReproduceError(
                f"Rebuilt export probe mismatch for {model_id!r}: "
                f"{rebuilt_probe[:16]} vs card {card.export['deterministic_probe_sha256'][:16]}"
            )
        return result

    if not card.experiment_config:
        raise ReproduceError(f"Model {model_id!r} has no experiment_config recorded; cannot execute full pipeline.")

    from .pipeline import run_pipeline

    overrides: list[str] = []
    if card.seeds:
        overrides.append(f"training.seed={card.seeds['train']}")
        overrides.append(f"gate.seed={card.seeds['gate']}")
    rid = run_id or f"repro_{card.task}_gen{card.generation}_{card.version}"
    pipe_res = run_pipeline(
        _resolve_pkg_path(card.experiment_config, pkg),
        run_id=rid,
        overrides=overrides,
        pkg_root=pkg,
        repo_root=root,
    )
    result["execution"] = {
        "export_only": False,
        "run_id": pipe_res["run_id"],
        "run_dir": pipe_res["run_dir"],
        "stages": {k: v["status"] for k, v in pipe_res["stages"].items()},
    }
    return result
