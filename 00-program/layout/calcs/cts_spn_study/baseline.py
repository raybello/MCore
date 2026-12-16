"""Baseline: every ICD-03 hand-off on today's layout, strict twin (real-cell config, no exclusion)."""
import json, sys, time
import lib
t = time.time()
tw = lib.make_twin()
print("twin built", round(time.time() - t, 1), "s", flush=True)
res = lib.run_all(tw, coarse="--coarse" in sys.argv)
json.dump(res, open(lib.OUT / "baseline.json", "w"), indent=1)
print("done", round(time.time() - t, 1), "s")
