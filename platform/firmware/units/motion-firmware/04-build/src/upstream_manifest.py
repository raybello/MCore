#!/usr/bin/env python3
"""FW-MOT (MCORE-52) vendored-upstream integrity check (FW-MOT-R08).

The sha256 of every file under vendor/ is listed in UPSTREAM.md between the MANIFEST markers.
  python3 upstream_manifest.py --check   exit 1 if any vendored file differs, is missing or is extra (CI)
  python3 upstream_manifest.py --write   rewrite the list (only after a scripted re-sync, sync_upstream.sh)
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
DOC = HERE / "UPSTREAM.md"
BEGIN, END = "<!-- MANIFEST:BEGIN -->", "<!-- MANIFEST:END -->"


def current() -> dict[str, str]:
    return {
        p.relative_to(VENDOR).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(VENDOR.rglob("*"))
        if p.is_file()
    }


def recorded() -> dict[str, str]:
    text = DOC.read_text()
    body = text[text.index(BEGIN) + len(BEGIN): text.index(END)]
    rows = {}
    for line in body.splitlines():
        parts = [c.strip(" `") for c in line.strip().strip("|").split("|")]
        if len(parts) == 2 and len(parts[1]) == 64:
            rows[parts[0]] = parts[1]
    return rows


def write() -> None:
    text = DOC.read_text()
    table = ["", "| File (under `vendor/`) | sha256 |", "|---|---|"]
    table += [f"| `{k}` | `{v}` |" for k, v in current().items()]
    new = text[: text.index(BEGIN) + len(BEGIN)] + "\n".join(table) + "\n" + text[text.index(END):]
    DOC.write_text(new)
    print(f"UPSTREAM.md: {len(current())} files listed")


def check() -> int:
    cur, rec = current(), recorded()
    bad = sorted(k for k in cur.keys() | rec.keys() if cur.get(k) != rec.get(k))
    for k in bad:
        state = "extra" if k not in rec else "missing" if k not in cur else "modified"
        print(f"vendor/{k}: {state}")
    print(f"vendored upstream: {len(cur)} files, {len(bad)} differences from UPSTREAM.md")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        write()
    elif sys.argv[1:] == ["--check"]:
        sys.exit(check())
    else:
        sys.exit(__doc__)
