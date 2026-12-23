"""Fail if any generator script called in isaac-rl-visuals.yml is missing a required argument.

Parses the workflow YAML to extract Python script invocations in the rbpc runner
job, then scans each script's source for `add_argument(..., required=True)` calls.
Flags any script whose required arguments are absent from the workflow call.

This is a static analysis test: it does not run the scripts (Isaac Sim is not
available in CI). It prevents the class of error where a script adds a required
argument and the workflow is not updated to pass it.
"""
from __future__ import annotations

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

# Match: add_argument("--foo", ..., required=True)
_REQUIRED_ARG = re.compile(
    r"""add_argument\(\s*
    ['"](--[\w-]+)['"]          # argument name
    .*?                         # any params in between
    required\s*=\s*True         # required=True
    """,
    re.VERBOSE | re.DOTALL,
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
    """Return the list of required --argument names from a script's argparse calls."""
    if not script_path.exists():
        return []
    src = script_path.read_text(encoding="utf-8")
    return _REQUIRED_ARG.findall(src)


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
