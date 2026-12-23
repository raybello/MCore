"""Fail if any generator script called in isaac-rl-visuals.yml is missing a required argument.

Parses the workflow YAML to extract Python script invocations in the rbpc runner
job, then uses the ast module to find add_argument(..., required=True) calls in
each script. Flags any script whose required arguments are absent from the workflow call.

This is a static analysis test: it does not run the scripts (Isaac Sim is not
available in CI). It prevents the class of error where a script adds a required
argument and the workflow is not updated to pass it.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "isaac-rl-visuals.yml"
RL_DIR = (
    ROOT
    / "platform"
    / "software"
    / "units"
    / "orchestrator"
    / "04-build"
    / "src"
    / "isaac-rl"
)

# Match: & $env:PY scripts/foo.py [--arg val ...]
# or: & $env:ORC_PY scripts/foo.py [--arg val ...]
_CALL = re.compile(
    r"""
    &\s+\$env:\w+\s+         # & $env:VAR
    scripts/                  # scripts/ prefix
    (?P<script>[^\s;]+\.py)   # script name
    (?P<args>[^;]*)           # arguments (up to ; or end of line)
    """,
    re.VERBOSE,
)


def _extract_script_calls(workflow_path: Path) -> list[tuple[str, list[str]]]:
    """Return [(script_relpath, [args...]), ...] for each generator call in the workflow."""
    data = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
    calls: list[tuple[str, list[str]]] = []
    for job in (data.get("jobs") or {}).values():
        for step in (job.get("steps") or []):
            run = step.get("run", "")
            for m in _CALL.finditer(run):
                args = m.group("args").strip().split()
                calls.append((m.group("script"), args))
    return calls


def _required_args(script_path: Path) -> list[str]:
    """Return required --argument names from a script's argparse add_argument calls.

    Uses ast.walk to inspect each Call node individually, so a required=True on
    one add_argument call cannot be confused with the name from an earlier call.
    """
    if not script_path.exists():
        return []
    try:
        tree = ast.parse(script_path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []

    required: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        is_add_argument = (
            (isinstance(func, ast.Name) and func.id == "add_argument")
            or (isinstance(func, ast.Attribute) and func.attr == "add_argument")
        )
        if not is_add_argument:
            continue
        has_required = any(
            kw.arg == "required"
            and isinstance(kw.value, ast.Constant)
            and kw.value.value is True
            for kw in node.keywords
        )
        if not has_required:
            continue
        if (
            node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            required.append(node.args[0].value)
    return required


def test_required_arg_not_first_add_argument(tmp_path):
    """Required arg that is NOT the first add_argument call must be found correctly.

    The old regex approach (.*? with DOTALL) would match from the first
    add_argument name all the way to a required=True on a later call, returning
    the wrong argument name.
    """
    script = tmp_path / "dummy.py"
    script.write_text(
        "import argparse\n"
        "ap = argparse.ArgumentParser()\n"
        "ap.add_argument('--optional', default='x')\n"
        "ap.add_argument('--needed', required=True)\n",
        encoding="utf-8",
    )
    result = _required_args(script)
    assert result == ["--needed"], f"expected ['--needed'], got {result}"


def test_generator_calls_include_required_args():
    if not WORKFLOW_PATH.exists():
        sys.exit(f"Workflow not found: {WORKFLOW_PATH}")

    calls = _extract_script_calls(WORKFLOW_PATH)
    violations: list[str] = []

    for script_rel, call_args in calls:
        script_path = RL_DIR / script_rel
        required = _required_args(script_path)
        for req in required:
            if req not in call_args:
                violations.append(
                    f"isaac-rl-visuals.yml calls {script_rel} without required arg {req!r}"
                    f" (call args: {call_args})"
                )

    assert not violations, (
        "Generator script calls are missing required arguments:\n"
        + "\n".join(violations)
    )
