"""Layout E on the FRM-BAS rev B deck (04-build/sendcutsend/deck_rev_b.py, ORD-017 draft): do the CTS-SPN L1/L2 and
clamp holes land on rev B grid holes with the coater turned -90 deg at seat (528, 140), and where do its harness slot
and Ø40 exhaust hole go (gap to the 4040 members, FRM-BAS-R09 >= 15 mm)? Also ARM-RCK plate C moved +125 x, +475 y."""
import math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "platform/frame-enclosure/units/base-frame/04-build/sendcutsend"))
import deck_rev_b as D

S0, S1, ROT = (535.0, 728.0), (528.0, 140.0), -90.0
def move(p):
    a = math.radians(ROT); dx, dy = p[0] - S0[0], p[1] - S0[1]
    return (round(S1[0] + dx * math.cos(a) - dy * math.sin(a), 2), round(S1[1] + dx * math.sin(a) + dy * math.cos(a), 2))
L = D.deck_layout_b()
have = {(round(h.x, 2), round(h.y, 2)) for h in L.holes if h.kind == "grid"}
holes = [move(p) for p in D.STATION_HOLES["CTS-SPN L1/L2/clamps (cts_params.py, Fc (535, 728))"]]
print("CTS-SPN L1/L2/clamps at the new seat:", holes)
print("  on rev B grid holes:", sum(1 for h in holes if h in have), "/", len(holes), "missing:", [h for h in holes if h not in have])
# the M01 base plate has only the exhaust hole (cts_cad.py: Ø33 at local (-20, 50)); the harness leaves the plate edge,
# so the 80 x 40 harness slot goes beside the coater footprint (x 451-605, y 58-318), not under it
q = move((515.0, 778.0))
g, m = D.member_flange_gap(*q)
print(f"CTS Ø40 exhaust (was (515, 778)) -> {q}: {g:.1f} mm to the nearest member face ({m}) (80 x 40 box, conservative for Ø40; R09 >= 15)")
best = []
for x in range(390, 451, 5):
    for y in range(60, 321, 5):
        g, m = D.member_flange_gap(float(x), float(y))
        if x + 40 <= 446 and g >= 15:   # west of the footprint (x 451) with 5 mm
            best.append((g, x, y, m))
best.sort(reverse=True)
print("harness slot west of the coater, best member gaps:", [(x, y, round(g, 1)) for g, x, y, m in best[:3]])
g, m = D.member_flange_gap(400.0, 150.0)
print(f"proposed CTS harness slot (400, 150): {g:.1f} mm to {m} (R09 >= 15); nearest WIO slot (150, 100), RCK slot (125, 200)")
# ARM-RCK plate C: 3-2-1 fixing (1 pin + 2 clamps) on grid holes: a move by multiples of 25 keeps it on the grid
print("ARM-RCK plate C move (+125, +475): multiples of the 25 mm grid:", 125 % 25 == 0 and 475 % 25 == 0)
# deck grid holes removed by pass-throughs near the new CTS footprint
print("grid pitch", D.LY.GRID, "origin", D.GRID_X0)
