#!/usr/bin/env python3
"""RBPC preset environments: is the installed native twin built from this checkout's source? (MCORE-266)

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The visuals job (``.github/workflows/isaac-rl-visuals.yml``) never installs anything, so the native twin in WSL
``~/venvs/mcore-twin`` is whatever was last built there. A build older than the twin-native source answers the Phase 3
parity states with an old twin (run of 2026-12-23: a 2026-12-19 build without the #111 paddle frame gave 55 false
negatives). Stdlib only; runs under the Windows and the WSL interpreters.

    # after a rebuild (runbook docs/operations/rbpc-actions-runner.md), in WSL:
    ~/venvs/mcore-twin/bin/python tools/rbpc_twin_check.py native --stamp
    # every job (Verify step):
    ~/venvs/mcore-twin/bin/python tools/rbpc_twin_check.py native        # exit 1: rebuild the native twin
    <python> tools/rbpc_twin_check.py orc                                # exit 1: a SW-ORC copy outside the checkout

``native``: the SHA-256 of the twin-native build inputs (``src/``, ``mcore_twin_native/``, ``setup.py``,
``pyproject.toml``; line endings normalised) must equal the stamp written into the installed package at the last
rebuild, and the installed Python files must equal the source. A reinstall removes the stamp, so a rebuild without
``--stamp`` fails too. ``orc``: ``mcore_orc`` and ``mcore_isaac_rl`` must either not be importable from outside the
checkout (the scripts put the checkout's source first on ``sys.path``) or resolve inside this checkout.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NATIVE_SRC = ROOT / "platform" / "software" / "units" / "orchestrator" / "04-build" / "src" / "twin-native"
BUILD_INPUTS = ("src", "mcore_twin_native", "setup.py", "pyproject.toml")
SKIP_DIRS = {"__pycache__", "build", ".pytest_cache"}
STAMP = "SOURCE_SHA256"


def _files(src: Path) -> list[Path]:
    out = []
    for name in BUILD_INPUTS:
        p = src / name
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            for dp, dns, fns in os.walk(p):
                dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.endswith(".egg-info"))
                out += [Path(dp) / f for f in sorted(fns) if not f.endswith((".pyc", ".so", ".pyd"))]
    return out


def _norm(p: Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def source_sha256(src: Path | None = None) -> str:
    src = NATIVE_SRC if src is None else src
    h = hashlib.sha256()
    for p in _files(src):
        h.update(p.relative_to(src).as_posix().encode() + b"\0" + _norm(p) + b"\0")
    return h.hexdigest()


def _installed_dir() -> Path | None:
    cwd = os.getcwd()
    sys.path[:] = [p for p in sys.path if p not in ("", cwd) and not p.startswith(str(ROOT))]
    spec = importlib.util.find_spec("mcore_twin_native")
    return Path(spec.origin).parent if spec and spec.origin else None


def check_native(stamp: bool) -> int:
    inst = _installed_dir()
    if inst is None:
        print("native twin: mcore_twin_native is not installed in this interpreter")
        return 1
    want = source_sha256()
    if inst.resolve().is_relative_to(NATIVE_SRC.resolve()):
        print(f"native twin: editable install of this checkout ({inst})")
        return 0
    differ = [p.name for p in sorted((NATIVE_SRC / "mcore_twin_native").glob("*.py"))
              if not (inst / p.name).is_file() or _norm(inst / p.name) != _norm(p)]
    if stamp:
        if differ:
            print(f"native twin: installed Python files differ from the source ({', '.join(differ)}): rebuild first")
            return 1
        (inst / STAMP).write_text(want + "\n", encoding="ascii")
        print(f"native twin: stamped {inst / STAMP} = {want[:16]}")
        return 0
    have = (inst / STAMP).read_text(encoding="ascii").strip() if (inst / STAMP).is_file() else None
    if have == want and not differ:
        print(f"native twin: installed build matches the source ({want[:16]})")
        return 0
    why = "no build stamp" if have is None else f"built from {have[:16]}, source is {want[:16]}"
    if differ:
        why += f"; installed {', '.join(differ)} differ from the source"
    print(f"native twin: the installed mcore_twin_native is not built from this checkout ({why}). Rebuild it on RBPC "
          "(docs/operations/rbpc-actions-runner.md, 'Rebuild the native twin'); this workflow never installs it.")
    return 1


def check_orc() -> int:
    cwd = os.getcwd()
    sys.path[:] = [p for p in sys.path if p not in ("", cwd) and not p.startswith(str(ROOT))]
    bad = []
    for mod in ("mcore_orc", "mcore_isaac_rl"):
        try:
            spec = importlib.util.find_spec(mod)
        except (ImportError, ValueError):
            spec = None
        origin = Path(spec.origin).resolve() if spec and spec.origin else None
        if origin is None:
            print(f"{mod}: not installed in this interpreter (the scripts use the checkout's source)")
        elif origin.is_relative_to(ROOT.resolve()):
            print(f"{mod}: from this checkout")
        else:
            bad.append(f"{mod} resolves to {origin}, outside this checkout")
    if bad:
        print("SW-ORC copy in the preset environment: " + "; ".join(bad) +
              ". Remove it or make it an editable install of the RBPC checkout (docs/operations/rbpc-actions-runner.md).")
        return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("native", "orc", "hash"))
    ap.add_argument("--stamp", action="store_true", help="native: record the source hash in the installed package")
    a = ap.parse_args()
    if a.what == "hash":
        print(source_sha256())
        return 0
    return check_native(a.stamp) if a.what == "native" else check_orc()


if __name__ == "__main__":
    sys.exit(main())
