#!/usr/bin/env python3
"""Phase 4 rollout GIF from recorded evaluation episodes (MCORE-266): four episodes side by side, plan view, the arm
from the GPU evaluator's frames (vendor link hulls, the fork, the wafer on the true paddle frame), each panel with
its native verdict, paddle tilt and time.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_rollout_gif.py <episodes.json> [--native <eval.json>]
        --out img/p4_gen0_rollouts.gif
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from render_p3_wafer_hub import _background, _bodies  # noqa: E402

OK, BAD = "#2e7d32", "#c62828"


def pick(eps: list[dict], native: dict | None, k: int) -> list[int]:
    """Up to k episodes that show the batch: failures first (at most one in four, so a GIF shows what goes wrong),
    then successes round-robin over the categories tool / wafer / source kind (random, stored, recipe, Gen 0)."""
    verdict = {r["env"]: r for r in native["episodes"]} if native else {}
    idx = list(range(len(eps)))

    def ok(i):
        v = verdict.get(eps[i].get("env"))
        return bool(v["success"]) if v else eps[i]["outcome"]["success"] > 0

    def cat(i):
        e = eps[i]
        kind = e["source"].split("-")[1] if "-" in e["source"] else e["source"]
        return (str(e["tool"]), bool(e["wafer"]), not e.get("vacuum", True), kind)
    bad = [i for i in idx if not ok(i)]
    out = bad[:max(1, k // 4)] if bad else []
    groups: dict = {}
    for i in idx:
        if ok(i):
            groups.setdefault(cat(i), []).append(i)
    order = sorted(groups, key=lambda c: (not c[1], c))      # wafer legs first
    while len(out) < k and any(groups.values()):
        for c in order:
            if groups[c] and len(out) < k:
                out.append(groups[c].pop(0))
    return (out + [i for i in idx if i not in out])[:k]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("episodes", type=Path)
    ap.add_argument("--native", type=Path, default=None)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    from PIL import Image

    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules

    d = json.loads(a.episodes.read_text())
    eps = d["episodes"]
    native = json.loads(a.native.read_text()) if a.native and a.native.exists() else None
    verdict = {r["env"]: r for r in native["episodes"]} if native else {}
    sel = pick(eps, native, a.k)
    rules = load_twin_rules()
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    bg = _background(ev.pack, "plan")
    T = max(len(eps[i]["traj"]) for i in sel)
    a.stride = max(a.stride, math.ceil(T / 60))   # about 60 frames per GIF, whatever the episode length
    frames_by = {}
    for i in sel:
        e = eps[i]
        q = e["traj"] + [e["traj"][-1]] * (T - len(e["traj"]))
        tool = "fork" if e["tool"] == "fork" else ("none" if e["tool"] in (None, "none") else "docking")
        sc = ev.scene([{"q_deg": x, "tool": tool, "wafer": bool(e["wafer"])} for x in q[:: a.stride]])
        F = ev.frames(sc)
        tilt = np.degrees(np.arccos(np.clip(F["paddle"][:, 2, 2].cpu().numpy(), -1, 1)))
        last = f"fr{len(ev.vendor_links) - 1}"
        wrist = F[last][:, :3, 3].cpu().numpy()[:, :2]
        ref = None
        if e.get("ref"):   # the planner reference, densified (piecewise linear in joint space), wrist trace
            r = np.asarray(e["ref"], float)
            dense = np.concatenate([r[k] + np.linspace(0, 1, 12, endpoint=False)[:, None] * (r[k + 1] - r[k])
                                    for k in range(len(r) - 1)] + [r[-1:]])
            Fr = ev.frames(ev.scene([{"q_deg": list(x), "tool": tool, "wafer": bool(e["wafer"])} for x in dense]))
            ref = Fr[last][:, :3, 3].cpu().numpy()[:, :2]
        frames_by[i] = (F, tilt, len(e["traj"]), wrist, ref)
    imgs = []
    n_fr = len(range(0, T, a.stride))
    gen = d["meta"]["gen"]
    for f in range(n_fr):
        fig, axs = plt.subplots(1, len(sel), figsize=(4.2 * len(sel), 4.6))
        axs = np.atleast_1d(axs)
        for ax, i in zip(axs, sel):
            e = eps[i]
            F, tilt, L, wrist, ref = frames_by[i]
            v = verdict.get(e.get("env"))
            good = bool(v["success"]) if v else e["outcome"]["success"] > 0
            col = OK if good else BAD
            ax.add_collection(PolyCollection(bg[0], facecolors=bg[1], edgecolors="none"))
            for kind, poly in _bodies(ev, F, f, "plan"):
                fc = {"link": col, "fork": "#546e7a", "wafer": "#1565c0"}[kind]
                if len(poly) >= 3 and (kind != "wafer" or e["wafer"]):
                    ax.fill(poly[:, 0], poly[:, 1], color=fc, alpha=0.6, ec="k", lw=0.3)
            if ref is not None:
                ax.plot(ref[:, 0], ref[:, 1], color="#555", ls="--", lw=1.0, label="planner reference")
            ax.plot(wrist[: f + 1, 0], wrist[: f + 1, 1], color=col, lw=1.4, label="executed")
            if f == 0 and ax is axs[0]:
                ax.legend(fontsize=6, loc="lower left")
            ax.set_xlim(0, 1000)
            ax.set_ylim(0, 850)
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            t = min(f * a.stride, L - 1) * e["dt"]
            lab = "success" if good else ("collision" if v and v["collision"] else
                                          ("violation" if v and v["violation"] else "not reached"))
            extra = f", tilt {tilt[f]:.0f} deg" if e["wafer"] else ""
            vac = "" if e["vacuum"] else " gravity-only"
            loss = f" vacuum loss {e['t_loss']:.1f} s" if e.get("t_loss") else ""
            ax.set_title(f"{e['source']} {e['tool']}{' + wafer' if e['wafer'] else ''}{vac}{loss}\n"
                         f"t {t:.2f} s{extra} · native: {lab}", fontsize=7, color=col)
        cell = " (minimal cell: stations drawn but absent)" if gen == 0 else ""
        fig.suptitle(f"MCORE-266 · MCoreArmTransit-v0 Gen {gen} · deterministic policy on held-out pairs{cell}; "
                     f"dashed: reference, solid: executed wrist path (native-checked, interval proof)", fontsize=9)
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, dpi=60)
        plt.close(fig)
        buf.seek(0)
        imgs.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE, colors=64))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    imgs[0].save(a.out, save_all=True, append_images=imgs[1:] + [imgs[-1]] * 8, duration=100, loop=0, optimize=True)
    print(a.out, f"{a.out.stat().st_size / 1e3:.0f} kB, {len(imgs)} frames")
    _ = math


if __name__ == "__main__":
    main()
