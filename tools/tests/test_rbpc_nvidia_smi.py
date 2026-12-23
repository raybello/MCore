"""Fail if any rbpc workflow PowerShell step calls nvidia-smi without --query-gpu.

A bare `nvidia-smi` call prints the full process table (every GPU-using program,
including desktop apps) to the public GitHub Actions log. Only --query-gpu output
is allowed on the self-hosted rbpc runner.

Exceptions (not flagged):
  - nvidia-smi in a comment line (starts with #)
  - variable assignment: $var = "nvidia-smi"  or  $var = 'nvidia-smi'
  - Get-Command nvidia-smi (command-existence check)
  - output fully suppressed: line contains Out-Null or > $null
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_DIR = ROOT / ".github" / "workflows"

_SMI = re.compile(r"nvidia-smi", re.IGNORECASE)
_QUERY_GPU = re.compile(r"--query-gpu", re.IGNORECASE)
_SUPPRESS = re.compile(r"out-null|>\s*\$null", re.IGNORECASE)
_GET_CMD = re.compile(r"get-command", re.IGNORECASE)
_ASSIGNMENT = re.compile(r'\$\w+\s*=\s*["\']nvidia-smi', re.IGNORECASE)
_COMMENT = re.compile(r"^\s*#")
# nvidia-smi inside a string literal (quoted argument to Write-Error etc.)
_IN_QUOTE = re.compile(r"""["'].*nvidia-smi""", re.IGNORECASE)


def _is_ps(shell: str) -> bool:
    return isinstance(shell, str) and shell.lower() in ("powershell", "pwsh")


def _is_rbpc_job(job: dict) -> bool:
    runs_on = job.get("runs-on", [])
    if isinstance(runs_on, str):
        runs_on = [runs_on]
    return any("rbpc" in str(r).lower() for r in (runs_on or []))


def find_violations(workflow_dir: Path = WORKFLOW_DIR) -> list[str]:
    violations: list[str] = []
    for wf_path in sorted(workflow_dir.glob("*.yml")):
        try:
            data = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        wf_shell = ((data.get("defaults") or {}).get("run") or {}).get("shell", "")
        for job_name, job in (data.get("jobs") or {}).items():
            if not isinstance(job, dict) or not _is_rbpc_job(job):
                continue
            job_shell = ((job.get("defaults") or {}).get("run") or {}).get("shell", "")
            for step in (job.get("steps") or []):
                run = step.get("run", "")
                if not run:
                    continue
                shell = step.get("shell") or job_shell or wf_shell
                if not _is_ps(shell):
                    continue
                for lineno, line in enumerate(run.splitlines(), 1):
                    if not _SMI.search(line):
                        continue
                    if _COMMENT.match(line):
                        continue
                    if _ASSIGNMENT.search(line):
                        continue
                    if _GET_CMD.search(line):
                        continue
                    if _IN_QUOTE.search(line):
                        continue
                    if _QUERY_GPU.search(line):
                        continue
                    if _SUPPRESS.search(line):
                        continue
                    violations.append(
                        f"{wf_path.name}  job={job_name}  step={step.get('name', '')!r}"
                        f"  line {lineno}: {line.strip()}"
                    )
    return violations


def test_no_bare_nvidia_smi_in_rbpc_workflows():
    violations = find_violations()
    assert not violations, (
        "Bare nvidia-smi (without --query-gpu) found in rbpc workflow(s) —"
        " use --query-gpu=... to avoid leaking the process table into public logs:\n"
        + "\n".join(violations)
    )
