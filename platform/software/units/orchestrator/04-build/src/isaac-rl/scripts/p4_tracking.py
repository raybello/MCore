#!/usr/bin/env python3
"""Phase 4 tracking error: the PhysX-executed path against the commanded polyline, in mm per link and at the TCP.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The planner's references keep only 0.15-2.2 mm to their twin rules (SW-ORC ``Twin.PLAN_MARGIN`` is 0.5 mm), so the
coordinator asked, from the Gen 1 gate on, how far the PhysX arm strays from what it was commanded, worst at the
reference's corners. For every evaluated episode (``p4_eval.py`` records the executed joint path and the commanded
one at 20 Hz):

* the commanded polyline (joint-linear between the commanded samples, as the cell samples a joint path) is
  densified 8x;
* **cross-track deviation** of each executed sample, per body: the smallest, over the densified commanded poses, of
  the largest displacement of the body's points (about 60 points of each vendor link mesh; the TCP point). Lag along
  the path does not count, only leaving it does: that is what costs clearance;
* **corners**: reference waypoints where the joint-space direction turns by more than 10 deg; an executed sample is
  "at a corner" within 3 deg (largest joint) of one.

``--compute`` (GPU or CPU torch; reads the evaluation's ``episodes.json``) writes ``runs/p4/gen<g>/tracking.json``;
``--plot`` (CPU, matplotlib) draws ``img/p4_gen<g>_tracking.png`` from it. The native check of the executed and the
commanded paths is in ``policy_eval.py`` (``commanded`` in the summary).

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_tracking.py --gen 1 \\
        --compute .work\\p4\\gen1\\eval\\episodes.json
    python scripts/p4_tracking.py --plot runs/p4/gen1/tracking.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

DENSIFY = 8
CORNER_TURN_DEG = 10.0
CORNER_NEAR_DEG = 3.0
POINTS_PER_LINK = 60
PLAN_MARGIN_MM = 0.5    # SW-ORC twin/validator.py Twin.PLAN_MARGIN


def corners(ref) -> list[list[float]]:
    import numpy as np
    r = np.asarray(ref, float)
    out = []
    for k in range(1, len(r) - 1):
        a, b = r[k] - r[k - 1], r[k + 1] - r[k]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-6 or nb < 1e-6:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b / (na * nb))))))
        if ang > CORNER_TURN_DEG:
            out.append(r[k].tolist())
    return out


def compute(episodes: Path, gen: int, out: Path) -> None:
    import numpy as np
    import torch

    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules
    rules = load_twin_rules()
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    dev = ev.device
    links = list(ev.vendor_links)
    pts = {}
    for i, ln in enumerate(links):
        v = np.asarray(ev.pack.vendor[ln][0], float)
        step = max(1, len(v) // POINTS_PER_LINK)
        pts[i] = torch.as_tensor(v[::step][:POINTS_PER_LINK], dtype=torch.float64, device=dev)
    d = json.loads(episodes.read_text())
    rows = []

    def poses(q, tool, wafer):
        sc = ev.scene([{"q_deg": list(map(float, x)), "tool": tool, "wafer": wafer} for x in q])
        F = ev.frames(sc)
        out_ = {"tcp": F["_tcp"].double()[:, None, :] * 1e3}
        for i in pts:
            T = F[f"fr{i}"].double()
            out_[links[i]] = torch.einsum("tij,pj->tpi", T[:, :3, :3], pts[i]) + T[:, None, :3, 3]
        return out_
    for e in d["episodes"]:
        if not e.get("traj_cmd") or len(e["traj"]) < 2:
            continue
        tool = "fork" if e["tool"] == "fork" else ("none" if e["tool"] in (None, "none") else "docking")
        wafer = bool(e["wafer"]) and tool == "fork"
        qe = np.asarray(e["traj"], float)
        qc = np.asarray(e["traj_cmd"], float)
        dens = DENSIFY if float(e.get("dt", 0.05)) > 0.02 else 1   # 240 Hz recordings are dense already
        u = np.linspace(0.0, 1.0, dens, endpoint=False)
        dense = np.concatenate([qc[k] + u[:, None] * (qc[k + 1] - qc[k]) for k in range(len(qc) - 1)] + [qc[-1:]])
        Pe, Pc = poses(qe, tool, wafer), poses(dense, tool, wafer)
        cs = corners(e.get("ref") or [])
        near = np.zeros(len(qe), bool)
        for c in cs:
            near |= np.abs(qe - np.asarray(c)).max(1) <= CORNER_NEAR_DEG
        rec = {"pair": e.get("pair"), "env": e.get("env"), "tool": e["tool"], "wafer": wafer, "corners": len(cs),
               "steps": len(qe), "dt": float(e.get("dt", 0.05)), "max_mm": {}, "corner_max_mm": {}, "worst_t": {}}
        for b in Pe:
            dev_t = torch.cat([(Pe[b][i:i + 64, None] - Pc[b][None]).norm(dim=-1).amax(-1).amin(-1)
                               for i in range(0, Pe[b].shape[0], 64)]).cpu().numpy()
            rec["max_mm"][b] = round(float(dev_t.max()), 3)
            rec["corner_max_mm"][b] = round(float(dev_t[near].max()), 3) if near.any() else None
            rec["worst_t"][b] = int(dev_t.argmax())
            if b == "tcp":
                rec["tcp_series"] = [round(float(x), 3) for x in dev_t]
                rec["near_corner"] = near.astype(int).tolist()
        rows.append(rec)
    bodies = ["tcp", *links]
    summ = {}
    for b in bodies:
        mx = sorted(r["max_mm"][b] for r in rows)
        cm = [r["corner_max_mm"][b] for r in rows if r["corner_max_mm"][b] is not None]
        summ[b] = {"max": mx[-1] if mx else None, "p99": mx[int(0.99 * (len(mx) - 1))] if mx else None,
                   "median": mx[len(mx) // 2] if mx else None, "corner_max": max(cm) if cm else None,
                   "episodes_over_plan_margin": sum(x > PLAN_MARGIN_MM for x in mx)}
    worst = max(rows, key=lambda r: max(r["max_mm"].values())) if rows else None
    res = {"plane_item": "MCORE-266", "gen": gen, "episodes": len(rows), "plan_margin_mm": PLAN_MARGIN_MM,
           "method": __doc__.split("\n\n")[2].strip() if __doc__ else "", "bodies": bodies, "summary": summ,
           "worst_episode": {k: worst[k] for k in ("pair", "tool", "wafer", "max_mm", "corner_max_mm", "tcp_series",
                                                   "near_corner", "dt")} if worst else None,
           "per_episode": [{k: r[k] for k in ("pair", "tool", "wafer", "corners", "max_mm", "corner_max_mm")}
                           for r in rows]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=0))
    print(out, json.dumps(summ))


def plot(src: Path, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.loads(src.read_text())
    bodies = d["bodies"]
    s = d["summary"]
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
    x = range(len(bodies))
    ax[0].bar([i - 0.27 for i in x], [s[b]["median"] or 0 for b in bodies], 0.27, label="median episode",
              color="#90caf9")
    ax[0].bar(list(x), [s[b]["p99"] or 0 for b in bodies], 0.27, label="p99 episode", color="#1e88e5")
    ax[0].bar([i + 0.27 for i in x], [s[b]["max"] or 0 for b in bodies], 0.27, label="worst episode", color="#0d47a1")
    ax[0].plot([i + 0.27 for i in x], [s[b]["corner_max"] or 0 for b in bodies], "rv", label="worst at a corner")
    ax[0].axhline(d["plan_margin_mm"], color="#e53935", ls="--", lw=1, label="SW-ORC plan margin 0.5 mm")
    ax[0].set_xticks(list(x), bodies, rotation=30, fontsize=8)
    ax[0].set(ylabel="largest cross-track deviation per episode [mm]",
              title=f"Gen {d['gen']}: executed vs commanded path ({d['episodes']} episodes)")
    ax[0].legend(fontsize=7)
    worst_body = [max(r["max_mm"].values()) for r in d["per_episode"]]
    tcp = [r["max_mm"]["tcp"] for r in d["per_episode"]]
    for vals, lab, col in ((worst_body, "worst link or TCP", "#0d47a1"), (tcp, "TCP", "#43a047")):
        v = sorted(vals)
        ax[1].plot(v, [(i + 1) / len(v) for i in range(len(v))], color=col, label=lab)
    ax[1].axvline(d["plan_margin_mm"], color="#e53935", ls="--", lw=1)
    ax[1].set(xlabel="largest deviation in the episode [mm]", ylabel="share of episodes",
              title="distribution over the evaluation episodes")
    ax[1].legend(fontsize=7)
    w = d["worst_episode"]
    if w:
        t = [k * w.get("dt", 0.05) for k in range(len(w["tcp_series"]))]
        ax[2].plot(t, w["tcp_series"], color="#43a047", label="TCP deviation")
        for k, nc in enumerate(w["near_corner"]):
            if nc:
                ax[2].axvspan(t[k] - 0.025, t[k] + 0.025, color="#ffcc80", alpha=0.5, lw=0)
        ax[2].axhline(d["plan_margin_mm"], color="#e53935", ls="--", lw=1)
        ax[2].set(xlabel="time [s] (orange: near a reference corner)", ylabel="mm",
                  title=f"worst episode {w['pair']} ({w['tool']}{' + wafer' if w['wafer'] else ''}): "
                        f"max {max(w['max_mm'].values()):.2f} mm")
        ax[2].legend(fontsize=7)
    fig.suptitle("MCORE-266 · tracking error (SIMULATION, PhysX): executed path against the commanded polyline "
                 "(cross-track, mm); the real B601-DM is unmeasured (ARM-INT Q10)", fontsize=10)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out, f"{out.stat().st_size / 1e3:.0f} kB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--compute", type=Path, default=None, help="episodes.json of an evaluation")
    ap.add_argument("--gen", type=int, default=None)
    ap.add_argument("--plot", type=Path, default=None, help="tracking.json")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    if a.compute:
        compute(a.compute, a.gen, a.out or PKG / "runs" / "p4" / f"gen{a.gen}" / "tracking.json")
    if a.plot:
        g = json.loads(a.plot.read_text())["gen"]
        plot(a.plot, a.out or PKG / "img" / f"p4_gen{g}_tracking.png")


if __name__ == "__main__":
    main()
