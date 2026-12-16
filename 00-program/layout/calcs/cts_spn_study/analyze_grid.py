"""What would have to move for a CTS-class hand-off to pass? For every grid case with IK, the set of blocking units
(F3 neck-under-lid excluded: not a layout item); then the seats that pass when given unit sets are moved away."""
import json, glob, sys
from collections import Counter
import lib

def blocking(r):
    out = set()
    for x in r["viol"]:
        cls, body, unit, d, rule, part = x
        if cls == "own" and body == "fork-neck" and "lid" in part:
            continue
        if cls in ("own", "other"):
            out.add("ARM-RCK:s5" if unit == "ARM-RCK" and "s5" in part else unit)
        elif cls == "structure":
            out.add("STRUCT:" + part.split(" ")[0][:22])
        else:
            out.add(cls.upper())
    if r["jm"] is not None and r["jm"] < 10:
        out.add("JOINT-MARGIN")
    return out

rows = [json.loads(l) for f in sorted(glob.glob(str(lib.OUT / "grid_*.jsonl"))) for l in open(f)]
ik = [r for r in rows if r["ik"]]
print(len(rows), "cases,", len(ik), "with IK")
fixed = {"SELF", "WALLS", "DECK", "JOINT-MARGIN"}
c = Counter()
for r in ik:
    b = blocking(r)
    if not (b & fixed) and not any(x.startswith("STRUCT:") for x in b):
        c[tuple(sorted(b))] += 1
print("cases where only stations block (arm self, structure, walls, joint margin all pass):", sum(c.values()))
for k, v in c.most_common(40):
    print(f"  {v:3d}  {', '.join(k) or 'NOTHING'}")
print("\nper case (only stations block, <= 2 units):")
for r in ik:
    b = blocking(r)
    if not (b & fixed) and not any(x.startswith("STRUCT:") for x in b) and len(b) <= 2:
        print(f"  seat ({r['x']}, {r['y']}) bearing {r['b']} heading {r['h']} (dh {r['dh']}): {sorted(b)} jm {r['jm']} self {r['self']}")

# ---- hypotheses: which seats pass if these blockers go away (layout candidates)
HYP = {
    "A  swap CUR-HOT out of its zone (CTS seats x<=260, y 300-560)": ({"CUR-HOT"}, lambda r: r["x"] <= 260 and 300 <= r["y"] <= 560),
    "B  WET-EXH sub-enclosure corner open (WET-EXH ignored), CTS zone": ({"WET-EXH"}, lambda r: 330 <= r["x"] <= 620 and r["y"] >= 640),
    "B' WET-EXH and WET-BNC both ignored, CTS zone": ({"WET-EXH", "WET-BNC"}, lambda r: 330 <= r["x"] <= 620 and r["y"] >= 640),
    "C  CTS zone, slot-5 cradle moved": ({"ARM-RCK:s5"}, lambda r: 330 <= r["x"] <= 620 and r["y"] >= 640),
    "C' CTS zone, cradle moved + PRS ignored": ({"ARM-RCK:s5", "PRS-MFR", "PRS-CXY", "PRS-FST", "PRS-DCK", "PRS-T1S", "PRS-CHK", "PRS-OPT"}, lambda r: 330 <= r["x"] <= 620 and r["y"] >= 640),
    "D  FDR zone, FDR + cradle moved": ({"FDR-TAP", "FDR-TRY", "FDR-UPC", "ARM-RCK:s5"}, lambda r: r["x"] >= 620 and r["y"] <= 300),
    "E  front strip x 330-620, y <= 250, slot-3 tool (PRS-T3D) moved": ({"PRS-T3D"}, lambda r: 330 <= r["x"] <= 620 and r["y"] <= 250),
    "E' front strip, T3D + slot-5 cradle moved": ({"PRS-T3D", "ARM-RCK:s5"}, lambda r: 330 <= r["x"] <= 620 and r["y"] <= 250),
}
print("\n== hypotheses (station blockers removed; self, structure, walls, joint margin must pass)")
for name, (ign, where) in HYP.items():
    ok = []
    for r in ik:
        if not where(r):
            continue
        b = blocking(r) - ign
        if not b:
            ok.append(r)
    print(f"{name}: {len(ok)} of {sum(1 for r in ik if where(r))} cases with IK")
    for r in ok:
        print(f"     seat ({r['x']}, {r['y']}) heading {r['h']} (dh {r['dh']}) jm {r['jm']} self(min incl. contact-only pairs) {r['self']}")

print("\n== near misses per hypothesis (fewest residual blockers; worst residual pair)")
for name, (ign, where) in HYP.items():
    rs = []
    for r in ik:
        if not where(r):
            continue
        b = blocking(r) - ign
        worst = min((x for x in r["viol"] if not (x[0] == "own" and x[1] == "fork-neck" and "lid" in x[5])
                     and (("ARM-RCK:s5" if x[2] == "ARM-RCK" and "s5" in x[5] else x[2]) not in ign)),
                    key=lambda x: x[3] - x[4], default=None)
        rs.append((len(b), -(worst[3] - worst[4]) if worst else 0, r, sorted(b), worst))
    rs.sort(key=lambda t: (t[0], t[1]))
    print(name)
    for n, _, r, b, w in rs[:4]:
        print(f"     ({r['x']}, {r['y']}) h {r['h']}: {b}; worst {w[1] + ' / ' + w[2] + ' ' + w[5][:28] + f' {w[3]} vs {w[4]}' if w else '-'}; jm {r['jm']}")
