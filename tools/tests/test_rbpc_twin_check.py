"""tools/rbpc_twin_check.py: the native twin build stamp catches a build older than the source (MCORE-266)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rbpc_twin_check", ROOT / "tools" / "rbpc_twin_check.py")
tc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tc)


def _src(tmp: Path, core: bytes = b"int f() { return 1; }\n") -> Path:
    s = tmp / "twin-native"
    (s / "src").mkdir(parents=True)
    (s / "mcore_twin_native").mkdir()
    (s / "src" / "core.cpp").write_bytes(core)
    (s / "mcore_twin_native" / "checker.py").write_bytes(b"X = 1\n")
    (s / "mcore_twin_native" / "__init__.py").write_bytes(b"")
    (s / "setup.py").write_bytes(b"")
    (s / "pyproject.toml").write_bytes(b"")
    (s / "bench").mkdir()
    (s / "bench" / "carry.json").write_bytes(b"{}")      # not a build input
    return s


def _install(tmp: Path, src: Path) -> Path:
    site = tmp / "site"
    pkg = site / "mcore_twin_native"
    pkg.mkdir(parents=True)
    for p in (src / "mcore_twin_native").glob("*.py"):
        (pkg / p.name).write_bytes(p.read_bytes())
    (pkg / "_core.so").write_bytes(b"\0")
    return site


def _run(monkeypatch, src: Path, site: Path, stamp: bool = False) -> int:
    monkeypatch.setattr(tc, "NATIVE_SRC", src)
    monkeypatch.setattr(sys, "path", [str(site)] + [p for p in sys.path if "site-packages" in p])
    sys.modules.pop("mcore_twin_native", None)
    importlib.invalidate_caches()
    return tc.check_native(stamp)


def test_hash_ignores_line_endings_and_non_inputs(tmp_path):
    a = _src(tmp_path / "a")
    b = _src(tmp_path / "b", core=b"int f() { return 1; }\r\n")
    (b / "bench" / "carry.json").write_bytes(b'{"changed": 1}')
    assert tc.source_sha256(a) == tc.source_sha256(b)


def test_stamp_then_source_change_fails(tmp_path, monkeypatch):
    src = _src(tmp_path)
    site = _install(tmp_path, src)
    assert _run(monkeypatch, src, site) == 1                 # no stamp yet
    assert _run(monkeypatch, src, site, stamp=True) == 0
    assert _run(monkeypatch, src, site) == 0
    (src / "src" / "core.cpp").write_bytes(b"int f() { return 2; }\n")   # a later source change (e.g. #111)
    assert _run(monkeypatch, src, site) == 1


def test_installed_python_differs_fails_even_with_stamp(tmp_path, monkeypatch):
    src = _src(tmp_path)
    site = _install(tmp_path, src)
    assert _run(monkeypatch, src, site, stamp=True) == 0
    (site / "mcore_twin_native" / "checker.py").write_bytes(b"X = 0\n")
    assert _run(monkeypatch, src, site) == 1
    assert _run(monkeypatch, src, site, stamp=True) == 1    # refuses to stamp a stale install
