"""Resumable stage-graph pipeline for ``mcore-rl``.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Run directory layout (Proposal §2.1):
    runs/<task>/<experiment>/<run-id>/
        config.resolved.yaml
        manifest.json
        stages.json
        events.log
        metrics.jsonl
        checkpoints/
        gate/

Every stage checks the checkout's ``(geometry, plan_rules)`` hashes before doing work and
refuses stale runs, stores, or models. Resuming with ``--run-id`` skips completed stages
and continues training from the latest checkpoint.
"""
from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .. import p4_spec as S
from ..sources import find_repo_root
from .data_ops import plan_store, summarize_store
from .doctor import doctor_passed, format_doctor_report, run_doctor
from .export import export_checkpoint, verify_exported_policy
from .hashes import (
    check_hashes,
    check_jsonl_hashes,
    current_twin_hashes,
    git_info,
    lock_sha256,
    sha256_file,
    sha256_lf_file,
)
from .lifecycle import (
    capture_hardware_info,
    parse_lockfile_versions,
    usd_manifest_sha256,
)
from .registries import (
    get_task,
    register_model,
    resolve_model,
    resolve_store,
)
from .runtime import (
    DEFAULT_ISAAC_PY,
    DEFAULT_ORC_PY,
    EventLogger,
    gpu_lock,
    is_windows,
    run_win_python,
    run_wsl_python,
    wsl_path,
)
from .schema import DEFAULT_STAGES, load_experiment

PKG_ROOT = Path(__file__).resolve().parents[2]
BENCH_REL = Path("platform/software/units/orchestrator/04-build/src/twin-native/bench")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def runs_root(pkg_root: Path | None = None) -> Path:
    return (pkg_root or PKG_ROOT) / "runs"


def run_dir_for(task: str, experiment: str, run_id: str, pkg_root: Path | None = None) -> Path:
    return runs_root(pkg_root) / task / experiment / run_id


def _isaac_python() -> Path:
    if is_windows() and DEFAULT_ISAAC_PY.is_file():
        return DEFAULT_ISAAC_PY
    return Path(sys.executable)


def _orc_python() -> Path:
    if is_windows() and DEFAULT_ORC_PY.is_file():
        return DEFAULT_ORC_PY
    return Path(sys.executable)


# ------------------------------------------------------------------ Stage state machine
def load_stages(run_dir: Path, stage_names: list[str] | None = None) -> dict[str, dict[str, Any]]:
    sp = run_dir / "stages.json"
    if sp.is_file():
        return json.loads(sp.read_text(encoding="utf-8"))
    names = list(stage_names or DEFAULT_STAGES)
    return {
        name: {
            "status": "pending",
            "started_at": None,
            "finished_at": None,
            "wall_s": None,
            "summary": {},
            "error": None,
        }
        for name in names
    }


def save_stages(run_dir: Path, stages: dict[str, dict[str, Any]]) -> None:
    (run_dir / "stages.json").write_text(json.dumps(stages, indent=2) + "\n", encoding="utf-8")


def init_or_resume_run(
    resolved: dict[str, Any],
    *,
    run_id: str | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[Path, dict[str, Any], dict[str, dict[str, Any]]]:
    """Create a new run directory or resume an existing one, enforcing twin-hash equality."""
    root = (repo_root or find_repo_root()).resolve()
    pkg = (pkg_root or PKG_ROOT).resolve()
    hashes = current_twin_hashes(root)
    task = resolved["_resolved"]["task_canonical"]
    rid = run_id or default_run_id()
    rdir = run_dir_for(task, resolved["name"], rid, pkg)
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "checkpoints").mkdir(exist_ok=True)
    (rdir / "gate").mkdir(exist_ok=True)

    mpath = rdir / "manifest.json"
    if mpath.is_file():
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
        check_hashes(
            manifest,
            hashes,
            what=f"run '{task}/{resolved['name']}/{rid}'",
            hint=(
                "Start a new run-id at the current geometry/rules hashes; "
                "old runs cannot be resumed across hash changes."
            ),
            repo_root=root,
        )
        stages = load_stages(rdir, resolved["stages"])
        # Ensure any newly added stage exists in stages.json
        for name in resolved["stages"]:
            stages.setdefault(
                name,
                {
                    "status": "pending",
                    "started_at": None,
                    "finished_at": None,
                    "wall_s": None,
                    "summary": {},
                    "error": None,
                },
            )
        save_stages(rdir, stages)
        return rdir, manifest, stages

    gi = git_info(root)
    manifest = {
        "plane_item": "MCORE-266",
        "run_id": rid,
        "task": task,
        "experiment": resolved["name"],
        "generation": resolved["generation"],
        "geometry": hashes["geometry"],
        "plan_rules": hashes["plan_rules"],
        "git_sha": gi["sha"],
        "git_dirty": gi["dirty"],
        "lock_sha256": lock_sha256(pkg),
        "isaac_versions": parse_lockfile_versions(pkg),
        "hardware": capture_hardware_info(),
        "usd_manifest_sha256": usd_manifest_sha256(pkg),
        "train_seed": resolved["training"]["seed"],
        "gate_seed": resolved["gate"]["seed"],
        "parent_model": resolved.get("parent_model"),
        "allow_prior_parent_hash": bool(resolved.get("allow_prior_parent_hash", False)),
        "parent_model_hashes": None,
        "input_stores": {},
        "overrides": resolved["_resolved"]["overrides"],
        "created_at": _now_iso(),
    }
    (rdir / "config.resolved.yaml").write_text(yaml.safe_dump(resolved, sort_keys=False), encoding="utf-8")
    mpath.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    stages = load_stages(rdir, resolved["stages"])
    save_stages(rdir, stages)
    return rdir, manifest, stages


# ------------------------------------------------------------------ Gate math (CPU-tested)
def evaluate_gate_verdict(
    gen: int,
    gate_mode: str,
    summary_payload: Mapping[str, Any],
    *,
    allow_smoke_bar: bool = False,
    exclude_test_only: Sequence[str] = (),
) -> dict[str, Any]:
    """Compute the authoritative pass/fail verdict from a gate summary payload.

    Reads exit thresholds from ``p4_spec.GATES[gen]`` (never lowered).
    """
    bar = dict(S.GATES[gen])
    excluded = list(exclude_test_only)
    if gate_mode == "split":
        passed = bool(summary_payload.get("gate_passed", False))
        policy_gated = summary_payload.get("policy_gated") or {}
        policy_block = summary_payload.get("policy") or {}
        succ = float(policy_gated.get("final_success", policy_gated.get("gpu_success", 0.0)))
        nat_red = int((policy_block.get("native") or {}).get("red", 0))
        drops = int(policy_block.get("drop", 0))
        p_only = int((summary_payload.get("paired") or {}).get("policy_only_fail", 0))
        if not allow_smoke_bar:
            passed = passed and succ >= bar["success"] and nat_red == 0 and drops == 0
            if gen == 4:
                passed = passed and p_only == 0 and bool(summary_payload.get("cycle_faster_than_control", False))
        return {
            "passed": bool(passed),
            "mode": "split",
            "exit_bar": bar,
            "allow_smoke_bar": allow_smoke_bar,
            "excluded_test_only": excluded,
            "metrics": {
                "gated_success": succ,
                "total_success": policy_block.get("total_success"),
                "goal_deliveries": policy_block.get("goal_deliveries"),
                "goal_delivery_episodes": policy_block.get("goal_delivery_episodes"),
                "vac_loss_safe_stops": policy_block.get("vac_loss_safe_stops"),
                "vac_loss_episodes": policy_block.get("vac_loss_episodes"),
                "gpu_only_flags": int((policy_block.get("native") or {}).get("gpu_only_flags", 0)),
                "native_red": nat_red,
                "drop": drops,
                "policy_only_fail": p_only,
                "cycle_faster_than_control": summary_payload.get("cycle_faster_than_control"),
            },
        }

    if gate_mode == "gpu":
        eps = int(summary_payload.get("episodes", 0))
        succ = float(summary_payload.get("gpu_success", 0.0))
        red = int(summary_payload.get("gpu_red", 0))
        drops = int(summary_payload.get("drop", 0))
        passed = (eps > 0 and red == 0 and drops == 0) if allow_smoke_bar else (
            eps > 0 and succ >= bar["success"] and red == 0 and drops == 0
        )
        return {
            "passed": bool(passed),
            "mode": "gpu",
            "exit_bar": bar,
            "allow_smoke_bar": allow_smoke_bar,
            "excluded_test_only": excluded,
            "metrics": {"episodes": eps, "gpu_success": succ, "gpu_red": red, "drop": drops},
        }

    # Native gate (default)
    eps = int(summary_payload.get("episodes", 0))
    misses = int(summary_payload.get("misses", 0))
    unresolved = int(summary_payload.get("unresolved", 0))
    if allow_smoke_bar:
        passed = eps > 0 and misses == 0 and unresolved == 0
    else:
        passed = eps > 0 and S.gate_passed(gen, dict(summary_payload)) and misses == 0 and unresolved == 0
    return {
        "passed": bool(passed),
        "mode": "native",
        "exit_bar": bar,
        "allow_smoke_bar": allow_smoke_bar,
        "excluded_test_only": excluded,
        "metrics": {
            "episodes": eps,
            "success": float(summary_payload.get("success", 0.0)),
            "goal_deliveries": summary_payload.get("goal_deliveries"),
            "goal_delivery_episodes": summary_payload.get("goal_delivery_episodes"),
            "vac_loss_safe_stops": summary_payload.get("vac_loss_safe_stops"),
            "vac_loss_episodes": summary_payload.get("vac_loss_episodes"),
            "gpu_success": float(summary_payload.get("gpu_success", 0.0)),
            "gpu_only_flags": int((summary_payload.get("gpu_only_flags") or {}).get("count", 0)),
            "collision": float(summary_payload.get("collision", 1.0)),
            "drop": float(summary_payload.get("drop", 1.0)),
            "misses": misses,
            "unresolved": unresolved,
            "min_margin_mm": summary_payload.get("min_margin_mm"),
            "cycle_s_mean": summary_payload.get("cycle_s_mean"),
        },
    }


def apply_test_only_exclusions(
    episodes: list[dict[str, Any]],
    exclude_ids: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Partition episodes into ``(scored, excluded)`` by pair/source ID prefix."""
    if not exclude_ids:
        return list(episodes), []
    excl_set = set(exclude_ids)
    scored: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for ep in episodes:
        pair = ep.get("pair") or str(ep.get("source", "")).split(":")[0]
        if pair in excl_set or ep.get("source") in excl_set:
            excluded.append(ep)
        else:
            scored.append(ep)
    return scored, excluded


# ------------------------------------------------------------------ Stage executors
def _env_cli_flags(resolved: dict[str, Any]) -> list[str]:
    """Translate ``env.*`` YAML keys into ``p4_eval.py`` CLI arguments."""
    env_cfg = resolved.get("env") or {}
    dr = env_cfg.get("dr") or {}
    drive = env_cfg.get("drive") or {}
    gp = env_cfg.get("gate_profile") or {}
    vac = env_cfg.get("vacuum") or {}
    flags: list[str] = []

    def add_bool(val: bool | None, flag: str) -> None:
        if val is not None:
            flags.extend([flag, "on" if val else "off"])

    def add_val(val: Any, flag: str) -> None:
        if val is not None:
            flags.extend([flag, str(val)])

    add_bool(dr.get("ff_error"), "--ff-error")
    add_bool(dr.get("plant_dr"), "--plant-dr")
    add_val(dr.get("ff_scale_fixed"), "--ff-scale")
    add_val(dr.get("mu_override"), "--mu")

    add_val(drive.get("corner_dv"), "--corner-dv")
    add_bool(drive.get("settle"), "--settle")
    add_val(drive.get("settle_v"), "--settle-v")
    add_val(drive.get("int_mode"), "--int-mode")
    add_val(drive.get("int_leak"), "--int-leak")
    add_bool(drive.get("gcorr"), "--gcorr")
    add_val(drive.get("speed_floor"), "--speed-floor")
    if drive.get("strict_corners"):
        flags.append("--strict-corners")
    if float(drive.get("dwell_s") or 0.0) > 0.0:
        flags.extend(["--dwell-s", str(drive["dwell_s"])])
    if float(drive.get("post_hold_s") or 0.0) > 0.0:
        flags.extend(["--post-hold-s", str(drive["post_hold_s"])])

    add_val(gp.get("mode"), "--gate-mode")
    add_val(gp.get("scale_mm"), "--gate-scale")
    add_val(gp.get("refine_mm"), "--gate-refine")
    add_val(gp.get("self_bound"), "--gate-self")

    add_val(vac.get("mode"), "--vac-mode")
    add_val(vac.get("hold_s"), "--vac-hold-s")
    return flags


def _stage_doctor(
    rdir: Path, resolved: dict[str, Any], manifest: dict[str, Any], ev: EventLogger, pkg: Path, root: Path
) -> dict[str, Any]:
    results = run_doctor(repo_root=root, pkg_root=pkg, cpu_only=not is_windows())
    report = format_doctor_report(results)
    (rdir / "doctor.txt").write_text(report + "\n", encoding="utf-8")
    if not doctor_passed(results):
        raise RuntimeError("mcore-rl doctor failed:\n" + report)
    return {"checks": len(results), "passed": True}


def _stage_data(
    rdir: Path, resolved: dict[str, Any], manifest: dict[str, Any], ev: EventLogger, pkg: Path, root: Path
) -> dict[str, Any]:
    task = resolved["_resolved"]["task_canonical"]
    data_cfg = resolved["data"]
    hashes = current_twin_hashes(root)
    log = rdir / "data.log"

    # Optional auto-planning for train store if absent
    tp = data_cfg.get("train_plan")
    if tp is not None:
        sid = tp["store_id"]
        try:
            resolve_store(task, sid, want_hashes=hashes, verify_rows=False, pkg_root=pkg, repo_root=root)
        except FileNotFoundError:
            ev.emit("data", "plan_train_start", {"store_id": sid, "mode": tp["mode"], "n": tp["n"]})
            if tp["mode"] == "near":
                raise RuntimeError(
                    "train_plan.mode='near' requires an explicit held-out store; run `mcore-rl data near`."
                )
            plan_store(
                task=task,
                store_id=sid,
                split="train",
                mode=tp["mode"],
                n=tp["n"],
                seed=tp["seed"],
                workers=tp["workers"],
                for_gen=tp.get("for_gen"),
                apply_band=bool(tp.get("apply_band", False)),
                register=True,
                log_path=log,
                pkg_root=pkg,
                repo_root=root,
            )
            ev.emit("data", "plan_train_done", {"store_id": sid})

    # Resolve & hash-verify every training store
    store_summaries: dict[str, Any] = {}
    for sid in data_cfg.get("train_stores") or []:
        sm, files = resolve_store(task, sid, want_hashes=hashes, verify_rows=True, pkg_root=pkg, repo_root=root)
        store_summaries[sid] = {
            "content_hash": sm.content_hash,
            "geometry": sm.geometry,
            "plan_rules": sm.plan_rules,
            "ok_rows": sm.counts.get("ok_rows"),
            "files": [str(f) for f in files],
        }

    # Resolve held-out store if registered (non-'fresh')
    held_id = data_cfg.get("heldout_store")
    if held_id and held_id != "fresh":
        sm, files = resolve_store(task, held_id, want_hashes=hashes, verify_rows=True, pkg_root=pkg, repo_root=root)
        store_summaries[f"heldout:{held_id}"] = {
            "content_hash": sm.content_hash,
            "geometry": sm.geometry,
            "plan_rules": sm.plan_rules,
            "ok_rows": sm.counts.get("ok_rows"),
            "files": [str(f) for f in files],
        }

    manifest["input_stores"] = store_summaries
    (rdir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"stores": list(store_summaries)}


def _latest_checkpoint(ckpt_dir: Path) -> Path | None:
    ckpts = sorted(ckpt_dir.glob("model_*.pt"), key=lambda p: int(p.stem.split("_")[1]))
    return ckpts[-1] if ckpts else None


def _resolve_parent_weights(resolved: dict[str, Any], manifest: dict[str, Any], pkg: Path, root: Path) -> Path | None:
    parent_id = resolved.get("parent_model")
    if not parent_id:
        return None
    allow_prior = bool(resolved.get("allow_prior_parent_hash", False))
    card, wpath = resolve_model(
        parent_id,
        allow_prior_hash=allow_prior,
        verify_weights=True,
        pkg_root=pkg,
        repo_root=root,
    )
    if wpath is None:
        raise FileNotFoundError(f"Parent model '{parent_id}' has no local weights file at {card.weights_uri!r}")
    manifest["parent_model_hashes"] = {
        "geometry": card.geometry,
        "plan_rules": card.plan_rules,
        "checkpoint_sha256": card.checkpoint_sha256,
    }
    return wpath


def _stage_train(
    rdir: Path, resolved: dict[str, Any], manifest: dict[str, Any], ev: EventLogger, pkg: Path, root: Path
) -> dict[str, Any]:
    tr = resolved["training"]
    target_iters = int(tr["iterations"])
    if target_iters <= 0:
        return {"skipped": True, "reason": "training.iterations == 0"}

    task = resolved["_resolved"]["task_canonical"]
    hashes = current_twin_hashes(root)
    train_files: list[Path] = []
    for sid in resolved["data"].get("train_stores") or []:
        _, files = resolve_store(task, sid, want_hashes=hashes, verify_rows=True, pkg_root=pkg, repo_root=root)
        train_files.extend(files)
    if not train_files:
        raise RuntimeError("training.iterations > 0 requires at least one store in data.train_stores")

    parent_ckpt = _resolve_parent_weights(resolved, manifest, pkg, root)
    (rdir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    ckpt_dir = rdir / "checkpoints"
    state_p = rdir / "state.json"
    ppo_override_p = rdir / "ppo_overrides.json"
    ppo_override_p.write_text(
        json.dumps({"ppo": resolved["_resolved"]["ppo"], "lagrangian": resolved["_resolved"]["lagrangian"]}, indent=2),
        encoding="utf-8",
    )

    chunk = int(tr["chunk_size"])
    max_gpu_h = float(tr["max_gpu_hours"])
    py = _isaac_python()

    while True:
        state = json.loads(state_p.read_text(encoding="utf-8")) if state_p.exists() else {"iteration": 0, "gpu_s": 0.0}
        done = int(state.get("iteration", 0))
        gpu_h = float(state.get("gpu_s", 0.0)) / 3600.0
        if done >= target_iters:
            break
        if gpu_h >= max_gpu_h:
            ev.emit("train", "budget_cap_reached", {"iteration": done, "gpu_hours": round(gpu_h, 4), "cap": max_gpu_h})
            break
        step_iters = min(chunk, target_iters - done)
        args = [
            "scripts/p4_train.py",
            "--gen",
            str(resolved["generation"]),
            "--iterations",
            str(step_iters),
            "--run",
            str(rdir),
            "--ckpt-dir",
            str(ckpt_dir),
            "--num_envs",
            str(tr["num_envs"]),
            "--seed",
            str(tr["seed"]),
            "--ppo-json",
            str(ppo_override_p),
            "--store",
            *[str(p) for p in train_files],
        ]
        if parent_ckpt is not None and done == 0 and _latest_checkpoint(ckpt_dir) is None:
            args += ["--init", str(parent_ckpt)]

        chunk_log = rdir / f"chunk_{done}.log"
        ev.emit("train", "chunk_start", {"from_iter": done, "step_iters": step_iters})
        with gpu_lock(manifest["run_id"], repo_root=root, event_log=ev):
            run_win_python(py, args, cwd=pkg, repo_root=root, log_path=chunk_log)
        text = chunk_log.read_text(encoding="utf-8", errors="replace")
        if "chunk done" not in text:
            raise RuntimeError(f"Training chunk at iter {done} did not finish cleanly; see {chunk_log}")
        state = (
            json.loads(state_p.read_text(encoding="utf-8"))
            if state_p.exists()
            else {"iteration": done + step_iters, "gpu_s": 0.0}
        )
        gpu_done = round(state.get("gpu_s", 0.0) / 3600.0, 4)
        ev.emit("train", "chunk_done", {"iteration": state["iteration"], "gpu_hours": gpu_done})

    final_state = json.loads(state_p.read_text(encoding="utf-8")) if state_p.exists() else {}
    latest = _latest_checkpoint(ckpt_dir)
    return {
        "iterations": int(final_state.get("iteration", 0)),
        "gpu_hours": round(float(final_state.get("gpu_s", 0.0)) / 3600.0, 4),
        "checkpoint": latest.name if latest else None,
    }


def _stage_gate(
    rdir: Path,
    resolved: dict[str, Any],
    manifest: dict[str, Any],
    ev: EventLogger,
    pkg: Path,
    root: Path,
    *,
    ckpt_override: Path | None = None,
    mode_override: str | None = None,
) -> dict[str, Any]:
    task = resolved["_resolved"]["task_canonical"]
    gen = int(resolved["generation"])
    gate_cfg = resolved["gate"]
    mode = mode_override or gate_cfg["mode"]
    hashes = current_twin_hashes(root)

    # Resolve checkpoint to evaluate
    ckpt = ckpt_override or _latest_checkpoint(rdir / "checkpoints")
    if ckpt is None:
        ckpt = _resolve_parent_weights(resolved, manifest, pkg, root)
        (rdir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if ckpt is None or not ckpt.is_file():
        raise FileNotFoundError(f"No checkpoint found for gate (checked {rdir / 'checkpoints'} and parent_model)")

    gdir = rdir / "gate"
    gdir.mkdir(parents=True, exist_ok=True)
    log = gdir / "gate.log"
    held = gdir / "heldout.jsonl"
    held_summary_p = gdir / "heldout_summary.json"

    # 1. Held-out store: resolve registered store OR plan fresh in WSL (single verified native twin)
    held_id = resolved["data"].get("heldout_store")
    if held_id and held_id != "fresh":
        _, hfiles = resolve_store(task, held_id, want_hashes=hashes, verify_rows=True, pkg_root=pkg, repo_root=root)
        if not held.exists():
            lines = []
            for hf in hfiles:
                lines.append(hf.read_text(encoding="utf-8").rstrip("\n"))
            held.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        hp = resolved["data"].get("heldout_plan") or {}
        if not held.exists():
            plan_mode = hp.get("mode") or ("gen0" if gen == 0 else "plan")
            n_held_plan = int(hp.get("n") or {0: 300, 2: 900}.get(gen, 200))
            h_seed = int(hp.get("seed", gate_cfg["seed"]))
            h_workers = int(hp.get("workers", gate_cfg["workers"]))
            for_gen = hp.get("for_gen", gen)
            ev.emit("gate", "plan_heldout_start", {"mode": plan_mode, "n": n_held_plan, "seed": h_seed})
            plan_store(
                task=task,
                store_id=hp.get("store_id") or f"_gate_{manifest['run_id']}",
                split="heldout",
                mode=plan_mode,
                n=n_held_plan,
                seed=h_seed,
                workers=h_workers,
                for_gen=for_gen if plan_mode == "plan" else None,
                no_stored=bool(hp.get("no_stored", False)),
                no_recipe=bool(hp.get("no_recipe", False)),
                out_file=held,
                register=bool(hp.get("store_id")),
                log_path=log,
                pkg_root=pkg,
                repo_root=root,
            )
            ev.emit("gate", "plan_heldout_done", {"heldout": str(held)})

    check_jsonl_hashes([held], hashes)
    if not held_summary_p.exists():
        summarize_store([held], json_out=held_summary_p, log_path=log, repo_root=root)

    n_held_ok = sum(
        1
        for ln in held.read_text(encoding="utf-8").splitlines()
        if ln.strip() and json.loads(ln).get("status") == "ok"
    )
    if n_held_ok == 0:
        raise RuntimeError(f"Held-out store {held} has 0 'ok' rows")

    gen_spec = S.generation(gen)
    eps = int(gate_cfg["episodes"] or (S.EVAL_EPISODES[gen] if gen_spec.dr else n_held_ok))
    seed = int(gate_cfg["seed"])
    workers = int(gate_cfg["workers"])
    env_flags = _env_cli_flags(resolved)
    py = _isaac_python()
    bench_w = wsl_path(root / BENCH_REL)

    if mode == "split":
        topp = gdir / "topp.json"
        if not topp.exists():
            ev.emit("gate", "topp_start", {"legs": n_held_ok})
            with gpu_lock(manifest["run_id"], repo_root=root, event_log=ev):
                run_win_python(
                    py,
                    ["scripts/p4_baseline.py", "--gen", str(gen), "--store", str(held), "--out", str(topp)],
                    cwd=pkg,
                    repo_root=root,
                    log_path=log,
                )
            ev.emit("gate", "topp_done", {})

        keep = f"{2 * n_held_ok},{gate_cfg['keep_traj_margin_mm']}"
        for arm_name, extra in (("policy", []), ("control", ["--baseline", str(topp), "--strict-corners"])):
            sub = gdir / arm_name
            sub.mkdir(exist_ok=True)
            if not (sub / "episodes.json").exists():
                ev.emit("gate", f"eval_{arm_name}_start", {"episodes": eps})
                with gpu_lock(manifest["run_id"], repo_root=root, event_log=ev):
                    run_win_python(
                        py,
                        [
                            "scripts/p4_eval.py",
                            "--gen", str(gen),
                            "--ckpt", str(ckpt),
                            "--episodes", str(eps),
                            "--seed", str(seed),
                            "--out", str(sub),
                            "--store", str(held),
                            "--keep-traj", keep,
                            *env_flags,
                            *extra,
                        ],
                        cwd=pkg,
                        repo_root=root,
                        log_path=log,
                    )
                ev.emit("gate", f"eval_{arm_name}_done", {})

        for arm_name in ("policy", "control"):
            sub = gdir / arm_name
            if not (sub / "native.json").exists():
                ev.emit("gate", f"native_{arm_name}_start", {"workers": workers})
                run_wsl_python(
                    [
                        f"{bench_w}/policy_eval.py",
                        wsl_path(sub / "episodes.json"),
                        "--json", wsl_path(sub / "native.json"),
                        "--workers", str(workers),
                        "--store", wsl_path(held),
                    ],
                    repo_root=root,
                    log_path=log,
                )
                ev.emit("gate", f"native_{arm_name}_done", {})

        # Summarize split gate (using p4_gate_split.summarize)
        sys.path.insert(0, str(pkg / "scripts"))
        import p4_gate_split  # noqa: E402

        excl_list = list(gate_cfg.get("exclude_test_only") or [])
        split_res = p4_gate_split.summarize(gdir, gen, n_held_ok, exclude_test_only=excl_list)
        split_res["geometry"] = hashes["geometry"]
        split_res["plan_rules"] = hashes["plan_rules"]
        verdict = evaluate_gate_verdict(
            gen,
            "split",
            split_res,
            allow_smoke_bar=bool(gate_cfg.get("allow_smoke_bar", False)),
            exclude_test_only=excl_list,
        )
        split_res["verdict"] = verdict
        (gdir / "split_gate.json").write_text(json.dumps(split_res, indent=2) + "\n", encoding="utf-8")
        gate_out = {
            "plane_item": "MCORE-266",
            "mode": "split",
            "gen": gen,
            "ckpt": str(ckpt),
            "ckpt_sha256": sha256_file(ckpt),
            "geometry": hashes["geometry"],
            "plan_rules": hashes["plan_rules"],
            "split": split_res,
            "passed": verdict["passed"],
            "verdict": verdict,
        }
        (gdir / "gate.json").write_text(json.dumps(gate_out, indent=2) + "\n", encoding="utf-8")
        if not verdict["passed"]:
            raise RuntimeError(f"Split gate FAILED for Gen {gen}: {json.dumps(verdict['metrics'])}")
        return verdict

    # GPU or Native gate
    if not (gdir / "episodes.json").exists():
        ev.emit("gate", "eval_start", {"episodes": eps, "mode": mode})
        with gpu_lock(manifest["run_id"], repo_root=root, event_log=ev):
            run_win_python(
                py,
                [
                    "scripts/p4_eval.py",
                    "--gen", str(gen),
                    "--ckpt", str(ckpt),
                    "--episodes", str(eps),
                    "--seed", str(seed),
                    "--out", str(gdir),
                    "--store", str(held),
                    *env_flags,
                ],
                cwd=pkg,
                repo_root=root,
                log_path=log,
            )
        ev.emit("gate", "eval_done", {})

    if mode == "gpu":
        ep_data = json.loads((gdir / "episodes.json").read_text(encoding="utf-8"))
        scored, excluded = apply_test_only_exclusions(
            ep_data["episodes"], list(gate_cfg.get("exclude_test_only") or [])
        )
        gpu_summary = {
            "episodes": len(scored),
            "excluded_test_only": len(excluded),
            "gpu_success": round(
                sum(
                    e["outcome"]["success"] > 0
                    and e["outcome"]["violation"] <= 0
                    and e["outcome"]["red"] <= 0
                    and e["outcome"]["drop"] <= 0
                    and e["outcome"]["slip_fail"] <= 0
                    for e in scored
                )
                / max(1, len(scored)),
                5,
            ),
            "gpu_red": sum(e["outcome"]["red"] > 0 for e in scored),
            "drop": sum(e["outcome"]["drop"] > 0 for e in scored),
        }
        verdict = evaluate_gate_verdict(
            gen,
            "gpu",
            gpu_summary,
            allow_smoke_bar=bool(gate_cfg.get("allow_smoke_bar", False)),
            exclude_test_only=list(gate_cfg.get("exclude_test_only") or []),
        )
        gate_out = {
            "plane_item": "MCORE-266",
            "mode": "gpu",
            "gen": gen,
            "ckpt": str(ckpt),
            "ckpt_sha256": sha256_file(ckpt),
            "geometry": hashes["geometry"],
            "plan_rules": hashes["plan_rules"],
            "gpu": gpu_summary,
            "passed": verdict["passed"],
            "verdict": verdict,
        }
        (gdir / "gate.json").write_text(json.dumps(gate_out, indent=2) + "\n", encoding="utf-8")
        if not verdict["passed"]:
            raise RuntimeError(f"GPU gate FAILED for Gen {gen}: {json.dumps(verdict['metrics'])}")
        return verdict

    # Native gate: tracking + WSL policy_eval.py
    if not (gdir / "tracking.json").exists():
        ev.emit("gate", "tracking_start", {})
        with gpu_lock(manifest["run_id"], repo_root=root, event_log=ev):
            run_win_python(
                py,
                [
                    "scripts/p4_tracking.py",
                    "--compute", str(gdir / "episodes.json"),
                    "--gen", str(gen),
                    "--out", str(gdir / "tracking.json"),
                ],
                cwd=pkg,
                repo_root=root,
                log_path=log,
            )
        ev.emit("gate", "tracking_done", {})

    if not (gdir / "native.json").exists():
        ev.emit("gate", "native_eval_start", {"workers": workers})
        run_wsl_python(
            [
                f"{bench_w}/policy_eval.py",
                wsl_path(gdir / "episodes.json"),
                "--json", wsl_path(gdir / "native.json"),
                "--workers", str(workers),
                "--store", wsl_path(held),
            ],
            repo_root=root,
            log_path=log,
        )
        ev.emit("gate", "native_eval_done", {})

    nat_doc = json.loads((gdir / "native.json").read_text(encoding="utf-8"))
    check_hashes(nat_doc, hashes, what=f"native gate report '{gdir / 'native.json'}'", repo_root=root)
    nat = nat_doc["summary"]
    hs = json.loads(held_summary_p.read_text(encoding="utf-8"))
    verdict = evaluate_gate_verdict(
        gen,
        "native",
        nat,
        allow_smoke_bar=bool(gate_cfg.get("allow_smoke_bar", False)),
        exclude_test_only=list(gate_cfg.get("exclude_test_only") or []),
    )
    gate_out = {
        "plane_item": "MCORE-266",
        "mode": "native",
        "gen": gen,
        "ckpt": str(ckpt),
        "ckpt_sha256": sha256_file(ckpt),
        "geometry": hashes["geometry"],
        "plan_rules": hashes["plan_rules"],
        "native": nat,
        "heldout": hs,
        "passed": verdict["passed"],
        "verdict": verdict,
    }
    (gdir / "gate.json").write_text(json.dumps(gate_out, indent=2) + "\n", encoding="utf-8")
    if not verdict["passed"]:
        raise RuntimeError(f"Native gate FAILED for Gen {gen}: {json.dumps(verdict['metrics'])}")
    return verdict


def _stage_publish(
    rdir: Path, resolved: dict[str, Any], manifest: dict[str, Any], ev: EventLogger, pkg: Path, root: Path
) -> dict[str, Any]:
    pub = resolved["publish"]
    if not pub.get("enabled"):
        return {"skipped": True}
    gen = int(resolved["generation"])
    slot = pub.get("run_slot") or f"gen{gen}"
    out_dir = pkg / "runs" / "p4" / slot
    gdir = rdir / "gate"
    has_eval = (gdir / "native.json").exists() or (
        (gdir / "split_gate.json").exists() and (gdir / "policy" / "native.json").exists()
    )
    if has_eval and (rdir / "metrics.jsonl").exists():
        run_win_python(
            _orc_python(),
            [
                "scripts/p4_publish_run.py",
                "--gen", str(gen),
                "--run", str(rdir),
                "--eval", str(gdir),
                "--out", str(out_dir),
            ],
            cwd=pkg,
            repo_root=root,
            log_path=rdir / "publish.log",
        )
    reg = pub.get("register_model")
    card_id = None
    if reg:
        task = resolved["_resolved"]["task_canonical"]
        card_id = f"{task}/gen{gen}/{reg['version']}"
        ckpt = _latest_checkpoint(rdir / "checkpoints") or _resolve_parent_weights(resolved, manifest, pkg, root)
        if ckpt is None:
            raise FileNotFoundError("Cannot register model: no checkpoint found")
        gate_json = (
            json.loads((gdir / "gate.json").read_text(encoding="utf-8"))
            if (gdir / "gate.json").exists()
            else {}
        )
        st = json.loads((rdir / "state.json").read_text(encoding="utf-8")) if (rdir / "state.json").exists() else {}
        trained_at = manifest.get("parent_model_hashes") if int(resolved["training"]["iterations"]) == 0 else None
        resolved_cfg_p = rdir / "config.resolved.yaml"
        exp_rel = str((resolved.get("_resolved") or {}).get("experiment_path") or "").replace("\\", "/") or None
        cfg_sha = sha256_lf_file(resolved_cfg_p) if resolved_cfg_p.is_file() else None
        raw_stores = manifest.get("input_stores") or {}
        norm_stores: dict[str, Any] | None = {}
        for skey, smeta in raw_stores.items():
            role = "heldout" if skey.startswith("heldout:") else "train"
            sid = skey.removeprefix("heldout:")
            norm_stores[sid] = {
                "content_hash": smeta["content_hash"],
                "role": role,
                "geometry": smeta["geometry"],
                "plan_rules": smeta["plan_rules"],
                "ok_rows": smeta.get("ok_rows"),
            }
        if not norm_stores:
            norm_stores = None
        scorecard_p = out_dir / "gate.json"
        if not scorecard_p.is_file():
            scorecard_p = gdir / "gate.json"
        scorecard_uri: str | None = None
        scorecard_sha: str | None = None
        if scorecard_p.is_file():
            try:
                scorecard_uri = scorecard_p.resolve().relative_to(pkg.resolve()).as_posix()
            except ValueError:
                scorecard_uri = scorecard_p.as_posix()
            scorecard_sha = sha256_lf_file(scorecard_p)
        run_man_p = out_dir / "manifest.json"
        run_man_uri = f"runs/p4/{slot}/manifest.json" if run_man_p.is_file() else None
        parent_sha = (manifest.get("parent_model_hashes") or {}).get("checkpoint_sha256")
        register_model(
            card_id,
            ckpt,
            gate_results=gate_json.get("verdict") or gate_json.get("native") or {},
            training_gpu_hours=float(st.get("gpu_s", 0.0)) / 3600.0,
            iterations=int(st.get("iteration", 0)),
            parent_model=resolved.get("parent_model"),
            parent_checkpoint_sha256=parent_sha,
            trained_at_hashes=trained_at,
            git_commit=manifest.get("git_sha"),
            run_id=manifest.get("run_id"),
            run_manifest_uri=run_man_uri,
            experiment_config=exp_rel,
            config_sha256=cfg_sha,
            lock_sha256_val=manifest.get("lock_sha256") or lock_sha256(pkg),
            isaac_versions=manifest.get("isaac_versions") or parse_lockfile_versions(pkg),
            seeds={
                "train": int(manifest.get("train_seed", resolved["training"]["seed"])),
                "gate": int(manifest.get("gate_seed", resolved["gate"]["seed"])),
            },
            hardware=manifest.get("hardware") or capture_hardware_info(),
            usd_manifest_sha256=manifest.get("usd_manifest_sha256") or usd_manifest_sha256(pkg),
            input_stores=norm_stores,
            scorecard_uri=scorecard_uri,
            scorecard_sha256=scorecard_sha,
            notes=str(reg.get("notes", "")),
            pkg_root=pkg,
            repo_root=root,
        )
    return {"published_dir": str(out_dir), "model_id": card_id}


def _stage_render(
    rdir: Path, resolved: dict[str, Any], manifest: dict[str, Any], ev: EventLogger, pkg: Path, root: Path
) -> dict[str, Any]:
    rcfg = resolved["render"]
    if not rcfg.get("cpu") and not rcfg.get("gifs"):
        return {"skipped": True}
    if rcfg.get("cpu"):
        run_win_python(
            _orc_python(), ["scripts/p4_render_all.py", "--cpu"], cwd=pkg, repo_root=root, log_path=rdir / "render.log"
        )
    if rcfg.get("gifs"):
        with gpu_lock(manifest["run_id"], repo_root=root, event_log=ev):
            run_win_python(
                _isaac_python(),
                ["scripts/p4_render_all.py", "--gifs"],
                cwd=pkg,
                repo_root=root,
                log_path=rdir / "render.log",
            )
    return {"cpu": bool(rcfg.get("cpu")), "gifs": bool(rcfg.get("gifs"))}


def _stage_export(
    rdir: Path, resolved: dict[str, Any], manifest: dict[str, Any], ev: EventLogger, pkg: Path, root: Path
) -> dict[str, Any]:
    ecfg = resolved["export"]
    if not ecfg.get("enabled"):
        return {"skipped": True}
    ckpt = _latest_checkpoint(rdir / "checkpoints") or _resolve_parent_weights(resolved, manifest, pkg, root)
    if ckpt is None:
        raise FileNotFoundError("Cannot export policy: no checkpoint found")
    export_dir = rdir / "export"
    export_checkpoint(
        ckpt,
        export_dir,
        model_id=manifest.get("experiment"),
        slot=str(ecfg.get("slot", "rl-policy")),
        repo_root=root,
    )
    verification = None
    if ecfg.get("verify_whole_path", True):
        verification = verify_exported_policy(export_dir, verify_whole_path=True, repo_root=root)
    return {"export_dir": str(export_dir), "verification": verification}


STAGE_HANDLERS: dict[str, Callable[..., dict[str, Any]]] = {
    "doctor": _stage_doctor,
    "data": _stage_data,
    "train": _stage_train,
    "gate": _stage_gate,
    "publish": _stage_publish,
    "render": _stage_render,
    "export": _stage_export,
}


def run_pipeline(
    experiment_path: Path,
    *,
    run_id: str | None = None,
    overrides: list[str] | None = None,
    from_stage: str | None = None,
    to_stage: str | None = None,
    handlers: Mapping[str, Callable[..., dict[str, Any]]] | None = None,
    pkg_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Run an experiment's stage graph end-to-end, resuming from the last finished stage."""
    root = (repo_root or find_repo_root()).resolve()
    pkg = (pkg_root or PKG_ROOT).resolve()
    resolved = load_experiment(experiment_path, overrides=overrides, repo_root=root)
    get_task(resolved["task"])  # ensure registered
    rdir, manifest, stages = init_or_resume_run(resolved, run_id=run_id, pkg_root=pkg, repo_root=root)
    ev = EventLogger(rdir / "events.log")

    stage_list = list(resolved["stages"])
    if from_stage:
        if from_stage not in stage_list:
            raise ValueError(f"--from {from_stage!r} not in stages {stage_list}")
        stage_list = stage_list[stage_list.index(from_stage):]
    if to_stage:
        if to_stage not in stage_list:
            raise ValueError(f"--to {to_stage!r} not in stages {stage_list}")
        stage_list = stage_list[: stage_list.index(to_stage) + 1]

    dispatch = dict(STAGE_HANDLERS)
    if handlers:
        dispatch.update(handlers)

    ev.emit("pipeline", "start", {"run_id": manifest["run_id"], "stages": stage_list})
    for name in stage_list:
        cur = stages[name]
        if cur["status"] == "done":
            ev.emit(name, "resume_skip_done", {})
            continue
        cur["status"] = "running"
        cur["started_at"] = _now_iso()
        cur["error"] = None
        save_stages(rdir, stages)
        ev.emit(name, "stage_start", {})
        t0 = time.monotonic()
        try:
            summary = dispatch[name](rdir, resolved, manifest, ev, pkg, root)
        except Exception as exc:
            cur["status"] = "failed"
            cur["finished_at"] = _now_iso()
            cur["wall_s"] = round(time.monotonic() - t0, 2)
            cur["error"] = str(exc)
            save_stages(rdir, stages)
            ev.emit(name, "stage_failed", {"error": str(exc), "wall_s": cur["wall_s"]})
            raise
        cur["wall_s"] = round(time.monotonic() - t0, 2)
        cur["finished_at"] = _now_iso()
        cur["summary"] = summary or {}
        cur["status"] = "skipped" if (summary or {}).get("skipped") else "done"
        save_stages(rdir, stages)
        ev.emit(name, "stage_done", {"status": cur["status"], "wall_s": cur["wall_s"]})

    ev.emit("pipeline", "done", {"run_id": manifest["run_id"]})
    return {
        "run_dir": str(rdir),
        "run_id": manifest["run_id"],
        "manifest": manifest,
        "stages": stages,
    }


# ------------------------------------------------------------------ Status reporting
def get_run_status(run_dir: Path) -> dict[str, Any]:
    """Inspect a run directory and report stage progress, iteration, ETA, and last metrics."""
    rdir = Path(run_dir).resolve()
    manifest = json.loads((rdir / "manifest.json").read_text(encoding="utf-8"))
    stages = json.loads((rdir / "stages.json").read_text(encoding="utf-8")) if (rdir / "stages.json").exists() else {}
    resolved = (
        yaml.safe_load((rdir / "config.resolved.yaml").read_text(encoding="utf-8"))
        if (rdir / "config.resolved.yaml").exists()
        else {}
    )

    active_stage = next((k for k, v in stages.items() if v["status"] == "running"), None)
    failed_stage = next((k for k, v in stages.items() if v["status"] == "failed"), None)
    state = json.loads((rdir / "state.json").read_text(encoding="utf-8")) if (rdir / "state.json").exists() else {}
    target_iters = int((resolved.get("training") or {}).get("iterations", 0))
    done_iters = int(state.get("iteration", 0))
    gpu_s = float(state.get("gpu_s", 0.0))

    last_metric: dict[str, Any] = {}
    mp = rdir / "metrics.jsonl"
    if mp.is_file():
        lines = [ln for ln in mp.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            last_metric = json.loads(lines[-1])

    eta_min: float | None = None
    if target_iters > done_iters > 0 and gpu_s > 0.0:
        sec_per_it = gpu_s / done_iters
        eta_min = round((target_iters - done_iters) * sec_per_it / 60.0, 1)

    last_event: dict[str, Any] = {}
    ep = rdir / "events.log"
    if ep.is_file():
        lines = [ln for ln in ep.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            last_event = json.loads(lines[-1])

    return {
        "run_dir": str(rdir),
        "run_id": manifest.get("run_id"),
        "task": manifest.get("task"),
        "experiment": manifest.get("experiment"),
        "generation": manifest.get("generation"),
        "geometry": manifest.get("geometry"),
        "plan_rules": manifest.get("plan_rules"),
        "active_stage": active_stage,
        "failed_stage": failed_stage,
        "stages": {k: {"status": v["status"], "wall_s": v.get("wall_s")} for k, v in stages.items()},
        "iteration": done_iters,
        "target_iterations": target_iters,
        "gpu_hours": round(gpu_s / 3600.0, 4),
        "eta_min": eta_min,
        "last_metric": {
            k: last_metric[k]
            for k in ("it", "success", "collision", "drop", "lambda", "reward_mean", "cycle_s")
            if k in last_metric
        },
        "last_event": last_event,
    }


def list_runs(pkg_root: Path | None = None) -> list[Path]:
    """List framework run directories containing ``manifest.json`` and ``stages.json``."""
    root = runs_root(pkg_root)
    if not root.is_dir():
        return []
    return sorted(p.parent for p in root.glob("*/*/*/stages.json"))


def format_status(st: dict[str, Any]) -> str:
    stage_bits = " ".join(f"{k}:{v['status']}" for k, v in st["stages"].items())
    lines = [
        f"Run: {st['task']}/{st['experiment']}/{st['run_id']} (Gen {st['generation']})",
        f"Hashes: geometry={st['geometry']} plan_rules={st['plan_rules']}",
        f"Stages: {stage_bits}",
        f"Training: iter {st['iteration']}/{st['target_iterations']} · GPU {st['gpu_hours']} h"
        + (f" · ETA {st['eta_min']} min" if st["eta_min"] is not None else ""),
    ]
    if st["last_metric"]:
        m = ", ".join(f"{k}={v}" for k, v in st["last_metric"].items())
        lines.append(f"Last metric: {m}")
    if st["last_event"]:
        ev = st["last_event"]
        lines.append(f"Last event: [{ev.get('ts')}] {ev.get('stage')}.{ev.get('event')}")
    return "\n".join(lines)
