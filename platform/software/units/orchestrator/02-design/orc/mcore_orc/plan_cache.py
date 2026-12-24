"""Safe dry-run path cache with strict cryptographic invalidation (MCORE-256).

Caches verified dry-run results (verdicts, per-step motions, violations, margins, and the
underlying motion-cache / transit-store entries) keyed by a SHA-256 fingerprint covering
every safety-relevant input:
  - Cell layout and unit registry (`placements.yaml`, `units.yaml`)
  - Twin configuration and rules (`twin.yaml`, `exclusions.py`, active exclusions)
  - All twin geometry caches and referenced station CAD/mesh exports (`fork_cache.npz`,
    `step_cache.npz`, `b601dm_collision.npz`, `transits.json`, station `.glb` files,
    `arm_points` CSV)
  - Kinematics, pose, planner, validator, engine, and interlock source modules
  - Live twin state (checker mode, static body AABBs, in-memory cfg/placements/handoffs)
  - Initial cell state (PackML mode, wafer diameter, arm joint pose, last station,
    tool locations, wafer locations, articulation values, station state, run flags)
  - Exact canonicalized step list (and recipe metadata when present)

Any change to any input produces a different SHA-256 key and forces a clean recomputation.
Shadow mode (`checker == "shadow"`) always bypasses the cache so both checkers run live.
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import math
import os
import tempfile
from pathlib import Path
from typing import Any

import yaml

from . import paths
from .twin.validator import CONFIG as TWIN_CONFIG
from .twin.validator import CheckResult, PairResult

log = logging.getLogger("mcore_orc.plan_cache")

CACHE_VERSION = "1"
CACHE_ENV = "MCORE_ORC_PLAN_CACHE"       # "0" disables plan caching globally
CACHE_DIR_ENV = "MCORE_ORC_PLAN_CACHE_DIR"

_PKG_DIR = Path(__file__).resolve().parent
_SOURCE_FILES = (
    "kinematics.py",
    "poses.py",
    "actions.py",
    "engine.py",
    "cell.py",
    "model.py",
    "interlocks.py",
    "recipes_lib.py",
    "plan_cache.py",
    "performance.py",
    "timing.py",
    "twin/validator.py",
    "twin/geometry.py",
    "twin/exclusions.py",
    "twin/selfcol.py",
    "twin/planner.py",
)
_DATA_FILES = (
    "twin/data/fork_cache.npz",
    "twin/data/step_cache.npz",
    "twin/data/b601dm_collision.npz",
    "twin/data/link_model.npz",
    "twin/data/transits.json",
    "config/plan_clearance.yaml",
)

# File-level hash memo keyed by (path_str, mtime_ns, size) so repeated fingerprint checks
# take < 1 ms while any file edit immediately invalidates and re-hashes the file.
_FILE_HASH_MEMO: dict[tuple[str, int, int], bytes] = {}


def enabled() -> bool:
    return os.environ.get(CACHE_ENV, "1") != "0"


def default_cache_dir() -> Path | None:
    d = os.environ.get(CACHE_DIR_ENV, "").strip()
    return Path(d) if d else None


def _hash_file(h: hashlib._Hash, label: str, p: Path) -> None:
    h.update(label.encode())
    h.update(b"\0")
    if not p.exists():
        h.update(b"<missing>\0")
        return
    st = p.stat()
    key = (str(p), st.st_mtime_ns, st.st_size)
    digest = _FILE_HASH_MEMO.get(key)
    if digest is None:
        fh = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                fh.update(chunk)
        digest = fh.digest()
        if len(_FILE_HASH_MEMO) > 2048:
            _FILE_HASH_MEMO.clear()
        _FILE_HASH_MEMO[key] = digest
    h.update(digest)
    h.update(b"\0")


def _referenced_cad_files() -> list[tuple[str, Path]]:
    """Every station GLB/STEP file referenced by placements.yaml + units.yaml and the ARM-WEE fork export."""
    out: list[tuple[str, Path]] = []
    root = paths.repo_root()
    reg_p = paths.units_registry()
    plc_p = paths.placements()
    if reg_p.exists() and plc_p.exists():
        reg = yaml.safe_load(reg_p.read_text()) or {}
        layout = yaml.safe_load(plc_p.read_text()) or {}
        unit_paths = {u["id"]: u["path"] for u in reg.get("units", [])}
        for uid in sorted(layout.get("units") or {}):
            e = layout["units"][uid]
            if "step" in e:
                out.append((f"step:{uid}", root / e["step"]))
            else:
                glb = root / unit_paths.get(uid, "?") / "02-design" / "cad" / "export" / f"{uid}.glb"
                if glb.exists():
                    out.append((f"glb:{uid}", glb))
    fork_glb = paths.fork_export()
    if fork_glb.exists():
        out.append(("fork_glb", fork_glb))
    arm_pts = paths.arm_points()
    if arm_pts.exists():
        out.append(("arm_points", arm_pts))
    return out


def environment_fingerprint(twin) -> str:
    """SHA-256 hex digest of every geometry, layout, config, source, and live-twin parameter."""
    h = hashlib.sha256()
    h.update(f"plan_cache_v{CACHE_VERSION}\0".encode())
    h.update(f"checker:{getattr(twin, 'checker', 'python')}\0".encode())
    from .twin.validator import plan_rules_hash
    h.update(f"plan_rules:{plan_rules_hash()}\0".encode())   # plan-mode rules (MCORE-266): margins and their code

    # On-disk layout, config, source, data, and CAD export files
    _hash_file(h, "placements", paths.placements())
    _hash_file(h, "units_registry", paths.units_registry())
    _hash_file(h, "twin_config", TWIN_CONFIG)
    for rel in _SOURCE_FILES:
        _hash_file(h, f"src:{rel}", _PKG_DIR / rel)
    for rel in _DATA_FILES:
        _hash_file(h, f"data:{rel}", _PKG_DIR / rel)
    for label, p in _referenced_cad_files():
        _hash_file(h, label, p)

    # Live in-memory twin state (catches runtime or test mutations to cfg, placements, static bodies, exclusions)
    live = {
        "exclusions": sorted(getattr(twin, "exclusions", ())),
        "self_exclusions": sorted(getattr(twin, "self_exclusions", ())),
        "cfg": getattr(twin, "cfg", {}),
        "placements": getattr(twin.geo, "placements", {}),
        "handoffs": getattr(twin.geo, "handoffs", {}),
        "static_summary": [
            [
                sb.key,
                round(float(sb.deviation), 6),
                len(sb.faces),
                [round(float(x), 4) for x in (sb.verts.min(0) if sb.articulation else sb.lo)],
                [round(float(x), 4) for x in (sb.verts.max(0) if sb.articulation else sb.hi)],
            ]
            for sb in getattr(twin, "static", ())
        ],
    }
    h.update(json.dumps(live, sort_keys=True, separators=(",", ":"), default=str).encode())
    return h.hexdigest()


def plan_cache_key(
    cell,
    steps: list[dict],
    mode,
    lot_d_mm: float,
    model,
    recipe_meta: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Return `(cache_key_sha256, env_fingerprint_sha256)` for a dry-run invocation."""
    env_fp = environment_fingerprint(cell.twin)
    m = model or cell.model
    state_payload = {
        "v": CACHE_VERSION,
        "env": env_fp,
        "mode": mode.value if hasattr(mode, "value") else str(mode),
        "lot_d_mm": round(float(lot_d_mm), 6),
        "q_start": [round(float(v), 4) for v in cell.arm.state().q_deg],
        "last_station": cell.last_station,
        "tools": sorted((n, t.location) for n, t in m.tools.items()),
        "wafers": sorted((w.id, w.location) for w in m.wafers.values()),
        "articulations": sorted(
            (k, round(float(v), 6)) for k, v in cell.twin.articulation_values.items()
        ),
        "station_state": sorted((k, v) for k, v in cell.station_state.items()),
        "run_flags": sorted((k, v) for k, v in cell.run_flags.items()),
        "steps": steps,
        "recipe": recipe_meta,
    }
    raw = json.dumps(state_payload, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest(), env_fp


# ------------------------------------------------------------------ serialization of motion cache / CheckResult
def _enc_float(v: float) -> Any:
    if math.isinf(v):
        return "-inf" if v < 0 else "inf"
    if math.isnan(v):
        return "nan"
    return v


def _dec_float(v: Any) -> float:
    if v == "-inf":
        return -math.inf
    if v == "inf":
        return math.inf
    if v == "nan":
        return math.nan
    return float(v)


def _encode_pair(p: PairResult) -> dict:
    return {
        "a": p.a,
        "b": p.b,
        "b_part": p.b_part,
        "distance_mm": _enc_float(p.distance_mm),
        "rule_mm": _enc_float(p.rule_mm),
        "status": p.status,
        "bound": p.bound,
    }


def _decode_pair(d: dict) -> PairResult:
    return PairResult(
        a=d["a"],
        b=d["b"],
        b_part=d["b_part"],
        distance_mm=_dec_float(d["distance_mm"]),
        rule_mm=_dec_float(d["rule_mm"]),
        status=d["status"],
        bound=bool(d.get("bound", False)),
    )


def _encode_check(c: CheckResult) -> dict:
    return {
        "ok": c.ok,
        "status": c.status,
        "min_by_pair": [_encode_pair(p) for p in c.min_by_pair],
        "violations": [_encode_pair(p) for p in c.violations],
        "joint_margin_deg": _enc_float(c.joint_margin_deg),
        "messages": list(c.messages),
        "tilt_max_deg": None if c.tilt_max_deg is None else _enc_float(c.tilt_max_deg),
    }


def _decode_check(d: dict) -> CheckResult:
    return CheckResult(
        ok=bool(d["ok"]),
        status=d["status"],
        min_by_pair=[_decode_pair(p) for p in d.get("min_by_pair", [])],
        violations=[_decode_pair(p) for p in d.get("violations", [])],
        joint_margin_deg=_dec_float(d.get("joint_margin_deg", 180.0)),
        messages=list(d.get("messages", [])),
        tilt_max_deg=None if d.get("tilt_max_deg") is None else _dec_float(d["tilt_max_deg"]),
    )


def _to_json_key(obj: Any) -> Any:
    if isinstance(obj, tuple):
        return {"__t__": [_to_json_key(x) for x in obj]}
    if isinstance(obj, list):
        return [_to_json_key(x) for x in obj]
    return obj


def _from_json_key(obj: Any) -> Any:
    if isinstance(obj, dict) and "__t__" in obj and len(obj) == 1:
        return tuple(_from_json_key(x) for x in obj["__t__"])
    if isinstance(obj, list):
        return [_from_json_key(x) for x in obj]
    return obj


def _encode_motion_cache(entries: dict) -> list[dict]:
    out = []
    for k, v in entries.items():
        if isinstance(v, CheckResult):
            out.append({"k": _to_json_key(k), "kind": "check", "v": _encode_check(v)})
        elif isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], CheckResult):
            out.append({"k": _to_json_key(k), "kind": "transit", "path": v[0], "v": _encode_check(v[1])})
    return out


def _decode_motion_cache(items: list[dict]) -> dict:
    out: dict = {}
    for item in items:
        k = _from_json_key(item["k"])
        if item["kind"] == "check":
            out[k] = _decode_check(item["v"])
        elif item["kind"] == "transit":
            out[k] = (item["path"], _decode_check(item["v"]))
    return out


class PlanCache:
    """In-memory + optional atomic on-disk dry-run cache."""

    def __init__(self, cache_dir: Path | None = None, max_memory: int = 128):
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        self.max_memory = max_memory
        self._mem: dict[str, dict[str, Any]] = {}

    def get(self, key: str, env_fp: str) -> tuple[dict[str, Any] | None, str]:
        """Return `(entry, source)` where `source` is `'memory'`, `'disk'`, or `'miss'`."""
        hit = self._mem.get(key)
        if hit is not None and hit.get("fingerprint") == env_fp:
            return copy.deepcopy(hit), "memory"
        if self.cache_dir is not None:
            p = self.cache_dir / f"{key}.json"
            if p.exists():
                try:
                    raw = json.loads(p.read_text())
                    if (
                        raw.get("version") == CACHE_VERSION
                        and raw.get("key") == key
                        and raw.get("fingerprint") == env_fp
                        and isinstance(raw.get("result"), dict)
                    ):
                        entry = {
                            "key": key,
                            "fingerprint": env_fp,
                            "result": raw["result"],
                            "motion_cache": _decode_motion_cache(raw.get("motion_cache", [])),
                            "transit_legs": raw.get("transit_legs", {}),
                        }
                        self._put_mem(key, entry)
                        return copy.deepcopy(entry), "disk"
                except Exception as e:  # noqa: BLE001 - corrupt cache file is ignored and recomputed
                    log.warning("ignoring corrupt plan cache entry %s: %s", p.name, e)
        return None, "miss"

    def put(
        self,
        key: str,
        env_fp: str,
        result: dict[str, Any],
        motion_cache: dict,
        transit_legs: dict,
    ) -> None:
        entry = {
            "key": key,
            "fingerprint": env_fp,
            "result": copy.deepcopy(result),
            "motion_cache": copy.deepcopy(motion_cache),
            "transit_legs": copy.deepcopy(transit_legs),
        }
        self._put_mem(key, entry)
        if self.cache_dir is not None:
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                payload = {
                    "version": CACHE_VERSION,
                    "key": key,
                    "fingerprint": env_fp,
                    "result": result,
                    "motion_cache": _encode_motion_cache(motion_cache),
                    "transit_legs": transit_legs,
                }
                data = json.dumps(payload, separators=(",", ":")).encode()
                fd, tmp_name = tempfile.mkstemp(prefix=".plan_", suffix=".tmp", dir=str(self.cache_dir))
                try:
                    with os.fdopen(fd, "wb") as f:
                        f.write(data)
                    os.replace(tmp_name, self.cache_dir / f"{key}.json")
                except Exception:
                    if os.path.exists(tmp_name):
                        os.unlink(tmp_name)
                    raise
            except Exception as e:  # noqa: BLE001 - disk cache write failure never breaks dry-run
                log.warning("failed to persist plan cache entry %s: %s", key[:16], e)

    def _put_mem(self, key: str, entry: dict[str, Any]) -> None:
        if len(self._mem) >= self.max_memory and key not in self._mem:
            self._mem.pop(next(iter(self._mem)))
        self._mem[key] = entry

    def clear(self) -> None:
        self._mem.clear()
        if self.cache_dir is not None and self.cache_dir.exists():
            for p in self.cache_dir.glob("*.json"):
                p.unlink(missing_ok=True)
