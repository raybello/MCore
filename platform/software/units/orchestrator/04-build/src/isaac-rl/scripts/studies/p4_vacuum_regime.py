#!/usr/bin/env python3
"""One command per vacuum-regime variant: re-run with a vacuum hold time or a changed geometry (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The results so far are the unmitigated case: the vacuum force vanishes at the loss. The owner treats vacuum loss as a
failure mode prevented by a more robust vacuum supply (a check valve near the tool, a local reservoir, the paddle valve
holding on de-energise; a separate change after PR #112). That gives a hold time: ``--hold-s`` makes the force decay
linearly to 0 over it (loss and safestop variants). Each variant is one call; ``<out>/heldout.jsonl`` is the
held-out set
(``p4_refs.py plan --split heldout --for-gen 2``).

* ``on``: vacuum on, the gate (``p4_gate.py``: rollouts, tracking, native grading with the interval proof).
* ``loss``: vacuum lost at a uniform 5-95 % of each leg (``--vac-mode loss``), natively graded.
* ``gravity``: gravity-only hold, vacuum off from the start (``--vac-mode gravity``), natively graded.
* ``control``: positive control for the slip measurement, gravity-only at mu_s 0.05 on 40 legs (GPU only).
* ``safestop``: the speed-only safe stop after a loss, on the TOPP-RA timing under Gen 3 DR (``p4_baseline.py`` if
  ``<out>/topp.json`` is missing, then ``p4_eval.py --baseline --vac-mode loss``). Then where a wafer that leaves the
  fork lands (``twin-native/bench/wafer_landing.py``, WSL).

Afterwards: ``p4_gen2_regate.py --compact <dir of the variants>`` and ``p4_tilt_exposure.py --compact
<on>/episodes.json`` refresh the committed summaries and the plots.

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_vacuum_regime.py --variant loss --ckpt <model> --out <dir>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))
BELOW_NORMAL = 0x00004000


def _run(cmd: list[str], log: Path) -> None:
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="0", TMPDIR=str(PKG.parents[6] / ".work" / "tmp"))
    with log.open("a") as f:
        rc = subprocess.run(cmd, cwd=PKG, env=env, stdout=f, stderr=subprocess.STDOUT,
                            creationflags=BELOW_NORMAL).returncode
    if rc != 0:
        sys.exit(f"step failed ({rc}): {' '.join(cmd[:3])}; see {log}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--variant", choices=["on", "loss", "gravity", "control", "safestop"], required=True)
    ap.add_argument("--ckpt", type=Path, required=True, help="the Gen 2 policy (safestop: any; timing is TOPP-RA)")
    ap.add_argument("--out", type=Path, required=True, help="directory with heldout.jsonl")
    ap.add_argument("--gen", type=int, default=2, help="2 for on / loss / gravity / control; safestop uses 3")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--hold-s", type=float, default=None,
                    help="loss / safestop: the vacuum force decays over this time after the loss (default: at once)")
    a = ap.parse_args()
    from p4_gate import BENCH, wsl, wsl_path
    out, held = a.out, a.out / "heldout.jsonl"
    if not held.exists():
        sys.exit(f"{held} missing: plan it first (p4_refs.py plan --split heldout --for-gen 2)")
    log = out / f"vacuum_{a.variant}.log"
    n = sum(1 for x in held.read_text().splitlines() if x.strip() and json.loads(x)["status"] == "ok")
    py = sys.executable
    if a.variant in ("on", "loss", "gravity"):
        cmd = [py, str(HERE / "p4_gate.py"), "--gen", str(a.gen), "--ckpt", str(a.ckpt), "--out", str(out),
               "--workers", str(a.workers)]
        if a.variant != "on":
            cmd += ["--vac-mode", a.variant]
        if a.variant == "loss" and a.hold_s is not None:
            cmd += ["--vac-hold-s", str(a.hold_s)]
        _run(cmd, log)
    elif a.variant == "control":
        _run([py, str(HERE / "p4_eval.py"), "--gen", str(a.gen), "--ckpt", str(a.ckpt), "--episodes",
              str(min(40, n)), "--seed", "9266", "--out", str(out), "--store", str(held), "--vac-mode", "gravity",
              "--mu", "0.05"], log)
    else:
        topp = out / "topp.json"
        if not topp.exists():
            _run([py, str(HERE / "p4_baseline.py"), "--gen", "3", "--store", str(held), "--out", str(topp)], log)
        _run([py, str(HERE / "p4_eval.py"), "--gen", "3", "--ckpt", str(a.ckpt), "--episodes", str(n), "--seed",
              "9266", "--out", str(out), "--store", str(held), "--strict-corners", "--baseline", str(topp),
              "--vac-mode", "loss"] + ([] if a.hold_s is None else ["--vac-hold-s", str(a.hold_s)]), log)
        wsl(f"{wsl_path(BENCH)}/wafer_landing.py {wsl_path(out / 'episodes.json')} {wsl_path(out / 'landing.json')}",
            log)
    print(out)


if __name__ == "__main__":
    main()
