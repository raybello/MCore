"""Map of the CTS-class hand-off grid (grid.py): per seat, the best heading; colour = what blocks it.
`--ignore UNIT,...` redraws the map as if those units were moved away (their pairs are dropped)."""
import json, math, sys, glob
from collections import Counter
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import footprint as F, lib

F3 = lambda v: v[0] == "own" and v[1] == "fork-neck" and "lid" in v[5]   # F3: neck allocation under the raised lid

def load():
    return [json.loads(l) for f in sorted(glob.glob(str(lib.OUT / "grid_*.jsonl"))) for l in open(f)]

def blockers(r, ignore=()):
    if not r["ik"]:
        return ["no IK"]
    v = [x for x in r["viol"] if not F3(x) and x[2] not in ignore]
    out = sorted({("self" if x[0] == "self" else (x[2] if x[0] in ("own", "other") else ("walls" if x[0] == "walls" else x[0] + ":" + x[2][:18]))) for x in v})
    if r["jm"] is not None and r["jm"] < 10:
        out.append("joint margin")
    return out

def main(out, ignore=(), title=""):
    rows = load()
    best = {}
    for r in rows:
        b = blockers(r, ignore)
        key = (r["x"], r["y"])
        score = (len(b) == 0, r["ik"], -len(b))
        if key not in best or score > best[key][0]:
            best[key] = (score, r, b)
    fig, ax = plt.subplots(figsize=(10, 8.6))
    lib.set_handoffs({})
    F.draw(ax, {"move": {u: (5000, 5000, 0, (0, 0)) for u in ignore}}, title or "CTS-class hand-off on the strict twin", label=False)
    cols = {}
    pal = ["tab:red", "tab:orange", "tab:purple", "tab:brown", "tab:pink", "tab:olive", "tab:cyan", "0.4", "gold", "navy"]
    cnt = Counter()
    for (x, y), (s, r, b) in best.items():
        lab = "PASS" if not b else b[0] if len(b) == 1 else b[0] + " +" + str(len(b) - 1)
        main_b = "PASS" if not b else b[0]
        cnt[main_b] += 1
        if main_b not in cols:
            cols[main_b] = "tab:green" if main_b == "PASS" else ("0.75" if main_b == "no IK" else pal[len([c for c in cols if c not in ("PASS", "no IK")]) % len(pal)])
        ax.scatter(x, y, s=90 if main_b == "PASS" else 45, c=cols[main_b], edgecolors="k", linewidths=0.4, zorder=5)
        if not b:
            h = math.radians(r["h"]); ax.arrow(x - 40 * math.cos(h), y - 40 * math.sin(h), 30 * math.cos(h), 30 * math.sin(h), width=2, color="g", zorder=6)
    for k, c in cols.items():
        ax.scatter([], [], c=c, label=f"{k} ({cnt[k]})", edgecolors="k")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8, title="first blocker (best heading)")
    fig.tight_layout(); fig.savefig(out, dpi=100); print(out, dict(cnt))

if __name__ == "__main__":
    ign = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else ()
    main(sys.argv[1], ign, sys.argv[3] if len(sys.argv) > 3 else "")
