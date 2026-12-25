"""C4 retrofit. Condense the existing beam stiffness matrix onto candidate pads.
Use mm and N. No deck stiffness. Bench assumptions from FRM-STD S3/S6.
"""

from grid2020 import CANDIDATES as feet, SELECTED, UNITS, pad
import sys, itertools
from qualification import stiffness, cage, profile

sys.path.insert(0, str(UNITS / "base-frame/02-design/calcs"))
import calcs as c
import numpy as np

l = c.LY
l.EXT_I_MM4 = 7000
l.EXT_IT_MM4 = 1000  # provisional torsion constant
l.EXT_KG_PER_M = 0.50
kg = c.loaded_prs_kg()[0]

c.STATION_LOADS["PRS"] = (kg, 210, 650, "live")
c.ENCLOSURE_KG = cage
legacy_mass = c.frame_mass

def corrected_mass():
    parts = legacy_mass()
    parts["4040 extrusion"] = profile
    return parts

c.frame_mass = corrected_mass


class Grid(c.Grillage):
    def stations(self, axis, pos, a, b):
        return sorted(
            set(super().stations(axis, pos, a, b))
            | {y for x, y in l.LEG_XY if axis == "y" and x == pos and a <= y <= b}
        )


pads = np.array([pad(*xy) for xy in feet])


sys.path.insert(0, str(UNITS / "cell-stand/02-design/calcs"))
from pad_compliance import bench

B = bench(pads)


def model(pin):
    initial_feet = l.LEG_XY
    l.LEG_XY = feet
    g = Grid(pin, 25)
    l.LEG_XY = []

    def capture(K, F):
        g.K = np.array(K)

    # Capture the unrestrained C4 matrix before solving the support problem.
    original = c.gauss
    try:
        c.gauss = capture
        g.solve_full({})
    finally:
        c.gauss = original
        l.LEG_XY = initial_feet
    loads = c.base_loads(g)
    extra = 170 + sum(loads.values()) / c.G
    cases = [
        loads,
        c.base_loads(g, extra_kg=extra),
        c.base_loads(g, extra_kg=extra, extra_at="perimeter"),
    ]
    other = c.base_loads(g, skip="PRS")
    cases += [
        {p: v - loads.get(p, 0) + other.get(p, 0) for p, v in f.items()} for f in cases
    ]
    F = np.zeros((len(g.K), 6))
    for j, f in enumerate(cases):
        for p, v in f.items():
            F[g.dof[p, "w"], j] = -v
    ids = [g.dof[p, "w"] for p in feet]
    # Condense translation and both rotations to compare finite shoe restraint and pins.
    for axis in ["a", "b"]:
        ids.extend(g.dof[p, axis] for p in feet)
    free = np.delete(np.arange(len(F)), ids)
    K = g.K
    A = np.linalg.solve(
        K[np.ix_(free, free)], np.column_stack([F[free], -K[np.ix_(free, ids)]])
    )
    H = K[np.ix_(ids, free)] @ A
    W = [i for k, i in g.dof.items() if k[1] == "w"]

    def run(sel, k=stiffness(), detail=False, fixed=None):
        I = list(sel)
        if fixed is None:
            fixed = not pin
        S = np.zeros((len(ids), len(ids)))
        S[np.ix_(I, I)] = np.linalg.inv(B[np.ix_(I, I)] + np.eye(len(I)) / k)
        if fixed:
            # Flat sole contact 18 square on a local elastic bed. Couple
            # its rotational compliance in series with the 130 mm leg.
            kr = 1 / (12 / (k * 18**2) + 130 / (l.E_AL * l.EXT_I_MM4))
            for axis in [1, 2]:
                rot = np.array(I) + axis * len(feet)
                S[rot, rot] = kr
        d = np.linalg.solve(K[np.ix_(ids, ids)] + H[:, 6:] + S, F[ids] - H[:, :6])
        R = (S @ d)[: len(feet)]
        w = F * 0
        w[ids] = d
        w[free] = A[:, :6] + A[:, 6:] @ d
        if detail:
            run.reactions = R[I].copy()
            print(
                "critical",
                [
                    k
                    for k, i in g.dof.items()
                    if i == W[abs(w[W, :3]).max(axis=1).argmax()]
                ],
            )
            assert np.allclose(R.sum(axis=0), F.sum(axis=0), atol=0.01)
            print(
                "Per-pad reactions (N), columns nominal / area / perimeter / same without PRS"
            )
            print(R[I].round(2))
            print("Bench movement mm", (B @ R)[I].max(axis=1).round(4))
            # Beam end actions K_e d_e in N, N mm.
            shear = moment = 0
            for L, bend, _, ei, _, name, *rest in g.elems:
                p, q, r, s = w[list(bend)]
                shear = max(
                    shear, abs(ei / L**3 * (12 * (p - r) + 6 * L * (q + s))).max()
                )
                moment = max(
                    moment,
                    abs(ei / L**2 * (6 * (p - r) + L * (4 * q + 2 * s))).max(),
                    abs(ei / L**2 * (6 * (p - r) + L * (2 * q + 4 * s))).max(),
                )
            print(
                "Peak shear N, bending N mm, stress MPa",
                shear,
                moment,
                moment * 10 / l.EXT_I_MM4,
            )
        return np.array([abs(w[W, :3]).max(), abs(w[W, :3] - w[W, 3:]).max(), R.max()])

    return run


models = [model(p) for p in (False, True)]


def report():
    """Reject any redundant support. Write traceable reactions for stand S3."""
    from pathlib import Path
    import json
    import yaml

    here = Path(__file__).resolve().parent
    layout = yaml.safe_load(
        (UNITS.parents[2] / "00-program/layout/placements.yaml").read_text()
    )
    assert layout["frames"]["PRS"]["position"][:2] == [210, 650]
    boxes = [(x0, y0, x1, y1) for _, x0, y0, x1, y1, *_ in l.UNDER_DECK]
    boxes.extend(
        [
            (40, 215, 495, 545),
            (60, 45, 225, 115),
            (22, 50, 58, 210),
            (960, 470, 1000, 530),
            (36, 395, 40, 475),
        ]
    )
    for k in ("ELC-MCB", "ELC-TMB", "ELC-IOB"):
        box = layout["units"][k]["envelope"]
        boxes.append((*box["min"][:2], *box["max"][:2]))
    boxes.extend([(x - 40, y - 20, x + 40, y + 20) for _, x, y in l.PASS_THROUGHS])
    for x, y in pads[list(SELECTED)]:
        assert 20 <= x <= 980 and 20 <= y <= 830
        for a, b, cx, cy in boxes:
            assert x + 10 < a or x - 10 > cx or y + 10 < b or y - 10 > cy, (
                x,
                y,
                a,
                b,
                cx,
                cy,
            )
    rows = [
        "# Support removal screen",
        "",
        "Generated by frame2020.py. Each cell shows static / PRS change in mm. Changes compare the worse of the two joint models before and after removal.",
        "",
        "| Removed foot (deck X,Y) | Bolted, rigid | Pinned | Static Δ | PRS Δ | Decision |",
        "|---|---|---|---:|---:|---|",
    ]
    for f in models:
        print(f(SELECTED, detail=True))
        for spread in (.5, 0):
            print("spread", spread, f(SELECTED, stiffness(spread=spread)))

    def results(ids):
        return np.array([f(ids)[:2] for f in models])

    baseline = results(SELECTED).max(axis=0)
    assert np.all(baseline <= [0.75, 0.22])
    for j in (None, *SELECTED):
        r = results([i for i in SELECTED if i != j])
        diff = r.max(axis=0) / baseline - 1
        label = "All feet fitted" if j is None else f"{SELECTED.index(j) + 1} {feet[j]}"
        assert j is None or not (
            np.all(abs(diff) < 0.05) and np.all(r.max(axis=0) <= [0.75, 0.22])
        )
        rows.append(
            f"| {label} | {r[0, 0]:.4f} / {r[0, 1]:.4f} | {r[1, 0]:.4f} / {r[1, 1]:.4f} | {diff[0]:+.1%} | {diff[1]:+.1%} | {'Baseline' if j is None else 'Keep'} |"
        )
    rows += [
        "",
        "## Vertical reaction envelopes",
        "",
        "Values in N. The stand beam check conservatively applies the maximum at each bolt simultaneously.",
        "",
        "| Foot | Peak reaction |",
        "|---|---:|",
    ]
    peaks = np.maximum(*[f.reactions for f in models]).max(axis=1)
    for i, v in enumerate(peaks, 1):
        rows.append(f"| {i} | {v:.2f} |")
    (here / "reactions.json").write_text(
        json.dumps(
            {str(feet[i]): round(v, 3) for i, v in zip(SELECTED, peaks)}, indent=2
        )
        + "\n"
    )
    (here / "support-screen.md").write_text("\n".join(rows) + "\n")
    if "--search" in sys.argv:
        # A pinned failure suffices to reject a layout. No compulsory corners.
        for n in range(11, 2, -1):
            best = float("inf")
            for sel in itertools.combinations(range(len(feet)), n):
                pin = models[1](sel)[:2]
                score = max(pin / [0.75, 0.22])
                if score <= 1:
                    score = max(score, max(models[0](sel)[:2] / [0.75, 0.22]))
                best = min(best, score)
            print(n, best, flush=True)
            assert best > 1


if __name__ == "__main__":
    report()
