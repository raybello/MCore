"""SI-derived N, mm, MPa. See qualification.md for input provenance and limits."""
from math import pi, hypot, sqrt
from grid2020 import BASE, CAGE

E = 69000
A = 18**2 - pi * 12.25**2 / 4
# C3, E4, M3. Use rectangular stock bounds for plate, bridge and shoe.
profile = sum(map(sum, BASE)) / 1000 * .50
deck = 1000 * 850 * 6.35 * 2.70e-6
base = (profile + deck + 170**2 * 6.35 * 2.70e-6
        + (12 * 18**2 * 29 + 36 * 40 * 20 * 15) * 2.70e-6
        + 56 * .023 + (112 + 36 * 2 + 12 + 4) * .010
        + 2 * (.992 + .830) * .020 * 1.3 + .5)
# M3 already includes 50 g straps. Additional per-member PE kit allowance.
cage = 25.84 + sum(map(len, CAGE)) * .006
cell = 162 - 32.2 - 26 + base + cage + (34.74 - 34.56)

def stiffness(transverse=500, spread=1):
    """Series shortening. spread is horizontal growth on each side per mm depth."""
    a = sqrt(A)
    # Through-going bolt clamps the metal sandwich, no compression via the nut.
    # Approximate the backing by a widening square prism, clipping at front edge
    # (nearest hole centre y=14). Integrate dz / EA at mid-depth of each slice.
    bed = 0
    for j in range(350):
        r = a / 2 + spread * (j + .5) / 10
        bed += .1 / (transverse * 2 * r * (r + min(14, r)))
    terms = {
        "leg": 130 / (E * (.50 / 2700 * 1e6)),
        "two slot lips": 4**3 / (3 * E * (20 * 2**3 / 12) * 2),
        "window webs": 15 / (E * 72),
        "cap": 14**3 / (48 * E * (12.5 * 8**3 / 12)),
        "sole": 14**3 / (48 * E * (9.5 * 6**3 / 12)),
        "shim and plate": (0.83 + 2) / (E * A),
        "backing": bed,
    }
    return 1 / sum(terms.values())

if __name__ == "__main__":
    print("base, cage, cell kg", base, cage, cell)
    print("seat N/mm, half spread, none", *(stiffness(spread=s) for s in [1,.5,0]))


def checks():
    """Print capacities and demands, without treating assumed properties as test data."""
    import json
    from pathlib import Path
    peak = max(json.loads(Path(__file__).with_name("reactions.json").read_text()).values())

    def row(name, capacity, demand):
        print(f"| {name} | {capacity:.3f} | {demand:.3f} | {capacity/demand-1:+.1%} |")

    print("| Limit or capacity | Available | Required | Reserve C/D − 1 |")
    print("|---|---:|---:|---:|")
    row("Base R12 kg", 34, base)
    row("Cage R11 kg", 26, cage)
    row("Loaded station kg", 35, 34.74)
    row("Cell SYS-024 kg", 170, cell)
    push = 200
    move = .2 * 9.81 * 170
    # Four load paths, horizontal force, no help from guard sheets or deck.
    for name, h, w, f in [
        ("Base push", 130, 810, push),
        ("Base move", 130, 810, move),
        ("Cage push", 750.82, 810, push),
        ("Cage move", 750.82, 810, cage * .2 * 9.81),
    ]:
        k = 4 * 3 * E * 7000 / h**3
        d = f / k
        diag = hypot(w, h)
        row(name + " stress MPa", 100, f * h * 10 / (4 * 7000))
        row(name + " drift mm", 1, d)
        row(name + " diagonal change mm", 1, hypot(w + d, h) - diag)
        row(name + " joint moment N mm", 1000 * 10, f * h / 4)
        row(name + " lateral stiffness N/mm", k, f / 1)
    # Conservative independent modes and full external tension added to clamp.
    low6, high6 = (1200 / (k * 6) for k in (.25, .15))
    low5, high5 = (800 / (k * 5) for k in (.25, .15))
    lift = push * 1082 / 810
    for name, load, h in [("push", push, 1082), ("move", move, 1100)]:
        uplift = load * h / 810
        row(name + " sole slip N", .2 * (low6 - uplift), load / 4)
        row(name + " leg slip N", .2 * (low5 - uplift), load / 4)
        row(name + " sole full contact N mm", (low6 - uplift) * 18 / 6, load * 130 / 4)
    row("M6 nut strip N", pi * 4.77 * 5 * .5 * 100 / sqrt(3), high6 + lift)
    row("M5 leg thread strip N", pi * 4.13 * 6 * .5 * 100 / sqrt(3), high5 + lift)
    row("P04 cap bending MPa", 100, (2 * peak + high5) * 14 * 1.5 / (12.5 * 8**2))
    row("P04 sole bending MPa", 100, (2 * peak + high6) * 14 * 1.5 / (9.5 * 6**2))
    row("P07 angle bending MPa", 100, 6 * 2 * peak * 10 / (14.5 * 4**2))
    row("Plywood bearing MPa", 5.3, 2 * peak / A)
    # Two cantilever lips, root distance to centroid 2 mm.
    pull = 2 * 100 * 12 * 2**2 / (6 * 2)
    row("Arm slot N", pull, 1800 / (.15 * 6) + 578)
    row("Anchor slot N", pull, high5 + lift)
    row("Leg angle slot N", pull, high5 + move * 130 / (4 * 10))
    for force, label in [(200, "push"), (cage * .2 * 9.81, "move")]:
        length = hypot(810, 750.82)
        # Diagnostic one-active-brace example only. Opposite direction needs a pair.
        area = 10 * 1.0
        row(label + " trial diagonal axial N", 100 * area, force * length / 810)
        row(label + " trial diagonal stiffness N/mm", E * area * 810**2 / length**3, force)
    row("Two crossed pairs mass kg", 26 - cage, 4 * length * area * 2.70e-6)
    row("PE resistance ohm (wire only)", .1, .0175 * (2 / 2.5 + 1 / 6))
    row("Cage bond kit kg", 26 - 25.84, cage - 25.84)


if __name__ == "__main__":
    from contextlib import redirect_stdout
    from pathlib import Path
    with Path(__file__).with_name("reserves.md").open("w") as report:
        with redirect_stdout(report):
            print("# Frame acceptance screens\n")
            print("Generated by qualification.py. See [assumptions and scope](qualification.md). Negative margins prohibit release.\n")
            checks()
