#!/usr/bin/env python3
"""Fail if any shell:powershell run block in .github/workflows/ contains non-ASCII characters.

PowerShell 5.1 on Windows reads runner-generated .ps1 files without a BOM as ANSI.
Non-ASCII characters (em dashes, curly quotes, etc.) become garbled bytes that break
string parsing and cause errors such as "An empty pipe element is not allowed".
Use plain ASCII in every shell:powershell run block.
"""
import sys
import yaml
from pathlib import Path


def find_ps_runs(workflow_dir: Path):
    """Yield (path, job_name, step_name, run_text) for every shell:powershell step."""
    for wf_path in sorted(workflow_dir.glob("*.yml")):
        try:
            data = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"WARN: could not parse {wf_path.name}: {exc}", file=sys.stderr)
            continue
        if not isinstance(data, dict):
            continue
        for job_name, job in (data.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                shell = step.get("shell", "")
                run = step.get("run", "")
                if isinstance(shell, str) and "powershell" in shell.lower() and run:
                    yield wf_path, job_name, step.get("name", "(unnamed)"), run


def main():
    workflow_dir = Path(__file__).parent.parent / "workflows"
    violations = []
    for wf_path, job, step, run in find_ps_runs(workflow_dir):
        for lineno, line in enumerate(run.splitlines(), 1):
            bad = [(i, c) for i, c in enumerate(line) if ord(c) > 127]
            if bad:
                chars = ", ".join(f"U+{ord(c):04X} '{c}'" for _, c in bad)
                violations.append(
                    f"  {wf_path.name}  job={job}  step={step!r}  line {lineno}: {chars}"
                )
    if violations:
        print("ERROR: non-ASCII characters in shell:powershell run blocks.")
        print("PowerShell 5.1 reads runner scripts as ANSI without a BOM;")
        print("non-ASCII characters break parsing. Use ASCII only.")
        print()
        for v in violations:
            print(v)
        sys.exit(1)
    checked = sum(1 for _ in find_ps_runs(workflow_dir))
    print(f"OK: no non-ASCII characters in {checked} shell:powershell run block(s) under {workflow_dir}")


if __name__ == "__main__":
    main()
