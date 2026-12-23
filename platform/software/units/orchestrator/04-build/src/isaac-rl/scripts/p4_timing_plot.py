#!/usr/bin/env python3
"""Policy timing against the classic TOPP-RA baseline on the same held-out legs (MCORE-266, owner decision 2026-12-20).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

``--compact`` (RBPC) reduces a baseline run to ``benchmarks/p4_timing_<tag>.json``:
* per leg: the TOPP-RA time (``scripts/p4_baseline.py``), the baseline's PhysX playback time and the policy's
  executed time (steps to the goal tolerance, 20 Hz);
* path speed profiles for four legs: TOPP-RA s'(s), and the executed s'(s) of the playback and of the policy.

The plot (CI ``cell-render``, CPU) reads only that file: executed time per leg (policy against baseline, the line of
equal time), the per-leg ratio, the four speed profiles.

    python scripts/p4_timing_plot.py --compact --tag gen1 --topp <topp.json> --play <eval dir> --policy <eval dir>
    python scripts/p4_timing_plot.py [--tag gen1]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

PKG = Path(__file__).resolve().parents[1]
BENCH = PKG / "benchmarks"
CONTROL_HZ = 20.0


def _exec(eval_dir: Path) -> dict:
    """Per source: the first episode's executed time [s] and its s'(s) [deg, deg/s] at 20 Hz."""
    d = json.loads((eval_dir / "episodes.json").read_text())
    out = {}
    for e in d["episodes"]:
        if e["source"] in out:
            continue
        s = np.degrees(np.asarray(e.get("traj_s") or [0.0], float))
        k = max(1, int(round(len(s) / max(1.0, e["outcome"]["steps"]))))   # substeps per step
        s20 = s[::k]
        sd = np.diff(s20) * CONTROL_HZ
        out[e["source"]] = {"t": e["outcome"]["steps"] / CONTROL_HZ, "ok": bool(e["outcome"]["success"]),
                            "s": s20[1:].round(3).tolist(), "sd": sd.round(3).tolist()}
    return {"meta": d["meta"], "legs": out}


def compact(tag: str, topp: Path, play: Path, policy: Path) -> Path:
    T = json.loads(topp.read_text())
    P, Q = _exec(play), _exec(policy)
    legs = []
    for k, v in T["legs"].items():
        if k in P["legs"] and k in Q["legs"] and v["feasible"]:
            legs.append({"src": k, "arc_deg": round(math.degrees(v["arc_rad"]), 2), "topp_s": v["duration_s"],
                         "baseline_s": P["legs"][k]["t"], "baseline_ok": P["legs"][k]["ok"],
                         "policy_s": Q["legs"][k]["t"], "policy_ok": Q["legs"][k]["ok"]})
    legs.sort(key=lambda r: r["arc_deg"])
    pick = [legs[int(f * (len(legs) - 1))]["src"] for f in (0.2, 0.5, 0.8, 1.0)] if legs else []
    prof = []
    for k in pick:
        v = T["legs"][k]
        prof.append({"src": k, "topp_s_deg": np.degrees(v["s"]).round(3).tolist()[::4],
                     "topp_sd_deg_s": np.degrees(v["sd"]).round(3).tolist()[::4],
                     "baseline": {"s": P["legs"][k]["s"], "sd": P["legs"][k]["sd"]},
                     "policy": {"s": Q["legs"][k]["s"], "sd": Q["legs"][k]["sd"]}})
    out = BENCH / f"p4_timing_{tag}.json"
    out.write_text(json.dumps({"plane_item": "MCORE-266", "tag": tag, "limits": T["meta"]["limits"],
                               "policy": Q["meta"].get("policy"), "policy_ckpt": Path(str(Q["meta"].get("ckpt"))).name,
                               "strict_corners": P["meta"].get("strict_corners"), "legs": legs, "profiles": prof},
                              separators=(",", ":")))
    return out


def summary(d: dict) -> dict:
    L = d["legs"]
    b = np.array([r["baseline_s"] for r in L])
    p = np.array([r["policy_s"] for r in L])
    return {"legs": len(L), "baseline_mean_s": round(float(b.mean()), 3), "policy_mean_s": round(float(p.mean()), 3),
            "topp_mean_s": round(float(np.mean([r["topp_s"] for r in L])), 3),
            "policy_faster_share": round(float((p < b).mean()), 3),
            "ratio_median": round(float(np.median(p / b)), 4)}


def plot(tag: str, out: Path) -> None:
    d = json.loads((BENCH / f"p4_timing_{tag}.json").read_text())
    s = summary(d)
    L = d["legs"]
    b = np.array([r["baseline_s"] for r in L])
    p = np.array([r["policy_s"] for r in L])
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.4))
    a = ax[0]
    a.scatter(b, p, s=10, alpha=0.6, color="#1565c0")
    lim = (0, max(b.max(), p.max()) * 1.05)
    a.plot(lim, lim, color="k", lw=0.8, label="equal time")
    a.set_xlim(*lim)
    a.set_ylim(*lim)
    a.set_xlabel("baseline (TOPP-RA, PhysX playback) [s]")
    a.set_ylabel("policy, executed [s]")
    a.set_title(f"per leg ({s['legs']}): mean policy {s['policy_mean_s']:.2f} s, "
                f"baseline {s['baseline_mean_s']:.2f} s\n"
                f"below the line: policy faster ({100 * s['policy_faster_share']:.0f} % of legs)", fontsize=10)
    a.grid(alpha=0.3)
    a.legend(fontsize=8)
    a = ax[1]
    a.hist(p / b, bins=40, color="#1565c0", alpha=0.75)
    a.axvline(1.0, color="k", lw=0.8)
    a.set_xlabel("policy time / baseline time (per leg)")
    a.set_ylabel("legs")
    a.set_title(f"median ratio {s['ratio_median']:.3f}; TOPP-RA (continuous) mean {s['topp_mean_s']:.2f} s",
                fontsize=10)
    a.grid(alpha=0.3)
    a = ax[2]
    cols = ("#1565c0", "#fb8c00", "#43a047", "#8e24aa")
    for c, pr in zip(cols, d["profiles"]):
        a.plot(pr["topp_s_deg"], pr["topp_sd_deg_s"], color=c, lw=1.0, ls="--")
        a.plot(pr["baseline"]["s"], pr["baseline"]["sd"], color=c, lw=0.8, alpha=0.6)
        a.plot(pr["policy"]["s"], pr["policy"]["sd"], color=c, lw=1.6, label=pr["src"].split(":")[0][-14:])
    a.set_xlabel("path position s [deg of Chebyshev arc]")
    a.set_ylabel("path speed s' [deg/s]")
    a.set_title("speed profiles: TOPP-RA dashed, baseline executed thin, policy thick", fontsize=10)
    a.legend(fontsize=7)
    a.grid(alpha=0.3)
    lim_ = d["limits"]
    fig.suptitle(f"Timing along the reference, policy against the classic baseline ({tag}; policy {d['policy_ckpt']}; "
                 f"limits: joint {math.degrees(lim_['joint_speed_rad_s']):.0f} deg/s, path accel "
                 f"{lim_['path_accel_rad_s2']} rad/s², corner {lim_['corner_dv_rad_s']} rad/s, TCP "
                 f"{lim_['tcp_speed_m_s'] * 1e3:.0f} mm/s, torque / {lim_['tau_margin']}, mu {lim_['mu_s']})",
                 fontsize=10)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out, json.dumps(s))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default="gen1")
    ap.add_argument("--compact", action="store_true")
    ap.add_argument("--topp", type=Path)
    ap.add_argument("--play", type=Path)
    ap.add_argument("--policy", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    if a.compact:
        print(compact(a.tag, a.topp, a.play, a.policy))
    plot(a.tag, a.out or PKG / "img" / f"p4_timing_{a.tag}.png")


if __name__ == "__main__":
    main()
