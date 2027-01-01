"""JSON Schema validation, experiment config resolution, `--set` overrides, and reference doc generation.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Validates experiment YAML files against ``experiment.schema.json`` (Draft 2020-12) using a
zero-dependency validator so validation works identically in ``C:\\venvs\\mcore-isaac``
(which has no ``jsonschema`` package), ``C:\\venvs\\mcore-orc``, and CPU-only CI runners.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import re
from pathlib import Path
from typing import Any

import yaml

SCHEMA_PATH = Path(__file__).resolve().parent / "experiment.schema.json"
MODEL_SCHEMA_PATH = Path(__file__).resolve().parent / "model_manifest.schema.json"
PHASE6_SCHEMA_PATH = Path(__file__).resolve().parent / "phase6_scorecard.schema.json"
DEFAULT_STAGES: tuple[str, ...] = ("doctor", "data", "train", "gate", "publish", "render", "export")


class SchemaValidationError(ValueError):
    """Raised when an experiment config or model manifest violates its JSON Schema."""

    def __init__(self, errors: list[str], *, title: str = "Experiment config validation failed"):
        self.errors = errors
        super().__init__(f"{title}:\n  - " + "\n  - ".join(errors))


def load_schema() -> dict[str, Any]:
    """Load the committed Draft 2020-12 experiment JSON Schema."""
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_model_schema() -> dict[str, Any]:
    """Load the committed Draft 2020-12 model manifest JSON Schema (MCORE-267)."""
    return json.loads(MODEL_SCHEMA_PATH.read_text(encoding="utf-8"))


def load_phase6_schema() -> dict[str, Any]:
    """Load the committed Draft 2020-12 Phase 6 validation scorecard JSON Schema (MCORE-268)."""
    return json.loads(PHASE6_SCHEMA_PATH.read_text(encoding="utf-8"))


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return False


def _validate_node(value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected constant {schema['const']!r}, got {value!r}")
        return

    if "type" in schema:
        allowed = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_matches_type(value, t) for t in allowed):
            errors.append(f"{path}: expected type {'|'.join(allowed)}, got {type(value).__name__} ({value!r})")
            return

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in allowed enum {schema['enum']!r}")
        return

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: string length {len(value)} < minLength {schema['minLength']}")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(f"{path}: value {value!r} does not match pattern {schema['pattern']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: value {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: value {value} > maximum {schema['maximum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append(f"{path}: value {value} <= exclusiveMinimum {schema['exclusiveMinimum']}")

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: list has {len(value)} items < minItems {schema['minItems']}")
        if "items" in schema:
            for idx, item in enumerate(value):
                _validate_node(item, schema["items"], f"{path}[{idx}]", errors)

    if isinstance(value, dict):
        if "maxProperties" in schema and len(value) > schema["maxProperties"]:
            errors.append(f"{path}: object has {len(value)} keys > maxProperties {schema['maxProperties']}")
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            errors.append(f"{path}: object has {len(value)} keys < minProperties {schema['minProperties']}")
        props = schema.get("properties", {})
        for req in schema.get("required", ()):
            if req not in value:
                errors.append(f"{path}: missing required key {req!r}")
        add_props = schema.get("additionalProperties", True)
        if add_props is False:
            unknown = sorted(set(value) - set(props))
            for k in unknown:
                errors.append(f"{path}: unknown key {k!r}")
        for k, v in value.items():
            sub = f"{path}.{k}" if path != "$" else k
            if k in props:
                _validate_node(v, props[k], sub, errors)
            elif isinstance(add_props, dict):
                _validate_node(v, add_props, sub, errors)

    if "if" in schema:
        cond_errors: list[str] = []
        _validate_node(value, schema["if"], path, cond_errors)
        branch = schema.get("then") if not cond_errors else schema.get("else")
        if isinstance(branch, dict):
            _validate_node(value, branch, path, errors)


def validate_schema(doc: Any, schema: dict[str, Any] | None = None) -> None:
    """Validate ``doc`` against ``experiment.schema.json``; raise ``SchemaValidationError`` on error."""
    sch = load_schema() if schema is None else schema
    errors: list[str] = []
    _validate_node(doc, sch, "$", errors)
    if errors:
        raise SchemaValidationError(errors)


def validate_model_manifest(doc: Any, schema: dict[str, Any] | None = None) -> None:
    """Validate ``doc`` against ``model_manifest.schema.json``; raise ``SchemaValidationError`` on error."""
    sch = load_model_schema() if schema is None else schema
    errors: list[str] = []
    _validate_node(doc, sch, "$", errors)
    if errors:
        raise SchemaValidationError(errors, title="Model manifest validation failed")


def validate_phase6_scorecard(doc: Any, schema: dict[str, Any] | None = None) -> None:
    """Validate ``doc`` against ``phase6_scorecard.schema.json``; raise ``SchemaValidationError`` on error."""
    sch = load_phase6_schema() if schema is None else schema
    errors: list[str] = []
    _validate_node(doc, sch, "$", errors)
    if errors:
        raise SchemaValidationError(errors, title="Phase 6 scorecard validation failed")


def _apply_defaults(node: Any, schema: dict[str, Any]) -> Any:
    """Recursively fill JSON Schema ``default`` values into a copy of ``node``."""
    if not isinstance(node, dict):
        return node
    out = copy.deepcopy(node)
    props = schema.get("properties", {})
    for key, sub in props.items():
        if key not in out:
            if "default" in sub:
                val = copy.deepcopy(sub["default"])
                if isinstance(val, dict) and sub.get("properties"):
                    val = _apply_defaults(val, sub)
                out[key] = val
        elif isinstance(out[key], dict) and sub.get("properties"):
            out[key] = _apply_defaults(out[key], sub)
    return out


def parse_override_value(raw: str) -> Any:
    """Parse a CLI ``--set key=value`` RHS using YAML scalar/list rules."""
    return yaml.safe_load(raw)


def apply_overrides(doc: dict[str, Any], overrides: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Apply dotted ``key.subkey=value`` overrides to a copy of ``doc`` and return ``(updated, log)``."""
    out = copy.deepcopy(doc)
    applied: list[dict[str, Any]] = []
    for item in overrides:
        if "=" not in item:
            raise ValueError(f"Invalid --set override {item!r}: expected key=value")
        key_path, raw_val = item.split("=", 1)
        parts = [p.strip() for p in key_path.split(".") if p.strip()]
        if not parts:
            raise ValueError(f"Invalid --set override {item!r}: empty key path")
        val = parse_override_value(raw_val)
        cur = out
        for p in parts[:-1]:
            if p not in cur or cur[p] is None:
                cur[p] = {}
            if not isinstance(cur[p], dict):
                raise ValueError(f"Cannot descend into non-mapping key {p!r} in override {item!r}")
            cur = cur[p]
        cur[parts[-1]] = val
        applied.append({"key": ".".join(parts), "value": val})
    return out, applied


def load_experiment(
    path: Path,
    *,
    overrides: list[str] | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Load, override, validate, and resolve an experiment YAML with task spec defaults."""
    from .registries import get_task

    exp_path = Path(path)
    raw = yaml.safe_load(exp_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise SchemaValidationError([f"{exp_path}: top-level YAML must be a mapping"])
    applied: list[dict[str, Any]] = []
    if overrides:
        raw, applied = apply_overrides(raw, overrides)

    schema = load_schema()
    validate_schema(raw, schema)
    resolved = _apply_defaults(raw, schema)

    # Reject attempting to overwrite classic timing slot
    if resolved["export"]["slot"] == "classic":
        raise SchemaValidationError(["export.slot: 'classic' is built in and cannot be replaced"])

    # Merge task spec (p4_spec generation, PPO, Lagrangian, exit bar) without duplicating constants in YAML
    task_spec = get_task(resolved["task"])
    spec = task_spec.spec_provider(resolved["generation"], repo_root)
    if resolved["training"]["num_envs"] is None:
        resolved["training"]["num_envs"] = int(spec["ppo"]["num_envs"])
    merged_ppo = dict(spec["ppo"])
    merged_ppo.update(resolved["training"].get("ppo") or {})
    merged_ppo["num_envs"] = resolved["training"]["num_envs"]
    merged_ppo["seed"] = resolved["training"]["seed"]

    merged_lag = dict(spec["lagrangian"])
    merged_lag.update(resolved["training"].get("lagrangian") or {})

    if resolved["stages"] is None:
        resolved["stages"] = list(DEFAULT_STAGES)

    resolved["_resolved"] = {
        "experiment_path": str(exp_path),
        "task_canonical": task_spec.name,
        "env_id": task_spec.env_id,
        "generation_spec": dataclasses.asdict(spec["generation"])
        if dataclasses.is_dataclass(spec["generation"])
        else dict(spec["generation"]),
        "exit_bar": dict(spec["exit_bar"]),
        "default_eval_episodes": int(spec["eval_episodes"]),
        "ppo": merged_ppo,
        "lagrangian": merged_lag,
        "overrides": applied,
    }
    return resolved


def _fmt_type(sub: dict[str, Any]) -> str:
    if "const" in sub:
        return f"const `{sub['const']!r}`"
    t = sub.get("type", "any")
    t_str = " | ".join(t) if isinstance(t, list) else str(t)
    if "enum" in sub:
        vals = ", ".join(f"`{v!r}`" for v in sub["enum"])
        return f"{t_str} ({vals})"
    return t_str


def _walk_schema_rows(props: dict[str, Any], required: set[str], prefix: str = "") -> list[tuple[str, str, str, str]]:
    rows: list[tuple[str, str, str, str]] = []
    for k, sub in props.items():
        full = f"{prefix}.{k}" if prefix else k
        req = "**required**" if k in required else f"`{sub.get('default', '—')!r}`" if "default" in sub else "optional"
        desc = sub.get("description", "")
        constraints: list[str] = []
        if "minimum" in sub:
            constraints.append(f">= {sub['minimum']}")
        if "exclusiveMinimum" in sub:
            constraints.append(f"> {sub['exclusiveMinimum']}")
        if "maximum" in sub:
            constraints.append(f"<= {sub['maximum']}")
        if "pattern" in sub:
            constraints.append(f"regex `{sub['pattern']}`")
        if constraints:
            desc = (desc + " (" + ", ".join(constraints) + ")").strip()
        rows.append((f"`{full}`", _fmt_type(sub), req, desc.replace("|", "\\|")))
        if isinstance(sub.get("properties"), dict):
            sub_req = set(sub.get("required") or ())
            rows.extend(_walk_schema_rows(sub["properties"], sub_req, full))
    return rows


def render_schema_markdown(schema: dict[str, Any] | None = None) -> str:
    """Render the Experiment Config Reference Markdown directly from ``experiment.schema.json``."""
    sch = load_schema() if schema is None else schema
    rows = _walk_schema_rows(sch.get("properties", {}), set(sch.get("required") or ()))
    lines = [
        "---",
        "title: Experiment config reference",
        "description: Schema-validated YAML keys and --set overrides for mcore-rl experiments.",
        "---",
        "",
        "# Experiment config reference",
        "",
        "<!-- Generated from mcore_isaac_rl/framework/experiment.schema.json via `mcore-rl docs generate`. -->",
        "",
        "Define every training, gating, and parameter-sweep run in a single YAML file under",
        "`isaac-rl/experiments/<task>/<name>.yaml`, validated against",
        "`mcore_isaac_rl/framework/experiment.schema.json` (JSON Schema Draft 2020-12).",
        "",
        "## Before you start",
        "",
        "Generation physics, domain randomisation ranges, PPO defaults, and exit bars are read from",
        "`mcore_isaac_rl.p4_spec` at load time and never copy-pasted into YAML. Any key can be overridden",
        "from the command line with `--set key.subkey=value` and is recorded verbatim in `config.resolved.yaml`.",
        "",
        "## Schema keys",
        "",
        "| Key | Type | Default / Req | Description |",
        "|---|---|---|---|",
    ]
    for k, t, req, desc in rows:
        lines.append(f"| {k} | {t} | {req} | {desc} |")
    lines.extend([
        "",
        "## Minimal example (`experiments/arm_transit/smoke.yaml`)",
        "",
        "```yaml",
        "schema_version: 1",
        "name: smoke",
        "task: arm_transit",
        "generation: 0",
        "training:",
        "  iterations: 5",
        "  chunk_size: 5",
        "  num_envs: 64",
        "  seed: 266",
        "gate:",
        "  mode: native",
        "  episodes: 16",
        "  allow_smoke_bar: true",
        "```",
        "",
        "Continue to [CLI reference](cli-reference.md).",
        "",
    ])
    return "\n".join(lines)


def render_model_schema_markdown(schema: dict[str, Any] | None = None) -> str:
    """Render the Model Manifest Reference Markdown directly from ``model_manifest.schema.json``."""
    sch = load_model_schema() if schema is None else schema
    rows = _walk_schema_rows(sch.get("properties", {}), set(sch.get("required") or ()))
    lines = [
        "---",
        "title: Model manifest reference",
        "description: Immutable Draft 2020-12 JSON Schema for registered model cards (model_manifest.schema.json).",
        "---",
        "",
        "# Model manifest reference",
        "",
        "<!-- Generated from mcore_isaac_rl/framework/model_manifest.schema.json via `mcore-rl docs generate`. -->",
        "",
        "Every registered model card under `isaac-rl/models/<task>/gen<N>/<version>/model_card.json` is validated in",
        "CI against `mcore_isaac_rl/framework/model_manifest.schema.json` (JSON Schema Draft 2020-12).",
        "",
        "## Before you start",
        "",
        "New cards (`schema_version: 1`, `legacy_pre_schema_v1: false`) must record complete provenance with zero",
        "`null` provenance fields and an empty `not_recorded` map. Pre-Phase-5 historical cards set",
        "`legacy_pre_schema_v1: true` and must document every unrecorded provenance field in `not_recorded` with a",
        "`not_recorded:` reason rather than reconstructing or guessing values.",
        "",
        "!!! warning \"Registry stage does not change SW-ORC default timing\"",
        "    Promoting a model to `candidate` or `production` updates only registry metadata (`model_card.json` and",
        "    the append-only `registry_state.json`). It never modifies `mcore_orc.timing.DEFAULT` (`\"classic\"`) or",
        "    switches what the cell runs.",
        "",
        "## Schema keys",
        "",
        "| Key | Type | Default / Req | Description |",
        "|---|---|---|---|",
    ]
    for k, t, req, desc in rows:
        lines.append(f"| {k} | {t} | {req} | {desc} |")
    lines.extend([
        "",
        "Continue to [Models and publishing](models-and-publishing.md).",
        "",
    ])
    return "\n".join(lines)
