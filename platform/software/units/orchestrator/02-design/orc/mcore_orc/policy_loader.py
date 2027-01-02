"""Opt-in pure-NumPy RL policy loader with registry, hash, and stage enforcement (MCORE-269).

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC Phase 7)

Design invariants (PM decisions, MCORE-269):
* **Pure-NumPy backend (`mcore-rl-numpy-mlp-v1`):** Zero PyTorch or ONNX Runtime dependencies
  on the cell PC or in CI. Single-query CPU inference runs well below 1 ms p99.
* **Opt-in only:** ``mcore_orc.timing.DEFAULT`` always remains ``"classic"``. Importing this
  module never registers ``"rl-policy"``.
* **Registry-gated loading:** Policies load strictly through ``models/<task>/registry_state.json``
  and ``models/<task>/gen<N>/<ver>/model_card.json`` after verifying:
  1. ``weights.npz`` SHA-256 against both ``policy_export.json`` and ``model_card.json``;
  2. ``policy_export.json`` LF-normalized SHA-256 and cross-platform ``deterministic_probe_sha256``;
  3. ``geometry`` hash against live ``cell.geometry_hash()`` and ``transits.json``;
  4. ``plan_rules`` hash against live ``plan_rules_hash()`` and ``transits.json`` (directly for v5,
     or v4 with a verified SHA-256 ``v4_to_v5_compatibility.json`` strict-subset certificate).
  Any mismatch refuses to load and stays on ``"classic"``.
* **Stage enforcement:** ``candidate`` models (such as ``arm_transit/gen4/v1``) may run only in
  dry-run or simulation behind an explicit ``allow_candidate_in_sim=True`` flag. Commanding real
  hardware (``simulated=False, dry_run=False``) requires ``stage == "production"`` (and active
  ``production`` entry in ``registry_state.json``).
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from . import paths
from . import timing as T

log = logging.getLogger("mcore_orc.policy_loader")

SUPPORTED_EXPORT_FORMAT = "mcore-rl-numpy-mlp-v1"
DEFAULT_TASK = "arm_transit"
MIN_SPEED_FRAC = 0.05  # matches Phase 4 SPEED_FLOOR (3 deg/s at 60 deg/s cap)
ISAAC_MODELS_REL = Path("platform/software/units/orchestrator/04-build/src/isaac-rl/models")
ISAAC_PKG_REL = Path("platform/software/units/orchestrator/04-build/src/isaac-rl")
TRANSITS_REL = Path("platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data/transits.json")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_lf_file(path: Path) -> str:
    return hashlib.sha256(paths.text_bytes(path)).hexdigest()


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


def default_models_root(repo_root: Path | None = None) -> Path:
    """Return the committed ``isaac-rl/models`` registry directory."""
    root = (repo_root or paths.repo_root()).resolve()
    return root / ISAAC_MODELS_REL


def default_transits_path(repo_root: Path | None = None) -> Path:
    """Return the committed SW-ORC ``twin/data/transits.json`` path."""
    root = (repo_root or paths.repo_root()).resolve()
    return root / TRANSITS_REL


def live_twin_hashes() -> dict[str, str]:
    """Return the live SW-ORC ``geometry`` and ``plan_rules`` hashes."""
    from .cell import geometry_hash
    from .twin.validator import plan_rules_hash

    return {"geometry": geometry_hash(), "plan_rules": plan_rules_hash()}


def compute_probe_sha256(
    weights: Mapping[str, np.ndarray],
    *,
    input_dim: int,
    num_layers: int,
    activation: str,
    has_obs_norm: bool,
) -> str:
    """Cross-platform deterministic SHA-256 over 8 canonical MLP probe inputs.

    Matches ``mcore_isaac_rl.framework.export.deterministic_probe_sha256`` bit-for-bit.
    """
    idx = np.arange(input_dim, dtype=np.float64)
    h = hashlib.sha256()
    h.update(f"mcore-probe-v2:dim={input_dim}:layers={num_layers}:act={activation}\n".encode())
    for k in range(8):
        x = (0.5 * np.sin(0.37 * idx + 0.71 * (k + 1)) + 0.25 * np.cos(0.19 * idx * (k + 1))).astype(np.float64)
        if has_obs_norm and "obs_mean" in weights:
            mean = weights["obs_mean"].astype(np.float64)
            var = weights["obs_var"].astype(np.float64)
            x = (x - mean) / np.sqrt(np.maximum(var, 1e-8))
        for layer_i in range(num_layers):
            w = weights[f"w{layer_i}"].astype(np.float64)
            b = weights[f"b{layer_i}"].astype(np.float64)
            x = w @ x + b
            if layer_i < num_layers - 1:
                x = _activation(x, activation)
        quant = np.rint(np.asarray(x, dtype=np.float64) * 1e4).astype("<i8")
        h.update(quant.tobytes())
    return h.hexdigest()


@dataclass(frozen=True)
class PolicyProvenance:
    """Immutable provenance metadata verified from ``model_card.json`` and ``registry_state.json``."""

    model_id: str
    task: str
    generation: int
    version: str
    stage: str
    export_format: str
    slot: str
    weights_sha256: str
    manifest_sha256: str
    probe_sha256: str
    geometry: str
    plan_rules: str
    trained_plan_rules: str
    compat_certificate_sha256: str | None = None
    phase6_passed: bool = False
    export_dir: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "model_id": self.model_id,
            "task": self.task,
            "generation": self.generation,
            "version": self.version,
            "stage": self.stage,
            "export_format": self.export_format,
            "slot": self.slot,
            "weights_sha256": self.weights_sha256,
            "manifest_sha256": self.manifest_sha256,
            "probe_sha256": self.probe_sha256,
            "geometry": self.geometry,
            "plan_rules": self.plan_rules,
            "trained_plan_rules": self.trained_plan_rules,
            "compat_certificate_sha256": self.compat_certificate_sha256,
            "phase6_passed": self.phase6_passed,
        }


class NumpyMlpPolicy:
    """Pure-NumPy ``mcore_orc.timing.TimingModel`` backed by ``mcore-rl-numpy-mlp-v1``.

    Evaluates the exported actor MLP directly in NumPy with zero PyTorch or ONNX Runtime
    dependencies. Exposes raw un-clamped timing proposals via ``propose_durations`` so
    ``RuntimeShield`` can inspect and audit every segment before execution.
    """

    def __init__(
        self,
        export_dir: Path,
        manifest: dict[str, Any],
        weights: dict[str, np.ndarray],
        provenance: PolicyProvenance,
    ) -> None:
        self.export_dir = Path(export_dir).resolve()
        self.manifest = dict(manifest)
        self._weights = {k: np.asarray(v, dtype=np.float32) for k, v in weights.items()}
        self.provenance = provenance
        self.name: str = str(manifest.get("slot", T.POLICY_SLOT))
        self.model_id: str = provenance.model_id
        self.stage: str = provenance.stage
        self.version: str = provenance.version
        self.description: str = (
            f"trained RL speed controller ({provenance.model_id}, stage={provenance.stage}, "
            f"format={provenance.export_format}, geometry={provenance.geometry}, "
            f"rules={provenance.plan_rules}; shielded & clamped >= classic)"
        )
        self._num_layers = int(manifest["num_layers"])
        self._input_dim = int(manifest["input_dim"])
        self._activation = str(manifest.get("activation", "elu"))
        self._has_obs_norm = bool(manifest.get("has_obs_norm", False))
        self._speed_floor = max(MIN_SPEED_FRAC, float(manifest.get("speed_floor", MIN_SPEED_FRAC)))
        self._weights_path = self.export_dir / str(manifest["weights_file"])
        # Pre-compute normalized inverse std for minimal per-call overhead (< 0.5 ms p99).
        if self._has_obs_norm and "obs_mean" in self._weights and "obs_var" in self._weights:
            self._obs_mean: np.ndarray | None = self._weights["obs_mean"]
            self._obs_inv_std: np.ndarray | None = 1.0 / np.sqrt(np.maximum(self._weights["obs_var"], 1e-8))
        else:
            self._obs_mean = None
            self._obs_inv_std = None
        self._layers: tuple[tuple[np.ndarray, np.ndarray], ...] = tuple(
            (self._weights[f"w{i}"], self._weights[f"b{i}"]) for i in range(self._num_layers)
        )
        self._feat_buf = np.zeros(self._input_dim, dtype=np.float32)

    def metadata(self) -> dict[str, Any]:
        """Structured metadata for ``GET /timings``, ``GET /status``, and telemetry frames."""
        return self.provenance.as_dict()

    def forward(self, obs: np.ndarray) -> np.ndarray:
        """Run one pure-NumPy actor MLP forward pass."""
        x = np.asarray(obs, dtype=np.float32).reshape(-1)
        if len(x) < self._input_dim:
            x = np.pad(x, (0, self._input_dim - len(x)))
        elif len(x) > self._input_dim:
            x = x[: self._input_dim]
        if self._obs_mean is not None and self._obs_inv_std is not None:
            x = (x - self._obs_mean) * self._obs_inv_std
        last = self._num_layers - 1
        for idx, (w, b) in enumerate(self._layers):
            x = w @ x + b
            if idx < last:
                x = _activation(x, self._activation)
        return x

    def infer_speed_fraction(
        self,
        q_a: np.ndarray,
        q_b: np.ndarray,
        progress: float,
        remain_rad: float,
    ) -> float:
        """Query the exported actor MLP and map the speed output into ``[speed_floor, 1.0]``."""
        feat = self._feat_buf
        feat.fill(0.0)
        q_a_arr = np.asarray(q_a, dtype=np.float32).reshape(-1)
        q_b_arr = np.asarray(q_b, dtype=np.float32).reshape(-1)
        n = min(6, self._input_dim, len(q_a_arr))
        feat[:n] = q_a_arr[:n]
        if self._input_dim >= 12 and len(q_b_arr) >= 6:
            feat[6:12] = q_b_arr[:6] - q_a_arr[:6]
        if self._input_dim >= 14:
            feat[12] = float(progress)
            feat[13] = float(remain_rad)
        out = self.forward(feat)
        raw = float(out[-1])
        if not math.isfinite(raw):
            return raw  # let RuntimeShield detect and log SHIELD_NONFINITE_OUTPUT
        frac = 0.5 * (math.tanh(raw) + 1.0)
        return float(min(1.0, max(self._speed_floor, frac)))

    def forward_batch(self, obs_batch: np.ndarray) -> np.ndarray:
        """Vectorized pure-NumPy actor MLP forward pass for shape ``[N, input_dim]`` -> ``[N, output_dim]``."""
        x = np.asarray(obs_batch, dtype=np.float32)
        if x.ndim == 1:
            x = x[None, :]
        if x.shape[1] < self._input_dim:
            x = np.pad(x, ((0, 0), (0, self._input_dim - x.shape[1])))
        elif x.shape[1] > self._input_dim:
            x = x[:, : self._input_dim]
        if self._obs_mean is not None and self._obs_inv_std is not None:
            x = (x - self._obs_mean) * self._obs_inv_std
        last = self._num_layers - 1
        for idx, (w, b) in enumerate(self._layers):
            x = x @ w.T + b
            if idx < last:
                x = _activation(x, self._activation)
        return x

    def propose_durations(
        self,
        points_rad: Sequence[np.ndarray],
        speed_mm_s: float,
        tool_model: Any,
        *,
        slow_zone: bool = False,
        classic_floor: Sequence[float] | None = None,
    ) -> tuple[list[float], float]:
        """Compute raw policy-proposed segment durations and wall-clock MLP inference time [ms]."""
        base = (
            list(classic_floor)
            if classic_floor is not None
            else T.classic_durations(points_rad, speed_mm_s, tool_model, slow_zone=slow_zone)
        )
        n_segs = len(base)
        if n_segs == 0:
            return [], 0.0
        pts = np.asarray(points_rad, dtype=np.float32)
        dq = pts[1:, :6] - pts[:-1, :6]
        seg_arcs = np.max(np.abs(dq), axis=1).astype(np.float64)
        total_arc = max(float(np.sum(seg_arcs)), 1e-6)
        cum = np.concatenate([[0.0], np.cumsum(seg_arcs[:-1])])
        feats = np.zeros((n_segs, self._input_dim), dtype=np.float32)
        n_q = min(6, self._input_dim)
        feats[:, :n_q] = pts[:-1, :n_q]
        if self._input_dim >= 12:
            feats[:, 6:12] = dq
        if self._input_dim >= 14:
            feats[:, 12] = (cum / total_arc).astype(np.float32)
            feats[:, 13] = np.maximum(0.0, total_arc - cum).astype(np.float32)

        t0 = time.perf_counter()
        raw_out = self.forward_batch(feats)[:, -1]
        inf_ms = (time.perf_counter() - t0) * 1000.0

        out: list[float] = []
        for idx, raw in enumerate(raw_out):
            r_val = float(raw)
            if not math.isfinite(r_val):
                out.append(math.nan)
                continue
            frac = min(1.0, max(self._speed_floor, 0.5 * (math.tanh(r_val) + 1.0)))
            out.append(float(base[idx] / frac))
        return out, inf_ms

    def durations(
        self,
        points_rad: Sequence[np.ndarray],
        speed_mm_s: float,
        tool_model: Any,
    ) -> list[float]:
        """``TimingModel`` protocol entry point: one duration [s] per segment."""
        durs, _ = self.propose_durations(points_rad, speed_mm_s, tool_model, slow_zone=False)
        return durs

    def verify_runtime_integrity(
        self,
        *,
        live_geometry: str,
        live_plan_rules: str,
        check_disk_weights: bool = True,
    ) -> tuple[bool, str, str]:
        """Verify weights SHA-256 and twin hashes match live checkout before use."""
        if self.provenance.geometry != live_geometry or self.provenance.plan_rules != live_plan_rules:
            return (
                False,
                "SHIELD_TWIN_HASH_MISMATCH",
                (
                    f"policy hashes ({self.provenance.geometry}/{self.provenance.plan_rules}) "
                    f"!= live ({live_geometry}/{live_plan_rules})"
                ),
            )
        if check_disk_weights:
            if not self._weights_path.is_file():
                return False, "SHIELD_WEIGHTS_HASH_MISMATCH", f"weights file missing: {self._weights_path}"
            got_sha = _sha256_file(self._weights_path)
            if got_sha != self.provenance.weights_sha256:
                return (
                    False,
                    "SHIELD_WEIGHTS_HASH_MISMATCH",
                    f"weights sha256 mismatch: expected {self.provenance.weights_sha256[:16]}, got {got_sha[:16]}",
                )
        return True, "OK", "integrity verified"


@dataclass(frozen=True)
class PolicyLoadResult:
    """Outcome of an opt-in policy load attempt (never silently replaces ``classic``)."""

    loaded: bool
    reason_code: str
    detail: str
    policy: NumpyMlpPolicy | None = None
    model_id: str | None = None
    stage: str | None = None
    fallback_timing: str = T.DEFAULT

    def as_dict(self) -> dict[str, Any]:
        return {
            "loaded": self.loaded,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "model_id": self.model_id,
            "stage": self.stage,
            "fallback_timing": self.fallback_timing,
            "provenance": self.policy.metadata() if self.policy is not None else None,
        }


def _resolve_pkg_file(rel_or_abs: str, pkg_root: Path) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (pkg_root / p)


def _check_plan_rules_with_cert(
    card: Mapping[str, Any],
    export_manifest: Mapping[str, Any],
    *,
    live_geometry: str,
    live_plan_rules: str,
    pkg_root: Path,
) -> tuple[bool, str, str, str | None]:
    """Verify ``plan_rules`` matches live directly (v5) or via a verified v4->v5 compatibility certificate."""
    card_pr = str(card.get("plan_rules") or "")
    exp_pr = str(export_manifest.get("plan_rules") or "")
    trained = card.get("trained_at_hashes") or {}
    trained_pr = str(trained.get("plan_rules") or card_pr)

    # Case 1: direct v5 match with identical training hash
    if card_pr == live_plan_rules and exp_pr == live_plan_rules and trained_pr == live_plan_rules:
        return True, "OK", "direct plan_rules hash match", None

    # Case 2: v4-trained policy bridged to live v5 via SHA-256 verified compatibility certificate
    compat = card.get("plan_rules_compatibility")
    if not isinstance(compat, Mapping):
        return (
            False,
            "PLAN_RULES_HASH_MISMATCH",
            (
                f"plan_rules mismatch (card={card_pr!r}, export={exp_pr!r}, trained={trained_pr!r}, "
                f"live={live_plan_rules!r}) and no plan_rules_compatibility certificate"
            ),
            None,
        )

    cert_uri = compat.get("certificate_uri")
    cert_sha_want = compat.get("certificate_sha256")
    if not cert_uri or not cert_sha_want:
        return False, "COMPAT_CERT_INVALID", "plan_rules_compatibility missing certificate_uri or certificate_sha256", None

    cert_path = _resolve_pkg_file(str(cert_uri), pkg_root)
    if not cert_path.is_file():
        return False, "COMPAT_CERT_INVALID", f"compatibility certificate not found: {cert_path}", None

    cert_sha_got = _sha256_lf_file(cert_path)
    if cert_sha_got != cert_sha_want:
        return (
            False,
            "COMPAT_CERT_INVALID",
            f"compatibility certificate sha256 mismatch: expected {cert_sha_want[:16]}, got {cert_sha_got[:16]}",
            None,
        )

    try:
        cert = json.loads(cert_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return False, "COMPAT_CERT_INVALID", f"unreadable compatibility certificate: {exc}", None

    ok_fields = (
        cert.get("certified") is True
        and cert.get("strict_subset") is True
        and compat.get("strict_subset") is True
        and cert.get("model_id") == card.get("model_id")
        and cert.get("geometry") == live_geometry
        and compat.get("geometry") == live_geometry
        and cert.get("from_plan_rules") == trained_pr
        and compat.get("from_plan_rules") == trained_pr
        and cert.get("to_plan_rules") == live_plan_rules
        and compat.get("to_plan_rules") == live_plan_rules
        and card_pr in (live_plan_rules, trained_pr)
        and exp_pr in (live_plan_rules, trained_pr)
    )
    if not ok_fields:
        return (
            False,
            "COMPAT_CERT_INVALID",
            (
                f"compatibility certificate fields do not bridge ({trained_pr} -> {live_plan_rules}) "
                f"at geometry {live_geometry}"
            ),
            None,
        )
    return True, "OK", f"verified v4->v5 compatibility certificate ({cert_sha_got[:16]})", cert_sha_got


def load_registered_policy(
    *,
    task: str = DEFAULT_TASK,
    model_id: str | None = None,
    simulated: bool = True,
    dry_run: bool = False,
    allow_candidate_in_sim: bool = False,
    register: bool = False,
    models_root: Path | None = None,
    transits_path: Path | None = None,
    live_geometry: str | None = None,
    live_plan_rules: str | None = None,
    repo_root: Path | None = None,
) -> PolicyLoadResult:
    """Verify and load a registered pure-NumPy RL policy strictly through the model registry.

    Any hash, manifest, registry, or stage violation refuses to load, leaves
    ``mcore_orc.timing.DEFAULT == "classic"``, and returns ``PolicyLoadResult(loaded=False, ...)``.
    """
    root = (repo_root or paths.repo_root()).resolve()
    mroot = (models_root or default_models_root(root)).resolve()
    pkg_root = mroot.parent
    tpath = (transits_path or default_transits_path(root)).resolve()

    if live_geometry is None or live_plan_rules is None:
        live = live_twin_hashes()
        live_geometry = live_geometry or live["geometry"]
        live_plan_rules = live_plan_rules or live["plan_rules"]

    # 1. Verify live transits.json hashes match the live twin before loading any policy
    if not tpath.is_file():
        return PolicyLoadResult(
            loaded=False,
            reason_code="TRANSITS_HASH_MISMATCH",
            detail=f"transits.json not found at {tpath}; staying on classic",
        )
    try:
        transits = json.loads(tpath.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return PolicyLoadResult(
            loaded=False,
            reason_code="TRANSITS_HASH_MISMATCH",
            detail=f"transits.json unreadable: {exc}; staying on classic",
        )
    if transits.get("geometry") != live_geometry or transits.get("plan_rules") != live_plan_rules:
        return PolicyLoadResult(
            loaded=False,
            reason_code="TRANSITS_HASH_MISMATCH",
            detail=(
                f"transits.json hashes ({transits.get('geometry')}/{transits.get('plan_rules')}) "
                f"do not match live twin ({live_geometry}/{live_plan_rules}); staying on classic"
            ),
        )

    # 2. Load registry_state.json
    reg_path = mroot / task / "registry_state.json"
    if not reg_path.is_file():
        return PolicyLoadResult(
            loaded=False,
            reason_code="REGISTRY_MISSING",
            detail=f"registry_state.json not found at {reg_path}; staying on classic",
        )
    try:
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return PolicyLoadResult(
            loaded=False,
            reason_code="REGISTRY_MISSING",
            detail=f"registry_state.json unreadable: {exc}; staying on classic",
        )

    active = reg.get("active") or {}
    active_prod = active.get("production")
    active_cand = active.get("candidate")

    # Resolve model_id from registry_state.json if not explicitly given
    target_id = model_id
    if target_id is None:
        if active_prod:
            target_id = str(active_prod)
        elif active_cand:
            target_id = str(active_cand)
        else:
            return PolicyLoadResult(
                loaded=False,
                reason_code="MODEL_NOT_ACTIVE",
                detail=f"no active production or candidate model in {reg_path}; staying on classic",
            )

    parts = target_id.split("/")
    if len(parts) != 3 or parts[0] != task:
        return PolicyLoadResult(
            loaded=False,
            reason_code="MODEL_NOT_ACTIVE",
            detail=f"invalid model_id {target_id!r} for task {task!r}; staying on classic",
            model_id=target_id,
        )

    card_path = mroot / parts[0] / parts[1] / parts[2] / "model_card.json"
    if not card_path.is_file():
        return PolicyLoadResult(
            loaded=False,
            reason_code="REGISTRY_MISSING",
            detail=f"model_card.json not found for {target_id!r} at {card_path}; staying on classic",
            model_id=target_id,
        )
    try:
        card = json.loads(card_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return PolicyLoadResult(
            loaded=False,
            reason_code="LOAD_ERROR",
            detail=f"model_card.json unreadable for {target_id!r}: {exc}; staying on classic",
            model_id=target_id,
        )

    stage = str(card.get("stage") or "")
    if card.get("model_id") != target_id:
        return PolicyLoadResult(
            loaded=False,
            reason_code="MODEL_NOT_ACTIVE",
            detail=f"model_card.json model_id {card.get('model_id')!r} != {target_id!r}; staying on classic",
            model_id=target_id,
            stage=stage,
        )

    # 3. Enforce registry active state and hardware vs simulation stage gating
    if stage == "production":
        if active_prod != target_id:
            return PolicyLoadResult(
                loaded=False,
                reason_code="MODEL_NOT_ACTIVE",
                detail=f"{target_id!r} is not the active production model in registry_state.json; staying on classic",
                model_id=target_id,
                stage=stage,
            )
        p6 = card.get("phase6_validation") or {}
        if p6.get("passed") is not True:
            return PolicyLoadResult(
                loaded=False,
                reason_code="MODEL_NOT_ACTIVE",
                detail=f"production model {target_id!r} lacks passed phase6_validation; staying on classic",
                model_id=target_id,
                stage=stage,
            )
    elif stage == "candidate":
        if active_cand != target_id:
            return PolicyLoadResult(
                loaded=False,
                reason_code="MODEL_NOT_ACTIVE",
                detail=f"{target_id!r} is not the active candidate model in registry_state.json; staying on classic",
                model_id=target_id,
                stage=stage,
            )
        if not (simulated or dry_run):
            return PolicyLoadResult(
                loaded=False,
                reason_code="STAGE_NOT_PRODUCTION",
                detail=(
                    f"model {target_id!r} is at stage 'candidate'; commanding real hardware requires "
                    "stage 'production' (no model is production yet); staying on classic"
                ),
                model_id=target_id,
                stage=stage,
            )
        if not allow_candidate_in_sim:
            return PolicyLoadResult(
                loaded=False,
                reason_code="CANDIDATE_FLAG_REQUIRED",
                detail=(
                    f"candidate model {target_id!r} requires explicit allow_candidate_in_sim=True "
                    "opt-in flag even in simulation/dry-run; staying on classic"
                ),
                model_id=target_id,
                stage=stage,
            )
    else:
        return PolicyLoadResult(
            loaded=False,
            reason_code="STAGE_NOT_PRODUCTION" if not (simulated or dry_run) else "MODEL_NOT_ACTIVE",
            detail=f"model {target_id!r} has stage {stage!r} (not loadable); staying on classic",
            model_id=target_id,
            stage=stage,
        )

    # 4. Verify export metadata & format
    export_meta = card.get("export")
    if not isinstance(export_meta, Mapping):
        return PolicyLoadResult(
            loaded=False,
            reason_code="LOAD_ERROR",
            detail=f"model {target_id!r} has no export block in model_card.json; staying on classic",
            model_id=target_id,
            stage=stage,
        )
    exp_fmt = str(export_meta.get("format") or "")
    if exp_fmt != SUPPORTED_EXPORT_FORMAT:
        return PolicyLoadResult(
            loaded=False,
            reason_code="UNSUPPORTED_FORMAT",
            detail=f"unsupported export format {exp_fmt!r} (expected {SUPPORTED_EXPORT_FORMAT!r}); staying on classic",
            model_id=target_id,
            stage=stage,
        )
    slot = str(export_meta.get("slot") or "")
    if slot != T.POLICY_SLOT or slot == T.DEFAULT:
        return PolicyLoadResult(
            loaded=False,
            reason_code="LOAD_ERROR",
            detail=f"invalid export slot {slot!r} (expected {T.POLICY_SLOT!r}); staying on classic",
            model_id=target_id,
            stage=stage,
        )

    exp_manifest_path = _resolve_pkg_file(str(export_meta.get("uri") or ""), pkg_root)
    if not exp_manifest_path.is_file():
        return PolicyLoadResult(
            loaded=False,
            reason_code="MANIFEST_HASH_MISMATCH",
            detail=f"policy_export.json not found at {exp_manifest_path}; staying on classic",
            model_id=target_id,
            stage=stage,
        )
    got_man_sha = _sha256_lf_file(exp_manifest_path)
    want_man_sha = str(export_meta.get("manifest_sha256") or "")
    if got_man_sha != want_man_sha:
        return PolicyLoadResult(
            loaded=False,
            reason_code="MANIFEST_HASH_MISMATCH",
            detail=(
                f"policy_export.json sha256 mismatch: expected {want_man_sha[:16]}, "
                f"got {got_man_sha[:16]}; staying on classic"
            ),
            model_id=target_id,
            stage=stage,
        )

    try:
        exp_manifest = json.loads(exp_manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return PolicyLoadResult(
            loaded=False,
            reason_code="LOAD_ERROR",
            detail=f"policy_export.json unreadable: {exc}; staying on classic",
            model_id=target_id,
            stage=stage,
        )

    # 5. Verify geometry hash (card + export vs live)
    if card.get("geometry") != live_geometry or exp_manifest.get("geometry") != live_geometry:
        return PolicyLoadResult(
            loaded=False,
            reason_code="GEOMETRY_HASH_MISMATCH",
            detail=(
                f"geometry hash mismatch (card={card.get('geometry')!r}, "
                f"export={exp_manifest.get('geometry')!r}, live={live_geometry!r}); staying on classic"
            ),
            model_id=target_id,
            stage=stage,
        )

    # 6. Verify plan_rules hash (direct v5 OR verified v4->v5 compatibility certificate)
    pr_ok, pr_code, pr_msg, cert_sha = _check_plan_rules_with_cert(
        card,
        exp_manifest,
        live_geometry=live_geometry,
        live_plan_rules=live_plan_rules,
        pkg_root=pkg_root,
    )
    if not pr_ok:
        return PolicyLoadResult(
            loaded=False,
            reason_code=pr_code,
            detail=f"{pr_msg}; staying on classic",
            model_id=target_id,
            stage=stage,
        )

    # 7. Verify weights.npz SHA-256 against BOTH model_card.json and policy_export.json
    weights_path = exp_manifest_path.parent / str(exp_manifest.get("weights_file") or "weights.npz")
    if not weights_path.is_file():
        return PolicyLoadResult(
            loaded=False,
            reason_code="WEIGHTS_HASH_MISMATCH",
            detail=f"weights file not found: {weights_path}; staying on classic",
            model_id=target_id,
            stage=stage,
        )
    got_w_sha = _sha256_file(weights_path)
    want_w_card = str(export_meta.get("weights_sha256") or "")
    want_w_exp = str(exp_manifest.get("weights_sha256") or "")
    if got_w_sha != want_w_card or got_w_sha != want_w_exp:
        return PolicyLoadResult(
            loaded=False,
            reason_code="WEIGHTS_HASH_MISMATCH",
            detail=(
                f"weights.npz sha256 mismatch (got {got_w_sha[:16]}, card={want_w_card[:16]}, "
                f"export={want_w_exp[:16]}); staying on classic"
            ),
            model_id=target_id,
            stage=stage,
        )

    # 8. Load NumPy weights and verify deterministic probe digest
    try:
        weights: dict[str, np.ndarray] = {}
        with np.load(weights_path, allow_pickle=False) as z:
            for k in z.files:
                weights[k] = np.asarray(z[k], dtype=np.float32)
    except Exception as exc:  # noqa: BLE001
        return PolicyLoadResult(
            loaded=False,
            reason_code="LOAD_ERROR",
            detail=f"failed to load weights.npz: {exc}; staying on classic",
            model_id=target_id,
            stage=stage,
        )

    got_probe = compute_probe_sha256(
        weights,
        input_dim=int(exp_manifest["input_dim"]),
        num_layers=int(exp_manifest["num_layers"]),
        activation=str(exp_manifest.get("activation", "elu")),
        has_obs_norm=bool(exp_manifest.get("has_obs_norm", False)),
    )
    want_probe = str(export_meta.get("deterministic_probe_sha256") or "")
    if want_probe and got_probe != want_probe:
        return PolicyLoadResult(
            loaded=False,
            reason_code="PROBE_HASH_MISMATCH",
            detail=(
                f"deterministic probe sha256 mismatch (expected {want_probe[:16]}, "
                f"got {got_probe[:16]}); staying on classic"
            ),
            model_id=target_id,
            stage=stage,
        )

    trained = card.get("trained_at_hashes") or {}
    p6 = card.get("phase6_validation") or {}
    prov = PolicyProvenance(
        model_id=target_id,
        task=str(card.get("task", task)),
        generation=int(card.get("generation", 0)),
        version=str(card.get("version", "")),
        stage=stage,
        export_format=exp_fmt,
        slot=slot,
        weights_sha256=got_w_sha,
        manifest_sha256=got_man_sha,
        probe_sha256=got_probe,
        geometry=live_geometry,
        plan_rules=live_plan_rules,
        trained_plan_rules=str(trained.get("plan_rules") or live_plan_rules),
        compat_certificate_sha256=cert_sha,
        phase6_passed=bool(p6.get("passed", False)),
        export_dir=str(exp_manifest_path.parent),
    )
    policy = NumpyMlpPolicy(exp_manifest_path.parent, exp_manifest, weights, prov)
    if register:
        T.register(policy)
        log.info(
            "Registered opt-in policy %s (stage=%s, weights=%s, %s); default stays '%s'",
            prov.model_id,
            prov.stage,
            prov.weights_sha256[:12],
            pr_msg,
            T.DEFAULT,
        )
    return PolicyLoadResult(
        loaded=True,
        reason_code="OK",
        detail=f"loaded {prov.model_id} (stage={prov.stage}; {pr_msg})",
        policy=policy,
        model_id=prov.model_id,
        stage=prov.stage,
    )
