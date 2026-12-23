"""Regression test for ETXTBSY on concurrent builds (MCORE-57 / SW-UI CI fix).

Before the fix: build_host() compiled directly to the final path with -o <out>.
On Linux that raises OSError [Errno 26] Text file busy when the binary is running.

After the fix: build_host() compiles to a temp file and os.replace()s it atomically,
so the old inode keeps running while the new binary lands.  A file lock plus a
threading.Lock() serialise concurrent callers.
"""
from __future__ import annotations

import concurrent.futures
import errno
import os
import subprocess
import sys

import pytest

from mcore_iob_sim.build import build_host


@pytest.fixture(scope="module")
def iob_exe():
    return build_host("iob_sim", force=True)


def test_concurrent_builds_while_binary_runs(iob_exe):
    """Two forced rebuilds succeed even while the binary is currently executing."""
    proc = subprocess.Popen(
        [str(iob_exe)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(build_host, "iob_sim", True)
            f2 = pool.submit(build_host, "iob_sim", True)
            p1 = f1.result(timeout=120)
            p2 = f2.result(timeout=120)

        assert p1 == p2
        assert p1.exists()
        # Binary must be executable (mkstemp creates 0600; chmod 0o755 is part of the fix)
        assert os.access(str(p1), os.X_OK), "installed binary is not executable"

        result = subprocess.run(
            [str(p1), "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=5,
        )
        assert result.returncode in (0, 1, 2)
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)


def test_up_to_date_binary_skips_rebuild(iob_exe):
    """build_host() returns without rebuilding when the binary is already current."""
    mtime_before = iob_exe.stat().st_mtime
    result = build_host("iob_sim", force=False)
    assert result == iob_exe
    assert iob_exe.stat().st_mtime == mtime_before


def test_installed_binary_is_executable(iob_exe):
    """The installed binary has executable bits set (chmod 0o755 after mkstemp)."""
    assert os.access(str(iob_exe), os.X_OK), "binary is not executable — missing os.chmod after mkstemp"


def test_import_without_fcntl(monkeypatch):
    """Module imports cleanly and builds work when fcntl is unavailable (Windows path)."""
    import importlib
    import mcore_iob_sim.build as bmod

    # Hide fcntl to simulate a Windows environment
    monkeypatch.setitem(sys.modules, "fcntl", None)
    # Remove cached module so the top-level try/except re-runs on reimport
    for key in list(sys.modules):
        if "mcore_iob_sim" in key:
            monkeypatch.delitem(sys.modules, key, raising=False)

    import mcore_iob_sim.build as fresh_build  # noqa: PLC0415

    result = fresh_build.build_host("iob_sim")
    assert result.exists()
    assert os.access(str(result), os.X_OK), "binary is not executable after fcntl-free build"

    # Restore: remove the patched modules so later tests get the real fcntl version
    for key in list(sys.modules):
        if "mcore_iob_sim" in key:
            monkeypatch.delitem(sys.modules, key, raising=False)
    importlib.import_module("mcore_iob_sim.build")
    # Suppress unused-import warning for the initial import used to anchor the module name
    _ = bmod


@pytest.mark.skipif(
    sys.platform != "linux",
    reason="ETXTBSY is Linux-only; macOS allows overwriting a running executable",
)
def test_direct_write_raises_etxtbsy(iob_exe):
    """On Linux, opening the binary for writing while it is running raises ETXTBSY.

    This is what the pre-fix code (subprocess ... -o <out>) would have triggered.
    The test documents the kernel protection that made the CI failure intermittent.
    """
    proc = subprocess.Popen(
        [str(iob_exe)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        with pytest.raises(OSError) as exc_info:
            iob_exe.open("wb").close()
        assert exc_info.value.errno == errno.ETXTBSY, (
            f"expected ETXTBSY ({errno.ETXTBSY}), got {exc_info.value.errno}"
        )
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
