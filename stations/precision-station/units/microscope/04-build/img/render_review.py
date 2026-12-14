#!/usr/bin/env python3
"""PRS-OPT design-review visuals (AGENTS.md 6a), generated from the CAD — do not edit the PNGs by hand.

    python3 render_review.py        (needs cadquery, matplotlib, numpy; CadQuery 2.8)

Outputs next to this script:
  opt_on_bridge_iso.png   PRS-OPT assembly (02-design/cad/prs_opt_assembly.step) placed at H_w = 240 on the PRS-MFR
                          rev. B assembly (metrology-frame/02-design/cad/step/PRS-MFR_assembly_h272p5.step)
  opt_face_pattern.png    bridge-face hole pattern: PRS-OPT holes (prs_opt_params.py) vs the PRS-MFR assumption
                          (metrology-frame/02-design/calcs/params.py), front view
"""
import importlib.util
import sys
from pathlib import Path

import cadquery as cq
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

HERE = Path(__file__).resolve().parent
UNIT = HERE.parents[1]
MFR = UNIT.parent / "metrology-frame"
sys.path.insert(0, str(UNIT / "02-design" / "cad"))
import prs_opt_params as P  # noqa: E402

spec = importlib.util.spec_from_file_location("mfr_params", MFR / "02-design" / "calcs" / "params.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
H_W = M.H_W


def tris(shape, tol=0.6):
    out = []
    for s in shape.solids().vals():
        v, f = s.tessellate(tol, 0.5)
        v = np.array([(p.x, p.y, p.z) for p in v])
        out.append(v[np.array(f)])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def shade(t, base, light=np.array([0.4, -0.6, 0.7])):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    k = 0.35 + 0.65 * np.abs(n @ (light / np.linalg.norm(light)))
    return np.clip(np.array(base)[None, :] * k[:, None], 0, 1)


def iso():
    mfr = cq.importers.importStep(str(MFR / "02-design/cad/step/PRS-MFR_assembly_h272p5.step"))
    opt = cq.importers.importStep(str(UNIT / "02-design/cad/prs_opt_assembly.step")).translate((0, 0, H_W))
    fig = plt.figure(figsize=(9, 10), dpi=130)
    ax = fig.add_subplot(projection="3d", proj_type="ortho")
    allt, allc = [], []
    for shape, col in ((mfr, (0.80, 0.82, 0.86)), (opt, (0.95, 0.55, 0.15))):
        t = tris(shape)
        if shape is mfr:  # crop the PRS-MFR view to the bridge region
            c = t.mean(axis=1)
            t = t[(c[:, 2] > 230) & (np.abs(c[:, 0]) < 160)]
        allt.append(t); allc.append(shade(t, col))
    t = np.concatenate(allt)  # one collection, so matplotlib depth-sorts face by face
    ax.add_collection3d(Poly3DCollection(t, facecolors=np.concatenate(allc), edgecolors=(0, 0, 0, 0.06), linewidths=0.1))
    ax.set_xlim(-160, 160); ax.set_ylim(-160, 160); ax.set_zlim(230, 550)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=18, azim=-60); ax.set_axis_off()
    ax.set_title("PRS-OPT (orange) on the PRS-MFR rev. B bridge plate, H_w = 240 mm\n"
                 f"axis {P.BODY_D / 2 + P.FLANGE_T + P.BP_T:.1f} mm in front of the face (ICD-08 8.6); "
                 f"mass 1.25 kg est. (≤ 1.5 kg, R12 rev. B accepted)", fontsize=10)
    fig.savefig(HERE / "opt_on_bridge_iso.png", bbox_inches="tight"); plt.close(fig)


def face():
    fig, ax = plt.subplots(figsize=(8, 9), dpi=130)
    # bridge plate pad (front face) and the OPT-BP outline, station frame x, z
    z0 = M.CLEAR_NOM
    ax.add_patch(plt.Rectangle((-105, z0), 210, M.BP_H, fc="#dfe3ea", ec="#555", label=f"PRS-MFR bridge-plate pad (z {z0:.1f}–{z0 + M.BP_H:.1f})"))
    ax.add_patch(plt.Rectangle((-P.BP_W / 2, H_W + P.BP_Z0), P.BP_W, P.BP_H, fc="#ffd9b3", ec="#c66", lw=1.5,
                               label=f"PRS-OPT back plate OPT-BP 90 × 120 (z {H_W + P.BP_Z0:.0f}–{H_W + P.BP_Z0 + P.BP_H:.0f})"))
    for i, (x, z) in enumerate([(sx * P.M6_PITCH_X / 2, H_W + zz) for sx in (-1, 1) for zz in P.M6_Z]):
        ax.add_patch(plt.Circle((x, z), 3.3, fc="#2a7", ec="k", label="PRS-OPT M6 (keep)" if i == 0 else None))
    for i, zz in enumerate(P.DOWEL_Z):
        ax.add_patch(plt.Circle((0, H_W + zz), 2.0, fc="#06c", ec="k", label="PRS-OPT Ø4 H7 dowel (keep)" if i == 0 else None))
    ear_x = (P.BODY_W / 2 + P.FLANGE_W / 2) / 2
    zc = H_W + P.BODY_Z0 + P.BODY_H / 2
    for i, sx in enumerate((-1, 1)):
        ax.add_patch(plt.Circle((sx * ear_x, zc), 2.1, fc="#999", ec="k", label="OPT-BP M5 focus-clamp tap" if i == 0 else None))
    for i, (x, z) in enumerate(M.OPT_PAT):
        ax.plot(x, M.OPT_PAT_ZC + z, "rx", ms=10, mew=2, label="PRS-MFR params.py M6 (to change)" if i == 0 else None)
    for i, (x, z) in enumerate(M.OPT_DOWELS):
        ax.plot(x, M.OPT_PAT_ZC + z, "r+", ms=14, mew=2, label="PRS-MFR params.py dowel (to change)" if i == 0 else None)
    ax.annotate(f"M6 centre H_w+{sum(P.M6_Z) / 2:.0f} = z {H_W + sum(P.M6_Z) / 2:.0f}\n(PRS-MFR: H_w+{M.OPT_PAT_ZC - H_W:.0f})",
                (P.M6_PITCH_X / 2, H_W + sum(P.M6_Z) / 2), (55, H_W + 150), arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.annotate("dowels at x 0, z 310 / 407\n(PRS-MFR: x ±35 → overlaps\nthe M5 clamp taps at x ±35, z 358)",
                (35, zc), (55, H_W + 75), arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.set_xlim(-110, 140); ax.set_ylim(z0 - 5, z0 + M.BP_H + 5); ax.set_aspect("equal")
    ax.set_xlabel("x (mm, station frame)"); ax.set_ylabel("z above granite (mm)")
    ax.set_title("ICD-08 8.6 face pattern, front view (looking +Y)\nPRS-OPT keeps the PR #5 pattern; PRS-MFR updates OPT_PAT_ZC / OPT_DOWELS", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=7)
    fig.savefig(HERE / "opt_face_pattern.png", bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    face()
    iso()
    print("wrote", sorted(p.name for p in HERE.glob("*.png")))
