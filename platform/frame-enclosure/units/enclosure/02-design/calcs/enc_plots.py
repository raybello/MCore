#!/usr/bin/env python3
"""FRM-ENC charts for design.md and the PR: img/arm_clearance.png (calc R) and img/air_balance.png (calc A).
Needs matplotlib; run after enc_arm_check.py:  python3 enc_plots.py
"""
import contextlib
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
with contextlib.redirect_stdout(io.StringIO()):
    import enc_calcs as C  # noqa: E402

tr = json.loads((HERE / "enc_arm_check_traces.json").read_text())
names = list(tr)
enc = [tr[n]["enc_min"] for n in names]
wall = [tr[n]["wall"] for n in names]
fig, ax = plt.subplots(figsize=(11, 6.5), dpi=130)
y = range(len(names))
ax.barh([i + 0.2 for i in y], enc, height=0.38, color="#C98A1B", label="nearest enclosure part (rule ≥ 20 mm)")
ax.barh([i - 0.2 for i in y], wall, height=0.38, color="#5B7A99", label="walls / roof inner faces (rule ≥ 30 mm)")
ax.axvline(20, color="#C98A1B", ls="--", lw=1)
ax.axvline(30, color="#5B7A99", ls="--", lw=1)
for i, n in enumerate(names):
    ax.text(enc[i] + 2, i + 0.2, f"{enc[i]:.0f}  {tr[n]['body'].replace('ENC ', '')}", va="center", fontsize=7)
ax.set_yticks(list(y))
ax.set_yticklabels(names, fontsize=8)
ax.invert_yaxis()
ax.set_xlabel("minimum distance along the whole path [mm] (ARM-INT model, 3 mm steps, continuous IK)")
ax.set_title("FRM-ENC calc R: arm clearance to the enclosure on every hand-off path — 0 failures\n"
             f"min enclosure part {min(enc):.1f} mm, min wall/roof {min(wall):.1f} mm", fontsize=10)
ax.legend(loc="upper right", fontsize=8)
ax.set_xlim(0, max(enc + wall) + 60)
fig.tight_layout()
fig.savefig(IMG / "arm_clearance.png")

fig, ax = plt.subplots(figsize=(8, 5), dpi=130)
vs = [0.08 + 0.01 * i for i in range(25)]
for lm, col in ((0.5, "#8FB3D9"), (1.0, "#2E5C8A"), (2.0, "#14304D")):
    ax.plot(vs, [C.cell_p(C.A_F * v, lm) for v in vs], color=col, label=f"shutter closed, leakage ×{lm}")
ax.plot(vs, [C.cell_p(C.A_F * v, 1.0, True) for v in vs], color="#C0392B", ls="--", label="WET shutter open (≤ 20 s)")
ax.axhspan(2, 5, color="#2E8B57", alpha=0.12, label="R03 band +2…5 Pa")
ax.axhline(-1, color="#C0392B", lw=0.8, ls=":")
ax.axvspan(0.1, 0.3, color="#999", alpha=0.08)
ax.set_xlabel("FFU face velocity [m/s] (R03 range 0.1–0.3 shaded)")
ax.set_ylabel("cell pressure vs room [Pa]")
ax.set_title("FRM-ENC calc A: cell pressure; the Δp loop picks the velocity that holds +3.5 Pa", fontsize=10)
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(IMG / "air_balance.png")
print("wrote img/arm_clearance.png, img/air_balance.png")
