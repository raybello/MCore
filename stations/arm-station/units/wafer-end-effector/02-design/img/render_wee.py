#!/usr/bin/env python3
"""ARM-WEE plots from the calcs (matplotlib). Run after calcs/wee_arm_check.py:

    python3 render_wee.py      # writes arm_path_clearance.png, handoff_summary.png
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
D = json.loads((HERE.parent / "calcs" / "wee_arm_check_traces.json").read_text())
TR, SU = D["traces"], D["summary"]

keys = [k for k in TR if TR[k]]
fig, axs = plt.subplots(len(keys), 1, figsize=(11, 2.1 * len(keys)), sharex=False)
for ax, k in zip(axs, keys):
    tr = TR[k]
    s = [r[1] for r in tr]
    ax.plot(s, [r[2] for r in tr], color="#2F6FB5", lw=1.6, label="to other stations / enclosure (rule 20 mm)")
    ax.plot(s, [r[4] for r in tr], color="#C77A1E", lw=1.2, label="joint margin deg (rule 10)")
    ax.axhline(20, color="#2F6FB5", ls="--", lw=0.8)
    ax.axhline(10, color="#C77A1E", ls=":", lw=0.8)
    seg0, x0 = None, 0
    for r in tr:
        if r[0] != seg0:
            ax.axvline(r[1], color="#999", lw=0.5)
            ax.text(r[1] + 1, 2, r[0], fontsize=7, color="#555")
            seg0 = r[0]
    m = min(tr, key=lambda r: r[2])
    ax.set_title(f"{k}: min {m[2]:.1f} mm ({m[6]}) at {m[0]} ", fontsize=9, loc="left")
    ax.set_ylim(0, min(160, max(r[2] for r in tr) + 10))
    ax.set_ylabel("mm / deg", fontsize=8)
    ax.tick_params(labelsize=7)
axs[0].legend(fontsize=7, loc="upper right")
axs[-1].set_xlabel("path length along approach / release / retreat / lift (mm), 3 mm steps", fontsize=8)
fig.suptitle("ARM-WEE: arm + master + designed fork (+ wafer) along every hand-off path (wee_arm_check.py)", fontsize=10)
fig.tight_layout()
fig.savefig(HERE / "arm_path_clearance.png", dpi=110)

rows = [(k, v) for k, v in SU.items() if isinstance(v, dict) and "score" in v]
fig, ax = plt.subplots(figsize=(10, 0.42 * len(rows) + 1.2))
names = [k for k, _ in rows]
sc = [v["score"] for _, v in rows]
ax.barh(names, sc, color=["#46A758" if x >= 0 else "#E5484D" for x in sc])
ax.axvline(0, color="k", lw=0.8)
for i, (k, v) in enumerate(rows):
    ax.text(max(v["score"], 0) + 0.02, i, f"{v.get('other_mm', '')} mm, {v.get('jm_deg', '')} deg", va="center", fontsize=7)
ax.set_xlabel("ARM-INT study score along the whole path (>= 0 meets every rule)", fontsize=8)
ax.tick_params(labelsize=7)
ax.set_title("ARM-WEE hand-off paths with the designed fork", fontsize=10, loc="left")
fig.tight_layout()
fig.savefig(HERE / "handoff_summary.png", dpi=110)
print("wrote arm_path_clearance.png, handoff_summary.png")
