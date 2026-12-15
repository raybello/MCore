#!/usr/bin/env python3
"""Export the WIO-CAS / WIO-PAL bodies of PR #66 (branch MCORE-36-wio-cas-pal-design) for the ARM-RCK scene.

The bodies are the ones wio_arm_check.py slices from cas_cad.py / pal_cad.py (carrier with 5 wafers, prealigner); they
replace ARM-INT's placeholder WIO boxes in rck_model.use_scene. Run against a checkout of that branch:

    git worktree add --detach <dir> origin/MCORE-36-wio-cas-pal-design
    python3 rck_wio_bodies.py <dir>          # writes rck_wio_bodies.json (deck frame, mm)
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
wio = root / "stations/wafer-io-station/units/cassette-load-port/02-design/calcs/wio_arm_check.py"
src = wio.read_text().split("def use_wio(lid_open):")[0]
g = {"__file__": str(wio), "__name__": "wio_arm_check_head"}
sys.argv = [sys.argv[0]]
exec(compile(src, "wio_arm_check_head", "exec"), g)
sha = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
out = {"source": f"PR #66 branch MCORE-36-wio-cas-pal-design @ {sha}: wio_arm_check.py WIO_BODIES",
       "handoffs": {"WIO-CAS": {"xy": list(g["CP"].SEAT_XY), "z_s": [180, 190, 200, 210, 220], "heading": -110,
                                "retreat": 90, "lift": 50},
                    "WIO-PAL": {"xy": list(g["PP"].SEAT_XY), "z_s": 160, "heading": -70, "A": 30, "retreat": 70}},
       "boxes": [{"name": b.name, "lo": [v * 1e3 for v in b.lo], "hi": [v * 1e3 for v in b.hi]} for b in g["WIO_BODIES"]]}
(HERE / "rck_wio_bodies.json").write_text(json.dumps(out, indent=0))
print(f"{len(out['boxes'])} WIO boxes from {out['source']}; CAS seat {out['handoffs']['WIO-CAS']['xy']}, "
      f"PAL seat {out['handoffs']['WIO-PAL']['xy']}")
