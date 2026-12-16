"""Top view of the swept arm, fork and wafer (out/swept_*.npy from swept.py; regenerated, not committed) for the CTS
hand-off at today's seat with headings 35 / 42 / 48 deg (candidate B), colour = bench z. Writes ../../img/cts_spn_swept_B.png."""
import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import footprint as F, lib
fig, axs = plt.subplots(1, 3, figsize=(21, 7))
for ax, h in zip(axs, (35, 42, 48)):
    lib.set_handoffs({"CTS-SPN": {"xy": [535, 728], "heading": h}})
    F.draw(ax, {"move": {"CTS-SPN": (0, 0, h - 68, (535, 728))}}, f"CTS heading {h}: swept arm+fork (z colour)")
    P = np.load(lib.OUT / f"swept_535_728_{h}.npy")[::7]
    s = ax.scatter(P[:, 0], P[:, 1], c=P[:, 2], s=0.3, cmap="viridis", vmin=186, vmax=800, alpha=0.4)
    ax.set_xlim(0, 700); ax.set_ylim(300, 850)
fig.colorbar(s, ax=axs, shrink=0.6); fig.savefig(sys.argv[1], dpi=90)
