"""Candidate E refinement: CTS-SPN seat in the front strip (x 460-620, y 100-200, 20 mm), heading -45..0 deg (5 deg),
with the rack slot-3 tool PRS-T3D moved out of the strip; strict twin, CTS place path, 8 mm samples.
Worker k of n: python grid_e.py k n"""
import json, sys, time
import lib
k, n = int(sys.argv[1]), int(sys.argv[2])
tw = lib.make_twin()
lib.place_unit(tw, "PRS-T3D", lib.rigid(5000, 5000, 0, (0, 0)))
cases = [(x, y, h) for x in range(460, 621, 20) for y in range(100, 201, 20) for h in range(-45, 1, 5)]
out = open(lib.OUT / f"grid_e_{k}.jsonl", "w")
for i, (x, y, h) in enumerate(cases):
    if i % n != k:
        continue
    t = time.time()
    lib.place_unit(tw, "CTS-SPN", lib.cts_move(x, y, h))    # coater turned with the heading (local heading 68)
    lib.set_handoffs({"CTS-SPN": {"xy": [x, y], "heading": h}})
    r = lib.eval_station(tw, "CTS-SPN", "place", None, coarse=True, seeds=lib.seeds_for("CTS-SPN", 4))
    out.write(json.dumps(dict(x=x, y=y, h=h, ik=r.get("n", 0) > 0, jm=r.get("jm"), viol=r.get("viol"),
                              self=r.get("classes", {}).get("self", {}).get("d"), dt=round(time.time() - t, 1))) + "\n")
    out.flush()
print("done", k)
