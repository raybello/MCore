#!/usr/bin/env python3
"""Unit lifecycle CLI.

  python3 tools/unit.py status               table of every unit, its stage and Plane item
  python3 tools/unit.py show PRS-FST         one unit's stage and gate states
  python3 tools/unit.py advance PRS-FST      pass-checked move to the next stage (copies that stage's templates)

`advance` refuses unless the current stage's GATE.md is passed and gate_check finds no violations
for the unit. After advancing, move the Plane item to the new state (plan.md 12.3).
"""
from __future__ import annotations

import sys

import yaml

from gate_check import check_unit
from mcore import ROOT, STAGE_DIR, STAGES, STAGE_NAMES, TEMPLATES, Report, humans, load_yaml, read_gate, staged_units

WORK_DIRS = {
    "design": ["cad", "calcs"],
    "build": ["print", "mill", "sendcutsend", "jlcpcb", "cots", "orders", "src", "build-log"],
    "verification": ["results"],
}
PLANE_STATE = {s[0]: s[2] for s in STAGES}


def find(uid: str) -> dict:
    for unit in staged_units():
        if unit["id"] == uid:
            return unit
    sys.exit(f"unknown unit {uid}")


def cmd_status() -> int:
    print(f"{'UNIT':9} {'PLANE':9} {'STAGE':13} {'GATE':4} PATH")
    for unit in staged_units():
        meta = load_yaml(ROOT / unit["path"] / "unit.yaml") or {}
        print(f"{unit['id']:9} {unit['plane']:9} {meta.get('stage', '?'):13} {unit['gate']:4} {unit['path']}")
    return 0


def cmd_show(uid: str) -> int:
    unit = find(uid)
    udir = ROOT / unit["path"]
    meta = load_yaml(udir / "unit.yaml")
    print(yaml.safe_dump(meta, sort_keys=False))
    for stage, folder, _s, owner in STAGES:
        gate = read_gate(udir / folder / "GATE.md")
        print(f"  {folder:16} {gate.get('status', '-'):7} by {gate.get('approved_by') or '-':20} ({owner} gate)")
    return 0


def cmd_advance(uid: str) -> int:
    unit = find(uid)
    udir = ROOT / unit["path"]
    meta_path = udir / "unit.yaml"
    meta = load_yaml(meta_path)
    stage = meta["stage"]
    if stage == "released":
        sys.exit(f"{uid} is already released")
    if read_gate(udir / STAGE_DIR[stage] / "GATE.md").get("status") != "passed":
        sys.exit(f"{uid}: {STAGE_DIR[stage]}/GATE.md is not passed")
    rep = Report()
    check_unit(unit, rep, humans())
    if rep.errors:
        print("\n".join(f"FAIL  {e}" for e in rep.errors))
        sys.exit(f"{uid}: fix violations before advancing")
    nxt = STAGE_NAMES[STAGE_NAMES.index(stage) + 1]
    folder = udir / STAGE_DIR[nxt]
    for src in (TEMPLATES / STAGE_DIR[nxt]).iterdir():
        if src.name == "README.md":
            continue
        dst = folder / src.name
        if not dst.exists():
            text = src.read_text(encoding="utf-8")
            for key in ("id", "name", "plane"):
                text = text.replace("{" + key + "}", str(unit[key]))
            dst.write_text(text, encoding="utf-8")
    for sub in WORK_DIRS.get(nxt, []):
        (folder / sub).mkdir(parents=True, exist_ok=True)
        (folder / sub / ".gitkeep").touch()
    meta["stage"] = nxt
    meta_path.write_text(yaml.safe_dump(meta, sort_keys=False), encoding="utf-8")
    print(f"{uid}: {stage} -> {nxt}. Now set Plane {unit['plane']} to state '{PLANE_STATE[nxt]}'.")
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "status":
        return cmd_status()
    if argv[0] == "show" and len(argv) == 2:
        return cmd_show(argv[1])
    if argv[0] == "advance" and len(argv) == 2:
        return cmd_advance(argv[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
