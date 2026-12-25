"""Regression tests for MkDocs Material navigation & SUMMARY.md generation (MCORE-260)."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
BUILD_SCRIPT = ROOT / "tools" / "build_docs.py"
MKDOCS_YML = ROOT / "mkdocs.yml"

EXPECTED_TOP_NAV = [
    "Home",
    "Stations & Units",
    "Recipes",
    "Software",
    "Simulation and RL",
    "Operations",
    "Program",
    "Reference",
]

BULLET_RE = re.compile(r"^(?P<indent> *)\* (?:\[(?P<label>[^\]]+)\]\((?P<href>[^)]+)\)|(?P<heading>.+))$")


def _load_build_docs():
    spec = importlib.util.spec_from_file_location("build_docs", BUILD_SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _MkDocsSafeLoader(yaml.SafeLoader):
    pass


_MkDocsSafeLoader.add_multi_constructor("tag:yaml.org,2002:python/name:", lambda loader, suffix, node: suffix)


def test_mkdocs_yml_navigation_features():
    cfg = yaml.load(MKDOCS_YML.read_text(encoding="utf-8"), Loader=_MkDocsSafeLoader)
    features = cfg["theme"]["features"]
    assert "navigation.tabs" in features
    assert "navigation.indexes" in features
    assert "navigation.sections" in features
    plugins = cfg["plugins"]
    literate = [p["literate-nav"] for p in plugins if isinstance(p, dict) and "literate-nav" in p]
    assert literate and literate[0]["nav_file"] == "SUMMARY.md"


def test_summary_md_structure_eight_tabs_single_home_and_four_space_nesting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bd = _load_build_docs()
    out_dir = tmp_path / "mkdocs"
    monkeypatch.setattr(bd, "OUT", out_dir)
    bd.build_site(skip_typedoc=True)

    summary_path = out_dir / "SUMMARY.md"
    assert summary_path.is_file()
    lines = [ln for ln in summary_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    top_level: list[str] = []
    home_children: list[tuple[int, str, str]] = []
    in_home = False
    home_count = 0
    index_md_count = 0
    nested_by_label: dict[str, int] = {}

    for line in lines:
        m = BULLET_RE.match(line)
        assert m, f"unexpected SUMMARY.md line: {line!r}"
        indent = len(m.group("indent"))
        assert indent % 4 == 0, f"indentation must be a multiple of 4 spaces (got {indent}): {line!r}"
        label = (m.group("label") or m.group("heading") or "").strip()
        href = (m.group("href") or "").strip()

        if indent == 0:
            top_level.append(label)
            in_home = label == "Home"
        elif in_home:
            home_children.append((indent, label, href))

        if label == "Home":
            home_count += 1
        if href == "index.md":
            index_md_count += 1
        if indent > 0:
            nested_by_label[label] = indent

    assert top_level == EXPECTED_TOP_NAV, f"expected 8 top-level tabs {EXPECTED_TOP_NAV}, got {top_level}"
    assert home_count == 1, f"expected single Home entry, got {home_count}"
    assert index_md_count == 1, f"expected single index.md reference, got {index_md_count}"

    paths = [m.group("href") for line in lines if (m := BULLET_RE.match(line)) and m.group("href")]
    assert len(paths) == len(set(paths))
    assert set(paths) == {p.relative_to(out_dir).as_posix() for p in out_dir.rglob("*.md") if p.name != "SUMMARY.md"}
    assert "simulation/index.md" in paths
    assert "meta/contributing.md" in paths

    assert [href for _, _, href in home_children] == [
        "meta/start.md", "meta/architecture.md", "meta/contributing.md"
    ]
    assert not (out_dir / "reviews").exists()
    for line in lines:
        if not line.startswith(" "):
            entry = BULLET_RE.match(line)
            assert 'class="grid cards"' in (out_dir / entry["href"]).read_text(), entry["label"]

    station_map = (out_dir / "wiki/map.md").read_text()
    for unit in yaml.safe_load((ROOT / "00-program/units.yaml").read_text())["units"]:
        if unit["path"].startswith("stations/"):
            stage = yaml.safe_load((ROOT / unit["path"] / "unit.yaml").read_text())["stage"]
            row = next(line for line in station_map.splitlines() if f"[{unit['id']}]" in line)
            assert f"| {stage} |" in row
    phases = (out_dir / "program/milestones.md").read_text()
    for gate in ("M0", "M1", "M2", "MV", "M3", "M4", "M5", "M6"):
        assert f"(gates/{gate}.md)" in phases

    # Key sub-pages must be nested (never leaked to top level)
    for expected_nested in [
        "Cell Layout & Placements",
        "Stations",
        "Platform",
        "Interfaces (ICDs)",
        "Decisions (ADRs)",
        "SW-ORC (Python)",
        "SW-UI (TypeScript)",
        "Getting started",
    ]:
        assert expected_nested in nested_by_label and nested_by_label[expected_nested] >= 4


def test_validate_summary_rejects_two_space_indent_and_duplicate_home():
    bd = _load_build_docs()
    with pytest.raises(ValueError, match="multiple of 4 spaces"):
        bd.validate_summary([
            "* [Home](index.md)",
            "  * [Cell Layout](overview/cell-layout.md)",
        ])
    with pytest.raises(ValueError, match="exactly 1 'Home'"):
        bd.validate_summary([
            "* [Home](index.md)",
            "    * [Home](overview/other.md)",
            *(f"* [{title}](other.md)" for title in EXPECTED_TOP_NAV[1:]),
        ])
