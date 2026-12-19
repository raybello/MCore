"""Shared definitions for MCore repo tooling (scaffold, gate_check, unit CLI)."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = ROOT / "00-program"
TEMPLATES = ROOT / "templates" / "unit"

# (stage name in unit.yaml, folder, plane state, who may pass the gate)
STAGES = [
    ("requirements", "01-requirements", "Requirements", "agent"),
    ("design", "02-design", "Design", "agent"),
    ("review", "03-review", "Design Review", "human"),
    ("build", "04-build", "Build", "agent"),
    ("verification", "05-verification", "Verification", "agent"),
    ("released", "06-release", "Released", "human"),
]
STAGE_NAMES = [s[0] for s in STAGES]
STAGE_DIR = {s[0]: s[1] for s in STAGES}
STAGE_GATE_OWNER = {s[0]: s[3] for s in STAGES}

# Files that may exist in a stage folder before the unit reaches that stage.
SKELETON_FILES = {"README.md", "GATE.md", ".gitkeep"}

BOM_COLUMNS = [
    "part_id", "name", "qty", "fab_route", "material",
    "size_x_mm", "size_y_mm", "size_z_mm",
    "supplier", "part_number", "unit_cost_usd", "lead_time_days", "notes",
]

FRONT_MATTER = re.compile(r"^---\n(.*?)\n---\n", re.S)


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def registry() -> dict:
    return load_yaml(PROGRAM / "units.yaml")


def humans() -> set[str]:
    data = load_yaml(PROGRAM / "people.yaml")
    return {h["id"] for h in data.get("humans", [])} | {h.get("github") for h in data.get("humans", []) if h.get("github")}


def fab_routes() -> dict:
    return load_yaml(PROGRAM / "fab-routes.yaml")["routes"]


def staged_units() -> list[dict]:
    return [u for u in registry()["units"] if u["kind"] != "program"]


def read_gate(path: Path) -> dict:
    if not path.exists():
        return {}
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        return {}
    return yaml.safe_load(match.group(1)) or {}


def req_ids(unit_id: str, text: str) -> list[str]:
    return sorted(set(re.findall(rf"\b{re.escape(unit_id)}-R\d{{2,}}\b", text)))


def read_bom(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def err(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")
