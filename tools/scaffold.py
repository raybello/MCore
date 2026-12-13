#!/usr/bin/env python3
"""Create (idempotently) every unit folder listed in 00-program/units.yaml.

* unit.yaml, README.md, and every stage folder with README.md + open GATE.md
* 01-requirements/requirements.md seeded from the unit's block in plan.md
Existing files are never overwritten. Run: python3 tools/scaffold.py
"""
from __future__ import annotations

import re
import sys

import yaml

from mcore import ROOT, STAGES, TEMPLATES, staged_units

PLAN = ROOT / "plan.md"


def fill(text: str, unit: dict, **extra: str) -> str:
    values = {**unit, **extra}
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m.group(1), m.group(0))), text)


def write_new(path, text: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return True


def plan_block(uid: str) -> str | None:
    match = re.search(rf"<!-- unit:{re.escape(uid)} -->\n(.*?)<!-- /unit:{re.escape(uid)} -->", PLAN.read_text(), re.S)
    return match.group(1).strip() if match else None


def scaffold(unit: dict) -> int:
    udir = ROOT / unit["path"]
    made = 0
    meta = {
        "id": unit["id"], "name": unit["name"], "plane": unit["plane"], "kind": unit["kind"],
        "gate": unit["gate"], "stage": "requirements", "owner": None, "depends_on": [],
        "fab_routes": [],
    }
    made += write_new(udir / "unit.yaml", yaml.safe_dump(meta, sort_keys=False))
    made += write_new(udir / "README.md", fill(
        "# {id} · {name}\n\n"
        "| | |\n|---|---|\n| Plane | [{plane}] |\n| Release by gate | {gate} |\n| Kind | {kind} |\n\n"
        "Current stage: see `unit.yaml`. Lifecycle and rules: plan.md section 12.2 and AGENTS.md.\n"
        "Work only in the folder of the current stage; later stage folders stay empty until "
        "`python3 tools/unit.py advance {id}`.\n", unit))
    gate_tmpl = (TEMPLATES / "GATE.md").read_text()
    for stage, folder, _state, _owner in STAGES:
        made += write_new(udir / folder / "README.md", (TEMPLATES / folder / "README.md").read_text())
        made += write_new(udir / folder / "GATE.md", fill(gate_tmpl, unit, stage=stage, stage_dir=folder))
    block = plan_block(unit["id"])
    if block is None:
        print(f"WARN {unit['id']}: no <!-- unit:{unit['id']} --> block in plan.md", file=sys.stderr)
        block = f"| ID | Requirement | Target | Ver. |\n|---|---|---|---|\n"
    req = (f"# {unit['id']} · {unit['name']} — Requirements\n\n"
           f"Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.\n\n"
           f"{block}\n\n## Dependencies\n\n## Open questions\n")
    made += write_new(udir / "01-requirements" / "requirements.md", req)
    return made


def main() -> int:
    total = 0
    for unit in staged_units():
        total += scaffold(unit)
    print(f"scaffold: {len(staged_units())} units, {total} files created")
    return 0


if __name__ == "__main__":
    sys.exit(main())
