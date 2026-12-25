#!/usr/bin/env python3
"""Keep only the generated visuals and benchmarks that really changed (isaac-rl-visuals commit step, MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Every run of ``.github/workflows/isaac-rl-visuals.yml`` rewrites all its images and benchmarks. With unchanged inputs
they still differ from the committed ones: the benchmarks carry timestamps, commit SHAs, wall times and VRAM readings,
and GPU renders and simulations are not bit-identical between runs (run 51471415951 committed 33 files). This tool
compares each modified file under the given paths with its committed version (``--base``, default ``HEAD``) and, with
``--apply``, restores the ones that changed only by that noise, so the commit step lands real changes only.

* ``.json``: equal after dropping the volatile keys (``VOLATILE_KEYS``: bookkeeping, wall times, hardware readings)
  at any depth, with strings, integers, booleans and ``null`` compared exactly (input hashes such as
  ``transits_geometry_hash16``, pass flags and counts) and floats within ``rel_tol`` / ``abs_tol`` (``FLOAT_TOL``;
  ``KEY_TOL`` widens it for named keys of one file, set from measured run-to-run spread). Any added or removed key,
  list length or type change is a change.
* ``.md`` reports next to a ``.json`` of the same name: unchanged when the ``.json`` is unchanged and the text is the
  same with every number, timestamp and hex SHA masked (a change of the report's wording or layout is a change;
  its numbers are judged through the ``.json``). A ``.md`` without a ``.json`` is unchanged only when identical.
* ``.png`` / ``.gif``: same size, frame count and frame durations, and in every frame: at most ``IMG_MAX_FRAC`` of the
  pixels differ by more than ``IMG_PIXEL_TOL`` (0-255, any channel), the mean absolute difference is at most
  ``IMG_MEAN_TOL``, and no ``IMG_BLOCK`` x ``IMG_BLOCK`` block has more than ``IMG_LOCAL_FRAC`` of its pixels off by
  more than ``IMG_LOCAL_TOL`` (render noise is faint and scattered; a moved part or a changed caption is strong and
  local). Animations whose frames are not reproducible (``IMG_TIME_MEAN``: clips driven by wall-clock time, frames
  quantised to an adaptive palette) are compared by their time-averaged image instead, in ``IMG_TIME_BLOCK`` blocks:
  no block off by more than ``IMG_TIME_TOL`` and a mean difference of at most ``IMG_MEAN_TOL``.
* anything else, new (untracked) or deleted files: changed unless byte-identical.

Every tolerance below was set from measured noise (three runs of the same inputs: isaac-rl-visuals runs
51492864442 and the one that pushed a0dd89d, and one local run of f479aa8), with the margin stated next to it.

The job's gates are not affected: a generator that fails stops the job before the commit step. A benchmark whose pass
flag, counts or input hashes change is always committed.

    python tools/visuals_dedupe.py <paths...>            # report only
    python tools/visuals_dedupe.py --apply <paths...>    # restore the noise-only files from --base
"""
from __future__ import annotations

import argparse
import fnmatch
import io
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]

# keys whose values change on every run without any input change (at any depth of a benchmark JSON)
VOLATILE_KEYS = frozenset({
    "timestamp_utc", "created_utc", "mcore_git_sha",                       # bookkeeping
    "build_s", "build_wall_clock_s", "elapsed_s", "init_s", "time_s", "wall_s",  # wall times
    "env_steps_per_s", "states_per_s", "s_per_step", "s_per_eval", "grab_ms_median",   # throughput
    "torch_peak_mib", "vram_mib", "nvidia_smi_used_mib_after",            # memory readings
    "bytes",                                                               # encoded image size (p2b_cameras frames)
})
FLOAT_TOL = (1e-3, 1e-4)          # (rel_tol, abs_tol) for floats
# Added to every abs_tol: the benchmarks write rounded decimals, and one step in the last written decimal lands
# exactly on the tolerance (-0.0174 vs -0.0175 is 1.0000000000000113e-4 in floating point, run 51768475888).
FLOAT_EPS = 1e-12
# Per-file, per-key float tolerances (rel_tol, abs_tol) for results that are Monte-Carlo draws on RTX frames. The
# p2b_cameras generator is seeded, but the RTX render is not bit-identical between runs (the auto-exposure white level
# moved 3.3 %), so the cam-scope registration and autofocus numbers move with it. Set at >= 2x the largest change
# measured over the three runs (in brackets); the pass flags and limits next to them still compare exactly.
KEY_TOL: dict[str, dict[str, tuple[float, float]]] = {
    "p2b_cameras.json": {
        "white_level": (0.07, 0.0),                  # [3.3 %]
        "z_best_um": (0.0, 0.3),                     # one autofocus run [0.146 um]; the runs' own sd is 0.18 um
        "mean_um": (0.0, 0.03), "bias_um": (0.0, 0.03), "sd_um": (0.0, 0.03),
        "three_sigma_um": (0.0, 0.03),               # autofocus summary [0.015 um] vs limit 1.0 um
        "per_fiducial_err_um": (0.0, 0.02), "per_fiducial_err_norm_um": (0.0, 0.02),
        "fit_dtx_um": (0.0, 0.02), "fit_dty_um": (0.0, 0.02), "fit_residual_rms_um": (0.0, 0.02),
        "fit_residuals_um": (0.0, 0.02), "fit_dtheta_at_field_edge_um": (0.0, 0.02),   # registration [0.0078 um]
        "fit_dtheta_urad": (0.0, 0.15),              # [0.054 urad]
        "fit_dscale_ppm": (0.0, 0.005),              # [0.001 ppm, one unit of the 3rd decimal]
    },
}
# stills and reproducible animations, per frame (noise measured: <= 0.025 % of pixels > 24, mean <= 1.52, max |d| 59)
IMG_PIXEL_TOL = 24                # a pixel differs when any channel differs by more than this (0-255)
IMG_MAX_FRAC = 0.002              # at most 0.2 % of the pixels of a frame may differ (8x the noise)
IMG_MEAN_TOL = 3.0                # mean absolute difference per channel (0-255; 2x the noise)
IMG_BLOCK = 16                    # local check: block size in px
IMG_LOCAL_TOL = 64                # ... a pixel is "strongly" off above this (noise never reached it: max |d| 59)
IMG_LOCAL_FRAC = 0.05             # ... and at most 5 % of a block may be (noise: 0 %; a changed caption hash: 24 %)
# animations whose frames do not repeat between runs, compared as a time-averaged image (fnmatch on the file name)
IMG_TIME_MEAN = (
    "p2b_cam_*_live.gif",             # camera_bridge.py moves the scene by wall-clock time: poses differ per frame
    "p2b_step0_lids_before_after.png",  # PhysX lid strokes, each frame quantised to its own 32-colour palette
)
IMG_TIME_BLOCK = 8                # time-averaged image compared in 8 x 8 blocks
IMG_TIME_TOL = 24                 # no block off by more than this (noise: max 11.4, 2x margin)

_MASK = re.compile(r"\d{4}-\d{2}-\d{2}T[\d:.]+(?:Z|[+-]\d{2}:\d{2})?|\b[0-9a-f]{7,64}\b|[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?",
                   re.I)


@dataclass
class Verdict:
    path: str
    changed: bool
    why: str


# ------------------------------------------------------------------------------------------------ comparisons
def json_diff(old, new, rel_tol: float = FLOAT_TOL[0], abs_tol: float = FLOAT_TOL[1], path: str = "",
              key_tol: dict[str, tuple[float, float]] | None = None) -> str | None:
    """First real difference between two benchmark JSON values, or None when they differ only by noise.

    ``key_tol`` maps a key name to the (rel_tol, abs_tol) used for the floats under it (at any depth)."""
    if isinstance(old, dict) and isinstance(new, dict):
        ko = {k for k in old if k not in VOLATILE_KEYS}
        kn = {k for k in new if k not in VOLATILE_KEYS}
        if ko != kn:
            return f"{path or '.'}: keys {sorted(ko ^ kn)[:5]} added or removed"
        for k in sorted(ko):
            r, a = (key_tol or {}).get(k, (rel_tol, abs_tol))
            d = json_diff(old[k], new[k], r, a, f"{path}.{k}", key_tol)
            if d:
                return d
        return None
    if isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            return f"{path}: length {len(old)} -> {len(new)}"
        for i, (a, b) in enumerate(zip(old, new)):
            d = json_diff(a, b, rel_tol, abs_tol, f"{path}[{i}]", key_tol)
            if d:
                return d
        return None
    if isinstance(old, float) and isinstance(new, float) and not isinstance(old, bool):
        if math.isnan(old) and math.isnan(new):
            return None
        if math.isclose(old, new, rel_tol=rel_tol, abs_tol=abs_tol + FLOAT_EPS):
            return None
        return f"{path}: {old!r} -> {new!r}"
    if isinstance(old, (int, float)) and isinstance(new, (int, float)) and not isinstance(old, bool) \
            and not isinstance(new, bool) and type(old) is not type(new):
        # 61 vs 60.999: an integer-valued float written as int on one side
        return None if math.isclose(old, new, rel_tol=rel_tol, abs_tol=abs_tol + FLOAT_EPS) else \
            f"{path}: {old!r} -> {new!r}"
    if type(old) is not type(new) or old != new:
        return f"{path}: {str(old)[:40]!r} -> {str(new)[:40]!r}"
    return None


def masked(text: str) -> str:
    return _MASK.sub("#", text.replace("\r\n", "\n"))


def _frames(data: bytes):
    import numpy as np
    from PIL import Image, ImageSequence

    im = Image.open(io.BytesIO(data))
    out = []
    for fr in ImageSequence.Iterator(im):
        out.append((np.asarray(fr.convert("RGBA"), dtype=np.int16), fr.info.get("duration")))
    return im.size, out


def _blocks(x, k: int):
    """Mean over k x k blocks of a (h, w[, c]) array (edges that do not fill a block are dropped)."""
    h, w = x.shape[0] // k * k, x.shape[1] // k * k
    x = x[:h, :w].astype("float64")
    return x.reshape(h // k, k, w // k, k, *x.shape[2:]).mean(axis=(1, 3))


def image_diff(old: bytes, new: bytes, time_mean: bool = False) -> str | None:
    """First real difference between two PNG/GIF images (all frames), or None when they differ only by noise."""
    import numpy as np

    so, fo = _frames(old)
    sn, fn = _frames(new)
    if so != sn:
        return f"size {so} -> {sn}"
    if len(fo) != len(fn):
        return f"frames {len(fo)} -> {len(fn)}"
    for i, ((_, da), (_, db)) in enumerate(zip(fo, fn)):
        if da != db:
            return f"frame {i} duration {da} -> {db}"
    if time_mean:
        a = np.mean([f[..., :3] for f, _ in fo], axis=0)
        b = np.mean([f[..., :3] for f, _ in fn], axis=0)
        mean = float(np.abs(a - b).mean())
        worst = float(np.abs(_blocks(a, IMG_TIME_BLOCK) - _blocks(b, IMG_TIME_BLOCK)).max()) if a.shape[0] >= \
            IMG_TIME_BLOCK and a.shape[1] >= IMG_TIME_BLOCK else 0.0
        if worst > IMG_TIME_TOL or mean > IMG_MEAN_TOL:
            return f"time-averaged image: worst {IMG_TIME_BLOCK}px block off by {worst:.1f}, mean |d| {mean:.2f}"
        return None
    for i, ((a, _), (b, _)) in enumerate(zip(fo, fn)):
        d = np.abs(a - b)
        dmax = d.max(axis=2)
        frac = float((dmax > IMG_PIXEL_TOL).mean())
        mean = float(d.mean())
        local = float(_blocks(dmax > IMG_LOCAL_TOL, IMG_BLOCK).max()) if min(dmax.shape) >= IMG_BLOCK else 0.0
        if frac > IMG_MAX_FRAC or mean > IMG_MEAN_TOL or local > IMG_LOCAL_FRAC:
            return (f"frame {i}: {frac:.2%} pixels differ > {IMG_PIXEL_TOL}, mean |d| {mean:.2f}, "
                    f"worst {IMG_BLOCK}px block {local:.0%} > {IMG_LOCAL_TOL}")
    return None


# ------------------------------------------------------------------------------------------------ git
def _git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=check)


def _old(base: str, path: str) -> bytes | None:
    r = _git("show", f"{base}:{path}", check=False)
    return r.stdout if r.returncode == 0 else None


def _changed_paths(base: str, paths: list[str]) -> list[str]:
    tracked = _git("diff", "--name-only", "--no-renames", base, "--", *paths).stdout.decode().split()
    new = _git("ls-files", "--others", "--exclude-standard", "--", *paths).stdout.decode().split()
    return sorted(set(tracked) | set(new))


def judge(path: str, old: bytes | None, new: bytes | None, sibling_json: Verdict | None = None) -> Verdict:
    """Changed or noise-only, for one file (old = committed bytes, new = working tree bytes; None = absent)."""
    if old is None or new is None:
        return Verdict(path, True, "new file" if old is None else "deleted")
    if old == new:
        return Verdict(path, False, "identical")
    suf = PurePosixPath(path).suffix.lower()
    try:
        if suf == ".json":
            d = json_diff(json.loads(old), json.loads(new), *FLOAT_TOL,
                          key_tol=KEY_TOL.get(PurePosixPath(path).name))
            return Verdict(path, bool(d), d or "volatile fields and float noise only")
        if suf == ".md" and sibling_json is not None:
            if sibling_json.changed:
                return Verdict(path, True, "its .json changed")
            if masked(old.decode("utf-8")) != masked(new.decode("utf-8")):
                return Verdict(path, True, "report text changed (numbers masked)")
            return Verdict(path, False, "numbers only, .json unchanged")
        if suf in (".png", ".gif"):
            name = PurePosixPath(path).name
            d = image_diff(old, new, time_mean=any(fnmatch.fnmatch(name, pat) for pat in IMG_TIME_MEAN))
            return Verdict(path, bool(d), d or "pixels within tolerance")
    except Exception as e:  # noqa: BLE001  (unreadable: treat as a real change)
        return Verdict(path, True, f"not comparable ({type(e).__name__}: {e})")
    return Verdict(path, True, "bytes differ")


def run(paths: list[str], base: str = "HEAD", apply: bool = False) -> list[Verdict]:
    files = _changed_paths(base, paths)
    verdicts: dict[str, Verdict] = {}
    for p in sorted(files, key=lambda s: s.endswith(".md")):        # .json before its .md
        new_p = ROOT / p
        new = new_p.read_bytes() if new_p.is_file() else None
        sib = None
        if p.endswith(".md"):
            j = p[:-3] + ".json"
            sib = verdicts.get(j) or (Verdict(j, False, "unchanged") if (ROOT / j).is_file() else None)
        verdicts[p] = judge(p, _old(base, p), new, sib)
    out = sorted(verdicts.values(), key=lambda v: v.path)
    if apply:
        keep = [v.path for v in out if not v.changed]
        if keep:
            _git("checkout", base, "--", *keep)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="folders or files (repo-relative)")
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--apply", action="store_true", help="restore the noise-only files from --base")
    a = ap.parse_args()
    vs = run(a.paths, a.base, a.apply)
    n = sum(v.changed for v in vs)
    for v in vs:
        print(f"{'COMMIT' if v.changed else 'skip  '}  {v.path}  ({v.why})")
    print(f"visuals_dedupe: {n} changed, {len(vs) - n} noise only{' (restored)' if a.apply else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
