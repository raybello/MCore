"""ARM-RCK: exact (BRep, OpenCascade) seat-and-lift check of a tool in its own cradle.

The rack pick is a straight vertical lift of 60 mm with the tool coupled (rck_paths.py); the place is the same path
backwards. For slot 1 (class D, the reference docking tool of place()) and slot 5 (class F, the designed ARM-WEE fork
of place5(), export STEP with the MCORE-203 2.0 mm vees) the moving tool is put dz above its seat for dz 0 ... 60 mm and
intersected with every cradle part (overlap volume, mm3) and its exact minimum distance (mm) is taken.

Pass: zero overlap volume in every frame; at dz 0 the balls touch the vee flanks (distance 0, no overlap).
Run in the CAD venv: python3 rck_lift_check.py > rck_lift_check_output.txt   (~6 min)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rck_cad as C  # noqa: E402

DZ = [0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40, 45, 50, 55, 60]
TOL = 1e-3                                         # mm3: below this an intersection is a touching contact


def sweep(hook, label):
    print(f"\n{label}")
    worst, fail = {}, 0
    for dz in DZ:
        parts = hook(dz)
        fixed = [(n, s) for n, s in parts if not n.startswith("TOOL")]
        tool = [s.val() for n, s in parts if n.startswith("TOOL")]
        row, tot = {}, 0.0
        for n, s in fixed:
            sh = s.val()
            v = sum(sh.intersect(so).Volume() for t in tool for so in t.Solids())
            d = min(sh.distance(t) for t in tool)
            key = " ".join(n.split()[:1])
            row[key] = (v, d)
            tot += v if v > TOL else 0.0
            if dz > 0 and d < worst.get(key, (9e9, 0))[0]:
                worst[key] = (d, dz)
        fail += tot > 0
        cells = "  ".join(f"{k} {d:6.3f}" + (f" ({v:.4f} mm3)" if v > 1e-9 else "") for k, (v, d) in row.items())
        print(f"  dz {dz:5.1f}  overlap {tot:7.4f} mm3   min dist: {cells}")
    print("  min distance over the lift (dz > 0): " + ", ".join(f"{k} {d:.3f} mm at dz {z:g}" for k, (d, z) in worst.items()))
    print(f"  frames with overlap: {fail} of {len(DZ)}  ->  {'PASS' if fail == 0 else 'FAIL'}")
    return fail


if __name__ == "__main__":
    print("ARM-RCK seat-and-lift check (exact BRep; tool dz above its seat, straight lift as rck_paths.py)")
    nf = sweep(C.place, "slot 1 (class D): reference docking tool (rack collar, target, ATC-TP plate, body envelope)")
    nf += sweep(C.place5, "slot 5 (class F): ARM-WEE fork export STEP (MCORE-203 2.0 mm vees, tab chamfers)")
    print(f"\n{'PASS' if nf == 0 else 'FAIL'}: {nf} frames with overlap")
