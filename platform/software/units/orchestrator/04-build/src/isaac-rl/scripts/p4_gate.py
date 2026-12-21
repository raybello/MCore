#!/usr/bin/env python3
"""Phase 4 generation gate on RBPC: held-out references planned fresh, GPU rollouts, native grading (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

1. **Held-out set, planned now** (WSL, ``twin-native/bench/p4_refs.py``, native twin): Gen 0: proven straight pairs of
   another seed; Gen 1-4: random pairs of another seed plus every stored transit leg and every recipe transit leg,
   each with a fresh ``Cell.plan_transit`` reference (empty transit store) proven by the interval proof. Planning time
   is recorded per pair (``heldout_summary.json``).
2. **Rollouts** (Windows, GPU, ``p4_eval.py``): the deterministic policy, one held-out pair per env, the
   generation's DR, first episode of every env kept.
3. **Tracking** (``p4_tracking.py``): the executed path against the commanded polyline, mm per link and at the TCP.
4. **Grading** (WSL, ``twin-native/bench/policy_eval.py``): every *executed* path through ``check_path`` and the
   interval proof (bisection to 0.05 mm of arc), and the commanded path too; success / collision / drop, bisected
   intervals, smallest margin, and per leg the executed time against the planner path's time with the cell's timing
   law.

Steps already done in ``--out`` are skipped (resumable). The Windows side runs at BELOW_NORMAL priority, WSL at
``nice 10``; at most 3 native workers.

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_gate.py --gen 1 --ckpt <model.pt> --out <dir>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
BENCH = PKG.parent / "twin-native" / "bench"
WSL_SITE = "$HOME/build/p4/site"
WSL_PY = "$HOME/venvs/mcore-twin/bin/python"
BELOW_NORMAL = 0x00004000


def wsl_path(p: Path) -> str:
    p = p.resolve()
    return "/mnt/" + p.drive[0].lower() + p.as_posix()[2:]


def wsl(cmd: str, log: Path) -> None:
    root = wsl_path(PKG.parents[6])
    full = (f"cd {root} && export TMPDIR=$PWD/.work/tmp PYTHONPATH={WSL_SITE} MCORE_ORC_TWIN_THREADS=1 && "
            f"nice -n 10 {WSL_PY} {cmd}")
    with log.open("a") as f:
        rc = subprocess.run(["wsl", "-e", "bash", "-lc", full], stdout=f, stderr=subprocess.STDOUT).returncode
    if rc != 0:
        sys.exit(f"WSL step failed ({rc}): {cmd}; see {log}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gen", type=int, required=True)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--episodes", type=int, default=None, help="default: p4_spec.EVAL_EPISODES[gen]")
    ap.add_argument("--heldout-n", type=int, default=None, help="random held-out pairs (default 300 Gen 0, 200)")
    ap.add_argument("--seed", type=int, default=9266)
    ap.add_argument("--gate-refine", type=float, default=None, help="gate profile refine margin [mm] (MCORE-274)")
    ap.add_argument("--vac-mode", choices=["loss", "gravity"], default=None, help="Gen 2 vacuum regime grading")
    ap.add_argument("--vac-hold-s", type=float, default=None, help="vacuum decay time after a loss")
    ap.add_argument("--gate-self", choices=["global", "pair"], default=None, help="self-pair bound (MCORE-274)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--heldout", type=Path, default=None,
                    help="Gen 0 only: an existing held-out store of proven straight pairs (built before training, "
                         "never trained on); Gen 1-4 always plan their held-out references now")
    a = ap.parse_args()
    sys.path.insert(0, str(PKG))
    from mcore_isaac_rl import p4_spec as S
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log = out / "gate.log"
    held = out / "heldout.jsonl"
    b = wsl_path(BENCH)
    # random pairs drawn before the generation filter: Gen 2 keeps only the wafer pairs (~1 in 6, lids closed)
    n = a.heldout_n or {0: 300, 2: 900}.get(a.gen, 200)
    if a.heldout is not None and a.gen == 0 and not held.exists():
        held.write_text(a.heldout.read_text())
    if not (out / "heldout_summary.json").exists() and held.exists() and a.gen == 0:
        wsl(f"{b}/p4_refs.py summary {wsl_path(held)} --json {wsl_path(out / 'heldout_summary.json')}", log)
    if not (out / "heldout_summary.json").exists():
        mode = (f"gen0 --split heldout --n {n}" if a.gen == 0 else f"plan --split heldout --n {n} --for-gen {a.gen}")
        wsl(f"{b}/p4_refs.py {mode} --seed {a.seed} --out {wsl_path(held)} --workers {a.workers}", log)
        wsl(f"{b}/p4_refs.py summary {wsl_path(held)} --json {wsl_path(out / 'heldout_summary.json')}", log)
    n_held = sum(1 for x in held.read_text().splitlines() if x.strip() and json.loads(x)["status"] == "ok")
    # without DR the deterministic policy repeats itself: one episode per held-out pair; with DR (Gen 3, 4) the
    # set repeats with fresh draws up to EVAL_EPISODES
    eps = a.episodes or (S.EVAL_EPISODES[a.gen] if S.generation(a.gen).dr else n_held)
    if not (out / "episodes.json").exists():
        env = dict(os.environ, CUDA_VISIBLE_DEVICES="0", TMPDIR=str(PKG.parents[6] / ".work" / "tmp"))
        with log.open("a") as f:
            rc = subprocess.run([sys.executable, str(HERE / "p4_eval.py"), "--gen", str(a.gen), "--ckpt", str(a.ckpt),
                                 "--episodes", str(eps), "--seed", str(a.seed), "--out", str(out), "--store",
                                 str(held)] + ([] if a.gate_refine is None else ["--gate-refine", str(a.gate_refine)])
                                + ([] if a.gate_self is None else ["--gate-self", a.gate_self])
                                + ([] if a.vac_mode is None else ["--vac-mode", a.vac_mode])
                                + ([] if a.vac_hold_s is None else ["--vac-hold-s", str(a.vac_hold_s)]),
                                cwd=PKG, env=env, stdout=f, stderr=subprocess.STDOUT,
                                creationflags=BELOW_NORMAL).returncode
        if rc != 0 or not (out / "episodes.json").exists():
            sys.exit(f"p4_eval failed ({rc}); see {log}")
    if not (out / "tracking.json").exists():   # executed vs commanded path, mm per link (GPU FK)
        with log.open("a") as f:
            subprocess.run([sys.executable, str(HERE / "p4_tracking.py"), "--compute", str(out / "episodes.json"),
                            "--gen", str(a.gen), "--out", str(out / "tracking.json")], cwd=PKG, stdout=f,
                           stderr=subprocess.STDOUT, creationflags=BELOW_NORMAL)
    if not (out / "native.json").exists():
        wsl(f"{b}/policy_eval.py {wsl_path(out / 'episodes.json')} --json {wsl_path(out / 'native.json')} "
            f"--workers {a.workers} --store {wsl_path(held)}", log)
    nat = json.loads((out / "native.json").read_text())["summary"]
    hs = json.loads((out / "heldout_summary.json").read_text())
    gate = {"gen": a.gen, "ckpt": str(a.ckpt), "native": nat, "heldout": hs,
            "passed": S.gate_passed(a.gen, nat)}
    (out / "gate.json").write_text(json.dumps(gate, indent=1))
    print(json.dumps({k: nat[k] for k in ("episodes", "success", "collision", "violation", "drop",
                                          "bisected_intervals", "intervals", "min_margin_mm", "cycle_s_mean")}
                     | {"passed": gate["passed"]}, indent=1))


if __name__ == "__main__":
    main()
