"""SI-derived N, mm, MPa. See qualification.md for input provenance and limits."""
from math import pi, hypot, sqrt, log, ceil
from runpy import run_path
from grid2020 import BASE, CAGE, UNITS

E = 69000
A = 18**2 - pi * 12.25**2 / 4
# C3, E4, M3. Use rectangular stock bounds for plate, bridge and shoe.
profile = sum(map(sum, BASE)) / 1000 * .50
deck = 1000 * 850 * 6.35 * 2.70e-6
base = (profile + deck + 170**2 * 6.35 * 2.70e-6
        + (12 * 18**2 * 29 + 36 * 40 * 20 * 15) * 2.70e-6
        + 56 * .023 + (112 + 36 * 2 + 12 + 4) * .010
        + 2 * (.992 + .830) * .020 * 1.3 + .5)
# M3 already includes film, clips, angles, 38 sets and 50 g moving straps.
# No credit for removing film. Purchased cage section capped by mass.
# Upper material area rounded up from enc_parts.json, 1.3 kg/m² replaced by 6.
fields = 2.544
tracks = 17.5  # metres, 10 x 2 aluminium
keys = 250
gross = (25.84 + sum(map(len, CAGE)) * .006
        - sum(map(sum, CAGE)) / 1000 * (.50 - .44)
        + fields * (6 - 1.3) + .36
        + tracks * 20 * .00270 + keys * .0015 + .12)
base += .75  # fitted hardware, load bars, pedestal backing pads
cage = 39.4  # load at full R11, including reserve
# Recompute after running the programme mass roll-up. Book a separate 1 kg.
programme = run_path(str(UNITS.parents[2] / "00-program/requirements/calcs/mass_rollup.py"))
high = sum(item["high"] for item in programme["LINES"])
cell = ceil(high * 1000) / 1000 + (34.74 - 34.56) + 1


def stiffness(transverse=500, spread=0):
    """No spread through 5 mm residual wood by default. Units N/mm."""
    # Compression area is limited to the sole / Ø20 insert intersection.
    area = pi * (9**2 - (12.25 / 2)**2)
    a = sqrt(area)
    bed = 5 / (transverse * a * (a + 10 * spread))
    terms = {
        "leg": 130 / (E * 160),
        "rail bearing lands": 20 / (E * 2 * 4 * 18),
        "window webs": 12 / (E * 72),
        "cap": 14**3 / (48 * E * (12.5 * 8**3 / 12)),
        "sole": 14**3 / (48 * E * (9.5 * 9**3 / 12)),
        "shim, plate and insert": (0.83 + 2 + 30) / (E * area),
        "backing": bed,
    }
    return 1 / sum(terms.values())


def checks():
    """Print capacities and demands, without treating assumed properties as test data."""
    import json
    from pathlib import Path
    peak = max(json.loads(Path(__file__).with_name("reactions.json").read_text()).values())

    failures = []

    def row(name, capacity, demand):
        if demand > capacity:
            failures.append(name)
        print(f"| {name} | {capacity:.3f} | {demand:.3f} | {capacity/demand-1:+.1%} |")

    print("| Limit or capacity | Available | Required | Reserve C/D − 1 |")
    print("|---|---:|---:|---:|")
    row("Base R12 kg", 32, base)
    row("Cage R11 kg", cage, gross)
    row("Loaded station kg", 35, 34.74)
    row("Cell SYS-024 kg", 170, cell)
    row("No-spread seat stiffness N/mm", stiffness(), 10000)
    push, move = 200, .2 * 9.81 * 170
    for name, f in [("push", push), ("move", move)]:
        leg = f / 4
        drift = leg * 130**3 / (3 * E * 7000) + .15
        row("Base " + name + " stress MPa", 100, leg * 130 * 10 / 7000)
        row("Base " + name + " drift mm", 1, drift)
        row("Base " + name + " diagonal change mm", 1, hypot(810 + drift, 130) - hypot(810, 130))
        row("Base " + name + " lateral stiffness N/mm", f / drift, f)
    # Open-front box. No door, hinge, latch or guard switch reaction.
    # Each side takes up to |Fy| + 810/960 |Fx| for an edge load.
    # Bound for any azimuth with Cauchy-Schwarz. Effective widths exclude holes.
    h, w, d = 770.82, 960, 810
    g, t, pitch, boss = 700, 4.5, 70, 8
    for name, f in [("push", push), ("move", cage * .2 * 9.81)]:
        lateral = f * hypot(1, d / w)
        def wall(force, span, height, lines=2):
            shear = force * height / (g * t * span)
            chord = 2 * force * height**3 / (3 * E * 160 * span**2)
            # Two edges per wall including key clearance, bearing and track movement.
            return shear + chord + lines * .025
        left = wall(lateral, 770, h)
        right = wall(lateral, 430, h)
        rear = wall(f, 880, h, 4)
        roof = wall(f, 500, d)
        # Torsion of three-sided box increases front displacement.
        dx = rear + roof + (left + right) * d / w
        dy = max(left, right)
        row("Cage " + name + " X drift mm", .8, dx)
        row("Cage " + name + " Y drift mm", .8, dy)
        row("Cage " + name + " diagonal mm", .8, hypot(w + dx, h) - hypot(w, h))
        row("Cage " + name + " lateral stiffness N/mm", f / max(dx, dy), f / .8)
        q = lateral / 430
        load = 2 * q * pitch
        row(name + " key bearing MPa", 30, load / (boss * t))
        row(name + " key tear MPa", 18, load / (2 * (10 - boss/2) * t))
        row(name + " dog bearing MPa", 100, load / (3 * 1.5))
        row(name + " key shear MPa", 55, load / (pi * 5**2 / 4))
        # Elastic edge allowance includes pin shear, track strain and sheet bearing.
        slip = (.004 + load * 6 / (25000 * pi * 5**2 / 4)
                + load * pitch / (69000 * 20) + load / (2000 * t))
        row(name + " single edge slip mm", .025, slip)
        rigidity = 2000 * t**3 / 12  # omit Poisson benefit
        row(name + " continuous bay buckling N/mm", 5.34 * pi**2 * rigidity / 810**2, q)
        row(name + " PC shear MPa", 18, q / t)
        row(name + " track end bearing MPa", 100, lateral * h / 430 / 20)
        row(name + " post shortening mm", .1, lateral * h**2 / (430 * E * 160))
    # Two orthogonal stretched strips, total effective breadth 500 mm.
    # Solve vertical equilibrium with 0.100 mm slip at both ends.
    for name, force in [("probe", 30), ("lean", push)]:
        span, breadth, thick = 992, 500, 4.9
        lo, hi = 0., 100.
        for _ in range(50):
            z = (lo + hi) / 2
            length = hypot(span, 2*z)
            strain = max(0, length / (span + .20) - 1)
            tension = 2000 * thick * breadth * strain
            if 4 * tension * z / length < force:
                lo = z
            else:
                hi = z
        row(name + " panel intrusion mm", 30, z)
        # Local stress from ENC E2, superpose membrane tension.
        stress = 3*force/(2*pi*thick**2)*(1.38*log(2*span/(pi*6))+1)
        row(name + " local + membrane MPa", 60, stress + 2000*strain)
        edge = tension * pitch / breadth
        row(name + " radial displacement mm", .1, .004 + edge*(6/(25000*pi*5**2/4) + pitch/(69000*20) + 1/(2000*thick)))
        row(name + " radial dog bearing MPa", 100, edge/(3*1.5))
        row(name + " radial PC bearing MPa", 30, edge/(boss*thick))
    for gauge in [4.5, 4.9]:
        row(f"R14 {gauge} mm plug energy J", 36*.021*gauge**2/2, 5)
    # Transport fixture is positively located. Do not credit friction.
    low6, high6 = (1200 / (k * 6) for k in (.25, .15))
    low5, high5 = (800 / (k * 5) for k in (.25, .15))
    lift = move * 1100 / 810
    leg = move / 4
    pry = leg * 130 / 7
    # ISO 3506-2 full-load nut, versus 6063 tapped leg. Exclude thread leads.
    for name, diameter, length, preload, proof in [
        ("M6 nut", 4.77, 4, high6, 250),
        ("M5 core", 4.13, 10, high5, 150),
    ]:
        row(name + " strip N", pi * diameter * length * .5 * proof / sqrt(3), preload + lift + pry)
    row("Sole M6 proof N", 450*20.1, high6 + lift + pry)
    row("Cap M5 proof N", 450*14.2, high5 + lift + pry)
    row("M6 plate bearing MPa", 180, leg / (6 * 2))
    row("Fitted bush net shear MPa", 100, leg / (2 * .6 * 8.9))
    row("M5 shoulder shear MPa", 100, leg / (pi * 5**2 / 4))
    row("P04 cap bending MPa", 200, (2 * peak + high5 + pry) * 14 * 1.5 / (12.5 * 8**2))
    row("P04 sole bending MPa", 200, (2 * peak + high6 + pry) * 14 * 1.5 / (9.5 * 9**2))
    row("P07 angle bending MPa", 200, 6 * 2 * peak * 10 / (14.5 * 6**2))
    row("Plywood bearing MPa", 5.3, 2 * peak / (pi * 10**2))
    # T-bar on two cantilever lips. 1.5 mm root, 3 mm lever. Controlled clamp.
    pull = 2 * 150 * 32 * 1.5**2 / (6 * 3)
    row("Cage anchor slot N", pull, 240 + push * 1082 / 810)
    # Hole 10 from the upper bar end. Only the symmetric 18 mm is effective.
    row("Cage corner slot N", pull * 18/32, 240 + push * 1082 / 810)
    row("Anchor bar strip N", pi * 4.13 * 2.5 * .5 * 150 / sqrt(3), 240 + push * 1082 / 810)
    row("Cage anchor shear MPa", 100, push / (pi * 4.13**2 / 4))
    row("Cage corner backing bearing MPa", 100, (240 + push * 1082/810)/(18*4))
    row("Leg retainer slot N", pull, 350 + lift)
    row("P07 dog shear MPa", 100, leg/(pi*3**2/4))
    row("M6 fitted shank shear MPa", 100, leg/(pi*6**2/4))
    row("Arm bridge bearing MPa", 100, 2578/(2*3*22))
    row("Pedestal through bolt N", 450 * 20.1, 1800 / (.15 * 6) + 578)
    row("P03 backing bridge MPa", 200, (2000+578) * 12 * 1.5 / (15 * 6**2))
    row("PE resistance ohm (wire only)", .1, .0175 * (2 / 2.5 + 1 / 6))
    if failures:
        raise SystemExit(f"Failed limits: {failures}")


if __name__ == "__main__":
    from contextlib import redirect_stdout
    from pathlib import Path
    with Path(__file__).with_name("reserves.md").open("w") as report:
        with redirect_stdout(report):
            print("# Frame acceptance screens\n")
            print("Generated by qualification.py. See [assumptions and scope](qualification.md). Negative margins prohibit release.\n")
            checks()
