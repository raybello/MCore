"""Export a trained speed policy behind SW-ORC's ``mcore_orc.timing`` selector (``POLICY_SLOT = "rl-policy"``).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Design invariants (ADR-0025, SW-ORC design 7):
* ``"classic"`` stays the default timing and is never replaced.
* Exported weights are stored as pure-NumPy arrays (``weights.npz`` + ``policy_export.json``)
  so SW-ORC runs inference without PyTorch or Isaac Sim.
* Both ``geometry`` and ``plan_rules`` hashes are stamped into ``policy_export.json`` and
  checked at registration time — stale exports are refused.
* ``mcore_orc.timing.segment_durations`` enforces the speed-class clamp on every segment
  (``duration >= classic_duration``), and ``verify_export`` asserts the clamp and runs the
  SW-ORC twin whole-path check when available.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import sys
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from ..sources import find_repo_root
from .hashes import check_hashes, current_twin_hashes, sha256_file

ORC_PKG_REL = Path("platform/software/units/orchestrator/02-design/orc")
MIN_SPEED_FRAC = 0.05  # matches transit_env.SPEED_FLOOR (3 deg/s at 60 deg/s cap)


def _ensure_orc_on_path(repo_root: Path | None = None) -> None:
    root = (repo_root or find_repo_root()).resolve()
    orc_dir = str(root / ORC_PKG_REL)
    if orc_dir not in sys.path:
        sys.path.insert(0, orc_dir)


def _activation(x: np.ndarray, name: str) -> np.ndarray:
    if name == "elu":
        return np.where(x > 0.0, x, np.expm1(np.clip(x, -40.0, 0.0)))
    if name == "relu":
        return np.maximum(x, 0.0)
    if name == "tanh":
        return np.tanh(x)
    if name == "silu":
        return x / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))
    raise ValueError(f"Unsupported activation {name!r}")


def extract_rsl_rl_actor_weights(checkpoint_path: Path) -> dict[str, Any]:
    """Extract actor linear layers and optional obs normalizer from an RSL-RL ``model_*.pt`` checkpoint."""
    import torch  # lazy import: only needed on GPU/torch host during export

    ck = torch.load(str(checkpoint_path), map_location="cpu", weights_only=False)
    sd = ck.get("model_state_dict") or ck
    layer_indices = sorted(
        {
            int(k.split(".")[1])
            for k in sd
            if k.startswith("actor.") and k.endswith(".weight") and k.split(".")[1].isdigit()
        }
    )
    if not layer_indices:
        raise ValueError(f"No actor linear layers found in checkpoint {checkpoint_path}")

    arrays: dict[str, np.ndarray] = {}
    dims: list[tuple[int, int]] = []
    for idx, layer_i in enumerate(layer_indices):
        w = sd[f"actor.{layer_i}.weight"].detach().cpu().numpy().astype(np.float32)
        b = sd[f"actor.{layer_i}.bias"].detach().cpu().numpy().astype(np.float32)
        arrays[f"w{idx}"] = w
        arrays[f"b{idx}"] = b
        dims.append((int(w.shape[1]), int(w.shape[0])))

    has_norm = False
    for mean_key, var_key in (
        ("actor_obs_normalizer._mean", "actor_obs_normalizer._var"),
        ("actor_obs_normalizer.running_mean", "actor_obs_normalizer.running_var"),
    ):
        if mean_key in sd and var_key in sd:
            arrays["obs_mean"] = sd[mean_key].detach().cpu().numpy().reshape(-1).astype(np.float32)
            arrays["obs_var"] = sd[var_key].detach().cpu().numpy().reshape(-1).astype(np.float32)
            has_norm = True
            break

    return {
        "arrays": arrays,
        "num_layers": len(layer_indices),
        "input_dim": dims[0][0],
        "output_dim": dims[-1][1],
        "has_obs_norm": has_norm,
    }


def export_arrays(
    out_dir: Path,
    arrays: Mapping[str, np.ndarray],
    *,
    num_layers: int,
    input_dim: int,
    output_dim: int,
    has_obs_norm: bool = False,
    activation: str = "elu",
    speed_floor: float = MIN_SPEED_FRAC,
    model_id: str | None = None,
    checkpoint_sha256: str | None = None,
    slot: str = "rl-policy",
    want_hashes: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
) -> Path:
    """Write a pure-NumPy exported policy bundle (``weights.npz`` + ``policy_export.json``)."""
    if slot == "classic":
        raise ValueError("'classic' is built in and cannot be overwritten")
    hashes = dict(want_hashes) if want_hashes is not None else current_twin_hashes(repo_root)
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    weights_p = dest / "weights.npz"
    np.savez_compressed(weights_p, **dict(arrays))
    manifest = {
        "plane_item": "MCORE-266",
        "format": "mcore-rl-numpy-mlp-v1",
        "slot": slot,
        "model_id": model_id,
        "geometry": hashes["geometry"],
        "plan_rules": hashes["plan_rules"],
        "checkpoint_sha256": checkpoint_sha256,
        "weights_file": weights_p.name,
        "weights_sha256": sha256_file(weights_p),
        "num_layers": int(num_layers),
        "input_dim": int(input_dim),
        "output_dim": int(output_dim),
        "has_obs_norm": bool(has_obs_norm),
        "activation": activation,
        "speed_floor": float(speed_floor),
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    mpath = dest / "policy_export.json"
    mpath.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return mpath


def export_checkpoint(
    checkpoint_path: Path,
    out_dir: Path,
    *,
    model_id: str | None = None,
    slot: str = "rl-policy",
    activation: str = "elu",
    speed_floor: float = MIN_SPEED_FRAC,
    want_hashes: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
) -> Path:
    """Export an RSL-RL ``model_*.pt`` checkpoint to a pure-NumPy SW-ORC timing bundle."""
    ckpt = Path(checkpoint_path).resolve()
    if not ckpt.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt}")
    extracted = extract_rsl_rl_actor_weights(ckpt)
    return export_arrays(
        out_dir,
        extracted["arrays"],
        num_layers=extracted["num_layers"],
        input_dim=extracted["input_dim"],
        output_dim=extracted["output_dim"],
        has_obs_norm=extracted["has_obs_norm"],
        activation=activation,
        speed_floor=speed_floor,
        model_id=model_id,
        checkpoint_sha256=sha256_file(ckpt),
        slot=slot,
        want_hashes=want_hashes,
        repo_root=repo_root,
    )


class RlPolicyTiming:
    """``mcore_orc.timing.TimingModel`` backed by a pure-NumPy exported RL speed controller.

    Outputs a segment duration >= classic duration for every segment of a validated joint path.
    The arm driver's ``segment_durations`` independently re-enforces the classic floor clamp.
    """

    def __init__(
        self,
        export_dir: Path,
        *,
        want_hashes: Mapping[str, str] | None = None,
        repo_root: Path | None = None,
    ):
        self.export_dir = Path(export_dir).resolve()
        mpath = self.export_dir / "policy_export.json"
        if not mpath.is_file():
            raise FileNotFoundError(f"policy_export.json not found in {self.export_dir}")
        self.manifest: dict[str, Any] = json.loads(mpath.read_text(encoding="utf-8"))
        check_hashes(
            self.manifest,
            want_hashes,
            what=f"exported policy '{self.export_dir}'",
            hint="Re-export from a policy trained and gated at the current hashes (`mcore-rl export`).",
            repo_root=repo_root,
        )
        weights_p = self.export_dir / self.manifest["weights_file"]
        if sha256_file(weights_p) != self.manifest["weights_sha256"]:
            raise ValueError(f"weights file SHA-256 mismatch in {self.export_dir}")
        self._weights: dict[str, np.ndarray] = {}
        with np.load(weights_p, allow_pickle=False) as z:
            for k in z.files:
                self._weights[k] = np.asarray(z[k], dtype=np.float32)

        self.name: str = str(self.manifest.get("slot", "rl-policy"))
        mid = self.manifest.get("model_id") or self.export_dir.name
        self.description: str = (
            f"trained RL speed controller ({mid}, geometry={self.manifest['geometry']}, "
            f"rules={self.manifest['plan_rules']}; speed-class clamped >= classic)"
        )
        self._num_layers = int(self.manifest["num_layers"])
        self._input_dim = int(self.manifest["input_dim"])
        self._activation = str(self.manifest.get("activation", "elu"))
        self._speed_floor = max(MIN_SPEED_FRAC, float(self.manifest.get("speed_floor", MIN_SPEED_FRAC)))
        self._repo_root = repo_root

    def _forward(self, obs: np.ndarray) -> np.ndarray:
        x = np.asarray(obs, dtype=np.float32).reshape(-1)
        if len(x) < self._input_dim:
            x = np.pad(x, (0, self._input_dim - len(x)))
        elif len(x) > self._input_dim:
            x = x[: self._input_dim]
        if self.manifest.get("has_obs_norm") and "obs_mean" in self._weights:
            mean = self._weights["obs_mean"]
            var = self._weights["obs_var"]
            x = (x - mean) / np.sqrt(np.maximum(var, 1e-8))
        for idx in range(self._num_layers):
            x = self._weights[f"w{idx}"] @ x + self._weights[f"b{idx}"]
            if idx < self._num_layers - 1:
                x = _activation(x, self._activation)
        return x

    def _speed_fraction(self, q_a: np.ndarray, q_b: np.ndarray, progress: float, remain_rad: float) -> float:
        """Query the exported actor MLP and map the speed channel into ``[speed_floor, 1.0]``."""
        feat = np.zeros(self._input_dim, dtype=np.float32)
        q_a_arr = np.asarray(q_a, dtype=np.float32).reshape(-1)[:6]
        q_b_arr = np.asarray(q_b, dtype=np.float32).reshape(-1)[:6]
        dq = q_b_arr - q_a_arr
        n = min(6, self._input_dim)
        feat[:n] = q_a_arr[:n]
        if self._input_dim >= 12:
            feat[6:12] = dq[:6]
        if self._input_dim >= 14:
            feat[12] = float(progress)
            feat[13] = float(remain_rad)
        out = self._forward(feat)
        # Last action channel is speed in [-1, 1] -> [speed_floor, 1.0]
        raw = float(out[-1])
        if not math.isfinite(raw):
            return self._speed_floor
        frac = 0.5 * (math.tanh(raw) + 1.0)
        return float(min(1.0, max(self._speed_floor, frac)))

    def durations(self, points_rad: Sequence[np.ndarray], speed_mm_s: float, tool_model) -> list[float]:
        """Return one duration [s] per segment, always >= classic duration."""
        _ensure_orc_on_path(self._repo_root)
        from mcore_orc.timing import classic_durations

        base = classic_durations(points_rad, speed_mm_s, tool_model)
        if not base:
            return []
        seg_arcs = [float(np.max(np.abs(np.asarray(b) - np.asarray(a)))) for a, b in itertools.pairwise(points_rad)]
        total_arc = max(sum(seg_arcs), 1e-6)
        cum = 0.0
        out: list[float] = []
        for idx, (a, b) in enumerate(itertools.pairwise(points_rad)):
            frac = self._speed_fraction(a, b, cum / total_arc, max(0.0, total_arc - cum))
            cum += seg_arcs[idx]
            # Never faster than classic: divide classic duration by frac in (0, 1]
            out.append(float(base[idx] / frac))
        return out


def default_exported_policy_dir(
    model_id: str = "arm_transit/gen4/v1",
    *,
    pkg_root: Path | None = None,
) -> Path:
    """Return the committed pure-NumPy export directory for a registered model ID."""
    from .registries import model_dir

    return model_dir(model_id, pkg_root=pkg_root) / "export"


def register_exported_policy(
    export_dir: Path | None = None,
    *,
    model_id: str = "arm_transit/gen4/v1",
    want_hashes: Mapping[str, str] | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> RlPolicyTiming:
    """Register an exported policy under ``mcore_orc.timing`` (default remains ``classic``).

    When ``export_dir`` is omitted, loads the committed pure-NumPy bundle for ``model_id``
    (default ``arm_transit/gen4/v1``) directly from the repository.
    """
    _ensure_orc_on_path(repo_root)
    from mcore_orc import timing

    resolved_dir = (
        Path(export_dir)
        if export_dir is not None
        else default_exported_policy_dir(model_id, pkg_root=pkg_root)
    )
    model = RlPolicyTiming(resolved_dir, want_hashes=want_hashes, repo_root=repo_root)
    timing.register(model)
    return model


def deterministic_probe_sha256(
    export_dir: Path,
    *,
    want_hashes: Mapping[str, str] | None = None,
    repo_root: Path | None = None,
) -> str:
    """Compute a cross-platform deterministic SHA-256 over canonical MLP probe outputs.

    Evaluates the exported actor MLP (and obs normalizer when present) in ``float64`` on
    8 fixed trigonometric probe inputs and quantizes outputs to ``1e-4`` before hashing so
    BLAS / NumPy rounding differences between Windows, Linux, and macOS do not cause false
    mismatches while any weight, bias, normalizer, or architecture change alters the digest.
    """
    model = RlPolicyTiming(export_dir, want_hashes=want_hashes, repo_root=repo_root)
    dim = model._input_dim
    idx = np.arange(dim, dtype=np.float64)
    h = hashlib.sha256()
    h.update(f"mcore-probe-v2:dim={dim}:layers={model._num_layers}:act={model._activation}\n".encode())
    for k in range(8):
        x = (0.5 * np.sin(0.37 * idx + 0.71 * (k + 1)) + 0.25 * np.cos(0.19 * idx * (k + 1))).astype(np.float64)
        if model.manifest.get("has_obs_norm") and "obs_mean" in model._weights:
            mean = model._weights["obs_mean"].astype(np.float64)
            var = model._weights["obs_var"].astype(np.float64)
            x = (x - mean) / np.sqrt(np.maximum(var, 1e-8))
        for layer_i in range(model._num_layers):
            w = model._weights[f"w{layer_i}"].astype(np.float64)
            b = model._weights[f"b{layer_i}"].astype(np.float64)
            x = w @ x + b
            if layer_i < model._num_layers - 1:
                x = _activation(x, model._activation)
        quant = np.rint(np.asarray(x, dtype=np.float64) * 1e4).astype("<i8")
        h.update(quant.tobytes())
    return h.hexdigest()


def verify_exported_policy(
    export_dir: Path,
    *,
    sample_paths_deg: Sequence[Sequence[Sequence[float]]] | None = None,
    speed_mm_s: float = 250.0,
    want_hashes: Mapping[str, str] | None = None,
    verify_whole_path: bool = False,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Verify hash match, timing registration, speed-class clamp (>= classic), and optional whole-path twin check."""
    _ensure_orc_on_path(repo_root)
    from mcore_orc import kinematics as K
    from mcore_orc import timing

    model = RlPolicyTiming(export_dir, want_hashes=want_hashes, repo_root=repo_root)
    timing.register(model)
    try:
        assert timing.DEFAULT == "classic"
        assert timing.get(None).name == "classic"
        assert timing.get(model.name) is model

        stored_records: list[dict[str, Any]] = []
        if sample_paths_deg is None:
            if verify_whole_path:
                from .. import p4_spec as S

                stored_records = S.stored_legs(repo_root)
                sample_paths_deg = [leg["path"] for leg in stored_records]
            else:
                sample_paths_deg = [
                    [list(K.HUB_DEG), [10.0, -65.0, -30.0, 55.0, 5.0, 0.0], list(K.HUB_WAFER_DEG)],
                ]

        checks: list[dict[str, Any]] = []
        for idx, path_deg in enumerate(sample_paths_deg):
            t_name = stored_records[idx]["tool"] if stored_records else None
            tool = K.tool_model(None if t_name in (None, "none") else t_name)
            pts_rad = [np.radians(np.asarray(q, dtype=float)) for q in path_deg]
            classic_d = timing.classic_durations(pts_rad, speed_mm_s, tool)
            clamped_d = timing.segment_durations(model, pts_rad, speed_mm_s, tool)
            if len(clamped_d) != len(classic_d):
                raise AssertionError(f"path {idx}: duration length mismatch")
            if any(c < b - 1e-12 for c, b in zip(clamped_d, classic_d)):
                raise AssertionError(f"path {idx}: speed-class clamp violated")
            # Also verify slow_zone clamp (0.12 rad/s joint cap, MCORE-261) holds for the exported timing
            classic_sz = timing.classic_durations(pts_rad, 100.0, tool, slow_zone=True)
            clamped_sz = timing.segment_durations(model, pts_rad, 100.0, tool, slow_zone=True)
            if any(c < b - 1e-12 for c, b in zip(clamped_sz, classic_sz)):
                raise AssertionError(f"path {idx}: slow_zone 0.12 rad/s clamp violated")
            checks.append({
                "path_index": idx,
                "segments": len(clamped_d),
                "classic_total_s": round(sum(classic_d), 4),
                "policy_total_s": round(sum(clamped_d), 4),
                "clamp_holds": True,
                "slow_zone_clamp_holds": True,
            })

        whole_path_summary: dict[str, Any] | None = None
        if verify_whole_path and stored_records:
            try:
                from mcore_orc.twin.validator import Twin

                tw = Twin()
                ok_n = 0
                bad_paths: list[dict[str, Any]] = []
                for idx, leg in enumerate(stored_records):
                    tw.sync_tools(leg["loc"])
                    for k in tw.articulation_values:
                        tw.set_articulation(k, float((leg.get("arts") or {}).get(k, 0.0)))
                    t_name = None if leg["tool"] in (None, "none") else leg["tool"]
                    wafer = bool(leg["wafer"]) and t_name == "fork"
                    own = tuple(leg["own"]) if leg.get("own") else None
                    res = tw.check_path(leg["path"], t_name, wafer, own)
                    if res.status == "ok":
                        ok_n += 1
                    else:
                        bad_paths.append({"path_index": idx, "status": res.status, "tool": leg["tool"]})
                whole_path_summary = {
                    "checker": "mcore_orc.twin.Twin",
                    "paths_checked": len(stored_records),
                    "paths_ok": ok_n,
                    "paths_failed": len(bad_paths),
                    "failures": bad_paths,
                }
            except ImportError:
                whole_path_summary = {"checker": "unavailable_no_fcl", "paths_checked": 0}

        return {
            "ok": True,
            "slot": model.name,
            "default_timing": timing.DEFAULT,
            "geometry": model.manifest["geometry"],
            "plan_rules": model.manifest["plan_rules"],
            "paths_checked": len(checks),
            "checks": checks,
            "whole_path_twin": whole_path_summary,
        }
    finally:
        timing.unregister(model.name)
