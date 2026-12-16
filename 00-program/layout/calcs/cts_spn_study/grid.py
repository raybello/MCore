"""Where on the deck can a CTS-class hand-off (z_s 125, A 20, 140 mm entry under the raised lid, 60 mm retreat
turned 4 deg) pass the strict twin? Seat grid around the arm, heading = bearing + dh, the coater turned with it
(local heading 68); every other unit in place. Every violating pair is kept, so the map can be redrawn with any
set of units removed. Worker k of n: python grid.py k n"""
import json, math, sys, time
import numpy as np
import lib
k, n = int(sys.argv[1]), int(sys.argv[2])
step = int(sys.argv[3]) if len(sys.argv) > 3 else 50
tw = lib.make_twin()
seats = [(x, y) for x in range(80, 960, step) for y in range(80, 800, step)
         if 240 <= math.hypot(x - 480, y - 400) <= 460]
out = open(lib.OUT / f"grid_{k}.jsonl", "w")
for i, (x, y) in enumerate(seats):
    if i % n != k:
        continue
    b = math.degrees(math.atan2(y - 400, x - 480))
    for dh in (-60, -45, -30, 30, 45, 60):
        h = round(b + dh, 1)
        t = time.time()
        lib.place_unit(tw, "CTS-SPN", lib.cts_move(x, y, h))
        lib.set_handoffs({"CTS-SPN": {"xy": [x, y], "heading": h}})
        r = lib.eval_station(tw, "CTS-SPN", "place", None, coarse=True, seeds=lib.seeds_for("CTS-SPN", 4))
        rec = dict(x=x, y=y, b=round(b, 1), dh=dh, h=h, ik=r.get("n", 0) > 0, jm=r.get("jm"), viol=r.get("viol"),
                   self=r.get("classes", {}).get("self", {}).get("d"), dt=round(time.time() - t, 1))
        out.write(json.dumps(rec) + "\n"); out.flush()
print("done", k)
