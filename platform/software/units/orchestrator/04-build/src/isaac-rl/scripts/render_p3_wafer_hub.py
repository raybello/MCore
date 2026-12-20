#!/usr/bin/env python3
"""MCORE-266 Step 0b visuals: the transit hub and the level wafer hub, and a wafer leg through the wafer hub.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Generated from the twin pack (geometry of the live SW-ORC twin) and the stored transits, never by hand:

* ``img/p3_wafer_hub.png``: the arm with the fork and a wafer at ``HUB_DEG`` (paddle tilted 65 deg) and at
  ``HUB_WAFER_DEG`` (paddle level), plan, front and side elevation, the paddle tilt and the wafer on the true paddle
  frame labelled.
* ``img/p3_wafer_leg.gif``: one stored wafer transit leg through the wafer hub (the longest), every sample, with the
  paddle tilt against the bound (``rules.wafer_paddle_tilt_deg``) and the smallest clearance margin over every rule
  as the GPU evaluator gives it (a lower bound: pairs beyond rule + 5 mm are not refined).

Margins: the GPU evaluator's are lower bounds (labelled so); at the wafer hub the strict twin's exact smallest margin
is read from ``twin-native/bench/wafer_hub.json`` (``exact_margin``) and shown beside it.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\render_p3_wafer_hub.py
"""
from __future__ import annotations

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

from mcore_isaac_rl.sources import find_repo_root  # noqa: E402
from mcore_isaac_rl.twin_rules import RuleClass  # noqa: E402

IMG = PKG / "img"
TRANSITS = "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data/transits.json"
KIN = "platform/software/units/orchestrator/02-design/orc/mcore_orc/kinematics.py"
OK, WARN, BAD = "#2e7d32", "#f9a825", "#c62828"
VIEWS = {"plan": (0, 1), "front": (0, 2), "side": (1, 2)}
LIM = {"plan": ((0, 1000), (0, 850)), "front": ((0, 1000), (150, 1000)), "side": ((0, 850), (150, 1000))}


def _const(name: str) -> list[float]:
    import ast
    tree = ast.parse((find_repo_root() / KIN).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return [float(v) for v in ast.literal_eval(node.value)]
    raise KeyError(name)


def _background(pack, view):
    polys, cols = [], []
    ax_i = VIEWS[view]
    for meta, v, f in zip(pack.static_meta, pack.static_verts, pack.static_faces):
        if meta["unit"] == "FRM-ENC" or (view != "plan" and meta["station"] == "DECK"):
            continue
        tri = v[f][:, :, ax_i]
        area = np.abs(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
        tri = tri[area > 0.5]
        if len(tri) > 5000:
            tri = tri[np.random.default_rng(0).choice(len(tri), 5000, replace=False)]
        polys.extend(tri)
        cols.extend([(0.55, 0.6, 0.68, 0.10 if meta["station"] == "DECK" else 0.15)] * len(tri))
    return polys, cols


def _bodies(ev, F, e, view):
    from scipy.spatial import ConvexHull
    ax_i = VIEWS[view]
    out = []
    for i, ln in enumerate(ev.vendor_links):
        v = ev.pack.vendor[ln][0][::5]
        T = F[f"fr{i}"][e].cpu().numpy()
        w = (v @ T[:3, :3].T + T[:3, 3])[:, ax_i]
        out.append(("link", w[ConvexHull(w).vertices]))
    for name, kind in (("fork-neck", "fork"), ("wafer", "wafer")):
        m = ev.models[ev.model_index[name]]
        T = F[m.frame][e].cpu().numpy()
        w = (m.groups.centre @ T[:3, :3].T + T[:3, 3])[:, ax_i]
        try:
            out.append((kind, w[ConvexHull(w).vertices]))
        except Exception:  # noqa: BLE001 - a flat projection (the wafer seen edge-on)
            out.append((kind, w[np.argsort(w[:, 0])][[0, -1]]))
    return out


def _draw(ax, bg, bodies, view, color):
    ax.add_collection(PolyCollection(bg[0], facecolors=bg[1], edgecolors="none"))
    for kind, poly in bodies:
        if len(poly) < 3:
            ax.plot(poly[:, 0], poly[:, 1], color="#1565c0", lw=2.5)
            continue
        fc = {"link": color, "fork": "#546e7a", "wafer": "#1565c0"}[kind]
        ax.fill(poly[:, 0], poly[:, 1], color=fc, alpha=0.55 if kind != "wafer" else 0.75, ec="k", lw=0.4)
    (x0, x1), (y0, y1) = LIM[view]
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.tick_params(labelsize=7)
    ax.set_xlabel({"plan": "x", "front": "x", "side": "y"}[view] + " [mm]", fontsize=8)
    ax.set_ylabel({"plan": "y", "front": "z", "side": "z"}[view] + " [mm]", fontsize=8)


def _tilt(F, e) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, float(F["paddle"][e, 2, 2])))))


def _min_margin(res, e) -> tuple[float, str]:
    cm = res.class_margin[e].cpu().numpy()
    skip = {int(RuleClass.SIGMA_MIN), int(RuleClass.JOINT_MARGIN), int(RuleClass.SHUTTER_BAND),
            int(RuleClass.SELF_NEAR), int(RuleClass.PADDLE_TILT)}
    best = min(((v, RuleClass(i).name) for i, v in enumerate(cm) if i not in skip and np.isfinite(v)),
               default=(math.inf, "-"))
    return best


WAFER_HUB_JSON = "platform/software/units/orchestrator/04-build/src/twin-native/bench/wafer_hub.json"


def _twin_exact(q) -> dict | None:
    """The strict twin's exact smallest margin at q, if wafer_hub.json holds it for this pose."""
    p = find_repo_root() / WAFER_HUB_JSON
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    em = d.get("exact_margin") or {}
    row = d.get("hub_wafer_deg_row") or {}
    if not em.get("smallest") or max(abs(a - b) for a, b in zip(row.get("q_deg", [1e9] * 6), q)) > 0.01:
        return None
    return {"margin_mm": em["smallest"]["margin_mm"], "pair": em["smallest"]["pair"], "exact": em.get("exact"),
            "model": em.get("model")}


def hub_png(ev, bound) -> dict:
    hub, wh = _const("HUB_DEG"), _const("HUB_WAFER_DEG")
    sc = ev.scene([{"q_deg": hub, "tool": "fork", "wafer": True, "own_station": ["RCK"]},
                   {"q_deg": wh, "tool": "fork", "wafer": True, "own_station": ["RCK"]}])
    F = ev.frames(sc)
    res = ev.evaluate(sc)
    bgs = {v: _background(ev.pack, v) for v in VIEWS}
    fig, axs = plt.subplots(2, 3, figsize=(15, 9.4))
    out = {}
    for row, (name, q) in enumerate((("HUB_DEG (transit hub)", hub), ("HUB_WAFER_DEG (wafer hub)", wh))):
        t = _tilt(F, row)
        m, cls = _min_margin(res, row)
        col = BAD if t > bound else OK
        for c, view in enumerate(VIEWS):
            _draw(axs[row, c], bgs[view], _bodies(ev, F, row, view), view, col)
        axs[row, 0].set_title(f"{name}  q = {[round(v, 1) for v in q]}", fontsize=9, loc="left")
        axs[row, 1].set_title(f"paddle tilt {t:.1f} deg (bound {bound:.0f} deg with a wafer)"
                              f" {'REFUSED' if t > bound else 'ok'}", fontsize=10, color=col)
        tx = _twin_exact(q)
        title = f"GPU evaluator lower bound {m:.2f} mm ({cls})"
        if tx:
            title = f"strict twin, exact: {tx['margin_mm']:.2f} mm ({tx['pair'][0]} - {tx['pair'][1]})\n" + title
        axs[row, 2].set_title("smallest clearance margin over its rule\n" + title, fontsize=8)
        out[name.split()[0]] = {"q_deg": q, "paddle_tilt_deg": round(t, 2),
                                "gpu_min_margin_mm": round(float(m), 2), "gpu_min_margin_class": cls,
                                "gpu_model": "GPU evaluator (training aid): lower bound, pairs beyond rule + 5 mm "
                                             "not refined",
                                "twin_exact_margin": tx}
    for c, view in enumerate(VIEWS):
        axs[0, c].text(0.01, 0.99, {"plan": "plan", "front": "front elevation", "side": "side elevation"}[view],
                       transform=axs[0, c].transAxes, va="top", fontsize=8, color="#37474f")
    fig.suptitle("MCORE-266 Step 0b · fork + wafer at the transit hub and at the level wafer hub "
                 "(wafer on the true ARM-WEE paddle frame, blue)", fontsize=11)
    fig.tight_layout()
    fig.savefig(IMG / "p3_wafer_hub.png", dpi=100)
    plt.close(fig)
    return out


def leg_gif(ev, bound) -> dict:
    import torch
    from PIL import Image

    from mcore_isaac_rl.twin_pack import load_twin_pack  # noqa: F401  (pack already loaded)

    wh = np.array(_const("HUB_WAFER_DEG"))
    best = None
    for key, legs in json.loads((find_repo_root() / TRANSITS).read_text())["legs"].items():
        k = json.loads(key)
        if k[0] != "fork" or not k[1]:
            continue
        for qa, qb, path in legs:
            full = [qa, *path, qb]
            if min(np.abs(np.array(full) - wh).max(1)) > 0.05:
                continue
            L = float(np.abs(np.diff(np.array(full), axis=0)).sum())
            if best is None or L > best[0]:
                best = (L, full, k)
    if best is None:
        raise SystemExit("no stored wafer leg through HUB_WAFER_DEG")
    _L, full, k = best
    q = []
    for a, b in zip(full[:-1], full[1:]):
        n = max(1, int(np.ceil(np.abs(np.array(b) - np.array(a)).max() / 1.0)))
        q += [list(np.array(a) + (np.array(b) - np.array(a)) * i / n) for i in range(n)]
    q.append(full[-1])
    q = q[:: max(1, len(q) // 60)] + [full[-1]]
    st = [{"q_deg": x, "tool": "fork", "wafer": True, "own_station": list(k[4]),
           "articulations": {(a if "." in a else f"{a}.lid"): float(v) for a, v in k[5]}} for x in q]
    sc = ev.scene(st)
    F = ev.frames(sc)
    res = ev.evaluate(sc)
    tilts = [_tilt(F, e) for e in range(len(q))]
    margins = [_min_margin(res, e)[0] for e in range(len(q))]
    bgs = {v: _background(ev.pack, v) for v in ("plan", "front")}
    imgs = []
    for e in range(len(q)):
        fig = plt.figure(figsize=(13, 5.6))
        gs = fig.add_gridspec(2, 3, width_ratios=[1.1, 1.1, 1.0])
        col = OK if margins[e] >= 10 else (WARN if margins[e] >= 0 else BAD)
        for c, view in enumerate(("plan", "front")):
            ax = fig.add_subplot(gs[:, c])
            _draw(ax, bgs[view], _bodies(ev, F, e, view), view, col)
        ax = fig.add_subplot(gs[0, 2])
        ax.plot(range(e + 1), tilts[: e + 1], color="#1565c0")
        ax.axhline(bound, color=BAD, ls="--", lw=0.8)
        ax.set_xlim(0, len(q))
        ax.set_ylim(0, max(bound * 1.3, max(tilts) * 1.1))
        ax.set_ylabel("paddle tilt [deg]", fontsize=8)
        ax.set_title(f"paddle tilt {tilts[e]:.1f} deg (bound {bound:.0f} deg)", fontsize=9)
        ax = fig.add_subplot(gs[1, 2])
        ax.plot(range(e + 1), np.clip(margins[: e + 1], -5, 80), color=col)
        ax.axhline(0, color="k", lw=0.8)
        ax.set_xlim(0, len(q))
        ax.set_ylim(-5, 80)
        ax.set_xlabel("sample", fontsize=8)
        ax.set_ylabel("min margin to a rule [mm]", fontsize=8)
        ax.set_title(f"smallest clearance margin {margins[e]:.1f} mm (GPU evaluator, lower bound)", fontsize=9)
        fig.suptitle(f"MCORE-266 Step 0b · stored wafer leg through the wafer hub (stations {', '.join(k[4])}), "
                     "GPU evaluator", fontsize=10)
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, dpi=66)
        plt.close(fig)
        buf.seek(0)
        imgs.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE, colors=96))
    imgs[0].save(IMG / "p3_wafer_leg.gif", save_all=True, append_images=imgs[1:], duration=110, loop=0, optimize=True)
    torch.cuda.synchronize()
    return {"stations": k[4], "samples": len(q), "tilt_max_deg": round(max(tilts), 2),
            "gpu_min_margin_mm": round(float(min(margins)), 2),
            "gpu_model": "GPU evaluator (training aid): lower bound, pairs beyond rule + 5 mm not refined"}


def main() -> None:
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules

    IMG.mkdir(exist_ok=True)
    rules = load_twin_rules()
    bound = float(rules.value("wafer_paddle_tilt_deg"))
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    out = {"plane_item": "MCORE-266", "bound_deg": bound, "hubs": hub_png(ev, bound), "leg": leg_gif(ev, bound)}
    (PKG / "benchmarks" / "p3_wafer_hub.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    for n in ("p3_wafer_hub.png", "p3_wafer_leg.gif"):
        print(n, f"{(IMG / n).stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
