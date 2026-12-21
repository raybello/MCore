#!/usr/bin/env python3
"""Enforce the MCore unit lifecycle (plan.md section 12.2).

Run from anywhere:  python3 tools/gate_check.py [UNIT_ID ...]
Exit code 0 = all rules pass, 1 = violations. Used by .githooks/pre-commit and CI.
"""
from __future__ import annotations

import sys
from pathlib import Path

from mcore import (
    BOM_COLUMNS, ROOT, SKELETON_FILES, STAGE_DIR, STAGE_GATE_OWNER, STAGE_NAMES,
    Report, fab_routes, humans, load_yaml, read_bom, read_gate, registry, req_ids, staged_units,
)


def stage_files(folder: Path) -> list[Path]:
    return [p for p in folder.rglob("*") if p.is_file()]


def check_requirements(uid: str, udir: Path, rep: Report) -> list[str]:
    path = udir / "01-requirements" / "requirements.md"
    if not path.exists():
        rep.err(uid, "01-requirements/requirements.md missing")
        return []
    text = path.read_text(encoding="utf-8")
    ids = req_ids(uid, text)
    if not ids:
        rep.err(uid, f"no requirement IDs of the form {uid}-Rnn in requirements.md")
    for line in text.splitlines():
        if line.startswith(f"| {uid}-R"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 4 or not cells[-1] or not set(cells[-1].replace(",", "").replace(" ", "")) <= set("TAID"):
                rep.err(uid, f"requirement row lacks a verification method (T/A/I/D): {cells[0]}")
    return ids


def check_design(uid: str, kind: str, udir: Path, ids: list[str], rep: Report) -> None:
    ddir = udir / "02-design"
    design = ddir / "design.md"
    if not design.exists():
        rep.err(uid, "02-design/design.md missing")
    else:
        missing = [i for i in ids if i not in design.read_text(encoding="utf-8")]
        if missing:
            rep.err(uid, f"design.md does not address: {', '.join(missing)}")
    bom = ddir / "bom.csv"
    if not bom.exists():
        if kind in ("hardware", "electronics"):
            rep.err(uid, "02-design/bom.csv missing")
        return
    cols, rows = read_bom(bom)
    if cols != BOM_COLUMNS:
        rep.err(uid, f"bom.csv columns must be exactly: {','.join(BOM_COLUMNS)}")
        return
    routes = fab_routes()
    for row in rows:
        where = f"{uid} bom {row.get('part_id')}"
        route = row["fab_route"].strip()
        if route not in routes:
            rep.err(where, f"fab_route '{route}' not in 00-program/fab-routes.yaml")
            continue
        env = routes[route].get("envelope_mm")
        if env:
            try:
                size = sorted(float(row[k]) for k in ("size_x_mm", "size_y_mm", "size_z_mm"))
            except ValueError:
                rep.err(where, f"route {route} needs numeric size_x/y/z_mm")
                continue
            if any(s > e for s, e in zip(size, sorted(env))):
                rep.err(where, f"size {size} exceeds {route} envelope {env}")


def check_review(uid: str, udir: Path, rep: Report) -> None:
    if not (udir / "03-review" / "review.md").exists():
        rep.err(uid, "03-review/review.md missing")


def check_build(uid: str, udir: Path, rep: Report) -> None:
    if not (udir / "04-build" / "build-log.md").exists():
        rep.err(uid, "04-build/build-log.md missing")


def check_verification(uid: str, udir: Path, ids: list[str], rep: Report) -> None:
    vdir = udir / "05-verification"
    plan = vdir / "test-plan.md"
    if not plan.exists():
        rep.err(uid, "05-verification/test-plan.md missing")
        return
    missing = [i for i in ids if i not in plan.read_text(encoding="utf-8")]
    if missing:
        rep.err(uid, f"test-plan.md does not trace: {', '.join(missing)}")
    results = vdir / "results"
    if not results.exists() or not any(p.is_file() and p.name != ".gitkeep" for p in results.rglob("*")):
        rep.err(uid, "05-verification/results/ has no result files")


def check_release(uid: str, udir: Path, rep: Report) -> None:
    rel = udir / "06-release" / "RELEASED.md"
    if not rel.exists() or "version:" not in rel.read_text(encoding="utf-8"):
        rep.err(uid, "06-release/RELEASED.md missing or lacks 'version:'")


def check_gate_passed(uid: str, stage: str, udir: Path, rep: Report, people: set[str]) -> None:
    gate = read_gate(udir / STAGE_DIR[stage] / "GATE.md")
    where = f"{uid} gate {STAGE_DIR[stage]}"
    if gate.get("status") != "passed":
        rep.err(where, "must be status: passed before the unit leaves this stage")
        return
    approver = str(gate.get("approved_by") or "")
    if not approver or not gate.get("date") or not gate.get("evidence"):
        rep.err(where, "passed gate needs approved_by, date and evidence")
    if STAGE_GATE_OWNER[stage] == "human" and approver not in people:
        rep.err(where, f"human-only gate approved by '{approver}' (not in 00-program/people.yaml)")


def check_unit(unit: dict, rep: Report, people: set[str]) -> None:
    uid, udir = unit["id"], ROOT / unit["path"]
    if not udir.exists():
        rep.err(uid, f"folder {unit['path']} missing (run tools/scaffold.py)")
        return
    meta_path = udir / "unit.yaml"
    if not meta_path.exists():
        rep.err(uid, "unit.yaml missing")
        return
    meta = load_yaml(meta_path) or {}
    for key in ("id", "plane"):
        if meta.get(key) != unit[key]:
            rep.err(uid, f"unit.yaml {key}={meta.get(key)!r} does not match registry {unit[key]!r}")
    stage = meta.get("stage")
    if stage not in STAGE_NAMES:
        rep.err(uid, f"unknown stage {stage!r}; must be one of {STAGE_NAMES}")
        return
    cur = STAGE_NAMES.index(stage)

    # Rule 1: no work ahead of the current stage.
    for later in STAGE_NAMES[cur + 1:]:
        folder = udir / STAGE_DIR[later]
        if not folder.exists():
            continue
        extra = [p.relative_to(udir).as_posix() for p in stage_files(folder) if p.name not in SKELETON_FILES]
        if extra:
            rep.err(uid, f"content in {STAGE_DIR[later]} while unit is at '{stage}': {extra[:5]}")
        if read_gate(folder / "GATE.md").get("status") == "passed":
            rep.err(uid, f"{STAGE_DIR[later]}/GATE.md passed while unit is at '{stage}'")

    # Rule 2: every earlier gate passed and its stage content valid.
    ids: list[str] = []
    completed = STAGE_NAMES[:cur] + ([stage] if stage == "released" else [])
    for done in completed:
        check_gate_passed(uid, done, udir, rep, people)
    # Content checks for every stage the unit has already left.
    req_path = udir / "01-requirements" / "requirements.md"
    if cur >= 1:
        ids = check_requirements(uid, udir, rep)
    elif req_path.exists():
        ids = req_ids(uid, req_path.read_text(encoding="utf-8"))
    if cur >= 2:
        check_design(uid, unit["kind"], udir, ids, rep)
    if cur >= 3:
        check_review(uid, udir, rep)
    if cur >= 4:
        check_build(uid, udir, rep)
    if cur >= 5:
        check_verification(uid, udir, ids, rep)
        check_release(uid, udir, rep)

    # A gate being passed now (current stage) must also satisfy its content checks.
    cur_gate = read_gate(udir / STAGE_DIR[stage] / "GATE.md")
    if cur_gate.get("status") == "passed" and stage != "released":
        check_gate_passed(uid, stage, udir, rep, people)
        {
            "requirements": lambda: check_requirements(uid, udir, rep),
            "design": lambda: check_design(uid, unit["kind"], udir, ids, rep),
            "review": lambda: check_review(uid, udir, rep),
            "build": lambda: check_build(uid, udir, rep),
            "verification": lambda: check_verification(uid, udir, ids, rep),
        }[stage]()


def check_gates(rep: Report) -> None:
    """Every gate in units.yaml has 00-program/gates/<gate>.md with matching front matter; units cite known gates.

    Release gates are M0…M6; MV (visual mock-up freeze, plan 10.2) is a design gate that no unit is released by.
    """
    gates = registry().get("gates") or {}
    for gid, g in gates.items():
        path = ROOT / "00-program" / "gates" / f"{gid}.md"
        if not path.exists():
            rep.err(f"gate {gid}", f"00-program/gates/{gid}.md missing")
            continue
        fm = read_gate(path)
        for key in ("plane", "date"):
            if str(fm.get(key)) != str(g.get(key)):
                rep.err(f"gate {gid}", f"{gid}.md {key}={fm.get(key)!r} does not match units.yaml {g.get(key)!r}")
        if fm.get("status") not in ("open", "passed"):
            rep.err(f"gate {gid}", f"{gid}.md status must be open or passed, not {fm.get('status')!r}")
        if fm.get("status") == "passed" and str(fm.get("approved_by") or "") not in humans():
            rep.err(f"gate {gid}", "passed program gate must be approved_by a human in 00-program/people.yaml")
    for unit in registry()["units"]:
        g = unit.get("gate")
        if g not in gates:
            rep.err(unit["id"], f"gate {g!r} not in 00-program/units.yaml gates")
        elif gates[g].get("kind") == "design":
            rep.err(unit["id"], f"gate {g} is a design gate; a unit's release gate must be one of M0…M6")


# Recipe folders whose files the orchestrator runs or PRC-RCP releases (PRC-RCP-R06, design section 7, Q9; MCORE-276).
RECIPE_GLOBS = ("platform/process/units/recipes/02-design/recipes/*.yaml",
                "platform/software/units/orchestrator/02-design/orc/mcore_orc/recipes/*.yaml")


def recipe_signing_errors(root: Path, people: set[str]) -> list[tuple[str, str]]:
    """(path, message) for every recipe with ``status: frozen`` whose ``signed_by`` is not a human in people.yaml.

    Only a human (the owner) may sign a recipe frozen; agents never set ``signed_by`` (AGENTS.md 4). Drafts are free.
    Paths are POSIX, relative to ``root``. Files without a ``status`` key (e.g. process-windows.yaml) are skipped.
    """
    out = []
    for pattern in RECIPE_GLOBS:
        for path in sorted(root.glob(pattern)):
            rel = path.relative_to(root).as_posix()
            try:
                data = load_yaml(path) or {}
            except Exception as exc:  # noqa: BLE001 - a broken recipe file is itself a violation
                out.append((rel, f"cannot read recipe: {exc}"))
                continue
            if not isinstance(data, dict) or data.get("status") != "frozen":
                continue
            signer = str(data.get("signed_by") or "")
            if signer not in people:
                out.append((rel, f"status: frozen needs signed_by a human in 00-program/people.yaml, not {signer!r}"))
    return out


def orphan_unit_folders(root: Path, seen_paths: set[str]) -> list[str]:
    """Unit folders (``*/**/units/*/unit.yaml``) that are not in the registry, as POSIX paths relative to ``root``.

    ``units.yaml`` stores POSIX paths; comparing ``as_posix()`` keeps the result identical on Windows and Linux.
    Tool-managed checkouts inside the repo (``.backplane/worktrees``, ``.claude/worktrees``, ``.work``) are skipped.
    """
    orphans = []
    for meta in sorted(root.glob("*/**/units/*/unit.yaml")):
        rel_path = meta.parent.relative_to(root)
        if any(part.startswith(".") for part in rel_path.parts):
            continue
        rel = rel_path.as_posix()
        if rel not in seen_paths:
            orphans.append(rel)
    return orphans


def main(argv: list[str]) -> int:
    rep = Report()
    people = humans()
    wanted = set(argv)
    units = [u for u in staged_units() if not wanted or u["id"] in wanted]
    unknown = wanted - {u["id"] for u in staged_units()}
    for u in sorted(unknown):
        rep.err(u, "not a staged unit in 00-program/units.yaml")
    seen_paths = {u["path"] for u in registry()["units"]}
    for unit in units:
        check_unit(unit, rep, people)
    if not wanted:
        check_gates(rep)
    if not wanted:
        for rel, msg in recipe_signing_errors(ROOT, people):
            rep.err(rel, msg)
    for rel in orphan_unit_folders(ROOT, seen_paths):
        rep.err(rel, "unit folder not registered in 00-program/units.yaml")
    for w in rep.warnings:
        print(f"WARN  {w}")
    for e in rep.errors:
        print(f"FAIL  {e}")
    print(f"gate_check: {len(units)} units, {len(rep.errors)} violations")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
