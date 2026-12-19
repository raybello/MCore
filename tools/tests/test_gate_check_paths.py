"""gate_check gives the same result on Windows and Linux (MCORE-270 Step 0).

On Windows ``str(Path)`` uses backslashes, so every unit folder looked unregistered against the POSIX paths in
``00-program/units.yaml``, and ``read_text()`` without an encoding crashed on UTF-8 files under cp1252.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"


def _load_gate_check():
    sys.path.insert(0, str(TOOLS))
    spec = importlib.util.spec_from_file_location("gate_check", TOOLS / "gate_check.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate_check = _load_gate_check()


def _unit(root: Path, rel: str, text: str = "id: X\n") -> None:
    d = root.joinpath(*rel.split("/"))
    d.mkdir(parents=True)
    (d / "unit.yaml").write_text(text, encoding="utf-8")


def test_registered_folders_are_not_orphans(tmp_path: Path) -> None:
    _unit(tmp_path, "stations/precision-station/units/microscope")
    _unit(tmp_path, "platform/software/units/orchestrator")
    seen = {"stations/precision-station/units/microscope", "platform/software/units/orchestrator"}
    assert gate_check.orphan_unit_folders(tmp_path, seen) == []


def test_unregistered_folder_reported_as_posix_path(tmp_path: Path) -> None:
    _unit(tmp_path, "stations/wet-station/units/wet-bench")
    _unit(tmp_path, "stations/wet-station/units/extra-unit")
    orphans = gate_check.orphan_unit_folders(tmp_path, {"stations/wet-station/units/wet-bench"})
    assert orphans == ["stations/wet-station/units/extra-unit"]
    assert "\\" not in orphans[0]


def test_dot_folders_are_skipped(tmp_path: Path) -> None:
    _unit(tmp_path, ".claude/worktrees/x/stations/units/foo")
    _unit(tmp_path, "stations/.work/units/bar")
    assert gate_check.orphan_unit_folders(tmp_path, set()) == []


def test_windows_path_string_differs_but_posix_form_matches() -> None:
    # The original bug: str() of a Windows relative path never equals the registry's POSIX path.
    win = PureWindowsPath("stations", "precision-station", "units", "microscope")
    assert str(win) != "stations/precision-station/units/microscope"
    assert win.as_posix() == "stations/precision-station/units/microscope"


def test_utf8_unit_files_read_on_any_locale(tmp_path: Path) -> None:
    # A non-ASCII byte that cp1252 cannot decode (0x9d inside U+201D) must not crash the reader.
    _unit(tmp_path, "stations/s/units/u", "id: X\nnote: \u201cquoted\u201d \u00b5m\n")
    meta = gate_check.load_yaml(tmp_path / "stations" / "s" / "units" / "u" / "unit.yaml")
    assert meta["note"] == "\u201cquoted\u201d \u00b5m"


def test_real_repo_has_no_orphans() -> None:
    seen = {u["path"] for u in gate_check.registry()["units"]}
    assert gate_check.orphan_unit_folders(ROOT, seen) == []
