#!/usr/bin/env python3
"""Publish a Phase 4 generation's run summary into the repository (MCORE-266): what CI re-renders the docs from.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

From a run directory (``.work/p4/gen<g>``, git-excluded: checkpoints, TensorBoard, full logs) and its native-checked
evaluation, writes ``runs/p4/gen<g>/`` (committed, small):

* ``metrics.jsonl`` - every training iteration (reward, cost, lambda, success, termination causes, goal error ...);
* ``eval_summary.json`` - the native-checked evaluation summary and one compact verdict row per episode;
* ``rollouts.json`` - up to 8 evaluated episodes with their joint trajectories (the rollout GIF);
* ``manifest.json`` - reproducibility: generation spec, PPO config, seeds, commands, checkpoint name and SHA-256,
  git commit, GPU-hours.

    python scripts/p4_publish_run.py --gen 0 --run .work/p4/gen0 --eval .work/p4/gen0/eval
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))

ROW_KEYS = ("env", "source", "tool", "wafer", "vacuum", "vac_loss", "mu_s", "steps", "duration_s", "native_status",
            "native_worst", "intervals", "bisected", "subsamples", "misses", "breaches", "unresolved", "max_arc_mm",
            "min_margin_mm", "collision", "violation", "drop", "slip_fail", "success", "pair", "ref_s", "plan_s",
            "vac_limit", "tilt_at_loss", "tilt_rate_at_loss", "cmd_status", "cmd_violation", "cmd_min_margin_mm")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gen", type=int, required=True)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--eval", type=Path, required=True, help="directory with episodes.json and native.json")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--other-runs", type=Path, nargs="*", default=[],
                    help="earlier attempts of this generation (state.json): their GPU-hours are reported too")
    a = ap.parse_args()
    from p4_rollout_gif import pick

    from mcore_isaac_rl import p4_spec as S
    from mcore_isaac_rl.framework.hashes import current_twin_hashes
    hashes = current_twin_hashes()

    out = a.out or PKG / "runs" / "p4" / f"gen{a.gen}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.jsonl").write_text((a.run / "metrics.jsonl").read_text())
    split_p = a.eval / "split_gate.json"
    is_split = split_p.exists() and (a.eval / "policy" / "native.json").exists()
    eval_src = (a.eval / "policy") if is_split else a.eval
    eps = json.loads((eval_src / "episodes.json").read_text())
    nat = json.loads((eval_src / "native.json").read_text())
    split_doc = json.loads(split_p.read_text()) if is_split else None
    rows = [{k: r.get(k) for k in ROW_KEYS} for r in nat["episodes"]]
    gate_doc = json.loads((a.eval / "gate.json").read_text()) if (a.eval / "gate.json").exists() else {}
    if split_doc is not None:
        gate_passed = bool(gate_doc.get("passed", split_doc.get("gate_passed", False)))
        pg = split_doc.get("policy_gated") or {}
        pb = split_doc.get("policy") or {}
        summary_out = dict(nat["summary"])
        summary_out["split_episodes"] = pb.get("episodes")
        summary_out["split_gated_success"] = pg.get("final_success", pg.get("gpu_success"))
        summary_out["split_total_success"] = pb.get("total_success")
        summary_out["goal_deliveries"] = pb.get("goal_deliveries", summary_out.get("goal_deliveries"))
        summary_out["goal_delivery_episodes"] = pb.get(
            "goal_delivery_episodes", summary_out.get("goal_delivery_episodes")
        )
        summary_out["vac_loss_safe_stops"] = pb.get("vac_loss_safe_stops", summary_out.get("vac_loss_safe_stops"))
        summary_out["vac_loss_episodes"] = pb.get("vac_loss_episodes", summary_out.get("vac_loss_episodes"))
    else:
        gate_passed = bool(gate_doc.get("passed", S.gate_passed(a.gen, nat["summary"])))
        summary_out = nat["summary"]
    (out / "eval_summary.json").write_text(json.dumps({"plane_item": "MCORE-266", "gen": a.gen,
                                                       "geometry": nat.get("geometry", hashes["geometry"]),
                                                       "plan_rules": nat.get("plan_rules", hashes["plan_rules"]),
                                                       "gate_mode": "split" if is_split else "native",
                                                       "meta": nat["meta"],
                                                       "checker": nat["checker"], "summary": summary_out,
                                                       "gate": S.GATES[a.gen],
                                                       "gate_passed": gate_passed,
                                                       "episodes": rows}, indent=0))
    for name in ("heldout_summary.json", "tracking.json", "gate_check.json", "split_gate.json", "gate.json"):
        if (a.eval / name).exists():
            (out / name).write_text((a.eval / name).read_text())
    eps_with_traj = [e for e in eps["episodes"] if e.get("traj")]
    sel = pick(eps_with_traj, nat, 8)
    keep = []
    for i in sel:   # rollouts.json stays small: the executed path at <= 60 Hz, no per-substep command logs
        e = dict(eps_with_traj[i])
        st = max(1, round(0.0167 / float(e.get("dt", 0.05))))
        if st > 1:
            e["traj"] = e["traj"][::st] + ([e["traj"][-1]] if (len(e["traj"]) - 1) % st else [])
            e["dt"] = float(e["dt"]) * st
        for k in ("traj_cmd", "traj_s", "traj_off"):
            e.pop(k, None)
        keep.append(e)
    (out / "rollouts.json").write_text(json.dumps({"meta": eps["meta"], "episodes": keep}))
    ck = Path(nat["meta"]["ckpt"])
    sha = hashlib.sha256(ck.read_bytes()).hexdigest() if ck.exists() else None
    state = json.loads((a.run / "state.json").read_text())
    git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=PKG).stdout.strip()
    run_man = json.loads((a.run / "manifest.json").read_text()) if (a.run / "manifest.json").exists() else {}
    exp_name = run_man.get("experiment") or f"gen{a.gen}_finetune"
    man = {"plane_item": "MCORE-266", "gen": a.gen, "run_id": run_man.get("run_id") or a.run.name,
           "geometry": hashes["geometry"], "plan_rules": hashes["plan_rules"],
           "generation": dataclasses.asdict(S.generation(a.gen)),
           "ppo": S.PPO, "lagrangian": dataclasses.asdict(S.Lagrangian()), "control_hz": S.CONTROL_HZ,
           "train_seed": run_man.get("train_seed", S.PPO["seed"]), "eval_seed": nat["meta"]["seed"],
           "iterations": state["iteration"],
           "gpu_hours": round(state["gpu_s"] / 3600.0, 3),
           "gpu_hours_other_attempts": {p.name: round(json.loads((p / "state.json").read_text())["gpu_s"] / 3600, 3)
                                        for p in a.other_runs if (p / "state.json").exists()},
           "checkpoint": ck.name, "checkpoint_sha256": sha,
           "git_commit": git,
           "commands": [
               f"python -m mcore_isaac_rl.cli pipeline run experiments/arm_transit/{exp_name}.yaml "
               f"--run-id {run_man.get('run_id') or a.run.name}",
           ]}
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    print(out, json.dumps(summary_out))


if __name__ == "__main__":
    main()
