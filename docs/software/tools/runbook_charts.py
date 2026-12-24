"""Assemble the runbook visuals that are not plain screenshots (MCORE-261, docs/software/run-a-recipe.md).

* `rb-05-playback.gif`: the frames the Playwright runbook capture took of the 3D view while it played the run SW-ORC
  recorded on the virtual clock (`GET /runs/{id}/trajectory`), at 100x.
* `rb-06-clearance.png`: per step of each captured run, the tightest clearance to the cell against its rule
  (`GET /runs/{id}/performance`: slack = distance - rule), the read-out the app shows.

    python docs/software/tools/runbook_charts.py --frames .work/runbook-frames --perf .work --out docs/software/img/runbook
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def gif(frames_dir: Path, out: Path, width: int = 960, ms: int = 120) -> int:
    from PIL import Image
    files = sorted(frames_dir.glob("f*.png"))
    if not files:
        return 0
    imgs = []
    for f in files:
        im = Image.open(f).convert("RGB")
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        imgs.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=ms, loop=0, optimize=True)
    return len(imgs)


def clearance_chart(perf_files: list[Path], out: Path) -> int:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    runs = [json.loads(p.read_text()) for p in sorted(perf_files)]
    runs = [r for r in runs if r.get("steps")]
    if not runs:
        return 0
    fig, axes = plt.subplots(len(runs), 1, figsize=(11, 2.6 * len(runs)), squeeze=False)
    for ax, r in zip(axes[:, 0], runs):
        xs, ys, cs = [], [], []
        for st in r["steps"]:
            m = (st.get("perf") or {}).get("min_clearance")
            if m:
                xs.append(st["index"])
                ys.append(m["slack_mm"])
                cs.append({"ok": "#2e7d32", "amber": "#b26a00", "red": "#c62828"}[m["status"]])
        ax.bar(xs, ys, color=cs, width=0.8)
        ax.axhline(0, color="#444", lw=0.8)
        s = r["summary"]
        m = s.get("min_clearance") or {}
        unit = str(m.get("b", "")).split("|")[0]
        ax.set_title(f"{r['case']}: virtual cycle {r['cycle_s']:.1f} s, timing {r['timing']}, "
                     f"tightest (least slack) {m.get('distance_mm', 0):.2f} mm vs rule {m.get('rule_mm', 0):g} mm "
                     f"({m.get('a', '')} to {unit}/{m.get('b_part', '')}), {s['amber_motions']} amber, {s['red_motions']} red",
                     fontsize=9, loc="left")
        ax.set_ylabel("slack mm\n(distance - rule)", fontsize=8)
        ax.set_xlabel("step", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(axis="y", lw=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return len(runs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", type=Path, required=True)
    ap.add_argument("--perf", type=Path, required=True, help="folder with the runbook-perf-*.json the capture wrote")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    n = gif(a.frames, a.out / "rb-05-playback.gif")
    k = clearance_chart(list(a.perf.glob("runbook-perf-*.json")), a.out / "rb-06-clearance.png")
    print(f"rb-05-playback.gif: {n} frames; rb-06-clearance.png: {k} runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
