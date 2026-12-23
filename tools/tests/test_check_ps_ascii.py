"""Tests for .github/scripts/check_ps_ascii.py shell-resolution logic.

Three fixture workflows each contain an em dash (U+2014) in a PowerShell run block
set via a different level:
  - step-level    shell: powershell
  - job default   defaults.run.shell: powershell
  - workflow default  defaults.run.shell: powershell

All three must be caught. A clean workflow (ASCII only) must produce no violations.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".github" / "scripts"


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_ps_ascii", SCRIPTS / "check_ps_ascii.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


mod = _load()
check_dir = mod.check_dir

# Fixture workflow bodies (YAML text).  The em dash U+2014 is the character
# that caused the real failure; it must appear in the run block.

_STEP_SHELL = """\
name: step-shell-fixture
on: workflow_dispatch
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: bad step
        shell: powershell
        run: |
          Write-Host "result — done"
"""

_JOB_DEFAULT = """\
name: job-default-fixture
on: workflow_dispatch
jobs:
  test:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: powershell
    steps:
      - name: bad step
        run: |
          Write-Host "result — done"
"""

_WF_DEFAULT = """\
name: wf-default-fixture
on: workflow_dispatch
defaults:
  run:
    shell: powershell
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: bad step
        run: |
          Write-Host "result — done"
"""

_CLEAN = """\
name: clean-fixture
on: workflow_dispatch
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: good step
        shell: powershell
        run: |
          Write-Host "result - done"
"""


@pytest.fixture()
def fixture_dir(tmp_path):
    return tmp_path


def _write(directory: Path, name: str, content: str) -> Path:
    p = directory / name
    p.write_text(content, encoding="utf-8")
    return p


def test_step_level_shell_caught(fixture_dir):
    _write(fixture_dir, "step_shell.yml", _STEP_SHELL)
    violations = check_dir(fixture_dir)
    assert violations, "expected a violation for step-level shell: powershell with em dash"
    assert any("step_shell.yml" in v for v in violations)


def test_job_default_shell_caught(fixture_dir):
    _write(fixture_dir, "job_default.yml", _JOB_DEFAULT)
    violations = check_dir(fixture_dir)
    assert violations, "expected a violation for job defaults.run.shell: powershell with em dash"
    assert any("job_default.yml" in v for v in violations)


def test_workflow_default_shell_caught(fixture_dir):
    _write(fixture_dir, "wf_default.yml", _WF_DEFAULT)
    violations = check_dir(fixture_dir)
    assert violations, "expected a violation for workflow defaults.run.shell: powershell with em dash"
    assert any("wf_default.yml" in v for v in violations)


def test_clean_workflow_passes(fixture_dir):
    _write(fixture_dir, "clean.yml", _CLEAN)
    violations = check_dir(fixture_dir)
    assert not violations, f"expected no violations for ASCII-only workflow, got: {violations}"


def test_all_three_caught_together(fixture_dir):
    _write(fixture_dir, "step_shell.yml", _STEP_SHELL)
    _write(fixture_dir, "job_default.yml", _JOB_DEFAULT)
    _write(fixture_dir, "wf_default.yml", _WF_DEFAULT)
    violations = check_dir(fixture_dir)
    names = {v.split()[0].strip() for v in violations}
    assert "step_shell.yml" in names, "step-level shell not caught"
    assert "job_default.yml" in names, "job-default shell not caught"
    assert "wf_default.yml" in names, "workflow-default shell not caught"
