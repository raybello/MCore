"""Build the FW-IO host binaries (simulator and C++ unit tests) from the firmware sources with the system C++
compiler (FW-IO-R18, R19). Plane: MCORE-53 (FW-IO).

    python3 -m mcore_iob_sim.build          # builds build/iob_sim and build/iob_tests, runs the tests
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Serialises builds within this process; the file lock (below) handles cross-process races.
_build_lock = threading.Lock()

# Cross-process file locking.  fcntl is POSIX-only; on Windows we use msvcrt byte-range
# locking (best-effort — threading.Lock() already handles the same-process case and
# os.replace() is atomic-enough there via MoveFileEx).
try:
    import fcntl as _fcntl

    def _lock_file(fh: object) -> None:
        _fcntl.flock(fh, _fcntl.LOCK_EX)  # type: ignore[arg-type]

    def _unlock_file(fh: object) -> None:
        _fcntl.flock(fh, _fcntl.LOCK_UN)  # type: ignore[arg-type]

except ImportError:
    try:
        import msvcrt as _msvcrt  # type: ignore[import-not-found]

        def _lock_file(fh: object) -> None:
            fh.seek(0)  # type: ignore[union-attr]
            _msvcrt.locking(fh.fileno(), _msvcrt.LK_LOCK, 1)  # type: ignore[attr-defined]

        def _unlock_file(fh: object) -> None:
            fh.seek(0)  # type: ignore[union-attr]
            _msvcrt.locking(fh.fileno(), _msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]

    except ImportError:
        def _lock_file(fh: object) -> None:  # type: ignore[misc]
            pass

        def _unlock_file(fh: object) -> None:  # type: ignore[misc]
            pass


def fw_dir() -> Path:
    return HERE.parent.parent / "fw"


def build_dir() -> Path:
    return HERE.parent.parent / "build"


def _compiler() -> str:
    for c in (os.environ.get("CXX"), "c++", "g++", "clang++"):
        if c and shutil.which(c):
            return c
    raise RuntimeError("no C++ compiler (set CXX)")


def _sources(*extra: str) -> list[Path]:
    fw = fw_dir()
    core = sorted((fw / "lib" / "iobcore").glob("*.cpp"))
    return core + [fw / e for e in extra]


def build_host(target: str = "iob_sim", force: bool = False) -> Path:
    """Compile `iob_sim` or `iob_tests`; rebuilds when a source is newer than the binary. Returns the path.

    Safe to call concurrently: a file lock serialises cross-process builds and os.replace() makes the
    final install atomic, so the old binary continues running until the new one is fully written.
    """
    fw = fw_dir()
    if target == "iob_sim":
        srcs = _sources("host/sim_hal.cpp", "host/sim_main.cpp")
    elif target == "iob_tests":
        srcs = _sources("host/sim_hal.cpp", *[f"test/{p.name}" for p in sorted((fw / "test").glob("test_*.cpp"))])
    else:
        raise ValueError(target)
    out = build_dir() / target
    deps = srcs + sorted((fw / "lib" / "iobcore").glob("*.h")) + sorted((fw / "host").glob("*.h")) + \
        sorted((fw / "test").glob("*.h"))

    # Fast path: binary is already up to date (no lock needed; a harmless double-check follows after the lock).
    if not force and out.exists() and all(out.stat().st_mtime >= d.stat().st_mtime for d in deps):
        return out

    out.parent.mkdir(parents=True, exist_ok=True)
    lock_path = out.parent / f"{target}.lock"

    with _build_lock:
        with open(lock_path, "w") as _lf:
            _lock_file(_lf)
            try:
                # Re-check after acquiring both locks (another process may have already rebuilt).
                if not force and out.exists() and all(out.stat().st_mtime >= d.stat().st_mtime for d in deps):
                    return out

                # Compile to a temp file in the same directory (same filesystem = rename is atomic).
                # os.replace() swaps the inode: any process running the old binary keeps its file
                # descriptor open and is unaffected.  Writing directly to `out` would raise ETXTBSY
                # on Linux when the binary is currently executing.
                # mkstemp creates the file 0600; set executable bits before the atomic replace.
                fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=f"{target}.tmp.")
                try:
                    os.close(fd)
                    cmd = [_compiler(), "-std=c++17", "-O1", "-Wall", "-Wextra",
                           f"-I{fw / 'lib' / 'iobcore'}", f"-I{fw / 'host'}", f"-I{fw / 'test'}",
                           *map(str, srcs), "-o", tmp]
                    subprocess.run(cmd, check=True)
                    os.chmod(tmp, 0o755)
                    os.replace(tmp, out)
                except BaseException:
                    try:
                        os.unlink(tmp)
                    except FileNotFoundError:
                        pass
                    raise
            finally:
                _unlock_file(_lf)

    return out


def main() -> int:
    build_host("iob_sim", force=True)
    tests = build_host("iob_tests", force=True)
    return subprocess.run([str(tests)], check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
