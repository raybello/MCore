"""Config-driven RL training framework for MCore (`mcore-rl`).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Provides:
- Twin geometry & plan-rules hash stamping and strict stale-artifact refusal (`hashes`).
- Draft 2020-12 JSON Schema validation and experiment resolution (`schema`).
- Task, content-addressed data store, and model registries (`registries`).
- RBPC process hygiene, GPU lock, runner-idle guard, and single-twin WSL bridge (`runtime`).
- Environment diagnostics (`doctor`).
- Resumable stage-graph pipeline (`pipeline`) and declarative sweeps (`study`).
- Pure-NumPy export into `mcore_orc.timing` (`POLICY_SLOT = "rl-policy"`) (`export`).
"""
from __future__ import annotations

from .hashes import StaleHashError, check_hashes, current_twin_hashes
from .lifecycle import (
    ArchiveConflictError,
    PromotionError,
    ReproduceError,
    archive_model,
    promote_model,
    reproduce_model,
    rollback_model,
    validate_model_card,
    validate_registry,
)
from .registries import ModelCard, StoreManifest, TaskSpec, get_task, list_tasks, register_task
from .schema import SchemaValidationError, load_experiment, load_model_schema, validate_model_manifest

__all__ = [
    "ArchiveConflictError",
    "ModelCard",
    "PromotionError",
    "ReproduceError",
    "SchemaValidationError",
    "StaleHashError",
    "StoreManifest",
    "TaskSpec",
    "archive_model",
    "check_hashes",
    "current_twin_hashes",
    "get_task",
    "list_tasks",
    "load_experiment",
    "load_model_schema",
    "promote_model",
    "register_task",
    "reproduce_model",
    "rollback_model",
    "validate_model_card",
    "validate_model_manifest",
    "validate_registry",
]
